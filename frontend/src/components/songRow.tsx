/**
 * -------------------------------------------------------
 * Shares song component definitions 
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { motion } from 'framer-motion';
import { Heart } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import type { PlaySource } from '../store/playerStore';
import type { Song } from '../types';

// Constants
interface SongRowProps {
  song: Song;
  index: number;
  source: PlaySource;
  allSongs: Song[];
}

/**
 * -------------------------------------------------------
 * Formats a duration in seconds to a string in the format "mm:ss"
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = String(Math.floor(seconds % 60)).padStart(2, '0');
  return `${m}:${s}`;
}

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
export function SongRow({ song, index, source, allSongs }: SongRowProps) {
  const { playSong, toggleLike, isLiked, authToken } = usePlayerStore();
  const queue = allSongs.slice(index + 1);
  const liked = isLiked(song.song_id, 'song');

  return (
    <motion.li
      className="song-row"
      whileHover="hovered"
      onClick={() => playSong(song, source, queue)}
    >
      {song.meta?.cover_art
        ? <img src={song.meta.cover_art} alt={song.title} className="song-row__thumb" />
        : <div className="song-row__thumb song-row__thumb--placeholder">♪</div>
      }
      <div className="song-row__center">
        <span className="song-row__title">{song.title}</span>
        <span className="song-row__artist">{song.artist_names?.join(', ')}</span>
      </div>
      <motion.button
        className={`song-row__like ${liked ? 'song-row__like--active' : ''}`}
        variants={{ hovered: { opacity: 1 } }}
        initial={{ opacity: 0 }}
        onClick={(e) => { e.stopPropagation(); toggleLike(authToken, song.song_id, 'song'); }}
        whileTap={{ scale: 0.8 }}
        aria-label={liked ? 'Unlike' : 'Like'}
      >
        <Heart size={15} fill={liked ? 'currentColor' : 'none'} />
      </motion.button>
      <span className="song-row__duration">
        {song.meta?.duration ? formatDuration(song.meta.duration) : '—'}
      </span>
    </motion.li>
  );
}


/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */

