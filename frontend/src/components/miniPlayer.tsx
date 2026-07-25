/**
 * -------------------------------------------------------
 * Mini Player — fixed bottom bar, always visible
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { motion } from 'framer-motion';
import { ChevronUp, Heart } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import { streamUrl } from '../api';
import AudioPlayer from 'react-h5-audio-player';
import 'react-h5-audio-player/lib/styles.css';

// Constants

/**
 * -------------------------------------------------------
 * Mini Player — fixed bottom bar, always visible
 * -------------------------------------------------------
 * @returns 
 * -------------------------------------------------------
 */
export function MiniPlayer() {
  const {
    currentTrack, playerOpen, setPlayerOpen,
    playNext, playPrevious, toggleLike, isLiked, setIsPlaying,
  } = usePlayerStore();

  if (!currentTrack || playerOpen) return null;

  return (
    <motion.div
      className="mini-player"
      initial={{ y: 80 }}
      animate={{ y: 0 }}
      exit={{ y: 80 }}
      transition={{ type: 'spring', stiffness: 300, damping: 30 }}
    >
      <div className="mini-player__info" onClick={() => setPlayerOpen(true)}>
        <ChevronUp size={18} className="mini-player__expand" />
        <div>
          <p className="mini-player__title">{currentTrack.title}</p>
          <p className="mini-player__artist">{currentTrack.artist_names?.join(', ')}</p>
        </div>
      </div>
      <AudioPlayer
        src={streamUrl(currentTrack.song_id)}
        autoPlay
        autoPlayAfterSrcChange
        showSkipControls
        onClickPrevious={playPrevious}
        onClickNext={playNext}
        onEnded={playNext}
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
        className="mini-player__audio"
      />
      <motion.button
        className={`fp-like-btn ${isLiked(currentTrack.song_id, 'song') ? 'fp-like-btn--active' : ''}`}
        onClick={() => toggleLike(currentTrack.song_id, 'song')}
        whileTap={{ scale: 0.8 }}
      >
        <Heart size={18} fill={isLiked(currentTrack.song_id, 'song') ? 'currentColor' : 'none'} />
      </motion.button>
    </motion.div>
  );
}