/**
 * -------------------------------------------------------
 * Client-side API functions for interacting with the backend
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import type { Artist, Song, Playlist, SongMetadata, SongIndexEntry, 
    ArtistIndexEntry, PlaylistIndexEntry, RecommendationResponse,
    CreatePlaylistPayload, UpdatePlaylistPayload, AddSongsToPlaylistPayload, 
    MoveSongInPlaylistPayload, LyricLine
} from './types';
import { BASE_URL } from './env';

/**
 * -------------------------------------------------------
 * Make GET request to the backend API
 * -------------------------------------------------------
 * @param path - The API endpoint path
 * @returns A promise resolving to the JSON response of type T
 * -------------------------------------------------------
 */
async function getJSON<T>(path: string): Promise<T> {
    const response = await fetch(`${BASE_URL}${path}`);
    if (!response.ok) {
        throw new Error(`Request to ${path} failed: ${response.status} ${response.statusText}`);
    }
    const data = response.json();
    return data as Promise<T>;
}

/**
 * -------------------------------------------------------
 * Make POST PATCH or DELETE request to the backend API
 * -------------------------------------------------------
 * @param path - The API endpoint path
 * @param method - The HTTP method to use
 * @param body - The request body
 * @returns A promise resolving to the JSON response of type T
 * -------------------------------------------------------
 */
async function mutateJSON<T>(path: string, method: 'POST' | 'PATCH' | 'DELETE', body?: unknown ): Promise<T> {
    const response = await fetch(`${BASE_URL}${path}`, {
        method,
        headers: body ? { 'Content-Type': 'application/json' } : undefined,
        body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) {
        throw new Error(`Request to ${path} failed: ${response.status} ${response.statusText}`);
    }
    const data = response.json();
    return data as Promise<T>;

}

/**
 * -------------------------------------------------------
 * Get the index of all songs
 * -------------------------------------------------------
 * @returns A promise resolving to the list of song index entries
 * -------------------------------------------------------
 */
export function getSongIndex(): Promise<SongIndexEntry[]> {
    return getJSON<SongIndexEntry[]>('/api/songs');
}

/**
 * -------------------------------------------------------
 * Get metadata for a specific song
 * -------------------------------------------------------
 * @param songId - The ID of the song
 * @returns A promise resolving to the song metadata
 * -------------------------------------------------------
 */
export function getSongMetadata(songId: string): Promise<SongMetadata> {
    return getJSON<SongMetadata>(`/api/song/${songId}/metadata`);
}

/**
 * -------------------------------------------------------
 * Gets the streaming URL for a specific song
 * -------------------------------------------------------
 * @param songId - The ID of the song
 * @returns The streaming URL
 * -------------------------------------------------------
 */
export function streamUrl(songId: string): string {
    return `${BASE_URL}/api/stream/${songId}`;
}

/**
 * -------------------------------------------------------
 * Gets recommended songs based on user preferences
 * -------------------------------------------------------
 * @param payload - The request payload containing a list of song IDs
 * @param numRecommendations - The number of recommendations to retrieve (default: 15)
 * @returns A promise resolving to the list of recommended songs
 * -------------------------------------------------------
 */
export function getRecommendations(songIds: string[], numRecommendations: number = 15): Promise<RecommendationResponse> {
    const payload = { song_ids: songIds, num_recommendations: numRecommendations };
    return fetch(`${BASE_URL}/api/recommendations`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
    }).then((response: Response) => {
        if (!response.ok) {
            throw new Error(`Request failed: ${response.status} ${response.statusText}`);
        }
        return response.json() as Promise<RecommendationResponse>;
    });
}

/**
 * -------------------------------------------------------
 * Gets all songs in a playlist 
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist
 * @returns A promise resolving to the list of songs in the playlist
 * -------------------------------------------------------
 */
export function getPlaylistSongs(playlistId: string): Promise<Song[]> {
    return getJSON<Song[]>(`/api/playlist/${playlistId}`);
}

/**
 * -------------------------------------------------------
 * Get the index of all playlists
 * -------------------------------------------------------
 * @returns A promise resolving to the list of playlist index entries
 * -------------------------------------------------------
 */
export function getPlaylistIndex(): Promise<PlaylistIndexEntry[]> {
    return getJSON<PlaylistIndexEntry[]>('/api/playlists');
}

/**
 * -------------------------------------------------------
 * Gets information about a specific playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist
 * @returns A promise resolving to the playlist information
 * -------------------------------------------------------
 */
export function getPlaylist(playlistId: string): Promise<Playlist> {
    return getJSON<Playlist>(`/api/playlist/${playlistId}/metadata`);
}


/**
 * -------------------------------------------------------
 * Creates a new playlist
 * -------------------------------------------------------
 * @param payload - The payload containing the name and description of the new playlist (CreatePlaylistPayload)
 * @returns A promise resolving to the created playlist
 * -------------------------------------------------------
 */
export function createPlaylist(payload: CreatePlaylistPayload): Promise<Playlist> {
    return mutateJSON<Playlist>('/api/playlist', 'POST', payload);
}


/**
 * -------------------------------------------------------
 * Updates an existing playlist's metadata
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to update
 * @param payload - The payload containing the updated metadata (UpdatePlaylistPayload)
 * @returns A promise resolving to the updated playlist
 * -------------------------------------------------------
 */
export function updatePlaylist(playlistId: string, payload: UpdatePlaylistPayload): Promise<Playlist> {
    return mutateJSON<Playlist>(`/api/playlist/${playlistId}`, 'PATCH', payload);
}

/**
 * -------------------------------------------------------
 * deletes a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to delete
 * @returns A promise resolving to a message confirming the deletion
 * -------------------------------------------------------
 */
export function deletePlaylist(playlistId: string): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}`, 'DELETE');
}


/**
 * -------------------------------------------------------
 * Adds a single song to a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to add songs to
 * @param payload - The payload containing song ID (AddSongsToPlaylistPayload)
 * @returns A promise message confirming the addition of the song to the playlist
 * -------------------------------------------------------
 */
export function addSongToPlaylist(playlistId: string, payload: AddSongsToPlaylistPayload): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}/songs`, 'POST', payload);
}

/**
 * -------------------------------------------------------
 * Removes a single song from a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to remove the song from
 * @param songId - The ID of the song to remove
 * @returns A promise message confirming the removal of the song from the playlist
 * -------------------------------------------------------
 */
export function removeSongFromPlaylist(playlistId: string, songId: string): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}/songs/${songId}`, 'DELETE');
}

/**
 * -------------------------------------------------------
 * Reorders a song within a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist containing the song
 * @param payload - The payload containing the song ID and new position (MoveSongInPlaylistPayload)
 * @returns A promise message confirming the reordering of the song within the playlist
 * -------------------------------------------------------
 */
export function moveSongInPlaylist(playlistId: string, payload: MoveSongInPlaylistPayload): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}/songs/position`, 'PATCH', payload);
}


/**
 * -------------------------------------------------------
 * Get the index of all artists
 * -------------------------------------------------------
 * @returns A promise resolving to the list of artist index entries
 * -------------------------------------------------------
 */
export function getArtistIndex(): Promise<ArtistIndexEntry[]> {
    return getJSON<ArtistIndexEntry[]>('/api/artists');
}

/**
 * -------------------------------------------------------
 * Get information about a specific artist
 * -------------------------------------------------------
 * @param artistId - The ID of the artist
 * @returns A promise resolving to the artist information
 * -------------------------------------------------------
 */
export function getArtist(artistId: string): Promise<Artist> {
    return getJSON<Artist>(`/api/artist/${artistId}/metadata`);
}

/**
 * -------------------------------------------------------
 * Get the songs of a specific artist
 * -------------------------------------------------------
 * @param artistId - The ID of the artist
 * @returns A promise resolving to the list of songs by the artist
 * -------------------------------------------------------
 */
export function getArtistSongs(artistId: string): Promise<Song[]> {
    return getJSON<Song[]>(`/api/artist/${artistId}`);
}

/**
 * -------------------------------------------------------
 * Gets lyrics for a specific song
 * -------------------------------------------------------
 * @param songId - The ID of the song
 * @returns A promise resolving to a timestamped lyrics of the song
 * -------------------------------------------------------
 */
export async function getLyrics(songId: string): Promise<LyricLine[]> {
    const meta = await getSongMetadata(songId);
    return meta?.lyrics?.chunks || [];

}

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */

