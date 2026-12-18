"""
-------------------------------------------------------
Populate Music Catalog metadata and audio files into the database
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from datetime import datetime
import os
from uuid import uuid4
import numpy as np
import json
import argparse
import librosa
from .lyrics_generator import get_lyrics
from .genre_classifier import get_genre
from .recommendations import get_audio_embedding
from app.db.conn import get_s3_client
from app.db.repository.playlist_repo import get_playlist, insert_album
from app.db.repository.base_db import ensure_table_exists 
from app.db.repository.artist_repo import (
    get_artist,
    insert_artist,
)
from app.db.repository.song_repo import insert_song
from app.db.schema import Artist, Playlist, Song, SongMetadata, Embed, normalize_lyrics
from app.queue.sniffle_tasks import enqueue_missing_tasks_for_song
from .logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
WD = os.getcwd()
S3_BUCKET_NAME = "music-catalog"


def parse_args():
    """
    -------------------------------------------------------
    Parses command line arguments for the script
    -------------------------------------------------------
    Returns:
       args - parsed command line arguments (argparse.Namespace)
    -------------------------------------------------------
    """
    parser = argparse.ArgumentParser(
        description="Custom Script to populate music catalog metadata and audio files"
    )
    parser.add_argument(
        "--data_dir",
        type=str,
        required=True,
        help="Path to the Folder containing the audio files and metadata file",
    )
    parser.add_argument(
        "--audio-type",
        type=str,
        required=False,
        help="Path to the metadata CSV file (optional)",
    )
    args = parser.parse_args()

    # Get the folder path and audio type from the command line arguments and validate them
    folder_path = args.data_dir
    folder_path = (
        os.path.join(WD, folder_path) if not os.path.isabs(folder_path) else folder_path
    )
    assert os.path.exists(folder_path), f"Folder path {folder_path} does not exist"
    audio_type = args.audio_type
    assert audio_type in [
        "mp3",
        "flac",
        "wav",
    ], f"Audio type must be either 'wav', 'mp3' or 'flac', got {audio_type}"
    return args


def discover_audio_files(folder_path, audio_type):
    """
    -------------------------------------------------------
    Discovers audio files and their corresponding metadata files in the specified folder
    -------------------------------------------------------
    Parameters:
       folder_path - path to the folder containing the audio files and metadata files (str)
       audio_type - type of audio files to look for (str, must be either 'wav', 'mp3' or 'flac')
    Returns:
         pairs - list of tuples containing the audio file name and its corresponding metadata file name (list of tuples)
    -------------------------------------------------------
    """
    pairs = []
    with os.scandir(folder_path) as entries:
        for entry in entries:
            if not entry.is_file() or (
                not entry.name.endswith(audio_type)
                and not entry.name.endswith(".info.json")
            ):
                continue
            elif entry.name.endswith(".info.json"):
                continue
            elif entry.name.endswith(audio_type):
                file_base = os.path.splitext(entry.name)[0]
                pairs.append((entry.name, f"{file_base}.info.json"))
    return pairs

def get_or_create_artists(artists):
    """
    -------------------------------------------------------
    Gets or creates artists in the database based on the provided artist values
    -------------------------------------------------------
    Parameters:
       artists - list of artist names (list of str)
    Returns:
       artist_ids - list of unique identifiers for the artists (list of UUID)
    -------------------------------------------------------
    """
    artist_ids = []
    for artist_value in artists:
        artist = get_artist(username=artist_value)
        if not artist:
            artist = insert_artist(
                Artist(
                    person_id=uuid4(),
                    username=artist_value,
                    name=artist_value,
                    is_band=False,
                )
            )
        artist_ids.append(artist.person_id)
    return artist_ids

def get_or_create_album(album_name, artist_ids):
    """
    -------------------------------------------------------
    Gets or creates an album in the database based on the provided album name and artist IDs
    -------------------------------------------------------
    Parameters:
       album_name - name of the album (str)
       artist_ids - list of unique identifiers for the artists (list of UUID)
    Returns:
            album - Playlist object from the database (Playlist)
    -------------------------------------------------------
    """
    album = get_playlist(name=album_name)
    if not album:
        album = insert_album(
            Playlist(
                playlist_id=uuid4(),
                name=album_name,
                description=None,
                user_ids=artist_ids,
                is_album=True,
                public=True,
            )
        )
    return album
         
def get_or_create_song(res_metadata, artist_ids, album_id, embedding=None):
    """
    -------------------------------------------------------
    Gets or creates a song in the database based on the provided metadata, artist IDs, and album ID
    -------------------------------------------------------
    Parameters:
       res_metadata - metadata of the song (dict)
       artist_ids - list of unique identifiers for the artists (list of UUID)
       album_id - unique identifier for the album (UUID)
       embedding - audio embedding of the song (list of float, optional)
    Returns:
       song - Song object from the database (Song)
    -------------------------------------------------------
    """
    release_date_val = res_metadata["release_date"]
    if isinstance(release_date_val, str):
        release_date_str = release_date_val
    elif hasattr(release_date_val, "date"):
        release_date_str = release_date_val.date().strftime('%Y-%m-%d')
    else:
        release_date_str = release_date_val.strftime('%Y-%m-%d')

    song_metadata = SongMetadata(
        duration=res_metadata["duration"],
        release_date=release_date_str,
        explicit=res_metadata["explicit"],
        bpm=res_metadata["bpm"],
        key=res_metadata["key"],
        sampling_rate=res_metadata["sampling_rate"],
        album=str(album_id) if album_id is not None else None,
        genres=res_metadata.get("genres"),
        cover_art=res_metadata.get("cover_art"),
        lyrics=res_metadata.get("lyrics"),
        description=res_metadata.get("description"),
        object_file=res_metadata.get("object_file"),
    )

    normalized_embedding = (
        embedding.tolist()
        if hasattr(embedding, "tolist")
        else (list(embedding) if embedding is not None else None)
    )

    song = insert_song(
        Song(
            song_id=uuid4(),
            title=res_metadata["name"],
            artist_ids=artist_ids,
            meta=song_metadata,
        ),
        audio_embedding=normalized_embedding,
    )
    return song


def populate_music_catalog():
    """
    -------------------------------------------------------
    Populates the music catalog with metadata and audio files from the specified folder
    -------------------------------------------------------
    """
    # Ensure that the tables exist in the database
    ensure_table_exists(Artist)
    ensure_table_exists(Playlist)
    ensure_table_exists(Song)
    ensure_table_exists(Embed)
    
    s3_client = get_s3_client()

    args = parse_args()
    folder_path = args.data_dir
    folder_path = (
        os.path.join(WD, folder_path) if not os.path.isabs(folder_path) else folder_path
    )
    audio_type = args.audio_type

    # Get the corresponding pairs of audio files and metadata files
    pairs = discover_audio_files(folder_path, audio_type)

    # Predict genres, lyrics, and embeddings independently so one failure never skips others
    audio_paths = [os.path.join(folder_path, pair[0]) for pair in pairs]
    genres, lyrics, audio_embeddings = None, None, None
    if audio_paths:
        try:
            genres = get_genre(audio_paths)
            logger.info("Genres generated for audio files")
        except Exception as e:
            logger.error(f"Error occurred while generating genres: {e}")

        try:
            lyrics = get_lyrics(audio_paths)
            logger.info("Lyrics generated for audio files")
        except Exception as e:
            logger.error(f"Error occurred while generating lyrics: {e}")

        try:
            audio_embeddings = get_audio_embedding(audio_paths)
            logger.info("Audio embeddings generated for audio files")
        except Exception as e:
            logger.error(f"Error occurred while generating audio embeddings: {e}")

    genres = genres if genres is not None else [None] * len(pairs)
    lyrics = lyrics if lyrics is not None else ([""] * len(pairs), [[] for _ in pairs])
    audio_embeddings = audio_embeddings if audio_embeddings is not None else [None] * len(pairs)

    audio_files, metadata_files = zip(*pairs) if pairs else ([], [])
    its = zip(audio_files, metadata_files, genres, lyrics[0], lyrics[1], audio_embeddings)
    
    for audio_file, metadata_file, genre, text_lyric, timestamped_lyric, audio_embedding in its:
        logger.debug(f"Processing audio file: {audio_file}, genre: {genre}")
        res_metadata, audio_data = prep_catalog(folder_path, audio_file, metadata_file)
        res_metadata["genres"] = genre
        res_metadata["lyrics"] = (
            normalize_lyrics({"text": text_lyric, "chunks": timestamped_lyric})
            if (text_lyric or timestamped_lyric)
            else None
        )
        embedding_list = (
            audio_embedding.tolist()
            if hasattr(audio_embedding, "tolist")
            else (list(audio_embedding) if audio_embedding is not None else None)
        )
        res_metadata["audio_embedding"] = embedding_list

        # Upload the audio file to S3
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=res_metadata["object_file"],
            Body=audio_data,
        )

        # Get or create the artist(s) in the database and get their IDs
        artist_ids = get_or_create_artists(res_metadata.get("artists", []))

        # Get or create the album in the database and get its ID
        album = get_or_create_album(res_metadata.get("album"), artist_ids) if res_metadata.get("album") else None

        # Create the SongMetadata object and insert the song into the database
        song = get_or_create_song(res_metadata, artist_ids, album.playlist_id if album else None, embedding_list)
        if song is not None:
            song_meta = (
                song.meta
                if isinstance(getattr(song, "meta", None), (dict, SongMetadata))
                else res_metadata
            )
            try:
                enqueue_missing_tasks_for_song(
                    song.song_id,
                    song_meta,
                    embedding_list,
                    is_ai_artist=False,
                )
            except Exception as exc:
                logger.warning(
                    f"Best-effort missing-task enqueue skipped for song {getattr(song, 'song_id', '?')}: {exc}"
                )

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
    parts = [int(part) for part in duration_str.split(":") if part]
    total_seconds = 0
    for index, part in enumerate(reversed(parts)):
        total_seconds += part * (60**index)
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
    assert os.path.exists(
        os.path.join(folder, audio_file)
    ), f"Audio file {audio_file} does not exist in {folder}"
    assert os.path.exists(
        os.path.join(folder, metadata_file)
    ), f"Metadata file {metadata_file} does not exist in {folder}"

    with open(os.path.join(folder, audio_file), "rb") as fp:
        audio_data = fp.read()
    _, ext_audio = os.path.splitext(audio_file)

    # Load the audio file using librosa to extract metadata
    y, sample_rate = librosa.load(os.path.join(folder, audio_file), sr=None)
    bpm = librosa.feature.tempo(y=y, sr=sample_rate)[0]

    chromagram = librosa.feature.chroma_stft(y=y, sr=sample_rate)
    mean_chroma = np.mean(chromagram, axis=1)
    chroma_to_key = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

    estimated_key_index = np.argmax(mean_chroma)
    estimated_key = chroma_to_key[estimated_key_index]

    with open(os.path.join(folder, metadata_file), "r") as fp:
        metadata = json.load(fp)

    res_metadata = {
        "duration": metadata.get("duration") or convert_duration_to_seconds(metadata.get("duration_string", "0:00")),
        "release_date": datetime.strptime(
            metadata.get("release_date", metadata.get("upload_date", "00000000")),
            "%Y%m%d",
        ),
        "explicit": metadata.get("age_limit", 0) > 0,
        "bpm": int(bpm),
        "key": estimated_key,
        "sampling_rate": int(sample_rate),
        "album": metadata.get("album").strip() if metadata.get("album") else None,
        "cover_art": metadata.get("thumbnail"),
        "object_file": metadata["id"] + ext_audio,
        "name": metadata.get("title").strip(),
        "artists": metadata.get("artists", [metadata["uploader"]]),
        "description": metadata.get("description").strip() if metadata.get("description") else None,
    }

    return res_metadata, audio_data

if __name__ == "__main__":
    populate_music_catalog()