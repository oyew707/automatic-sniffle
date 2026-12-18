/**
 * -------------------------------------------------------
 * Tests for api.tsx
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { expect, jest, test, describe, beforeEach } from '@jest/globals';
import {
    getSongIndex,
    getSongMetadata,
    streamUrl,
    getRecommendations,
    getPlaylistSongs,
    getPlaylistIndex,
    getPlaylist,
    getArtistIndex,
    getArtist,
    getArtistSongs,
    createPlaylist,
    updatePlaylist,
    deletePlaylist,
    addSongToPlaylist,
    removeSongFromPlaylist,
    moveSongInPlaylist,
    getLyrics,
    generateSong,
    getGeneratedFeed,
    getAdminMe,
    getAdminSongs,
    uploadAdminSong,
    uploadAdminSongsBatch,
    updateAdminSong,
    deleteAdminSong,
    requeueAdminSong,
    scanMissingEnrichments,
} from '../src/api';
import { isAiGeneratedSong } from '../src/types';

// Constants
let mockFetch: jest.MockedFunction<typeof fetch>;
const MOCK_AUTH_TOKEN = 'mocked-auth-token';

/**
 * -------------------------------------------------------
 * Set up a mock fetch function before each test.
 * -------------------------------------------------------
 */
beforeEach(() => {
    mockFetch = jest.fn() as jest.MockedFunction<typeof fetch>;
    global.fetch = mockFetch as unknown as typeof fetch;
})


/**
 * -------------------------------------------------------
 * Mock a fetch response for testing purposes.
 * -------------------------------------------------------
 * @param paramName - [parameter description and constraints]
 * @returns http.Response - A mocked fetch response object.
 * -------------------------------------------------------
 */
function mockResponse(body: unknown, ok: boolean, status: number, statusText: string) {
    return {
        ok,
        status,
        statusText,
        json: () => Promise.resolve(body),
    } as Response;
}


/**
 * -------------------------------------------------------
 * Song Index Test
 * -------------------------------------------------------
 */
describe('getSongIndex', () => {
    test('returns the list of songs on a successful request', async () => {
        // Arrange
        const mockData = [{ id: 'song-1', title: 'Test Song' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getSongIndex();

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/songs'), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getSongIndex();

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/songs failed: 400 Bad Request');
    });
    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getSongIndex();

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/songs failed: 500 Internal Server Error');
    });
});

/**
 * -------------------------------------------------------
 * Song Metadata Test
 * -------------------------------------------------------
 */
describe('getSongMetadata', () => {
    const songId = 'song-1';
    test('returns metadata for the given song on success', async () => {
        // Arrange
        const metadata = { duration: 180, genre: 'Pop', releaseDate: '2023-01-01' };
        const mockData = { id: songId, title: 'Test Song', artist: 'Test Artist', duration: 180, meta: metadata };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getSongMetadata(songId);

        // Assert
        expect(result).toEqual(metadata);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/song/${songId}/metadata`), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getSongMetadata(songId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/song/${songId}/metadata failed: 400 Bad Request`
        );
    });
    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getSongMetadata(songId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/song/${songId}/metadata failed: 500 Internal Server Error`
        );
    });
});

/**
 * -------------------------------------------------------
 * Stream URL Test
 * -------------------------------------------------------
 */
describe('streamUrl', () => {
    test('returns the correct streaming URL for a given song ID', () => {
        const songId = 'song-1';
        expect(streamUrl(songId)).toBe(`/api/stream/${songId}`);
    });

    test('appends encoded token query param when authToken is provided', () => {
        const songId = 'song-1';
        expect(streamUrl(songId, 'tok+1/2=3')).toBe(`/api/stream/${songId}?token=tok%2B1%2F2%3D3`);
    });

    test('omits token query param when authToken is null or empty', () => {
        expect(streamUrl('song-1', null)).toBe('/api/stream/song-1');
        expect(streamUrl('song-1', '')).toBe('/api/stream/song-1');
    });
});

/*
 * -------------------------------------------------------
 * Recommendations Test
 * -------------------------------------------------------
 */
describe('getRecommendations', () => {
    const songIDs = ['song-1', 'song-2'];
    const numRecommendations = 1;

    test('returns recommendations on a successful request', async () => {
        // Arrange
        const mockData = [{ id: 'song-3', title: 'Recommended Song' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getRecommendations(songIDs, numRecommendations, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/recommendations'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify({ song_ids: songIDs, num_recommendations: numRecommendations }),
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getRecommendations(songIDs, numRecommendations, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/recommendations failed: 400 Bad Request');
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getRecommendations(songIDs, numRecommendations, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/recommendations failed: 500 Internal Server Error');
    });
});

/*
* -------------------------------------------------------
* Playlist Songs Test
* -------------------------------------------------------
*/
describe('getPlaylistSongs', () => {
    const playlistId = 'playlist-7';

    test('returns the songs in the playlist on success', async () => {
        // Arrange
        const mockData = [{ id: 'song-1', title: 'Test Song' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getPlaylistSongs(playlistId);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}`), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getPlaylistSongs(playlistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/playlist/${playlistId} failed: 400 Bad Request`
        );
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getPlaylistSongs(playlistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/playlist/${playlistId} failed: 500 Internal Server Error`
        );
    });
});

/*
* -------------------------------------------------------
* Playlist Index Test
* -------------------------------------------------------
*/
describe('getPlaylistIndex', () => {
    test('returns the list of playlists on success', async () => {
        // Arrange
        const mockData = [{ id: 'playlist-1', name: 'Test Playlist' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getPlaylistIndex();

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/playlists'), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getPlaylistIndex();

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/playlists failed: 400 Bad Request');
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getPlaylistIndex();

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/playlists failed: 500 Internal Server Error');
    });
});

/*
* -------------------------------------------------------
* Playlist Metadata Test
* -------------------------------------------------------
*/
describe('getPlaylist', () => {
    const playlistId = 'playlist-7';

    test('returns playlist metadata on success', async () => {
        // Arrange
        const mockData = { id: playlistId, name: 'Test Playlist', songs: [] };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getPlaylist(playlistId);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}/metadata`), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getPlaylist(playlistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/playlist/${playlistId}/metadata failed: 400 Bad Request`
        );
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getPlaylist(playlistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/playlist/${playlistId}/metadata failed: 500 Internal Server Error`
        );
    });
});

/*
* -------------------------------------------------------
* Artist Index Test
* -------------------------------------------------------
*/
describe('getArtistIndex', () => {
    test('returns the list of artists on success', async () => {
        // Arrange
        const mockData = [{ id: 'artist-1', name: 'Test Artist' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getArtistIndex();

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/artists'), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getArtistIndex();

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/artists failed: 400 Bad Request');
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getArtistIndex();

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/artists failed: 500 Internal Server Error');
    });
});

/*
* -------------------------------------------------------
* Artist Metadata Test
* -------------------------------------------------------
*/
describe('getArtist', () => {
    const artistId = 'artist-3';

    test('returns artist metadata on success', async () => {
        // Arrange
        const mockData = { id: artistId, name: 'Test Artist', bio: 'A test bio' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getArtist(artistId);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/artist/${artistId}/metadata`), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getArtist(artistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/artist/${artistId}/metadata failed: 400 Bad Request`
        );
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getArtist(artistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/artist/${artistId}/metadata failed: 500 Internal Server Error`
        );
    });
});

/*
* -------------------------------------------------------
* Artist Songs Test
* -------------------------------------------------------
*/
describe('getArtistSongs', () => {
    const artistId = 'artist-3';

    test('returns the songs for the given artist on success', async () => {
        // Arrange
        const mockData = [{ id: 'song-1', title: 'Test Song' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getArtistSongs(artistId);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/artist/${artistId}`), expect.anything());
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getArtistSongs(artistId);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/artist/${artistId} failed: 400 Bad Request`);
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getArtistSongs(artistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/artist/${artistId} failed: 500 Internal Server Error`
        );
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getArtistSongs(artistId);

        // Assert
        await expect(promise).rejects.toThrow(
            `Request to /api/artist/${artistId} failed: 500 Internal Server Error`
        );
    })
});

/*
* -------------------------------------------------------
* Playlist Mutation Tests
* -------------------------------------------------------
*/
describe('Playlist Mutations', () => {
    const playlistId = 'playlist-7';
    const songId = 'song-1';
    test('creates a playlist on success', async () => {
        // Arrange
        const payload = { playlist_name: 'New Playlist', description: 'A new one', public: true };
        const mockData = { id: 'new-p', ...payload };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 201, 'Created'));

        // Act
        const result = await createPlaylist(payload, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/playlist'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify(payload),
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        const payload = { playlist_name: 'New Playlist', description: 'A new one', public: true };
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = createPlaylist(payload, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow('Request to /api/playlist failed: 400 Bad Request');
    });
    test('updates playlist metadata on success', async () => {
        // Arrange
        const payload = { name: 'Updated Name' };
        const mockData = { id: playlistId, ...payload };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await updatePlaylist(playlistId, payload, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}`), {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify(payload),
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = updatePlaylist(playlistId, { name: 'Fail' }, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/playlist/${playlistId} failed: 400 Bad Request`);
    });
    test('deletes a playlist on success', async () => {
        // Arrange
        const mockData = { message: 'Deleted' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await deletePlaylist(playlistId, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}`), {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = deletePlaylist(playlistId, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/playlist/${playlistId} failed: 400 Bad Request`);
    });

    test('adds a song to a playlist on success', async () => {
        // Arrange
        const payload = { song_id: songId };
        const mockData = { message: 'Added' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 201, 'Created'));

        // Act
        const result = await addSongToPlaylist(playlistId, payload, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}/songs`), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify(payload),
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange

        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = addSongToPlaylist(playlistId, { song_id: songId }, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/playlist/${playlistId}/songs failed: 400 Bad Request`);
    });

    test('removes a song from a playlist on success', async () => {
        // Arrange
        const mockData = { message: 'Removed' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await removeSongFromPlaylist(playlistId, songId, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}/songs/${songId}`), {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = removeSongFromPlaylist(playlistId, songId, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/playlist/${playlistId}/songs/${songId} failed: 400 Bad Request`);
    });
    test('reorders a song within a playlist on success', async () => {
        // Arrange
        const payload = { song_id: 's-1', before_song_id: 's-2', after_song_id: 's-3' };
        const mockData = { message: 'Moved' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await moveSongInPlaylist(playlistId, payload, MOCK_AUTH_TOKEN);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}/songs/position`), {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify(payload),
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = moveSongInPlaylist(playlistId, { song_id: songId, before_song_id: 's-2', after_song_id: 's-3' }, MOCK_AUTH_TOKEN);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/playlist/${playlistId}/songs/position failed: 400 Bad Request`);
    });
})

describe('getLyrics', () => {
    const songId = 'song-1';
    const mockLyrics = [
        { text: 'Line 1', start: 0, end: 2 },
        { text: 'Line 2', start: 2, end: 4 },
    ];

    test('returns lyrics for a given song on success', async () => {
        // Arrange
        const mockMetadata = {
            lyrics: { timestamped: mockLyrics },
            genre: 'Pop',
            releaseDate: '2023-01-01',
        };
        const mockSong = {
            id: songId,
            title: 'Test Song',
            meta: mockMetadata,
            artist_names: ['Test Artist'],
            artist_ids: ['artist-1'],
        };
        mockFetch.mockResolvedValueOnce(mockResponse(mockSong, true, 200, 'OK'));

        // Act
        const result = await getLyrics(songId);

        // Assert
        expect(result).toEqual(mockLyrics);
        // Verify that getSongMetadata was called (which means fetch was called with correct URL)
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/song/${songId}/metadata`), expect.anything());
    });

    test('returns empty array if lyrics are missing', async () => {
        // Arrange
        const mockMetadata = {
            id: songId,
            title: 'Test Song',
            // lyrics is undefined
        };
        mockFetch.mockResolvedValueOnce(mockResponse(mockMetadata, true, 200, 'OK'));

        // Act
        const result = await getLyrics(songId);

        // Assert
        expect(result).toEqual([]);
    });

    test('rejects when the metadata request fails', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 404, 'Not Found'));

        // Act
        const promise = getLyrics(songId);

        // Assert
        await expect(promise).rejects.toThrow(`Request to /api/song/${songId}/metadata failed: 404 Not Found`);
    });
});

describe('isAiGeneratedSong', () => {
    test('detects AI songs via ai_generated flag, Sniffle AI artist name, or generated_for_user_id', () => {
        expect(isAiGeneratedSong({ ai_generated: true })).toBe(true);
        expect(isAiGeneratedSong({ artist_names: ['Sniffle AI'] })).toBe(true);
        expect(isAiGeneratedSong({ meta: { generated_for_user_id: 'user_123' } })).toBe(true);
        expect(isAiGeneratedSong({ title: 'Normal Track', artist_names: ['Daft Punk'] })).toBe(false);
        expect(isAiGeneratedSong(null)).toBe(false);
    });
});

describe('Phase 1 AI Generation & Admin APIs', () => {
    test('generateSong posts mood and optional duration_seconds', async () => {
        const mockData = { job_id: 'job-1', status: 'pending', mood: 'rainy lo-fi', duration_seconds: 45 };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 202, 'Accepted'));

        const res = await generateSong({ mood: 'rainy lo-fi', duration_seconds: 45 }, MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/songs/generate'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify({ mood: 'rainy lo-fi', duration_seconds: 45 }),
        });
    });

    test('getGeneratedFeed fetches GET /api/songs/generated with bearer token', async () => {
        const mockData = { songs: [], jobs: [] };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await getGeneratedFeed(MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/songs/generated'), {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
        });
    });

    test('getAdminMe fetches GET /api/admin/me', async () => {
        const mockData = { is_admin: true, user_id: 'u-1' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await getAdminMe(MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/me'), {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
        });
    });

    test('getAdminSongs fetches GET /api/admin/songs', async () => {
        const mockData = [{ song_id: 's-1', title: 'Track 1' }];
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await getAdminSongs(MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs'), {
            method: 'GET',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
        });
    });

    test('uploadAdminSong posts FormData without manual Content-Type header', async () => {
        const mockData = { song: { song_id: 's-new', title: 'Uploaded' }, enqueued_tasks: ['get_embedding'] };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 201, 'Created'));
        const formData = new FormData();
        formData.append('title', 'Uploaded');

        const res = await uploadAdminSong(formData, MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs'), {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: formData,
        });
    });

    test('uploadAdminSongsBatch posts FormData to /api/admin/songs/batch', async () => {
        const mockData = { succeeded: [], failed: [] };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));
        const formData = new FormData();

        const res = await uploadAdminSongsBatch(formData, MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs/batch'), {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: formData,
        });
    });

    test('updateAdminSong sends PATCH to /api/admin/songs/:id', async () => {
        const payload = { title: 'Renamed', genres: ['Lo-Fi'] };
        const mockData = { song_id: 's-1', title: 'Renamed' };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await updateAdminSong('s-1', payload, MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs/s-1'), {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify(payload),
        });
    });

    test('deleteAdminSong sends DELETE to /api/admin/songs/:id', async () => {
        const mockData = { deleted: true, song_id: 's-1', deleted_s3_keys: ['songs/s-1.flac'] };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await deleteAdminSong('s-1', MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs/s-1'), {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
        });
    });

    test('requeueAdminSong sends POST to /api/admin/songs/:id/requeue', async () => {
        const mockData = { song_id: 's-1', enqueued_tasks: ['get_lyrics'] };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await requeueAdminSong('s-1', ['get_lyrics'], MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs/s-1/requeue'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: JSON.stringify({ tasks: ['get_lyrics'] }),
        });
    });

    test('scanMissingEnrichments sends POST to /api/admin/songs/scan-missing', async () => {
        const mockData = { songs_scanned: 12, jobs_enqueued: 3, by_task: { get_lyrics: 3 } };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        const res = await scanMissingEnrichments(MOCK_AUTH_TOKEN);

        expect(res).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/admin/songs/scan-missing'), {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${MOCK_AUTH_TOKEN}` },
            body: undefined,
        });
    });
});