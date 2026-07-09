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
from tqdm import tqdm
from app.utils.logger import get_logger

try:
    import mlx_whisper
except ImportError:
    mlx_whisper = None

# Constants
logger = get_logger(__name__, "debug")
MODEL_PATH = "app/models/lyrics_scriber_mlx_turbo"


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
    if mlx_whisper is None:
        raise RuntimeError("mlx_whisper is unavailable in this environment")

    text: list[str] = []
    chunks: list[list[dict]] = []

    for audio_file in tqdm(audio_file_path, desc="Generating lyrics"):
        logger.info(f"Generating lyrics for {audio_file}")
        result = mlx_whisper.transcribe(
            audio_file,
            path_or_hf_repo=MODEL_PATH,
            word_timestamps=True,
        )
        text.append(result["text"])
        chunks.append(result["segments"])
    return text, chunks
