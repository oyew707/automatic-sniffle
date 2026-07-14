/**
 * -------------------------------------------------------
 * Tests for api.tsx
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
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
} from '../src/api';

// Constants
let mockFetch: jest.MockedFunction<typeof fetch>;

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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/songs'));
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
        const mockData = { id: songId, title: 'Test Song', artist: 'Test Artist', duration: 180 };
        mockFetch.mockResolvedValueOnce(mockResponse(mockData, true, 200, 'OK'));

        // Act
        const result = await getSongMetadata(songId);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/song/${songId}/metadata`));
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
        // Arrange
        const songId = 'song-1';
        const expectedUrl = `/api/stream/${songId}`;

        // Act
        const result = streamUrl(songId);

        // Assert
        expect(result).toBe(expectedUrl);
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
        const result = await getRecommendations(songIDs, numRecommendations);

        // Assert
        expect(result).toEqual(mockData);
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/recommendations'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ song_ids: songIDs, num_recommendations: numRecommendations }),
        });
    });

    test('rejects when the API responds with a 400', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 400, 'Bad Request'));

        // Act
        const promise = getRecommendations(songIDs, numRecommendations);

        // Assert
        await expect(promise).rejects.toThrow('Request failed: 400 Bad Request');
    });

    test('rejects when the API responds with a 500', async () => {
        // Arrange
        mockFetch.mockResolvedValueOnce(mockResponse(null, false, 500, 'Internal Server Error'));

        // Act
        const promise = getRecommendations(songIDs, numRecommendations);

        // Assert
        await expect(promise).rejects.toThrow('Request failed: 500 Internal Server Error');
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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}`));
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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/playlists'));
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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/playlist/${playlistId}/metadata`));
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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining('/api/artists'));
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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/artist/${artistId}/metadata`));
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
        expect(mockFetch).toHaveBeenCalledWith(expect.stringContaining(`/api/artist/${artistId}`));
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
});