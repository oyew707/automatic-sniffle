/**
 * -------------------------------------------------------
 * Client-side API functions for interacting with the backend
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import type {
    Artist, Song, Playlist, SongMetadata, SongIndexEntry,
    ArtistIndexEntry, PlaylistIndexEntry, RecommendationResponse,
    CreatePlaylistPayload, UpdatePlaylistPayload, AddSongsToPlaylistPayload,
    MoveSongInPlaylistPayload, LyricLine, TrendingResponse
} from './types';
import { BASE_URL } from './env';

/**
 * -------------------------------------------------------
 * Make GET request to the backend API
 * -------------------------------------------------------
 * @param path - The API endpoint path
 * @param authtoken - Optional authentication token for the request
 * @returns A promise resolving to the JSON response of type T
 * -------------------------------------------------------
 */
async function getJSON<T>(path: string, authtoken?: string): Promise<T> {
    const response = await fetch(
        `${BASE_URL}${path}`,
        { method: 'GET', headers: authtoken ? { 'Authorization': `Bearer ${authtoken}` } : undefined }
    );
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
 * @param authtoken - The authentication token for the request
 * @returns A promise resolving to the JSON response of type T
 * -------------------------------------------------------
 */
async function mutateJSON<T>(path: string, method: 'POST' | 'PATCH' | 'DELETE', authtoken?: string, body?: unknown): Promise<T> {
    if (!authtoken) {
        throw new Error(`Authentication token is required for ${method} request to ${path}`);
    }
    const headers: Record<string, string> = {
        'Authorization': `Bearer ${authtoken}`
    };
    if (body) {
        headers['Content-Type'] = 'application/json';
    }
    const response = await fetch(`${BASE_URL}${path}`, {
        method,
        headers: headers,
        body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) {
        throw new Error(`Request to ${path} failed: ${response.status} ${response.statusText}`);
    }

    // If the status is 204, there is no content to parse
    if (response.status === 204) {
        return {} as T;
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
 * Get information for a specific song
 * -------------------------------------------------------
 * @param songId - The ID of the song
 * @returns A promise resolving to the song 
 * -------------------------------------------------------
 */
export function getSong(songId: string): Promise<Song> {
    return getJSON<Song>(`/api/song/${songId}/metadata`);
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
    return getSong(songId).then(song => song.meta);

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
 * @param authtoken - The authentication token for the user requesting recommendations
 * @returns A promise resolving to the list of recommended songs
 * -------------------------------------------------------
 */
export function getRecommendations(songIds: string[], numRecommendations: number = 15, authtoken: string | null): Promise<RecommendationResponse> {
    const payload = { song_ids: songIds, num_recommendations: numRecommendations };
    return mutateJSON<RecommendationResponse>('/api/recommendations', 'POST', authtoken ?? '', payload);
}

/**
 * -------------------------------------------------------
 * Gets all songs in a playlist 
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist
 * @param authtoken - The authentication token for the user requesting the playlist songs
 * @returns A promise resolving to the list of songs in the playlist
 * -------------------------------------------------------
 */
export function getPlaylistSongs(playlistId: string, authtoken?: string): Promise<Song[]> {
    return getJSON<Song[]>(`/api/playlist/${playlistId}`, authtoken);
}

/**
 * -------------------------------------------------------
 * Get the index of all playlists
 * -------------------------------------------------------
 * @param authtoken - The authentication token for the user requesting the playlist index
 * @returns A promise resolving to the list of playlist index entries
 * -------------------------------------------------------
 */
export function getPlaylistIndex(authtoken?: string): Promise<PlaylistIndexEntry[]> {
    return getJSON<PlaylistIndexEntry[]>('/api/playlists', authtoken);
}

/**
 * -------------------------------------------------------
 * Gets information about a specific playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist
 * @returns A promise resolving to the playlist information
 * @param authtoken - The authentication token for the user requesting the playlist information
 * -------------------------------------------------------
 */
export async function getPlaylist(playlistId: string, authtoken?: string): Promise<Playlist> {
    return getJSON<Playlist>(`/api/playlist/${playlistId}/metadata`, authtoken);
}


/**
 * -------------------------------------------------------
 * Creates a new playlist
 * -------------------------------------------------------
 * @param payload - The payload containing the name and description of the new playlist (CreatePlaylistPayload)
 * @param authtoken - The authentication token for the user creating the playlist
 * @returns A promise resolving to the created playlist
 * -------------------------------------------------------
 */
export function createPlaylist(payload: CreatePlaylistPayload, authtoken: string): Promise<Playlist> {
    return mutateJSON<Playlist>('/api/playlist', 'POST', authtoken, payload);
}


/**
 * -------------------------------------------------------
 * Updates an existing playlist's metadata
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to update
 * @param payload - The payload containing the updated metadata (UpdatePlaylistPayload)
 * @param authtoken - The authentication token for the user updating the playlist
 * @returns A promise resolving to the updated playlist
 * -------------------------------------------------------
 */
export function updatePlaylist(playlistId: string, payload: UpdatePlaylistPayload, authtoken: string): Promise<Playlist> {
    return mutateJSON<Playlist>(`/api/playlist/${playlistId}`, 'PATCH', authtoken, payload);
}

/**
 * -------------------------------------------------------
 * deletes a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to delete
 * @param authtoken - The authentication token for the user deleting the playlist
 * @returns A promise resolving to a message confirming the deletion
 * -------------------------------------------------------
 */
export function deletePlaylist(playlistId: string, authtoken: string): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}`, 'DELETE', authtoken);
}


/**
 * -------------------------------------------------------
 * Adds a single song to a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to add songs to
 * @param payload - The payload containing song ID (AddSongsToPlaylistPayload)
 * @param authtoken - The authentication token for the user adding the song to the playlist
 * @returns A promise message confirming the addition of the song to the playlist
 * -------------------------------------------------------
 */
export function addSongToPlaylist(playlistId: string, payload: AddSongsToPlaylistPayload, authtoken: string): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}/songs`, 'POST', authtoken, payload);
}

/**
 * -------------------------------------------------------
 * Removes a single song from a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist to remove the song from
 * @param songId - The ID of the song to remove
 * @param authtoken - The authentication token for the user removing the song from the playlist
 * @returns A promise message confirming the removal of the song from the playlist
 * -------------------------------------------------------
 */
export function removeSongFromPlaylist(playlistId: string, songId: string, authtoken: string): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}/songs/${songId}`, 'DELETE', authtoken);
}

/**
 * -------------------------------------------------------
 * Reorders a song within a playlist
 * -------------------------------------------------------
 * @param playlistId - The ID of the playlist containing the song
 * @param payload - The payload containing the song ID and new position (MoveSongInPlaylistPayload)
 * @param authtoken - The authentication token for the user reordering the song within the playlist
 * @returns A promise message confirming the reordering of the song within the playlist
 * -------------------------------------------------------
 */
export function moveSongInPlaylist(playlistId: string, payload: MoveSongInPlaylistPayload, authtoken: string): Promise<{ message: string }> {
    return mutateJSON<{ message: string }>(`/api/playlist/${playlistId}/songs/position`, 'PATCH', authtoken, payload);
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
    return Array.isArray(meta?.lyrics?.timestamped)
        ? meta.lyrics.timestamped.map(l => ({
            start: l.start,
            text: l.text,
            end: l.end
        }))
        : [];
}

/**
 * -------------------------------------------------------
 * Gets User Recently Played Songs
 * -------------------------------------------------------
 * @param authtoken - The authentication token for the user requesting their recently played songs
 * @returns A promise resolving to the list of recently played song IDs
 * -------------------------------------------------------
 */
export async function getRecentlyPlayedSongs(authtoken: string): Promise<string[]> {
    return mutateJSON<string[]>('/api/user/history', 'POST', authtoken);
}

/**
 * -------------------------------------------------------
 * Gets User Liked Songs or Playlists
 * -------------------------------------------------------
 * @param authtoken - The authentication token for the user requesting their recently played songs
 * @param targetType - The type of liked items to retrieve ('song' or 'playlist')
 * @returns A promise resolving to the list of liked song or playlist IDs
 * -------------------------------------------------------
 */
export async function getLikedItems(authtoken: string, targetType: 'song' | 'playlist'): Promise<string[]> {
    return getJSON<string[]>(`/api/user/likes/${targetType}`, authtoken);
}

/**
 * -------------------------------------------------------
 * Likes a song or playlist for the user
 * -------------------------------------------------------
 * @param authtoken - The authentication token for the user requesting their recently played songs
 * @param itemId - The ID of the song or playlist to like
 * @param targetType - The type of the item to like ('song' or 'playlist')
 * @returns A promise resolving to the list of recently played song IDs
 * -------------------------------------------------------
 */
export async function likeItem(authtoken: string, itemId: string, targetType: 'song' | 'playlist'): Promise<void> {
    return mutateJSON<void>(`/api/user/likes/${targetType}/${itemId}`, 'POST', authtoken);
}

/**
 * -------------------------------------------------------
 * Unlikes a song or playlist for the user
 * -------------------------------------------------------
 * @param authtoken - The authentication token for the user requesting their recently played songs
 * @param itemId - The ID of the song or playlist to unlike
 * @param targetType - The type of the item to unlike ('song' or 'playlist')
 * @returns A promise resolving to the list of recently played song IDs
 * -------------------------------------------------------
 */
export async function unlikeItem(authtoken: string, itemId: string, targetType: 'song' | 'playlist'): Promise<void> {
    return mutateJSON<void>(`/api/user/likes/${targetType}/${itemId}`, 'DELETE', authtoken);
}

/**
 * -------------------------------------------------------
 * Gets Trending Song, Playlist or Artist IDs
 * -------------------------------------------------------
 * @param limit - The number of trending items to retrieve (default: 10)
 * @param targetType - The type of liked items to retrieve ('song' or 'playlist')
 * @returns A promise resolving to the list of liked song or playlist or IDs
 * -------------------------------------------------------
 */
export async function getTrendingItems(targetType: 'song' | 'playlist' | 'artist', limit: number = 10): Promise<TrendingResponse[]> {
    return getJSON<TrendingResponse[]>(`/api/trending/${targetType}?limit=${limit}`);
}