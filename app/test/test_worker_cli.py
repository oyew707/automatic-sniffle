"""
-------------------------------------------------------
Unit tests for capable-machine worker CLI and all 6 task handlers
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from datetime import date
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4
import boto3
from moto import mock_aws


@mock_aws
class TestWorkerHandlersAndCli(unittest.TestCase):
    def setUp(self):
        """
        -------------------------------------------------------
        Setup helper.
        -------------------------------------------------------
        """
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket="music-catalog")
        self.s3.put_object(Bucket="music-catalog", Key="s1.flac", Body=b"fLaCfakeaudio")

    def test_handle_get_embedding_downloads_and_upserts(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Test",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="s1.flac"),
        )
        job = MagicMock(
            job_id=uuid4(), task_type="get_embedding", payload={"song_id": str(sid)}
        )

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
        song = Song(
            song_id=sid,
            title="Test",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="s1.flac"),
        )

        genre_job = MagicMock(
            job_id=uuid4(), task_type="get_genre", payload={"song_id": str(sid)}
        )
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song
        ), patch.object(
            handlers, "_compute_genres", return_value=["Lo-Fi", "Jazz"]
        ), patch.object(
            handlers, "update_song"
        ) as mock_update:
            res = handlers.handle_job(genre_job)
        self.assertEqual(res["genres"], ["Lo-Fi", "Jazz"])
        mock_update.assert_called_once_with(
            sid, meta_updates={"genres": ["Lo-Fi", "Jazz"]}
        )

        lyrics_job = MagicMock(
            job_id=uuid4(), task_type="get_lyrics", payload={"song_id": str(sid)}
        )
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song
        ), patch.object(
            handlers,
            "_compute_lyrics",
            return_value=(
                "hello rain",
                [{"start": 0.0, "end": 2.0, "text": "hello rain"}],
            ),
        ), patch.object(
            handlers, "update_song"
        ) as mock_update2:
            res2 = handlers.handle_job(lyrics_job)
        self.assertEqual(res2["chunk_count"], 1)
        called_meta = mock_update2.call_args.kwargs["meta_updates"]["lyrics"]
        self.assertEqual(called_meta["text"], "hello rain")
        self.assertEqual(called_meta["chunks"][0]["time"], 0.0)

    def test_handle_get_audio_features_extracts_and_updates_song_meta(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Untagged Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="s1.flac", duration=0),
        )
        job = MagicMock(
            job_id=uuid4(),
            task_type="get_audio_features",
            payload={"song_id": str(sid)},
        )

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song
        ), patch.object(
            handlers,
            "_extract_audio_features",
            return_value={
                "duration": 185,
                "bpm": 112,
                "key": "F#",
                "sampling_rate": 48000,
            },
        ), patch.object(
            handlers, "update_song"
        ) as mock_update:
            result = handlers.handle_job(job)

        self.assertEqual(result["bpm"], 112)
        self.assertEqual(result["key"], "F#")
        self.assertEqual(result["sampling_rate"], 48000)
        mock_update.assert_called_once_with(
            sid,
            meta_updates={
                "bpm": 112,
                "key": "F#",
                "sampling_rate": 48000,
                "duration": 185,
            },
        )

        # Preserve existing non-zero duration when already populated
        song_with_dur = Song(
            song_id=sid,
            title="Tagged Track",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="s1.flac", duration=200),
        )
        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=song_with_dur
        ), patch.object(
            handlers,
            "_extract_audio_features",
            return_value={
                "duration": 199,
                "bpm": 95,
                "key": "C",
                "sampling_rate": 44100,
            },
        ), patch.object(
            handlers, "update_song"
        ) as mock_update2:
            handlers.handle_job(job)
        mock_update2.assert_called_once_with(
            sid,
            meta_updates={"bpm": 95, "key": "C", "sampling_rate": 44100},
        )

    def test_handle_generate_song_invokes_audio_cpp_cmd_and_chains_tasks(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Artist, Song

        ai_artist = Artist(
            person_id=uuid4(), username="sniffle-ai", name="Sniffle AI", is_band=False
        )
        job = MagicMock(
            job_id=uuid4(),
            task_type="generate_song",
            payload={
                "user_id": "user_2abc",
                "mood": "warm vinyl rain lo-fi",
                "duration_seconds": 30,
            },
        )
        # Safe lightweight python one-liner acting as fake audio.cpp CLI
        fake_cmd = f'{sys.executable} -c "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b\'RIFFfakewav\')" "{{output_path}}"'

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

        with patch.dict(
            os.environ,
            {"AUDIO_CPP_CMD": fake_cmd, "AUDIO_CPP_MODEL_NAME": "stable-audio-open"},
        ), patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_or_create_ai_artist", return_value=ai_artist
        ), patch.object(
            handlers,
            "_extract_audio_features",
            return_value={
                "duration": 30,
                "bpm": 78,
                "key": "D",
                "sampling_rate": 44100,
            },
        ), patch.object(
            handlers, "insert_song", side_effect=fake_insert
        ) as mock_insert, patch.object(
            handlers,
            "enqueue_specific_tasks",
            return_value=["get_embedding", "get_genre"],
        ) as mock_enq_tasks, patch.object(
            handlers, "enqueue_cover_art_generation"
        ) as mock_enq_cover:
            result = handlers.handle_job(job)

        self.assertIn("song_id", result)
        saved_song: Song = mock_insert.call_args.args[0]
        self.assertIsNone(mock_insert.call_args.kwargs.get("audio_embedding"))
        self.assertEqual(saved_song.artist_ids, [ai_artist.person_id])
        self.assertEqual(saved_song.meta.generated_for_user_id, "user_2abc")
        self.assertEqual(saved_song.meta.generation_mood, "warm vinyl rain lo-fi")
        self.assertEqual(saved_song.meta.generation_model, "stable-audio-open")
        self.assertEqual(saved_song.meta.release_date, date.today().isoformat())
        self.assertTrue(saved_song.meta.object_file.startswith("generated/"))
        s3_obj = self.s3.get_object(
            Bucket="music-catalog", Key=saved_song.meta.object_file
        )
        self.assertEqual(s3_obj["Body"].read(), b"RIFFfakewav")
        mock_enq_tasks.assert_called_once_with(
            saved_song.song_id, ["get_embedding", "get_genre"]
        )
        mock_enq_cover.assert_called_once_with(
            saved_song.song_id, title=saved_song.title, mood="warm vinyl rain lo-fi"
        )

    def test_handle_generate_song_defaults_duration_and_prevents_shell_injection(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Artist, Song

        ai_artist = Artist(
            person_id=uuid4(), username="sniffle-ai", name="Sniffle AI", is_band=False
        )
        with tempfile.TemporaryDirectory() as tmp_dir:
            marker_file = os.path.join(tmp_dir, "should_not_exist.txt")
            # Adversarial mood containing shell syntax and a literal {output_path} token
            adversarial_mood = (
                f"rainy synthwave $(touch {marker_file}) {{output_path}} late night ambient coding session beats"
            )
            job = MagicMock(
                job_id=uuid4(),
                task_type="generate_song",
                payload={"user_id": "user_sec", "mood": adversarial_mood},
            )
            fake_cmd = (
                f'{sys.executable} -c "import pathlib,sys; '
                f"pathlib.Path(sys.argv[3]).write_bytes(b'RIFFfake'); "
                f"assert sys.argv[2] == '45'; "
                f"assert ('{{' + 'output_path}}') in sys.argv[1]\" "
                f'"{{mood}}" {{duration}} "{{output_path}}"'
            )

            with patch.dict(
                os.environ, {"AUDIO_CPP_CMD": fake_cmd}, clear=False
            ), patch.object(
                storage, "get_s3_client", return_value=self.s3
            ), patch.object(
                handlers, "get_or_create_ai_artist", return_value=ai_artist
            ), patch.object(
                handlers,
                "_extract_audio_features",
                return_value={
                    "duration": 0,
                    "bpm": 90,
                    "key": "Am",
                    "sampling_rate": 44100,
                },
            ), patch.object(
                handlers, "insert_song", side_effect=lambda s, audio_embedding=None: s
            ) as mock_insert, patch.object(
                handlers,
                "enqueue_specific_tasks",
                return_value=["get_embedding", "get_genre"],
            ), patch.object(
                handlers, "enqueue_cover_art_generation"
            ):
                handlers.handle_job(job)

            self.assertFalse(os.path.exists(marker_file))
            saved_song: Song = mock_insert.call_args.args[0]
            self.assertLessEqual(len(saved_song.title), 60)
            self.assertEqual(saved_song.meta.duration, 45)

    def test_handle_generate_cover_art_uploads_image_and_updates_song(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Rainy Beats",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="generated/x.wav"),
        )
        job = MagicMock(
            job_id=uuid4(),
            task_type="generate_cover_art",
            payload={
                "song_id": str(sid),
                "title": "Rainy Beats",
                "mood": "rainy lo-fi",
            },
        )
        fake_cover_cmd = f'{sys.executable} -c "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b\'\\x89PNGfake\')" "{{output_path}}"'

        with patch.dict(os.environ, {"COVER_ART_CMD": fake_cover_cmd}), patch.object(
            storage, "get_s3_client", return_value=self.s3
        ), patch.object(handlers, "get_song", return_value=song), patch.object(
            handlers, "update_song"
        ) as mock_update:
            result = handlers.handle_job(job)

        self.assertEqual(result["cover_key"], f"covers/{sid}.png")
        s3_cover = self.s3.get_object(Bucket="music-catalog", Key=f"covers/{sid}.png")
        self.assertEqual(s3_cover["Body"].read(), b"\x89PNGfake")
        mock_update.assert_called_once_with(
            sid, meta_updates={"cover_art": f"s3://covers/{sid}.png"}
        )

    def test_handler_errors_on_missing_commands_and_unknown_task(self):
        from app.worker import handlers
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        song = Song(
            song_id=sid,
            title="Rainy Beats",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file="generated/x.wav"),
        )
        cover_job = MagicMock(
            job_id=uuid4(),
            task_type="generate_cover_art",
            payload={"song_id": str(sid), "title": "Rainy Beats", "mood": "lo-fi"},
        )
        with patch.dict(os.environ, {"COVER_ART_CMD": ""}, clear=False), patch.object(
            handlers, "get_song", return_value=song
        ):
            with self.assertRaisesRegex(
                RuntimeError, "COVER_ART_CMD environment variable is not configured"
            ):
                handlers.handle_job(cover_job)

        gen_job = MagicMock(
            job_id=uuid4(),
            task_type="generate_song",
            payload={"user_id": "user_1", "mood": "chill"},
        )
        with patch.dict(os.environ, {"AUDIO_CPP_CMD": ""}, clear=False):
            with self.assertRaisesRegex(
                RuntimeError, "AUDIO_CPP_CMD environment variable is not configured"
            ):
                handlers.handle_job(gen_job)

        unknown_job = MagicMock(job_id=uuid4(), task_type="bogus_task", payload={})
        with self.assertRaises(ValueError):
            handlers.handle_job(unknown_job)

    def test_cli_process_one_completes_or_fails_via_homelab_queue(self):
        from app.worker import cli

        jid = uuid4()
        job = MagicMock(
            job_id=jid, task_type="get_genre", payload={"song_id": str(uuid4())}
        )
        mock_queue = MagicMock()
        mock_queue.dequeue.return_value = job

        with patch.object(cli, "handle_job", return_value={"genres": ["Jazz"]}):
            processed = cli.process_one(
                mock_queue, worker_id="gpu-1", task_types=["get_genre"]
            )

        self.assertTrue(processed)
        mock_queue.dequeue.assert_called_once_with(
            "gpu-1",
            app_name="automatic_sniffle",
            task_types=["get_genre"],
            lease_seconds=600.0,
        )
        mock_queue.complete.assert_called_once_with(
            jid, worker_id="gpu-1", result={"genres": ["Jazz"]}
        )

        # Empty queue returns False
        mock_queue.reset_mock()
        mock_queue.dequeue.return_value = None
        self.assertFalse(cli.process_one(mock_queue, worker_id="gpu-1"))
        mock_queue.complete.assert_not_called()
        mock_queue.fail.assert_not_called()

        # Failure path calls queue.fail
        mock_queue.reset_mock()
        mock_queue.dequeue.return_value = job
        with patch.object(cli, "handle_job", side_effect=RuntimeError("OOM")):
            processed = cli.process_one(mock_queue, worker_id="gpu-1")
        self.assertTrue(processed)
        mock_queue.fail.assert_called_once_with(jid, error="OOM", worker_id="gpu-1")

    def test_cli_run_once_scan_missing_and_task_parsing(self):
        from app.worker import cli

        mock_queue = MagicMock()
        j1 = MagicMock(job_id=uuid4(), task_type="get_genre", payload={})
        j2 = MagicMock(job_id=uuid4(), task_type="get_embedding", payload={})
        mock_queue.dequeue.side_effect = [j1, j2, None]

        with patch.object(cli, "handle_job", return_value={"ok": True}):
            count = cli.run_once(
                mock_queue,
                worker_id="gpu-1",
                task_types=["get_genre", "get_embedding"],
                lease_seconds=300.0,
            )
        self.assertEqual(count, 2)
        self.assertEqual(mock_queue.complete.call_count, 2)

        # Scan missing enqueues per-song tasks including AI detection
        s1, s2 = uuid4(), uuid4()
        ai_id = uuid4()
        rows = [
            {
                "song_id": s1,
                "artist_ids": [uuid4()],
                "artist_names": ["Real Artist"],
                "meta": {"genres": []},
                "embedding_vector": None,
                "ai_generated": False,
            },
            {
                "song_id": s2,
                "artist_ids": [ai_id],
                "artist_names": ["Sniffle AI"],
                "meta": {"genres": ["Lo-Fi"], "generated_for_user_id": "u1"},
                "embedding_vector": [0.1, 0.2],
                "ai_generated": True,
            },
        ]
        with patch.object(
            cli, "get_all_songs_with_health", return_value=rows
        ), patch.object(
            cli, "get_artist", return_value=MagicMock(person_id=ai_id)
        ), patch.object(
            cli,
            "enqueue_missing_tasks_for_song",
            side_effect=[["get_embedding", "get_genre"], []],
        ) as mock_enq_missing:
            summary = cli.scan_missing(queue=mock_queue)

        self.assertEqual(summary["songs_scanned"], 2)
        self.assertEqual(summary["jobs_enqueued"], 2)
        self.assertEqual(summary["by_task"], {"get_embedding": 1, "get_genre": 1})
        self.assertFalse(mock_enq_missing.call_args_list[0].kwargs["is_ai_artist"])
        self.assertTrue(mock_enq_missing.call_args_list[1].kwargs["is_ai_artist"])

        # Task parsing validates known task names
        self.assertEqual(
            cli.parse_tasks_arg("get_embedding, get_genre"),
            ["get_embedding", "get_genre"],
        )
        with self.assertRaises(ValueError):
            cli.parse_tasks_arg("get_embedding,unknown_task")

    def test_cli_main_and_no_top_level_heavy_ml_imports(self):
        import ast
        from pathlib import Path
        from app.worker import cli

        worktree_root = Path(__file__).resolve().parents[2]
        for rel in ("app/worker/__init__.py", "app/worker/handlers.py", "app/worker/cli.py"):
            tree = ast.parse((worktree_root / rel).read_text())
            top_imports = set()
            for node in tree.body:
                if isinstance(node, ast.Import):
                    top_imports.update(a.name.split(".")[0] for a in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top_imports.add(node.module.split(".")[0])
            self.assertFalse(
                {"torch", "torchaudio", "transformers", "librosa", "faster_whisper", "mlx_whisper"}
                & top_imports,
                rel,
            )

        mock_queue = MagicMock()
        mock_queue.dequeue.return_value = None
        with patch.object(cli, "load_dotenv"), patch.object(
            cli, "get_queue_client", return_value=mock_queue
        ), patch.object(
            cli, "close_queue_client"
        ) as mock_close, patch.object(
            cli, "scan_missing", return_value={"songs_scanned": 0, "jobs_enqueued": 0, "by_task": {}}
        ) as mock_scan:
            code_scan = cli.main(["--scan-missing"])
            code_once = cli.main(["--once", "--tasks", "get_genre", "--worker-id", "w1"])

        self.assertEqual(code_scan, 0)
        self.assertEqual(code_once, 0)
        mock_scan.assert_called_once_with(queue=mock_queue)
        mock_queue.dequeue.assert_called_once_with(
            "w1",
            app_name="automatic_sniffle",
            task_types=["get_genre"],
            lease_seconds=600.0,
        )
        self.assertEqual(mock_close.call_count, 2)

        with patch.object(cli, "load_dotenv"), patch.object(
            cli, "get_queue_client", return_value=None
        ):
            self.assertEqual(cli.main(["--once"]), 1)

    def test_ensure_ml_compatible_audio_transcodes_m4a_and_skips_native_formats(self):
        import types
        import numpy as np
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Song, SongMetadata

        with tempfile.TemporaryDirectory() as tmp_dir:
            wav_file = os.path.join(tmp_dir, "native.wav")
            mp3_file = os.path.join(tmp_dir, "native.mp3")
            flac_file = os.path.join(tmp_dir, "native.flac")
            m4a_file = os.path.join(tmp_dir, "upload.m4a")
            for p in (wav_file, mp3_file, flac_file, m4a_file):
                open(p, "wb").write(b"dummy")

            # Native formats pass through untouched without importing librosa/soundfile
            self.assertEqual(handlers._ensure_ml_compatible_audio(wav_file), wav_file)
            self.assertEqual(handlers._ensure_ml_compatible_audio(mp3_file), mp3_file)
            self.assertEqual(handlers._ensure_ml_compatible_audio(flac_file), flac_file)

            # Stereo (2, N) array from librosa.load(..., sr=None, mono=False) is transposed for soundfile
            fake_samples = np.zeros((2, 1600), dtype=np.float32)
            fake_librosa = types.ModuleType("librosa")
            fake_librosa.load = MagicMock(return_value=(fake_samples, 44100))
            fake_soundfile = types.ModuleType("soundfile")
            fake_soundfile.write = MagicMock()

            with patch.dict(
                sys.modules, {"librosa": fake_librosa, "soundfile": fake_soundfile}
            ):
                transcoded = handlers._ensure_ml_compatible_audio(m4a_file)

            self.assertTrue(transcoded.endswith(".wav"))
            self.assertEqual(transcoded, os.path.join(tmp_dir, "upload.wav"))
            fake_librosa.load.assert_called_once_with(m4a_file, sr=None, mono=False)
            write_args = fake_soundfile.write.call_args.args
            self.assertEqual(write_args[0], transcoded)
            self.assertEqual(write_args[1].shape, (1600, 2))
            self.assertEqual(write_args[2], 44100)

        # End-to-end through handle_get_embedding on an .m4a song in S3
        sid = uuid4()
        m4a_song = Song(
            song_id=sid,
            title="M4A Upload",
            artist_ids=[uuid4()],
            meta=SongMetadata(object_file=f"{sid}.m4a"),
        )
        self.s3.put_object(Bucket="music-catalog", Key=f"{sid}.m4a", Body=b"m4abytes")
        job = MagicMock(
            job_id=uuid4(), task_type="get_embedding", payload={"song_id": str(sid)}
        )

        def fake_transcode(path: str) -> str:
            """
            -------------------------------------------------------
            Fake transcode helper.
            -------------------------------------------------------
            Parameters:
               path - path (str)
            Returns:
               result - returned value (str)
            -------------------------------------------------------
            """
            wav_out = os.path.splitext(path)[0] + ".wav"
            open(wav_out, "wb").write(b"RIFFwav")
            return wav_out

        with patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_song", return_value=m4a_song
        ), patch.object(
            handlers, "_ensure_ml_compatible_audio", side_effect=fake_transcode
        ) as mock_transcode, patch.object(
            handlers, "_compute_embedding", return_value=[0.5, 0.5]
        ) as mock_embed, patch.object(
            handlers, "upsert_song_embedding", return_value=True
        ):
            handlers.handle_job(job)

        self.assertTrue(mock_transcode.call_args.args[0].endswith(".m4a"))
        self.assertTrue(mock_embed.call_args.args[0].endswith(".wav"))

    def test_handle_generate_song_whitespace_model_and_post_commit_enqueue_resilience(self):
        from app.worker import handlers
        from app.db.repository import storage
        from app.db.schema import Artist, Song

        ai_artist = Artist(
            person_id=uuid4(), username="sniffle-ai", name="Sniffle AI", is_band=False
        )
        job = MagicMock(
            job_id=uuid4(),
            task_type="generate_song",
            payload={"user_id": "user_2abc", "mood": "evening drizzle", "duration_seconds": 15},
        )
        fake_cmd = f'{sys.executable} -c "import pathlib,sys; pathlib.Path(sys.argv[1]).write_bytes(b\'RIFFfakewav\')" "{{output_path}}"'

        with patch.dict(
            os.environ,
            {"AUDIO_CPP_CMD": fake_cmd, "AUDIO_CPP_MODEL_NAME": "   "},
        ), patch.object(storage, "get_s3_client", return_value=self.s3), patch.object(
            handlers, "get_or_create_ai_artist", return_value=ai_artist
        ), patch.object(
            handlers,
            "_extract_audio_features",
            return_value={"duration": 15, "bpm": 80, "key": "C", "sampling_rate": 44100},
        ), patch.object(
            handlers, "insert_song", side_effect=lambda s, audio_embedding=None: s
        ), patch.object(
            handlers, "enqueue_specific_tasks", side_effect=RuntimeError("queue blip")
        ), patch.object(
            handlers, "enqueue_cover_art_generation", side_effect=RuntimeError("queue blip 2")
        ):
            result = handlers.handle_job(job)

        self.assertEqual(result["model"], handlers.DEFAULT_GENERATION_MODEL)

    def test_cli_main_calls_load_dotenv_before_connecting(self):
        from app.db.repository import base_db, storage
        from app.queue import client as queue_client
        from app.worker import cli

        observed: dict[str, object] = {}
        mock_queue = MagicMock()
        mock_queue.dequeue.return_value = None

        def fake_load_dotenv():
            """
            -------------------------------------------------------
            Fake load dotenv helper.
            -------------------------------------------------------
            """
            os.environ["POSTGRES_USERNAME"] = "dotenv_user"
            os.environ["POSTGRES_PASSWORD"] = "dotenv_pass"
            os.environ["POSTGRES_DB"] = "dotenv_db"
            os.environ["S3_BUCKET_NAME"] = "dotenv-bucket"

        def fake_get_queue_client():
            """
            -------------------------------------------------------
            Fake get queue client helper.
            -------------------------------------------------------
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            observed["dsn"] = queue_client.build_queue_dsn()
            observed["db"] = base_db.get_db_name()
            observed["bucket"] = storage.get_bucket_name()
            return mock_queue

        with patch.dict(os.environ, {}, clear=True), patch.object(
            cli, "load_dotenv", side_effect=fake_load_dotenv
        ), patch.object(
            cli, "get_queue_client", side_effect=fake_get_queue_client
        ), patch.object(cli, "close_queue_client"):
            rc = cli.main(["--once"])

        self.assertEqual(rc, 0)
        self.assertEqual(
            observed,
            {
                "dsn": "postgresql://dotenv_user:dotenv_pass@localhost:5432/queue",
                "db": "dotenv_db",
                "bucket": "dotenv-bucket",
            },
        )

    def test_cli_process_one_stops_heartbeat_thread_before_fail_or_complete_and_poll_recovers(self):
        import threading
        from app.worker import cli

        jid = uuid4()
        job = MagicMock(
            job_id=jid, task_type="get_genre", payload={"song_id": str(uuid4())}
        )
        events: list[str] = []
        created_threads: list[threading.Thread] = []
        orig_thread_cls = threading.Thread

        def tracked_thread(*args, **kwargs):
            """
            -------------------------------------------------------
            Tracked thread helper.
            -------------------------------------------------------
            Parameters:
               *args - args (Any)
               **kwargs - kwargs (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            t = orig_thread_cls(*args, **kwargs)
            created_threads.append(t)
            return t

        def checked_fail(*args, **kwargs):
            """
            -------------------------------------------------------
            Checked fail helper.
            -------------------------------------------------------
            Parameters:
               *args - args (Any)
               **kwargs - kwargs (Any)
            -------------------------------------------------------
            """
            events.append(f"fail:alive={created_threads[-1].is_alive()}")

        mock_queue = MagicMock()
        mock_queue.dequeue.return_value = job
        mock_queue.fail.side_effect = checked_fail

        with patch.object(cli.threading, "Thread", side_effect=tracked_thread), patch.object(
            cli, "handle_job", side_effect=RuntimeError("boom")
        ):
            cli.process_one(mock_queue, worker_id="w1", lease_seconds=5.0)

        self.assertEqual(events, ["fail:alive=False"])

        # poll_loop logs and continues across transient run_once exceptions
        stop_event = threading.Event()
        calls = 0

        def flaky_run_once(*args, **kwargs):
            """
            -------------------------------------------------------
            Flaky run once helper.
            -------------------------------------------------------
            Parameters:
               *args - args (Any)
               **kwargs - kwargs (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("transient DB outage")
            stop_event.set()
            return 0

        with patch.object(cli, "run_once", side_effect=flaky_run_once):
            cli.poll_loop(
                mock_queue,
                worker_id="w1",
                poll_seconds=0.001,
                stop_event=stop_event,
            )
        self.assertEqual(calls, 2)


if __name__ == "__main__":
    unittest.main()
