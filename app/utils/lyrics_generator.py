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

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

# Constants
logger = get_logger(__name__, "debug")
MODEL_PATH = "app/models/lyrics_scriber_mlx_turbo"
FASTER_WHISPER_MODEL = "turbo"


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
    if mlx_whisper is not None:
        logger.info(f"Using mlx-whisper model: {MODEL_PATH}")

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
    # Fallback to Faster Whisper if mlx-whisper is not available
    if WhisperModel is None:
        raise RuntimeError("faster_whisper is unavailable in this environment")

    logger.info("Initializing faster-whisper fallback model...")
    # Using CPU with int8 is highly recommended for GitHub Actions runners to manage memory
    fw_model = WhisperModel(FASTER_WHISPER_MODEL, device="cpu", compute_type="int8")

    for audio_file in tqdm(audio_file_path, desc="Generating lyrics"):
        logger.info(f"Generating lyrics for {audio_file}")
        segments, info = fw_model.transcribe(audio_file, word_timestamps=True)
        file_text = ""
        file_chunks = []

        for segment in segments:
            file_text += segment.text + " "

            file_chunks.append(
                {
                    "id": segment.id,
                    "seek": segment.seek,
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text,
                    "tokens": segment.tokens,
                    "temperature": segment.temperature,
                    "avg_logprob": segment.avg_logprob,
                    "compression_ratio": segment.compression_ratio,
                    "no_speech_prob": segment.no_speech_prob,
                    "words": [
                        {
                            "word": w.word,
                            "start": w.start,
                            "end": w.end,
                            "probability": w.probability,
                        }
                        for w in (segment.words or [])
                    ],
                }
            )
        text.append(file_text.strip())
        chunks.append(file_chunks)

    return text, chunks
