"""
-------------------------------------------------------
Audio Genre Classifier
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
import torch
from transformers import (
    pipeline,
    Wav2Vec2FeatureExtractor,
    AutoModelForAudioClassification,
)
from app.utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")
DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else ("mps" if torch.backends.mps.is_available() else "cpu")
)
logger.info(f"Using device: {DEVICE}")
BATCH_SIZE = 4
DTYPE = torch.float16 if DEVICE.type == "cuda" else torch.float32
MODEL_PATH = os.path.join(os.getcwd(), "app", "models", "genre_classifier")


def get_genre(audio_file_path: list[str]) -> list[str]:
    """
    -------------------------------------------------------
    Classifies the genre of an audio file using a pre-trained model.
    -------------------------------------------------------
    Parameters:
       audio_file_path - The path to the audio file (list of str)
    Returns:
       genre - The predicted genre (list of str)
    -------------------------------------------------------
    """
    assert all(
        audio_file_path.endswith((".wav", ".mp3", ".flac"))
        for audio_file_path in audio_file_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(audio_file_path) for audio_file_path in audio_file_path
    ), f"One or more audio files do not exist"

    preprocessor = Wav2Vec2FeatureExtractor.from_pretrained(
        MODEL_PATH, use_safetensors=True, local_files_only=True
    )
    model = AutoModelForAudioClassification.from_pretrained(
        MODEL_PATH, dtype=DTYPE, use_safetensors=True, local_files_only=True
    ).to(DEVICE)
    genre_pipeline = pipeline(
        task="audio-classification",
        model=model,
        feature_extractor=preprocessor,
        dtype=DTYPE,
        device=0 if DEVICE.type == "cuda" else -1,
    )

    logger.info(f"Classifying genre for audio file: {audio_file_path}")
    genre = genre_pipeline(audio_file_path, batch_size=BATCH_SIZE)
    return [g["label"] for g in genre]
