"""
-------------------------------------------------------
Generates lyrics from an audio file using a pre-trained model.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor, pipeline
from app.utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")
DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else ("mps" if torch.backends.mps.is_available() else "cpu")
)
DTYPE = torch.float16 if DEVICE.type == "cuda" else torch.float32
MODEL_PATH = "app/models/lyrics_scriber"
BATCH_SIZE = 4


def get_lyrics(audio_file_path: list[str]) -> tuple[list[str], list[list[dict]]]:
    """
    -------------------------------------------------------
    Generates lyrics from an audio file using a pre-trained model.
    -------------------------------------------------------
    Parameters:
       audio_file_path - The path to the audio file (list of str)
    Returns:
       text - The generated lyrics (list of str)
       chunks - The generated lyrics with timestamps (list of dicts)
    -------------------------------------------------------
    """
    assert all(
        audio_file_path.endswith((".wav", ".mp3", ".flac"))
        for audio_file_path in audio_file_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(audio_file_path) for audio_file_path in audio_file_path
    ), f"One or more audio files do not exist"

    preprocessor = AutoProcessor.from_pretrained(
        MODEL_PATH, use_safetensors=True, local_files_only=True
    )
    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        MODEL_PATH, dtype=DTYPE, use_safetensors=True, local_files_only=True
    ).to(DEVICE)
    logger.info(f"Using device: {DEVICE}")
    lyric_pipeline = pipeline(
        task="automatic-speech-recognition",
        model=model,
        tokenizer=preprocessor.tokenizer,
        feature_extractor=preprocessor.feature_extractor,
        dtype=DTYPE,
        device=0 if DEVICE.type == "cuda" else -1,
    )

    logger.debug(f"Generating lyrics for audio files: {audio_file_path}")
    lyrics = lyric_pipeline(
        audio_file_path,
        return_timestamps=True,
        chunk_length_s=15,
        stride_length_s=5,
        generate_kwargs={"task": "transcribe"},
        batch_size=BATCH_SIZE,
    )
    text = [l["text"] for l in lyrics]
    chunks = [l["chunks"] for l in lyrics]
    return text, chunks
