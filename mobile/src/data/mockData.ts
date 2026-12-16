/**
 * -------------------------------------------------------
 * Offline mock fixtures for Sniffle iOS App
 * Uses 3 Nano Banana 3 covers in mobile/assets/covers/
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import {
  AI_ARTIST_NAME,
  type GeneratedFeedResponse,
  type GeneratedJob,
  type GenerateSongPayload,
  type GenerateSongResponse,
  type Playlist,
  type Song,
} from '../types';

// Local artwork assets generated via Nano Banana 3 (resolved at bundle time)
// eslint-disable-next-line @typescript-eslint/no-require-imports
const COVER_RAINY_LOFI = require('../../assets/covers/cover-rainy-lofi.jpg');
// eslint-disable-next-line @typescript-eslint/no-require-imports
const COVER_VINYL_MIDNIGHT = require('../../assets/covers/cover-vinyl-midnight.jpg');
// eslint-disable-next-line @typescript-eslint/no-require-imports
const COVER_TOKYO_AMBIENT = require('../../assets/covers/cover-tokyo-ambient.jpg');

export const COVER_ART_ASSETS = {
  rainyLofi: COVER_RAINY_LOFI,
  vinylMidnight: COVER_VINYL_MIDNIGHT,
  tokyoAmbient: COVER_TOKYO_AMBIENT,
} as const;

const WAVE_A = [
  0.22, 0.35, 0.58, 0.44, 0.72, 0.88, 0.61, 0.48, 0.79, 0.94,
  0.66, 0.52, 0.84, 0.76, 0.42, 0.68, 0.91, 0.57, 0.49, 0.73,
  0.82, 0.62, 0.38, 0.54, 0.77, 0.65, 0.46, 0.31, 0.48, 0.29,
];

const WAVE_B = [
  0.18, 0.42, 0.64, 0.78, 0.52, 0.66, 0.89, 0.71, 0.58, 0.83,
  0.96, 0.74, 0.61, 0.45, 0.69, 0.87, 0.79, 0.63, 0.51, 0.82,
  0.76, 0.59, 0.47, 0.62, 0.71, 0.53, 0.39, 0.28, 0.34, 0.21,
];

const WAVE_C = [
  0.25, 0.38, 0.49, 0.62, 0.74, 0.68, 0.55, 0.81, 0.92, 0.85,
  0.64, 0.57, 0.72, 0.88, 0.95, 0.77, 0.63, 0.48, 0.66, 0.79,
  0.71, 0.58, 0.44, 0.52, 0.61, 0.49, 0.37, 0.41, 0.29, 0.22,
];

export const MOCK_SONGS: Song[] = [
  {
    song_id: 'song-ai-001',
    title: 'Rainy Midnight Coffee Shop',
    artist_ids: ['art-sniffle-ai'],
    artist_names: [AI_ARTIST_NAME],
    ai_generated: true,
    localCover: COVER_RAINY_LOFI,
    waveform: WAVE_A,
    weeklyGrowth: 24,
    meta: {
      duration: 45,
      release_date: '2026-12-14',
      explicit: false,
      album: 'Generated Sessions',
      genres: ['Lo-Fi', 'Ambient'],
      description: 'Warm Rhodes chords and gentle rain rendered offline by Stable Audio Open.',
      cover_art: null,
      bpm: 78,
      key: 'D minor',
      generated_for_user_id: 'mock-user',
      generation_mood: 'rainy midnight coffee shop lo-fi with warm Rhodes piano',
      generation_model: 'stable-audio-open-1.0',
    },
  },
  {
    song_id: 'song-001',
    title: 'A Calf Born in Winter',
    artist_ids: ['art-khruangbin'],
    artist_names: ['Khruangbin'],
    ai_generated: false,
    localCover: COVER_VINYL_MIDNIGHT,
    waveform: WAVE_B,
    weeklyGrowth: 19,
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
    },
  },
  {
    song_id: 'song-002',
    title: 'Feather',
    artist_ids: ['art-nujabes'],
    artist_names: ['Nujabes'],
    ai_generated: false,
    localCover: COVER_VINYL_MIDNIGHT,
    waveform: WAVE_C,
    weeklyGrowth: 21,
    meta: {
      duration: 175,
      release_date: '2005-11-11',
      explicit: false,
      album: 'Modal Soul',
      genres: ['Jazz Hop', 'Lo-Fi'],
      description: 'Crisp boom-bap percussion and mellow piano loop from Modal Soul.',
      cover_art: null,
      bpm: 90,
      key: 'F# minor',
    },
  },
  {
    song_id: 'song-003',
    title: 'Kiara',
    artist_ids: ['art-bonobo'],
    artist_names: ['Bonobo'],
    ai_generated: false,
    localCover: COVER_TOKYO_AMBIENT,
    waveform: WAVE_B,
    weeklyGrowth: 15,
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
    },
  },
  {
    song_id: 'song-ai-002',
    title: 'Warm Vinyl Study Loop',
    artist_ids: ['art-sniffle-ai'],
    artist_names: [AI_ARTIST_NAME],
    ai_generated: true,
    localCover: COVER_VINYL_MIDNIGHT,
    waveform: WAVE_A,
    weeklyGrowth: 18,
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
      generated_for_user_id: 'mock-user',
      generation_mood: 'warm dusty vinyl study beats, slow tempo',
      generation_model: 'stable-audio-open-1.0',
    },
  },
  {
    song_id: 'song-004',
    title: 'Awake',
    artist_ids: ['art-tycho'],
    artist_names: ['Tycho'],
    ai_generated: false,
    localCover: COVER_TOKYO_AMBIENT,
    waveform: WAVE_C,
    weeklyGrowth: 12,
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
    },
  },
];

export const MOCK_PLAYLISTS: Playlist[] = [
  {
    playlist_id: 'pl-late-night',
    name: 'Late Night Focus',
    description: 'Instrumental grooves and analog textures for deep work.',
    song_ids: ['song-001', 'song-002', 'song-003', 'song-004'],
    localCover: COVER_TOKYO_AMBIENT,
  },
  {
    playlist_id: 'pl-sniffle-ai',
    name: 'Sniffle AI Sessions',
    description: 'Offline lo-fi tracks generated by Stable Audio Open.',
    song_ids: ['song-ai-001', 'song-ai-002'],
    localCover: COVER_RAINY_LOFI,
  },
];

let mockJobs: GeneratedJob[] = [
  {
    job_id: 'job-mobile-001',
    status: 'processing',
    mood: 'late night train ride through Tokyo, muted trumpet lo-fi',
    duration_seconds: 45,
    error: null,
    created_at: '2026-12-15T12:45:00Z',
  },
];

let jobCounter = 2;

/**
 * -------------------------------------------------------
 * Return the bundled offline mock song catalog.
 * -------------------------------------------------------
 * @returns list of mock songs (Song[])
 * -------------------------------------------------------
 */
export function getMockSongs(): Song[] {
  return MOCK_SONGS;
}

export const MAX_GENERATED_SONGS_PER_USER = 20;

/**
 * -------------------------------------------------------
 * Return mock Sniffle AI tracks, active jobs, and remaining 20-track quota.
 * -------------------------------------------------------
 * @returns mock generated feed (GeneratedFeedResponse)
 * -------------------------------------------------------
 */
export function getMockGeneratedFeed(): GeneratedFeedResponse {
  const songs = MOCK_SONGS.filter((s) => s.ai_generated);
  const activeCount = mockJobs.filter(
    (j) => j.status === 'pending' || j.status === 'processing',
  ).length;
  return {
    songs,
    jobs: [...mockJobs],
    limit: MAX_GENERATED_SONGS_PER_USER,
    remaining: Math.max(0, MAX_GENERATED_SONGS_PER_USER - (songs.length + activeCount)),
  };
}

/**
 * -------------------------------------------------------
 * Add a pending generation job to the mock queue while enforcing the 20-track cap.
 * -------------------------------------------------------
 * @param payload - mood prompt and optional duration (GenerateSongPayload)
 * @returns created mock job response (GenerateSongResponse)
 * -------------------------------------------------------
 */
export function enqueueMockGeneration(payload: GenerateSongPayload): GenerateSongResponse {
  const completedCount = MOCK_SONGS.filter((s) => s.ai_generated).length;
  const activeCount = mockJobs.filter(
    (j) => j.status === 'pending' || j.status === 'processing',
  ).length;
  const used = completedCount + activeCount;
  if (used >= MAX_GENERATED_SONGS_PER_USER) {
    throw new Error(
      `Generation limit reached (${used}/${MAX_GENERATED_SONGS_PER_USER} tracks). You can have up to 20 AI-generated tracks per account.`,
    );
  }

  jobCounter += 1;
  const job: GeneratedJob = {
    job_id: `job-mobile-00${jobCounter}`,
    status: 'pending',
    mood: payload.mood.trim(),
    duration_seconds: payload.duration_seconds ?? null,
    error: null,
    created_at: new Date().toISOString(),
  };
  mockJobs = [job, ...mockJobs];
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
 * Reset in-memory mock generation jobs back to the initial fixture state.
 * -------------------------------------------------------
 */
export function resetMockJobsForTest(): void {
  mockJobs = [
    {
      job_id: 'job-mobile-001',
      status: 'processing',
      mood: 'late night train ride through Tokyo, muted trumpet lo-fi',
      duration_seconds: 45,
      error: null,
      created_at: '2026-12-15T12:45:00Z',
    },
  ];
}
