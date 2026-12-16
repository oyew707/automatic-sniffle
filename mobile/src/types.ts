/**
 * -------------------------------------------------------
 * Shared domain types and helpers for Sniffle iOS App
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import type { ImageSourcePropType } from 'react-native';

export interface SongMetadata {
  duration: number;
  release_date: string;
  explicit: boolean;
  album: string | null;
  genres: string[];
  description: string;
  cover_art: string | null;
  bpm?: number;
  key?: string;
  generated_for_user_id?: string | null;
  generation_mood?: string | null;
  generation_model?: string | null;
}

export interface Song {
  song_id: string;
  title: string;
  artist_ids: string[];
  artist_names: string[];
  ai_generated?: boolean;
  /** Optional bundled Nano Banana cover image for offline mock preview */
  localCover?: ImageSourcePropType;
  /** Normalized waveform bar heights (0.15..1.0) for the Now Playing scrubber */
  waveform?: number[];
  /** Optional weekly popularity delta percentage for Home "Songs of the week" */
  weeklyGrowth?: number;
  meta: SongMetadata;
}

export interface Playlist {
  playlist_id: string;
  name: string;
  description: string;
  song_ids: string[];
  localCover?: ImageSourcePropType;
}

export type GeneratedJobStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface GeneratedJob {
  job_id: string;
  status: GeneratedJobStatus;
  mood: string;
  duration_seconds?: number | null;
  error?: string | null;
  created_at?: string | null;
}

export interface GeneratedFeedResponse {
  songs: Song[];
  jobs: GeneratedJob[];
  limit?: number;
  remaining?: number;
}

export interface GenerateSongPayload {
  mood: string;
  duration_seconds?: number | null;
}

export interface GenerateSongResponse {
  job_id: string;
  status: string;
  mood: string;
  duration_seconds?: number | null;
  created_at?: string | null;
}

// Constants
export const AI_ARTIST_NAME = 'Sniffle AI';

/**
 * -------------------------------------------------------
 * Determine whether a song was produced by Sniffle's AI pipeline.
 * -------------------------------------------------------
 * @param song - Song-like object to inspect (Partial<Song> | null | undefined)
 * @returns True if the song should display the AI Generated indicator (boolean)
 * -------------------------------------------------------
 */
export function isAiGeneratedSong(
  song: (Partial<Song> & { meta?: Partial<SongMetadata> | null }) | null | undefined,
): boolean {
  return Boolean(
    song?.ai_generated ||
      song?.artist_names?.includes(AI_ARTIST_NAME) ||
      song?.meta?.generated_for_user_id,
  );
}

/**
 * -------------------------------------------------------
 * Format a duration in seconds as "m:ss".
 * -------------------------------------------------------
 * @param seconds - Elapsed or total duration in seconds (number)
 * @returns Formatted timestamp string (string)
 * -------------------------------------------------------
 */
export function formatDuration(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0:00';
  const m = Math.floor(seconds / 60);
  const s = String(Math.floor(seconds % 60)).padStart(2, '0');
  return `${m}:${s}`;
}
