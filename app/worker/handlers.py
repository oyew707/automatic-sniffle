"""
-------------------------------------------------------
Task handlers for Automatic Sniffle's capable-machine homelab-queue worker
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from __future__ import annotations

from contextlib import contextmanager
from datetime import date
import os
from pathlib import Path
import random
import re
import shlex
import subprocess
import tempfile
from typing import Any, Callable, Iterator
from uuid import UUID, uuid4

from app.db.repository import storage
from app.db.repository.artist_repo import get_or_create_ai_artist
from app.db.repository.base_db import normalize_uuid
from app.db.repository.song_repo import (
    get_song,
    insert_song,
    update_song,
    upsert_song_embedding,
)
from app.db.schema import Song, SongMetadata, normalize_lyrics
from app.queue.sniffle_tasks import (
    TASK_GENERATE_COVER_ART,
    TASK_GENERATE_SONG,
    TASK_GET_AUDIO_FEATURES,
    TASK_GET_EMBEDDING,
    TASK_GET_GENRE,
    TASK_GET_LYRICS,
    enqueue_cover_art_generation,
    enqueue_specific_tasks,
)
from app.utils.logger import get_logger

logger = get_logger(__name__, "info")

DEFAULT_GENERATION_DURATION = 45
DEFAULT_GENERATION_MODEL = "stable-audio-open"
_CHROMA_TO_KEY = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_NATIVE_ML_AUDIO_EXTENSIONS = (".wav", ".mp3", ".flac")


def _ensure_ml_compatible_audio(audio_path: str) -> str:
    """
    -------------------------------------------------------
    Transcode non-WAV/MP3/FLAC uploads (e.g. .m4a) to a sibling .wav for ML helpers.
    -------------------------------------------------------
    Parameters:
       audio_path - local filesystem path to the audio file (str)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    src = Path(audio_path)
    if src.suffix.lower() in _NATIVE_ML_AUDIO_EXTENSIONS:
        return str(src)

    import librosa
    import soundfile as sf

    samples, sample_rate = librosa.load(str(src), sr=None, mono=False)
    ndim = getattr(samples, "ndim", None)
    if isinstance(ndim, int) and ndim > 1:
        samples = samples.T
    wav_path = src.with_suffix(".wav")
    sf.write(str(wav_path), samples, int(sample_rate))
    return str(wav_path)


def _meta_get(meta: Any, field: str, default: Any = None) -> Any:
    """
    -------------------------------------------------------
    Read a metadata attribute from either a SongMetadata instance or a plain dict.
    -------------------------------------------------------
    Parameters:
       meta - metadata model or dictionary (Any)
       field - metadata attribute or key name (str)
       default - fallback value when the field is absent (Any)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    if meta is None:
        return default
    if isinstance(meta, dict):
        return meta.get(field, default)
    return getattr(meta, field, default)


def _require_song_id(job: Any) -> UUID:
    """
    -------------------------------------------------------
    Extract and validate ``song_id`` from a queue job payload.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (UUID)
    -------------------------------------------------------
    """
    payload = getattr(job, "payload", None) or {}
    raw_song_id = payload.get("song_id")
    if not raw_song_id:
        raise ValueError(f"Task {getattr(job, 'task_type', '?')} missing 'song_id' in payload")
    return normalize_uuid(str(raw_song_id))


def _require_song(job: Any) -> tuple[UUID, Song]:
    """
    -------------------------------------------------------
    Fetch the target Song for a queue job, raising if absent.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (tuple[UUID, Song])
    -------------------------------------------------------
    """
    song_id = _require_song_id(job)
    song = get_song(song_id=song_id)
    if song is None:
        raise LookupError(f"Song {song_id} not found")
    return song_id, song


@contextmanager
def _download_song_to_tempfile(song: Song) -> Iterator[str]:
    """
    -------------------------------------------------------
    Download ``song.meta['object_file']`` from Garage S3 into a cleaned temp dir.
    -------------------------------------------------------
    Parameters:
       song - song model instance (Song)
    Returns:
       result - returned value (Iterator[str])
    -------------------------------------------------------
    """
    object_file = _meta_get(song.meta, "object_file")
    if not object_file or not str(object_file).strip():
        raise ValueError(f"Song {song.song_id} has no object_file in metadata")

    object_key = str(object_file).strip()
    fetched = storage.get_object_bytes(object_key)
    if fetched is None:
        raise FileNotFoundError(f"Audio object not found in S3: {object_key}")
    audio_bytes, _ = fetched

    ext = Path(object_key).suffix.lower() or ".wav"
    with tempfile.TemporaryDirectory() as tmp_dir:
        local_path = os.path.join(tmp_dir, f"audio{ext}")
        Path(local_path).write_bytes(audio_bytes)
        yield _ensure_ml_compatible_audio(local_path)


def _compute_embedding(audio_path: str) -> list[float]:
    """
    -------------------------------------------------------
    Compute a MERT audio embedding vector for a local audio file.
    -------------------------------------------------------
    Parameters:
       audio_path - local filesystem path to the audio file (str)
    Returns:
       result - returned value (list[float])
    -------------------------------------------------------
    """
    from app.utils.recommendations import get_audio_embedding

    embeddings = get_audio_embedding([audio_path])
    if not embeddings:
        raise RuntimeError(f"No audio embedding produced for {audio_path}")
    raw = embeddings[0]
    vector = raw.tolist() if hasattr(raw, "tolist") else list(raw)
    return [float(v) for v in vector]


def _compute_genres(audio_path: str) -> list[str]:
    """
    -------------------------------------------------------
    Predict genre labels for a local audio file.
    -------------------------------------------------------
    Parameters:
       audio_path - local filesystem path to the audio file (str)
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    from app.utils.genre_classifier import get_genre

    genres_batch = get_genre([audio_path])
    if not genres_batch:
        return []
    return [str(label) for label in genres_batch[0]]


def _compute_lyrics(audio_path: str) -> tuple[str, list[dict[str, Any]]]:
    """
    -------------------------------------------------------
    Transcribe text and timestamped chunks for a local audio file.
    -------------------------------------------------------
    Parameters:
       audio_path - local filesystem path to the audio file (str)
    Returns:
       result - returned value (tuple[str, list[dict[str, Any]]])
    -------------------------------------------------------
    """
    from app.utils.lyrics_generator import get_lyrics

    texts, chunks_batch = get_lyrics([audio_path])
    text = str(texts[0]) if texts else ""
    chunks = list(chunks_batch[0]) if chunks_batch else []
    return text, chunks


def _extract_audio_features(audio_path: str) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Extract duration, BPM, musical key, and sample rate using librosa.
    -------------------------------------------------------
    Parameters:
       audio_path - local filesystem path to the audio file (str)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    import librosa
    import numpy as np

    samples, sample_rate = librosa.load(audio_path, sr=None)
    sr_int = int(sample_rate) if sample_rate else 0
    duration = max(0, int(round(float(len(samples)) / float(sr_int)))) if sr_int else 0

    bpm = 0
    estimated_key = ""
    if len(samples) > 0 and sr_int > 0:
        tempo = librosa.feature.tempo(y=samples, sr=sr_int)
        tempo_arr = np.asarray(tempo).reshape(-1)
        if tempo_arr.size > 0:
            bpm = max(0, int(round(float(tempo_arr[0]))))

        chromagram = librosa.feature.chroma_stft(y=samples, sr=sr_int)
        if chromagram.size > 0:
            mean_chroma = np.mean(chromagram, axis=1)
            estimated_key = _CHROMA_TO_KEY[int(np.argmax(mean_chroma))]

    return {
        "duration": duration,
        "bpm": bpm,
        "key": estimated_key,
        "sampling_rate": sr_int,
    }


def _title_from_mood(mood: str, max_len: int = 60) -> str:
    """
    -------------------------------------------------------
    Create a concise, title-cased track title from a mood prompt.
    -------------------------------------------------------
    Parameters:
       mood - user-supplied mood prompt for generation (str)
       max_len - max len (int)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    cleaned = " ".join((mood or "").split()).strip()
    if not cleaned:
        return "Sniffle AI Track"

    titled = cleaned.title()
    if len(titled) <= max_len:
        return titled

    clipped = titled[:max_len]
    if " " in clipped:
        word_bound = clipped.rsplit(" ", 1)[0].rstrip(" ,;:-")
        if word_bound:
            return word_bound
    return clipped.rstrip(" ,;:-")


def _build_command(template: str, substitutions: dict[str, Any]) -> list[str]:
    """
    -------------------------------------------------------
    Split a command template with ``shlex.split`` and substitute tokens safely.
    -------------------------------------------------------
    Parameters:
       template - external CLI command template string (str)
       substitutions - substitutions (dict[str, Any])
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    tokens = shlex.split(template)
    if not tokens:
        raise ValueError("Command template resolved to an empty argument list")

    pattern = re.compile(
        r"\{(" + "|".join(re.escape(key) for key in substitutions) + r")\}"
    )
    return [
        pattern.sub(lambda match: str(substitutions[match.group(1)]), token)
        for token in tokens
    ]


def _resolve_command_output(output_path: str) -> Path:
    """
    -------------------------------------------------------
    Resolve the non-empty output file created by an external worker CLI.
    -------------------------------------------------------
    Parameters:
       output_path - expected output file path produced by the command (str)
    Returns:
       result - returned value (Path)
    -------------------------------------------------------
    """
    expected = Path(output_path)
    if expected.exists() and expected.stat().st_size > 0:
        return expected

    stem = expected.name.split(".", 1)[0]
    candidates = [
        path
        for path in expected.parent.iterdir()
        if path.is_file() and path.stat().st_size > 0 and path.name.startswith(stem)
    ]
    if len(candidates) == 1:
        return candidates[0]

    raise RuntimeError(
        f"External command did not produce a non-empty output file at {output_path}"
    )


def _run_external_command(
    env_var: str, substitutions: dict[str, Any], output_path: str
) -> tuple[bytes, Path]:
    """
    -------------------------------------------------------
    Run a configured worker CLI command safely (no shell=True) and read output bytes.
    -------------------------------------------------------
    Parameters:
       env_var - env var (str)
       substitutions - substitutions (dict[str, Any])
       output_path - expected output file path produced by the command (str)
    Returns:
       result - returned value (tuple[bytes, Path])
    -------------------------------------------------------
    """
    template = (os.getenv(env_var) or "").strip()
    if not template:
        raise RuntimeError(f"{env_var} environment variable is not configured")

    cmd = _build_command(template, substitutions)
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        msg = f"{env_var} failed with exit code {exc.returncode}"
        if detail:
            msg = f"{msg}: {detail}"
        raise RuntimeError(msg) from exc

    resolved = _resolve_command_output(output_path)
    return resolved.read_bytes(), resolved


def handle_get_embedding(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Download audio from S3, compute its MERT embedding, and upsert it.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    song_id, song = _require_song(job)
    with _download_song_to_tempfile(song) as audio_path:
        embedding = _compute_embedding(audio_path)

    if not upsert_song_embedding(song_id, embedding):
        raise RuntimeError(
            f"Failed to upsert non-zero embedding for song {song_id}"
        )
    return {"song_id": str(song_id), "dimensions": len(embedding)}


def handle_get_genre(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Download audio from S3, classify genres, and update ``songs.meta['genres']``.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    song_id, song = _require_song(job)
    with _download_song_to_tempfile(song) as audio_path:
        genres = _compute_genres(audio_path)

    if update_song(song_id, meta_updates={"genres": genres}) is None:
        raise LookupError(f"Song {song_id} not found during genre update")
    return {"song_id": str(song_id), "genres": genres}


def handle_get_lyrics(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Download audio from S3, transcribe lyrics, and store normalized lyrics.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    song_id, song = _require_song(job)
    with _download_song_to_tempfile(song) as audio_path:
        text, raw_chunks = _compute_lyrics(audio_path)

    normalized = normalize_lyrics({"text": text, "chunks": raw_chunks})
    if update_song(song_id, meta_updates={"lyrics": normalized}) is None:
        raise LookupError(f"Song {song_id} not found during lyrics update")
    chunk_count = len(normalized.get("chunks") or []) if normalized else 0
    return {"song_id": str(song_id), "chunk_count": chunk_count}


def handle_get_audio_features(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Download audio from S3, extract BPM/key/sample rate, and update song meta.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    song_id, song = _require_song(job)
    with _download_song_to_tempfile(song) as audio_path:
        features = _extract_audio_features(audio_path)

    meta_updates: dict[str, Any] = {
        "bpm": int(features.get("bpm") or 0),
        "key": str(features.get("key") or ""),
        "sampling_rate": int(features.get("sampling_rate") or 0),
    }
    extracted_duration = int(features.get("duration") or 0)
    existing_duration = int(_meta_get(song.meta, "duration") or 0)
    if existing_duration <= 0 and extracted_duration > 0:
        meta_updates["duration"] = extracted_duration

    if update_song(song_id, meta_updates=meta_updates) is None:
        raise LookupError(f"Song {song_id} not found during audio features update")
    return {"song_id": str(song_id), **meta_updates}


def handle_generate_song(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Generate an AI track via ``AUDIO_CPP_CMD``, persist it, and chain follow-ups.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    payload = getattr(job, "payload", None) or {}
    user_id = str(payload.get("user_id") or "").strip()
    if not user_id:
        raise ValueError("generate_song job missing 'user_id' in payload")
    mood = str(payload.get("mood") or "").strip()
    if not mood:
        raise ValueError("generate_song job missing 'mood' in payload")

    raw_duration = payload.get("duration_seconds")
    target_duration = (
        int(raw_duration)
        if raw_duration is not None
        else DEFAULT_GENERATION_DURATION
    )
    model_name = (
        (os.getenv("AUDIO_CPP_MODEL_NAME") or "").strip() or DEFAULT_GENERATION_MODEL
    )
    song_id = uuid4()
    title = _title_from_mood(mood)
    seed = (
        payload.get("seed")
        if payload.get("seed") is not None
        else random.randint(0, 2**31 - 1)
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        output_path = os.path.join(tmp_dir, f"{song_id}.wav")
        audio_bytes, actual_path = _run_external_command(
            "AUDIO_CPP_CMD",
            {
                "mood": mood,
                "prompt": mood,
                "title": title,
                "duration": target_duration,
                "output_path": output_path,
                "seed": seed,
            },
            output_path,
        )
        try:
            features = _extract_audio_features(str(actual_path))
        except Exception as exc:
            logger.warning(
                f"Falling back to lightweight audio tag inspection after librosa failure: {exc}"
            )
            from app.utils.audio_tags import extract_audio_metadata

            tags = extract_audio_metadata(actual_path.name, audio_bytes)
            features = {
                "duration": tags.duration or target_duration,
                "bpm": 0,
                "key": "",
                "sampling_rate": tags.sampling_rate,
            }

    ext = actual_path.suffix.lower() or ".wav"
    object_key = f"generated/{song_id}{ext}"
    storage.upload_object(
        object_key, audio_bytes, content_type=storage.guess_media_type(object_key)
    )

    try:
        ai_artist = get_or_create_ai_artist()
        song = Song(
            song_id=song_id,
            title=title,
            artist_ids=[ai_artist.person_id],
            meta=SongMetadata(
                duration=int(features.get("duration") or target_duration),
                release_date=date.today().isoformat(),
                explicit=False,
                bpm=int(features.get("bpm") or 0),
                key=str(features.get("key") or ""),
                sampling_rate=int(features.get("sampling_rate") or 0),
                genres=[],
                object_file=object_key,
                generated_for_user_id=user_id,
                generation_mood=mood,
                generation_model=model_name,
            ),
        )
        saved_song = insert_song(song, audio_embedding=None)
        if saved_song is None:
            raise RuntimeError(f"Failed to insert generated song {song_id}")
    except Exception:
        try:
            storage.delete_object(object_key)
        except Exception as cleanup_exc:
            logger.warning(f"Failed cleaning up S3 object {object_key}: {cleanup_exc}")
        raise

    try:
        enqueue_specific_tasks(saved_song.song_id, [TASK_GET_EMBEDDING, TASK_GET_GENRE])
    except Exception as exc:
        logger.warning(
            f"Post-commit enrichment enqueue failed for generated song {saved_song.song_id}: {exc}"
        )
    try:
        enqueue_cover_art_generation(saved_song.song_id, title=title, mood=mood)
    except Exception as exc:
        logger.warning(
            f"Post-commit cover art enqueue failed for generated song {saved_song.song_id}: {exc}"
        )

    return {
        "song_id": str(saved_song.song_id),
        "title": saved_song.title,
        "object_file": object_key,
        "model": model_name,
    }


def handle_generate_cover_art(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Generate cover art via ``COVER_ART_CMD``, upload to S3, and update song meta.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    song_id, song = _require_song(job)
    payload = getattr(job, "payload", None) or {}
    title = str(payload.get("title") or song.title or "").strip()
    mood = str(
        payload.get("mood") or _meta_get(song.meta, "generation_mood") or ""
    ).strip()
    prompt = mood or title
    seed = (
        payload.get("seed")
        if payload.get("seed") is not None
        else random.randint(0, 2**31 - 1)
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        output_path = os.path.join(tmp_dir, f"{song_id}.png")
        cover_bytes, actual_path = _run_external_command(
            "COVER_ART_CMD",
            {
                "mood": mood,
                "prompt": prompt,
                "title": title,
                "duration": DEFAULT_GENERATION_DURATION,
                "output_path": output_path,
                "seed": seed,
            },
            output_path,
        )

    ext = actual_path.suffix.lower() or ".png"
    cover_key = f"covers/{song_id}{ext}"
    storage.upload_object(
        cover_key, cover_bytes, content_type=storage.guess_media_type(cover_key)
    )

    cover_uri = f"s3://{cover_key}"
    try:
        if update_song(song_id, meta_updates={"cover_art": cover_uri}) is None:
            raise LookupError(f"Song {song_id} not found during cover art update")
    except Exception:
        try:
            storage.delete_object(cover_key)
        except Exception as cleanup_exc:
            logger.warning(f"Failed cleaning up cover {cover_key}: {cleanup_exc}")
        raise

    return {"song_id": str(song_id), "cover_key": cover_key, "cover_art": cover_uri}


TASK_HANDLERS: dict[str, Callable[[Any], dict[str, Any]]] = {
    TASK_GET_EMBEDDING: handle_get_embedding,
    TASK_GET_GENRE: handle_get_genre,
    TASK_GET_LYRICS: handle_get_lyrics,
    TASK_GET_AUDIO_FEATURES: handle_get_audio_features,
    TASK_GENERATE_SONG: handle_generate_song,
    TASK_GENERATE_COVER_ART: handle_generate_cover_art,
}


def handle_job(job: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Dispatch a dequeued ``homelab_queue`` job to the matching Sniffle handler.
    -------------------------------------------------------
    Parameters:
       job - dequeued homelab-queue job object (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    task_type = getattr(job, "task_type", None)
    handler = TASK_HANDLERS.get(task_type)
    if handler is None:
        raise ValueError(f"Unsupported Sniffle task type: {task_type}")
    return handler(job)
