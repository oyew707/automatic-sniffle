# Phase 1: Backend, Homelab Queue & Raspberry Pi Infra Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use subagent-driven-development (recommended) or executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Refactor the Automatic Sniffle backend for Raspberry Pi deployment with shared `oyew707/homelab` Postgres/Garage/Queue services, open signed-in HTTP Range streaming, granular missing-enrichment and AI generation queueing (`homelab-queue`), Admin catalog management endpoints, and a capable-machine Worker CLI.

**Architecture:** FastAPI serves a lightweight ARM64-compatible API (pure NumPy recommendations, `mutagen` tag reading, S3 byte-range streaming) against the external shared PostgreSQL (`automatic_sniffle` DB) and Garage S3 services from `oyew707/homelab`. Offline ML enrichment (`get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`) and AI lo-fi generation (`generate_song`, `generate_cover_art`) are enqueued directly via `homelab_queue.QueueClient` into the `queue` DB and processed asynchronously by `app/worker/cli.py` on a more capable machine.

**Tech Stack:** Python 3.12+, FastAPI, SQLModel, `psycopg2-binary` (app DB), `homelab-queue` (`psycopg[binary]`, `psycopg-pool`, Pydantic v2), `boto3`, `numpy`, `mutagen`, `clerk-backend-api`, `moto` (unit tests).

## Global Constraints

- Work strictly inside the isolated worktree `/Users/einsteinoyewole/PycharmProjects/automatic-sniffle/.worktrees/pi-queue-mobile` on branch `feat/pi-queue-mobile`; never modify `main`.
- Keep laptop RAM low: all automated tests run with zero Docker containers and zero ML model weight loading (use `unittest`, `FastAPI TestClient`, `moto`, and lightweight mocks).
- Use `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3` (or project venv with `homelab-queue` installed) to execute tests.
- Never default the app database to `"postgres"`; default `POSTGRES_DB` to `"automatic_sniffle"` and queue DB `QUEUE_DB_NAME` to `"queue"`.
- Remove MongoDB (`nosql`, `pymongo`, `get_mongo_conn`) and remove `reldb` + `objstore` containers from `docker/compose.yaml`.
- Require Clerk sign-in (`401` for guests) to stream audio, while removing all `admin` / `royalty-free` restrictions on streaming.
- Attribute AI-generated tracks to the dedicated system artist (`username="sniffle-ai"`, `name="Sniffle AI"`) and tag requesting users in `songs.meta["generated_for_user_id"]` and `songs.meta["generation_mood"]`.
- Use granular per-task queue jobs (`get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`, `generate_song`, `generate_cover_art`) via `homelab_queue.QueueClient` (`app_name="automatic_sniffle"`).
- Never use `shell=True` when invoking external worker commands (`AUDIO_CPP_CMD`, `COVER_ART_CMD`); substitute placeholders safely via `shlex.split`.

---

## File Structure Map

| File | Action | Responsibility |
|---|---|---|
| `docker/compose.yaml` | Modify | Keep only `server` and `frontend` wired to external homelab Postgres/Garage/Queue |
| `docker/dockerfile` | Modify | Slim `python:3.12-slim` image, remove `NOSQLDB_*`, install lightweight `requirements.txt` |
| `requirements.txt` | Modify | Lightweight Raspberry Pi server dependencies |
| `requirements-worker.txt` | Create | Capable-machine ML + audio worker & test dependencies |
| `.env.example` | Create | Documented env vars for Pi server, Frontend, and Worker CLI |
| `app/db/conn.py` | Modify | Remove MongoDB; default Postgres DB to `POSTGRES_DB` (`"automatic_sniffle"`) |
| `app/db/schema.py` | Modify | Extend `SongMetadata` with AI generation fields & `normalize_lyrics()` helper |
| `app/db/repository/__init__.py` | Create | Re-export repository functions (fixes broken `from app.db.repository import ...`) |
| `app/db/repository/base_db.py` | Modify | Default DB `"automatic_sniffle"`, add `normalize_user_id()` (Clerk ID → UUIDv5) |
| `app/db/repository/artist_repo.py` | Modify | Add `AI_ARTIST_USERNAME`, `AI_ARTIST_NAME`, `get_or_create_ai_artist()` |
| `app/db/repository/song_repo.py` | Modify | Optional embedding insert, `get_song_embedding`, `upsert_song_embedding`, `update_song`, `delete_song`, `get_generated_songs_for_user`, `get_all_songs_with_health`, enriched `get_all_songs_index` |
| `app/db/repository/playlist_repo.py` | Modify | Remove import-time `ensure_table_exists`, fix duplicate `add_song_to_playlist` and `conn.execute` typo, normalize Clerk IDs |
| `app/db/repository/user_repo.py` | Modify | Remove import-time `ensure_table_exists`, normalize Clerk IDs |
| `app/db/repository/storage.py` | Modify | Remove admin/royalty-free streaming gate; add S3 byte-range streaming, MIME helper, upload/delete/get_bytes |
| `app/utils/recommendations.py` | Modify | Pure NumPy `content_based_recommendation()`, lazy ML imports in `get_audio_embedding()` |
| `app/utils/lyrics_generator.py` | Modify | Lazy-import `mlx_whisper` / `faster_whisper` and fix dead-code fallback |
| `app/utils/audio_tags.py` | Create | Lightweight `mutagen` audio tag, embedded cover art, and `.info.json` parser for Pi uploads |
| `app/queue/__init__.py` | Create | Public exports for Sniffle queue client & task helpers |
| `app/queue/client.py` | Create | `homelab_queue.QueueClient` DSN builder and lifecycle factory |
| `app/queue/sniffle_tasks.py` | Create | Task constants, `detect_missing_tasks()`, enqueue helpers, user job & active song task queries |
| `app/server/security.py` | Modify | Clerk auth (Bearer/cookie/stream query token), TTL user cache, `user_uuid`, `require_auth`, `require_admin` |
| `app/server/schema.py` | Modify | Add AI generation & Admin request/response Pydantic schemas |
| `app/server/router/songs.py` | Modify | Signed-in HTTP Range streaming, cover art endpoint, missing-task auto-enqueue, `POST /api/songs/generate`, `GET /api/songs/generated` |
| `app/server/router/users.py` | Modify | Use `request.state.user_uuid` for Clerk ID safety |
| `app/server/router/playlists.py` | Modify | Use `request.state.user_uuid` for Clerk ID safety |
| `app/server/router/system.py` | Modify | Remove unused broken `Clerk` reference; add `/api/health` |
| `app/server/router/admin.py` | Create | Admin-gated song CRUD, single/batch upload, requeue, scan-missing endpoints |
| `app/setup_app.py` | Modify | Add FastAPI `lifespan` table/queue init and mount `admin_router` + `system_router` |
| `app/worker/__init__.py` | Create | Worker package marker |
| `app/worker/handlers.py` | Create | Handlers for all 6 queue tasks (`get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`, `generate_song`, `generate_cover_art`) |
| `app/worker/cli.py` | Create | CLI runner (`--once`, `--poll`, `--tasks`, `--scan-missing`, `--worker-id`) using `homelab_queue.QueueClient` |
| `app/utils/populate_music_catalog.py` | Modify | Enqueue granular tasks on model failure instead of writing `[0]*1024` dummy embeddings |

---

### Task 1: Raspberry Pi Infra, Dependency Split & Low-RAM Runtime Cleanup

**Files:**
- Modify: `docker/compose.yaml`
- Modify: `docker/dockerfile`
- Modify: `requirements.txt`
- Create: `requirements-worker.txt`
- Create: `.env.example`
- Modify: `app/db/conn.py`
- Modify: `app/db/repository/base_db.py`
- Create: `app/db/repository/__init__.py`
- Modify: `app/db/repository/playlist_repo.py`
- Modify: `app/db/repository/user_repo.py`
- Modify: `app/utils/recommendations.py`
- Modify: `app/utils/lyrics_generator.py`
- Modify: `app/server/router/system.py`
- Test: `app/test/test_pi_runtime.py`

**Interfaces:**
- Consumes: Existing `app/db/schema.py`, `app/db/repository/*`, `app/utils/logger.py`
- Produces:
  - `app.db.conn.DEFAULT_POSTGRES_DB = "automatic_sniffle"`
  - `app.db.conn.get_postgres_conn(db: Optional[str] = None)` (defaults to `POSTGRES_DB` env or `"automatic_sniffle"`)
  - `app.db.conn.get_postgres_engine(db: Optional[str] = None)`
  - `app.db.conn.get_s3_client()`
  - `app.db.repository.base_db.get_db_name() -> str`
  - `app.db.repository.__init__` re-exporting all repo functions
  - `app.utils.recommendations.content_based_recommendation(song_ids, top_k=5, prev_sessions=()) -> tuple[list[str], list[float]]` (pure NumPy, zero `torch` import)

- [ ] **Step 1: Write failing runtime & cleanup unit tests**

Create `app/test/test_pi_runtime.py`:
```python
"""Unit tests verifying Raspberry Pi lightweight runtime, DB defaults, and bug fixes."""

import inspect
import os
import sys
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4


class TestPiRuntimeAndCleanup(unittest.TestCase):
    def test_conn_has_no_mongo_and_defaults_to_automatic_sniffle(self):
        from app.db import conn

        self.assertFalse(hasattr(conn, "get_mongo_conn"))
        self.assertNotEqual(conn.DEFAULT_POSTGRES_DB, "postgres")
        self.assertEqual(conn.DEFAULT_POSTGRES_DB, "automatic_sniffle")

    def test_recommendations_runs_with_pure_numpy_without_importing_torch(self):
        # Ensure content_based_recommendation works with mocked embeddings and no torch
        from app.utils import recommendations

        s1, s2, s3 = str(uuid4()), str(uuid4()), str(uuid4())
        fake_embeddings = [
            {"song_id": s1, "vector": [1.0, 0.0, 0.0, 0.0]},
            {"song_id": s2, "vector": [0.95, 0.05, 0.0, 0.0]},
            {"song_id": s3, "vector": [0.0, 0.0, 1.0, 0.0]},
        ]
        with patch.object(recommendations, "get_all_embeddings", return_value=fake_embeddings):
            rec_ids, scores = recommendations.content_based_recommendation([s1], top_k=2)

        self.assertEqual(len(rec_ids), 2)
        self.assertNotIn(s1, rec_ids)
        self.assertEqual(set(rec_ids), {s2, s3})
        self.assertEqual(len(scores), 2)
        src = inspect.getsource(recommendations.content_based_recommendation)
        self.assertNotIn("torch.", src)

    def test_repository_package_exports_router_symbols(self):
        from app.db.repository import (
            AccessDeniedError,
            add_song_to_playlist,
            create_playlist,
            delete_playlist,
            get_all_artists_index,
            get_all_playlists_index,
            get_all_songs_index,
            get_artist,
            get_playlist_db,
            get_song,
            get_song_audio_file,
            get_songs_by_artist,
            get_songs_in_playlist,
            remove_song_from_playlist,
            reorder_song_in_playlist,
        )

        self.assertTrue(callable(get_song))
        self.assertTrue(callable(get_song_audio_file))
        self.assertTrue(callable(add_song_to_playlist))
        self.assertIsNotNone(AccessDeniedError)

    def test_delete_playlist_uses_cursor_execute(self):
        from app.db.repository import playlist_repo

        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

        with patch.object(playlist_repo, "get_postgres_conn", return_value=mock_conn):
            result = playlist_repo.delete_playlist(uuid4())

        self.assertTrue(result)
        self.assertEqual(mock_cursor.execute.call_count, 2)
        mock_conn.commit.assert_called_once()

    def test_lyrics_generator_imports_cleanly_without_metal(self):
        from app.utils import lyrics_generator

        self.assertTrue(callable(lyrics_generator.get_lyrics))

    def test_system_router_imports_cleanly(self):
        from app.server.router import system

        self.assertIsNotNone(system.router)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_pi_runtime.py"
```
Expected: FAIL (`get_mongo_conn` still exists, `torch.` still in `content_based_recommendation`, `app.db.repository` import fails, `lyrics_generator` aborts or `system` fails `NameError: Clerk`).

- [ ] **Step 3: Update Docker files, requirements split, and `.env.example`**

1. Overwrite `docker/compose.yaml`:
```yaml
services:
  server:
    build:
      context: ..
      dockerfile: docker/dockerfile
    container_name: sniffle_server
    restart: always
    ports:
      - "${APP_PORT:-5001}:5001"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    environment:
      - RELDB_HOST=${RELDB_HOST:-host.docker.internal}
      - RELDB_PORT=${RELDB_PORT:-5432}
      - RELDB_USER=${POSTGRES_USERNAME}
      - RELDB_PASS=${POSTGRES_PASSWORD}
      - POSTGRES_DB=${POSTGRES_DB:-automatic_sniffle}
      - QUEUE_DB_NAME=${QUEUE_DB_NAME:-queue}
      - HOMELAB_QUEUE_DSN=${HOMELAB_QUEUE_DSN:-}
      - OBJSTORE_HOST=${OBJSTORE_HOST:-host.docker.internal}
      - OBJSTORE_PORT=${OBJSTORE_PORT:-3900}
      - AWS_ACCESS_KEY_ID=${AWS_ACCESS_KEY_ID}
      - AWS_SECRET_ACCESS_KEY=${AWS_SECRET_ACCESS_KEY}
      - AWS_DEFAULT_REGION=${AWS_DEFAULT_REGION:-garage}
      - S3_BUCKET_NAME=${S3_BUCKET_NAME:-music-catalog}
      - PROJECT_NAME=${PROJECT_NAME:-Automatic Sniffle}
      - APP_VERSION=${APP_VERSION:-1.0}
      - APP_HOST=${APP_HOST:-localhost}
      - APP_PORT=${APP_PORT:-5001}
      - CLERK_SECRET_KEY=${CLERK_SECRET_KEY}
      - ADMIN_USER_IDS=${ADMIN_USER_IDS:-}
    develop:
      watch:
        - action: rebuild
          path: ../requirements.txt
        - action: sync
          path: ../app
          target: /automatic_sniffle/app
          ignore:
            - __pycache__
            - .Python

  frontend:
    build:
      context: ../frontend
      dockerfile: Dockerfile
    container_name: sniffle_frontend
    restart: always
    ports:
      - "${FRONTEND_PORT:-5173}:5173"
    environment:
      - VITE_API_BASE_URL=http://${APP_HOST:-localhost}:${APP_PORT:-5001}
      - VITE_CLERK_PUBLISHABLE_KEY=${VITE_CLERK_PUBLISHABLE_KEY}
    depends_on:
      - server
    develop:
      watch:
        - action: sync
          path: ../frontend
          target: /app
          ignore:
            - node_modules
```

2. Overwrite `docker/dockerfile`:
```dockerfile
FROM python:3.12-slim

WORKDIR /automatic_sniffle

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY ./requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./app ./app
COPY ./docs ./docs

EXPOSE 5001

ENTRYPOINT ["fastapi", "run"]
CMD ["--host", "0.0.0.0", "--port", "5001", "app/main.py"]
```

3. Update `requirements.txt` (lightweight Raspberry Pi server deps):
```text
requests>=2.34.2
python-dotenv>=1.2.2
sqlmodel>=0.0.39
fastapi[standard]>=0.115.0
psycopg2-binary>=2.9.9
psycopg[binary]>=3.2.0
psycopg-pool>=3.2.0
boto3>=1.35.0
numpy>=2.0.0
mutagen>=1.47.0
python-multipart>=0.0.12
clerk-backend-api>=1.0.0
# Install shared homelab queue client from private repo:
# pip install "homelab-queue @ git+https://github.com/oyew707/homelab.git#subdirectory=packages/homelab-queue"
```

4. Create `requirements-worker.txt`:
```text
-r requirements.txt
pandas>=2.2.0
librosa>=0.10.2
soundfile>=0.12.1
transformers>=4.46.0
torch>=2.4.0
accelerate>=1.0.0
torchaudio>=2.4.0
scikit-learn>=1.5.0
tqdm>=4.66.0
faster-whisper>=1.0.0
moto>=5.0.0
docker>=7.1.0
# Optional (Apple Silicon Mac only):
# mlx-whisper>=0.4.3
```

5. Create `.env.example`:
```dotenv
# Shared homelab PostgreSQL (managed by oyew707/homelab)
RELDB_HOST=localhost
RELDB_PORT=5432
POSTGRES_USERNAME=homelab
POSTGRES_PASSWORD=change_me
POSTGRES_DB=automatic_sniffle

# Shared homelab queue database (managed by oyew707/homelab)
QUEUE_DB_NAME=queue
HOMELAB_QUEUE_DSN=postgresql://homelab:change_me@localhost:5432/queue

# Shared Garage S3 object store (managed by oyew707/homelab)
OBJSTORE_HOST=localhost
OBJSTORE_PORT=3900
AWS_ACCESS_KEY_ID=change_me
AWS_SECRET_ACCESS_KEY=change_me
AWS_DEFAULT_REGION=garage
S3_BUCKET_NAME=music-catalog

# FastAPI + Clerk Auth
PROJECT_NAME=Automatic Sniffle
APP_VERSION=1.0
APP_HOST=localhost
APP_PORT=5001
FRONTEND_PORT=5173
CLERK_SECRET_KEY=sk_test_change_me
VITE_CLERK_PUBLISHABLE_KEY=pk_test_change_me
ADMIN_USER_IDS=user_change_me

# Capable-Machine Worker CLI (only needed on the processing machine)
AUDIO_CPP_CMD=audio-cli --prompt "{mood}" --seconds-total {duration} --output "{output_path}"
AUDIO_CPP_MODEL_NAME=stable-audio-open
COVER_ART_CMD=
```

- [ ] **Step 4: Clean up `conn.py`, `base_db.py`, `repository/__init__.py`, `playlist_repo.py`, `user_repo.py`, `recommendations.py`, `lyrics_generator.py`, and `system.py`**

1. Update `app/db/conn.py`: remove `pymongo` and `get_mongo_conn`; define `DEFAULT_POSTGRES_DB = "automatic_sniffle"`; resolve `db = db or os.getenv("POSTGRES_DB", DEFAULT_POSTGRES_DB)` in `get_postgres_conn` and `get_postgres_engine`; read `POSTGRES_HOST`/`POSTGRES_PORT`/`OBJSTORE_HOST`/`OBJSTORE_PORT` cleanly while keeping module-level constants compatible with `test_db_repo.py` (`patch.object(conn_module, "POSTGRES_PORT", ...)`).
2. Update `app/db/repository/base_db.py`: set `POST_DB = os.getenv("POSTGRES_DB", "automatic_sniffle")` and add `get_db_name() -> str` returning `POST_DB`.
3. Create `app/db/repository/__init__.py` re-exporting all functions from `base_db`, `artist_repo`, `playlist_repo`, `song_repo`, `storage`, and `user_repo`.
4. Update `app/db/repository/playlist_repo.py`:
   - Remove top-level `ensure_table_exists(Playlist)` and `ensure_table_exists(PlaylistSong)` calls.
   - Remove the shadowed duplicate `add_song_to_playlist` (lines 168–216).
   - Fix `conn.execute(...)` → `cursor.execute(...)` in `delete_playlist`.
5. Update `app/db/repository/user_repo.py`:
   - Remove top-level `ensure_table_exists(...)` calls (lines 28–30).
6. Update `app/utils/recommendations.py`:
   - Remove top-level `torch`, `torchaudio`, `transformers` imports.
   - Implement `content_based_recommendation()` using pure `numpy`:
     ```python
     q = np.asarray(query_embeddings, dtype=np.float32) * 0.8
     if prev_embeddings:
         p = np.asarray(prev_embeddings, dtype=np.float32) * 0.2
         q = np.concatenate([q, p], axis=0)
     k = np.asarray(key_embeddings, dtype=np.float32)
     attn = (q @ k.T) / np.sqrt(float(q.shape[-1]))
     attention_scores = attn.mean(axis=0)
     shifted = attention_scores - np.max(attention_scores)
     probs = np.exp(shifted) / np.sum(np.exp(shifted))
     rng = np.random.default_rng()
     gumbel_noise = rng.gumbel(loc=0.0, scale=1.0, size=probs.shape)
     noisy_scores = probs + gumbel_noise
     k_count = min(top_k, len(value_ids))
     top_indices = np.argsort(noisy_scores)[::-1][:k_count]
     top_k_song_ids = [str(value_ids[int(i)]) for i in top_indices]
     return top_k_song_ids, [float(noisy_scores[int(i)]) for i in top_indices]
     ```
   - Move `MERTAudioEmbeddingPipeline` and `torch`/`torchaudio`/`transformers` imports lazily inside `get_audio_embedding()`.
7. Update `app/utils/lyrics_generator.py`:
   - Remove top-level `mlx_whisper` and `faster_whisper` imports.
   - Inside `get_lyrics()`, try importing `mlx_whisper` first (catching `ImportError` and `RuntimeError`); if unavailable, fall back to `faster_whisper.WhisperModel`; if neither is available, raise `RuntimeError`.
8. Update `app/server/router/system.py`:
   - Remove broken `clerk_client = Clerk(...)` line and add `GET /api/health` returning `{"status": "ok"}`.

- [ ] **Step 5: Run tests to verify all pass**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_pi_runtime.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_song_ordering.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_pop_script.py"
```
Expected: All tests PASS with 0 errors.

- [ ] **Step 6: Commit**

```bash
git add docker/compose.yaml docker/dockerfile requirements.txt requirements-worker.txt .env.example app/db/conn.py app/db/repository/ app/utils/recommendations.py app/utils/lyrics_generator.py app/server/router/system.py app/test/test_pi_runtime.py
git commit -m "chore: make backend Pi-ready, remove Mongo/DB containers, fix imports and NumPy recs"
```

---

### Task 2: Schema Extensions, Dedicated `Sniffle AI` Artist & Song Repository CRUD

**Files:**
- Modify: `app/db/schema.py`
- Modify: `app/db/repository/base_db.py`
- Modify: `app/db/repository/artist_repo.py`
- Modify: `app/db/repository/song_repo.py`
- Modify: `app/db/repository/__init__.py`
- Test: `app/test/test_schema_and_repos.py`

**Interfaces:**
- Consumes: Task 1's `base_db`, `conn`, `schema`
- Produces:
  - `app.db.schema.SongMetadata` (adds optional `generated_for_user_id: Optional[str] = None`, `generation_mood: Optional[str] = None`, `generation_model: Optional[str] = None`, and defaults for `duration=0`, `release_date=""`, `explicit=False`, `bpm=0`, `key=""`, `sampling_rate=0`)
  - `app.db.schema.normalize_lyrics(raw: Optional[dict]) -> Optional[dict]` (returns `{"text": str, "chunks": [{"time": float, "start": float, "end": float, "text": str}]}`)
  - `app.db.repository.base_db.normalize_user_id(raw_id: UUID | str) -> UUID` (deterministic UUIDv5 for Clerk `user_...` strings, passthrough for UUIDs)
  - `app.db.repository.artist_repo.AI_ARTIST_USERNAME = "sniffle-ai"`
  - `app.db.repository.artist_repo.AI_ARTIST_NAME = "Sniffle AI"`
  - `app.db.repository.artist_repo.get_or_create_ai_artist() -> Artist`
  - `app.db.repository.song_repo.insert_song(song: Song, audio_embedding: Optional[list[float]] = None) -> Optional[Song]`
  - `app.db.repository.song_repo.get_song_embedding(song_id: UUID | str, model: str = "mert") -> Optional[list[float]]`
  - `app.db.repository.song_repo.upsert_song_embedding(song_id: UUID | str, audio_embedding: list[float], model: str = "mert") -> bool`
  - `app.db.repository.song_repo.update_song(song_id: UUID | str, *, title: Optional[str] = None, artist_ids: Optional[list[UUID]] = None, meta_updates: Optional[dict] = None) -> Optional[Song]`
  - `app.db.repository.song_repo.delete_song(song_id: UUID | str) -> Optional[Song]`
  - `app.db.repository.song_repo.get_generated_songs_for_user(user_id: str) -> list[dict]`
  - `app.db.repository.song_repo.get_all_songs_with_health() -> list[dict]`

- [ ] **Step 1: Write failing tests for schema, Clerk ID normalization, AI artist, and song CRUD**

Create `app/test/test_schema_and_repos.py`:
```python
"""Unit tests for SongMetadata extensions, Clerk ID normalization, AI artist, and song_repo CRUD."""

import unittest
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4


class TestSchemaAndRepos(unittest.TestCase):
    def test_normalize_user_id_preserves_uuid_and_hashes_clerk_id_deterministically(self):
        from app.db.repository.base_db import normalize_user_id

        existing = uuid4()
        self.assertEqual(normalize_user_id(existing), existing)
        self.assertEqual(normalize_user_id(str(existing)), existing)

        u1 = normalize_user_id("user_2abcXYZ123456")
        u2 = normalize_user_id("user_2abcXYZ123456")
        u3 = normalize_user_id("user_other")
        self.assertIsInstance(u1, UUID)
        self.assertEqual(u1, u2)
        self.assertNotEqual(u1, u3)

    def test_song_metadata_supports_ai_fields_and_normalizes_lyrics(self):
        from app.db.schema import SongMetadata, normalize_lyrics

        meta = SongMetadata(
            duration=45,
            generated_for_user_id="user_2abc",
            generation_mood="rainy late night lo-fi study beats",
            generation_model="stable-audio-open",
        )
        self.assertEqual(meta.generated_for_user_id, "user_2abc")
        self.assertEqual(meta.generation_mood, "rainy late night lo-fi study beats")

        legacy = {
            "text": "hello world",
            "timestamped": [{"start": 1.5, "end": 3.0, "text": "hello world"}],
        }
        normalized = normalize_lyrics(legacy)
        self.assertEqual(normalized["text"], "hello world")
        self.assertEqual(normalized["chunks"][0]["time"], 1.5)
        self.assertEqual(normalized["chunks"][0]["text"], "hello world")

    def test_get_or_create_ai_artist_creates_reserved_artist(self):
        from app.db.repository import artist_repo
        from app.db.schema import Artist

        created = Artist(
            person_id=uuid4(),
            username=artist_repo.AI_ARTIST_USERNAME,
            name=artist_repo.AI_ARTIST_NAME,
            is_band=False,
        )
        with patch.object(artist_repo, "get_artist", return_value=None), patch.object(
            artist_repo, "insert_artist", return_value=created
        ) as mock_insert:
            result = artist_repo.get_or_create_ai_artist()

        self.assertEqual(result.username, "sniffle-ai")
        self.assertEqual(result.name, "Sniffle AI")
        mock_insert.assert_called_once()

    def test_insert_song_skips_embedding_insert_when_none(self):
        from app.db.repository import song_repo
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        aid = uuid4()
        song = Song(song_id=sid, title="Test Track", artist_ids=[aid], meta=SongMetadata(duration=120))
        row_dict = {
            "song_id": sid,
            "title": "Test Track",
            "artist_ids": [aid],
            "meta": song.meta.model_dump(),
        }
        with patch.object(song_repo, "upsert_one", return_value=row_dict) as mock_upsert:
            saved = song_repo.insert_song(song, audio_embedding=None)

        self.assertIsNotNone(saved)
        self.assertEqual(mock_upsert.call_count, 1)  # songs table only, no dummy embedding

    def test_update_song_merges_metadata_and_clears_cache(self):
        from app.db.repository import song_repo
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        aid = uuid4()
        existing = Song(
            song_id=sid,
            title="Old Title",
            artist_ids=[aid],
            meta=SongMetadata(duration=120, genres=[], bpm=0),
        )
        updated_row = {
            "song_id": sid,
            "title": "New Title",
            "artist_ids": [aid],
            "meta": SongMetadata(duration=120, genres=["Lo-Fi"], bpm=84).model_dump(),
        }
        with patch.object(song_repo, "get_song", return_value=existing), patch.object(
            song_repo, "upsert_one", return_value=updated_row
        ):
            updated = song_repo.update_song(sid, title="New Title", meta_updates={"genres": ["Lo-Fi"], "bpm": 84})

        self.assertEqual(updated.title, "New Title")
        self.assertEqual(updated.meta["genres"], ["Lo-Fi"])

    def test_delete_song_removes_related_rows(self):
        from app.db.repository import song_repo
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        existing = Song(song_id=sid, title="Gone", artist_ids=[uuid4()], meta=SongMetadata(object_file="x.flac"))
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

        with patch.object(song_repo, "get_song", return_value=existing), patch.object(
            song_repo, "get_postgres_conn", return_value=mock_conn
        ):
            deleted = song_repo.delete_song(sid)

        self.assertEqual(deleted.song_id, sid)
        self.assertGreaterEqual(mock_cursor.execute.call_count, 5)
        mock_conn.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_schema_and_repos.py"
```
Expected: FAIL (`normalize_user_id`, `normalize_lyrics`, `get_or_create_ai_artist`, `update_song`, `delete_song` not defined).

- [ ] **Step 3: Implement schema, base_db, artist_repo, and song_repo additions**

1. In `app/db/schema.py`:
   - Add default values to `SongMetadata` fields (`duration: int = 0`, `release_date: str = ""`, `explicit: bool = False`, `bpm: int = 0`, `key: str = ""`, `sampling_rate: int = 0`) and add `generated_for_user_id: Optional[str] = None`, `generation_mood: Optional[str] = None`, `generation_model: Optional[str] = None`.
   - Add `normalize_lyrics(raw: Optional[dict]) -> Optional[dict]` converting either `chunks` or legacy `timestamped` items into `{"time": float, "start": float, "end": float, "text": str}` while preserving `text`.
2. In `app/db/repository/base_db.py`:
   - Add `SNIFFLE_USER_NAMESPACE = uuid.UUID("7f3b5c1a-4b2e-4f88-9c6a-8d7e9f012345")`.
   - Add `normalize_user_id(value: Any) -> UUID`: try `normalize_uuid(value)`; on `ValueError`, return `uuid.uuid5(SNIFFLE_USER_NAMESPACE, str(value).strip())`.
3. In `app/db/repository/artist_repo.py`:
   - Add `AI_ARTIST_USERNAME = "sniffle-ai"`, `AI_ARTIST_NAME = "Sniffle AI"`, and `get_or_create_ai_artist() -> Artist`.
4. In `app/db/repository/song_repo.py`:
   - Update `insert_song(song: Song, audio_embedding: Optional[list[float]] = None)`: accept `SongMetadata` or `dict` for `song.meta`; only upsert into `embeddings` when `audio_embedding` is non-empty and not all zeros.
   - Add `get_song_embedding(song_id, model="mert") -> Optional[list[float]]`.
   - Add `upsert_song_embedding(song_id, audio_embedding, model="mert") -> bool` (with `ON CONFLICT (song_id, model) DO UPDATE SET vector = EXCLUDED.vector`).
   - Add `update_song(song_id, *, title=None, artist_ids=None, meta_updates=None) -> Optional[Song]` (merges `meta_updates` into existing JSONB, updates row, clears `get_song` cache).
   - Add `delete_song(song_id) -> Optional[Song]` (deletes from `playlist_songs`, `user_likes`, `user_listens`, `embeddings`, `songs` in one transaction, clears `get_song` cache, returns the deleted `Song`).
   - Update `get_all_songs_index()` to use `LEFT JOIN artists` and also return `meta->>'cover_art' AS cover_art`, `(meta->>'duration')::int AS duration`, `meta->'genres' AS genres`, `meta->>'generated_for_user_id' AS generated_for_user_id`, and `BOOL_OR(artists.username = 'sniffle-ai') AS ai_generated`.
   - Add `get_generated_songs_for_user(user_id: str) -> list[dict]` filtering `meta->>'generated_for_user_id' = %(user_id)s` ordered by `created_at DESC`.
   - Add `get_all_songs_with_health() -> list[dict]` joining `songs`, `artists`, and `embeddings` (`model = 'mert'`) to return songs + embedding vectors for Admin health and missing-task scans.
5. Update `app/db/repository/__init__.py` to export the new functions.

- [ ] **Step 4: Run tests to verify pass**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_schema_and_repos.py"
```
Expected: PASS (6/6 tests).

- [ ] **Step 5: Commit**

```bash
git add app/db/schema.py app/db/repository/ app/test/test_schema_and_repos.py
git commit -m "feat: extend SongMetadata, add Sniffle AI artist, Clerk UUIDv5 normalization, and song CRUD"
```

---

### Task 3: `homelab-queue` Integration & Granular Missing-Enrichment Detector

**Files:**
- Create: `app/queue/__init__.py`
- Create: `app/queue/client.py`
- Create: `app/queue/sniffle_tasks.py`
- Test: `app/test/test_queue_integration.py`

**Interfaces:**
- Consumes: `homelab_queue` (`QueueClient`, `Job`, `JobStatus`, `EnqueueResult`), Task 2's `Song`, `AI_ARTIST_USERNAME`
- Produces:
  - `app.queue.client.build_queue_dsn() -> Optional[str]`
  - `app.queue.client.get_queue_client() -> Optional[QueueClient]`
  - `app.queue.client.close_queue_client() -> None`
  - `app.queue.sniffle_tasks.APP_NAME = "automatic_sniffle"`
  - `app.queue.sniffle_tasks.TASK_GET_EMBEDDING = "get_embedding"`
  - `app.queue.sniffle_tasks.TASK_GET_GENRE = "get_genre"`
  - `app.queue.sniffle_tasks.TASK_GET_LYRICS = "get_lyrics"`
  - `app.queue.sniffle_tasks.TASK_GET_AUDIO_FEATURES = "get_audio_features"`
  - `app.queue.sniffle_tasks.TASK_GENERATE_SONG = "generate_song"`
  - `app.queue.sniffle_tasks.TASK_GENERATE_COVER_ART = "generate_cover_art"`
  - `app.queue.sniffle_tasks.ALL_SNIFFLE_TASKS: tuple[str, ...]`
  - `app.queue.sniffle_tasks.detect_missing_tasks(song_meta: dict, embedding_vector: Optional[list[float]], *, is_ai_artist: bool = False) -> list[str]`
  - `app.queue.sniffle_tasks.enqueue_missing_tasks_for_song(song_id: UUID | str, song_meta: dict, embedding_vector: Optional[list[float]], *, is_ai_artist: bool = False, queue: Any = None) -> list[str]`
  - `app.queue.sniffle_tasks.enqueue_specific_tasks(song_id: UUID | str, tasks: list[str], *, queue: Any = None, extra_payload: Optional[dict] = None) -> list[str]`
  - `app.queue.sniffle_tasks.enqueue_song_generation(user_id: str, mood: str, duration_seconds: Optional[int] = None, *, queue: Any = None) -> Any`
  - `app.queue.sniffle_tasks.enqueue_cover_art_generation(song_id: UUID | str, *, title: str, mood: str = "", queue: Any = None) -> Any`
  - `app.queue.sniffle_tasks.list_user_generation_jobs(user_id: str, *, queue: Any = None) -> list[dict]`
  - `app.queue.sniffle_tasks.list_active_tasks_by_song(*, queue: Any = None) -> dict[str, list[str]]`

- [ ] **Step 1: Install `homelab-queue` into the active Python test environment (editable from scratch clone if needed) or verify import**

Verify `homelab_queue` is importable in Python 3.13 (install lightweight `homelab-queue` without ML deps so tests exercise real `homelab_queue.models.Job` / `EnqueueResult` / `QueueClient`).

- [ ] **Step 2: Write failing queue integration tests**

Create `app/test/test_queue_integration.py`:
```python
"""Unit tests for homelab-queue client wiring and granular Sniffle task detection."""

import os
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4


class TestQueueIntegration(unittest.TestCase):
    def test_build_queue_dsn_prefers_homelab_queue_dsn(self):
        from app.queue.client import build_queue_dsn

        with patch.dict(os.environ, {"HOMELAB_QUEUE_DSN": "postgresql://u:p@pi:5432/queue"}, clear=True):
            self.assertEqual(build_queue_dsn(), "postgresql://u:p@pi:5432/queue")

    def test_build_queue_dsn_falls_back_to_reldb_vars(self):
        from app.queue.client import build_queue_dsn

        env = {
            "RELDB_USER": "homelab",
            "RELDB_PASS": "s3cr@t",
            "RELDB_HOST": "pi.local",
            "RELDB_PORT": "5432",
            "QUEUE_DB_NAME": "queue",
        }
        with patch.dict(os.environ, env, clear=True):
            dsn = build_queue_dsn()
        self.assertEqual(dsn, "postgresql://homelab:s3cr%40t@pi.local:5432/queue")

    def test_detect_missing_tasks_flags_zero_embedding_and_missing_fields(self):
        from app.queue.sniffle_tasks import (
            TASK_GET_AUDIO_FEATURES,
            TASK_GET_EMBEDDING,
            TASK_GET_GENRE,
            TASK_GET_LYRICS,
            detect_missing_tasks,
        )

        meta = {"genres": [], "lyrics": {"text": ""}, "bpm": 0, "key": "", "sampling_rate": 0}
        missing = detect_missing_tasks(meta, [0.0] * 1024, is_ai_artist=False)
        self.assertEqual(
            set(missing),
            {TASK_GET_EMBEDDING, TASK_GET_GENRE, TASK_GET_LYRICS, TASK_GET_AUDIO_FEATURES},
        )

    def test_detect_missing_tasks_skips_lyrics_for_ai_artist_and_accepts_complete_song(self):
        from app.queue.sniffle_tasks import TASK_GET_LYRICS, detect_missing_tasks

        meta = {
            "genres": ["Lo-Fi"],
            "lyrics": None,
            "bpm": 82,
            "key": "C",
            "sampling_rate": 44100,
        }
        missing_ai = detect_missing_tasks(meta, [0.1, -0.2, 0.3], is_ai_artist=True)
        self.assertEqual(missing_ai, [])

        missing_human = detect_missing_tasks(meta, [0.1, -0.2, 0.3], is_ai_artist=False)
        self.assertEqual(missing_human, [TASK_GET_LYRICS])

    def test_enqueue_missing_tasks_enqueues_separate_deduped_jobs(self):
        from app.queue.sniffle_tasks import APP_NAME, enqueue_missing_tasks_for_song

        mock_queue = MagicMock()
        sid = uuid4()
        meta = {"genres": None, "lyrics": None, "bpm": 120, "key": "A", "sampling_rate": 44100}

        enqueued = enqueue_missing_tasks_for_song(sid, meta, None, queue=mock_queue)
        self.assertEqual(set(enqueued), {"get_embedding", "get_genre", "get_lyrics"})
        self.assertEqual(mock_queue.enqueue.call_count, 3)

        called_tasks = {call.kwargs["task_type"]: call.kwargs["dedupe_key"] for call in mock_queue.enqueue.call_args_list}
        self.assertEqual(called_tasks["get_embedding"], f"get_embedding:{sid}")
        self.assertEqual(called_tasks["get_genre"], f"get_genre:{sid}")
        self.assertEqual(called_tasks["get_lyrics"], f"get_lyrics:{sid}")
        for call in mock_queue.enqueue.call_args_list:
            self.assertEqual(call.kwargs["app_name"], APP_NAME)

    def test_enqueue_song_generation_sets_mood_and_priority(self):
        from app.queue.sniffle_tasks import APP_NAME, TASK_GENERATE_SONG, enqueue_song_generation

        mock_queue = MagicMock()
        fake_job = MagicMock(job_id=uuid4(), status="pending", payload={"mood": "chill rain lo-fi"}, created_at=datetime.now(timezone.utc))
        mock_queue.enqueue.return_value = MagicMock(job=fake_job, created=True)

        result = enqueue_song_generation("user_2abc", "chill rain lo-fi", duration_seconds=45, queue=mock_queue)
        self.assertEqual(result.job.job_id, fake_job.job_id)
        mock_queue.enqueue.assert_called_once_with(
            app_name=APP_NAME,
            task_type=TASK_GENERATE_SONG,
            payload={"user_id": "user_2abc", "mood": "chill rain lo-fi", "duration_seconds": 45},
            dedupe_key=None,
            priority=50,
            max_attempts=3,
        )


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_queue_integration.py"
```
Expected: FAIL (`ModuleNotFoundError: No module named 'app.queue'`).

- [ ] **Step 4: Implement `app/queue/client.py`, `app/queue/sniffle_tasks.py`, and `app/queue/__init__.py`**

1. `app/queue/client.py`:
   - `build_queue_dsn()`: returns `os.getenv("HOMELAB_QUEUE_DSN")` if set; else builds `postgresql://{quote_plus(user)}:{quote_plus(pw)}@{host}:{port}/{queue_db}` where `queue_db = os.getenv("QUEUE_DB_NAME", "queue")`; returns `None` if credentials missing.
   - `get_queue_client()`: lazily constructs and opens a singleton `homelab_queue.QueueClient.from_dsn(dsn, min_pool_size=1, max_pool_size=5)`. Returns `None` with a warning log if `homelab_queue` isn't installed or DSN is unconfigured/unreachable.
   - `close_queue_client()`: closes and resets the singleton.
2. `app/queue/sniffle_tasks.py`:
   - Defines `APP_NAME = "automatic_sniffle"` and the 6 task constants + priority map (`get_audio_features: 15`, `get_embedding/get_genre/get_lyrics: 10`, `generate_cover_art: 25`, `generate_song: 50`).
   - `detect_missing_tasks(song_meta, embedding_vector, *, is_ai_artist=False)`: detects missing/all-zero embedding, missing/empty genres, missing/empty lyrics (skipped when `is_ai_artist=True`), and missing audio features (`bpm <= 0 or not key or sampling_rate <= 0`).
   - `enqueue_missing_tasks_for_song(...)`: enqueues one deduped job per missing task using `queue.enqueue(app_name=APP_NAME, task_type=task, payload={"song_id": str(song_id)}, dedupe_key=f"{task}:{song_id}", priority=...)`.
   - `enqueue_specific_tasks(...)`: force-enqueues explicit task types (used by Admin `/requeue`).
   - `enqueue_song_generation(...)` & `enqueue_cover_art_generation(...)`.
   - `list_user_generation_jobs(user_id, *, queue=None)`: calls `queue.list_jobs(app_name=APP_NAME, task_type=TASK_GENERATE_SONG, status=status, limit=50)` for `pending`, `processing`, and `failed`, filters `job.payload.get("user_id") == user_id`, and returns serialized job dicts.
   - `list_active_tasks_by_song(*, queue=None)`: lists `pending` + `processing` jobs for `APP_NAME` and groups task types by `job.payload.get("song_id")`.
3. `app/queue/__init__.py`: exports public helpers and constants.

- [ ] **Step 5: Run tests to verify pass**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_queue_integration.py"
```
Expected: PASS (6/6 tests).

- [ ] **Step 6: Commit**

```bash
git add app/queue/ app/test/test_queue_integration.py
git commit -m "feat: integrate homelab-queue client and granular missing-enrichment task helpers"
```

---

### Task 4: Auth (`require_auth` / `require_admin`), Signed-In Open Streaming & HTTP `Range` (`206`)

**Files:**
- Modify: `app/server/security.py`
- Modify: `app/db/repository/storage.py`
- Modify: `app/server/router/songs.py`
- Modify: `app/server/router/users.py`
- Modify: `app/server/router/playlists.py`
- Modify: `app/setup_app.py`
- Test: `app/test/test_streaming_and_auth.py`

**Interfaces:**
- Consumes: Task 2 (`normalize_user_id`, `get_song`, `get_song_embedding`), Task 3 (`enqueue_missing_tasks_for_song`, `get_queue_client`, `close_queue_client`)
- Produces:
  - `app.server.security.verify_request(request: Request)`
  - `app.server.security.require_auth(request: Request) -> str`
  - `app.server.security.require_admin(request: Request) -> str`
  - `app.db.repository.storage.guess_media_type(filename: str) -> str`
  - `app.db.repository.storage.parse_byte_range(range_header: str, file_size: int) -> tuple[int, int]`
  - `app.db.repository.storage.get_song_audio_stream(song_id: UUID | str, range_header: Optional[str] = None) -> Optional[AudioStreamResult]`
  - `app.db.repository.storage.upload_object(key: str, data: bytes, content_type: Optional[str] = None) -> str`
  - `app.db.repository.storage.delete_object(key: str) -> bool`
  - `app.db.repository.storage.get_object_bytes(key: str) -> Optional[tuple[bytes, str]]`
  - Endpoints: `GET /api/stream/{song_id}` (`206`/`200`, requires sign-in, no admin/license gate), `GET /api/songs/{song_id}/cover`, updated `GET /api/song/{song_id}/metadata`

- [ ] **Step 1: Write failing tests for auth, open streaming, and HTTP 206 Range responses**

Create `app/test/test_streaming_and_auth.py`:
```python
"""Unit tests for Clerk auth dependencies, open signed-in streaming, and HTTP 206 Range support."""

import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4
import boto3
from fastapi.testclient import TestClient
from moto import mock_aws


@mock_aws
class TestStreamingAndAuth(unittest.TestCase):
    def setUp(self):
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket="music-catalog")
        self.audio_bytes = b"fLaC" + bytes(range(256)) * 40  # 10,244 bytes
        self.s3.put_object(Bucket="music-catalog", Key="track_1.flac", Body=self.audio_bytes)
        self.s3.put_object(Bucket="music-catalog", Key="covers/art.png", Body=b"\x89PNG\r\n\x1a\nfake", ContentType="image/png")

    def _build_client(self, *, signed_in: bool, role: str | None = None, user_id: str = "user_regular123"):
        from app.setup_app import create_app
        from app.server import security

        async def fake_verify(request):
            if signed_in:
                from app.db.repository.base_db import normalize_user_id

                request.state.user_id = user_id
                request.state.user_uuid = normalize_user_id(user_id)
                request.state.user_payload = {"sub": user_id, "role": role} if role else {"sub": user_id}
                request.state.user_role = role
                request.state.is_admin = role == "admin"
                request.state.user_name = "einstein"
                request.state.full_name = "Einstein Oyewole"
            else:
                request.state.user_id = None
                request.state.user_uuid = None
                request.state.user_payload = None
                request.state.user_role = None
                request.state.is_admin = False
                request.state.user_name = ""
                request.state.full_name = ""
            return True

        app = create_app()
        app.dependency_overrides[security.verify_request] = fake_verify
        return TestClient(app)

    def test_stream_rejects_unauthenticated_guest_with_401(self):
        client = self._build_client(signed_in=False)
        resp = client.get(f"/api/stream/{uuid4()}")
        self.assertEqual(resp.status_code, 401)

    def test_stream_allows_non_admin_user_for_any_song_with_range_206(self):
        from app.db.schema import Song, SongMetadata
        from app.db.repository import storage
        from app.server.router import songs as songs_router

        sid = uuid4()
        # No license="royalty-free", regular non-admin user!
        song = Song(
            song_id=sid,
            title="Private Label Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(duration=180, object_file="track_1.flac", genres=["Pop"], bpm=120, key="C", sampling_rate=44100),
        )
        client = self._build_client(signed_in=True, role=None)

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            storage, "get_song", return_value=song
        ), patch.object(songs_router, "get_song", return_value=song), patch.object(
            songs_router, "track_user_listen"
        ) as mock_track, patch.object(
            songs_router, "_best_effort_enqueue_missing"
        ):
            resp = client.get(f"/api/stream/{sid}", headers={"Range": "bytes=0-1023"})

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp.headers["accept-ranges"], "bytes")
        self.assertEqual(resp.headers["content-range"], f"bytes 0-1023/{len(self.audio_bytes)}")
        self.assertEqual(resp.headers["content-type"], "audio/flac")
        self.assertEqual(resp.content, self.audio_bytes[:1024])
        mock_track.assert_called_once()

    def test_stream_mid_song_range_does_not_double_count_listen(self):
        from app.db.schema import Song, SongMetadata
        from app.db.repository import storage
        from app.server.router import songs as songs_router

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(duration=180, object_file="track_1.flac"),
        )
        client = self._build_client(signed_in=True, role=None)

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            storage, "get_song", return_value=song
        ), patch.object(songs_router, "get_song", return_value=song), patch.object(
            songs_router, "track_user_listen"
        ) as mock_track, patch.object(
            songs_router, "_best_effort_enqueue_missing"
        ):
            resp = client.get(f"/api/stream/{sid}", headers={"Range": "bytes=2048-4095"})

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp.content, self.audio_bytes[2048:4096])
        mock_track.assert_not_called()

    def test_mime_detection_supports_flac_mp3_wav_m4a(self):
        from app.db.repository.storage import guess_media_type

        self.assertEqual(guess_media_type("song.flac"), "audio/flac")
        self.assertEqual(guess_media_type("song.mp3"), "audio/mpeg")
        self.assertEqual(guess_media_type("song.wav"), "audio/wav")
        self.assertEqual(guess_media_type("song.m4a"), "audio/mp4")

    def test_cover_endpoint_serves_internal_s3_cover(self):
        from app.db.schema import Song, SongMetadata
        from app.db.repository import storage
        from app.server.router import songs as songs_router

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(duration=60, cover_art="s3://covers/art.png"),
        )
        client = self._build_client(signed_in=False)
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            songs_router, "get_song", return_value=song
        ):
            resp = client.get(f"/api/songs/{sid}/cover")

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers["content-type"], "image/png")
        self.assertTrue(resp.content.startswith(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_streaming_and_auth.py"
```
Expected: FAIL (`require_auth`, `guess_media_type`, `get_song_audio_stream`, `/api/songs/{song_id}/cover` not implemented).

- [ ] **Step 3: Implement auth, storage Range streaming, router updates, and FastAPI lifespan**

1. **`app/server/security.py`**:
   - Lazy-create `clerk_client` (so importing `security.py` without `CLERK_SECRET_KEY` in tests never crashes).
   - Add a 5-minute in-memory TTL cache for Clerk `users.get_user(sub)` to prevent per-Range-chunk Clerk API rate limiting.
   - Support `?token=<jwt>` fallback query parameter on `verify_request` (when `Authorization` header isn't present, forward it as a synthetic bearer token to `clerk_client.authenticate_request`).
   - Populate `request.state.user_id`, `request.state.user_uuid` (via `normalize_user_id`), `request.state.user_role`, `request.state.is_admin` (`user_role == "admin"` OR `user_id in ADMIN_USER_IDS`), `request.state.user_name`, `request.state.full_name`.
   - Define `async def require_auth(request: Request, _=Depends(verify_request)) -> str` (raises `401` if `not request.state.user_id`).
   - Define `async def require_admin(request: Request, _=Depends(verify_request)) -> str` (raises `401` if unauthenticated, `403` if `not request.state.is_admin`).
2. **`app/db/repository/storage.py`**:
   - Remove the `user_role != "admin" and song.meta.get("license") != "royalty-free"` check completely!
   - Add `guess_media_type(filename: str) -> str`, `parse_byte_range(range_header: str, file_size: int) -> tuple[int, int]` (raising `ValueError` on unsatisfiable range), `AudioStreamResult` dataclass, `get_song_audio_stream(song_id, range_header=None)` using `head_object` + `get_object(Range=...)` and yielding 64KB chunks.
   - Keep `get_song_audio_file(song_id)` (accepting optional ignored legacy arg for backwards compatibility) without admin/license check.
   - Add `upload_object(key, data, content_type=None)`, `delete_object(key)`, and `get_object_bytes(key)`.
3. **`app/server/router/songs.py`**:
   - Upgrade `GET /api/stream/{song_id}` with `Depends(require_auth)`:
     - Parses optional `Range` header (`416 Range Not Satisfiable` on invalid range).
     - Returns `StreamingResponse` with status `206` (when `Range` present) or `200`, `Accept-Ranges: bytes`, `Content-Range` (when `206`), `Content-Length`, detected `media_type`, and `Cache-Control: private, max-age=31536000`.
     - Calls `track_user_listen` using `request.state.user_uuid` ONLY when `stream.start == 0`.
     - Triggers `_best_effort_enqueue_missing(song)` on `stream.start == 0`.
   - Upgrade `GET /api/song/{song_id}/metadata`: normalizes `lyrics` with `normalize_lyrics()`, rewrites `s3://...` `cover_art` to `/api/songs/{song_id}/cover`, triggers `_best_effort_enqueue_missing(song)`.
   - Add `GET /api/songs/{song_id}/cover`: fetches internal `s3://...` cover art from Garage S3 and returns `Response(content=..., media_type=...)` with `Cache-Control: public, max-age=86400`.
4. **`app/server/router/users.py` & `app/server/router/playlists.py`**:
   - Replace `UUID(user_id)` with `request.state.user_uuid` so Clerk `user_...` IDs work everywhere without `ValueError`.
5. **`app/setup_app.py`**:
   - Handle `APP_HOST = os.getenv("APP_HOST", "localhost")` safely (previously crashed with `re.escape(None)` if `APP_HOST` unset!).
   - Add `lifespan(app)` context manager initializing tables (best-effort) and closing `QueueClient` on shutdown.
   - Mount `system_router`.

- [ ] **Step 4: Run tests to verify pass**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_streaming_and_auth.py"
```
Expected: PASS (5/5 tests).

- [ ] **Step 5: Commit**

```bash
git add app/server/security.py app/db/repository/storage.py app/server/router/songs.py app/server/router/users.py app/server/router/playlists.py app/setup_app.py app/test/test_streaming_and_auth.py
git commit -m "feat: require sign-in for open Range-enabled audio streaming and fix Clerk UUID handling"
```

---

### Task 5: User AI Generation Endpoints (`POST /api/songs/generate`, `GET /api/songs/generated`)

**Files:**
- Modify: `app/server/schema.py`
- Modify: `app/server/router/songs.py`
- Test: `app/test/test_generate_endpoints.py`

**Interfaces:**
- Consumes: Task 2 (`get_generated_songs_for_user`), Task 3 (`enqueue_song_generation`, `list_user_generation_jobs`), Task 4 (`require_auth`)
- Produces:
  - `app.server.schema.GenerateSongRequest(mood: str, duration_seconds: Optional[int] = None)`
  - `POST /api/songs/generate` (`202 Accepted`, auth required) → `{ job_id, status, mood, duration_seconds, created_at }`
  - `GET /api/songs/generated` (`200 OK`, auth required) → `{ songs: [...], jobs: [...] }`

- [ ] **Step 1: Write failing tests for AI generation endpoints**

Create `app/test/test_generate_endpoints.py`:
```python
"""Unit tests for POST /api/songs/generate and GET /api/songs/generated."""

import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4
from fastapi.testclient import TestClient


class TestGenerateEndpoints(unittest.TestCase):
    def _client(self, *, signed_in: bool = True, user_id: str = "user_lofi_1"):
        from app.setup_app import create_app
        from app.server import security
        from app.db.repository.base_db import normalize_user_id

        async def fake_verify(request):
            request.state.user_id = user_id if signed_in else None
            request.state.user_uuid = normalize_user_id(user_id) if signed_in else None
            request.state.user_payload = {"sub": user_id} if signed_in else None
            request.state.user_role = None
            request.state.is_admin = False
            request.state.user_name = "lofi"
            request.state.full_name = "LoFi Fan"
            return True

        app = create_app()
        app.dependency_overrides[security.verify_request] = fake_verify
        return TestClient(app)

    def test_generate_requires_auth(self):
        resp = self._client(signed_in=False).post("/api/songs/generate", json={"mood": "rainy jazz"})
        self.assertEqual(resp.status_code, 401)

    def test_generate_enqueues_mood_and_returns_202(self):
        from app.server.router import songs as songs_router

        jid = uuid4()
        now = datetime.now(timezone.utc)
        fake_res = MagicMock(
            job=MagicMock(job_id=jid, status="pending", created_at=now),
            created=True,
        )
        with patch.object(songs_router, "enqueue_song_generation", return_value=fake_res) as mock_enq:
            resp = self._client().post(
                "/api/songs/generate",
                json={"mood": "midnight coffee shop rain lo-fi", "duration_seconds": 45},
            )

        self.assertEqual(resp.status_code, 202)
        body = resp.json()
        self.assertEqual(body["job_id"], str(jid))
        self.assertEqual(body["status"], "pending")
        self.assertEqual(body["mood"], "midnight coffee shop rain lo-fi")
        self.assertEqual(body["duration_seconds"], 45)
        mock_enq.assert_called_once_with(
            user_id="user_lofi_1",
            mood="midnight coffee shop rain lo-fi",
            duration_seconds=45,
        )

    def test_generate_rejects_blank_mood(self):
        resp = self._client().post("/api/songs/generate", json={"mood": "   "})
        self.assertEqual(resp.status_code, 422)

    def test_get_generated_returns_user_songs_and_active_jobs(self):
        from app.server.router import songs as songs_router

        sid = str(uuid4())
        fake_songs = [
            {
                "song_id": sid,
                "title": "Midnight Coffee Rain",
                "artist_names": ["Sniffle AI"],
                "ai_generated": True,
                "meta": {"duration": 45, "generation_mood": "midnight coffee rain"},
            }
        ]
        fake_jobs = [{"job_id": str(uuid4()), "status": "pending", "mood": "sunny park beats"}]

        with patch.object(songs_router, "get_generated_songs_for_user", return_value=fake_songs), patch.object(
            songs_router, "list_user_generation_jobs", return_value=fake_jobs
        ):
            resp = self._client().get("/api/songs/generated")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data["songs"]), 1)
        self.assertEqual(data["songs"][0]["title"], "Midnight Coffee Rain")
        self.assertEqual(len(data["jobs"]), 1)
        self.assertEqual(data["jobs"][0]["status"], "pending")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_generate_endpoints.py"
```
Expected: FAIL (`404 Not Found` on `/api/songs/generate` and `/api/songs/generated`).

- [ ] **Step 3: Implement schemas and routes**

1. Add `GenerateSongRequest` (validating `mood` stripped, 1–500 chars; optional `duration_seconds` `5..180`), `GenerateSongResponse`, `GeneratedJobEntry`, `GeneratedFeedResponse`, `AdminUpdateSongRequest`, and `AdminRequeueRequest` to `app/server/schema.py`.
2. Add `POST /api/songs/generate` (`status_code=202`, `Depends(require_auth)`) and `GET /api/songs/generated` (`status_code=200`, `Depends(require_auth)`) to `app/server/router/songs.py`. Handle queue unavailability cleanly (`503 Service Unavailable` on `POST /api/songs/generate`; return `jobs: []` on `GET /api/songs/generated` so existing generated songs still load even if the queue DB is offline).

- [ ] **Step 4: Run tests to verify pass**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_generate_endpoints.py"
```
Expected: PASS (4/4 tests).

- [ ] **Step 5: Commit**

```bash
git add app/server/schema.py app/server/router/songs.py app/test/test_generate_endpoints.py
git commit -m "feat: add mood-based AI song generation and user generated feed endpoints"
```

---

### Task 6: Admin Song Upload (Single + Batch) & Catalog Management Router

**Files:**
- Create: `app/utils/audio_tags.py`
- Create: `app/server/router/admin.py`
- Modify: `app/setup_app.py`
- Test: `app/test/test_admin_router.py`

**Interfaces:**
- Consumes: Task 2 (`song_repo`, `artist_repo`, `playlist_repo`), Task 3 (`enqueue_missing_tasks_for_song`, `enqueue_specific_tasks`, `list_active_tasks_by_song`), Task 4 (`require_admin`, `storage.upload_object`, `storage.delete_object`)
- Produces:
  - `app.utils.audio_tags.extract_audio_metadata(filename: str, audio_bytes: bytes, info_json_bytes: Optional[bytes] = None) -> ExtractedAudioTags`
  - Admin endpoints (all `Depends(require_admin)`):
    - `GET /api/admin/me`
    - `GET /api/admin/songs`
    - `POST /api/admin/songs`
    - `POST /api/admin/songs/batch`
    - `PATCH /api/admin/songs/{song_id}`
    - `DELETE /api/admin/songs/{song_id}`
    - `POST /api/admin/songs/{song_id}/requeue`
    - `POST /api/admin/songs/scan-missing`

- [ ] **Step 1: Write failing Admin API & tag-extractor tests**

Create `app/test/test_admin_router.py`:
```python
"""Unit tests for Admin song management endpoints (single upload, batch upload, CRUD, scan-missing)."""

import io
import json
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4
import boto3
from fastapi.testclient import TestClient
from moto import mock_aws


@mock_aws
class TestAdminRouter(unittest.TestCase):
    def setUp(self):
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket="music-catalog")

    def _client(self, *, is_admin: bool = True, signed_in: bool = True):
        from app.setup_app import create_app
        from app.server import security
        from app.db.repository.base_db import normalize_user_id

        async def fake_verify(request):
            uid = "user_admin1" if is_admin else "user_normal1"
            request.state.user_id = uid if signed_in else None
            request.state.user_uuid = normalize_user_id(uid) if signed_in else None
            request.state.user_payload = {"sub": uid} if signed_in else None
            request.state.user_role = "admin" if is_admin else "user"
            request.state.is_admin = is_admin and signed_in
            request.state.user_name = "admin"
            request.state.full_name = "Admin User"
            return True

        app = create_app()
        app.dependency_overrides[security.verify_request] = fake_verify
        return TestClient(app)

    def test_non_admin_receives_403_on_admin_routes(self):
        client = self._client(is_admin=False, signed_in=True)
        resp = client.get("/api/admin/songs")
        self.assertEqual(resp.status_code, 403)

    def test_admin_me_returns_true_for_admin(self):
        resp = self._client(is_admin=True).get("/api/admin/me")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["is_admin"])

    def test_admin_single_upload_saves_to_s3_and_enqueues_enrichment(self):
        from app.server.router import admin as admin_router
        from app.db.repository import storage
        from app.db.schema import Artist, Song, SongMetadata

        aid = uuid4()
        sid = uuid4()
        fake_artist = Artist(person_id=aid, username="Nujabes", name="Nujabes", is_band=False)
        fake_song = Song(
            song_id=sid,
            title="Aruarian Dance",
            artist_ids=[aid],
            meta=SongMetadata(duration=250, object_file=f"{sid}.flac"),
        )
        info = json.dumps({
            "id": "yt123",
            "title": "Aruarian Dance",
            "artists": ["Nujabes"],
            "duration": 250,
            "upload_date": "20240115",
        }).encode()

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", return_value=fake_song
        ), patch.object(
            admin_router, "enqueue_missing_tasks_for_song", return_value=["get_embedding", "get_genre", "get_lyrics", "get_audio_features"]
        ) as mock_enq:
            resp = self._client().post(
                "/api/admin/songs",
                files={
                    "audio_file": ("aruarian.flac", io.BytesIO(b"fLaCfakeaudio"), "audio/flac"),
                    "info_json": ("aruarian.info.json", io.BytesIO(info), "application/json"),
                },
            )

        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["song"]["title"], "Aruarian Dance")
        self.assertEqual(len(data["enqueued_tasks"]), 4)
        mock_enq.assert_called_once()

    def test_admin_batch_upload_pairs_audio_and_info_json(self):
        from app.server.router import admin as admin_router
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        aid = uuid4()

        def fake_insert(song, audio_embedding=None):
            return song

        info1 = json.dumps({"id": "a1", "title": "Track One", "artists": ["LoFi Artist"], "duration": 180, "upload_date": "20250101"}).encode()
        info2 = json.dumps({"id": "a2", "title": "Track Two", "artists": ["LoFi Artist"], "duration": 195, "upload_date": "20250102"}).encode()

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", side_effect=fake_insert
        ), patch.object(
            admin_router, "enqueue_missing_tasks_for_song", return_value=["get_embedding", "get_genre", "get_lyrics", "get_audio_features"]
        ):
            resp = self._client().post(
                "/api/admin/songs/batch",
                files=[
                    ("files", ("01 - one.flac", io.BytesIO(b"fLaC111"), "audio/flac")),
                    ("files", ("01 - one.info.json", io.BytesIO(info1), "application/json")),
                    ("files", ("02 - two.mp3", io.BytesIO(b"ID3222"), "audio/mpeg")),
                    ("files", ("02 - two.info.json", io.BytesIO(info2), "application/json")),
                ],
            )

        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(len(body["succeeded"]), 2)
        self.assertEqual(len(body["failed"]), 0)

    def test_admin_delete_removes_db_and_s3_object(self):
        from app.server.router import admin as admin_router
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        self.s3.put_object(Bucket="music-catalog", Key="del_me.flac", Body=b"audio")
        deleted_song = Song(song_id=sid, title="Delete Me", artist_ids=[uuid4()], meta=SongMetadata(object_file="del_me.flac"))

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "delete_song", return_value=deleted_song
        ):
            resp = self._client().delete(f"/api/admin/songs/{sid}")

        self.assertEqual(resp.status_code, 200)
        objs = self.s3.list_objects_v2(Bucket="music-catalog")
        self.assertEqual(objs.get("KeyCount", 0), 0)

    def test_admin_scan_missing_enqueues_per_song_tasks(self):
        from app.server.router import admin as admin_router

        s1, s2 = uuid4(), uuid4()
        rows = [
            {"song_id": s1, "meta": {"genres": [], "lyrics": None, "bpm": 0, "key": "", "sampling_rate": 0}, "vector": None, "ai_generated": False},
            {"song_id": s2, "meta": {"genres": ["Lo-Fi"], "lyrics": None, "bpm": 80, "key": "C", "sampling_rate": 44100}, "vector": [0.1, 0.2], "ai_generated": True},
        ]
        with patch.object(admin_router, "get_all_songs_with_health", return_value=rows), patch.object(
            admin_router, "enqueue_missing_tasks_for_song", side_effect=[["get_embedding", "get_genre", "get_lyrics", "get_audio_features"], []]
        ):
            resp = self._client().post("/api/admin/songs/scan-missing")

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["songs_scanned"], 2)
        self.assertEqual(body["jobs_enqueued"], 4)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_admin_router.py"
```
Expected: FAIL (`404 Not Found` / `ModuleNotFoundError: app.server.router.admin`).

- [ ] **Step 3: Implement `app/utils/audio_tags.py`, `app/server/router/admin.py`, and mount in `app/setup_app.py`**

1. **`app/utils/audio_tags.py`**:
   - Uses `mutagen.File(io.BytesIO(audio_bytes))` (gracefully catching parse errors on minimal/mock audio files) to read `duration`, `sampling_rate`, `title`, `artists`, `album`, `release_date`, and optional embedded picture bytes.
   - Merges `.info.json` fields (`title`, `artists`/`uploader`, `album`, `duration`/`duration_string`, `release_date`/`upload_date`, `age_limit`, `thumbnail`, `description`, `id`) matching `populate_music_catalog.py`.
   - Applies explicit form overrides on top.
2. **`app/server/router/admin.py`**:
   - All routes depend on `Depends(require_admin)`.
   - Implements `GET /api/admin/me`, `GET /api/admin/songs`, `POST /api/admin/songs`, `POST /api/admin/songs/batch`, `PATCH /api/admin/songs/{song_id}`, `DELETE /api/admin/songs/{song_id}`, `POST /api/admin/songs/{song_id}/requeue`, and `POST /api/admin/songs/scan-missing`.
3. **`app/setup_app.py`**:
   - Include `admin_router` and `system_router`.

- [ ] **Step 4: Run tests to verify pass**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_admin_router.py"
```
Expected: PASS (6/6 tests).

- [ ] **Step 5: Commit**

```bash
git add app/utils/audio_tags.py app/server/router/admin.py app/setup_app.py app/test/test_admin_router.py
git commit -m "feat: add admin song management router with single/batch upload and scan-missing"
```

---

### Task 7: Capable-Machine Worker CLI (`app/worker/`) & `populate_music_catalog.py` Update

**Files:**
- Create: `app/worker/__init__.py`
- Create: `app/worker/handlers.py`
- Create: `app/worker/cli.py`
- Modify: `app/utils/populate_music_catalog.py`
- Test: `app/test/test_worker_cli.py`
- Modify: `app/test/test_pop_script.py`

**Interfaces:**
- Consumes: Task 2 (`song_repo`, `get_or_create_ai_artist`), Task 3 (`get_queue_client`, `sniffle_tasks`), Task 4 (`storage`), existing ML utils (`genre_classifier.get_genre`, `lyrics_generator.get_lyrics`, `recommendations.get_audio_embedding`)
- Produces:
  - `app.worker.handlers.handle_job(job: Any) -> dict` (dispatches all 6 task types)
  - `app.worker.cli.process_one(queue: Any, *, worker_id: str, task_types: Optional[list[str]] = None, lease_seconds: float = 600.0) -> bool`
  - CLI: `python -m app.worker.cli --once | --poll N | --scan-missing [--tasks ...]`

- [ ] **Step 1: Write failing worker handler & CLI tests**

Create `app/test/test_worker_cli.py`:
```python
"""Unit tests for capable-machine worker CLI and all 6 task handlers (zero ML weights loaded)."""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4
import boto3
from moto import mock_aws


@mock_aws
class TestWorkerHandlersAndCli(unittest.TestCase):
    def setUp(self):
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket="music-catalog")
        self.s3.put_object(Bucket="music-catalog", Key="s1.flac", Body=b"fLaCfakeaudio")

    def test_handle_get_embedding_downloads_and_upserts(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(song_id=sid, title="Test", artist_ids=[uuid4()], meta=SongMetadata(object_file="s1.flac"))
        job = MagicMock(job_id=uuid4(), task_type="get_embedding", payload={"song_id": str(sid)})

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song
        ), patch.object(
            handlers, "_compute_embedding", return_value=[0.25, 0.75]
        ), patch.object(
            handlers, "upsert_song_embedding", return_value=True
        ) as mock_upsert:
            result = handlers.handle_job(job)

        self.assertEqual(result["dimensions"], 2)
        mock_upsert.assert_called_once_with(sid, [0.25, 0.75])

    def test_handle_get_genre_and_get_lyrics_update_song_meta(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(song_id=sid, title="Test", artist_ids=[uuid4()], meta=SongMetadata(object_file="s1.flac"))

        genre_job = MagicMock(job_id=uuid4(), task_type="get_genre", payload={"song_id": str(sid)})
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song
        ), patch.object(handlers, "_compute_genres", return_value=["Lo-Fi", "Jazz"]), patch.object(
            handlers, "update_song"
        ) as mock_update:
            res = handlers.handle_job(genre_job)
        self.assertEqual(res["genres"], ["Lo-Fi", "Jazz"])
        mock_update.assert_called_once_with(sid, meta_updates={"genres": ["Lo-Fi", "Jazz"]})

        lyrics_job = MagicMock(job_id=uuid4(), task_type="get_lyrics", payload={"song_id": str(sid)})
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song
        ), patch.object(
            handlers,
            "_compute_lyrics",
            return_value=("hello rain", [{"start": 0.0, "end": 2.0, "text": "hello rain"}]),
        ), patch.object(handlers, "update_song") as mock_update2:
            res2 = handlers.handle_job(lyrics_job)
        self.assertEqual(res2["chunk_count"], 1)
        called_meta = mock_update2.call_args.kwargs["meta_updates"]["lyrics"]
        self.assertEqual(called_meta["text"], "hello rain")
        self.assertEqual(called_meta["chunks"][0]["time"], 0.0)

    def test_handle_generate_song_invokes_audio_cpp_cmd_and_chains_tasks(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Artist, Song

        ai_artist = Artist(person_id=uuid4(), username="sniffle-ai", name="Sniffle AI", is_band=False)
        job = MagicMock(
            job_id=uuid4(),
            task_type="generate_song",
            payload={"user_id": "user_2abc", "mood": "warm vinyl rain lo-fi", "duration_seconds": 30},
        )
        # Safe lightweight python one-liner acting as fake audio.cpp CLI
        fake_cmd = f'{sys.executable} -c "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b\'RIFFfakewav\')" "{{output_path}}"'

        def fake_insert(song, audio_embedding=None):
            return song

        with patch.dict(os.environ, {"AUDIO_CPP_CMD": fake_cmd, "AUDIO_CPP_MODEL_NAME": "stable-audio-open"}), patch.object(
            storage, "get_s3_client", return_value=self.s3
        ), patch.object(
            handlers, "get_or_create_ai_artist", return_value=ai_artist
        ), patch.object(
            handlers, "_extract_audio_features", return_value={"duration": 30, "bpm": 78, "key": "D", "sampling_rate": 44100}
        ), patch.object(
            handlers, "insert_song", side_effect=fake_insert
        ) as mock_insert, patch.object(
            handlers, "enqueue_specific_tasks", return_value=["get_embedding", "get_genre"]
        ) as mock_enq_tasks, patch.object(
            handlers, "enqueue_cover_art_generation"
        ) as mock_enq_cover:
            result = handlers.handle_job(job)

        self.assertIn("song_id", result)
        saved_song: Song = mock_insert.call_args.args[0]
        self.assertEqual(saved_song.artist_ids, [ai_artist.person_id])
        self.assertEqual(saved_song.meta.generated_for_user_id, "user_2abc")
        self.assertEqual(saved_song.meta.generation_mood, "warm vinyl rain lo-fi")
        mock_enq_tasks.assert_called_once()
        mock_enq_cover.assert_called_once()

    def test_handle_generate_cover_art_uploads_image_and_updates_song(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(song_id=sid, title="Rainy Beats", artist_ids=[uuid4()], meta=SongMetadata(object_file="generated/x.wav"))
        job = MagicMock(
            job_id=uuid4(),
            task_type="generate_cover_art",
            payload={"song_id": str(sid), "title": "Rainy Beats", "mood": "rainy lo-fi"},
        )
        fake_cover_cmd = f'{sys.executable} -c "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b\'\\x89PNGfake\')" "{{output_path}}"'

        with patch.dict(os.environ, {"COVER_ART_CMD": fake_cover_cmd}), patch.object(
            storage, "get_s3_client", return_value=self.s3
        ), patch.object(handlers, "get_song", return_value=song), patch.object(
            handlers, "update_song"
        ) as mock_update:
            result = handlers.handle_job(job)

        self.assertEqual(result["cover_key"], f"covers/{sid}.png")
        mock_update.assert_called_once_with(sid, meta_updates={"cover_art": f"s3://covers/{sid}.png"})

    def test_cli_process_one_completes_or_fails_via_homelab_queue(self):
        from app.worker import cli

        jid = uuid4()
        job = MagicMock(job_id=jid, task_type="get_genre", payload={"song_id": str(uuid4())})
        mock_queue = MagicMock()
        mock_queue.dequeue.return_value = job

        with patch.object(cli, "handle_job", return_value={"genres": ["Jazz"]}):
            processed = cli.process_one(mock_queue, worker_id="gpu-1", task_types=["get_genre"])

        self.assertTrue(processed)
        mock_queue.complete.assert_called_once_with(jid, worker_id="gpu-1", result={"genres": ["Jazz"]})

        # Failure path calls queue.fail
        mock_queue.reset_mock()
        mock_queue.dequeue.return_value = job
        with patch.object(cli, "handle_job", side_effect=RuntimeError("OOM")):
            processed = cli.process_one(mock_queue, worker_id="gpu-1")
        self.assertTrue(processed)
        mock_queue.fail.assert_called_once_with(jid, error="OOM", worker_id="gpu-1")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_worker_cli.py"
```
Expected: FAIL (`ModuleNotFoundError: No module named 'app.worker'`).

- [ ] **Step 3: Implement `app/worker/handlers.py`, `app/worker/cli.py`, and update `app/utils/populate_music_catalog.py`**

1. **`app/worker/handlers.py`**:
   - Helper `_download_song_to_tempfile(song)` downloads `song.meta["object_file"]` from Garage S3 into a temporary directory (auto-cleaned via `TemporaryDirectory`).
   - Safe command formatter `_build_command(template, substitutions)` splits `template` with `shlex.split`, replaces `{mood}`, `{prompt}`, `{title}`, `{duration}`, `{output_path}`, `{seed}` token-by-token (never `shell=True`), and invokes `subprocess.run(..., check=True, capture_output=True, text=True)`.
   - Implements all 6 task handlers (`get_embedding`, `get_genre`, `get_lyrics`, `get_audio_features`, `generate_song`, `generate_cover_art`) + `handle_job(job)` dispatcher.
2. **`app/worker/cli.py`**:
   - Argparse CLI supporting `--once`, `--poll SECONDS`, `--tasks CSV`, `--scan-missing`, `--worker-id NAME` (default `socket.gethostname()`), `--lease-seconds FLOAT` (default `600`).
   - `process_one(queue, worker_id, task_types, lease_seconds)` calls `queue.dequeue(...)`, runs `handle_job(job)`, calls `queue.complete(job.job_id, worker_id=worker_id, result=result)` on success, or `queue.fail(job.job_id, error=str(exc), worker_id=worker_id)` on failure.
3. **`app/utils/populate_music_catalog.py`**:
   - Run genre, lyrics, and audio embedding steps in separate `try/except` blocks so one model failing doesn't skip the other two.
   - Pass `audio_embedding` (or `None`, never `[0]*1024`) to `insert_song`.
   - Call `enqueue_missing_tasks_for_song(song.song_id, ...)` best-effort after inserting each song so any failed step is automatically queued in `homelab-queue`.
4. Update `app/test/test_pop_script.py` to keep all existing assertions passing and verify missing tasks are enqueued on model failure.

- [ ] **Step 4: Run the full Phase 1 test suite**

Run:
```bash
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_pi_runtime.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_schema_and_repos.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_queue_integration.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_streaming_and_auth.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_generate_endpoints.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_admin_router.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_worker_cli.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_song_ordering.py"
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3 -m unittest discover -s app/test -v -p "test_pop_script.py"
```
Expected: Every test file PASSES with 0 failures and 0 errors, using minimal RAM and zero Docker containers.

- [ ] **Step 5: Commit**

```bash
git add app/worker/ app/utils/populate_music_catalog.py app/test/test_worker_cli.py app/test/test_pop_script.py
git commit -m "feat: add capable-machine worker CLI and enqueue failed populate_music_catalog tasks"
```
