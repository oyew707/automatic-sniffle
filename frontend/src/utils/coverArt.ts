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
 * Resolve the best available cover art URL for a single song.
 * -------------------------------------------------------
 * @param song - Song object or undefined (Song | null | undefined)
 * @returns Cover art URL or null (string | null)
 * -------------------------------------------------------
 */
export function getSongCoverArt(song: Song | null | undefined): string | null {
  const cover = song?.meta?.cover_art || song?.cover_art || null;
  return cover && cover.trim().length > 0 ? cover : null;
}

/**
 * -------------------------------------------------------
 * Resolve cover art for a playlist or album, falling back to
 * the first song with cover art when the playlist has none.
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
  const explicit = playlist?.cover_art;
  if (explicit && explicit.trim().length > 0) {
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
