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
from qwen_asr import Qwen3ASRModel
from app.utils.logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
DEVICE = (
    "cuda:0"
    if torch.cuda.is_available()
    else ("mps" if torch.backends.mps.is_available() else "cpu")
)
DTYPE = torch.bfloat16
MODEL_PATH = "app/models/lyrics_scriber_qwen"
ALIGNER_PATH = "app/models/lyrics_scriber_qwen_aligner"
BATCH_SIZE = 2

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
    logger.info(f"Using device: {DEVICE}")

    text: list[str] = []
    chunks: list[list[dict]] = []

    model = Qwen3ASRModel.from_pretrained(
        MODEL_PATH,
        dtype=DTYPE,
        device_map=DEVICE,
        max_inference_batch_size=BATCH_SIZE,
        max_new_tokens=1024,
        forced_aligner=ALIGNER_PATH,
        forced_aligner_kwargs=dict(dtype=DTYPE, device_map=DEVICE),
    )

    logger.debug(f"Generating lyrics for audio files: {audio_file_path}")
    results = model.transcribe(
        audio=audio_file_path,
        language=None,
        return_time_stamps=True,
    )

    text = [r.text for r in results]
    chunks = [r.time_stamps for r in results]
    return text, chunks