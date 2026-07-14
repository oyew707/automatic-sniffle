/**
 * -------------------------------------------------------
 * Client-side API functions for interacting with the backend
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import type { Artist, Song, Playlist, SongMetadata, SongIndexEntry, ArtistIndexEntry, PlaylistIndexEntry, RecommendationResponse } from './types';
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