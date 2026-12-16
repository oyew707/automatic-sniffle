"""
-------------------------------------------------------
Unit tests for homelab-queue client wiring and granular Sniffle task detection
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
import sys
import unittest
from datetime import datetime, timezone
from enum import Enum
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4


class _FakeJobStatus(str, Enum):
    """
    -------------------------------------------------------
    Fakejobstatus model/helper class.
    -------------------------------------------------------
    """
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TestQueueIntegration(unittest.TestCase):
    def test_build_queue_dsn_prefers_homelab_queue_dsn(self):
        from app.queue.client import build_queue_dsn

        with patch.dict(
            os.environ,
            {"HOMELAB_QUEUE_DSN": "postgresql://u:p@pi:5432/queue"},
            clear=True,
        ):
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

    def test_build_queue_dsn_defaults_queue_db_and_returns_none_without_creds(self):
        from app.queue.client import build_queue_dsn

        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(build_queue_dsn())

        with patch.dict(
            os.environ,
            {"RELDB_USER": "homelab", "RELDB_PASS": "pw"},
            clear=True,
        ):
            self.assertEqual(
                build_queue_dsn(),
                "postgresql://homelab:pw@localhost:5432/queue",
            )

        with patch.dict(
            os.environ,
            {
                "POSTGRES_USERNAME": "pg_user",
                "POSTGRES_PASSWORD": "pg@pass",
                "RELDB_HOST": "10.0.0.5",
            },
            clear=True,
        ):
            self.assertEqual(
                build_queue_dsn(),
                "postgresql://pg_user:pg%40pass@10.0.0.5:5432/queue",
            )

    def test_get_and_close_queue_client_handles_missing_package_and_singleton(self):
        from app.queue import client as queue_client

        queue_client.close_queue_client()

        with patch.dict(sys.modules, {"homelab_queue": None}):
            with patch.dict(
                os.environ,
                {"HOMELAB_QUEUE_DSN": "postgresql://u:p@pi:5432/queue"},
                clear=True,
            ):
                self.assertIsNone(queue_client.get_queue_client())

        fake_instance = MagicMock()
        fake_queue_cls = MagicMock()
        fake_queue_cls.from_dsn.return_value = fake_instance
        fake_module = SimpleNamespace(QueueClient=fake_queue_cls)

        with patch.dict(sys.modules, {"homelab_queue": fake_module}):
            with patch.dict(
                os.environ,
                {"HOMELAB_QUEUE_DSN": "postgresql://u:p@pi:5432/queue"},
                clear=True,
            ):
                first = queue_client.get_queue_client()
                second = queue_client.get_queue_client()

        self.assertIs(first, fake_instance)
        self.assertIs(second, fake_instance)
        fake_queue_cls.from_dsn.assert_called_once_with(
            "postgresql://u:p@pi:5432/queue",
            min_pool_size=1,
            max_pool_size=5,
        )
        fake_instance.open.assert_called_once_with(wait=True)

        queue_client.close_queue_client()
        fake_instance.close.assert_called_once()

    def test_detect_missing_tasks_flags_zero_embedding_and_missing_fields(self):
        from app.queue.sniffle_tasks import (
            TASK_GET_AUDIO_FEATURES,
            TASK_GET_EMBEDDING,
            TASK_GET_GENRE,
            TASK_GET_LYRICS,
            detect_missing_tasks,
        )

        meta = {
            "genres": [],
            "lyrics": {"text": ""},
            "bpm": 0,
            "key": "",
            "sampling_rate": 0,
        }
        missing = detect_missing_tasks(meta, [0.0] * 1024, is_ai_artist=False)
        self.assertEqual(
            set(missing),
            {
                TASK_GET_EMBEDDING,
                TASK_GET_GENRE,
                TASK_GET_LYRICS,
                TASK_GET_AUDIO_FEATURES,
            },
        )

    def test_detect_missing_tasks_skips_lyrics_for_ai_artist_and_accepts_complete_song(
        self,
    ):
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
        meta = {
            "genres": None,
            "lyrics": None,
            "bpm": 120,
            "key": "A",
            "sampling_rate": 44100,
        }

        enqueued = enqueue_missing_tasks_for_song(sid, meta, None, queue=mock_queue)
        self.assertEqual(set(enqueued), {"get_embedding", "get_genre", "get_lyrics"})
        self.assertEqual(mock_queue.enqueue.call_count, 3)

        called_tasks = {
            call.kwargs["task_type"]: call.kwargs["dedupe_key"]
            for call in mock_queue.enqueue.call_args_list
        }
        self.assertEqual(called_tasks["get_embedding"], f"get_embedding:{sid}")
        self.assertEqual(called_tasks["get_genre"], f"get_genre:{sid}")
        self.assertEqual(called_tasks["get_lyrics"], f"get_lyrics:{sid}")
        for call in mock_queue.enqueue.call_args_list:
            self.assertEqual(call.kwargs["app_name"], APP_NAME)

    def test_enqueue_specific_tasks_force_enqueues_and_validates(self):
        from app.queue.sniffle_tasks import (
            APP_NAME,
            TASK_GET_AUDIO_FEATURES,
            TASK_GET_GENRE,
            enqueue_specific_tasks,
        )

        mock_queue = MagicMock()
        sid = uuid4()
        enqueued = enqueue_specific_tasks(
            sid,
            [TASK_GET_AUDIO_FEATURES, TASK_GET_GENRE],
            queue=mock_queue,
            extra_payload={"triggered_by": "admin"},
        )
        self.assertEqual(enqueued, [TASK_GET_AUDIO_FEATURES, TASK_GET_GENRE])
        self.assertEqual(mock_queue.enqueue.call_count, 2)

        first_call = mock_queue.enqueue.call_args_list[0].kwargs
        self.assertEqual(first_call["app_name"], APP_NAME)
        self.assertEqual(first_call["task_type"], TASK_GET_AUDIO_FEATURES)
        self.assertEqual(
            first_call["payload"],
            {"song_id": str(sid), "triggered_by": "admin"},
        )
        self.assertIsNone(first_call["dedupe_key"])
        self.assertEqual(first_call["priority"], 15)

        with self.assertRaises(ValueError):
            enqueue_specific_tasks(sid, ["invalid_task"], queue=mock_queue)

    def test_enqueue_song_generation_sets_mood_and_priority(self):
        from app.queue.sniffle_tasks import (
            APP_NAME,
            TASK_GENERATE_SONG,
            enqueue_song_generation,
        )

        mock_queue = MagicMock()
        fake_job = MagicMock(
            job_id=uuid4(),
            status="pending",
            payload={"mood": "chill rain lo-fi"},
            created_at=datetime.now(timezone.utc),
        )
        mock_queue.enqueue.return_value = MagicMock(job=fake_job, created=True)

        result = enqueue_song_generation(
            "user_2abc", "chill rain lo-fi", duration_seconds=45, queue=mock_queue
        )
        self.assertEqual(result.job.job_id, fake_job.job_id)
        mock_queue.enqueue.assert_called_once_with(
            app_name=APP_NAME,
            task_type=TASK_GENERATE_SONG,
            payload={
                "user_id": "user_2abc",
                "mood": "chill rain lo-fi",
                "duration_seconds": 45,
            },
            dedupe_key=None,
            priority=50,
            max_attempts=3,
        )

    def test_enqueue_cover_art_generation_enqueues_deduped_job(self):
        from app.queue.sniffle_tasks import (
            APP_NAME,
            TASK_GENERATE_COVER_ART,
            enqueue_cover_art_generation,
        )

        mock_queue = MagicMock()
        sid = uuid4()
        fake_result = MagicMock(created=True)
        mock_queue.enqueue.return_value = fake_result

        result = enqueue_cover_art_generation(
            sid, title="Midnight Drift", mood="lo-fi rain", queue=mock_queue
        )
        self.assertIs(result, fake_result)
        mock_queue.enqueue.assert_called_once_with(
            app_name=APP_NAME,
            task_type=TASK_GENERATE_COVER_ART,
            payload={
                "song_id": str(sid),
                "title": "Midnight Drift",
                "mood": "lo-fi rain",
            },
            dedupe_key=f"{TASK_GENERATE_COVER_ART}:{sid}",
            priority=25,
        )

    def test_list_user_generation_jobs_filters_and_serializes(self):
        from app.queue.sniffle_tasks import (
            APP_NAME,
            TASK_GENERATE_SONG,
            list_user_generation_jobs,
        )

        ts = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)
        job_id_1 = uuid4()
        job_id_2 = uuid4()

        mine_pending = SimpleNamespace(
            job_id=job_id_1,
            status=_FakeJobStatus.PENDING,
            payload={"user_id": "user_1", "mood": "rainy jazz", "duration_seconds": 60},
            error=None,
            created_at=ts,
        )
        other_processing = SimpleNamespace(
            job_id=uuid4(),
            status="processing",
            payload={"user_id": "user_other", "mood": "synthwave"},
            error=None,
            created_at=ts,
        )
        mine_failed = SimpleNamespace(
            job_id=job_id_2,
            status="failed",
            payload={"user_id": "user_1", "mood": "ambient"},
            error="worker timeout",
            created_at=None,
        )

        mock_queue = MagicMock()
        mock_queue.list_jobs.side_effect = [
            [mine_pending],
            [other_processing],
            [mine_failed],
        ]

        jobs = list_user_generation_jobs("user_1", queue=mock_queue)
        self.assertEqual(
            jobs,
            [
                {
                    "job_id": str(job_id_1),
                    "status": "pending",
                    "mood": "rainy jazz",
                    "duration_seconds": 60,
                    "error": None,
                    "created_at": ts.isoformat(),
                },
                {
                    "job_id": str(job_id_2),
                    "status": "failed",
                    "mood": "ambient",
                    "duration_seconds": None,
                    "error": "worker timeout",
                    "created_at": None,
                },
            ],
        )
        queried_statuses = [
            call.kwargs["status"] for call in mock_queue.list_jobs.call_args_list
        ]
        self.assertEqual(queried_statuses, ["pending", "processing", "failed"])
        for call in mock_queue.list_jobs.call_args_list:
            self.assertEqual(call.kwargs["app_name"], APP_NAME)
            self.assertEqual(call.kwargs["task_type"], TASK_GENERATE_SONG)
            self.assertEqual(call.kwargs["limit"], 50)

    def test_list_active_tasks_by_song_groups_pending_and_processing(self):
        from app.queue.sniffle_tasks import APP_NAME, list_active_tasks_by_song

        sid_1 = str(uuid4())
        sid_2 = str(uuid4())
        mock_queue = MagicMock()
        mock_queue.list_jobs.side_effect = [
            [
                SimpleNamespace(task_type="get_embedding", payload={"song_id": sid_1}),
                SimpleNamespace(task_type="generate_song", payload={"user_id": "u1"}),
            ],
            [
                SimpleNamespace(task_type="get_genre", payload={"song_id": sid_1}),
                SimpleNamespace(task_type="get_lyrics", payload={"song_id": sid_2}),
            ],
        ]

        grouped = list_active_tasks_by_song(queue=mock_queue)
        self.assertEqual(
            grouped,
            {
                sid_1: ["get_embedding", "get_genre"],
                sid_2: ["get_lyrics"],
            },
        )
        queried_statuses = [
            call.kwargs["status"] for call in mock_queue.list_jobs.call_args_list
        ]
        self.assertEqual(queried_statuses, ["pending", "processing"])
        for call in mock_queue.list_jobs.call_args_list:
            self.assertEqual(call.kwargs["app_name"], APP_NAME)

    def test_get_queue_client_handles_connection_failure_and_graceful_fallbacks(self):
        from app import queue as queue_pkg
        from app.queue import client as queue_client

        queue_client.close_queue_client()
        failing_instance = MagicMock()
        failing_instance.open.side_effect = RuntimeError("connection refused")
        fake_queue_cls = MagicMock()
        fake_queue_cls.from_dsn.return_value = failing_instance
        fake_module = SimpleNamespace(QueueClient=fake_queue_cls)

        with patch.dict(sys.modules, {"homelab_queue": fake_module}):
            with patch.dict(
                os.environ,
                {"HOMELAB_QUEUE_DSN": "postgresql://u:p@pi:5432/queue"},
                clear=True,
            ):
                self.assertIsNone(queue_client.get_queue_client())
                self.assertIsNone(queue_client._queue_client)
        failing_instance.close.assert_called_once()

        # Also survives client.close() raising during open-failure cleanup
        failing_instance.reset_mock()
        failing_instance.close.side_effect = RuntimeError("close failed")
        with patch.dict(sys.modules, {"homelab_queue": fake_module}):
            with patch.dict(
                os.environ,
                {"HOMELAB_QUEUE_DSN": "postgresql://u:p@pi:5432/queue"},
                clear=True,
            ):
                self.assertIsNone(queue_client.get_queue_client())
                self.assertIsNone(queue_client._queue_client)

        with patch("app.queue.sniffle_tasks.get_queue_client", return_value=None):
            self.assertEqual(
                queue_pkg.enqueue_missing_tasks_for_song(uuid4(), {}, None), []
            )
            self.assertEqual(
                queue_pkg.enqueue_specific_tasks(uuid4(), [queue_pkg.TASK_GET_GENRE]),
                [],
            )
            self.assertIsNone(queue_pkg.enqueue_song_generation("user_1", "ambient"))
            self.assertIsNone(
                queue_pkg.enqueue_cover_art_generation(uuid4(), title="Test")
            )
            self.assertEqual(queue_pkg.list_user_generation_jobs("user_1"), [])
            self.assertEqual(queue_pkg.list_active_tasks_by_song(), {})

    def test_detect_missing_tasks_accepts_song_metadata_model_and_chunk_lyrics(self):
        from app.db.schema import SongMetadata
        from app.queue import detect_missing_tasks

        meta_model = SongMetadata(
            bpm=95,
            key="Dm",
            sampling_rate=44100,
            genres=["Ambient"],
            lyrics={"text": "", "chunks": [{"start": 0.0, "end": 1.0, "text": "hi"}]},
        )
        self.assertEqual(detect_missing_tasks(meta_model, [0.5, 0.2]), [])
        self.assertEqual(
            set(detect_missing_tasks(None, None)),
            {
                "get_embedding",
                "get_genre",
                "get_lyrics",
                "get_audio_features",
            },
        )

    def test_list_jobs_paginates_with_safety_cap_and_handles_numpy_embeddings(self):
        import numpy as np
        from app.queue.sniffle_tasks import (
            MAX_LIST_JOB_PAGES,
            detect_missing_tasks,
            list_active_tasks_by_song,
            list_user_generation_jobs,
        )

        # Numpy arrays don't crash bool(embedding_vector)
        full_meta = {
            "genres": ["Lo-Fi"],
            "lyrics": {"text": "la"},
            "bpm": 90,
            "key": "C",
            "sampling_rate": 44100,
        }
        self.assertEqual(detect_missing_tasks(full_meta, np.array([0.0, 0.2])), [])
        self.assertEqual(
            detect_missing_tasks(full_meta, np.zeros(4)),
            ["get_embedding"],
        )

        # Pagination across 2 pages for list_user_generation_jobs
        ts = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)
        page1_other = [
            SimpleNamespace(
                job_id=uuid4(),
                status="pending",
                payload={"user_id": "other"},
                error=None,
                created_at=ts,
            )
            for _ in range(50)
        ]
        target_id = uuid4()
        page2_mine = [
            SimpleNamespace(
                job_id=target_id,
                status="pending",
                payload={"user_id": "user_target", "mood": "rainy"},
                error=None,
                created_at=ts,
            )
        ]
        mock_queue = MagicMock()
        mock_queue.list_jobs.side_effect = [
            page1_other,
            page2_mine,
            [],
            [],
        ]
        jobs = list_user_generation_jobs("user_target", queue=mock_queue)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["job_id"], str(target_id))
        self.assertEqual(mock_queue.list_jobs.call_args_list[0].kwargs["offset"], 0)
        self.assertEqual(mock_queue.list_jobs.call_args_list[1].kwargs["offset"], 50)

        # Safety page cap stops at MAX_LIST_JOB_PAGES
        capped_queue = MagicMock()
        capped_queue.list_jobs.return_value = [
            SimpleNamespace(task_type="get_genre", payload={"song_id": str(uuid4())})
            for _ in range(200)
        ]
        list_active_tasks_by_song(queue=capped_queue)
        self.assertEqual(capped_queue.list_jobs.call_count, 2 * MAX_LIST_JOB_PAGES)
        offsets_pending = [
            c.kwargs["offset"]
            for c in capped_queue.list_jobs.call_args_list
            if c.kwargs["status"] == "pending"
        ]
        self.assertEqual(offsets_pending, [200 * i for i in range(MAX_LIST_JOB_PAGES)])


if __name__ == "__main__":
    unittest.main()
