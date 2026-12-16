"""
-------------------------------------------------------
Unit tests for POST /api/songs/generate and GET /api/songs/generated
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from datetime import datetime, timezone
from enum import Enum
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from fastapi import Request
from fastapi.testclient import TestClient


class _FakeJobStatus(str, Enum):
    """
    -------------------------------------------------------
    Fakejobstatus model/helper class.
    -------------------------------------------------------
    """
    PENDING = "pending"


class TestGenerateEndpoints(unittest.TestCase):
    def _client(self, *, signed_in: bool = True, user_id: str = "user_lofi_1"):
        """
        -------------------------------------------------------
        Client helper.
        -------------------------------------------------------
        Parameters:
           signed_in - signed in (bool)
           user_id - authenticated user identifier (str)
        Returns:
           result - returned value (Any)
        -------------------------------------------------------
        """
        from app.db.repository.base_db import normalize_user_id
        from app.server import security
        from app.setup_app import create_app

        async def fake_verify(request: Request):
            """
            -------------------------------------------------------
            Fake verify helper.
            -------------------------------------------------------
            Parameters:
               request - incoming FastAPI request object (Request)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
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
        resp = self._client(signed_in=False).post(
            "/api/songs/generate", json={"mood": "rainy jazz"}
        )
        self.assertEqual(resp.status_code, 401)

    def test_generate_enqueues_mood_and_returns_202(self):
        from app.server.router import songs as songs_router

        jid = uuid4()
        now = datetime.now(timezone.utc)
        fake_res = MagicMock(
            job=MagicMock(job_id=jid, status="pending", created_at=now),
            created=True,
        )
        with patch.object(
            songs_router, "enqueue_song_generation", return_value=fake_res
        ) as mock_enq:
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
        self.assertIsNotNone(body["created_at"])
        mock_enq.assert_called_once_with(
            user_id="user_lofi_1",
            mood="midnight coffee shop rain lo-fi",
            duration_seconds=45,
        )

    def test_generate_strips_mood_handles_enum_status_and_returns_503_when_queue_unavailable(self):
        from app.server.router import songs as songs_router

        jid = uuid4()
        now = datetime.now(timezone.utc)
        fake_res = MagicMock(
            job=MagicMock(job_id=jid, status=_FakeJobStatus.PENDING, created_at=now),
            created=True,
        )
        with patch.object(
            songs_router, "enqueue_song_generation", return_value=fake_res
        ) as mock_enq:
            resp = self._client().post(
                "/api/songs/generate",
                json={"mood": "  warm sunset synthwave  "},
            )

        self.assertEqual(resp.status_code, 202)
        body = resp.json()
        self.assertEqual(body["status"], "pending")
        self.assertEqual(body["mood"], "warm sunset synthwave")
        self.assertIsNone(body["duration_seconds"])
        mock_enq.assert_called_once_with(
            user_id="user_lofi_1",
            mood="warm sunset synthwave",
            duration_seconds=None,
        )

        with patch.object(songs_router, "enqueue_song_generation", return_value=None):
            resp_503 = self._client().post(
                "/api/songs/generate",
                json={"mood": "warm sunset synthwave"},
            )
        self.assertEqual(resp_503.status_code, 503)

    def test_generate_rejects_blank_mood_and_out_of_range_duration(self):
        client = self._client()
        resp = client.post("/api/songs/generate", json={"mood": "   "})
        self.assertEqual(resp.status_code, 422)

        resp_short = client.post(
            "/api/songs/generate", json={"mood": "rainy jazz", "duration_seconds": 4}
        )
        self.assertEqual(resp_short.status_code, 422)

        resp_long = client.post(
            "/api/songs/generate", json={"mood": "rainy jazz", "duration_seconds": 181}
        )
        self.assertEqual(resp_long.status_code, 422)

    def test_get_generated_returns_user_songs_and_active_jobs(self):
        from app.server.router import songs as songs_router

        sid = str(uuid4())
        fake_songs = [
            {
                "song_id": sid,
                "title": "Midnight Coffee Rain",
                "artist_names": ["Sniffle AI"],
                "ai_generated": True,
                "meta": {
                    "duration": 45,
                    "generation_mood": "midnight coffee rain",
                    "cover_art": "s3://covers/ai_1.png",
                },
            }
        ]
        fake_jobs = [
            {"job_id": str(uuid4()), "status": "pending", "mood": "sunny park beats"}
        ]

        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=fake_songs
        ), patch.object(
            songs_router, "list_user_generation_jobs", return_value=fake_jobs
        ):
            resp = self._client().get("/api/songs/generated")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data["songs"]), 1)
        self.assertEqual(data["songs"][0]["title"], "Midnight Coffee Rain")
        self.assertEqual(
            data["songs"][0]["meta"]["cover_art"], f"/api/songs/{sid}/cover"
        )
        # Verify caller's dict wasn't mutated in place
        self.assertEqual(fake_songs[0]["meta"]["cover_art"], "s3://covers/ai_1.png")
        self.assertEqual(len(data["jobs"]), 1)
        self.assertEqual(data["jobs"][0]["status"], "pending")

    def test_get_generated_requires_auth_and_degrades_gracefully_when_queue_fails(self):
        from app.server.router import songs as songs_router

        guest_resp = self._client(signed_in=False).get("/api/songs/generated")
        self.assertEqual(guest_resp.status_code, 401)

        sid = str(uuid4())
        fake_songs = [
            {
                "song_id": sid,
                "title": "Existing Track",
                "artist_names": ["Sniffle AI"],
                "meta": {"duration": 30},
            }
        ]
        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=fake_songs
        ), patch.object(
            songs_router,
            "list_user_generation_jobs",
            side_effect=RuntimeError("queue DB offline"),
        ):
            resp = self._client().get("/api/songs/generated")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data["songs"]), 1)
        self.assertEqual(data["jobs"], [])

    def test_get_generated_normalizes_lyrics_and_generate_handles_none_job_status(self):
        from app.server.router import songs as songs_router

        sid = str(uuid4())
        fake_songs = [
            {
                "song_id": sid,
                "title": "Vocal Synth",
                "artist_names": ["Sniffle AI"],
                "meta": {
                    "duration": 35,
                    "cover_art": f"s3://covers/{sid}.png",
                    "lyrics": {
                        "text": "echoes",
                        "timestamped": [{"start": 0.5, "end": 1.5, "text": "echoes"}],
                    },
                },
            }
        ]
        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=fake_songs
        ), patch.object(songs_router, "list_user_generation_jobs", return_value=[]):
            resp = self._client().get("/api/songs/generated")

        self.assertEqual(resp.status_code, 200)
        song_meta = resp.json()["songs"][0]["meta"]
        self.assertEqual(song_meta["cover_art"], f"/api/songs/{sid}/cover")
        self.assertEqual(
            song_meta["lyrics"],
            {
                "text": "echoes",
                "chunks": [{"time": 0.5, "start": 0.5, "end": 1.5, "text": "echoes"}],
            },
        )

        jid = uuid4()
        fake_res = MagicMock(
            job=MagicMock(job_id=jid, status=None, created_at=None),
            created=True,
        )
        with patch.object(songs_router, "enqueue_song_generation", return_value=fake_res):
            gen_resp = self._client().post(
                "/api/songs/generate", json={"mood": "calm ocean"}
            )
        self.assertEqual(gen_resp.status_code, 202)
        self.assertEqual(gen_resp.json()["status"], "pending")

    def test_generate_enforces_20_track_cap_including_active_jobs_and_excludes_failed(self):
        from app.server.router import songs as songs_router

        # 20 completed songs -> 429
        twenty_songs = [{"song_id": str(uuid4()), "title": f"Track {i}"} for i in range(20)]
        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=twenty_songs
        ), patch.object(
            songs_router, "list_user_generation_jobs", return_value=[]
        ), patch.object(
            songs_router, "enqueue_song_generation"
        ) as mock_enq:
            resp_full = self._client().post("/api/songs/generate", json={"mood": "midnight rain"})

        self.assertEqual(resp_full.status_code, 429)
        self.assertIn("20/20", resp_full.json()["detail"])
        mock_enq.assert_not_called()

        # 18 completed + 2 active (pending/processing) -> 429
        eighteen_songs = [{"song_id": str(uuid4()), "title": f"Track {i}"} for i in range(18)]
        two_active = [
            {"job_id": str(uuid4()), "status": "pending", "mood": "a"},
            {"job_id": str(uuid4()), "status": "processing", "mood": "b"},
        ]
        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=eighteen_songs
        ), patch.object(
            songs_router, "list_user_generation_jobs", return_value=two_active
        ), patch.object(
            songs_router, "enqueue_song_generation"
        ) as mock_enq_active:
            resp_active_full = self._client().post("/api/songs/generate", json={"mood": "warm tape"})

        self.assertEqual(resp_active_full.status_code, 429)
        mock_enq_active.assert_not_called()

        # 19 completed + 3 failed jobs -> allowed (failed jobs do not consume quota)
        nineteen_songs = [{"song_id": str(uuid4()), "title": f"Track {i}"} for i in range(19)]
        failed_jobs = [
            {"job_id": str(uuid4()), "status": "failed", "mood": f"err-{i}"} for i in range(3)
        ]
        fake_res = MagicMock(
            job=MagicMock(job_id=uuid4(), status="pending", created_at=datetime.now(timezone.utc)),
            created=True,
        )
        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=nineteen_songs
        ), patch.object(
            songs_router, "list_user_generation_jobs", return_value=failed_jobs
        ), patch.object(
            songs_router, "enqueue_song_generation", return_value=fake_res
        ):
            resp_ok = self._client().post("/api/songs/generate", json={"mood": "cozy synth"})

        self.assertEqual(resp_ok.status_code, 202)

    def test_get_generated_reports_limit_and_remaining(self):
        from app.server.router import songs as songs_router

        fake_songs = [
            {"song_id": str(uuid4()), "title": f"AI {i}", "meta": {"duration": 45}}
            for i in range(3)
        ]
        fake_jobs = [
            {"job_id": str(uuid4()), "status": "pending", "mood": "m1"},
            {"job_id": str(uuid4()), "status": "failed", "mood": "m2"},
        ]
        with patch.object(
            songs_router, "get_generated_songs_for_user", return_value=fake_songs
        ), patch.object(
            songs_router, "list_user_generation_jobs", return_value=fake_jobs
        ):
            resp = self._client().get("/api/songs/generated")

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["limit"], 20)
        self.assertEqual(body["remaining"], 16)


if __name__ == "__main__":
    unittest.main()
