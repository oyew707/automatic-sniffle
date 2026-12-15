# Phase 1 Design Spec: Backend, Offline Queue DB & Raspberry Pi Infra

**Date:** 2026-12-15  
**Branch / Worktree:** `feat/pi-queue-mobile` (`.worktrees/pi-queue-mobile`)  
**Scope:** Phase 1 of 3 (Phase 2: Web Admin & AI Generated UI; Phase 3: iOS Mobile App)

---

## 1. Goals & Constraints

1. **Raspberry Pi–ready server stack:** Remove MongoDB, Postgres, and Garage containers from this repository's Docker Compose (moving shared DB/S3 infrastructure into a separate homelab repo) and strip heavy ML dependencies (`torch`, `transformers`, `mlx-whisper`, `librosa`) out of the Pi API container.
2. **Release all music to signed-in users:** Remove the `admin` / `royalty-free` gate on audio streaming while requiring Clerk authentication to stream. Upgrade streaming to HTTP `Range` (`206 Partial Content`) with MIME-type detection so both Web and iOS `AVQueuePlayer` start immediately and preload next tracks without noticeable gaps.
3. **Database separation & renaming:** Stop defaulting the application database to `"postgres"`. Use one external PostgreSQL server hosting two logical databases:
   - `POSTGRES_DB` (default `automatic_sniffle`): Sniffle's relational + `JSONB` catalog and user state.
   - `QUEUE_DB` (default `homelab_queue`): A generic, multi-app offline processing queue database.
4. **Granular offline enrichment & AI music generation:**
   - Detect missing song enrichments (`get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`) and enqueue one independent, deduplicated job per missing item directly from the backend into `homelab_queue`.
   - Support profile-tagged AI music generation (`generate_song` from a user's `mood`, plus chained `generate_cover_art`), attributing generated tracks to a dedicated system artist (`Sniffle AI`) and recording the requesting user in `songs.meta`.
5. **Admin song management API:** Provide admin-gated endpoints for single upload, batch folder upload (matching `populate_music_catalog.py`'s audio + `.info.json` convention), metadata editing, deletion, enrichment health inspection, and manual re-queueing.
6. **Capable-machine Worker CLI:** Provide a standalone worker CLI in this repo that runs on a more capable machine when idle, claiming jobs from `homelab_queue`, executing local ML models for enrichment, invoking a configurable `audio.cpp` command for Stable Audio lo-fi generation, and optionally running a cover-art generation hook.

---

## 2. Infrastructure & Dependency Split

### 2.1 Docker & Environment Cleanup
- **`docker/compose.yaml`:** Remove `nosql` (MongoDB), `reldb` (PostgreSQL), and `objstore` (Garage) services. Keep only `server` and `frontend`.
  - Pass external connection env vars to `server`: `RELDB_HOST`, `RELDB_PORT`, `RELDB_USER`, `RELDB_PASS`, `POSTGRES_DB` (default `automatic_sniffle`), `QUEUE_DB` (default `homelab_queue`), `OBJSTORE_HOST`, `OBJSTORE_PORT`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`, `S3_BUCKET_NAME` (default `music-catalog`), `CLERK_SECRET_KEY`, `ADMIN_USER_IDS`, `APP_HOST`, `APP_PORT`.
  - Configure `extra_hosts: ["host.docker.internal:host-gateway"]` on `server` so containers on a Raspberry Pi can reach the shared infra stack whether bound to the host or an external Docker network.
- **`docker/dockerfile`:**
  - Base on `python:3.12-slim` (ARM64/AMD64 multi-arch, much smaller than `python:latest` on a Raspberry Pi).
  - Remove `NOSQLDB_USER` / `NOSQLDB_PASS` build args and env vars.
  - Install only lightweight `requirements.txt` (do not bake `app/models/` or PyTorch into the Pi image).
- **Remove MongoDB code:** Delete `get_mongo_conn`, `MONGO_HOST`, `MONGO_PORT`, and `pymongo` import from `app/db/conn.py`.
- **Add `.env.example`:** Document all required and optional environment variables for Pi server, Frontend, and capable-machine Worker CLI (never committing real secrets).

### 2.2 Python Dependencies Split
- **`requirements.txt` (Raspberry Pi API server — lightweight, ARM64-safe):**
  - `fastapi[standard]`, `sqlmodel`, `psycopg2-binary`, `boto3`, `numpy`, `mutagen`, `python-dotenv`, `clerk-backend-api`, `python-multipart`, `requests`.
- **`requirements-worker.txt` (Capable machine ML worker & tests):**
  - `-r requirements.txt`
  - `torch`, `torchaudio`, `transformers`, `accelerate`, `librosa`, `soundfile`, `scikit-learn`, `faster-whisper`, `tqdm`, `pandas`, `moto`, `docker`.
  - Optional Apple Silicon note: `mlx-whisper` documented as optional Mac-only install (`pip install mlx-whisper`).

### 2.3 Lightweight Server Runtime Refactors
- **`app/utils/recommendations.py`:**
  - Replace PyTorch math in `content_based_recommendation()` with pure **NumPy** (identical scaled dot-product cross-attention, softmax, Gumbel noise sampling, and top-k selection).
  - Move `torch`, `torchaudio`, and `transformers` imports inside `get_audio_embedding()` (lazy imports) so importing `recommendations.py` in FastAPI never requires PyTorch.
- **`app/utils/lyrics_generator.py`:**
  - Lazy-import `mlx_whisper` and `faster_whisper` inside `get_lyrics()` (fixing Metal GPU crashes on import in headless/sandboxed environments and fixing the dead-code `faster_whisper` fallback bug).
- **Table initialization (`app/setup_app.py`):**
  - Remove import-time `ensure_table_exists(...)` calls from `playlist_repo.py` and `user_repo.py`.
  - Initialize application tables and queue table in FastAPI's `lifespan` startup hook (best-effort with warning logs if DB is temporarily unreachable) and explicitly in CLI entry points.

---

## 3. Database Architecture & Schemas

### 3.1 App Database (`POSTGRES_DB`, default `automatic_sniffle`)
- Update `app/db/conn.py` defaults (`get_postgres_conn`, `get_postgres_engine`) from `"postgres"` to `os.getenv("POSTGRES_DB", "automatic_sniffle")`.
- Update `app/db/repository/base_db.py` `POST_DB` default to `"automatic_sniffle"` and support dynamic env lookup so tests can patch cleanly.

#### Dedicated AI Artist Convention
- Reserve a system artist in `artists`:
  - `username = "sniffle-ai"`
  - `name = "Sniffle AI"`
  - Helper `get_or_create_ai_artist()` ensures this artist exists when inserting generated tracks.
- Players (Web & iOS) identify AI-generated tracks by checking whether the song's artists include `"Sniffle AI"` (or `meta.generated_for_user_id` is non-null). Clicking the artist navigates to a real artist page showing the AI catalog.

#### `SongMetadata` JSONB Extensions (`app/db/schema.py`)
Keep all existing fields backwards-compatible and add optional fields (stored inside `songs.meta` JSONB, no destructive migration needed):
```python
class SongMetadata(BaseModel):
    duration: int = 0
    release_date: str = ""
    explicit: bool = False
    bpm: int = 0
    key: str = ""
    sampling_rate: int = 0
    album: Optional[str] = None
    genres: Optional[list[str]] = []
    cover_art: Optional[str] = None
    lyrics: Optional[dict] = None
    description: Optional[str] = None
    object_file: Optional[str] = None
    # New optional fields for AI-generated tracks
    generated_for_user_id: Optional[str] = None   # Raw Clerk user ID
    generation_mood: Optional[str] = None         # Mood prompt entered by user
    generation_model: Optional[str] = None        # e.g. "stable-audio-open"
```
- **Lyrics shape normalization:** Store lyrics as `{"text": str, "chunks": [{"time": float, "start": float, "end": float, "text": str}]}` while still accepting legacy `{"text": str, "timestamped": [...]}` when reading, so existing DB rows and the frontend's `meta.lyrics.chunks` work seamlessly.

### 3.2 Generic Offline Queue Integration (`QUEUE_DB`, default `homelab_queue`)

Because a separate homelab repo/package is being developed in parallel for generic queue `enqueue` / `dequeue` functionality, Sniffle will **not** hard-code queue storage internals across routers or workers. Instead, create a thin, swappable adapter layer in **`app/queue/`**:

- **`app/queue/protocol.py`**: Minimal `QueueBackend` protocol (`enqueue`, `claim_next`, `complete`, `fail`, `list_jobs`) and `QueueJob` / `EnqueueResult` dataclasses.
- **`app/queue/adapter.py`**: Default implementation (`PostgresQueueAdapter`) backed by `QUEUE_DB` (`homelab_queue.jobs`) so Sniffle works and can be tested immediately, with a factory `get_queue_backend()` that can be pointed directly at the external homelab queue package (e.g. via a single adapter class wrapping its `enqueue`/`dequeue` functions) without changing any Sniffle router, repository, or worker code.
- **`app/queue/sniffle_tasks.py`**: Sniffle-specific task names, payloads, missing-enrichment detector, and helper functions (`enqueue_missing_tasks_for_song`, `enqueue_song_generation`, `enqueue_cover_art_generation`).

#### Expected Queue Schema (`jobs` in `homelab_queue` for fallback adapter)
```sql
CREATE TABLE IF NOT EXISTS jobs (
    job_id        UUID PRIMARY KEY,
    app_name      TEXT NOT NULL,
    task_type     TEXT NOT NULL,
    dedupe_key    TEXT,
    payload       JSONB NOT NULL DEFAULT '{}'::jsonb,
    status        TEXT NOT NULL DEFAULT 'pending',
    priority      INTEGER NOT NULL DEFAULT 0,
    attempts      INTEGER NOT NULL DEFAULT 0,
    max_attempts  INTEGER NOT NULL DEFAULT 3,
    worker_id     TEXT,
    result        JSONB,
    error         TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at    TIMESTAMPTZ,
    completed_at  TIMESTAMPTZ,
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_jobs_claim
    ON jobs (status, priority DESC, created_at ASC);

CREATE INDEX IF NOT EXISTS idx_jobs_app_task
    ON jobs (app_name, task_type, status);

CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_active_dedupe
    ON jobs (app_name, dedupe_key)
    WHERE dedupe_key IS NOT NULL AND status IN ('pending', 'processing');
```

#### `QueueBackend` Protocol Methods
- `enqueue(app_name, task_type, payload, dedupe_key=None, priority=0, max_attempts=3) -> EnqueueResult` — Deduplicates active `(app_name, dedupe_key)` jobs; returns `{ job, created }`.
- `claim_next(worker_id, app_name=None, task_types=None) -> Optional[QueueJob]` — Atomically claims the highest-priority oldest `pending` job (`FOR UPDATE SKIP LOCKED` in Postgres).
- `complete(job_id, result=None) -> Optional[QueueJob]` — Marks `status='completed'`, stores `result` JSONB.
- `fail(job_id, error, retry=True) -> Optional[QueueJob]` — Re-queues as `pending` while `attempts < max_attempts` (when `retry=True`), else marks `failed`.
- `list_jobs(app_name=None, task_types=None, statuses=None, payload_filter=None, limit=100) -> list[QueueJob]` — Used by `GET /api/songs/generated` (pending user generation jobs) and `GET /api/admin/songs` (active enrichment statuses).

#### Sniffle Task Types (`app_name = "automatic_sniffle"`)

| `task_type` | `dedupe_key` | Default `priority` | `payload` |
|---|---|---|---|
| `get_embedding` | `get_embedding:<song_id>` | `10` | `{"song_id": "<uuid>"}` |
| `get_genre` | `get_genre:<song_id>` | `10` | `{"song_id": "<uuid>"}` |
| `get_lyrics` | `get_lyrics:<song_id>` | `10` | `{"song_id": "<uuid>"}` |
| `get_audio_features` | `get_audio_features:<song_id>` | `15` | `{"song_id": "<uuid>"}` |
| `generate_song` | `generate_song:<job_id>` | `50` | `{"user_id": "<clerk_id>", "mood": "<str>", "duration_seconds": <int|null>}` |
| `generate_cover_art` | `generate_cover_art:<song_id>` | `25` | `{"song_id": "<uuid>", "mood": "<str>", "title": "<str>"}` |

---

## 4. Access Control, Streaming & Enrichment Detection

### 4.1 Auth & Clerk User Normalization (`app/server/security.py`)
- **`verify_request(request)`:** Authenticates Clerk tokens via `Authorization: Bearer <token>` header or Clerk session cookie. Also accepts an optional `?token=<jwt>` query param on `/api/stream/{song_id}` specifically so HTML `<audio src="...">` elements can authenticate when needed (verifying the token through Clerk's JWT verifier). Populates:
  - `request.state.user_id` (raw Clerk `sub` string, or `None`)
  - `request.state.user_uuid` (deterministic UUID via `normalize_user_id(user_id)`: valid UUIDs kept as-is; Clerk strings hashed with `uuid.uuid5(SNIFFLE_USER_NAMESPACE, raw_id)`)
  - `request.state.user_role` (from JWT payload `role` or Clerk `user.public_metadata.get("role")`)
  - `request.state.is_admin` (`user_role == "admin"` OR `user_id in ADMIN_USER_IDS`)
  - `request.state.user_name` and `request.state.full_name`
- **`require_auth(request)`:** FastAPI dependency ensuring `request.state.user_id is not None` (`401 Unauthorized` otherwise).
- **`require_admin(request)`:** FastAPI dependency ensuring `request.state.is_admin is True` (`401` if unauthenticated, `403 Forbidden` if signed in without admin access).
- **Clerk user caching:** Cache `clerk_client.users.get_user(sub)` in a short TTL cache (e.g. 5 min) so repeated HTTP Range requests while streaming/scrubbing don't hammer the Clerk API on every byte chunk.

### 4.2 Streaming (`GET /api/stream/{song_id}`)
- **Auth:** Requires signed-in user (`Depends(require_auth)`). **No admin or royalty-free license check** — remove that check from `app/db/repository/storage.py`.
- **HTTP Range / Partial Content (`206`):**
  - Read `object_file` from song metadata and call `s3.head_object` for `ContentLength` (and determine MIME type by extension: `.flac` → `audio/flac`, `.mp3` → `audio/mpeg`, `.wav` → `audio/wav`, `.m4a` → `audio/mp4`, fallback `application/octet-stream`).
  - If `Range: bytes=<start>-<end>` header is present:
    - Parse byte range (defaulting open-ended `bytes=0-` to a reasonable chunk or full remaining stream via `StreamingResponse` yielding S3 body chunks, e.g. 64KB chunks).
    - Fetch `s3.get_object(Bucket=..., Key=..., Range=f"bytes={start}-{end}")`.
    - Return `206 Partial Content` with `Content-Range`, `Accept-Ranges: bytes`, `Content-Length`, `Content-Type`, `Cache-Control: private, max-age=31536000`.
  - If no `Range` header: stream the object via `StreamingResponse` with `Accept-Ranges: bytes` and `Content-Length` (no longer buffering the entire FLAC into RAM).
- **Listen tracking:** Only call `track_user_listen(...)` on initial playback (no `Range` header or `Range` starting at byte `0`) so scrubbing doesn't inflate listen counts.
- **Missing-enrichment auto-enqueue:** Best-effort check on initial stream/metadata fetch (wrapped in `try/except` so queue errors never disrupt playback).

### 4.3 Missing-Enrichment Detector (`app/queue/sniffle_tasks.py`)
Given a `Song` and its optional `Embed` vector, determine which tasks are missing:
- **`get_embedding`:** No row in `embeddings` for `(song_id, "mert")`, OR vector is empty, OR all values are `0.0` (catching `[0]*1024` fallback rows from `populate_music_catalog.py`).
- **`get_genre`:** `meta.genres` is `None` or empty `[]`.
- **`get_lyrics`:** `meta.lyrics` is `None`, or `meta.lyrics.get("text", "").strip() == ""` (note: skip auto-enqueuing `get_lyrics` for instrumental AI-generated lo-fi tracks attributed to `Sniffle AI`, unless explicitly requested via Admin requeue).
- **`get_audio_features`:** `meta.bpm <= 0` or `not meta.key` or `meta.sampling_rate <= 0`.

Helper `enqueue_missing_tasks_for_song(song, embedding_vector=None, include_lyrics_for_ai=False) -> list[str]` enqueues one separate deduplicated job per missing task and returns the list of task types enqueued.

### 4.4 Playlist Repository Fixes (`app/db/repository/playlist_repo.py`)
- Keep private playlist owner/public access checks intact (normalizing `user_id` via `normalize_user_id`).
- Remove the shadowed duplicate `add_song_to_playlist` definition (lines 168–216).
- Fix `conn.execute(...)` → `cursor.execute(...)` bug in `delete_playlist` (line 567).

---

## 5. Backend API Endpoints

### 5.1 Updated Public / Authenticated Endpoints
- **`GET /api/songs`**: Extend index rows (backwards-compatibly) to include `cover_art`, `duration`, `genres`, `ai_generated` (derived from `Sniffle AI` artist membership), and `generated_for_user_id`.
- **`GET /api/song/{song_id}/metadata`**: Return song metadata (with normalized `lyrics.chunks`), and trigger best-effort `enqueue_missing_tasks_for_song()`.
- **`POST /api/songs/generate`** (`require_auth`):
  - Body: `{ "mood": str, "duration_seconds": Optional[int] = None }` (`mood` non-empty, max 500 chars; `duration_seconds` if supplied clamped 5–180).
  - Enqueues a `generate_song` job into `homelab_queue` (priority `50`, payload `{ user_id, mood, duration_seconds }`).
  - Returns `202 Accepted` with `{ job_id, status, mood, duration_seconds, created_at }`.
- **`GET /api/songs/generated`** (`require_auth`):
  - Queries `songs` where `meta->>'generated_for_user_id' = <user_id>` (ordered newest first), joined with artist names.
  - Queries active/recent `generate_song` jobs from `homelab_queue` for `<user_id>` (status `pending`, `processing`, or recent `failed`).
  - Returns `{ "songs": [...], "jobs": [...] }`.
- **`GET /api/songs/{song_id}/cover`** (optional helper for S3-hosted cover art): Streams cover image bytes from Garage S3 if `meta.cover_art` points to an internal S3 key (e.g. `s3://covers/...` or `/api/songs/{song_id}/cover`), allowing both external URLs and S3-stored custom/generated cover art to work seamlessly.

### 5.2 Admin Catalog Endpoints (`app/server/router/admin.py`, all `Depends(require_admin)`)
- **`GET /api/admin/me`**: Returns `{ "is_admin": true, "user_id": ... }` so the Web frontend knows whether to display the Admin navigation link.
- **`GET /api/admin/songs`**: Returns all songs with artist names, metadata summary, `is_ai_generated`, enrichment booleans (`has_embedding`, `has_genres`, `has_lyrics`, `has_audio_features`), and any active queue tasks (`pending_tasks: list[str]`).
- **`POST /api/admin/songs`** (Single Upload, `multipart/form-data`):
  - Accepts `audio_file: UploadFile`, optional `cover_file: UploadFile`, optional `info_json: UploadFile`, and optional form overrides (`title`, `artists` comma-separated, `album`, `release_date`, `explicit`, `genres` comma-separated, `description`).
  - Validates extension (`.flac`, `.mp3`, `.wav`, `.m4a`).
  - Extracts duration/title/artist/album/embedded cover via lightweight `mutagen` (and `.info.json` if supplied, matching `populate_music_catalog.py` fields).
  - Uploads audio (and cover art if provided/extracted) to Garage S3, upserts artists/album/song in Postgres (without inserting a fake `[0]*1024` embedding!), and enqueues `get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`.
  - Returns `201 Created` with the created song and `enqueued_tasks`.
- **`POST /api/admin/songs/batch`** (Batch Folder Upload, `multipart/form-data`):
  - Accepts `files: list[UploadFile]` (browser folder picker or multi-select of audio files + optional matching `<basename>.info.json` and cover images).
  - Pairs each audio file with its matching `.info.json` by basename (same logic as `populate_music_catalog.py`), processes each track independently so one bad file doesn't abort the batch, uploads to Garage S3, inserts DB records, and enqueues the 4 enrichment tasks per song.
  - Returns `201 Created` with `{ "succeeded": [...], "failed": [...] }`.
- **`PATCH /api/admin/songs/{song_id}`**:
  - Updates `title`, `artists` (resolving/creating artist records), `album` (resolving/creating album playlist), `release_date`, `explicit`, `genres`, `description`, `cover_art`. Clears `get_song` cache and returns updated song.
- **`DELETE /api/admin/songs/{song_id}`**:
  - Deletes rows from `playlist_songs`, `user_likes`, `user_listens`, `embeddings`, and `songs`, and deletes `meta.object_file` (and S3 cover art if internal) from Garage S3. Clears `get_song` cache.
- **`POST /api/admin/songs/{song_id}/requeue`**:
  - Body: `{ "tasks": Optional[list[str]] = None }` (if omitted, enqueues all missing tasks; if specified, force-enqueues those specific tasks such as `["get_lyrics", "generate_cover_art"]`).
- **`POST /api/admin/songs/scan-missing`**:
  - Scans all rows in `songs` + `embeddings` and enqueues missing tasks across the whole catalog. Returns `{ "songs_scanned": int, "jobs_enqueued": int, "by_task": {...} }`.

---

## 6. Unified Capable-Machine Worker CLI (`app/worker/`)

Runs on your capable machine whenever it isn't busy hosting local models:
```bash
# Process all currently queued jobs and exit
python -m app.worker.cli --once

# Poll every 30 seconds
python -m app.worker.cli --poll 30

# Filter to specific tasks
python -m app.worker.cli --once --tasks get_embedding,get_genre,get_lyrics

# Scan DB for missing enrichments from CLI (same detector as Admin endpoint)
python -m app.worker.cli --scan-missing
```

### Task Handlers (`app/worker/handlers.py`)
1. **`get_embedding`:** Downloads song audio from Garage S3 to a temp file, runs `get_audio_embedding([tmp_path])`, upserts `(song_id, "mert", vector)` into `embeddings`.
2. **`get_genre`:** Downloads audio from Garage S3, runs `get_genre([tmp_path])`, updates `songs.meta["genres"]`.
3. **`get_lyrics`:** Downloads audio from Garage S3, runs `get_lyrics([tmp_path])`, updates `songs.meta["lyrics"]` (normalized `{ "text": ..., "chunks": [...] }`).
4. **`get_audio_features`:** Downloads audio from Garage S3, runs `librosa` to extract `bpm`, `key`, `sampling_rate`, and `duration` (if missing), updates `songs.meta`.
5. **`generate_song`:**
   - Reads `AUDIO_CPP_CMD` env var template (e.g., `audio-cli --prompt "{mood}" --seconds-total {duration} --output "{output_path}"`; placeholders `{mood}`, `{duration}`, `{output_path}`, `{seed}` safely substituted via `shlex`—never `shell=True` injection).
   - Verifies output audio file exists (`.wav` / `.flac` / `.mp3`), extracts `duration`, `bpm`, `key`, `sampling_rate` with `librosa` (or `mutagen` fallback).
   - Uploads audio to Garage S3 under `generated/<song_id><ext>`.
   - Gets/creates the `Sniffle AI` artist, generates a clean track title from the mood (e.g. concise title-cased mood snippet), and inserts the `Song` with `meta.generated_for_user_id = user_id`, `meta.generation_mood = mood`, `meta.generation_model = AUDIO_CPP_MODEL_NAME`.
   - Enqueues `get_embedding`, `get_genre`, and `generate_cover_art` for the newly created song.
   - Returns `{ "song_id": str(song_id), "title": title }` in job `result`.
6. **`generate_cover_art`:**
   - Reads `COVER_ART_CMD` env var template (e.g., `python my_cover_gen.py --prompt "{prompt}" --output "{output_path}"`). If `COVER_ART_CMD` is not configured, fails gracefully with a clear configuration message (or marks retryable once configured).
   - Uploads generated PNG/JPG to Garage S3 under `covers/<song_id>.png` and updates `songs.meta["cover_art"] = f"/api/songs/{song_id}/cover"`.

### `populate_music_catalog.py` Update
- When running `python -m app.utils.populate_music_catalog`, if any individual model (`get_genre`, `get_lyrics`, `get_audio_embedding`) raises an error or returns empty, **do not insert `[0]*1024` dummy embeddings**; instead, insert the song and enqueue the corresponding granular task(s) (`get_genre`, `get_lyrics`, `get_embedding`) into `homelab_queue` (best-effort if queue DB is reachable).

---

## 7. Testing & Verification Strategy (Low-RAM / No-Docker Friendly)

All Phase 1 tests run fast and with minimal RAM on this laptop—**no Docker containers, no live Postgres/Garage instances, and no PyTorch/ML model weights loaded**:
1. **Queue adapter & task detector tests (`app/test/test_queue_adapter.py`):** Test the `QueueBackend` protocol / `PostgresQueueAdapter` SQL & retry logic (with mocked DB cursor), plus missing-enrichment task detection (including all-zero `[0]*1024` embeddings, skipping lyrics for `Sniffle AI` tracks, and granular per-task deduplication keys).
2. **Streaming & access control tests (`app/test/test_streaming_and_auth.py`):** Use FastAPI `TestClient` + mocked S3 (`moto`) to verify:
   - Unauthenticated stream returns `401`.
   - Signed-in non-admin user can stream ANY song (no royalty-free/admin check).
   - `Range: bytes=0-1023` returns `206 Partial Content` with exact `Content-Range`, `Accept-Ranges: bytes`, and correct byte slice.
   - MIME type matches `.flac`, `.mp3`, `.wav`, `.m4a`.
   - Clerk `user_2...` IDs normalize deterministically to valid UUIDs.
   - Non-admin user receives `403` on `/api/admin/*`; admin user (via Clerk role or `ADMIN_USER_IDS`) succeeds.
3. **Admin & AI generation API tests (`app/test/test_admin_and_generate.py`):** Test single upload, batch folder upload pairing `.flac` + `.info.json`, metadata edit, delete (Postgres + S3 cleanup), `scan-missing`, `POST /api/songs/generate`, and `GET /api/songs/generated`.
4. **Worker CLI handler tests (`app/test/test_worker_cli.py`):** Test each of the 6 handlers (`get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`, `generate_song` with a lightweight fake `AUDIO_CPP_CMD` shell script, and `generate_cover_art` with a fake `COVER_ART_CMD` script) end-to-end against `moto` S3 and mocked DB repos (mocking ML model functions so zero weights are loaded in RAM).
5. **Existing tests:** Ensure `test_song_ordering.py` and `test_pop_script.py` pass cleanly (with `test_pop_script.py` fixed for headless/sandboxed runs via lazy `mlx_whisper` import).
