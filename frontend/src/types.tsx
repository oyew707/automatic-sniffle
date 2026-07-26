/**
 * -------------------------------------------------------
 * Type definitions for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

export interface SongIndexEntry {
  song_id: string;
  title: string;
  artist_ids?: string[];
  artist_names?: string[] | null;
}

export interface SongMetadata {
  duration: number;
  release_date: string; // YYYY-MM-DD
  explicit: boolean;
  album: string | null; // Playlist.id
  genres: string[];
  lyrics?: { timestamped: LyricLine[], text: string } | null;
  description: string;
  cover_art: string | null;
}

export interface Song extends SongIndexEntry {
  meta: SongMetadata;
}

export interface PlaylistIndexEntry {
  playlist_id: string;
  name: string;
  user_ids: string[];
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
  end?: number; // optional if we want to keep compatibility
}

export interface TrendingResponse {
  id: string;
  name: string;
  count: number;
  cover_art?: string;
}