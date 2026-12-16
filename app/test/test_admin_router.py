"""
-------------------------------------------------------
Unit tests for audio tag extraction and Admin song management endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import ast
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import wave
from uuid import uuid4

import boto3
from fastapi import Request
from fastapi.testclient import TestClient
from moto import mock_aws
from mutagen.id3 import APIC, TALB, TDRC, TIT2, TPE1
from mutagen.wave import WAVE


WORKTREE_ROOT = Path(__file__).resolve().parents[2]


def _make_tagged_wav(
    *,
    title: str = "Ocean Breeze",
    artists: list[str] | None = None,
    album: str = "Tidal Beats",
    date: str = "2024-06-01",
    sample_rate: int = 44100,
    duration_seconds: int = 2,
    cover_bytes: bytes | None = None,
) -> bytes:
    """
    -------------------------------------------------------
    Build a valid minimal WAV file with optional ID3 tags and cover art.
    -------------------------------------------------------
    Parameters:
       title - title (str)
       artists - artists (list[str] | None)
       album - album (str)
       date - date (str)
       sample_rate - sample rate (int)
       duration_seconds - optional target audio duration in seconds (int)
       cover_bytes - cover bytes (bytes | None)
    Returns:
       result - returned value (bytes)
    -------------------------------------------------------
    """
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"\x00\x00" * (sample_rate * duration_seconds))

    bio = io.BytesIO(buf.getvalue())
    audio = WAVE(bio)
    audio.add_tags()
    audio.tags.add(TIT2(encoding=3, text=title))
    if artists:
        audio.tags.add(TPE1(encoding=3, text=artists))
    if album:
        audio.tags.add(TALB(encoding=3, text=album))
    if date:
        audio.tags.add(TDRC(encoding=3, text=date))
    if cover_bytes:
        audio.tags.add(
            APIC(
                encoding=3,
                mime="image/png",
                type=3,
                desc="Cover",
                data=cover_bytes,
            )
        )
    audio.save(bio)
    return bio.getvalue()


@mock_aws
class TestAdminRouter(unittest.TestCase):
    def setUp(self):
        """
        -------------------------------------------------------
        Setup helper.
        -------------------------------------------------------
        """
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket="music-catalog")

    def _client(self, *, is_admin: bool = True, signed_in: bool = True):
        """
        -------------------------------------------------------
        Client helper.
        -------------------------------------------------------
        Parameters:
           is_admin - is admin (bool)
           signed_in - signed in (bool)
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

    def test_non_admin_receives_403_and_guest_receives_401_on_admin_routes(self):
        sid = uuid4()
        non_admin = self._client(is_admin=False, signed_in=True)
        guest = self._client(is_admin=False, signed_in=False)

        endpoints = [
            ("GET", "/api/admin/me", {}),
            ("GET", "/api/admin/songs", {}),
            (
                "POST",
                "/api/admin/songs",
                {"files": {"audio_file": ("track.flac", io.BytesIO(b"fLaC"), "audio/flac")}},
            ),
            (
                "POST",
                "/api/admin/songs/batch",
                {"files": [("files", ("track.flac", io.BytesIO(b"fLaC"), "audio/flac"))]},
            ),
            ("PATCH", f"/api/admin/songs/{sid}", {"json": {"title": "Updated"}}),
            ("DELETE", f"/api/admin/songs/{sid}", {}),
            ("POST", f"/api/admin/songs/{sid}/requeue", {"json": {"tasks": ["get_genre"]}}),
            ("POST", "/api/admin/songs/scan-missing", {}),
        ]

        for method, url, kwargs in endpoints:
            with self.subTest(role="non_admin", method=method, url=url):
                resp = non_admin.request(method, url, **kwargs)
                self.assertEqual(resp.status_code, 403)
            with self.subTest(role="guest", method=method, url=url):
                resp = guest.request(method, url, **kwargs)
                self.assertEqual(resp.status_code, 401)

    def test_admin_me_returns_true_for_admin(self):
        resp = self._client(is_admin=True).get("/api/admin/me")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["is_admin"])
        self.assertEqual(body["user_id"], "user_admin1")

    def test_admin_list_songs_includes_health_pending_tasks_and_cover_rewrite(self):
        from app.db.schema import Artist
        from app.server.router import admin as admin_router

        s1, s2 = uuid4(), uuid4()
        ai_artist_id = uuid4()
        human_artist_id = uuid4()
        ai_artist = Artist(
            person_id=ai_artist_id,
            username="sniffle-ai",
            name="Sniffle AI",
            is_band=False,
        )
        rows = [
            {
                "song_id": s1,
                "title": "Human Track",
                "artist_ids": [human_artist_id],
                "artist_names": ["Nujabes"],
                "meta": {
                    "duration": 210,
                    "genres": ["Jazz Hop"],
                    "lyrics": {"text": "la la", "timestamped": [{"start": 0.0, "end": 1.0, "text": "la la"}]},
                    "bpm": 90,
                    "key": "Dm",
                    "sampling_rate": 44100,
                    "cover_art": f"s3://covers/{s1}.png",
                    "object_file": f"{s1}.flac",
                },
                "embedding_vector": [0.1, 0.2],
            },
            {
                "song_id": s2,
                "title": "AI Rain",
                "artist_ids": [ai_artist_id],
                "artist_names": ["Sniffle AI"],
                "meta": {
                    "duration": 60,
                    "genres": [],
                    "lyrics": None,
                    "bpm": 0,
                    "key": "",
                    "sampling_rate": 0,
                    "cover_art": "https://cdn.example.com/cover.jpg",
                    "object_file": f"generated/{s2}.wav",
                },
                "embedding_vector": [0.0, 0.0],
            },
        ]

        with patch.object(
            admin_router, "get_all_songs_with_health", return_value=rows
        ), patch.object(
            admin_router, "get_artist", return_value=ai_artist
        ), patch.object(
            admin_router,
            "list_active_tasks_by_song",
            return_value={str(s2): ["get_embedding", "get_genre"]},
        ):
            resp = self._client().get("/api/admin/songs")

        self.assertEqual(resp.status_code, 200)
        items = resp.json()
        self.assertEqual(len(items), 2)

        first = items[0]
        self.assertEqual(first["song_id"], str(s1))
        self.assertTrue(first["has_embedding"])
        self.assertTrue(first["has_genres"])
        self.assertTrue(first["has_lyrics"])
        self.assertTrue(first["has_audio_features"])
        self.assertFalse(first["ai_generated"])
        self.assertEqual(first["pending_tasks"], [])
        self.assertEqual(first["cover_art"], f"/api/songs/{s1}/cover")
        self.assertEqual(first["meta"]["cover_art"], f"/api/songs/{s1}/cover")
        self.assertEqual(first["meta"]["lyrics"]["chunks"][0]["text"], "la la")
        # Verify original dict wasn't mutated
        self.assertEqual(rows[0]["meta"]["cover_art"], f"s3://covers/{s1}.png")

        second = items[1]
        self.assertFalse(second["has_embedding"])
        self.assertFalse(second["has_genres"])
        self.assertFalse(second["has_lyrics"])
        self.assertFalse(second["has_audio_features"])
        self.assertTrue(second["ai_generated"])
        self.assertEqual(second["pending_tasks"], ["get_embedding", "get_genre"])
        self.assertEqual(second["cover_art"], "https://cdn.example.com/cover.jpg")

        # Degrades gracefully if queue DB is offline
        with patch.object(
            admin_router, "get_all_songs_with_health", return_value=rows
        ), patch.object(
            admin_router, "get_artist", return_value=ai_artist
        ), patch.object(
            admin_router,
            "list_active_tasks_by_song",
            side_effect=RuntimeError("queue offline"),
        ):
            degraded_resp = self._client().get("/api/admin/songs")
        self.assertEqual(degraded_resp.status_code, 200)
        self.assertEqual(degraded_resp.json()[1]["pending_tasks"], [])

    def test_admin_single_upload_saves_to_s3_and_enqueues_enrichment(self):
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata
        from app.server.router import admin as admin_router

        aid = uuid4()
        sid = uuid4()
        fake_song = Song(
            song_id=sid,
            title="Aruarian Dance",
            artist_ids=[aid],
            meta=SongMetadata(duration=250, object_file=f"{sid}.flac"),
        )
        info = json.dumps(
            {
                "id": "yt123",
                "title": "Aruarian Dance",
                "artists": ["Nujabes"],
                "duration": 250,
                "upload_date": "20240115",
            }
        ).encode()

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", return_value=fake_song
        ) as mock_insert, patch.object(
            admin_router,
            "enqueue_missing_tasks_for_song",
            return_value=[
                "get_embedding",
                "get_genre",
                "get_lyrics",
                "get_audio_features",
            ],
        ) as mock_enq:
            resp = self._client().post(
                "/api/admin/songs",
                files={
                    "audio_file": (
                        "aruarian.flac",
                        io.BytesIO(b"fLaCfakeaudio"),
                        "audio/flac",
                    ),
                    "info_json": (
                        "aruarian.info.json",
                        io.BytesIO(info),
                        "application/json",
                    ),
                },
            )

        self.assertEqual(resp.status_code, 201)
        data = resp.json()
        self.assertEqual(data["song"]["title"], "Aruarian Dance")
        self.assertEqual(len(data["enqueued_tasks"]), 4)
        mock_enq.assert_called_once()
        # No fake [0]*1024 dummy embedding inserted
        self.assertIsNone(mock_insert.call_args.kwargs.get("audio_embedding"))

        s3_objs = self.s3.list_objects_v2(Bucket="music-catalog").get("Contents", [])
        self.assertEqual(len(s3_objs), 1)
        self.assertTrue(s3_objs[0]["Key"].endswith(".flac"))

    def test_admin_single_upload_cover_file_embedded_cover_overrides_and_validation(self):
        from app.db.repository import storage
        from app.db.schema import Playlist
        from app.server.router import admin as admin_router

        aid = uuid4()
        album_id = uuid4()
        fake_album = Playlist(
            playlist_id=album_id,
            name="Modal Soul",
            user_ids=[aid],
            is_album=True,
            public=True,
        )

        def echo_insert(song, audio_embedding=None):
            """
            -------------------------------------------------------
            Echo insert helper.
            -------------------------------------------------------
            Parameters:
               song - song model instance (Any)
               audio_embedding - audio embedding vector (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            self.assertIsNone(audio_embedding)
            return song

        # 1. Unsupported extension -> 400
        bad_resp = self._client().post(
            "/api/admin/songs",
            files={"audio_file": ("song.ogg", io.BytesIO(b"OggS123"), "audio/ogg")},
        )
        self.assertEqual(bad_resp.status_code, 400)

        # 2. Explicit cover_file + form overrides + uppercase extension
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ) as mock_artists, patch.object(
            admin_router, "_get_or_create_album", return_value=fake_album
        ), patch.object(
            admin_router, "insert_song", side_effect=echo_insert
        ), patch.object(
            admin_router, "enqueue_missing_tasks_for_song", return_value=["get_embedding"]
        ):
            resp = self._client().post(
                "/api/admin/songs",
                files={
                    "audio_file": ("MY_TRACK.MP3", io.BytesIO(b"ID3fakemp3"), "audio/mpeg"),
                    "cover_file": ("cover.png", io.BytesIO(b"\x89PNG\r\n\x1a\ncover"), "image/png"),
                },
                data={
                    "title": "Override Title",
                    "artists": "Nujabes, Uyama Hiroto",
                    "album": "Modal Soul",
                    "genres": "Lo-Fi, Jazz Hop",
                    "explicit": "true",
                    "release_date": "20051111",
                    "description": "Classic track",
                },
            )

        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        song = body["song"]
        sid = song["song_id"]
        mock_artists.assert_called_once_with(["Nujabes", "Uyama Hiroto"])
        self.assertEqual(song["title"], "Override Title")
        self.assertEqual(song["meta"]["album"], str(album_id))
        self.assertEqual(song["meta"]["genres"], ["Lo-Fi", "Jazz Hop"])
        self.assertTrue(song["meta"]["explicit"])
        self.assertEqual(song["meta"]["release_date"], "2005-11-11")
        self.assertEqual(song["meta"]["cover_art"], f"/api/songs/{sid}/cover")

        keys = {obj["Key"] for obj in self.s3.list_objects_v2(Bucket="music-catalog")["Contents"]}
        self.assertIn(f"{sid}.mp3", keys)
        self.assertIn(f"covers/{sid}.png", keys)

        # 3. Embedded cover art extracted from real WAV + ID3 tags
        tagged_wav = _make_tagged_wav(
            title="Embedded Track",
            artists=["Tag Artist"],
            cover_bytes=b"\x89PNG\r\n\x1a\nembedded",
        )
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", side_effect=echo_insert
        ), patch.object(
            admin_router, "enqueue_missing_tasks_for_song", return_value=["get_embedding"]
        ):
            wav_resp = self._client().post(
                "/api/admin/songs",
                files={"audio_file": ("embedded.WAV", io.BytesIO(tagged_wav), "audio/wav")},
            )
        self.assertEqual(wav_resp.status_code, 201)
        wav_song = wav_resp.json()["song"]
        wav_sid = wav_song["song_id"]
        self.assertEqual(wav_song["title"], "Embedded Track")
        self.assertEqual(wav_song["meta"]["duration"], 2)
        self.assertEqual(wav_song["meta"]["sampling_rate"], 44100)
        self.assertEqual(wav_song["meta"]["cover_art"], f"/api/songs/{wav_sid}/cover")
        keys_after = {
            obj["Key"] for obj in self.s3.list_objects_v2(Bucket="music-catalog")["Contents"]
        }
        self.assertIn(f"{wav_sid}.wav", keys_after)
        self.assertIn(f"covers/{wav_sid}.png", keys_after)

    def test_admin_batch_upload_pairs_audio_and_info_json(self):
        from app.server.router import admin as admin_router
        from app.db.repository import storage

        aid = uuid4()

        def fake_insert(song, audio_embedding=None):
            """
            -------------------------------------------------------
            Fake insert helper.
            -------------------------------------------------------
            Parameters:
               song - song model instance (Any)
               audio_embedding - audio embedding vector (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return song

        info1 = json.dumps(
            {
                "id": "a1",
                "title": "Track One",
                "artists": ["LoFi Artist"],
                "duration": 180,
                "upload_date": "20250101",
            }
        ).encode()
        info2 = json.dumps(
            {
                "id": "a2",
                "title": "Track Two",
                "artists": ["LoFi Artist"],
                "duration": 195,
                "upload_date": "20250102",
            }
        ).encode()

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", side_effect=fake_insert
        ), patch.object(
            admin_router,
            "enqueue_missing_tasks_for_song",
            return_value=[
                "get_embedding",
                "get_genre",
                "get_lyrics",
                "get_audio_features",
            ],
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

    def test_admin_batch_upload_handles_folder_prefixes_covers_and_partial_failures(self):
        from app.db.repository import storage
        from app.server.router import admin as admin_router

        aid = uuid4()

        def fake_insert(song, audio_embedding=None):
            """
            -------------------------------------------------------
            Fake insert helper.
            -------------------------------------------------------
            Parameters:
               song - song model instance (Any)
               audio_embedding - audio embedding vector (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return song

        info1 = json.dumps(
            {
                "id": "f1",
                "title": "Folder Track One",
                "artists": ["Folder Artist"],
                "duration": 140,
            }
        ).encode()

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", side_effect=fake_insert
        ), patch.object(
            admin_router,
            "enqueue_missing_tasks_for_song",
            return_value=["get_embedding", "get_genre", "get_lyrics", "get_audio_features"],
        ):
            resp = self._client().post(
                "/api/admin/songs/batch",
                files=[
                    ("files", ("MyAlbum/01 - one.flac", io.BytesIO(b"fLaC111"), "audio/flac")),
                    ("files", ("MyAlbum/01 - one.info.json", io.BytesIO(info1), "application/json")),
                    ("files", ("MyAlbum/01 - one.jpg", io.BytesIO(b"\xff\xd8\xffcover"), "image/jpeg")),
                    ("files", ("MyAlbum/02 - unsupported.ogg", io.BytesIO(b"OggS"), "audio/ogg")),
                    ("files", ("MyAlbum/03 - empty.m4a", io.BytesIO(b""), "audio/mp4")),
                ],
            )

        self.assertEqual(resp.status_code, 201)
        body = resp.json()
        self.assertEqual(len(body["succeeded"]), 1)
        self.assertEqual(len(body["failed"]), 2)
        ok_song = body["succeeded"][0]["song"]
        ok_sid = ok_song["song_id"]
        self.assertEqual(ok_song["title"], "Folder Track One")
        self.assertEqual(ok_song["meta"]["cover_art"], f"/api/songs/{ok_sid}/cover")

        keys = {obj["Key"] for obj in self.s3.list_objects_v2(Bucket="music-catalog")["Contents"]}
        self.assertEqual(keys, {f"{ok_sid}.flac", f"covers/{ok_sid}.jpg"})

    def test_admin_batch_upload_avoids_cross_dir_collision_and_rolls_back_s3_on_db_error(self):
        from app.db.repository import storage
        from app.server.router import admin as admin_router

        aid = uuid4()

        def fake_insert(song, audio_embedding=None):
            """
            -------------------------------------------------------
            Fake insert helper.
            -------------------------------------------------------
            Parameters:
               song - song model instance (Any)
               audio_embedding - audio embedding vector (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            return song

        disc1_info = json.dumps({"title": "Disc 1 Track", "artists": ["Artist A"]}).encode()
        unique_info = json.dumps({"title": "Cross Dir Track", "artists": ["Artist B"]}).encode()

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", side_effect=fake_insert
        ), patch.object(
            admin_router, "enqueue_missing_tasks_for_song", return_value=["get_embedding"]
        ):
            resp = self._client().post(
                "/api/admin/songs/batch",
                files=[
                    ("files", ("Disc1/01.flac", io.BytesIO(b"fLaC1"), "audio/flac")),
                    ("files", ("Disc1/01.info.json", io.BytesIO(disc1_info), "application/json")),
                    ("files", ("Disc2/01.flac", io.BytesIO(b"fLaC2"), "audio/flac")),
                    ("files", ("Audio/03.mp3", io.BytesIO(b"ID333"), "audio/mpeg")),
                    ("files", ("Metadata/03.info.json", io.BytesIO(unique_info), "application/json")),
                ],
            )

        self.assertEqual(resp.status_code, 201)
        by_file = {item["filename"]: item["song"] for item in resp.json()["succeeded"]}
        self.assertEqual(by_file["Disc1/01.flac"]["title"], "Disc 1 Track")
        # Disc2/01.flac must NOT inherit Disc1/01.info.json
        self.assertEqual(by_file["Disc2/01.flac"]["title"], "01")
        # Unique stem still pairs across directories
        self.assertEqual(by_file["Audio/03.mp3"]["title"], "Cross Dir Track")

        # Single upload S3 rollback when DB insert raises
        before_keys = {
            obj["Key"]
            for obj in self.s3.list_objects_v2(Bucket="music-catalog").get("Contents", [])
        }
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "_get_or_create_artists", return_value=[aid]
        ), patch.object(
            admin_router, "_get_or_create_album", return_value=None
        ), patch.object(
            admin_router, "insert_song", side_effect=RuntimeError("db down")
        ):
            fail_resp = self._client().post(
                "/api/admin/songs",
                files={
                    "audio_file": ("fail.flac", io.BytesIO(b"fLaCfail"), "audio/flac"),
                    "cover_file": ("fail.png", io.BytesIO(b"\x89PNG\r\n\x1a\n"), "image/png"),
                },
            )
        self.assertEqual(fail_resp.status_code, 500)
        after_keys = {
            obj["Key"]
            for obj in self.s3.list_objects_v2(Bucket="music-catalog").get("Contents", [])
        }
        self.assertEqual(after_keys, before_keys)

    def test_admin_helpers_get_or_create_artists_and_album(self):
        from app.db.schema import Artist, Playlist
        from app.server.router import admin as admin_router

        existing_artist = Artist(
            person_id=uuid4(), username="Nujabes", name="Nujabes", is_band=False
        )
        created_artist = Artist(
            person_id=uuid4(), username="Uyama Hiroto", name="Uyama Hiroto", is_band=False
        )
        with patch.object(
            admin_router, "get_artist", side_effect=[existing_artist, None]
        ), patch.object(
            admin_router, "insert_artist", return_value=created_artist
        ) as mock_ins_art:
            ids = admin_router._get_or_create_artists(
                ["Nujabes", " ", "Nujabes", "Uyama Hiroto"]
            )
        self.assertEqual(ids, [existing_artist.person_id, created_artist.person_id])
        mock_ins_art.assert_called_once()

        new_album = Playlist(
            playlist_id=uuid4(),
            name="Modal Soul",
            user_ids=ids,
            is_album=True,
            public=True,
        )
        with patch.object(admin_router, "get_playlist", return_value=None), patch.object(
            admin_router, "insert_album", return_value=new_album
        ) as mock_ins_alb:
            album = admin_router._get_or_create_album(" Modal Soul ", ids)
        self.assertEqual(album.playlist_id, new_album.playlist_id)
        mock_ins_alb.assert_called_once()
        self.assertIsNone(admin_router._get_or_create_album("   ", ids))

    def test_admin_patch_updates_metadata_and_handles_missing_song(self):
        from app.db.schema import Playlist, Song, SongMetadata
        from app.server.router import admin as admin_router

        sid = uuid4()
        aid = uuid4()
        album_id = uuid4()
        existing = Song(
            song_id=sid,
            title="Old Title",
            artist_ids=[aid],
            meta=SongMetadata(duration=180, object_file=f"{sid}.flac"),
        )
        updated_song = Song(
            song_id=sid,
            title="New Title",
            artist_ids=[aid],
            meta=SongMetadata(
                duration=180,
                object_file=f"{sid}.flac",
                genres=["Ambient"],
                bpm=88,
                key="Am",
                explicit=True,
                album=str(album_id),
                cover_art=f"s3://covers/{sid}.png",
                lyrics={"text": "line", "chunks": [{"time": 0.0, "start": 0.0, "end": 1.0, "text": "line"}]},
            ),
        )
        fake_album = Playlist(
            playlist_id=album_id,
            name="Night Tapes",
            user_ids=[aid],
            is_album=True,
            public=True,
        )

        with patch.object(admin_router, "get_song", return_value=existing), patch.object(
            admin_router, "_get_or_create_album", return_value=fake_album
        ) as mock_album, patch.object(
            admin_router, "update_song", return_value=updated_song
        ) as mock_update:
            resp = self._client().patch(
                f"/api/admin/songs/{sid}",
                json={
                    "title": "New Title",
                    "genres": ["Ambient"],
                    "bpm": 88,
                    "key": "Am",
                    "explicit": True,
                    "album": "Night Tapes",
                    "lyrics": {"text": "line", "timestamped": [{"start": 0.0, "end": 1.0, "text": "line"}]},
                },
            )

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["title"], "New Title")
        self.assertEqual(body["meta"]["cover_art"], f"/api/songs/{sid}/cover")
        mock_album.assert_called_once_with("Night Tapes", [aid])
        meta_arg = mock_update.call_args.kwargs["meta_updates"]
        self.assertEqual(meta_arg["album"], str(album_id))
        self.assertEqual(
            meta_arg["lyrics"]["chunks"],
            [{"time": 0.0, "start": 0.0, "end": 1.0, "text": "line"}],
        )

        with patch.object(admin_router, "get_song", return_value=None):
            missing_resp = self._client().patch(
                f"/api/admin/songs/{uuid4()}",
                json={"title": "Nope"},
            )
        self.assertEqual(missing_resp.status_code, 404)

        bad_uuid_resp = self._client().patch("/api/admin/songs/not-a-uuid", json={"title": "X"})
        self.assertEqual(bad_uuid_resp.status_code, 400)

        with patch.object(admin_router, "get_song", return_value=existing):
            empty_title_resp = self._client().patch(
                f"/api/admin/songs/{sid}", json={"title": "   "}
            )
        self.assertEqual(empty_title_resp.status_code, 400)

    def test_admin_delete_removes_db_and_s3_object(self):
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata
        from app.server.router import admin as admin_router

        sid = uuid4()
        self.s3.put_object(Bucket="music-catalog", Key="del_me.flac", Body=b"audio")
        self.s3.put_object(Bucket="music-catalog", Key=f"covers/{sid}.png", Body=b"cover")
        deleted_song = Song(
            song_id=sid,
            title="Delete Me",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="del_me.flac", cover_art=f"s3://covers/{sid}.png"),
        )

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            admin_router, "delete_song", return_value=deleted_song
        ):
            resp = self._client().delete(f"/api/admin/songs/{sid}")

        self.assertEqual(resp.status_code, 200)
        objs = self.s3.list_objects_v2(Bucket="music-catalog")
        self.assertEqual(objs.get("KeyCount", 0), 0)

        with patch.object(admin_router, "delete_song", return_value=None):
            missing_resp = self._client().delete(f"/api/admin/songs/{uuid4()}")
        self.assertEqual(missing_resp.status_code, 404)

        # S3 delete error after committed DB delete logs warning and still returns 200
        with patch.object(
            admin_router, "delete_song", return_value=deleted_song
        ), patch.object(
            admin_router, "delete_object", side_effect=RuntimeError("S3 timeout")
        ):
            s3_err_resp = self._client().delete(f"/api/admin/songs/{sid}")
        self.assertEqual(s3_err_resp.status_code, 200)
        s3_err_body = s3_err_resp.json()
        self.assertTrue(s3_err_body["deleted"])
        self.assertEqual(s3_err_body["deleted_s3_keys"], [])
        self.assertEqual(len(s3_err_body["s3_warnings"]), 2)

    def test_admin_requeue_specific_and_missing_tasks(self):
        from app.db.schema import Song, SongMetadata
        from app.server.router import admin as admin_router

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Midnight Drive",
            artist_ids=[uuid4()],
            meta=SongMetadata(duration=120),
        )

        # Specific tasks with mood
        with patch.object(admin_router, "get_song", return_value=song), patch.object(
            admin_router,
            "enqueue_specific_tasks",
            return_value=["get_lyrics", "generate_cover_art"],
        ) as mock_spec:
            resp = self._client().post(
                f"/api/admin/songs/{sid}/requeue",
                json={"tasks": ["get_lyrics", "generate_cover_art"], "mood": "neon rain"},
            )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["enqueued_tasks"], ["get_lyrics", "generate_cover_art"])
        self.assertEqual(
            mock_spec.call_args.kwargs["extra_payload"],
            {"title": "Midnight Drive", "mood": "neon rain"},
        )

        # Omitted body, {}, and {"tasks": null} -> enqueue missing tasks; {"tasks": []} -> 400
        for req_kwargs in ({}, {"json": {}}, {"json": {"tasks": None}}):
            with patch.object(admin_router, "get_song", return_value=song), patch.object(
                admin_router, "get_song_embedding", return_value=None
            ), patch.object(
                admin_router, "get_artist", return_value=None
            ), patch.object(
                admin_router,
                "enqueue_missing_tasks_for_song",
                return_value=["get_embedding", "get_genre"],
            ) as mock_missing:
                resp_missing = self._client().post(
                    f"/api/admin/songs/{sid}/requeue", **req_kwargs
                )
            self.assertEqual(resp_missing.status_code, 200)
            self.assertEqual(
                resp_missing.json()["enqueued_tasks"], ["get_embedding", "get_genre"]
            )
            mock_missing.assert_called_once()

        with patch.object(admin_router, "get_song", return_value=song):
            empty_tasks_resp = self._client().post(
                f"/api/admin/songs/{sid}/requeue",
                json={"tasks": []},
            )
        self.assertEqual(empty_tasks_resp.status_code, 400)

        # Invalid task -> 400
        with patch.object(admin_router, "get_song", return_value=song):
            bad_resp = self._client().post(
                f"/api/admin/songs/{sid}/requeue",
                json={"tasks": ["bogus_task"]},
            )
        self.assertEqual(bad_resp.status_code, 400)

        # Missing song -> 404
        with patch.object(admin_router, "get_song", return_value=None):
            not_found = self._client().post(
                f"/api/admin/songs/{uuid4()}/requeue",
                json={"tasks": ["get_genre"]},
            )
        self.assertEqual(not_found.status_code, 404)

    def test_admin_scan_missing_enqueues_per_song_tasks(self):
        from app.server.router import admin as admin_router

        s1, s2 = uuid4(), uuid4()
        rows = [
            {
                "song_id": s1,
                "meta": {"genres": [], "lyrics": None, "bpm": 0, "key": "", "sampling_rate": 0},
                "vector": None,
                "ai_generated": False,
            },
            {
                "song_id": s2,
                "meta": {"genres": ["Lo-Fi"], "lyrics": None, "bpm": 80, "key": "C", "sampling_rate": 44100},
                "vector": [0.1, 0.2],
                "ai_generated": True,
            },
        ]
        with patch.object(
            admin_router, "get_all_songs_with_health", return_value=rows
        ), patch.object(
            admin_router,
            "enqueue_missing_tasks_for_song",
            side_effect=[["get_embedding", "get_genre", "get_lyrics", "get_audio_features"], []],
        ):
            resp = self._client().post("/api/admin/songs/scan-missing")

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["songs_scanned"], 2)
        self.assertEqual(body["jobs_enqueued"], 4)
        self.assertEqual(
            body["by_task"],
            {"get_embedding": 1, "get_genre": 1, "get_lyrics": 1, "get_audio_features": 1},
        )

    def test_extract_audio_metadata_and_no_heavy_ml_imports(self):
        from app.utils.audio_tags import extract_audio_metadata

        # AST guard: audio_tags.py and admin.py must not import librosa or torch
        for rel in ("app/utils/audio_tags.py", "app/server/router/admin.py"):
            tree = ast.parse((WORKTREE_ROOT / rel).read_text())
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.add(node.module.split(".")[0])
            self.assertFalse({"librosa", "torch", "torchaudio", "transformers"} & imports, rel)

        # Info JSON overrides mutagen + handles duration_string and age_limit
        wav_bytes = _make_tagged_wav(
            title="WAV Title",
            artists=["WAV Artist"],
            album="WAV Album",
            sample_rate=48000,
            duration_seconds=1,
            cover_bytes=b"\x89PNG\r\n\x1a\ncover",
        )
        info_bytes = json.dumps(
            {
                "id": "yt999",
                "title": "JSON Title",
                "uploader": "Uploader Name",
                "duration_string": "3:15",
                "upload_date": "20240229",
                "age_limit": 18,
                "thumbnail": "https://img.example.com/t.jpg",
                "description": "Nice song",
            }
        ).encode()

        tags = extract_audio_metadata("MyAlbum/01 - song.wav", wav_bytes, info_bytes)
        self.assertEqual(tags.title, "JSON Title")
        self.assertEqual(tags.artists, ["Uploader Name"])
        self.assertEqual(tags.album, "WAV Album")
        self.assertEqual(tags.duration, 195)
        self.assertEqual(tags.sampling_rate, 48000)
        self.assertEqual(tags.release_date, "2024-02-29")
        self.assertTrue(tags.explicit)
        self.assertEqual(tags.cover_art_url, "https://img.example.com/t.jpg")
        self.assertTrue(tags.cover_bytes.startswith(b"\x89PNG"))
        self.assertEqual(tags.cover_ext, ".png")
        self.assertEqual(tags.info_id, "yt999")

        # Fallback on corrupt mock bytes -> filename stem
        fallback = extract_audio_metadata("MyAlbum/07 - Midnight Coffee.flac", b"fLaCbad")
        self.assertEqual(fallback.title, "07 - Midnight Coffee")
        self.assertEqual(fallback.artists, [])
        self.assertEqual(fallback.duration, 0)

        # .info.json filters None from artists and falls back when artists is empty
        null_artists_info = json.dumps(
            {"title": "T1", "artists": [None, " "], "uploader": "Fallback Uploader"}
        ).encode()
        t_null = extract_audio_metadata("t1.flac", b"fLaCbad", null_artists_info)
        self.assertEqual(t_null.artists, ["Fallback Uploader"])

        empty_artists_info = json.dumps(
            {"title": "T2", "artists": [], "artist": "Fallback Artist"}
        ).encode()
        t_empty = extract_audio_metadata("t2.flac", b"fLaCbad", empty_artists_info)
        self.assertEqual(t_empty.artists, ["Fallback Artist"])

        mixed_artists_info = json.dumps(
            {"title": "T3", "artists": ["Nujabes", None, "Uyama Hiroto"]}
        ).encode()
        t_mixed = extract_audio_metadata("t3.flac", b"fLaCbad", mixed_artists_info)
        self.assertEqual(t_mixed.artists, ["Nujabes", "Uyama Hiroto"])

    def test_admin_patch_preserves_s3_cover_art_on_proxy_roundtrip_and_normalizes_release_date(self):
        from app.db.schema import Song, SongMetadata
        from app.server.router import admin as admin_router

        sid = uuid4()
        aid = uuid4()
        existing = Song(
            song_id=sid,
            title="S3 Cover Track",
            artist_ids=[aid],
            meta=SongMetadata(
                duration=180,
                object_file=f"{sid}.flac",
                cover_art=f"s3://covers/{sid}.png",
            ),
        )

        with patch.object(admin_router, "get_song", return_value=existing), patch.object(
            admin_router, "update_song", return_value=existing
        ) as mock_update:
            resp = self._client().patch(
                f"/api/admin/songs/{sid}",
                json={
                    "title": "Edited Title",
                    "cover_art": f" /api/songs/{sid}/cover ",
                    "release_date": "20240229",
                },
            )

        self.assertEqual(resp.status_code, 200)
        meta_arg = mock_update.call_args.kwargs["meta_updates"]
        self.assertNotIn("cover_art", meta_arg)
        self.assertEqual(meta_arg["release_date"], "2024-02-29")

        # External URL override or explicit clear still updates cover_art
        with patch.object(admin_router, "get_song", return_value=existing), patch.object(
            admin_router, "update_song", return_value=existing
        ) as mock_update_ext:
            ext_resp = self._client().patch(
                f"/api/admin/songs/{sid}",
                json={"cover_art": "https://cdn.example.com/new.jpg"},
            )
        self.assertEqual(ext_resp.status_code, 200)
        self.assertEqual(
            mock_update_ext.call_args.kwargs["meta_updates"]["cover_art"],
            "https://cdn.example.com/new.jpg",
        )

        with patch.object(admin_router, "get_song", return_value=existing), patch.object(
            admin_router, "update_song", return_value=existing
        ) as mock_update_clr:
            clr_resp = self._client().patch(
                f"/api/admin/songs/{sid}",
                json={"cover_art": ""},
            )
        self.assertEqual(clr_resp.status_code, 200)
        self.assertIsNone(mock_update_clr.call_args.kwargs["meta_updates"]["cover_art"])


if __name__ == "__main__":
    unittest.main()
