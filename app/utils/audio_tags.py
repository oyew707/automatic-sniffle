"""
-------------------------------------------------------
Lightweight audio tag & .info.json metadata extraction using mutagen
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import datetime
import io
import json
import posixpath
import re
from typing import Any, Optional

import mutagen
from mutagen.flac import Picture

# Constants
_IMAGE_MIME_EXTENSIONS: dict[str, str] = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


@dataclass
class ExtractedAudioTags:
    """
    -------------------------------------------------------
    Normalized metadata and optional embedded artwork extracted from an audio upload.
    -------------------------------------------------------
    """

    title: str
    artists: list[str]
    album: Optional[str] = None
    duration: int = 0
    sampling_rate: int = 0
    release_date: str = ""
    explicit: bool = False
    description: Optional[str] = None
    cover_art_url: Optional[str] = None
    cover_bytes: Optional[bytes] = None
    cover_ext: Optional[str] = None
    info_id: Optional[str] = None


def normalize_release_date(raw: Any) -> str:
    """
    -------------------------------------------------------
    Normalize YYYYMMDD, YYYY-MM-DD, or YYYY dates into a canonical string.
    -------------------------------------------------------
    Parameters:
       raw - raw input value to normalize (Any)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    if raw is None:
        return ""
    text = str(raw).strip()
    if not text or text == "00000000":
        return ""

    if re.fullmatch(r"\d{8}", text):
        try:
            return datetime.strptime(text, "%Y%m%d").strftime("%Y-%m-%d")
        except ValueError:
            return ""

    candidate = text[:10]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate):
        try:
            datetime.strptime(candidate, "%Y-%m-%d")
            return candidate
        except ValueError:
            return ""

    if re.fullmatch(r"\d{4}-\d{2}", text) or re.fullmatch(r"\d{4}", text):
        return text

    return ""


def _parse_duration_seconds(raw: Any) -> int:
    """
    -------------------------------------------------------
    Convert numeric seconds or HH:MM:SS / MM:SS strings into integer seconds.
    -------------------------------------------------------
    Parameters:
       raw - raw input value to normalize (Any)
    Returns:
       result - returned value (int)
    -------------------------------------------------------
    """
    if raw is None or isinstance(raw, bool):
        return 0
    if isinstance(raw, (int, float)):
        return max(0, int(round(float(raw))))

    text = str(raw).strip()
    if not text:
        return 0
    if ":" not in text:
        try:
            return max(0, int(round(float(text))))
        except ValueError:
            return 0

    parts = [part.strip() for part in text.split(":") if part.strip()]
    if not parts:
        return 0
    try:
        total = 0
        for idx, part in enumerate(reversed(parts)):
            total += int(part) * (60**idx)
        return max(0, total)
    except ValueError:
        return 0


def _detect_image_ext(data: bytes, mime: Optional[str] = None) -> str:
    """
    -------------------------------------------------------
    Determine file extension from image MIME type or magic bytes.
    -------------------------------------------------------
    Parameters:
       data - raw binary payload (bytes)
       mime - optional MIME type string (Optional[str])
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    if mime:
        ext = _IMAGE_MIME_EXTENSIONS.get(mime.strip().lower())
        if ext:
            return ext

    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    return ".jpg"


def _coerce_tag_values(raw_val: Any) -> list[str]:
    """
    -------------------------------------------------------
    Flatten a mutagen tag object or sequence into cleaned strings.
    -------------------------------------------------------
    Parameters:
       raw_val - raw tag value to normalize (Any)
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    if raw_val is None:
        return []
    if hasattr(raw_val, "text"):
        raw_val = raw_val.text
    items = raw_val if isinstance(raw_val, (list, tuple)) else [raw_val]
    result: list[str] = []
    for item in items:
        if isinstance(item, bytes):
            text = item.decode("utf-8", errors="ignore").strip()
        else:
            text = str(item).strip()
        if text:
            result.append(text)
    return result


def _extract_tag_strings(tags: Any, keys: tuple[str, ...]) -> list[str]:
    """
    -------------------------------------------------------
    Look up the first non-empty tag list across candidate tag keys.
    -------------------------------------------------------
    Parameters:
       tags - tags (Any)
       keys - keys (tuple[str, ...])
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    if not tags:
        return []

    lower_index: dict[str, Any] = {}
    if hasattr(tags, "keys"):
        for k in tags.keys():
            lower_index[str(k).lower()] = tags[k]

    for key in keys:
        val = None
        if hasattr(tags, "get"):
            val = tags.get(key)
        if val is None:
            val = lower_index.get(key.lower())
        cleaned = _coerce_tag_values(val)
        if cleaned:
            return cleaned
    return []


def _extract_embedded_cover(audio: Any) -> tuple[Optional[bytes], Optional[str]]:
    """
    -------------------------------------------------------
    Extract embedded cover art bytes and extension from mutagen audio objects.
    -------------------------------------------------------
    Parameters:
       audio - uploaded audio file (Any)
    Returns:
       result - returned value (tuple[Optional[bytes], Optional[str]])
    -------------------------------------------------------
    """
    if audio is None:
        return None, None

    pictures = getattr(audio, "pictures", None)
    if pictures:
        chosen = next((p for p in pictures if getattr(p, "type", None) == 3 and getattr(p, "data", None)), None)
        if chosen is None:
            chosen = next((p for p in pictures if getattr(p, "data", None)), None)
        if chosen is not None:
            data = bytes(chosen.data)
            return data, _detect_image_ext(data, getattr(chosen, "mime", None))

    tags = getattr(audio, "tags", None)
    if not tags:
        return None, None

    if hasattr(tags, "getall"):
        apics = tags.getall("APIC")
        if apics:
            chosen = next((f for f in apics if getattr(f, "type", None) == 3 and getattr(f, "data", None)), None)
            if chosen is None:
                chosen = next((f for f in apics if getattr(f, "data", None)), None)
            if chosen is not None:
                data = bytes(chosen.data)
                return data, _detect_image_ext(data, getattr(chosen, "mime", None))

    covr = tags.get("covr") if hasattr(tags, "get") else None
    if covr:
        first_cover = covr[0]
        data = bytes(first_cover)
        if data:
            fmt = getattr(first_cover, "imageformat", None)
            mime = "image/png" if fmt == 14 else ("image/jpeg" if fmt == 13 else None)
            return data, _detect_image_ext(data, mime)

    raw_block_pics = tags.get("metadata_block_picture") if hasattr(tags, "get") else None
    if raw_block_pics:
        for encoded in raw_block_pics:
            try:
                pic = Picture(base64.b64decode(encoded))
                if pic.data:
                    data = bytes(pic.data)
                    return data, _detect_image_ext(data, getattr(pic, "mime", None))
            except Exception:
                continue

    return None, None


def _parse_mutagen_metadata(audio_bytes: bytes) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Read lightweight container/tag metadata with mutagen, ignoring parse failures.
    -------------------------------------------------------
    Parameters:
       audio_bytes - raw audio file bytes (bytes)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    result: dict[str, Any] = {
        "title": None,
        "artists": [],
        "album": None,
        "duration": 0,
        "sampling_rate": 0,
        "release_date": "",
        "description": None,
        "cover_bytes": None,
        "cover_ext": None,
    }
    if not audio_bytes:
        return result

    try:
        audio = mutagen.File(io.BytesIO(audio_bytes))
        if audio is None:
            return result

        info = getattr(audio, "info", None)
        if info is not None:
            length = getattr(info, "length", None)
            if length:
                result["duration"] = max(0, int(round(float(length))))
            sample_rate = getattr(info, "sample_rate", None)
            if sample_rate:
                result["sampling_rate"] = max(0, int(sample_rate))

        tags = getattr(audio, "tags", None)
        titles = _extract_tag_strings(tags, ("title", "TIT2", "\xa9nam"))
        if titles:
            result["title"] = titles[0]

        artists = _extract_tag_strings(
            tags, ("artist", "TPE1", "\xa9ART", "albumartist", "TPE2", "aART")
        )
        if artists:
            result["artists"] = artists

        albums = _extract_tag_strings(tags, ("album", "TALB", "\xa9alb"))
        if albums:
            result["album"] = albums[0]

        dates = _extract_tag_strings(tags, ("date", "TDRC", "TYER", "\xa9day"))
        if dates:
            result["release_date"] = normalize_release_date(dates[0])

        descs = _extract_tag_strings(tags, ("description", "desc", "comment", "COMM", "\xa9cmt"))
        if descs:
            result["description"] = descs[0]

        cover_bytes, cover_ext = _extract_embedded_cover(audio)
        result["cover_bytes"] = cover_bytes
        result["cover_ext"] = cover_ext
    except Exception:
        return result
    return result


def _parse_info_json(info_json_bytes: Optional[bytes]) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Parse optional yt-dlp/catalog .info.json bytes into normalized metadata overrides.
    -------------------------------------------------------
    Parameters:
       info_json_bytes - info json bytes (Optional[bytes])
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    if not info_json_bytes or not info_json_bytes.strip():
        return {}

    try:
        raw = json.loads(info_json_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid .info.json payload: {exc}") from exc

    if not isinstance(raw, dict):
        raise ValueError(".info.json payload must be a JSON object")

    parsed: dict[str, Any] = {}
    if isinstance(raw.get("title"), str) and raw["title"].strip():
        parsed["title"] = raw["title"].strip()

    raw_artists = raw.get("artists")
    artists: list[str] = []
    if isinstance(raw_artists, list):
        artists = [
            str(item).strip()
            for item in raw_artists
            if item is not None and str(item).strip()
        ]
    elif isinstance(raw_artists, str) and raw_artists.strip():
        artists = [raw_artists.strip()]
    if not artists:
        for fallback_key in ("artist", "uploader", "channel", "creator"):
            val = raw.get(fallback_key)
            if isinstance(val, str) and val.strip():
                artists = [val.strip()]
                break
    if artists:
        parsed["artists"] = artists

    if isinstance(raw.get("album"), str) and raw["album"].strip():
        parsed["album"] = raw["album"].strip()

    duration = _parse_duration_seconds(raw.get("duration"))
    if duration <= 0:
        duration = _parse_duration_seconds(raw.get("duration_string"))
    if duration > 0:
        parsed["duration"] = duration

    release_date = normalize_release_date(raw.get("release_date") or raw.get("upload_date"))
    if release_date:
        parsed["release_date"] = release_date

    if raw.get("age_limit") is not None:
        try:
            parsed["explicit"] = int(raw["age_limit"]) > 0
        except (TypeError, ValueError):
            pass
    elif "explicit" in raw and raw["explicit"] is not None:
        parsed["explicit"] = bool(raw["explicit"])

    if isinstance(raw.get("thumbnail"), str) and raw["thumbnail"].strip():
        parsed["cover_art_url"] = raw["thumbnail"].strip()

    if isinstance(raw.get("description"), str) and raw["description"].strip():
        parsed["description"] = raw["description"].strip()

    if raw.get("id") is not None:
        info_id = str(raw["id"]).strip()
        if info_id:
            parsed["info_id"] = info_id

    return parsed


def extract_audio_metadata(
    filename: str,
    audio_bytes: bytes,
    info_json_bytes: Optional[bytes] = None,
) -> ExtractedAudioTags:
    """
    -------------------------------------------------------
    Extract normalized song tags from audio bytes (mutagen) and optional .info.json.
    -------------------------------------------------------
    Parameters:
       filename - original filename with extension (str)
       audio_bytes - raw audio file bytes (bytes)
       info_json_bytes - info json bytes (Optional[bytes])
    Returns:
       result - returned value (ExtractedAudioTags)
    -------------------------------------------------------
    """
    clean_name = posixpath.basename((filename or "").replace("\\", "/"))
    fallback_title = posixpath.splitext(clean_name)[0].strip() or "Untitled"

    tag_data = _parse_mutagen_metadata(audio_bytes)
    info_data = _parse_info_json(info_json_bytes)

    return ExtractedAudioTags(
        title=info_data.get("title") or tag_data.get("title") or fallback_title,
        artists=info_data.get("artists") or tag_data.get("artists") or [],
        album=info_data.get("album") or tag_data.get("album"),
        duration=info_data.get("duration") or tag_data.get("duration") or 0,
        sampling_rate=tag_data.get("sampling_rate") or 0,
        release_date=info_data.get("release_date") or tag_data.get("release_date") or "",
        explicit=bool(info_data.get("explicit", False)),
        description=info_data.get("description") or tag_data.get("description"),
        cover_art_url=info_data.get("cover_art_url"),
        cover_bytes=tag_data.get("cover_bytes"),
        cover_ext=tag_data.get("cover_ext"),
        info_id=info_data.get("info_id"),
    )
