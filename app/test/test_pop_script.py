"""
-------------------------------------------------------
Test file for populate_music_catalog.py
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from random import choices, randint, uniform
import boto3
import unittest
from unittest.mock import patch, MagicMock
from datetime import datetime
from moto import mock_aws
from app.utils.populate_music_catalog import (
    convert_duration_to_seconds,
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


if __name__ == "__main__":
    unittest.main()
