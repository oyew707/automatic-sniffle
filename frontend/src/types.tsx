/**
 * -------------------------------------------------------
 * Type definitions for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

export interface ArtistIndexEntry {
  person_id: string;
  name: string;
}
export interface PlaylistIndexEntry {
  playlist_id: string;
  name: string;
}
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
  lyrics?: { chunks: LyricLine[], text: string } | null;
  description: string;
  cover_art: string | null;
}

export interface Song extends SongIndexEntry {
  meta: SongMetadata;
}

export interface PlaylistIndexEntry {
  playlist_id: string;
  name: string;
}
export interface Playlist extends PlaylistIndexEntry {
  description: string;
  cover_art?: string | null;
  user_ids: string[];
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

export type TabKey = 'songs' | 'playlists' | 'artists';

export interface CreatePlaylistPayload {
  name: string;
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
  time: number; 
  text: string 
}