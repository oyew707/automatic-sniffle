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

        default_meta = SongMetadata()
        self.assertEqual(default_meta.duration, 0)
        self.assertEqual(default_meta.release_date, "")
        self.assertFalse(default_meta.explicit)
        self.assertEqual(default_meta.bpm, 0)
        self.assertEqual(default_meta.key, "")
        self.assertEqual(default_meta.sampling_rate, 0)

        meta = SongMetadata(
            duration=45,
            generated_for_user_id="user_2abc",
            generation_mood="rainy late night lo-fi study beats",
            generation_model="stable-audio-open",
        )
        self.assertEqual(meta.generated_for_user_id, "user_2abc")
        self.assertEqual(meta.generation_mood, "rainy late night lo-fi study beats")
        self.assertEqual(meta.generation_model, "stable-audio-open")

        legacy = {
            "text": "hello world",
            "timestamped": [{"start": 1.5, "end": 3.0, "text": "hello world"}],
        }
        normalized = normalize_lyrics(legacy)
        self.assertEqual(normalized["text"], "hello world")
        self.assertEqual(normalized["chunks"][0]["time"], 1.5)
        self.assertEqual(normalized["chunks"][0]["start"], 1.5)
        self.assertEqual(normalized["chunks"][0]["end"], 3.0)
        self.assertEqual(normalized["chunks"][0]["text"], "hello world")

        modern = {
            "text": "line two",
            "chunks": [{"time": 2.0, "start": 2.0, "end": 4.0, "text": "line two"}],
        }
        self.assertEqual(normalize_lyrics(modern), modern)
        self.assertIsNone(normalize_lyrics(None))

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

        with patch.object(artist_repo, "get_artist", return_value=created), patch.object(
            artist_repo, "insert_artist"
        ) as mock_insert_existing:
            existing_result = artist_repo.get_or_create_ai_artist()

        self.assertEqual(existing_result.person_id, created.person_id)
        mock_insert_existing.assert_not_called()

    def test_insert_song_skips_embedding_insert_when_none_empty_or_zeros(self):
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
        for bad_emb in (None, [], [0.0, 0.0, 0.0]):
            with patch.object(song_repo, "upsert_one", return_value=row_dict) as mock_upsert:
                saved = song_repo.insert_song(song, audio_embedding=bad_emb)
            self.assertIsNotNone(saved)
            self.assertEqual(mock_upsert.call_count, 1)  # songs table only, no dummy embedding

        song_with_dict_meta = Song(
            song_id=sid,
            title="Dict Meta Track",
            artist_ids=[aid],
            meta={"duration": 90, "album": "Test Album"},
        )
        with patch.object(song_repo, "upsert_one", return_value=row_dict) as mock_upsert:
            saved_valid = song_repo.insert_song(song_with_dict_meta, audio_embedding=[0.1, 0.2])
        self.assertIsNotNone(saved_valid)
        self.assertEqual(mock_upsert.call_count, 2)

    def test_song_embedding_get_and_upsert(self):
        from app.db.repository import song_repo

        sid = uuid4()
        with patch.object(song_repo, "fetch_one", return_value={"vector": [0.5, 0.25]}):
            vec = song_repo.get_song_embedding(sid)
        self.assertEqual(vec, [0.5, 0.25])

        with patch.object(song_repo, "fetch_one", return_value={}):
            missing = song_repo.get_song_embedding(sid)
        self.assertIsNone(missing)

        with patch.object(song_repo, "upsert_one", return_value={"song_id": sid}) as mock_upsert:
            ok = song_repo.upsert_song_embedding(sid, [0.5, 0.25], model="mert")
        self.assertTrue(ok)
        self.assertIn("ON CONFLICT (song_id, model) DO UPDATE", mock_upsert.call_args.args[0])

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
        with patch.object(song_repo, "get_song", return_value=existing) as mock_get, patch.object(
            song_repo, "upsert_one", return_value=updated_row
        ):
            mock_get.cache_clear = MagicMock()
            updated = song_repo.update_song(sid, title="New Title", meta_updates={"genres": ["Lo-Fi"], "bpm": 84})

        self.assertEqual(updated.title, "New Title")
        self.assertEqual(updated.meta["genres"], ["Lo-Fi"])
        mock_get.cache_clear.assert_called_once()

    def test_delete_song_removes_related_rows_and_clears_cache(self):
        from app.db.repository import song_repo
        from app.db.schema import Song, SongMetadata

        sid = uuid4()
        existing = Song(song_id=sid, title="Gone", artist_ids=[uuid4()], meta=SongMetadata(object_file="x.flac"))
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value.__enter__.return_value = mock_cursor

        with patch.object(song_repo, "get_song", return_value=existing) as mock_get, patch.object(
            song_repo, "get_postgres_conn", return_value=mock_conn
        ):
            mock_get.cache_clear = MagicMock()
            deleted = song_repo.delete_song(sid)

        self.assertEqual(deleted.song_id, sid)
        self.assertGreaterEqual(mock_cursor.execute.call_count, 5)
        mock_conn.commit.assert_called_once()
        mock_get.cache_clear.assert_called_once()

    def test_generated_songs_health_and_index_queries_and_exports(self):
        from app.db import repository
        from app.db.repository import song_repo

        with patch.object(song_repo, "fetch_all", return_value=[{"song_id": uuid4()}]) as mock_fetch:
            gen_rows = song_repo.get_generated_songs_for_user("user_2abc")
        self.assertEqual(len(gen_rows), 1)
        self.assertIn("generated_for_user_id", mock_fetch.call_args.args[0])
        self.assertIn("ORDER BY", mock_fetch.call_args.args[0])

        with patch.object(song_repo, "fetch_all", return_value=[{"song_id": uuid4()}]) as mock_fetch:
            health_rows = song_repo.get_all_songs_with_health()
        self.assertEqual(len(health_rows), 1)
        self.assertIn("embeddings", mock_fetch.call_args.args[0])
        self.assertIn("mert", mock_fetch.call_args.args[0])

        with patch.object(song_repo, "fetch_all", return_value=[{"song_id": uuid4()}]) as mock_fetch:
            index_rows = song_repo.get_all_songs_index()
        self.assertEqual(len(index_rows), 1)
        index_sql = mock_fetch.call_args.args[0]
        self.assertIn("LEFT JOIN artists", index_sql)
        self.assertIn("ai_generated", index_sql)

        for sym in (
            "normalize_user_id",
            "AI_ARTIST_USERNAME",
            "AI_ARTIST_NAME",
            "get_or_create_ai_artist",
            "get_song_embedding",
            "upsert_song_embedding",
            "update_song",
            "delete_song",
            "get_generated_songs_for_user",
            "get_all_songs_with_health",
        ):
            self.assertTrue(hasattr(repository, sym), f"Missing export: {sym}")


if __name__ == "__main__":
    unittest.main()
