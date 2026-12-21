/**
 * -------------------------------------------------------
 * In-memory mock catalog & AI generation fixtures for offline preview
 * Enabled only when VITE_USE_MOCK_DATA=true
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import type {
  AdminBatchUploadResult,
  AdminDeleteResult,
  AdminMeResponse,
  AdminRequeueResult,
  AdminScanMissingResult,
  AdminSongRecord,
  AdminUpdateSongPayload,
  AdminUploadResult,
  Artist,
  ArtistIndexEntry,
  EnrichmentTask,
  GenerateSongPayload,
  GenerateSongResponse,
  GeneratedFeedResponse,
  GeneratedJob,
  Playlist,
  PlaylistIndexEntry,
  Song,
  SongIndexEntry,
  SongMetadata,
} from './types';
import { AI_ARTIST_NAME, missingTasksFor } from './types';

// Constants
export const MOCK_AUDIO_DATA_URL =
  'data:audio/wav;base64,UklGRigAAABXQVZFZm10IBIAAAABAAEARKwAAIhYAQACABAAAABkYXRhAgAAAAEA';

const MOCK_ARTISTS: Artist[] = [
  { person_id: 'art-sniffle-ai', name: AI_ARTIST_NAME, username: 'sniffle_ai', cover_art: null, is_band: false },
  { person_id: 'art-khruangbin', name: 'Khruangbin', username: 'khruangbin', cover_art: null, is_band: true },
  { person_id: 'art-nujabes', name: 'Nujabes', username: 'nujabes', cover_art: null, is_band: false },
  { person_id: 'art-bonobo', name: 'Bonobo', username: 'bonobo', cover_art: null, is_band: false },
  { person_id: 'art-tycho', name: 'Tycho', username: 'tycho', cover_art: null, is_band: false },
];

const INITIAL_SONGS: AdminSongRecord[] = [
  {
    song_id: 'song-001',
    title: 'A Calf Born in Winter',
    artist_ids: ['art-khruangbin'],
    artist_names: ['Khruangbin'],
    cover_art: null,
    duration: 204,
    genres: ['Psychedelic Soul', 'Instrumental'],
    ai_generated: false,
    meta: {
      duration: 204,
      release_date: '2014-05-12',
      explicit: false,
      album: 'Late Night Tales',
      genres: ['Psychedelic Soul', 'Instrumental'],
      description: 'Warm bassline and reverb-soaked guitar recorded in Burton, Texas.',
      cover_art: null,
      bpm: 92,
      key: 'A minor',
      sampling_rate: 44100,
    },
    has_embedding: true,
    has_genres: true,
    has_lyrics: true,
    has_audio_features: true,
    pending_tasks: [],
  },
  {
    song_id: 'song-002',
    title: 'Feather',
    artist_ids: ['art-nujabes'],
    artist_names: ['Nujabes'],
    cover_art: null,
    duration: 175,
    genres: ['Jazz Hop', 'Lo-Fi'],
    ai_generated: false,
    meta: {
      duration: 175,
      release_date: '2005-11-11',
      explicit: false,
      album: 'Modal Soul',
      genres: ['Jazz Hop', 'Lo-Fi'],
      description: 'Piano loop and crisp boom-bap drums from Modal Soul.',
      cover_art: null,
      bpm: 90,
      key: 'F# minor',
      sampling_rate: 44100,
    },
    has_embedding: true,
    has_genres: true,
    has_lyrics: false,
    has_audio_features: true,
    pending_tasks: [],
  },
  {
    song_id: 'song-003',
    title: 'Kiara',
    artist_ids: ['art-bonobo'],
    artist_names: ['Bonobo'],
    cover_art: null,
    duration: 230,
    genres: ['Downtempo', 'Electronic'],
    ai_generated: false,
    meta: {
      duration: 230,
      release_date: '2010-03-29',
      explicit: false,
      album: 'Black Sands',
      genres: ['Downtempo', 'Electronic'],
      description: 'Layered strings over shuffling percussion from Black Sands.',
      cover_art: null,
      bpm: 112,
      key: 'C minor',
      sampling_rate: 48000,
    },
    has_embedding: true,
    has_genres: false,
    has_lyrics: true,
    has_audio_features: false,
    pending_tasks: ['get_genre'],
  },
  {
    song_id: 'song-004',
    title: 'Awake',
    artist_ids: ['art-tycho'],
    artist_names: ['Tycho'],
    cover_art: null,
    duration: 284,
    genres: ['Ambient', 'Chillwave'],
    ai_generated: false,
    meta: {
      duration: 284,
      release_date: '2014-03-18',
      explicit: false,
      album: 'Awake',
      genres: ['Ambient', 'Chillwave'],
      description: 'Analog synth arpeggios and crisp live drumming.',
      cover_art: null,
      bpm: 118,
      key: 'D major',
      sampling_rate: 44100,
    },
    has_embedding: false,
    has_genres: true,
    has_lyrics: true,
    has_audio_features: false,
    pending_tasks: [],
  },
  {
    song_id: 'song-ai-001',
    title: 'Rainy Midnight Coffee Shop',
    artist_ids: ['art-sniffle-ai'],
    artist_names: [AI_ARTIST_NAME],
    cover_art: null,
    duration: 45,
    genres: ['Lo-Fi', 'Ambient'],
    ai_generated: true,
    meta: {
      duration: 45,
      release_date: '2026-12-14',
      explicit: false,
      album: 'Generated Sessions',
      genres: ['Lo-Fi', 'Ambient'],
      description: 'Generated offline by Stable Audio Open for late-night study.',
      cover_art: null,
      bpm: 78,
      key: 'D minor',
      sampling_rate: 44100,
      generated_for_user_id: 'mock-user',
      generation_mood: 'rainy midnight coffee shop lo-fi with warm Rhodes piano',
      generation_model: 'stable-audio-open-1.0',
    },
    has_embedding: true,
    has_genres: true,
    has_lyrics: true,
    has_audio_features: true,
    pending_tasks: [],
  },
  {
    song_id: 'song-ai-002',
    title: 'Warm Vinyl Study Loop',
    artist_ids: ['art-sniffle-ai'],
    artist_names: [AI_ARTIST_NAME],
    cover_art: null,
    duration: 90,
    genres: ['Lo-Fi', 'Instrumental'],
    ai_generated: true,
    meta: {
      duration: 90,
      release_date: '2026-12-15',
      explicit: false,
      album: 'Generated Sessions',
      genres: ['Lo-Fi', 'Instrumental'],
      description: 'Dusty vinyl crackle and mellow jazz chords generated on demand.',
      cover_art: null,
      bpm: 82,
      key: 'G minor',
      sampling_rate: 44100,
      generated_for_user_id: 'mock-user',
      generation_mood: 'warm dusty vinyl study beats, slow tempo',
      generation_model: 'stable-audio-open-1.0',
    },
    has_embedding: true,
    has_genres: true,
    has_lyrics: true,
    has_audio_features: true,
    pending_tasks: [],
  },
];

const INITIAL_JOBS: GeneratedJob[] = [
  {
    job_id: 'job-mock-001',
    status: 'processing',
    mood: 'late night train ride through Tokyo, muted trumpet lo-fi',
    duration_seconds: 45,
    error: null,
    created_at: '2026-12-15T12:40:00Z',
  },
];

const MOCK_PLAYLISTS: Playlist[] = [
  {
    playlist_id: 'pl-late-night',
    name: 'Late Night Focus',
    description: 'Instrumental beats and mellow synth grooves for deep work.',
    cover_art: null,
    user_ids: ['mock-user'],
    is_album: false,
  },
  {
    playlist_id: 'pl-generated',
    name: 'Sniffle AI Highlights',
    description: 'Favorite offline lo-fi sessions rendered by Stable Audio.',
    cover_art: null,
    user_ids: ['mock-user'],
    is_album: false,
  },
];

// Mutable in-memory state for preview sessions
let catalogState: AdminSongRecord[] = INITIAL_SONGS.map((s) => ({ ...s, meta: { ...s.meta } }));
let generatedJobsState: GeneratedJob[] = INITIAL_JOBS.map((j) => ({ ...j }));
let idCounter = 100;

/**
 * -------------------------------------------------------
 * Convert an in-memory AdminSongRecord into a public Song object.
 * -------------------------------------------------------
 * @param rec - admin song record (AdminSongRecord)
 * @returns Song object (Song)
 * -------------------------------------------------------
 */
function toSong(rec: AdminSongRecord): Song {
  return {
    song_id: rec.song_id,
    title: rec.title,
    artist_ids: rec.artist_ids,
    artist_names: rec.artist_names,
    cover_art: rec.cover_art ?? rec.meta.cover_art,
    duration: rec.duration ?? rec.meta.duration,
    genres: rec.genres ?? rec.meta.genres,
    ai_generated: rec.ai_generated,
    generated_for_user_id: rec.meta.generated_for_user_id ?? null,
    meta: rec.meta,
  };
}

/**
 * -------------------------------------------------------
 * Return all mock catalog songs as SongIndexEntry items.
 * -------------------------------------------------------
 * @returns list of song index entries (SongIndexEntry[])
 * -------------------------------------------------------
 */
export function mockGetSongIndex(): SongIndexEntry[] {
  return catalogState.map((rec) => ({
    song_id: rec.song_id,
    title: rec.title,
    artist_ids: rec.artist_ids,
    artist_names: rec.artist_names,
    cover_art: rec.cover_art ?? rec.meta.cover_art,
    duration: rec.duration ?? rec.meta.duration,
    genres: rec.genres ?? rec.meta.genres,
    ai_generated: rec.ai_generated,
    generated_for_user_id: rec.meta.generated_for_user_id ?? null,
  }));
}

/**
 * -------------------------------------------------------
 * Look up a full Song object by ID in the mock catalog.
 * -------------------------------------------------------
 * @param songId - target song identifier (string)
 * @returns full song object (Song)
 * -------------------------------------------------------
 */
export function mockGetSong(songId: string): Song {
  const found = catalogState.find((s) => s.song_id === songId);
  if (!found) {
    throw new Error(`Song ${songId} not found in mock catalog`);
  }
  return toSong(found);
}

/**
 * -------------------------------------------------------
 * Look up SongMetadata for a song ID in the mock catalog.
 * -------------------------------------------------------
 * @param songId - target song identifier (string)
 * @returns song metadata object (SongMetadata)
 * -------------------------------------------------------
 */
export function mockGetSongMetadata(songId: string): SongMetadata {
  return mockGetSong(songId).meta;
}

/**
 * -------------------------------------------------------
 * Return index entries for all mock playlists.
 * -------------------------------------------------------
 * @returns playlist index entries (PlaylistIndexEntry[])
 * -------------------------------------------------------
 */
export function mockGetPlaylistIndex(): PlaylistIndexEntry[] {
  return MOCK_PLAYLISTS.map((p) => {
    const playlistSongs = mockGetPlaylistSongs(p.playlist_id);
    const firstCover = playlistSongs.find((s) => s.meta?.cover_art || s.cover_art)?.meta?.cover_art
      ?? playlistSongs.find((s) => s.cover_art)?.cover_art
      ?? null;
    return {
      playlist_id: p.playlist_id,
      name: p.name,
      user_ids: p.user_ids,
      is_album: p.is_album,
      cover_art: p.cover_art ?? firstCover,
    };
  });
}

/**
 * -------------------------------------------------------
 * Fetch a single mock playlist by ID.
 * -------------------------------------------------------
 * @param playlistId - target playlist identifier (string)
 * @returns playlist metadata (Playlist)
 * -------------------------------------------------------
 */
export function mockGetPlaylist(playlistId: string): Playlist {
  const found = MOCK_PLAYLISTS.find((p) => p.playlist_id === playlistId) ?? MOCK_PLAYLISTS[0];
  return found;
}

/**
 * -------------------------------------------------------
 * Return all songs belonging to a mock playlist.
 * -------------------------------------------------------
 * @param playlistId - target playlist identifier (string)
 * @returns list of songs in the playlist (Song[])
 * -------------------------------------------------------
 */
export function mockGetPlaylistSongs(playlistId: string): Song[] {
  if (playlistId === 'pl-generated') {
    return catalogState.filter((s) => s.ai_generated).map(toSong);
  }
  return catalogState.map(toSong);
}

/**
 * -------------------------------------------------------
 * Return index entries for all mock artists.
 * -------------------------------------------------------
 * @returns artist index entries (ArtistIndexEntry[])
 * -------------------------------------------------------
 */
export function mockGetArtistIndex(): ArtistIndexEntry[] {
  return MOCK_ARTISTS.map((a) => ({ person_id: a.person_id, name: a.name }));
}

/**
 * -------------------------------------------------------
 * Fetch a single mock artist by ID.
 * -------------------------------------------------------
 * @param artistId - target artist identifier (string)
 * @returns artist metadata (Artist)
 * -------------------------------------------------------
 */
export function mockGetArtist(artistId: string): Artist {
  return MOCK_ARTISTS.find((a) => a.person_id === artistId) ?? MOCK_ARTISTS[0];
}

/**
 * -------------------------------------------------------
 * Return all catalog songs credited to a mock artist.
 * -------------------------------------------------------
 * @param artistId - target artist identifier (string)
 * @returns list of songs by the artist (Song[])
 * -------------------------------------------------------
 */
export function mockGetArtistSongs(artistId: string): Song[] {
  return catalogState.filter((s) => s.artist_ids.includes(artistId)).map(toSong);
}

/**
 * -------------------------------------------------------
 * Return admin identity info for offline preview mode.
 * -------------------------------------------------------
 * @returns admin status response (AdminMeResponse)
 * -------------------------------------------------------
 */
export function mockGetAdminMe(): AdminMeResponse {
  return { is_admin: true, user_id: 'mock-admin-user' };
}

/**
 * -------------------------------------------------------
 * Return all mock catalog tracks with computed missing_tasks.
 * -------------------------------------------------------
 * @returns admin song records (AdminSongRecord[])
 * -------------------------------------------------------
 */
export function mockGetAdminSongs(): AdminSongRecord[] {
  return catalogState.map((rec) => ({
    ...rec,
    missing_tasks: missingTasksFor(rec),
  }));
}

export const MAX_GENERATED_SONGS_PER_USER = 20;

/**
 * -------------------------------------------------------
 * Enqueue a mock AI song generation job, enforcing the 20-track cap.
 * -------------------------------------------------------
 * @param payload - mood prompt and optional duration (GenerateSongPayload)
 * @returns queued job metadata (GenerateSongResponse)
 * -------------------------------------------------------
 */
export function mockGenerateSong(payload: GenerateSongPayload): GenerateSongResponse {
  const completedCount = catalogState.filter((s) => s.ai_generated).length;
  const activeCount = generatedJobsState.filter(
    (j) => j.status === 'pending' || j.status === 'processing',
  ).length;
  const used = completedCount + activeCount;
  if (used >= MAX_GENERATED_SONGS_PER_USER) {
    throw new Error(
      `Generation limit reached (${used}/${MAX_GENERATED_SONGS_PER_USER} tracks). You can have up to 20 AI-generated tracks per account.`,
    );
  }

  idCounter += 1;
  const job: GeneratedJob = {
    job_id: `job-mock-${idCounter}`,
    status: 'pending',
    mood: payload.mood.trim(),
    duration_seconds: payload.duration_seconds ?? null,
    error: null,
    created_at: new Date().toISOString(),
  };
  generatedJobsState = [job, ...generatedJobsState];
  return {
    job_id: job.job_id,
    status: job.status,
    mood: job.mood,
    duration_seconds: job.duration_seconds,
    created_at: job.created_at,
  };
}

/**
 * -------------------------------------------------------
 * Return mock Sniffle AI tracks, active jobs, and remaining quota.
 * -------------------------------------------------------
 * @returns generated feed payload (GeneratedFeedResponse)
 * -------------------------------------------------------
 */
export function mockGetGeneratedFeed(): GeneratedFeedResponse {
  const songs = catalogState.filter((s) => s.ai_generated).map(toSong);
  const activeCount = generatedJobsState.filter(
    (j) => j.status === 'pending' || j.status === 'processing',
  ).length;
  return {
    songs,
    jobs: [...generatedJobsState],
    limit: MAX_GENERATED_SONGS_PER_USER,
    remaining: Math.max(0, MAX_GENERATED_SONGS_PER_USER - (songs.length + activeCount)),
  };
}

/**
 * -------------------------------------------------------
 * Simulate uploading a single track into the in-memory mock catalog.
 * -------------------------------------------------------
 * @param formData - multipart upload payload (FormData)
 * @returns created song and enqueued task names (AdminUploadResult)
 * -------------------------------------------------------
 */
export function mockUploadAdminSong(formData: FormData): AdminUploadResult {
  idCounter += 1;
  const audioFile = (formData.get('audio_file') ?? formData.get('audio')) as File | null;
  const rawTitle = (formData.get('title') as string | null)?.trim();
  const title = rawTitle || (audioFile ? audioFile.name.replace(/\.[^.]+$/, '') : `Uploaded Track ${idCounter}`);
  const rawArtists = (formData.get('artists') as string | null)?.trim();
  const artists = rawArtists
    ? rawArtists.split(',').map((a) => a.trim()).filter(Boolean)
    : ['Unknown Artist'];
  const rawGenres = (formData.get('genres') as string | null)?.trim();
  const genres = rawGenres ? rawGenres.split(',').map((g) => g.trim()).filter(Boolean) : [];
  const album = (formData.get('album') as string | null)?.trim() || null;
  const releaseDate = (formData.get('release_date') as string | null)?.trim() || new Date().toISOString().slice(0, 10);
  const explicit = formData.get('explicit') === 'true';
  const description = (formData.get('description') as string | null)?.trim() || '';

  const enqueuedTasks: EnrichmentTask[] = ['get_embedding', 'get_genre', 'get_lyrics', 'get_audio_features'];
  const record: AdminSongRecord = {
    song_id: `song-mock-${idCounter}`,
    title,
    artist_ids: artists.map((a) => `art-${a.toLowerCase().replace(/\s+/g, '-')}`),
    artist_names: artists,
    cover_art: null,
    duration: 185,
    genres,
    ai_generated: false,
    meta: {
      duration: 185,
      release_date: releaseDate,
      explicit,
      album,
      genres,
      description,
      cover_art: null,
    },
    has_embedding: false,
    has_genres: genres.length > 0,
    has_lyrics: false,
    has_audio_features: false,
    pending_tasks: enqueuedTasks,
  };
  catalogState = [record, ...catalogState];
  return { song: toSong(record), enqueued_tasks: enqueuedTasks };
}

/**
 * -------------------------------------------------------
 * Simulate uploading a batch of audio files into the mock catalog.
 * -------------------------------------------------------
 * @param formData - multipart batch upload payload (FormData)
 * @returns per-file succeeded and failed upload summary (AdminBatchUploadResult)
 * -------------------------------------------------------
 */
export function mockUploadAdminSongsBatch(formData: FormData): AdminBatchUploadResult {
  const files = formData.getAll('files') as File[];
  const audioFiles = files.filter((f) => /\.(flac|mp3|wav|m4a)$/i.test(f.name));
  const succeeded: AdminBatchUploadResult['succeeded'] = [];
  for (const file of audioFiles) {
    const fd = new FormData();
    fd.append('audio', file);
    const result = mockUploadAdminSong(fd);
    succeeded.push({ filename: file.name, song: result.song, enqueued_tasks: result.enqueued_tasks });
  }
  return { succeeded, failed: [] };
}

/**
 * -------------------------------------------------------
 * Apply metadata edits to a song in the in-memory mock catalog.
 * -------------------------------------------------------
 * @param songId - target song identifier (string)
 * @param payload - partial metadata update fields (AdminUpdateSongPayload)
 * @returns updated song record (Song)
 * -------------------------------------------------------
 */
export function mockUpdateAdminSong(songId: string, payload: AdminUpdateSongPayload): Song {
  const idx = catalogState.findIndex((s) => s.song_id === songId);
  if (idx === -1) {
    throw new Error(`Song ${songId} not found`);
  }
  const existing = catalogState[idx];
  const updated: AdminSongRecord = {
    ...existing,
    title: payload.title ?? existing.title,
    artist_names: payload.artists ?? existing.artist_names,
    genres: payload.genres ?? existing.genres,
    cover_art: payload.cover_art !== undefined ? payload.cover_art : existing.cover_art,
    has_genres: (payload.genres ?? existing.meta.genres).length > 0,
    meta: {
      ...existing.meta,
      album: payload.album !== undefined ? payload.album : existing.meta.album,
      release_date: payload.release_date ?? existing.meta.release_date,
      explicit: payload.explicit ?? existing.meta.explicit,
      genres: payload.genres ?? existing.meta.genres,
      description: payload.description !== undefined ? (payload.description ?? '') : existing.meta.description,
      cover_art: payload.cover_art !== undefined ? payload.cover_art : existing.meta.cover_art,
    },
  };
  catalogState[idx] = updated;
  return toSong(updated);
}

/**
 * -------------------------------------------------------
 * Remove a song from the in-memory mock catalog.
 * -------------------------------------------------------
 * @param songId - target song identifier (string)
 * @returns deletion summary (AdminDeleteResult)
 * -------------------------------------------------------
 */
export function mockDeleteAdminSong(songId: string): AdminDeleteResult {
  catalogState = catalogState.filter((s) => s.song_id !== songId);
  return { deleted: true, song_id: songId, deleted_s3_keys: [`songs/${songId}.flac`] };
}

/**
 * -------------------------------------------------------
 * Re-queue missing or explicit enrichment tasks for a mock song.
 * -------------------------------------------------------
 * @param songId - target song identifier (string)
 * @param tasks - optional task list or null for all missing (string[] | null)
 * @returns re-queued task names (AdminRequeueResult)
 * -------------------------------------------------------
 */
export function mockRequeueAdminSong(songId: string, tasks: string[] | null): AdminRequeueResult {
  const idx = catalogState.findIndex((s) => s.song_id === songId);
  if (idx === -1) {
    throw new Error(`Song ${songId} not found`);
  }
  const rec = catalogState[idx];
  const toQueue = tasks && tasks.length > 0 ? tasks : missingTasksFor(rec);
  const merged = Array.from(new Set([...rec.pending_tasks, ...toQueue]));
  catalogState[idx] = { ...rec, pending_tasks: merged };
  return { song_id: songId, enqueued_tasks: toQueue };
}

/**
 * -------------------------------------------------------
 * Scan all mock catalog tracks and enqueue every missing enrichment task.
 * -------------------------------------------------------
 * @returns scan and enqueue summary (AdminScanMissingResult)
 * -------------------------------------------------------
 */
export function mockScanMissingEnrichments(): AdminScanMissingResult {
  const byTask: Record<string, number> = {};
  let jobsEnqueued = 0;
  catalogState = catalogState.map((rec) => {
    const missing = missingTasksFor(rec).filter((t) => !rec.pending_tasks.includes(t));
    for (const task of missing) {
      byTask[task] = (byTask[task] ?? 0) + 1;
      jobsEnqueued += 1;
    }
    return { ...rec, pending_tasks: Array.from(new Set([...rec.pending_tasks, ...missing])) };
  });
  return {
    songs_scanned: catalogState.length,
    jobs_enqueued: jobsEnqueued,
    by_task: byTask,
  };
}
