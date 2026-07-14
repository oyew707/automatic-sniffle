/**
 * -------------------------------------------------------
 * [Program Description]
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
  artist_ids: string[];
  artist_names: string[] | null;
}

export interface SongMetadata {
  duration: number;
  release_date: string; // YYYY-MM-DD
  explicit: boolean;
  album: string | null; // Playlist.id
  genres: string[];
  lyrics: Record<string, unknown> | null;
  description: string;
  cover_art: string | null;
}

export interface Song {
  song_id: string;
  title: string;
  artist_ids: string[];
}

export interface Playlist {
  playlist_id: string;
  name: string;
  description: string;
  user_ids: string[];
  is_album: boolean;
}

export interface Artist {
  person_id: string;
  username: string;
  name: string;
  is_band: boolean;
}

export interface RecommendationResponse {
  recommendations: string[];
  algorithm: string;
}

export type TabKey = 'songs' | 'playlists' | 'artists';