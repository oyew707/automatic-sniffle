"""
-------------------------------------------------------
Audio Genre Classifier
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
from app.utils.logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
BATCH_SIZE = 3
MODEL_PATH = os.path.join(os.getcwd(), "app", "models", "genre_classifier")


def _get_labels_above_threshold(predictions: list[dict], threshold: float = 0.7) -> list[str]:
    """
    -------------------------------------------------------
    Filters the predictions to return only the labels with cumulative scores above a given threshold.
    -------------------------------------------------------
    Parameters:
       predictions - The list of predictions from the model sorted by score (list of dicts)
       threshold - The score threshold for filtering predictions (float)
    Returns:
       labels_above_threshold - The list of labels with scores above the threshold (list of str)
    -------------------------------------------------------
    """
    total = 0
    labels_above_threshold = []
    for pred in predictions:
        total += pred["score"]
        labels_above_threshold.append(pred["label"])
        if total > threshold:
            break
    return labels_above_threshold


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
        path.endswith((".wav", ".mp3", ".flac")) for path in audio_file_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(path) for path in audio_file_path
    ), "One or more audio files do not exist"

    import torch
    from transformers import (
        AutoModelForAudioClassification,
        Wav2Vec2FeatureExtractor,
        pipeline,
    )

    device = torch.device(
        "cuda"
        if torch.cuda.is_available()
        else ("mps" if torch.backends.mps.is_available() else "cpu")
    )
    logger.info(f"Using device: {device}")
    dtype = torch.bfloat16

    preprocessor = Wav2Vec2FeatureExtractor.from_pretrained(
        MODEL_PATH,
        use_safetensors=True,
        local_files_only=True,
        low_cpu_mem_usage=True,
        dtype=dtype,
    )
    model = AutoModelForAudioClassification.from_pretrained(
        MODEL_PATH,
        dtype=dtype,
        use_safetensors=True,
        local_files_only=True,
        low_cpu_mem_usage=True,
    ).to(device)
    model.eval()
    genre_pipeline = pipeline(
        task="audio-classification",
        model=model,
        feature_extractor=preprocessor,
        dtype=dtype,
        device=device.type,
    )

    logger.debug(f"Classifying genre for audio file: {audio_file_path}")
    genre = genre_pipeline(audio_file_path, batch_size=BATCH_SIZE)
    logger.debug(f"Predicted genre: {genre}")
    return [_get_labels_above_threshold(g) for g in genre]
