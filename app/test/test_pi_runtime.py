"""
-------------------------------------------------------
Unit tests verifying Raspberry Pi lightweight runtime, DB defaults, and fixes
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import ast
import inspect
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient


WORKTREE_ROOT = Path(__file__).resolve().parents[2]


class TestPiRuntimeAndCleanup(unittest.TestCase):
    def test_conn_has_no_mongo_and_defaults_to_automatic_sniffle(self):
        from app.db import conn

        self.assertFalse(hasattr(conn, "get_mongo_conn"))
        self.assertNotEqual(conn.DEFAULT_POSTGRES_DB, "postgres")
        self.assertEqual(conn.DEFAULT_POSTGRES_DB, "automatic_sniffle")

    def test_conn_postgres_defaults_and_env_override(self):
        from app.db import conn

        env = {
            "RELDB_USER": "homelab",
            "RELDB_PASS": "secret",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            conn.psycopg2, "connect"
        ) as mock_connect, patch.object(conn, "create_engine") as mock_engine:
            conn.get_postgres_conn()
            conn.get_postgres_engine()

        self.assertEqual(mock_connect.call_args.kwargs["database"], "automatic_sniffle")
        self.assertTrue(
            mock_engine.call_args.args[0].endswith("/automatic_sniffle")
        )

        env["POSTGRES_DB"] = "custom_sniffle"
        with patch.dict(os.environ, env, clear=True), patch.object(
            conn.psycopg2, "connect"
        ) as mock_connect, patch.object(conn, "create_engine") as mock_engine:
            conn.get_postgres_conn()
            conn.get_postgres_engine()

        self.assertEqual(mock_connect.call_args.kwargs["database"], "custom_sniffle")
        self.assertTrue(mock_engine.call_args.args[0].endswith("/custom_sniffle"))

    def test_base_db_get_db_name_defaults_to_automatic_sniffle(self):
        from app.db.repository import base_db

        self.assertTrue(callable(base_db.get_db_name))
        self.assertNotEqual(base_db.POST_DB, "music_catalog")
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(base_db.get_db_name(), base_db.POST_DB)
            self.assertEqual(base_db.get_db_name(), "automatic_sniffle")

    def test_recommendations_runs_with_pure_numpy_without_importing_torch(self):
        from app.utils import recommendations

        s1, s2, s3 = str(uuid4()), str(uuid4()), str(uuid4())
        fake_embeddings = [
            {"song_id": s1, "vector": [1.0, 0.0, 0.0, 0.0]},
            {"song_id": s2, "vector": [0.95, 0.05, 0.0, 0.0]},
            {"song_id": s3, "vector": [0.0, 0.0, 1.0, 0.0]},
        ]
        with patch.object(
            recommendations, "get_all_embeddings", return_value=fake_embeddings
        ):
            rec_ids, scores = recommendations.content_based_recommendation(
                [s1], top_k=2
            )

        self.assertEqual(len(rec_ids), 2)
        self.assertNotIn(s1, rec_ids)
        self.assertEqual(set(rec_ids), {s2, s3})
        self.assertEqual(len(scores), 2)
        self.assertTrue(all(isinstance(score, float) for score in scores))
        src = inspect.getsource(recommendations.content_based_recommendation)
        self.assertNotIn("torch.", src)

    def test_recommendations_has_no_top_level_ml_imports_and_supports_prev_sessions(self):
        from app.utils import recommendations

        rec_path = WORKTREE_ROOT / "app" / "utils" / "recommendations.py"
        tree = ast.parse(rec_path.read_text())
        top_level_imports = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level_imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level_imports.add(node.module.split(".")[0])

        self.assertFalse({"torch", "torchaudio", "transformers"} & top_level_imports)
        self.assertTrue(callable(recommendations.get_audio_embedding))

        s1, s2, s3 = uuid4(), uuid4(), uuid4()
        fake_embeddings = [
            {"song_id": s1, "vector": [1.0, 0.0, 0.0, 0.0]},
            {"song_id": s2, "vector": [0.9, 0.1, 0.0, 0.0]},
            {"song_id": s3, "vector": [0.0, 0.0, 1.0, 0.0]},
        ]
        with patch.object(
            recommendations, "get_all_embeddings", return_value=fake_embeddings
        ):
            rec_ids, scores = recommendations.content_based_recommendation(
                [s1], top_k=2, prev_sessions=[s2]
            )
        self.assertEqual(set(rec_ids), {str(s2), str(s3)})
        self.assertEqual(len(scores), 2)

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
        self.assertTrue(callable(create_playlist))
        self.assertTrue(callable(delete_playlist))
        self.assertTrue(callable(get_all_artists_index))
        self.assertTrue(callable(get_all_playlists_index))
        self.assertTrue(callable(get_all_songs_index))
        self.assertTrue(callable(get_artist))
        self.assertTrue(callable(get_playlist_db))
        self.assertTrue(callable(get_songs_by_artist))
        self.assertTrue(callable(get_songs_in_playlist))
        self.assertTrue(callable(remove_song_from_playlist))
        self.assertTrue(callable(reorder_song_in_playlist))
        self.assertIsNotNone(AccessDeniedError)

    def test_repository_modules_avoid_top_level_ensure_table_exists(self):
        for rel_path in (
            "app/db/repository/playlist_repo.py",
            "app/db/repository/user_repo.py",
        ):
            tree = ast.parse((WORKTREE_ROOT / rel_path).read_text())
            top_level_calls = [
                node.value.func.id
                for node in tree.body
                if isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
            ]
            self.assertNotIn("ensure_table_exists", top_level_calls, rel_path)

    def test_playlist_repo_add_song_to_playlist_is_not_shadowed(self):
        from app.db.repository import playlist_repo

        sig = inspect.signature(playlist_repo.add_song_to_playlist)
        self.assertEqual(list(sig.parameters.keys()), ["playlist_id", "song_id", "position"])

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

    def test_genre_classifier_imports_cleanly_without_top_level_ml_imports(self):
        gc_path = WORKTREE_ROOT / "app" / "utils" / "genre_classifier.py"
        tree = ast.parse(gc_path.read_text())
        top_level_imports = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                top_level_imports.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_level_imports.add(node.module.split(".")[0])

        self.assertFalse({"torch", "transformers", "torchvision"} & top_level_imports)

        from app.utils import genre_classifier

        self.assertEqual(genre_classifier.BATCH_SIZE, 3)
        self.assertTrue(genre_classifier.MODEL_PATH.endswith(os.path.join("app", "models", "genre_classifier")))
        self.assertTrue(callable(genre_classifier._get_labels_above_threshold))
        self.assertTrue(callable(genre_classifier.get_genre))
        self.assertEqual(
            genre_classifier._get_labels_above_threshold(
                [{"label": "Rock", "score": 0.5}, {"label": "Pop", "score": 0.3}, {"label": "Jazz", "score": 0.2}]
            ),
            ["Rock", "Pop"],
        )

    def test_lyrics_generator_fallback_and_unavailable_error(self):
        from app.utils import lyrics_generator

        with tempfile.NamedTemporaryFile(suffix=".wav") as audio_tmp:
            fake_segment = types.SimpleNamespace(id=0, start=0.0, end=1.5, text="la la")
            fake_fw_model = MagicMock()
            fake_fw_model.transcribe.return_value = ([fake_segment], MagicMock())
            fake_fw_module = types.ModuleType("faster_whisper")
            fake_fw_module.WhisperModel = MagicMock(return_value=fake_fw_model)

            with patch.dict(
                sys.modules,
                {"mlx_whisper": None, "faster_whisper": fake_fw_module},
            ):
                texts, chunks = lyrics_generator.get_lyrics([audio_tmp.name])

            self.assertEqual(texts, ["la la"])
            self.assertEqual(
                chunks, [[{"id": 0, "start": 0.0, "end": 1.5, "text": "la la"}]]
            )

            with patch.dict(
                sys.modules, {"mlx_whisper": None, "faster_whisper": None}
            ):
                with self.assertRaises(RuntimeError):
                    lyrics_generator.get_lyrics([audio_tmp.name])

    def test_system_router_imports_cleanly(self):
        from app.server.router import system

        self.assertIsNotNone(system.router)

    def test_system_router_health_endpoint(self):
        from app.server.router import system

        test_app = FastAPI()
        test_app.include_router(system.router)
        client = TestClient(test_app)
        response = client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_infra_files_match_pi_deployment_split(self):
        compose_text = (WORKTREE_ROOT / "docker" / "compose.yaml").read_text()
        self.assertNotIn("nosql:", compose_text)
        self.assertNotIn("reldb:", compose_text)
        self.assertNotIn("objstore:", compose_text)
        self.assertIn("POSTGRES_DB=${POSTGRES_DB:-automatic_sniffle}", compose_text)
        self.assertIn("QUEUE_DB_NAME=${QUEUE_DB_NAME:-queue}", compose_text)

        dockerfile_text = (WORKTREE_ROOT / "docker" / "dockerfile").read_text()
        self.assertIn("FROM python:3.12-slim", dockerfile_text)
        self.assertIn("app/main.py", dockerfile_text)

        req_text = (WORKTREE_ROOT / "requirements.txt").read_text()
        for heavy_pkg in ("torch", "torchaudio", "transformers", "pymongo", "minio", "mlx-whisper", "faster-whisper"):
            self.assertNotIn(heavy_pkg, req_text)
        self.assertIn("homelab-queue", req_text)

        worker_req_path = WORKTREE_ROOT / "requirements-worker.txt"
        self.assertTrue(worker_req_path.exists())
        worker_req_text = worker_req_path.read_text()
        self.assertIn("-r requirements.txt", worker_req_text)
        self.assertIn("torch", worker_req_text)
        self.assertIn("faster-whisper", worker_req_text)

        env_example_path = WORKTREE_ROOT / ".env.example"
        self.assertTrue(env_example_path.exists())
        env_text = env_example_path.read_text()
        self.assertIn("POSTGRES_DB=automatic_sniffle", env_text)
        self.assertIn("QUEUE_DB_NAME=queue", env_text)
        self.assertIn("RELDB_USER", env_text)
        self.assertIn("RELDB_PASS", env_text)
        self.assertIn("numpy>=2.0.0,<2.5.0", worker_req_text)

    def test_conn_base_db_and_storage_resolve_env_dynamically_while_preserving_patches(self):
        from app.db import conn
        from app.db.repository import base_db, storage

        # 1. conn falls back to POSTGRES_USERNAME / POSTGRES_PASSWORD and reads dynamic host/port
        env_fallback = {
            "POSTGRES_USERNAME": "pg_user",
            "POSTGRES_PASSWORD": "pg_secret",
            "RELDB_HOST": "10.0.0.42",
            "RELDB_PORT": "5439",
            "POSTGRES_DB": "dynamic_db",
            "OBJSTORE_HOST": "10.0.0.43",
            "OBJSTORE_PORT": "3905",
            "AWS_ACCESS_KEY_ID": "ak",
            "AWS_SECRET_ACCESS_KEY": "sk",
            "AWS_DEFAULT_REGION": "garage",
            "S3_BUCKET_NAME": "dynamic-bucket",
        }
        with patch.dict(os.environ, env_fallback, clear=True), patch.object(
            conn.psycopg2, "connect"
        ) as mock_connect, patch.object(conn, "create_engine") as mock_engine, patch.object(
            conn.boto3, "client"
        ) as mock_boto:
            conn.get_postgres_conn()
            conn.get_postgres_engine()
            conn.get_s3_client()

            self.assertEqual(base_db.get_db_name(), "dynamic_db")
            self.assertEqual(storage.get_bucket_name(), "dynamic-bucket")

        self.assertEqual(mock_connect.call_args.kwargs["host"], "10.0.0.42")
        self.assertEqual(mock_connect.call_args.kwargs["port"], "5439")
        self.assertEqual(mock_connect.call_args.kwargs["user"], "pg_user")
        self.assertEqual(mock_connect.call_args.kwargs["password"], "pg_secret")
        self.assertEqual(mock_connect.call_args.kwargs["database"], "dynamic_db")
        self.assertIn("pg_user:pg_secret@10.0.0.42:5439/dynamic_db", mock_engine.call_args.args[0])
        self.assertEqual(mock_boto.call_args.kwargs["endpoint_url"], "http://10.0.0.43:3905")

        # 2. Monkeypatching module attributes applies when env var is unset
        env_no_port = {k: v for k, v in env_fallback.items() if k != "RELDB_PORT"}
        with patch.dict(os.environ, env_no_port, clear=True), patch.object(
            conn, "POSTGRES_PORT", "59999"
        ), patch.object(conn.psycopg2, "connect") as mock_connect_patched, patch.object(
            base_db, "POST_DB", "patched_db"
        ), patch.object(
            storage, "S3_BUCKET_NAME", "patched-bucket"
        ):
            conn.get_postgres_conn()
            self.assertEqual(base_db.get_db_name(), "patched_db")
            self.assertEqual(storage.get_bucket_name(), "patched-bucket")
        self.assertEqual(mock_connect_patched.call_args.kwargs["port"], "59999")

        # 3. base_db query helpers pass get_db_name() dynamically rather than stale POST_DB
        mock_pg_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"ok": 1}
        mock_cursor.fetchall.return_value = [{"ok": 1}]
        mock_pg_conn.cursor.return_value.__enter__.return_value = mock_cursor
        with patch.dict(os.environ, {"POSTGRES_DB": "runtime_sniffle"}, clear=True), patch.object(
            base_db, "get_postgres_conn", return_value=mock_pg_conn
        ) as mock_get_conn:
            base_db.run("SELECT 1")
            base_db.fetch_one("SELECT 1")
            base_db.fetch_all("SELECT 1")
            base_db.upsert_one("SELECT 1")
        for call in mock_get_conn.call_args_list:
            self.assertEqual(call.args[0], "runtime_sniffle")

    def test_cors_allows_madebystein_subdomains(self):
        from fastapi.testclient import TestClient
        from app.setup_app import create_app

        client = TestClient(create_app())
        resp = client.options(
            "/api/songs",
            headers={
                "Origin": "https://music.madebystein.dev",
                "Access-Control-Request-Method": "GET",
            },
        )
        self.assertEqual(
            resp.headers.get("access-control-allow-origin"),
            "https://music.madebystein.dev",
        )


if __name__ == "__main__":
    unittest.main()
