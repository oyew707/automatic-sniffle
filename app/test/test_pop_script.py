"""
-------------------------------------------------------
Test file for populate_music_catalog.py
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""

# Imports
from random import choices, randint, uniform
import boto3
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
from uuid import uuid4
from moto import mock_aws
from app.db.schema import Song, SongMetadata
from app.utils.populate_music_catalog import (
    convert_duration_to_seconds,
    get_or_create_song,
    populate_music_catalog,
)
import torch

# Constants
MOCK_S3_BUCKET = "test-bucket"
genres = [
    "Rock",
    "Pop",
    "Jazz",
    "Classical",
    "Hip-Hop",
    "Electronic",
    "Blues",
    "Country",
    "Reggae",
    "Folk",
    "Metal",
    "R&B",
    "Soul",
    "Punk",
    "Disco",
]


@mock_aws
class TestPopulateMusicCatalog(unittest.TestCase):
    """
    -------------------------------------------------------
    Test cases for populate_music_catalog.py
    -------------------------------------------------------
    """

    def setUp(self):
        """
        -------------------------------------------------------
        Setup for the test cases
        -------------------------------------------------------
        """
        self.s3 = boto3.client("s3", region_name="us-east-1")
        self.s3.create_bucket(Bucket=MOCK_S3_BUCKET)

        # Common patches
        self.mock_bucket = patch(
            "app.utils.populate_music_catalog.S3_BUCKET_NAME",
            MOCK_S3_BUCKET,
        ).start()

        self.mock_get_s3_client = patch(
            "app.utils.populate_music_catalog.get_s3_client", return_value=self.s3
        ).start()

        self.mock_parse_args = patch(
            "app.utils.populate_music_catalog.parse_args"
        ).start()

        self.mock_discover_audio_files = patch(
            "app.utils.populate_music_catalog.discover_audio_files"
        ).start()

        self.mock_get_genre = patch(
            "app.utils.populate_music_catalog.get_genre"
        ).start()

        self.mock_get_lyrics = patch(
            "app.utils.populate_music_catalog.get_lyrics"
        ).start()

        self.mock_get_audio_embedding = patch(
            "app.utils.populate_music_catalog.get_audio_embedding"
        ).start()

        self.mock_prep_catalog = patch(
            "app.utils.populate_music_catalog.prep_catalog"
        ).start()

        self.mock_create_artist = patch(
            "app.utils.populate_music_catalog.get_or_create_artists"
        ).start()

        self.mock_create_album = patch(
            "app.utils.populate_music_catalog.get_or_create_album"
        ).start()

        self.mock_create_song = patch(
            "app.utils.populate_music_catalog.get_or_create_song"
        ).start()

        self.mock_enqueue_missing = patch(
            "app.utils.populate_music_catalog.enqueue_missing_tasks_for_song"
        ).start()

    def tearDown(self):
        """
        -------------------------------------------------------
        Teardown for the test cases
        -------------------------------------------------------
        """
        patch.stopall()  # Stop all patches after each test

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_convert_duration_to_seconds(self, mock_ensure_table_exists):
        """
        -------------------------------------------------------
        Test the convert_duration_to_seconds function
        -------------------------------------------------------
        """
        # Arrange
        test_cases = {
            "3:45": 225,
            "0:30": 30,
            "1:00": 60,
            "10:00": 600,
            "0:00": 0,
            "12:34": 754,
        }

        # Act & Assert
        for duration_str, expected in test_cases.items():
            with self.subTest(duration_str=duration_str):
                result = convert_duration_to_seconds(duration_str)
                self.assertEqual(result, expected)

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_convert_duration_to_seconds_invalid_format(self, mock_ensure_table_exists):
        """
        -------------------------------------------------------
        Test the convert_duration_to_seconds function with invalid formats
        -------------------------------------------------------
        """
        # Arrange
        invalid_durations = [5000, "abc"]

        # Act & Assert
        for duration_str in invalid_durations:
            with self.subTest(duration_str=duration_str):
                with self.assertRaises(Exception):
                    convert_duration_to_seconds(duration_str)

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_populate_music_catalog(self, mock_ensure_table_exists):
        """
        -------------------------------------------------------
        Test the populate_music_catalog function
        -------------------------------------------------------
        """
        # Arrange
        n = randint(1, 10)  # Random number of songs to test
        self.mock_parse_args.return_value = MagicMock(
            data_dir="/tmp", audio_type="flac"
        )
        self.mock_discover_audio_files.return_value = [
            (f"song_{i+1}.flac", f"song_{i+1}.info.json") for i in range(n)
        ]
        self.mock_get_genre.return_value = [choices(genres, k=2) for i in range(n)]

        text_lyrics = [f"Lyrics for song {i}" for i in range(1, n + 1)]
        timestamped_lyrics = [
            [{"start": 0, "end": 10, "text": f"Lyrics for song {i}"}]
            for i in range(1, n + 1)
        ]
        self.mock_get_lyrics.return_value = (text_lyrics, timestamped_lyrics)

        def prep_catalog_side_effect(folder, audio_file, metadata_file):
            """
            -------------------------------------------------------
            Prep catalog side effect helper.
            -------------------------------------------------------
            Parameters:
               folder - folder (Any)
               audio_file - audio file (Any)
               metadata_file - metadata file (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            i = int(audio_file.split("_")[1].split(".")[0])
            return (
                {
                    "name": f"Song {i}",
                    "duration": 180,
                    "release_date": datetime(2024, 1, 1),
                    "explicit": False,
                    "bpm": 120,
                    "key": "C",
                    "sampling_rate": 44100,
                    "album": f"Album {i}",
                    "artists": [f"Artist {i}"],
                    "object_file": audio_file,
                },
                audio_file.encode(),
            )

        self.mock_prep_catalog.side_effect = prep_catalog_side_effect
        album = MagicMock(id="album1", title="Album 1")
        self.mock_create_album.return_value = album
        self.mock_create_artist.return_value = ["artist1"]

        self.mock_get_audio_embedding.return_value = [
            torch.tensor([uniform(0, 1) for _ in range(512)]) for _ in range(n)
        ]

        # Act
        populate_music_catalog()

        # Assert
        self.mock_get_s3_client.assert_called_once()
        self.mock_parse_args.assert_called_once()
        self.mock_discover_audio_files.assert_called_once()
        self.mock_get_genre.assert_called_once()
        self.mock_get_lyrics.assert_called_once()
        self.assertEqual(self.mock_prep_catalog.call_count, n)
        self.assertEqual(self.mock_create_artist.call_count, n)
        self.assertEqual(self.mock_create_album.call_count, n)
        self.assertEqual(self.mock_create_song.call_count, n)

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_populate_music_catalog_s3_fail(self, mock_ensure_table_exists):
        """
        -------------------------------------------------------
        Test the populate_music_catalog function
        -------------------------------------------------------
        """
        # Arrange
        n = randint(1, 10)  # Random number of songs to test
        self.mock_parse_args.return_value = MagicMock(
            data_dir="/tmp", audio_type="flac"
        )
        self.mock_discover_audio_files.return_value = [
            (f"song_{i+1}.flac", f"song_{i+1}.info.json") for i in range(n)
        ]
        self.mock_get_genre.return_value =  [choices(genres, k=2) for i in range(n)]

        text_lyrics = [f"Lyrics for song {i}" for i in range(1, n + 1)]
        timestamped_lyrics = [
            [{"start": 0, "end": 10, "text": f"Lyrics for song {i}"}]
            for i in range(1, n + 1)
        ]
        self.mock_get_lyrics.return_value = (text_lyrics, timestamped_lyrics)

        def prep_catalog_side_effect(folder, audio_file, metadata_file):
            """
            -------------------------------------------------------
            Prep catalog side effect helper.
            -------------------------------------------------------
            Parameters:
               folder - folder (Any)
               audio_file - audio file (Any)
               metadata_file - metadata file (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            i = int(audio_file.split("_")[1].split(".")[0])
            return (
                {
                    "name": f"Song {i}",
                    "duration": 180,
                    "release_date": datetime(2024, 1, 1),
                    "explicit": False,
                    "bpm": 120,
                    "key": "C",
                    "sampling_rate": 44100,
                    "album": f"Album {i}",
                    "artists": [f"Artist {i}"],
                    "object_file": audio_file,
                },
                audio_file.encode(),
            )

        self.s3.put_object = MagicMock(side_effect=RuntimeError("S3 unavailable"))
        self.mock_prep_catalog.side_effect = prep_catalog_side_effect
        self.mock_get_audio_embedding.return_value = [
            torch.tensor([uniform(0, 1) for _ in range(512)]) for _ in range(n)
        ]

        # Act & Assert
        with self.assertRaises(RuntimeError):
            populate_music_catalog()

        # Assert
        self.mock_get_s3_client.assert_called_once()
        self.mock_parse_args.assert_called_once()
        self.mock_discover_audio_files.assert_called_once()
        self.mock_get_genre.assert_called_once()
        self.mock_get_lyrics.assert_called_once()
        self.mock_create_artist.assert_not_called()
        self.mock_create_album.assert_not_called()
        self.mock_create_song.assert_not_called()

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_populate_music_catalog_model_fail(self, mock_ensure_table_exists):
        """
        -------------------------------------------------------
        Test the populate_music_catalog function
        -------------------------------------------------------
        """
        # Arrange
        n = randint(1, 10)  # Random number of songs to test
        self.mock_parse_args.return_value = MagicMock(
            data_dir="/tmp", audio_type="flac"
        )
        self.mock_discover_audio_files.return_value = [
            (f"song_{i+1}.flac", f"metadata_{i+1}.info.json") for i in range(n)
        ]
        self.mock_get_genre.side_effect = RuntimeError("Model unavailable")
        self.mock_get_lyrics.side_effect = RuntimeError("Model unavailable")
        self.mock_get_audio_embedding.side_effect = RuntimeError("Model unavailable")

        def prep_catalog_side_effect(folder, audio_file, metadata_file):
            """
            -------------------------------------------------------
            Prep catalog side effect helper.
            -------------------------------------------------------
            Parameters:
               folder - folder (Any)
               audio_file - audio file (Any)
               metadata_file - metadata file (Any)
            Returns:
               result - returned value (Any)
            -------------------------------------------------------
            """
            i = int(audio_file.split("_")[1].split(".")[0])
            return (
                {
                    "name": f"Song {i}",
                    "duration": 180,
                    "release_date": datetime(2024, 1, 1),
                    "explicit": False,
                    "bpm": 120,
                    "key": "C",
                    "sampling_rate": 44100,
                    "album": f"Album {i}",
                    "artists": [f"Artist {i}"],
                    "object_file": audio_file,
                },
                audio_file.encode(),
            )

        self.mock_prep_catalog.side_effect = prep_catalog_side_effect
        album = MagicMock(id="album1", title="Album 1")
        self.mock_create_album.return_value = album
        self.mock_create_artist.return_value = ["artist1"]

        # Act & Assert
        populate_music_catalog()

        # Assert
        self.mock_get_s3_client.assert_called_once()
        self.mock_parse_args.assert_called_once()
        self.mock_discover_audio_files.assert_called_once()
        self.mock_get_genre.assert_called_once()
        self.assertEqual(self.mock_prep_catalog.call_count, n)
        self.assertEqual(self.mock_create_artist.call_count, n)
        self.assertEqual(self.mock_create_album.call_count, n)
        self.assertEqual(self.mock_create_song.call_count, n)

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_get_or_create_song_passes_none_not_zero_vector(
        self, mock_ensure_table_exists
    ):
        """Verify get_or_create_song never passes dummy [0]*1024 embeddings."""
        del mock_ensure_table_exists
        artist_id = uuid4()
        album_id = uuid4()
        res_metadata = {
            "name": "No Embedding Track",
            "duration": 180,
            "release_date": datetime(2024, 1, 1),
            "explicit": False,
            "bpm": 120,
            "key": "C",
            "sampling_rate": 44100,
            "genres": None,
            "lyrics": None,
            "object_file": "track.flac",
        }
        with patch(
            "app.utils.populate_music_catalog.insert_song",
            side_effect=lambda song, audio_embedding=None: song,
        ) as mock_insert:
            get_or_create_song(res_metadata, [artist_id], album_id, embedding=None)

        self.assertIsNone(mock_insert.call_args.kwargs["audio_embedding"])

    @patch("app.utils.populate_music_catalog.ensure_table_exists")
    def test_populate_music_catalog_partial_model_failure_enqueues_missing_tasks(
        self, mock_ensure_table_exists
    ):
        """Verify one model failing does not skip others and failed enrichments are queued."""
        del mock_ensure_table_exists
        self.mock_parse_args.return_value = MagicMock(
            data_dir="/tmp", audio_type="flac"
        )
        self.mock_discover_audio_files.return_value = [
            ("song_1.flac", "song_1.info.json")
        ]
        # Genre model fails with non-RuntimeError while lyrics & embedding succeed
        self.mock_get_genre.side_effect = ValueError("Genre model unavailable")
        self.mock_get_lyrics.return_value = (
            ["Rain falls softly"],
            [[{"start": 0.0, "end": 2.0, "text": "Rain falls softly"}]],
        )
        self.mock_get_audio_embedding.return_value = [
            torch.tensor([0.25, 0.75])
        ]
        self.mock_prep_catalog.return_value = (
            {
                "name": "Song 1",
                "duration": 180,
                "release_date": datetime(2024, 1, 1),
                "explicit": False,
                "bpm": 120,
                "key": "C",
                "sampling_rate": 44100,
                "album": "Album 1",
                "artists": ["Artist 1"],
                "object_file": "song_1.flac",
            },
            b"fake-audio",
        )
        artist_id = uuid4()
        album_id = uuid4()
        self.mock_create_artist.return_value = [artist_id]
        self.mock_create_album.return_value = MagicMock(playlist_id=album_id)

        song_id = uuid4()
        created_song = Song(
            song_id=song_id,
            title="Song 1",
            artist_ids=[artist_id],
            meta=SongMetadata(
                duration=180,
                release_date="2024-01-01",
                bpm=120,
                key="C",
                sampling_rate=44100,
                genres=[],
                lyrics={
                    "text": "Rain falls softly",
                    "chunks": [{"time": 0.0, "start": 0.0, "end": 2.0, "text": "Rain falls softly"}],
                },
                object_file="song_1.flac",
            ),
        )
        self.mock_create_song.return_value = created_song
        self.mock_enqueue_missing.return_value = ["get_genre"]

        populate_music_catalog()

        # All 3 models were independently attempted
        self.mock_get_genre.assert_called_once()
        self.mock_get_lyrics.assert_called_once()
        self.mock_get_audio_embedding.assert_called_once()
        # Missing tasks enqueue called with the song's ID, metadata, and embedding list
        self.mock_enqueue_missing.assert_called_once()
        enq_args, enq_kwargs = self.mock_enqueue_missing.call_args
        self.assertEqual(enq_args[0], song_id)
        self.assertEqual(enq_args[1], created_song.meta)
        self.assertEqual(enq_args[2], [0.25, 0.75])
        self.assertFalse(enq_kwargs.get("is_ai_artist", False))

        # Best-effort: queue errors do not abort catalog population
        self.mock_enqueue_missing.side_effect = RuntimeError("queue offline")
        populate_music_catalog()


if __name__ == "__main__":
    unittest.main()
