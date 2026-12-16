"""
-------------------------------------------------------
Storage Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""

from dataclasses import dataclass
import mimetypes
import os
from typing import Any, Iterator, Optional
from uuid import UUID

from botocore.exceptions import ClientError
from psycopg2.extras import register_uuid

from app.db.conn import get_s3_client
from app.db.repository.base_db import normalize_uuid
from app.db.repository.song_repo import get_song
from app.utils.logger import get_logger

logger = get_logger(__name__, "info")
register_uuid()
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME") or "music-catalog"
_INITIAL_S3_BUCKET_NAME = S3_BUCKET_NAME
STREAM_CHUNK_SIZE = 65536
_NOT_FOUND_CODES = {"404", "NoSuchKey", "NotFound"}


def get_bucket_name() -> str:
    """
    -------------------------------------------------------
    Return the active Garage S3 bucket name, honoring dynamic env vars and test patches.
    -------------------------------------------------------
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    if S3_BUCKET_NAME != _INITIAL_S3_BUCKET_NAME:
        return S3_BUCKET_NAME
    return os.getenv("S3_BUCKET_NAME") or S3_BUCKET_NAME


def _is_ascii_digits(value: str) -> bool:
    """
    -------------------------------------------------------
    Return True when value consists solely of ASCII 0-9 digits.
    -------------------------------------------------------
    Parameters:
       value - input string to inspect (str)
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    return bool(value) and value.isascii() and value.isdigit()

_EXTENSION_MIME_TYPES: dict[str, str] = {
    ".flac": "audio/flac",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".mp4": "audio/mp4",
    ".aac": "audio/aac",
    ".ogg": "audio/ogg",
    ".oga": "audio/ogg",
    ".opus": "audio/opus",
    ".webm": "audio/webm",
    ".weba": "audio/webm",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


class InvalidRangeError(ValueError):
    """
    -------------------------------------------------------
    Raised when an HTTP Range header cannot be parsed or satisfied.
    -------------------------------------------------------
    """


@dataclass
class AudioStreamResult:
    """
    -------------------------------------------------------
    Metadata and byte-chunk iterator for streaming an audio object from S3.
    -------------------------------------------------------
    """

    chunks: Iterator[bytes]
    media_type: str
    content_length: int
    total_size: int
    start: int
    end: int
    is_partial: bool
    filename: str


def _strip_s3_prefix(key: str) -> str:
    """
    -------------------------------------------------------
    Strip an optional s3:// scheme prefix from an object key.
    -------------------------------------------------------
    Parameters:
       key - object store key or lookup key (str)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    return key[5:] if key.startswith("s3://") else key


def _extract_meta_field(meta: Any, field: str) -> Optional[Any]:
    """
    -------------------------------------------------------
    Read a field from either a SongMetadata model or a plain dict.
    -------------------------------------------------------
    Parameters:
       meta - metadata model or dictionary (Any)
       field - metadata attribute or key name (str)
    Returns:
       result - returned value (Optional[Any])
    -------------------------------------------------------
    """
    if meta is None:
        return None
    if isinstance(meta, dict):
        return meta.get(field)
    return getattr(meta, field, None)


def guess_media_type(filename: str) -> str:
    """
    -------------------------------------------------------
    Return a canonical audio/image MIME type for a filename or key.
    -------------------------------------------------------
    Parameters:
       filename - original filename with extension (str)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    if not filename:
        return "application/octet-stream"
    clean_name = filename.split("?", 1)[0].split("#", 1)[0]
    ext = os.path.splitext(clean_name)[1].lower()
    if ext in _EXTENSION_MIME_TYPES:
        return _EXTENSION_MIME_TYPES[ext]
    guessed, _ = mimetypes.guess_type(clean_name)
    return guessed or "application/octet-stream"


def parse_byte_range(range_header: str, file_size: int) -> tuple[int, int]:
    """
    -------------------------------------------------------
    Parse an HTTP Range header (bytes=...) into inclusive (start, end) offsets.
    -------------------------------------------------------
    Parameters:
       range_header - raw HTTP Range header value (str)
       file_size - file size (int)
    Returns:
       result - returned value (tuple[int, int])
    -------------------------------------------------------
    """
    if file_size <= 0:
        raise InvalidRangeError("Cannot satisfy byte range for empty object")
    if not range_header:
        raise InvalidRangeError("Empty Range header")

    header = range_header.strip()
    if not header.lower().startswith("bytes="):
        raise InvalidRangeError(f"Unsupported Range unit: {range_header}")

    spec = header[6:].strip()
    if not spec or "," in spec or "-" not in spec:
        raise InvalidRangeError(f"Invalid byte range specification: {range_header}")

    start_str, _, end_str = spec.partition("-")
    start_str = start_str.strip()
    end_str = end_str.strip()

    if not start_str and not end_str:
        raise InvalidRangeError(f"Empty byte range bounds: {range_header}")

    if not start_str:
        if not _is_ascii_digits(end_str):
            raise InvalidRangeError(f"Invalid suffix range: {range_header}")
        suffix_length = int(end_str)
        if suffix_length <= 0:
            raise InvalidRangeError(f"Suffix length must be positive: {range_header}")
        start = max(0, file_size - suffix_length)
        return start, file_size - 1

    if not _is_ascii_digits(start_str):
        raise InvalidRangeError(f"Invalid range start: {range_header}")
    start = int(start_str)
    if start >= file_size:
        raise InvalidRangeError(
            f"Range start {start} exceeds file size {file_size}"
        )

    if not end_str:
        return start, file_size - 1

    if not _is_ascii_digits(end_str):
        raise InvalidRangeError(f"Invalid range end: {range_header}")
    end = int(end_str)
    if end < start:
        raise InvalidRangeError(f"Range end {end} precedes start {start}")

    return start, min(end, file_size - 1)


def _iter_s3_body(body: Any, chunk_size: int = STREAM_CHUNK_SIZE) -> Iterator[bytes]:
    """
    -------------------------------------------------------
    Yield fixed-size chunks from a boto3 StreamingBody and close it cleanly.
    -------------------------------------------------------
    Parameters:
       body - validated request body schema (Any)
       chunk_size - streaming chunk size in bytes (int)
    Returns:
       result - returned value (Iterator[bytes])
    -------------------------------------------------------
    """
    try:
        if hasattr(body, "iter_chunks"):
            for chunk in body.iter_chunks(chunk_size=chunk_size):
                if chunk:
                    yield chunk
        else:
            while True:
                chunk = body.read(chunk_size)
                if not chunk:
                    break
                yield chunk
    finally:
        if hasattr(body, "close"):
            body.close()


def _resolve_song_key(song_id: UUID | str) -> Optional[tuple[UUID, str]]:
    """
    -------------------------------------------------------
    Look up a song by ID and return (normalized_uuid, s3_key) if available.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (UUID | str)
    Returns:
       result - returned value (Optional[tuple[UUID, str]])
    -------------------------------------------------------
    """
    normalized_id = normalize_uuid(song_id)
    song = get_song(song_id=normalized_id)
    if not song:
        logger.error(f"Song with ID {normalized_id} not found in the database.")
        return None
    key = _extract_meta_field(song.meta, "object_file")
    if not key:
        logger.error(f"Audio file for song {normalized_id} not found in S3 bucket.")
        return None
    return normalized_id, _strip_s3_prefix(str(key))


def get_song_audio_stream(
    song_id: UUID | str, range_header: Optional[str] = None
) -> Optional[AudioStreamResult]:
    """
    -------------------------------------------------------
    Stream an audio file from Garage S3 with optional HTTP Range support.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (UUID | str)
       range_header - raw HTTP Range header value (Optional[str])
    Returns:
       result - returned value (Optional[AudioStreamResult])
    -------------------------------------------------------
    """
    resolved = _resolve_song_key(song_id)
    if resolved is None:
        return None
    normalized_id, key = resolved

    bucket_name = get_bucket_name()
    s3_client = get_s3_client()
    try:
        head = s3_client.head_object(Bucket=bucket_name, Key=key)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
            logger.error(f"Audio file for song {normalized_id} not found in S3 bucket.")
            return None
        logger.error(f"Error heading audio file for song {normalized_id}: {exc}")
        raise

    total_size = int(head.get("ContentLength", 0))
    if range_header:
        start, end = parse_byte_range(range_header, total_size)
        is_partial = True
    else:
        start = 0
        end = max(total_size - 1, 0)
        is_partial = False

    get_kwargs: dict[str, Any] = {"Bucket": bucket_name, "Key": key}
    if is_partial:
        get_kwargs["Range"] = f"bytes={start}-{end}"

    try:
        response = s3_client.get_object(**get_kwargs)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
            logger.error(f"Audio file for song {normalized_id} not found in S3 bucket.")
            return None
        logger.error(f"Error fetching audio stream for song {normalized_id}: {exc}")
        raise

    media_type = guess_media_type(key)
    if media_type == "application/octet-stream":
        s3_type = head.get("ContentType") or response.get("ContentType")
        if s3_type and s3_type.startswith("audio/"):
            media_type = s3_type

    content_length = (end - start + 1) if total_size > 0 else 0
    filename = os.path.basename(key) or str(normalized_id)
    return AudioStreamResult(
        chunks=_iter_s3_body(response["Body"]),
        media_type=media_type,
        content_length=content_length,
        total_size=total_size,
        start=start,
        end=end,
        is_partial=is_partial,
        filename=filename,
    )


def get_song_audio_file(
    song_id_or_user_role: Optional[UUID | str] = None,
    song_id: Optional[UUID | str] = None,
    *,
    user_role: Optional[str] = None,
) -> Optional[bytes]:
    """
    -------------------------------------------------------
    Fetches the complete audio bytes for a song from S3.
    Accepts either get_song_audio_file(song_id) or legacy
    get_song_audio_file(user_role, song_id) / keyword forms.
    -------------------------------------------------------
    Parameters:
       song_id_or_user_role - Song ID (1-arg) or ignored legacy user_role (2-arg)
       song_id - Song ID when passed as second arg or keyword
       user_role - Ignored legacy keyword argument for backwards compatibility
    Returns:
      audio_file - The audio file bytes (bytes, optional)
    -------------------------------------------------------
    """
    del user_role  # Streaming is open to all signed-in users without role/license gates
    resolved_id = song_id if song_id is not None else song_id_or_user_role
    if resolved_id is None:
        raise ValueError("song_id is required")

    try:
        s3_client = get_s3_client()
        resolved = _resolve_song_key(resolved_id)
        if resolved is None:
            return None
        _, key = resolved
        response = s3_client.get_object(Bucket=get_bucket_name(), Key=key)
        if not response:
            return None
        body = response["Body"]
        try:
            return body.read()
        finally:
            if hasattr(body, "close"):
                body.close()
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
            logger.error(f"Audio file for song {resolved_id} not found in S3 bucket.")
            return None
        logger.error(f"Error fetching audio file for song {resolved_id}: {exc}")
        raise
    except Exception as exc:
        logger.error(f"Error fetching audio file for song {resolved_id}: {exc}")
        raise


def upload_object(
    key: str, data: bytes, content_type: Optional[str] = None
) -> str:
    """
    -------------------------------------------------------
    Upload raw bytes to Garage S3 and return the normalized object key.
    -------------------------------------------------------
    Parameters:
       key - object store key or lookup key (str)
       data - raw binary payload (bytes)
       content_type - MIME content type (Optional[str])
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    clean_key = _strip_s3_prefix(key)
    resolved_type = content_type or guess_media_type(clean_key)
    s3_client = get_s3_client()
    s3_client.put_object(
        Bucket=get_bucket_name(),
        Key=clean_key,
        Body=data,
        ContentType=resolved_type,
    )
    return clean_key


def delete_object(key: str) -> bool:
    """
    -------------------------------------------------------
    Delete an object from Garage S3 by key (accepts optional s3:// prefix).
    -------------------------------------------------------
    Parameters:
       key - object store key or lookup key (str)
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    if not key:
        return False
    clean_key = _strip_s3_prefix(key)
    s3_client = get_s3_client()
    try:
        s3_client.delete_object(Bucket=get_bucket_name(), Key=clean_key)
        return True
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
            return False
        logger.error(f"Error deleting object {clean_key}: {exc}")
        raise


def get_object_bytes(key: str) -> Optional[tuple[bytes, str]]:
    """
    -------------------------------------------------------
    Fetch raw bytes and detected MIME type for an object in Garage S3.
    -------------------------------------------------------
    Parameters:
       key - object store key or lookup key (str)
    Returns:
       result - returned value (Optional[tuple[bytes, str]])
    -------------------------------------------------------
    """
    if not key:
        return None
    clean_key = _strip_s3_prefix(key)
    s3_client = get_s3_client()
    try:
        response = s3_client.get_object(Bucket=get_bucket_name(), Key=clean_key)
    except ClientError as exc:
        if exc.response.get("Error", {}).get("Code") in _NOT_FOUND_CODES:
            return None
        logger.error(f"Error fetching object {clean_key}: {exc}")
        raise

    body = response["Body"]
    try:
        data = body.read()
    finally:
        if hasattr(body, "close"):
            body.close()

    media_type = guess_media_type(clean_key)
    if media_type == "application/octet-stream":
        s3_type = response.get("ContentType")
        if s3_type and s3_type not in ("binary/octet-stream", "application/octet-stream"):
            media_type = s3_type
    return data, media_type
