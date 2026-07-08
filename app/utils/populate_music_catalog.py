"""
-------------------------------------------------------
Populate Music Catalog metadata and audio files into the database
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import datetime
import os
import numpy as np
import json
import pandas as pd
import argparse
import librosa
from .lyrics_generator import get_lyrics
from .genre_classifier import get_genre
from app.db.conn import get_s3_client
from .logger import get_logger

# Constants
logger = get_logger(__name__, "info")
WD = os.getcwd()
S3_BUCKET_NAME = "music-catalog"


def populate_music_catalog():
    """
    -------------------------------------------------------
    [Function Description]
    -------------------------------------------------------
    Parameters:
       [parameter name - parameter description (parameter type and constraints)]
    Returns:
       [return value name - return value description (return value type)]
    -------------------------------------------------------
    """
    s3_client = get_s3_client()

    parser = argparse.ArgumentParser(description="Custom Script to populate music catalog metadata and audio files")
    parser.add_argument("--data_dir", type=str, required=True, help="Path to the Folder containing the audio files and metadata file")
    parser.add_argument("--audio-type", type=str, required=False, help="Path to the metadata CSV file (optional)")
    
    # Get the folder path and audio type from the command line arguments
    folder_path = parser.parse_args().data_dir
    folder_path = os.path.join(WD, folder_path) if not os.path.isabs(folder_path) else folder_path
    assert os.path.exists(folder_path), f"Folder path {folder_path} does not exist"
    audio_type = parser.parse_args().audio_type
    assert audio_type in ["mp3", "flac", "wav"], f"Audio type must be either 'wav', 'mp3' or 'flac', got {audio_type}"
    
    # Get the corresponding pairs of audio files and metadata files
    pairs = []
    with os.scandir(folder_path) as entries:
        for entry in entries:
            if not entry.is_file() or (not entry.name.endswith(audio_type) and not entry.name.endswith(".info.json")):
                continue
            elif entry.name.endswith(".info.json"):
                continue
            elif entry.name.endswith(audio_type):
                file_base = os.path.splitext(entry.name)[0]
                pairs.append((entry.name, f"{file_base}.info.json"))
    
    # Predict genres and lyrics for the audio files
    genres = get_genre([os.path.join(folder_path, pair[0]) for pair in pairs])
    lyrics = get_lyrics([os.path.join(folder_path, pair[0]) for pair in pairs])
    
    its = zip(pairs, genres, lyrics)
    for (audio_file, metadata_file), genre, lyric in its:
        res_metadata, audio_data = prep_catalog(folder_path, audio_file, metadata_file)
        res_metadata["genres"] = genre
        res_metadata["lyrics"] = lyric
        # Here you can add code to save the res_metadata and audio_data to your database or S3 bucket
        logger.info(f"Processed {audio_file} with metadata: {res_metadata}")
        
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=res_metadata["object_file"],
            Body=audio_data,
        )
        # TODO
        # 1. Check Artists table for existing artists, if not found, add new artists to the table
        # 2. Check Albums table for existing albums, if not found, add new albums to the table
        # 3. Add the song metadata to the Songs table, linking to the appropriate artists and albums

def convert_duration_to_seconds(duration_str):
    """
    -------------------------------------------------------
    Converts a duration string in the format "mm:ss" to seconds (int)
    -------------------------------------------------------
    Parameters:
       duration_str - duration string in the format "mm:ss" (str)
    Returns:
       duration_seconds - duration in seconds (int)
    -------------------------------------------------------
    """
    parts = map(int, duration_str.split(":"))
    total_seconds = 0
    for part in parts:
        total_seconds += part * 60 ** (len(parts) - 1)
    return total_seconds

def prep_catalog(dir, audio_file, metadata_file):
    """
    -------------------------------------------------------
    [Function Description]
    -------------------------------------------------------
    Parameters:
       [parameter name - parameter description (parameter type and constraints)]
    Returns:
        [return value name - return value description (return value type)]
    -------------------------------------------------------
    """
    folder = os.path.join(WD, dir) if not os.path.isabs(dir) else dir
    assert os.path.exists(folder), f"Directory {folder} does not exist"
    assert os.path.exists(os.path.join(folder, audio_file)), f"Audio file {audio_file} does not exist in {folder}"
    assert os.path.exists(os.path.join(folder, metadata_file)), f"Metadata file {metadata_file} does not exist in {folder}"
    
    with open(os.path.join(folder, audio_file), "rb") as fp:
        audio_data = fp.read()
    _, ext_audio = os.path.splitext(audio_file)
    
    # Load the audio file using librosa to extract metadata
    y, sample_rate = librosa.load(os.path.join(folder, audio_file), sr=None)
    bpm = librosa.feature.tempo(y=y, sr=sample_rate)[0]
    
    chromagram = librosa.feature.chroma_stft(y=y, sr=sample_rate)
    mean_chroma = np.mean(chromagram, axis=1)
    chroma_to_key = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    
    estimated_key_index = np.argmax(mean_chroma)
    estimated_key = chroma_to_key[estimated_key_index]
        
    with open(os.path.join(folder, metadata_file), "+r") as fp:
        metadata = json.load(fp)
        
    res_metadata = {
        "duration": convert_duration_to_seconds(metadata.get("duration", "0:00")),
        "release_date": datetime.strptime(metadata.get("release_date", metadata.get("upload_date", "00000000")), "%Y%m%d"),
        "explicit": metadata.get("age_limit", 0) > 0,
        "bpm": int(bpm),
        "key": estimated_key,
        "sampling_rate": int(sample_rate),
        "album": metadata.get("album"),
        "cover_art": metadata.get("thumbnail"),
        "object_file": metadata.get('id') + ext_audio,
        "name": metadata.get("title"),
        "artists": metadata.get("artists", []),
        "description": metadata.get("description"),
    }
    
    return res_metadata, audio_data
    
    
    