"""
-------------------------------------------------------
Integrations tests for repository.py — Database repository helpers
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from __future__ import annotations
from datetime import date
import os
from unittest.mock import MagicMock, patch
from uuid import uuid4, UUID
import unittest
import uuid
from app.db.repository import base_db as repo
from app.db.repository import artist_repo
from app.db.repository import playlist_repo
from app.db.repository import song_repo
from app.db.repository import storage as storage_repo
from app.db.repository import user_repo
from app.db import conn as conn_module
from app.db.schema import (
    Artist,
    Playlist,
    Song,
    SongMetadata,
    Embed,
    PlaylistSong,
    LikeType,
    User,
    UserLike,
    UserListens,
)
import random
import docker
import time
import psycopg2

# Constants
TEST_DB = "test_music_catalog"
TEST_PG_USER = "test_user"
TEST_PG_PASS = "test_pass"
TEST_AWS_ACCESS_KEY = "test_access_key"
TEST_AWS_SECRET_KEY = "test_secret_key"
TEST_AWS_REGION = "us-east-1"
CONTAINER_NAME = "music_catalog_test_pg"
_docker_client = None
_pg_container = None
_port_patcher = None
_host_port = None
_PK_COLUMNS = {
    Artist.__tablename__: "person_id",
    Playlist.__tablename__: "playlist_id",
    Song.__tablename__: "song_id",
    Embed.__tablename__: "song_id",
    PlaylistSong.__tablename__: "playlist_id",
    User.__tablename__: "user_id",
    UserLike.__tablename__: "user_id",
    UserListens.__tablename__: "user_id",
}
AUDIO_EMBEDDING_DIM = 128
USER_ID = uuid4()
USER_ROLE = "admin"  # or "user" depending on your test case


def setUpModule():
    """
    -------------------------------------------------------
    Set up the test module by starting a PostgreSQL container and patching the repository to use the test database.
    -------------------------------------------------------
    """
    global _docker_client, _pg_container, _port_patcher, _host_port
    _docker_client = docker.from_env()

    # Clean up any existing test container
    remove_test_container()
    # Start a PostgreSQL container for testing
    _pg_container = _docker_client.containers.run(
        "postgres:15",
        name=CONTAINER_NAME,
        environment={
            "POSTGRES_USER": TEST_PG_USER,
            "POSTGRES_PASSWORD": TEST_PG_PASS,
            "POSTGRES_DB": TEST_DB,
            "AWS_ACCESS_KEY_ID": TEST_AWS_ACCESS_KEY,
            "AWS_SECRET_ACCESS_KEY": TEST_AWS_SECRET_KEY,
            "AWS_DEFAULT_REGION": TEST_AWS_REGION,
        },
        ports={"5432/tcp": None},  # Let Docker assign a random host port
        detach=True,
    )
    _pg_container.reload()  # Refresh container attributes to get the assigned port
    # Get the host port assigned by Docker
    _host_port = _pg_container.attrs["NetworkSettings"]["Ports"]["5432/tcp"][0][
        "HostPort"
    ]
    # Patch the repository to use the test database and host port
    _port_patcher = patch.object(conn_module, "POSTGRES_PORT", _host_port)
    _port_patcher.start()

    os.environ["RELDB_USER"] = TEST_PG_USER
    os.environ["RELDB_PASS"] = TEST_PG_PASS
    os.environ["AWS_ACCESS_KEY_ID"] = TEST_AWS_ACCESS_KEY
    os.environ["AWS_SECRET_ACCESS_KEY"] = TEST_AWS_SECRET_KEY
    os.environ["AWS_DEFAULT_REGION"] = TEST_AWS_REGION

    wait_for_postgres_ready()


def tearDownModule():
    """
    -------------------------------------------------------
    Tear down the test module by stopping the PostgreSQL container and unpatching the port.
    -------------------------------------------------------
    """
    global _port_patcher, _pg_container

    if _port_patcher:
        _port_patcher.stop()
        _port_patcher = None

    if _pg_container:
        _pg_container.stop()
        _pg_container.remove()
        _pg_container = None


def remove_test_container():
    """
    -------------------------------------------------------
    Remove the PostgreSQL test container.
    -------------------------------------------------------
    """
    try:
        container = _docker_client.containers.get(CONTAINER_NAME)
        container.stop()
        container.remove()
    except docker.errors.NotFound:
        pass  # Container does not exist, nothing to remove


def wait_for_postgres_ready(timeout=30):
    """
    -------------------------------------------------------
    Wait for the PostgreSQL container to be ready to accept connections.
    -------------------------------------------------------
    """

    start_time = time.time()
    last_exception = None

    while time.time() - start_time < timeout:
        try:
            conn = psycopg2.connect(
                dbname=TEST_DB,
                user=TEST_PG_USER,
                password=TEST_PG_PASS,
                host="localhost",
                port=_host_port,
            )
            conn.close()
            return  # Connection successful, exit the loop
        except psycopg2.OperationalError as e:
            last_exception = e
            time.sleep(1)  # Wait before retrying
    raise RuntimeError(
        "PostgreSQL container did not become ready in time: {}.".format(last_exception)
    )


class BaseRepositoryTestCase(unittest.TestCase):
    """
    -------------------------------------------------------
    Base test case to handle DB swapping, cache clearing, and object creation helpers.
    -------------------------------------------------------
    """

    def setUp(self):
        """
        -------------------------------------------------------
        Set up the test case by swapping the database to a test database and clearing the cache.
        -------------------------------------------------------
        """
        super().setUp()
        # Swap the database to a test database
        self.patch_db = patch.object(repo, "POST_DB", TEST_DB)
        self.patch_db_playlist = patch.object(playlist_repo, "POST_DB", TEST_DB)
        self.patch_db.start()
        self.patch_db_playlist.start()

        # ensure the test table exists in the test database
        repo.ensure_table_exists(Artist)
        repo.ensure_table_exists(Playlist)
        repo.ensure_table_exists(Song)
        repo.ensure_table_exists(Embed)
        repo.ensure_table_exists(PlaylistSong)
        repo.ensure_table_exists(UserLike)
        repo.ensure_table_exists(User)
        repo.ensure_table_exists(UserListens)
        # Clear the cache
        self.clear_cache()

        # Track rows that need to be cleaned up after the test completes
        self._created_rows = []

    def tearDown(self):
        """
        -------------------------------------------------------
        Tear down the test case by cleaning up any created rows and stopping the database patch.
        -------------------------------------------------------
        """
        # Perform Database cleanup
        self.execute_cleanup()

        # Clear the cache
        self.clear_cache()
        self.patch_db.stop()
        self.patch_db_playlist.stop()

        # Call the superclass tearDown method
        super().tearDown()

    def clear_cache(self):
        """
        -------------------------------------------------------
        Clear the cache by calling the clear_cache function from the repository module.
        -------------------------------------------------------
        """
        playlist_repo.get_playlist.cache_clear()
        playlist_repo.get_songs_in_playlist.cache_clear()
        artist_repo.get_artist.cache_clear()
        artist_repo.get_songs_by_artist.cache_clear()
        song_repo.get_song.cache_clear()
        user_repo.get_user_liked_songs.cache_clear()
        user_repo.get_user_liked_playlists.cache_clear()

    def track_created_row(self, table_name, row):
        """
        -------------------------------------------------------
        Track a created row for cleanup after the test completes.
        -------------------------------------------------------
        Parameters:
           row - the created row to track (SQLAlchemy model instance)
           table_name - the name of the table where the row was created (str)
        """
        self._created_rows.append((table_name, row))

    def execute_cleanup(self):
        """
        -------------------------------------------------------
        Execute cleanup by deleting any created rows from the database.
        -------------------------------------------------------
        """
        if not self._created_rows:
            return
        conn = repo.get_postgres_conn(TEST_DB)
        try:
            with conn.cursor() as cur:
                for table_name, row in self._created_rows:
                    pk_column = _PK_COLUMNS.get(table_name)
                    cur.execute(
                        f"DELETE FROM {table_name} WHERE {pk_column} = %s",
                        (getattr(row, pk_column),),
                    )
            conn.commit()
        finally:
            self._created_rows.clear()
            conn.close()

    def create_artist(self, **overrides) -> Artist:
        """
        -------------------------------------------------------
        Create a new artist in the database and track it for cleanup.
        -------------------------------------------------------
        Parameters:
           overrides - keyword arguments to override default artist attributes (dict)
        Returns:
           Artist - the created artist instance
        """
        artist_dict = {
            "name": "Test Artist",
            "id": uuid4(),
            "username": f"test_artist_{uuid4().hex[:8]}",
            "is_band": random.choice([True, False]),
        }
        artist_dict.update(overrides)
        return Artist(**artist_dict)

    def create_album(self, artists: list[UUID], **overrides) -> Playlist:
        """
        -------------------------------------------------------
        Create a new album in the database and track it for cleanup.
        -------------------------------------------------------
        Parameters:
           artists - a list of artist IDs for the album (list[UUID])
           overrides - keyword arguments to override default playlist attributes (dict)
        Returns:
           Playlist - the created playlist instance
        """
        playlist_dict = {
            "name": "Test Album",
            "id": uuid4(),
            "description": "A test album for unit testing.",
            "user_ids": artists,
            "is_album": True,
            "public": random.choice([True, False]),
        }
        playlist_dict.update(overrides)
        return Playlist(**playlist_dict)

    def create_song(self, artists: list[UUID], **overrides) -> Song:
        """
        -------------------------------------------------------
        Create a new song in the database and track it for cleanup.
        -------------------------------------------------------
        Parameters:
           artists - a list of artist IDs for the song (list[UUID])
           overrides - keyword arguments to override default song attributes (dict)
        Returns:
           Song - the created song instance
        """
        song_metadata = SongMetadata(
            duration=random.randint(120, 300),
            release_date=date.today().strftime("%Y-%m-%d"),
            explicit=random.choice([True, False]),
            bpm=random.randint(60, 180),
            key=random.choice(
                ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
            ),
            sampling_rate=random.choice([44100, 48000, 96000]),
            album=overrides.get("album", None),
            genres=random.sample(
                ["Pop", "Rock", "Hip-Hop", "Jazz", "Classical", "Electronic"],
                k=random.randint(1, 3),
            ),
            object_file=f"{uuid4()}.flac",
        )
        song_dict = {
            "title": "Test Song",
            "id": uuid4(),
            "artist_ids": artists,
            "meta": song_metadata,
        }
        song_dict.update(overrides)
        return Song(**song_dict)


class TestNormalizationHelper(unittest.TestCase):
    """
    -------------------------------------------------------
    Test cases for the normalization helper functions in repository.py
    -------------------------------------------------------
    """

    def test_normalize_uuid_passthrough(self):
        """
        -------------------------------------------------------
        Test that a valid UUID is returned unchanged by the normalize_uuid function.
        -------------------------------------------------------
        """
        # Arrange
        test_uuid = uuid4()
        # Act
        result = repo.normalize_uuid(test_uuid)
        # Assert
        self.assertEqual(result, test_uuid)

    def test_normalize_uuid_string(self):
        """
        -------------------------------------------------------
        Test that a valid UUID string is converted to a UUID object by the normalize_uuid function.
        -------------------------------------------------------
        """
        # Arrange
        test_uuid = uuid4()
        test_uuid_str = str(test_uuid)
        # Act
        result = repo.normalize_uuid(test_uuid_str)
        # Assert
        self.assertEqual(result, test_uuid)

    def test_normalize_uuid_invalid(self):
        """
        -------------------------------------------------------
        Test that an invalid UUID string raises a ValueError in the normalize_uuid function.
        -------------------------------------------------------
        """
        # Arrange
        invalid_uuid_str = "invalid-uuid-string"
        # Act & Assert
        with self.assertRaises(ValueError):
            repo.normalize_uuid(invalid_uuid_str)

    def test_normalize_text_strips_whitespace(self):
        """
        -------------------------------------------------------
        Test that the normalize_text function strips leading and trailing whitespace from a string.
        -------------------------------------------------------
        """
        # Arrange
        test_string = "   Hello, World!   "
        expected_result = "Hello, World!"
        # Act
        result = repo.normalize_text(test_string)
        # Assert
        self.assertEqual(result, expected_result)

    def test_normalize_text_non_string(self):
        """
        -------------------------------------------------------
        Test that the normalize_text function raises a TypeError when given a non-string input.
        -------------------------------------------------------
        """
        # Arrange
        non_string_input = 12345
        # Act
        res = repo.normalize_text(non_string_input)
        # Assert
        self.assertEqual(res, str(non_string_input))

    def test_normalize_uuid_list_empty(self):
        """
        -------------------------------------------------------
        Test that the normalize_uuid_list function returns an empty list when given an empty input list.
        -------------------------------------------------------
        """
        # Arrange
        empty_list = []
        # Act
        result = repo.normalize_uuid_list(empty_list)
        # Assert
        self.assertEqual(result, [])

    def test_normalize_uuid_list_valid(self):
        """
        -------------------------------------------------------
        Test that the normalize_uuid_list function correctly normalizes a list of valid UUID strings.
        -------------------------------------------------------
        """
        # Arrange
        uuid_list = [str(uuid4()) for _ in range(5)]
        expected_result = [UUID(u) for u in uuid_list]
        # Act
        result = repo.normalize_uuid_list(uuid_list)
        # Assert
        self.assertEqual(result, expected_result)


class TestConnectionErrorHandling(unittest.TestCase):
    """
    -------------------------------------------------------
    Test cases for handling connection errors in repository.py
    -------------------------------------------------------
    """

    @patch.object(repo, "get_postgres_conn")
    def test_get_postgres_conn_connection_error(self, mock_get_conn):
        """
        -------------------------------------------------------
        Test that a connection error is raised when get_postgres_conn fails to connect to the database.
        -------------------------------------------------------
        """
        # Arrange
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.__enter__.return_value = mock_cursor
        mock_cursor.execute.side_effect = RuntimeError("boom")
        mock_conn.cursor.return_value = mock_cursor
        mock_get_conn.return_value = mock_conn
        # Act & Assert
        with self.assertRaises(RuntimeError):
            repo.run("SELECT 1")

        mock_conn.rollback.assert_called_once()
        mock_conn.commit.assert_not_called()
        mock_conn.close.assert_called_once()

    @patch.object(repo, "get_postgres_conn")
    def test_get_postgres_conn_success(self, mock_get_conn):
        """
        -------------------------------------------------------
        Test that get_postgres_conn successfully connects to the database and executes a query.
        -------------------------------------------------------
        """
        # Arrange
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.__enter__.return_value = mock_cursor
        mock_cursor.execute.return_value = [(1,)]
        mock_conn.cursor.return_value = mock_cursor
        mock_get_conn.return_value = mock_conn
        # Act
        result = repo.run("SELECT 1")
        # Assert
        mock_conn.commit.assert_called_once()
        mock_conn.close.assert_called_once()


class TestArtistRepository(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for the Artist repository functions in repository.py
    -------------------------------------------------------
    """

    def test_insert_get_artist_id(self):
        """
        -------------------------------------------------------
        Test that a new artist can be inserted into the database and retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        # Act
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)
        retrieved_artist = artist_repo.get_artist(artist_id=inserted_artist.person_id)
        # Assert
        self.assertIsNotNone(retrieved_artist)
        self.assertEqual(retrieved_artist.person_id, inserted_artist.person_id)
        self.assertEqual(retrieved_artist.name, new_artist.name)

    def test_get_artist_username(self):
        """
        -------------------------------------------------------
        Test that a new artist can be retrieved by username successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        # Act
        retrieved_artist = artist_repo.get_artist(username=inserted_artist.username)
        # Assert
        self.assertIsNotNone(retrieved_artist)
        self.assertEqual(retrieved_artist.person_id, inserted_artist.person_id)
        self.assertEqual(retrieved_artist.username, new_artist.username)

    def test_get_artist_not_found(self):
        """
        -------------------------------------------------------
        Test that retrieving a non-existent artist returns None.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_id = uuid4()
        # Act
        retrieved_artist = artist_repo.get_artist(artist_id=non_existent_id)
        # Assert
        self.assertIsNone(retrieved_artist)

    def test_get_artist_requires_id_or_username(self):
        """
        -------------------------------------------------------
        Test that get_artist raises a ValueError when neither artist_id nor username is provided.
        -------------------------------------------------------
        """
        # Act & Assert
        with self.assertRaises(AssertionError):
            artist_repo.get_artist()

    def test_insert_artist_update(self):
        """
        -------------------------------------------------------
        Test that updating an artist with a duplicate username raises an exception.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist(name="Test Artist I")
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)
        # Act
        duplicate_artist = self.create_artist(
            id=uuid4(), username=inserted_artist.username, name="Test Artist II"
        )
        res = artist_repo.insert_artist(duplicate_artist)

        # Assert
        self.assertEqual(res.person_id, inserted_artist.person_id)
        self.assertEqual(res.name, duplicate_artist.name)

    def test_get_artist_index(self):
        """
        -------------------------------------------------------
        Test that the get_artist_index function retrieves a list of artists successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist1 = self.create_artist(name="Artist 1")
        new_artist2 = self.create_artist(name="Artist 2")
        inserted_artist1 = artist_repo.insert_artist(new_artist1)
        inserted_artist2 = artist_repo.insert_artist(new_artist2)
        self.track_created_row(Artist.__tablename__, inserted_artist1)
        self.track_created_row(Artist.__tablename__, inserted_artist2)

        # Act
        retrieved_artists = artist_repo.get_all_artists_index()

        # Assert
        retrieved_ids = [artist["person_id"] for artist in retrieved_artists]
        self.assertIn(inserted_artist1.person_id, retrieved_ids)
        self.assertIn(inserted_artist2.person_id, retrieved_ids)
        self.assertTrue(
            all(
                "person_id" in artist and "name" in artist
                for artist in retrieved_artists
            )
        )


class TestPlaylistRepository(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for the Playlist repository functions in repository.py
    -------------------------------------------------------
    """

    def test_insert_get_playlist(self):
        """
        -------------------------------------------------------
        Test that a new playlist can be inserted into the database and retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_playlist = self.create_album(artists=[inserted_artist.person_id])
        # Act
        inserted_playlist = playlist_repo.insert_album(new_playlist)
        self.track_created_row(Playlist.__tablename__, inserted_playlist)

        retrieved_playlist = playlist_repo.get_playlist(
            playlist_id=inserted_playlist.playlist_id
        )
        # Assert
        self.assertIsNotNone(retrieved_playlist)
        self.assertEqual(retrieved_playlist.playlist_id, inserted_playlist.playlist_id)
        self.assertEqual(retrieved_playlist.name, new_playlist.name)

    def test_get_playlist_not_found(self):
        """
        -------------------------------------------------------
        Test that retrieving a non-existent playlist returns None.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_id = uuid4()
        # Act
        retrieved_playlist = playlist_repo.get_playlist(playlist_id=non_existent_id)
        # Assert
        self.assertIsNone(retrieved_playlist)

    def test_get_playlist_requires_id(self):
        """
        -------------------------------------------------------
        Test that get_playlist raises a ValueError when album_id is not provided.
        -------------------------------------------------------
        """
        # Act & Assert
        with self.assertRaises(AssertionError):
            playlist_repo.get_playlist()

    def test_get_playlist_db(self):
        """
        -------------------------------------------------------
        Test that the get_playlist_db function retrieves a playlist from the database successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_playlist = self.create_album(artists=[inserted_artist.person_id])
        inserted_playlist = playlist_repo.insert_album(new_playlist)
        self.track_created_row(Playlist.__tablename__, inserted_playlist)

        # Act
        retrieved_playlist = playlist_repo.get_playlist_db(
            user_id=USER_ID,
            user_role=USER_ROLE,
            playlist_id=inserted_playlist.playlist_id,
        )

        # Assert
        self.assertIsNotNone(retrieved_playlist)
        self.assertEqual(retrieved_playlist.playlist_id, inserted_playlist.playlist_id)
        self.assertEqual(retrieved_playlist.name, new_playlist.name)

    def test_get_playlist_db_not_found(self):
        """
        -------------------------------------------------------
        Test that retrieving a non-existent playlist from the database returns None.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_id = uuid4()
        # Act
        retrieved_playlist = playlist_repo.get_playlist_db(
            user_id=USER_ID, user_role=USER_ROLE, playlist_id=non_existent_id
        )
        # Assert
        self.assertIsNone(retrieved_playlist)

    def test_get_playlist_db_requires_id(self):
        """
        -------------------------------------------------------
        Test that get_playlist_db raises a ValueError when playlist_id is not provided.
        -------------------------------------------------------
        """
        # Act & Assert
        with self.assertRaises(AssertionError):
            playlist_repo.get_playlist_db(user_id=USER_ID, user_role=USER_ROLE)

    def test_get_all_playlist_index(self):
        """
        -------------------------------------------------------
        Test that the get_all_playlist_index function retrieves a list of playlists successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_playlist1 = self.create_album(
            artists=[inserted_artist.person_id], name="Playlist 1"
        )
        new_playlist2 = self.create_album(
            artists=[inserted_artist.person_id], name="Playlist 2"
        )
        inserted_playlist1 = playlist_repo.insert_album(new_playlist1)
        inserted_playlist2 = playlist_repo.insert_album(new_playlist2)
        self.track_created_row(Playlist.__tablename__, inserted_playlist1)
        self.track_created_row(Playlist.__tablename__, inserted_playlist2)

        # Act
        retrieved_playlists = playlist_repo.get_all_playlists_index(
            user_id=USER_ID, user_role=USER_ROLE
        )

        # Assert
        retrieved_ids = [playlist["playlist_id"] for playlist in retrieved_playlists]
        self.assertIn(inserted_playlist1.playlist_id, retrieved_ids)
        self.assertIn(inserted_playlist2.playlist_id, retrieved_ids)
        self.assertTrue(
            all(
                "playlist_id" in playlist and "name" in playlist
                for playlist in retrieved_playlists
            )
        )


class TestSongRepository(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for the Song repository functions in repository.py
    -------------------------------------------------------
    """

    def test_insert_song(self):
        """
        -------------------------------------------------------
        Test that a new song can be inserted into the database and retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_song = self.create_song(artists=[inserted_artist.person_id])
        # Act
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )
        self.track_created_row(Song.__tablename__, inserted_song)
        self.track_created_row(
            Embed.__tablename__, inserted_song
        )  # Track embedding row for cleanup

        # Assert
        all_embeddings = song_repo.get_all_embeddings()
        song_embedding = next(
            (
                e
                for e in all_embeddings
                if str(e["song_id"]) == str(inserted_song.song_id)
            ),
            None,
        )
        self.assertEqual(inserted_song.title, new_song.title)
        # Assert that the embedding for the inserted song is not None
        self.assertIsNotNone(song_embedding)

    def test_insert_multiple_album_songs(self):
        """
        -------------------------------------------------------
        Test that multiple songs can be inserted into the database and retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_album = self.create_album(artists=[inserted_artist.person_id])
        inserted_album = playlist_repo.insert_album(new_album)
        self.track_created_row(Playlist.__tablename__, inserted_album)

        song_titles = ["Song 1", "Song 2", "Song 3"]
        songs = [
            self.create_song(
                artists=[inserted_artist.person_id],
                title=title,
                album=str(inserted_album.playlist_id),
            )
            for title in song_titles
        ]

        # Act
        inserted_songs = [
            song_repo.insert_song(
                song,
                audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
            )
            for song in songs
        ]
        for song in inserted_songs:
            self.track_created_row(Song.__tablename__, song)
            self.track_created_row(
                Embed.__tablename__, song
            )  # Track embedding row for cleanup

        # Assert
        created = all(song.title in song_titles for song in inserted_songs)
        self.assertTrue(created)

    def test_get_song_not_found(self):
        """
        -------------------------------------------------------
        Test that retrieving a non-existent song returns None.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_id = uuid4()
        # Act
        retrieved_song = song_repo.get_song(song_id=non_existent_id)
        # Assert
        self.assertIsNone(retrieved_song)

    def test_get_song_requires_id(self):
        """
        -------------------------------------------------------
        Test that get_song raises a ValueError when song_id is not provided.
        -------------------------------------------------------
        """
        # Act & Assert
        with self.assertRaises(AssertionError):
            song_repo.get_song()

    def test_songs_in_album(self):
        """
        -------------------------------------------------------
        Test that songs in an album can be retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_album = self.create_album(artists=[inserted_artist.person_id])
        inserted_album = playlist_repo.insert_album(new_album)
        self.track_created_row(Playlist.__tablename__, inserted_album)

        song_titles = ["Song A", "Song B", "Song C"]
        songs = [
            self.create_song(
                artists=[inserted_artist.person_id],
                title=title,
                album=str(inserted_album.playlist_id),
            )
            for title in song_titles
        ]

        inserted_songs = [
            song_repo.insert_song(
                song,
                audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
            )
            for song in songs
        ]
        for song in inserted_songs:
            self.track_created_row(Song.__tablename__, song)
            self.track_created_row(
                Embed.__tablename__, song
            )  # Track embedding row for cleanup

        # Act
        retrieved_songs = playlist_repo.get_songs_in_playlist(
            user_id=USER_ID, user_role=USER_ROLE, playlist_id=inserted_album.playlist_id
        )

        # Assert
        retrieved_titles = [song.title for song in retrieved_songs]
        self.assertCountEqual(retrieved_titles, song_titles)

    def test_get_songs_in_album_not_found(self):
        """
        -------------------------------------------------------
        Test that retrieving songs from a non-existent album returns an empty list.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_album_id = uuid4()
        # Act
        retrieved_songs = playlist_repo.get_songs_in_playlist(
            user_id=USER_ID, user_role=USER_ROLE, playlist_id=non_existent_album_id
        )
        # Assert
        self.assertEqual(retrieved_songs, [])

    def test_get_artist_songs(self):
        """
        -------------------------------------------------------
        Test that songs by an artist can be retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        song_titles = ["Song X", "Song Y", "Song Z"]
        songs = [
            self.create_song(artists=[inserted_artist.person_id], title=title)
            for title in song_titles
        ]

        inserted_songs = [
            song_repo.insert_song(
                song,
                audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
            )
            for song in songs
        ]
        for song in inserted_songs:
            self.track_created_row(Song.__tablename__, song)
            self.track_created_row(
                Embed.__tablename__, song
            )  # Track embedding row for cleanup
        # Act
        retrieved_songs = artist_repo.get_songs_by_artist(
            artist_id=inserted_artist.person_id
        )

        # Assert
        retrieved_titles = [song.title for song in retrieved_songs]
        self.assertCountEqual(retrieved_titles, song_titles)

    def test_get_artist_songs_not_found(self):
        """
        -------------------------------------------------------
        Test that retrieving songs from a non-existent artist returns an empty list.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_artist_id = uuid4()
        # Act
        retrieved_songs = artist_repo.get_songs_by_artist(
            artist_id=non_existent_artist_id
        )
        # Assert
        self.assertEqual(retrieved_songs, [])

    def test_get_all_embeddings(self):
        """
        -------------------------------------------------------
        Test that all embeddings can be retrieved successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        song_titles = ["Song X", "Song Y", "Song Z"]
        songs = [
            self.create_song(artists=[inserted_artist.person_id], title=title)
            for title in song_titles
        ]
        embeddings = [
            [random.random() for _ in range(AUDIO_EMBEDDING_DIM)] for _ in songs
        ]

        inserted_songs = [
            song_repo.insert_song(
                song,
                audio_embedding=embedding,
            )
            for song, embedding in zip(songs, embeddings)
        ]
        for song in inserted_songs:
            self.track_created_row(Song.__tablename__, song)
            self.track_created_row(
                Embed.__tablename__, song
            )  # Track embedding row for cleanup

        # Act
        embeddings = song_repo.get_all_embeddings()

        # Assert
        embedding_song_ids = [str(e["song_id"]) for e in embeddings]
        self.assertTrue(
            all([str(e.song_id) in embedding_song_ids for e in inserted_songs])
        )

    def get_all_songs_index(self):
        """
        -------------------------------------------------------
        Test that the get_all_songs_index function retrieves a list of songs successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        song_titles = ["Song 1", "Song 2", "Song 3"]
        songs = [
            self.create_song(artists=[inserted_artist.person_id], title=title)
            for title in song_titles
        ]

        inserted_songs = [
            song_repo.insert_song(
                song,
                audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
            )
            for song in songs
        ]
        for song in inserted_songs:
            self.track_created_row(Song.__tablename__, song)
            self.track_created_row(
                Embed.__tablename__, song
            )  # Track embedding row for cleanup
        # Act
        retrieved_songs = song_repo.get_all_songs_index()

        # Assert
        retrieved_titles = [song.title for song in retrieved_songs]
        self.assertCountEqual(retrieved_titles, song_titles)
        self.assertTrue(
            all(
                "song_id" in song and "title" in song and "artist_ids" in song
                for song in retrieved_songs
            )
        )


class TestCaching(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for caching behavior in repository.py
    -------------------------------------------------------
    """

    def test_get_artist_cache(self):
        """
        -------------------------------------------------------
        Test that the get_artist function caches results and returns the same instance for repeated calls.
        -------------------------------------------------------
        """
        # Arrange
        self.clear_cache()
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        # Act I
        first_call = artist_repo.get_artist(artist_id=inserted_artist.person_id)
        # Assert I
        cache_info = artist_repo.get_artist.cache_info()
        self.assertEqual(cache_info.hits, 0)
        self.assertEqual(cache_info.misses, 1)

        # Act II
        second_call = artist_repo.get_artist(artist_id=inserted_artist.person_id)
        # Assert II
        cache_info = artist_repo.get_artist.cache_info()
        self.assertEqual(cache_info.hits, 1)
        self.assertEqual(cache_info.misses, 1)

        self.assertIs(first_call, second_call)

    def test_get_playlist_cache(self):
        """
        -------------------------------------------------------
        Test that the get_playlist function caches results and returns the same instance for repeated calls.
        -------------------------------------------------------
        """
        # Arrange
        self.clear_cache()
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_album = self.create_album(artists=[inserted_artist.person_id])
        inserted_album = playlist_repo.insert_album(new_album)
        self.track_created_row(Playlist.__tablename__, inserted_album)

        # Act I
        first_call = playlist_repo.get_playlist(playlist_id=inserted_album.playlist_id)
        # Assert I
        cache_info = playlist_repo.get_playlist.cache_info()
        self.assertEqual(cache_info.hits, 0)
        self.assertEqual(cache_info.misses, 1)

        # Act II
        second_call = playlist_repo.get_playlist(playlist_id=inserted_album.playlist_id)
        # Assert II
        cache_info = playlist_repo.get_playlist.cache_info()
        self.assertEqual(cache_info.hits, 1)
        self.assertEqual(cache_info.misses, 1)

        self.assertIs(first_call, second_call)

    def test_get_artist_cache_invalidated_on_insert(self):
        """
        -------------------------------------------------------
        Test that the get_artist cache is invalidated when artist is updated.
        -------------------------------------------------------
        """
        # Arrange
        self.clear_cache()
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        # Act
        first_call = artist_repo.get_artist(artist_id=inserted_artist.person_id)

        # Update a new artist to invalidate the cache
        another_artist = self.create_artist(
            username=new_artist.username, name="Another Artist"
        )
        update_artist = artist_repo.insert_artist(another_artist)

        second_call = artist_repo.get_artist(artist_id=inserted_artist.person_id)

        # Assert
        self.assertEqual(first_call.person_id, inserted_artist.person_id)
        self.assertEqual(second_call.person_id, inserted_artist.person_id)

        cache_info = artist_repo.get_artist.cache_info()
        self.assertEqual(cache_info.hits, 0)  # Cache should be invalidated
        self.assertEqual(cache_info.misses, 1)

    def test_get_playlist_cache_invalidated_on_insert(self):
        """
        -------------------------------------------------------
        Test that the get_playlist cache is invalidated when album is updated.
        -------------------------------------------------------
        """
        # Arrange
        self.clear_cache()
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_album = self.create_album(artists=[inserted_artist.person_id])
        inserted_album = playlist_repo.insert_album(new_album)
        self.track_created_row(Playlist.__tablename__, inserted_album)

        # Act
        first_call = playlist_repo.get_playlist(playlist_id=inserted_album.playlist_id)

        # Update a new album to invalidate the cache
        another_album = self.create_album(
            artists=[inserted_artist.person_id], name="Another Album"
        )
        update_album = playlist_repo.insert_album(another_album)

        second_call = playlist_repo.get_playlist(playlist_id=inserted_album.playlist_id)

        # Assert
        self.assertEqual(first_call.playlist_id, inserted_album.playlist_id)
        self.assertEqual(second_call.playlist_id, inserted_album.playlist_id)

        cache_info = playlist_repo.get_playlist.cache_info()
        self.assertEqual(cache_info.hits, 0)  # Cache should be invalidated
        self.assertEqual(cache_info.misses, 1)


class TestS3Interactions(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for S3 interactions in repository.py
    -------------------------------------------------------
    """

    @patch("app.db.repository.storage.get_s3_client")
    def test_get_object_success(self, mock_get_s3):
        """
        -------------------------------------------------------
        Test that the get_object function successfully retrieves an object from S3.
        -------------------------------------------------------
        """
        # Arrange
        mock_s3 = MagicMock()
        mock_body = MagicMock()
        mock_body.read.return_value = b"fake audio data stream"
        mock_s3.get_object.return_value = {"Body": mock_body}
        mock_get_s3.return_value = mock_s3

        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_song = self.create_song(artists=[inserted_artist.person_id])
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )
        self.track_created_row(Song.__tablename__, inserted_song)
        self.track_created_row(Embed.__tablename__, inserted_song)

        # Act
        result = storage_repo.get_song_audio_file(
            user_role=USER_ROLE, song_id=inserted_song.song_id
        )

        # Assert
        self.assertEqual(result, b"fake audio data stream")
        mock_s3.get_object.assert_called_once_with(
            Bucket=storage_repo.S3_BUCKET_NAME, Key=new_song.meta.object_file
        )

    def test_get_object_song_not_found(self):
        """
        -------------------------------------------------------
        Test that the get_object function returns None when the song is not found in the database.
        -------------------------------------------------------
        """
        # Arrange
        non_existent_song_id = uuid4()

        # Act
        result = storage_repo.get_song_audio_file(
            user_role=USER_ROLE, song_id=non_existent_song_id
        )

        # Assert
        self.assertIsNone(result)

    @patch("app.db.repository.storage.get_s3_client")
    def test_get_object_audio_file_error(self, mock_get_s3):
        """
        -------------------------------------------------------
        Test that the get_object function handles errors when fetching the audio file from S3.
        -------------------------------------------------------
        """
        # Arrange
        mock_s3 = MagicMock()
        mock_get_s3.return_value = mock_s3
        error_response = {"Error": {"Code": "AccessDenied"}}
        mock_s3.get_object.side_effect = storage_repo.ClientError(
            error_response=error_response, operation_name="GetObject"
        )

        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_song = self.create_song(artists=[inserted_artist.person_id])
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )

        # Act & Assert
        with self.assertRaises(storage_repo.ClientError):
            storage_repo.get_song_audio_file(
                user_role=USER_ROLE, song_id=inserted_song.song_id
            )


class TestPlaylistSongOperations(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for playlist-song operations in repository.py
    -------------------------------------------------------
    """

    def setUp(self):
        """
        -------------------------------------------------------
        Set up the test case by creating a new artist and a new playlist.
        -------------------------------------------------------
        """
        super().setUp()
        self.new_artist = self.create_artist()
        self.inserted_artist = artist_repo.insert_artist(self.new_artist)
        self.track_created_row(Artist.__tablename__, self.inserted_artist)

        playlist = Playlist(
            playlist_id=uuid4(),
            name="Test Playlist",
            description="A test playlist for unit testing.",
            user_ids=[self.inserted_artist.person_id],
            is_album=False,
            public=True,
        )
        self.playlist = playlist_repo.create_playlist(playlist)
        self.track_created_row(Playlist.__tablename__, self.playlist)

    def _create_and_insert_song(self, title="Test Song"):
        """
        -------------------------------------------------------
        Helper method to create and insert a new song into the database.
        -------------------------------------------------------
        """
        new_song = self.create_song(
            artists=[self.inserted_artist.person_id], title=title
        )
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )
        self.track_created_row(Song.__tablename__, inserted_song)
        self.track_created_row(
            Embed.__tablename__, inserted_song
        )  # Track embedding row for cleanup
        return inserted_song

    def test_create_and_delete_playlist(self):
        """
        -------------------------------------------------------
        Test that a new playlist can be created and deleted successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_playlist = Playlist(
            playlist_id=uuid4(),
            name="Temporary Playlist",
            description="A temporary playlist for testing.",
            user_ids=[self.inserted_artist.person_id],
            is_album=False,
            public=True,
        )
        created_playlist = playlist_repo.create_playlist(new_playlist)
        self.track_created_row(Playlist.__tablename__, created_playlist)

        # Act deletion
        result = playlist_repo.delete_playlist(playlist_id=created_playlist.playlist_id)

        # Assert deletion
        self.assertTrue(result)
        deleted_playlist = playlist_repo.get_playlist_db(
            user_id=self.inserted_artist.person_id,
            user_role=USER_ROLE,
            playlist_id=created_playlist.playlist_id,
        )
        self.assertIsNotNone(deleted_playlist)

    def test_add_song_to_playlist(self):
        """
        -------------------------------------------------------
        Test that a song can be added to a playlist successfully.
        -------------------------------------------------------
        """
        # Arrange
        song1 = self._create_and_insert_song(title="Song A")
        song2 = self._create_and_insert_song(title="Song B")

        # Act
        add1 = playlist_repo.add_song_to_playlist(
            playlist_id=self.playlist.playlist_id,
            song_id=song1.song_id,
            position=None,  # Let the system determine the position
        )
        add2 = playlist_repo.add_song_to_playlist(
            playlist_id=self.playlist.playlist_id,
            song_id=song2.song_id,
            position=None,  # Let the system determine the position
        )

        # Assert
        self.assertTrue(add1)
        self.assertTrue(add2)

        playlist_songs = playlist_repo._get_playlist_song_positions(
            playlist_id=self.playlist.playlist_id
        )
        self.assertEqual(len(playlist_songs), 2)
        # Assert that the songs are in the correct order
        self.assertEqual(playlist_songs[0]["song_id"], song1.song_id)
        self.assertEqual(playlist_songs[1]["song_id"], song2.song_id)

    def test_remove_song_from_playlist(self):
        """
        -------------------------------------------------------
        Test that a song can be removed from a playlist successfully.
        -------------------------------------------------------
        """
        # Arrange
        song = self._create_and_insert_song(title="Song to Remove")
        playlist_repo.add_song_to_playlist(
            playlist_id=self.playlist.playlist_id, song_id=song.song_id, position=None
        )

        # Act
        remove_result = playlist_repo.remove_song_from_playlist(
            playlist_id=self.playlist.playlist_id, song_id=song.song_id
        )

        # Assert
        self.assertTrue(remove_result)
        playlist_songs = playlist_repo._get_playlist_song_positions(
            playlist_id=self.playlist.playlist_id
        )
        self.assertNotIn(song.song_id, [s["song_id"] for s in playlist_songs])

    def test_move_song_in_playlist(self):
        """
        -------------------------------------------------------
        Test that a song can be moved within a playlist successfully.
        -------------------------------------------------------
        """
        # Arrange
        song1 = self._create_and_insert_song(title="Song 1")
        song2 = self._create_and_insert_song(title="Song 2")
        song3 = self._create_and_insert_song(title="Song 3")

        playlist_repo.add_song_to_playlist(
            playlist_id=self.playlist.playlist_id, song_id=song1.song_id, position=None
        )
        playlist_repo.add_song_to_playlist(
            playlist_id=self.playlist.playlist_id, song_id=song2.song_id, position=None
        )
        playlist_repo.add_song_to_playlist(
            playlist_id=self.playlist.playlist_id, song_id=song3.song_id, position=None
        )

        # Act: Move song3 to the first position
        move_result = playlist_repo.reorder_song_in_playlist(
            user_id=USER_ID,
            user_role=USER_ROLE,
            playlist_id=self.playlist.playlist_id,
            song_id=song3.song_id,
            before_song_id=song1.song_id,
            after_song_id=song2.song_id,
        )

        # Assert
        self.assertIsNotNone(move_result)
        playlist_songs = playlist_repo._get_playlist_song_positions(
            playlist_id=self.playlist.playlist_id
        )
        # Expected order: Song 1, Song 3, Song 2
        self.assertEqual(playlist_songs[0]["song_id"], song1.song_id)
        self.assertEqual(playlist_songs[1]["song_id"], song3.song_id)
        self.assertEqual(playlist_songs[2]["song_id"], song2.song_id)

    def test_playlist_rebalance(self):
        """
        -------------------------------------------------------
        Test that the playlist can be rebalanced successfully.
        -------------------------------------------------------
        """
        # Arrange
        songs = [self._create_and_insert_song(title=f"Song {i}") for i in range(5)]
        for song in songs:
            playlist_repo.add_song_to_playlist(
                playlist_id=self.playlist.playlist_id,
                song_id=song.song_id,
                position=None,
            )
        move_result = playlist_repo.reorder_song_in_playlist(
            user_id=USER_ID,
            user_role=USER_ROLE,
            playlist_id=self.playlist.playlist_id,
            song_id=songs[3].song_id,
            after_song_id=songs[1].song_id,
            before_song_id=songs[0].song_id,
        )
        initial_positions = playlist_repo._get_playlist_song_positions(
            playlist_id=self.playlist.playlist_id
        )

        # Act
        rebalance_result = playlist_repo.playlist_rebalance(
            playlist_id=self.playlist.playlist_id
        )

        # Assert
        self.assertTrue(rebalance_result)
        playlist_songs = playlist_repo._get_playlist_song_positions(
            playlist_id=self.playlist.playlist_id
        )
        for i, s in enumerate(songs):
            self.assertEqual(
                playlist_songs[i]["song_id"], initial_positions[i]["song_id"]
            )

        self.assertNotIn(move_result, [s["position"] for s in playlist_songs])

    @patch("app.db.repository.playlist_repo.position_between")
    def test_reorder_triggers_rebalance(self, mock_position_between):
        """
        -------------------------------------------------------
        Test that reordering a song triggers a rebalance when necessary.
        -------------------------------------------------------
        """
        # Arrange
        song1 = self._create_and_insert_song("Song A")
        song2 = self._create_and_insert_song("Song B")

        playlist_repo.add_song_to_playlist(self.playlist.playlist_id, song1.song_id)
        playlist_repo.add_song_to_playlist(self.playlist.playlist_id, song2.song_id)

        new_position = "a0b1c2"
        mock_position_between.side_effect = [
            playlist_repo.InsertionError("No space"),
            new_position,
        ]

        # Act
        with patch(
            "app.db.repository.playlist_repo.playlist_rebalance"
        ) as mock_rebalance:
            mock_rebalance.return_value = True
            result = playlist_repo.reorder_song_in_playlist(
                user_id=USER_ID,
                user_role=USER_ROLE,
                playlist_id=self.playlist.playlist_id,
                song_id=song2.song_id,
                before_song_id=song1.song_id,
            )

        # Assert
        mock_rebalance.assert_called_once_with(self.playlist.playlist_id)
        self.assertEqual(result, new_position)
        self.assertEqual(mock_position_between.call_count, 2)


class TestUserRepository(BaseRepositoryTestCase):
    """
    -------------------------------------------------------
    Test cases for user repository functions in repository.py
    -------------------------------------------------------
    """

    def test_toggle_user_like_add_and_remove(self):
        """
        -------------------------------------------------------
        Test that a user can like and unlike a song successfully.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_song = self.create_song(artists=[inserted_artist.person_id])
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )
        self.track_created_row(Song.__tablename__, inserted_song)
        self.track_created_row(
            Embed.__tablename__, inserted_song
        )  # Track embedding row for cleanup
        current_user_id = "user_test_123"
        user_like = UserLike(
            user_id= current_user_id,
            target_id=inserted_song.song_id,
            target_type=LikeType.SONG,
        )

        # Act: Like the song
        user_repo.toggle_user_like(
            user_id=current_user_id,
            target_id=user_like.target_id,
            target_type=user_like.target_type,
            should_add=True,
        )
        self.track_created_row(UserLike.__tablename__, user_like)

        # Assert: Check if the like was added
        liked_songs = user_repo.get_user_liked_songs(user_id=user_like.user_id)
        self.assertIn(inserted_song.song_id, liked_songs)

        # Act: Unlike the song
        user_repo.toggle_user_like(
            user_id=current_user_id,
            target_id=user_like.target_id,
            target_type=user_like.target_type,
            should_add=False,
        )

        # Assert: Check if the like was removed
        liked_songs_after_unlike = user_repo.get_user_liked_songs(user_id=user_like.user_id)
        self.assertNotIn(inserted_song.song_id, liked_songs_after_unlike)

    def test_get_liked_items_empty(self):
        """
        -------------------------------------------------------
        Test that retrieving liked items for a user with no likes returns an empty list.
        -------------------------------------------------------
        """
        # Act
        liked_items = user_repo.get_user_liked_songs(user_id=str(uuid.uuid4()))
        liked_playlists = user_repo.get_user_liked_playlists(user_id=str(uuid.uuid4()))

        # Assert
        self.assertEqual(liked_items, [])
        self.assertEqual(liked_playlists, [])

    def test_get_liked_items_after_like(self):
        """
        -------------------------------------------------------
        Test that retrieving liked items after liking a song returns the correct list.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_song = self.create_song(artists=[inserted_artist.person_id])
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )

        new_album = self.create_album(artists=[inserted_artist.person_id])
        inserted_album = playlist_repo.insert_album(new_album)
        self.track_created_row(Playlist.__tablename__, inserted_album)
        self.track_created_row(Song.__tablename__, inserted_song)
        self.track_created_row(
            Embed.__tablename__, inserted_song
        )  # Track embedding row for cleanup

        user_like = UserLike(
            user_id=str(uuid.uuid4()),
            target_id=inserted_song.song_id,
            target_type=LikeType.SONG,
        )
        user_like_playlist = UserLike(
            user_id=user_like.user_id,
            target_id=inserted_album.playlist_id,
            target_type=LikeType.PLAYLIST,
        )

        # Act
        user_repo.toggle_user_like(
            user_id=user_like.user_id,
            target_id=user_like.target_id,
            target_type=user_like.target_type,
            should_add=True,
        )
        self.track_created_row(UserLike.__tablename__, user_like)
        liked_songs = user_repo.get_user_liked_songs(user_id=user_like.user_id)
        user_repo.toggle_user_like(
            user_id=user_like_playlist.user_id,
            target_id=user_like_playlist.target_id,
            target_type=user_like_playlist.target_type,
            should_add=True,
        )
        self.track_created_row(UserLike.__tablename__, user_like_playlist)
        liked_playlists = user_repo.get_user_liked_playlists(user_id=user_like_playlist.user_id)

        # Assert
        self.assertEqual(len(liked_songs), 1)
        self.assertIn(inserted_song.song_id, liked_songs)
        self.assertEqual(len(liked_playlists), 1)
        self.assertIn(inserted_album.playlist_id, liked_playlists)

    def test_track_user_listen_and_recent_listens(self):
        """
        -------------------------------------------------------
        Test that tracking a user listen updates the recent listens correctly.
        -------------------------------------------------------
        """
        # Arrange
        new_artist = self.create_artist()
        inserted_artist = artist_repo.insert_artist(new_artist)
        self.track_created_row(Artist.__tablename__, inserted_artist)

        new_song = self.create_song(artists=[inserted_artist.person_id])
        inserted_song = song_repo.insert_song(
            new_song,
            audio_embedding=[random.random() for _ in range(AUDIO_EMBEDDING_DIM)],
        )
        self.track_created_row(Song.__tablename__, inserted_song)
        self.track_created_row(
            Embed.__tablename__, inserted_song
        )  # Track embedding row for cleanup
        current_user_id = str(uuid.uuid4())

        # Act: Track the listen
        user_repo.track_user_listen(
            user_id=current_user_id,
            user_name="test_user",
            user_full_name="Test User",
            target_id=inserted_song.song_id,
            target_type=LikeType.SONG,
        )
        self.track_created_row(
            UserListens.__tablename__,
            UserListens(
                user_id=current_user_id,
                target_id=inserted_song.song_id,
                target_type=LikeType.SONG,
            ),
        )
        user = user_repo.get_user(user_id=current_user_id)
        self.track_created_row(User.__tablename__, user)

        # Assert: Check if the recent listens were updated
        recent_listens = user_repo.get_user_recent_listens(user_id=current_user_id)

        self.assertIn(str(inserted_song.song_id), recent_listens)


if __name__ == "__main__":
    unittest.main()
