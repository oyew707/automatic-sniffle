/**
 * -------------------------------------------------------
 * Client-side API functions for interacting with the backend
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import type {
    Artist, Song, Playlist, SongMetadata, SongIndexEntry,
    ArtistIndexEntry, PlaylistIndexEntry, RecommendationResponse,
    CreatePlaylistPayload, UpdatePlaylistPayload, AddSongsToPlaylistPayload,
    MoveSongInPlaylistPayload, LyricLine, TrendingResponse,
    GenerateSongPayload, GenerateSongResponse, GeneratedFeedResponse,
    AdminMeResponse, AdminSongRecord, AdminUploadResult, AdminBatchUploadResult,
    AdminUpdateSongPayload, AdminDeleteResult, AdminRequeueResult, AdminScanMissingResult,
    UploadProgress,
} from './types';
import { BASE_URL, USE_MOCK_DATA } from './env';
import {
    MOCK_AUDIO_DATA_URL,
    mockDeleteAdminSong,
    mockGenerateSong,
    mockGetAdminMe,
    mockGetAdminSongs,
    mockGetArtist,
    mockGetArtistIndex,
    mockGetArtistSongs,
    mockGetGeneratedFeed,
    mockGetPlaylist,
    mockGetPlaylistIndex,
    mockGetPlaylistSongs,
    mockGetSong,
    mockGetSongIndex,
    mockGetSongMetadata,
    mockRequeueAdminSong,
    mockScanMissingEnrichments,
    mockUpdateAdminSong,
    mockUploadAdminSong,
    mockUploadAdminSongsBatch,
} from './mockData';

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
        try {
            const errBody = await response.json() as { detail?: string };
            if (errBody && typeof errBody.detail === 'string' && errBody.detail.trim()) {
                throw new Error(errBody.detail);
            }
        } catch (parseErr) {
            if (parseErr instanceof Error && !parseErr.message.startsWith('Request to ')) {
                // Re-throw extracted FastAPI detail message
                if (response.status === 429) throw parseErr;
            }
        }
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
        try {
            const errBody = await response.json() as { detail?: string };
            if (errBody && typeof errBody.detail === 'string' && errBody.detail.trim()) {
                throw new Error(errBody.detail);
            }
        } catch (parseErr) {
            if (parseErr instanceof Error && !parseErr.message.startsWith('Request to ')) {
                // Re-throw extracted FastAPI detail message
                if (response.status === 429) throw parseErr;
            }
        }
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
 * Make multipart FormData POST request (browser sets boundary)
 * -------------------------------------------------------
 */
async function mutateFormData<T>(path: string, formData: FormData, authtoken?: string): Promise<T> {
    if (!authtoken) {
        throw new Error(`Authentication token is required for POST request to ${path}`);
    }
    const response = await fetch(`${BASE_URL}${path}`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${authtoken}` },
        body: formData,
    });
    if (!response.ok) {
        try {
            const errBody = await response.json() as { detail?: string };
            if (errBody && typeof errBody.detail === 'string' && errBody.detail.trim()) {
                throw new Error(errBody.detail);
            }
        } catch (parseErr) {
            if (parseErr instanceof Error && !parseErr.message.startsWith('Request to ')) {
                // Re-throw extracted FastAPI detail message
                if (response.status === 429) throw parseErr;
            }
        }
        throw new Error(`Request to ${path} failed: ${response.status} ${response.statusText}`);
    }
    return response.json() as Promise<T>;
}

/**
 * -------------------------------------------------------
 * Get the index of all songs
 * -------------------------------------------------------
 * @returns A promise resolving to the list of song index entries
 * -------------------------------------------------------
 */
export function getSongIndex(): Promise<SongIndexEntry[]> {
    if (USE_MOCK_DATA) return Promise.resolve(mockGetSongIndex());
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetSong(songId));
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetSongMetadata(songId));
    return getSong(songId).then(song => song.meta);
}

/**
 * -------------------------------------------------------
 * Gets the streaming URL for a specific song
 * -------------------------------------------------------
 * @param songId - The ID of the song
 * @param authToken - Optional Clerk bearer token appended as ?token= for audio elements
 * @returns The streaming URL
 * -------------------------------------------------------
 */
export function streamUrl(songId: string, authToken?: string | null): string {
    if (USE_MOCK_DATA) return MOCK_AUDIO_DATA_URL;
    const base = `${BASE_URL}/api/stream/${songId}`;
    if (authToken) {
        return `${base}?token=${encodeURIComponent(authToken)}`;
    }
    return base;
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetPlaylistSongs(playlistId));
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetPlaylistIndex());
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetPlaylist(playlistId));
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetArtistIndex());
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetArtist(artistId));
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
    if (USE_MOCK_DATA) return Promise.resolve(mockGetArtistSongs(artistId));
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
    const rawLines = Array.isArray(meta?.lyrics?.chunks)
        ? meta.lyrics.chunks
        : Array.isArray(meta?.lyrics?.timestamped)
            ? meta.lyrics.timestamped
            : [];
    return rawLines.map(l => ({
        start: l.start ?? l.time ?? 0,
        text: l.text,
        end: l.end,
    }));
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
 * @param authtoken - The authentication token for the user requesting their liked items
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
 * @param authtoken - The authentication token for the user
 * @param itemId - The ID of the song or playlist to like
 * @param targetType - The type of the item to like ('song' or 'playlist')
 * @returns A promise resolving when the like is saved
 * -------------------------------------------------------
 */
export async function likeItem(authtoken: string, itemId: string, targetType: 'song' | 'playlist'): Promise<void> {
    return mutateJSON<void>(`/api/user/likes/${targetType}/${itemId}`, 'POST', authtoken);
}

/**
 * -------------------------------------------------------
 * Unlikes a song or playlist for the user
 * -------------------------------------------------------
 * @param authtoken - The authentication token for the user
 * @param itemId - The ID of the song or playlist to unlike
 * @param targetType - The type of the item to unlike ('song' or 'playlist')
 * @returns A promise resolving when the like is removed
 * -------------------------------------------------------
 */
export async function unlikeItem(authtoken: string, itemId: string, targetType: 'song' | 'playlist'): Promise<void> {
    return mutateJSON<void>(`/api/user/likes/${targetType}/${itemId}`, 'DELETE', authtoken);
}

/**
 * -------------------------------------------------------
 * Gets Trending Song, Playlist or Artist IDs
 * -------------------------------------------------------
 * @param targetType - The type of trending items to retrieve ('song', 'playlist', or 'artist')
 * @param limit - The number of trending items to retrieve (default: 10)
 * @returns A promise resolving to the list of trending items
 * -------------------------------------------------------
 */
export async function getTrendingItems(targetType: 'song' | 'playlist' | 'artist', limit: number = 10): Promise<TrendingResponse[]> {
    if (USE_MOCK_DATA) return Promise.resolve([]);
    return getJSON<TrendingResponse[]>(`/api/trending/${targetType}?limit=${limit}`);
}

// ── Phase 1 AI Generation APIs ──────────────────────────────────

/**
 * -------------------------------------------------------
 * Enqueue an on-demand AI song generation job for a mood prompt.
 * -------------------------------------------------------
 * @param payload - Mood prompt and optional duration_seconds (GenerateSongPayload)
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Queued generation job metadata (Promise<GenerateSongResponse>)
 * -------------------------------------------------------
 */
export function generateSong(payload: GenerateSongPayload, authtoken: string): Promise<GenerateSongResponse> {
    if (USE_MOCK_DATA) return Promise.resolve(mockGenerateSong(payload));
    return mutateJSON<GenerateSongResponse>('/api/songs/generate', 'POST', authtoken, payload);
}

/**
 * -------------------------------------------------------
 * Fetch the signed-in user's completed AI songs, active jobs, and quota.
 * -------------------------------------------------------
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Generated feed response (Promise<GeneratedFeedResponse>)
 * -------------------------------------------------------
 */
export function getGeneratedFeed(authtoken: string): Promise<GeneratedFeedResponse> {
    if (USE_MOCK_DATA) return Promise.resolve(mockGetGeneratedFeed());
    return getJSON<GeneratedFeedResponse>('/api/songs/generated', authtoken);
}

// ── Phase 1 Admin Catalog APIs ──────────────────────────────────

/**
 * -------------------------------------------------------
 * Check whether the signed-in user has admin privileges.
 * -------------------------------------------------------
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Admin status and user ID (Promise<AdminMeResponse>)
 * -------------------------------------------------------
 */
export function getAdminMe(authtoken: string): Promise<AdminMeResponse> {
    if (USE_MOCK_DATA) return Promise.resolve(mockGetAdminMe());
    return getJSON<AdminMeResponse>('/api/admin/me', authtoken);
}

/**
 * -------------------------------------------------------
 * Retrieve all catalog tracks with enrichment status for admin management.
 * -------------------------------------------------------
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns List of admin song records (Promise<AdminSongRecord[]>)
 * -------------------------------------------------------
 */
export function getAdminSongs(authtoken: string): Promise<AdminSongRecord[]> {
    if (USE_MOCK_DATA) return Promise.resolve(mockGetAdminSongs());
    return getJSON<AdminSongRecord[]>('/api/admin/songs', authtoken);
}

/**
 * -------------------------------------------------------
 * Make multipart FormData POST request via XHR so callers receive
 * real-time byte-level upload progress updates.
 * -------------------------------------------------------
 * @param path - API endpoint path (string)
 * @param formData - Multipart form payload (FormData)
 * @param authtoken - Clerk JWT bearer token (string | undefined)
 * @param onProgress - Progress callback receiving loaded/total/percent ((p: UploadProgress) => void)
 * @returns Parsed JSON response (Promise<T>)
 * -------------------------------------------------------
 */
function mutateFormDataWithProgress<T>(
    path: string,
    formData: FormData,
    authtoken: string | undefined,
    onProgress: (progress: UploadProgress) => void,
): Promise<T> {
    if (!authtoken) {
        return Promise.reject(new Error(`Authentication token is required for POST request to ${path}`));
    }
    return new Promise<T>((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', `${BASE_URL}${path}`);
        xhr.setRequestHeader('Authorization', `Bearer ${authtoken}`);

        xhr.upload.onprogress = (evt) => {
            if (!evt.lengthComputable || evt.total <= 0) return;
            const percent = Math.min(100, Math.round((evt.loaded / evt.total) * 100));
            onProgress({ loaded: evt.loaded, total: evt.total, percent });
        };

        xhr.onload = () => {
            if (xhr.status >= 200 && xhr.status < 300) {
                try {
                    resolve(JSON.parse(xhr.responseText) as T);
                } catch {
                    reject(new Error(`Invalid JSON response from ${path}`));
                }
                return;
            }
            try {
                const errBody = JSON.parse(xhr.responseText) as { detail?: string };
                if (errBody && typeof errBody.detail === 'string' && errBody.detail.trim()) {
                    reject(new Error(errBody.detail));
                    return;
                }
            } catch {
                // Fall back to HTTP status error below
            }
            reject(new Error(`Request to ${path} failed: ${xhr.status} ${xhr.statusText}`));
        };

        xhr.onerror = () => {
            reject(new Error(`Network error uploading to ${path}`));
        };

        xhr.onabort = () => {
            reject(new Error(`Upload to ${path} was cancelled`));
        };

        xhr.send(formData);
    });
}

/**
 * -------------------------------------------------------
 * Upload a single audio track with optional cover, .info.json, and overrides.
 * -------------------------------------------------------
 * @param formData - Multipart form payload (FormData)
 * @param authtoken - Clerk JWT bearer token (string)
 * @param onProgress - Optional byte-level upload progress callback ((p: UploadProgress) => void)
 * @returns Created song and enqueued enrichment tasks (Promise<AdminUploadResult>)
 * -------------------------------------------------------
 */
export function uploadAdminSong(
    formData: FormData,
    authtoken: string,
    onProgress?: (progress: UploadProgress) => void,
): Promise<AdminUploadResult> {
    if (USE_MOCK_DATA) {
        onProgress?.({ loaded: 1, total: 1, percent: 100 });
        return Promise.resolve(mockUploadAdminSong(formData));
    }
    if (onProgress) {
        return mutateFormDataWithProgress<AdminUploadResult>('/api/admin/songs', formData, authtoken, onProgress);
    }
    return mutateFormData<AdminUploadResult>('/api/admin/songs', formData, authtoken);
}

/**
 * -------------------------------------------------------
 * Upload a batch of paired audio, metadata, and cover art files.
 * -------------------------------------------------------
 * @param formData - Multipart form payload containing files (FormData)
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Per-file succeeded and failed upload results (Promise<AdminBatchUploadResult>)
 * -------------------------------------------------------
 */
export function uploadAdminSongsBatch(formData: FormData, authtoken: string): Promise<AdminBatchUploadResult> {
    if (USE_MOCK_DATA) return Promise.resolve(mockUploadAdminSongsBatch(formData));
    return mutateFormData<AdminBatchUploadResult>('/api/admin/songs/batch', formData, authtoken);
}

/**
 * -------------------------------------------------------
 * Update metadata fields on an existing catalog track.
 * -------------------------------------------------------
 * @param songId - Target song identifier (string)
 * @param payload - Partial metadata update fields (AdminUpdateSongPayload)
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Updated song record (Promise<Song>)
 * -------------------------------------------------------
 */
export function updateAdminSong(
    songId: string,
    payload: AdminUpdateSongPayload,
    authtoken: string,
): Promise<Song> {
    if (USE_MOCK_DATA) return Promise.resolve(mockUpdateAdminSong(songId, payload));
    return mutateJSON<Song>(`/api/admin/songs/${songId}`, 'PATCH', authtoken, payload);
}

/**
 * -------------------------------------------------------
 * Permanently delete a song from the catalog and object store.
 * -------------------------------------------------------
 * @param songId - Target song identifier (string)
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Deletion confirmation and removed S3 keys (Promise<AdminDeleteResult>)
 * -------------------------------------------------------
 */
export function deleteAdminSong(songId: string, authtoken: string): Promise<AdminDeleteResult> {
    if (USE_MOCK_DATA) return Promise.resolve(mockDeleteAdminSong(songId));
    return mutateJSON<AdminDeleteResult>(`/api/admin/songs/${songId}`, 'DELETE', authtoken);
}

/**
 * -------------------------------------------------------
 * Re-enqueue missing or specified enrichment tasks for a single song.
 * -------------------------------------------------------
 * @param songId - Target song identifier (string)
 * @param tasks - Optional explicit task list, or null for all missing (string[] | null)
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Enqueued task names (Promise<AdminRequeueResult>)
 * -------------------------------------------------------
 */
export function requeueAdminSong(
    songId: string,
    tasks: string[] | null,
    authtoken: string,
): Promise<AdminRequeueResult> {
    if (USE_MOCK_DATA) return Promise.resolve(mockRequeueAdminSong(songId, tasks));
    const body = tasks && tasks.length > 0 ? { tasks } : undefined;
    return mutateJSON<AdminRequeueResult>(`/api/admin/songs/${songId}/requeue`, 'POST', authtoken, body);
}

/**
 * -------------------------------------------------------
 * Scan the entire catalog and enqueue all missing enrichment tasks.
 * -------------------------------------------------------
 * @param authtoken - Clerk JWT bearer token (string)
 * @returns Scan counts and per-task totals (Promise<AdminScanMissingResult>)
 * -------------------------------------------------------
 */
export function scanMissingEnrichments(authtoken: string): Promise<AdminScanMissingResult> {
    if (USE_MOCK_DATA) return Promise.resolve(mockScanMissingEnrichments());
    return mutateJSON<AdminScanMissingResult>('/api/admin/songs/scan-missing', 'POST', authtoken);
}
