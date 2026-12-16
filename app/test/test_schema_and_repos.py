"""
-------------------------------------------------------
Unit tests for SongMetadata extensions, Clerk ID normalization, AI artist, and CRUD
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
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

        self.assertIn("NULLIF(songs.meta->>'duration', '')::numeric::int", index_sql)

    def test_ttl_cache_expires_respects_maxsize_and_exposes_cache_info_and_clear(self):
        from app.db.repository import base_db

        now = [100.0]
        calls = 0

        @base_db.ttl_cache(maxsize=2, ttl=30.0)
        def cached_lookup(key: str) -> str:
            """
            -------------------------------------------------------
            Cached lookup helper.
            -------------------------------------------------------
            Parameters:
               key - object store key or lookup key (str)
            Returns:
               result - returned value (str)
            -------------------------------------------------------
            """
            nonlocal calls
            calls += 1
            return f"val:{key}:{calls}"

        with patch.object(base_db.time, "monotonic", side_effect=lambda: now[0]):
            first = cached_lookup("a")
            second = cached_lookup("a")
            self.assertEqual(first, second)
            self.assertEqual(calls, 1)
            info = cached_lookup.cache_info()
            self.assertEqual((info.hits, info.misses, info.maxsize, info.currsize), (1, 1, 2, 1))

            # Advance past 30s TTL -> cache entry expires and refreshes
            now[0] += 30.5
            refreshed = cached_lookup("a")
            self.assertNotEqual(refreshed, first)
            self.assertEqual(calls, 2)

            # LRU eviction keeps size <= maxsize=2
            cached_lookup("b")
            cached_lookup("c")
            self.assertLessEqual(cached_lookup.cache_info().currsize, 2)

            cached_lookup.cache_clear()
            cleared = cached_lookup.cache_info()
            self.assertEqual((cleared.hits, cleared.misses, cleared.currsize), (0, 0, 0))

    def test_repo_caches_expire_and_invalidate_across_song_and_playlist_mutations(self):
        from app.db.repository import artist_repo, base_db, playlist_repo, song_repo
        from app.db.schema import Playlist, Song, SongMetadata

        sid = uuid4()
        aid = uuid4()
        pid = uuid4()
        now = [500.0]
        song_row = {
            "song_id": sid,
            "title": "Cached Song",
            "artist_ids": [aid],
            "meta": SongMetadata(duration=60).model_dump(),
        }
        playlist_row = {
            "playlist_id": pid,
            "name": "Mix",
            "description": None,
            "user_ids": [aid],
            "is_album": False,
            "public": True,
        }
        song_obj = Song(**song_row)
        playlist_obj = Playlist(**playlist_row)

        song_repo.get_song.cache_clear()
        artist_repo.get_songs_by_artist.cache_clear()
        playlist_repo.get_playlist.cache_clear()
        playlist_repo.get_songs_in_playlist.cache_clear()

        with patch.object(base_db.time, "monotonic", side_effect=lambda: now[0]):
            with patch.object(song_repo, "fetch_one", return_value=song_row) as mock_fetch_song:
                self.assertEqual(song_repo.get_song(song_id=sid).title, "Cached Song")
                self.assertEqual(song_repo.get_song(song_id=sid).title, "Cached Song")
                self.assertEqual(mock_fetch_song.call_count, 1)
                now[0] += 31.0
                self.assertEqual(song_repo.get_song(song_id=sid).title, "Cached Song")
                self.assertEqual(mock_fetch_song.call_count, 2)

            with patch.object(artist_repo, "fetch_all", return_value=[song_row]) as mock_artist_songs:
                self.assertEqual(len(artist_repo.get_songs_by_artist(artist_id=aid)), 1)
                self.assertEqual(len(artist_repo.get_songs_by_artist(artist_id=aid)), 1)
                self.assertEqual(mock_artist_songs.call_count, 1)
                now[0] += 31.0
                self.assertEqual(len(artist_repo.get_songs_by_artist(artist_id=aid)), 1)
                self.assertEqual(mock_artist_songs.call_count, 2)

            # Song mutations invalidate artist and playlist song caches too
            with patch.object(song_repo, "upsert_one", return_value=song_row), patch.object(
                artist_repo.get_songs_by_artist, "cache_clear", wraps=artist_repo.get_songs_by_artist.cache_clear
            ) as mock_art_clear, patch.object(
                playlist_repo.get_songs_in_playlist,
                "cache_clear",
                wraps=playlist_repo.get_songs_in_playlist.cache_clear,
            ) as mock_pl_songs_clear:
                song_repo.insert_song(song_obj)
            self.assertEqual(mock_art_clear.call_count, 1)
            self.assertEqual(mock_pl_songs_clear.call_count, 1)

            with patch.object(song_repo, "get_song", return_value=song_obj), patch.object(
                song_repo, "upsert_one", return_value=song_row
            ), patch.object(
                artist_repo.get_songs_by_artist, "cache_clear"
            ) as mock_art_clear_upd, patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_pl_songs_clear_upd:
                song_repo.update_song(sid, title="Updated")
            mock_art_clear_upd.assert_called_once()
            mock_pl_songs_clear_upd.assert_called_once()

            mock_conn = MagicMock()
            mock_cursor = MagicMock()
            mock_conn.cursor.return_value.__enter__.return_value = mock_cursor
            with patch.object(song_repo, "get_song", return_value=song_obj), patch.object(
                song_repo, "get_postgres_conn", return_value=mock_conn
            ), patch.object(
                artist_repo.get_songs_by_artist, "cache_clear"
            ) as mock_art_clear_del, patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_pl_songs_clear_del:
                song_repo.delete_song(sid)
            mock_art_clear_del.assert_called_once()
            mock_pl_songs_clear_del.assert_called_once()

            # Playlist mutations clear get_songs_in_playlist (and delete_playlist clears get_playlist)
            with patch.object(playlist_repo, "get_playlist", return_value=playlist_obj), patch.object(
                playlist_repo, "fetch_all", return_value=[song_row]
            ) as mock_pl_fetch:
                playlist_repo.get_songs_in_playlist(aid, "admin", pid)
                playlist_repo.get_songs_in_playlist(aid, "admin", pid)
                self.assertEqual(mock_pl_fetch.call_count, 1)
                now[0] += 31.0
                playlist_repo.get_songs_in_playlist(aid, "admin", pid)
                self.assertEqual(mock_pl_fetch.call_count, 2)

            with patch.object(
                playlist_repo, "_get_playlist_song_positions", return_value=[]
            ), patch.object(
                playlist_repo, "upsert_one", return_value={"playlist_id": pid, "song_id": sid, "position": "i"}
            ), patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_add_clear:
                playlist_repo.add_song_to_playlist(pid, sid)
            mock_add_clear.assert_called_once()

            mock_cursor.rowcount = 1
            with patch.object(playlist_repo, "get_postgres_conn", return_value=mock_conn), patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_rm_clear:
                self.assertTrue(playlist_repo.remove_song_from_playlist(pid, sid))
            mock_rm_clear.assert_called_once()

            sid2 = uuid4()
            with patch.object(playlist_repo, "get_playlist", return_value=playlist_obj), patch.object(
                playlist_repo,
                "_get_playlist_song_positions",
                return_value=[{"song_id": sid, "position": "i"}, {"song_id": sid2, "position": "j"}],
            ), patch.object(
                playlist_repo, "upsert_one", return_value={"playlist_id": pid, "song_id": sid, "position": "k"}
            ), patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_reord_clear:
                playlist_repo.reorder_song_in_playlist(aid, "admin", pid, sid, after_song_id=sid2)
            mock_reord_clear.assert_called_once()

            with patch.object(playlist_repo, "upsert_one", return_value=playlist_row), patch.object(
                playlist_repo.get_playlist, "cache_clear"
            ) as mock_up_pl_clear, patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_up_songs_clear:
                playlist_repo._upsert_playlist(playlist_obj, is_album=False)
            mock_up_pl_clear.assert_called_once()
            mock_up_songs_clear.assert_called_once()

            with patch.object(playlist_repo, "get_postgres_conn", return_value=mock_conn), patch.object(
                playlist_repo.get_playlist, "cache_clear"
            ) as mock_del_pl_clear, patch.object(
                playlist_repo.get_songs_in_playlist, "cache_clear"
            ) as mock_del_songs_clear:
                self.assertTrue(playlist_repo.delete_playlist(pid))
            mock_del_pl_clear.assert_called_once()
            mock_del_songs_clear.assert_called_once()


if __name__ == "__main__":
    unittest.main()
