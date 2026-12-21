/**
 * -------------------------------------------------------
 * Type definitions for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

export interface SongIndexEntry {
  song_id: string;
  title: string;
  artist_ids?: string[];
  artist_names?: string[] | null;
  cover_art?: string | null;
  duration?: number;
  genres?: string[];
  ai_generated?: boolean;
  generated_for_user_id?: string | null;
}

export interface SongMetadata {
  duration: number;
  release_date: string; // YYYY-MM-DD
  explicit: boolean;
  album: string | null; // Playlist.id
  genres: string[];
  lyrics?: { chunks?: LyricLine[]; timestamped?: LyricLine[]; text: string } | null;
  description: string;
  cover_art: string | null;
  bpm?: number;
  key?: string;
  sampling_rate?: number;
  generated_for_user_id?: string | null;
  generation_mood?: string | null;
  generation_model?: string | null;
}

export interface Song extends SongIndexEntry {
  meta: SongMetadata;
}

export interface PlaylistIndexEntry {
  playlist_id: string;
  name: string;
  user_ids: string[];
  cover_art?: string | null;
  is_album?: boolean;
}
export interface Playlist extends PlaylistIndexEntry {
  description: string;
  cover_art?: string | null;
  is_album: boolean;
}

export interface ArtistIndexEntry {
  person_id: string;
  name: string;
}
export interface Artist extends ArtistIndexEntry {
  username: string;
  cover_art?: string | null;
  is_band: boolean;
}

export interface RecommendationResponse {
  recommendations: string[];
  algorithm: string;
}

export type HeaderItemType = 'songs' | 'playlists' | 'artists';

export interface CreatePlaylistPayload {
  playlist_name: string;
  description: string;
  public: boolean;
}

export interface UpdatePlaylistPayload {
  name?: string;
  description?: string;
  public?: boolean;
  user_ids?: string[];
}

export interface AddSongsToPlaylistPayload {
  song_id: string;
  position?: string; // Optional position to insert songs at
}

export interface MoveSongInPlaylistPayload {
  song_id: string;
  before_song_id: string;
  after_song_id: string;
}

export interface LyricLine {
  start: number;
  text: string;
  end?: number;
  time?: number;
}

export interface TrendingResponse {
  id: string;
  name: string;
  count: number;
  cover_art?: string;
}

// ── Phase 2: AI generation ──────────────────────────────────────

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

// ── Phase 2: Admin catalog ──────────────────────────────────────

/** Enrichment task names produced by the backend queue (app/queue/sniffle_tasks.py). */
export type EnrichmentTask = 'get_embedding' | 'get_genre' | 'get_lyrics' | 'get_audio_features';

/** One row of GET /api/admin/songs. */
export interface AdminSongRecord {
  song_id: string;
  title: string;
  artist_ids: string[];
  artist_names: string[];
  cover_art?: string | null;
  duration?: number;
  genres?: string[];
  ai_generated: boolean;
  meta: SongMetadata;
  has_embedding: boolean;
  has_genres: boolean;
  has_lyrics: boolean;
  has_audio_features: boolean;
  /** Not sent by the backend today; derive with `missingTasksFor()` when absent. */
  missing_tasks?: string[];
  pending_tasks: string[];
  created_at?: string | null;
  updated_at?: string | null;
}

export interface UploadProgress {
  loaded: number;
  total: number;
  percent: number;
}

export interface AdminUploadResult {
  song: Song;
  enqueued_tasks: string[];
}

export interface AdminBatchUploadResult {
  succeeded: Array<{ filename: string; song: Song; enqueued_tasks: string[] }>;
  failed: Array<{ filename: string; error: string }>;
}

export interface AdminScanMissingResult {
  songs_scanned: number;
  jobs_enqueued: number;
  by_task: Record<string, number>;
}

export interface AdminUpdateSongPayload {
  title?: string;
  /** Artist display names; the backend looks up or creates each artist. */
  artists?: string[];
  album?: string | null;
  release_date?: string;
  explicit?: boolean;
  genres?: string[];
  description?: string | null;
  cover_art?: string | null;
}

export interface AdminDeleteResult {
  deleted: boolean;
  song_id: string;
  deleted_s3_keys: string[];
  s3_warnings?: string[];
}

export interface AdminRequeueResult {
  song_id: string;
  enqueued_tasks: string[];
}

export interface AdminMeResponse {
  is_admin: boolean;
  user_id: string;
}

export const AI_ARTIST_NAME = 'Sniffle AI';

/**
 * -------------------------------------------------------
 * True when a song came from Sniffle's AI generation pipeline
 * -------------------------------------------------------
 * @param song - Any song-like object (index entry, full song, admin record)
 * @returns Whether the song should carry the "AI Generated" indicator
 * -------------------------------------------------------
 */
export function isAiGeneratedSong(
  song: (Partial<SongIndexEntry> & { meta?: Partial<SongMetadata> | null }) | null | undefined,
): boolean {
  return Boolean(
    song?.ai_generated ||
    song?.artist_names?.includes(AI_ARTIST_NAME) ||
    song?.meta?.generated_for_user_id,
  );
}

/**
 * -------------------------------------------------------
 * Derive missing enrichment tasks from an AdminSongRecord when the server
 * omits an explicit missing_tasks array.
 * -------------------------------------------------------
 * @param record - Catalog admin song record (AdminSongRecord)
 * @returns List of missing enrichment task names (EnrichmentTask[])
 * -------------------------------------------------------
 */
export function missingTasksFor(record: AdminSongRecord): EnrichmentTask[] {
  if (Array.isArray(record.missing_tasks)) {
    return record.missing_tasks as EnrichmentTask[];
  }
  const missing: EnrichmentTask[] = [];
  if (!record.has_embedding) missing.push('get_embedding');
  if (!record.has_genres) missing.push('get_genre');
  if (!record.has_lyrics) missing.push('get_lyrics');
  if (!record.has_audio_features) missing.push('get_audio_features');
  return missing;
}
