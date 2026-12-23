"""
-------------------------------------------------------
Unit tests for Clerk auth dependencies, open signed-in streaming, and HTTP Range
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

import boto3
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient
from moto import mock_aws


@mock_aws
class TestStreamingAndAuth(unittest.TestCase):
    def setUp(self):
        """
        -------------------------------------------------------
        Setup helper.
        -------------------------------------------------------
        """
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket="music-catalog")
        self.audio_bytes = b"fLaC" + bytes(range(256)) * 40  # 10,244 bytes
        self.s3.put_object(Bucket="music-catalog", Key="track_1.flac", Body=self.audio_bytes)
        self.s3.put_object(
            Bucket="music-catalog",
            Key="covers/art.png",
            Body=b"\x89PNG\r\n\x1a\nfake",
            ContentType="image/png",
        )

    def _build_client(self, *, signed_in: bool, role: str | None = None, user_id: str = "user_regular123"):
        """
        -------------------------------------------------------
        Build client helper.
        -------------------------------------------------------
        Parameters:
           signed_in - signed in (bool)
           role - role (str | None)
           user_id - authenticated user identifier (str)
        Returns:
           result - returned value (Any)
        -------------------------------------------------------
        """
        from fastapi import Request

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
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata
        from app.server.router import songs as songs_router

        sid = uuid4()
        # No license="royalty-free", regular non-admin user!
        song = Song(
            song_id=sid,
            title="Private Label Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(
                duration=180,
                object_file="track_1.flac",
                genres=["Pop"],
                bpm=120,
                key="C",
                sampling_rate=44100,
            ),
        )
        client = self._build_client(signed_in=True, role=None)

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            storage, "get_song", return_value=song
        ), patch.object(songs_router, "get_song", return_value=song), patch.object(
            songs_router, "track_user_listen"
        ) as mock_track, patch.object(
            songs_router, "_best_effort_enqueue_missing"
        ) as mock_enqueue:
            resp = client.get(f"/api/stream/{sid}", headers={"Range": "bytes=0-1023"})

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp.headers["accept-ranges"], "bytes")
        self.assertEqual(resp.headers["content-range"], f"bytes 0-1023/{len(self.audio_bytes)}")
        self.assertEqual(resp.headers["content-type"], "audio/flac")
        self.assertEqual(resp.headers["content-length"], "1024")
        self.assertEqual(resp.headers["cache-control"], "private, max-age=31536000")
        self.assertEqual(resp.content, self.audio_bytes[:1024])
        mock_track.assert_called_once()
        mock_enqueue.assert_called_once_with(song)

    def test_stream_mid_song_range_does_not_double_count_listen(self):
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata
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
        ) as mock_enqueue:
            resp = client.get(f"/api/stream/{sid}", headers={"Range": "bytes=2048-4095"})

        self.assertEqual(resp.status_code, 206)
        self.assertEqual(resp.content, self.audio_bytes[2048:4096])
        mock_track.assert_not_called()
        mock_enqueue.assert_not_called()

    def test_stream_full_without_range_returns_200_and_invalid_range_returns_416(self):
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata
        from app.server.router import songs as songs_router

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Full Track",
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
            resp_full = client.get(f"/api/stream/{sid}")
            resp_bad_range = client.get(
                f"/api/stream/{sid}", headers={"Range": f"bytes={len(self.audio_bytes) + 10}-"}
            )

        self.assertEqual(resp_full.status_code, 200)
        self.assertEqual(resp_full.headers["accept-ranges"], "bytes")
        self.assertNotIn("content-range", resp_full.headers)
        self.assertEqual(resp_full.headers["content-length"], str(len(self.audio_bytes)))
        self.assertEqual(resp_full.content, self.audio_bytes)
        mock_track.assert_called_once()

        self.assertEqual(resp_bad_range.status_code, 416)

    def test_mime_detection_supports_flac_mp3_wav_m4a(self):
        from app.db.repository.storage import guess_media_type

        self.assertEqual(guess_media_type("song.flac"), "audio/flac")
        self.assertEqual(guess_media_type("song.mp3"), "audio/mpeg")
        self.assertEqual(guess_media_type("song.wav"), "audio/wav")
        self.assertEqual(guess_media_type("song.m4a"), "audio/mp4")

    def test_parse_byte_range_and_s3_object_helpers(self):
        from app.db.repository import (
            delete_object,
            get_object_bytes,
            get_song_audio_file,
            parse_byte_range,
            storage,
            upload_object,
        )
        from app.db.schema import Song, SongMetadata

        self.assertEqual(parse_byte_range("bytes=0-1023", 10244), (0, 1023))
        self.assertEqual(parse_byte_range("bytes=100-", 10244), (100, 10243))
        self.assertEqual(parse_byte_range("bytes=-500", 10244), (9744, 10243))
        self.assertEqual(parse_byte_range("bytes=10000-99999", 10244), (10000, 10243))

        for bad in ("items=0-5", "bytes=-", "bytes=500-100", "bytes=10244-", "bytes=abc-def", "bytes=²-5", "bytes=0-²"):
            with self.assertRaises(ValueError):
                parse_byte_range(bad, 10244)

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="BackCompat",
            artist_ids=[uuid4()],
            meta=SongMetadata(duration=30, object_file="track_1.flac"),
        )
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            storage, "get_song", return_value=song
        ):
            self.assertEqual(get_song_audio_file(sid), self.audio_bytes)
            self.assertEqual(get_song_audio_file("member", sid), self.audio_bytes)
            self.assertEqual(get_song_audio_file(user_role="member", song_id=sid), self.audio_bytes)

            uploaded_key = upload_object("covers/new.png", b"png-bytes", content_type="image/png")
            self.assertEqual(uploaded_key, "covers/new.png")
            fetched = get_object_bytes("s3://covers/new.png")
            self.assertEqual(fetched, (b"png-bytes", "image/png"))
            self.assertTrue(delete_object("covers/new.png"))
            self.assertIsNone(get_object_bytes("covers/new.png"))

        # Verify get_song_audio_file closes S3 response Body even on read error
        fake_body = MagicMock()
        fake_body.read.side_effect = RuntimeError("stream interrupted")
        fake_s3 = MagicMock()
        fake_s3.get_object.return_value = {"Body": fake_body}
        with patch.object(storage, "get_s3_client", return_value=fake_s3), patch.object(
            storage, "get_song", return_value=song
        ):
            with self.assertRaises(RuntimeError):
                get_song_audio_file(sid)
        fake_body.close.assert_called_once()

    def test_cover_endpoint_serves_internal_s3_cover(self):
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata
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
        self.assertEqual(resp.headers["cache-control"], "public, max-age=86400")
        self.assertTrue(resp.content.startswith(b"\x89PNG"))

        with patch.object(songs_router, "get_song", return_value=None):
            missing_resp = client.get(f"/api/songs/{uuid4()}/cover")
        self.assertEqual(missing_resp.status_code, 404)

    def test_song_metadata_normalizes_lyrics_rewrites_cover_and_enqueues_missing(self):
        from app.db.schema import Song, SongMetadata
        from app.server.router import songs as songs_router

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Metadata Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(
                duration=95,
                cover_art="s3://covers/art.png",
                lyrics={"text": "hello", "timestamped": [{"start": 1.0, "end": 2.5, "text": "hello"}]},
            ),
        )
        client = self._build_client(signed_in=False)

        with patch.object(songs_router, "get_song", return_value=song), patch.object(
            songs_router, "_best_effort_enqueue_missing"
        ) as mock_enqueue:
            resp = client.get(f"/api/song/{sid}/metadata")

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["song_id"], str(sid))
        self.assertEqual(body["title"], "Metadata Track")
        self.assertEqual(body["meta"]["cover_art"], f"/api/songs/{sid}/cover")
        self.assertEqual(body["meta"]["lyrics"]["text"], "hello")
        self.assertEqual(
            body["meta"]["lyrics"]["chunks"],
            [{"time": 1.0, "start": 1.0, "end": 2.5, "text": "hello"}],
        )
        # Ensure cached Song model was not mutated in-place
        self.assertEqual(song.meta.cover_art, "s3://covers/art.png")
        mock_enqueue.assert_called_once_with(song)

    def test_security_require_auth_and_require_admin_and_query_token_and_ttl_cache(self):
        from app.db.repository.base_db import normalize_user_id
        from app.server import security

        security.clear_user_cache()

        test_app = FastAPI()

        @test_app.get("/_auth")
        def auth_only(user_id: str = Depends(security.require_auth)):
            """
            -------------------------------------------------------
            Auth only helper.
            -------------------------------------------------------
            Parameters:
               user_id - authenticated user identifier (str)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return {"user_id": user_id}

        @test_app.get("/_admin")
        def admin_only(user_id: str = Depends(security.require_admin)):
            """
            -------------------------------------------------------
            Admin only helper.
            -------------------------------------------------------
            Parameters:
               user_id - authenticated user identifier (str)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return {"admin_id": user_id}

        @test_app.get("/api/stream/test-song")
        def stream_only(user_id: str = Depends(security.require_auth)):
            """
            -------------------------------------------------------
            Stream only helper.
            -------------------------------------------------------
            Parameters:
               user_id - authenticated user identifier (str)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return {"user_id": user_id}

        fake_clerk = MagicMock()
        fake_clerk.authenticate_request.side_effect = lambda req, _opts: SimpleNamespace(
            is_signed_in=(req.headers.get("Authorization") == "Bearer jwt-token-123" or req.headers.get("Authorization") == "Bearer jwt-abc" or req.headers.get("Authorization") == "Bearer t1"),
            payload={"sub": "user_2abc"} if (req.headers.get("Authorization") or "").startswith("Bearer ") else None,
        )
        fake_clerk.users.get.return_value = SimpleNamespace(
            first_name="Ada",
            last_name="Lovelace",
            username="ada",
            public_metadata={"role": "admin"},
        )

        client = TestClient(test_app)
        with patch.object(security, "clerk_client", fake_clerk), patch.dict(
            os.environ, {"ADMIN_USER_IDS": ""}, clear=False
        ):
            # Query-param token fallback forwarded ONLY on /api/stream/*
            r1 = client.get("/api/stream/test-song?token=jwt-token-123")
            r2 = client.get("/api/stream/test-song?token=jwt-token-123")
            r_non_stream = client.get("/_admin?token=jwt-token-123")

        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r1.json(), {"user_id": "user_2abc"})
        self.assertEqual(r_non_stream.status_code, 401)
        # Second request hit the 5-minute TTL cache for Clerk users.get
        self.assertEqual(fake_clerk.users.get.call_count, 1)
        forwarded_req = fake_clerk.authenticate_request.call_args_list[0].args[0]
        self.assertEqual(forwarded_req.headers.get("Authorization"), "Bearer jwt-token-123")
        self.assertEqual(forwarded_req.url.path, "/api/stream/test-song")
        self.assertEqual(forwarded_req.method, "GET")
        non_stream_req = fake_clerk.authenticate_request.call_args_list[2].args[0]
        self.assertIsNone(non_stream_req.headers.get("Authorization"))

        # Verify ADMIN_USER_IDS env var grants admin dynamically even without metadata/payload role
        security.clear_user_cache()
        fake_clerk.users.get.return_value = SimpleNamespace(
            first_name="Regular",
            last_name="User",
            username="reg",
            public_metadata={},
        )
        with patch.object(security, "clerk_client", fake_clerk), patch.dict(
            os.environ, {"ADMIN_USER_IDS": "user_other, user_2abc "}, clear=False
        ):
            r_env_admin = client.get("/_admin", headers={"Authorization": "Bearer jwt-abc"})
        self.assertEqual(r_env_admin.status_code, 200)

        # Verify non-admin receives 403 on require_admin and 200 on require_auth
        with patch.object(security, "clerk_client", fake_clerk), patch.dict(
            os.environ, {"ADMIN_USER_IDS": "user_someone_else"}, clear=False
        ):
            r_auth = client.get("/_auth", headers={"Authorization": "Bearer jwt-abc"})
            r_forbidden = client.get("/_admin", headers={"Authorization": "Bearer jwt-abc"})
        self.assertEqual(r_auth.status_code, 200)
        self.assertEqual(r_forbidden.status_code, 403)

        # Verify guest receives 401 on both
        fake_clerk.authenticate_request.side_effect = None
        fake_clerk.authenticate_request.return_value = SimpleNamespace(is_signed_in=False, payload=None)
        with patch.object(security, "clerk_client", fake_clerk):
            self.assertEqual(client.get("/_auth").status_code, 401)
            self.assertEqual(client.get("/_admin").status_code, 401)

        # Verify TTL expiry triggers fresh get call
        security.clear_user_cache()
        fake_clerk.authenticate_request.return_value = SimpleNamespace(
            is_signed_in=True,
            payload={"sub": "user_ttl_test"},
        )
        fake_clerk.users.get.reset_mock()
        now = [1000.0]
        with patch.object(security, "clerk_client", fake_clerk), patch.object(
            security.time, "monotonic", side_effect=lambda: now[0]
        ):
            client.get("/_auth", headers={"Authorization": "Bearer t1"})
            now[0] += 100.0  # within 300s TTL
            client.get("/_auth", headers={"Authorization": "Bearer t1"})
            now[0] += 250.0  # past 300s TTL
            client.get("/_auth", headers={"Authorization": "Bearer t1"})
        self.assertEqual(fake_clerk.users.get.call_count, 2)
        self.assertEqual(normalize_user_id("user_ttl_test"), normalize_user_id("user_ttl_test"))

    def test_users_and_playlists_routes_support_clerk_ids_and_guest_public_playlists(self):
        from app.server.router import playlists as playlists_router
        from app.server.router import users as users_router

        clerk_id = "user_2clerkTest123"
        song_id = uuid4()

        signed_in_client = self._build_client(signed_in=True, role=None, user_id=clerk_id)
        with patch.object(users_router, "get_user_recent_listens", return_value=[str(song_id)]) as mock_hist:
            resp_hist = signed_in_client.post("/api/user/history")
        self.assertEqual(resp_hist.status_code, 200)
        mock_hist.assert_called_once_with(clerk_id)

        with patch.object(users_router, "toggle_user_like") as mock_like:
            resp_like = signed_in_client.post(f"/api/user/likes/SONG/{song_id}")
            resp_unlike = signed_in_client.delete(f"/api/user/likes/song/{song_id}")
        self.assertEqual(resp_like.status_code, 204)
        self.assertEqual(resp_unlike.status_code, 204)
        self.assertEqual(mock_like.call_args_list[0].args[0], clerk_id)
        self.assertEqual(mock_like.call_args_list[1].args[0], clerk_id)

        guest_client = self._build_client(signed_in=False)
        with patch.object(
            playlists_router,
            "get_all_playlists_index",
            return_value=[{"playlist_id": str(uuid4()), "name": "Public Mix", "description": "Open"}],
        ) as mock_idx:
            resp_pl_guest = guest_client.get("/api/playlists")
        self.assertEqual(resp_pl_guest.status_code, 200)
        mock_idx.assert_called_once_with(None, None)

        with patch.object(playlists_router, "create_playlist") as mock_create:
            def _echo(pl):
                """
                -------------------------------------------------------
                Echo helper.
                -------------------------------------------------------
                Parameters:
                   pl - pl (Any)
                Returns:
                   result - returned value (Any)
                -------------------------------------------------------
                """
                return pl

            mock_create.side_effect = _echo
            resp_create = signed_in_client.post(
                "/api/playlist",
                json={"playlist_name": "Late Night"},
            )
        self.assertEqual(resp_create.status_code, 201)
        created_arg = mock_create.call_args.args[0]
        self.assertEqual(created_arg.user_ids, [clerk_id])

    def test_best_effort_enqueue_missing_detects_ai_artist_and_ignores_errors(self):
        from app.db.schema import Artist, Song, SongMetadata
        from app.server.router import songs as songs_router

        ai_id = uuid4()
        human_id = uuid4()
        ai_artist = Artist(person_id=ai_id, username="sniffle-ai", name="Sniffle AI", is_band=False)
        ai_song = Song(song_id=uuid4(), title="AI Track", artist_ids=[ai_id], meta=SongMetadata(duration=45))
        human_song = Song(song_id=uuid4(), title="Human Track", artist_ids=[human_id], meta=SongMetadata(duration=45))

        with patch.object(songs_router, "get_song_embedding", return_value=None), patch.object(
            songs_router, "get_artist", return_value=ai_artist
        ), patch.object(songs_router, "enqueue_missing_tasks_for_song", return_value=["get_genre"]) as mock_enq:
            res_ai = songs_router._best_effort_enqueue_missing(ai_song)
            res_human = songs_router._best_effort_enqueue_missing(human_song)

        self.assertEqual(res_ai, ["get_genre"])
        self.assertEqual(res_human, ["get_genre"])
        self.assertTrue(mock_enq.call_args_list[0].kwargs["is_ai_artist"])
        self.assertFalse(mock_enq.call_args_list[1].kwargs["is_ai_artist"])

        with patch.object(songs_router, "get_song_embedding", side_effect=RuntimeError("db down")):
            self.assertEqual(songs_router._best_effort_enqueue_missing(ai_song), [])

    def test_verify_request_without_clerk_secret_key_marks_guest(self):
        from app.server import security

        security.clear_user_cache()
        fake_app = FastAPI()

        @fake_app.get("/_whoami", dependencies=[Depends(security.verify_request)])
        def whoami(request: Request):
            """
            -------------------------------------------------------
            Whoami helper.
            -------------------------------------------------------
            Parameters:
               request - incoming FastAPI request object (Request)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return {
                "user_id": request.state.user_id,
                "user_uuid": request.state.user_uuid,
                "is_admin": request.state.is_admin,
            }

        with patch.object(security, "clerk_client", None), patch.dict(
            os.environ, {}, clear=True
        ):
            resp = TestClient(fake_app).get("/_whoami")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"user_id": None, "user_uuid": None, "is_admin": False})

    def test_create_app_handles_unset_app_host_mounts_system_and_lifespan(self):
        from app import setup_app

        with patch.dict(os.environ, {}, clear=True), patch.object(
            setup_app, "ensure_table_exists", side_effect=RuntimeError("postgres offline")
        ) as mock_ensure, patch.object(setup_app, "close_queue_client") as mock_close:
            app = setup_app.create_app()
            with TestClient(app) as client:
                health = client.get("/api/health")
                self.assertEqual(health.status_code, 200)
                self.assertEqual(health.json(), {"status": "ok"})
            mock_ensure.assert_called_once()
            mock_close.assert_called_once()

    def test_artist_and_playlist_song_endpoints_rewrite_cover_and_normalize_lyrics(self):
        from app.db.schema import Song, SongMetadata
        from app.server.router import artists as artists_router
        from app.server.router import playlists as playlists_router

        sid = uuid4()
        aid = uuid4()
        pid = uuid4()
        song = Song(
            song_id=sid,
            title="River Mist",
            artist_ids=[aid],
            meta=SongMetadata(
                duration=120,
                cover_art=f"s3://covers/{sid}.png",
                lyrics={
                    "text": "misty river",
                    "timestamped": [{"start": 1.5, "end": 3.0, "text": "misty river"}],
                },
            ),
        )
        client = self._build_client(signed_in=False)

        with patch.object(artists_router, "get_songs_by_artist", return_value=[song]):
            artist_resp = client.get(f"/api/artist/{aid}")
        self.assertEqual(artist_resp.status_code, 200)
        artist_song = artist_resp.json()[0]
        self.assertEqual(artist_song["meta"]["cover_art"], f"/api/songs/{sid}/cover")
        self.assertEqual(
            artist_song["meta"]["lyrics"],
            {
                "text": "misty river",
                "chunks": [{"time": 1.5, "start": 1.5, "end": 3.0, "text": "misty river"}],
            },
        )

        with patch.object(playlists_router, "get_songs_in_playlist", return_value=[song]):
            playlist_resp = client.get(f"/api/playlist/{pid}")
        self.assertEqual(playlist_resp.status_code, 200)
        playlist_song = playlist_resp.json()[0]
        self.assertEqual(playlist_song["meta"]["cover_art"], f"/api/songs/{sid}/cover")
        self.assertEqual(
            playlist_song["meta"]["lyrics"],
            {
                "text": "misty river",
                "chunks": [{"time": 1.5, "start": 1.5, "end": 3.0, "text": "misty river"}],
            },
        )
        # Ensure original Song model wasn't mutated in place
        self.assertEqual(song.meta.cover_art, f"s3://covers/{sid}.png")

    def test_artist_and_playlist_metadata_endpoints_return_model_dump(self):
        from app.db.schema import Artist, Playlist
        from app.server.router import artists as artists_router
        from app.server.router import playlists as playlists_router

        aid = uuid4()
        pid = uuid4()
        artist = Artist(person_id=aid, username="nujabes", name="Nujabes", is_band=False)
        playlist = Playlist(
            playlist_id=pid,
            name="Modal Soul",
            description="Classic album",
            user_ids=[str(aid)],
            is_album=True,
            public=True,
        )
        client = self._build_client(signed_in=False)

        with patch.object(artists_router, "get_artist", return_value=artist):
            artist_resp = client.get(f"/api/artist/{aid}/metadata")
        self.assertEqual(artist_resp.status_code, 200)
        artist_body = artist_resp.json()
        self.assertEqual(artist_body["person_id"], str(aid))
        self.assertEqual(artist_body["username"], "nujabes")
        self.assertEqual(artist_body["name"], "Nujabes")

        with patch.object(playlists_router, "get_playlist_db", return_value=playlist):
            playlist_resp = client.get(f"/api/playlist/{pid}/metadata")
        self.assertEqual(playlist_resp.status_code, 200)
        playlist_body = playlist_resp.json()
        self.assertEqual(playlist_body["playlist_id"], str(pid))
        self.assertEqual(playlist_body["name"], "Modal Soul")
        self.assertEqual(playlist_body["description"], "Classic album")

    def test_trending_songs_rewrites_s3_cover_art(self):
        from app.server.router import system as system_router

        sid = uuid4()
        client = self._build_client(signed_in=False)

        with patch.object(
            system_router,
            "get_trending_songs",
            return_value=[{"id": str(sid), "name": "Spiracle", "count": 5, "cover_art": f"s3://covers/{sid}.png"}],
        ):
            tr_song_resp = client.get("/api/trending/song")
        self.assertEqual(tr_song_resp.status_code, 200)
        self.assertEqual(tr_song_resp.json()[0]["cover_art"], f"/api/songs/{sid}/cover")


if __name__ == "__main__":
    unittest.main()
