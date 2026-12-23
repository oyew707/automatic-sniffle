/**
 * -------------------------------------------------------
 * Cover Art Resolution Helpers for Songs, Playlists & Albums
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

import type { Playlist, PlaylistIndexEntry, Song } from '../types';

/**
 * -------------------------------------------------------
 * Return the cover art URL only when browsers can render it
 * (ignores empty strings and internal s3:// object URIs).
 * -------------------------------------------------------
 * @param cover - Candidate cover art string (string | null | undefined)
 * @returns Renderable cover URL or null (string | null)
 * -------------------------------------------------------
 */
export function normalizeRenderableCoverArt(cover: string | null | undefined): string | null {
  if (!cover) return null;
  const trimmed = cover.trim();
  if (!trimmed || trimmed.startsWith('s3://')) {
    return null;
  }
  return trimmed;
}

/**
 * -------------------------------------------------------
 * Resolve the best available cover art URL for a single song.
 * -------------------------------------------------------
 * @param song - Song object or undefined (Song | null | undefined)
 * @returns Cover art URL or null (string | null)
 * -------------------------------------------------------
 */
export function getSongCoverArt(song: Song | null | undefined): string | null {
  return normalizeRenderableCoverArt(song?.meta?.cover_art || song?.cover_art || null);
}

/**
 * -------------------------------------------------------
 * Resolve cover art for a playlist or album, falling back to
 * the first song with renderable cover art when the playlist
 * has none (or only an internal s3:// URI).
 * -------------------------------------------------------
 * @param playlist - Playlist or playlist index entry (Playlist | PlaylistIndexEntry | null | undefined)
 * @param songs - Ordered songs belonging to the playlist or album (Song[])
 * @returns Cover art URL or null (string | null)
 * -------------------------------------------------------
 */
export function resolvePlaylistCoverArt(
  playlist: Pick<Playlist | PlaylistIndexEntry, 'cover_art'> | null | undefined,
  songs: Song[] = [],
): string | null {
  const explicit = normalizeRenderableCoverArt(playlist?.cover_art);
  if (explicit) {
    return explicit;
  }
  for (const song of songs) {
    const songCover = getSongCoverArt(song);
    if (songCover) {
      return songCover;
    }
  }
  return null;
}
