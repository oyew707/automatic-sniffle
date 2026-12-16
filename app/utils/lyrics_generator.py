"""
-------------------------------------------------------
Generates lyrics from an audio file using a pre-trained model.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""

# Imports
import os
from app.utils.logger import get_logger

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
        path.endswith((".wav", ".mp3", ".flac")) for path in audio_file_path
    ), "Audio files must be in .wav, .mp3 or .flac format"
    assert all(
        os.path.exists(path) for path in audio_file_path
    ), "One or more audio files do not exist"

    try:
        from tqdm import tqdm
    except ImportError:

        def tqdm(iterable, **_kwargs):
            """
            -------------------------------------------------------
            Tqdm helper.
            -------------------------------------------------------
            Parameters:
               iterable - iterable (Any)
               **_kwargs - kwargs (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return iterable

    try:
        import mlx_whisper
    except (ImportError, RuntimeError):
        mlx_whisper = None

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
            file_chunks = []

            for segment in result["segments"]:
                file_chunks.append(
                    {
                        "id": segment.get("id"),
                        "start": segment.get("start"),
                        "end": segment.get("end"),
                        "text": segment.get("text"),
                    }
                )
            chunks.append(file_chunks)
        return text, chunks

    # Fallback to Faster Whisper if mlx-whisper is not available
    try:
        from faster_whisper import WhisperModel
    except (ImportError, RuntimeError):
        WhisperModel = None

    if WhisperModel is None:
        raise RuntimeError(
            "Neither mlx_whisper nor faster_whisper is available in this environment"
        )

    logger.info("Initializing faster-whisper fallback model...")
    fw_model = WhisperModel(FASTER_WHISPER_MODEL, device="cpu", compute_type="int8")

    for audio_file in tqdm(audio_file_path, desc="Generating lyrics"):
        logger.info(f"Generating lyrics for {audio_file}")
        segments, _info = fw_model.transcribe(audio_file, word_timestamps=True)
        file_text = ""
        file_chunks = []

        for segment in segments:
            file_text += segment.text + " "

            file_chunks.append(
                {
                    "id": segment.id,
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text,
                }
            )
        text.append(file_text.strip())
        chunks.append(file_chunks)

    return text, chunks
