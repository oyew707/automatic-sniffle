/**
 * -------------------------------------------------------
 * Mini Player — fixed bottom bar, always visible
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = \"2026-12-15\"
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import { useAuth } from '@clerk/clerk-react';
import { motion } from 'framer-motion';
import { ChevronUp, Heart, Sparkles } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import { streamUrl } from '../api';
import { isAiGeneratedSong } from '../types';
import { useTrackPreload } from '../hooks/useTrackPreload';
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
    currentTrack, queue, playerOpen, setPlayerOpen,
    playNext, playPrevious, toggleLike, isLiked, isPlaying, setIsPlaying,
  } = usePlayerStore();
  const { getToken } = useAuth();
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [currentTime, setCurrentTime] = useState(0);

  useEffect(() => {
    if (!currentTrack) return;
    let cancelled = false;
    setCurrentTime(0);
    getToken().then((t) => {
      if (!cancelled) setAuthToken(t ?? null);
    }).catch(console.error);
    return () => { cancelled = true; };
  }, [currentTrack?.song_id, getToken]);

  const duration = currentTrack?.meta?.duration ?? currentTrack?.duration ?? 0;
  const shouldPreloadNext = Boolean(
    currentTrack &&
    !playerOpen &&
    queue[0] &&
    isPlaying &&
    ((duration > 0 && duration <= 45) || (duration > 45 && duration - currentTime <= 15)),
  );
  useTrackPreload(queue[0], authToken, shouldPreloadNext);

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
          <div className="mini-player__title-row">
            <p className="mini-player__title">{currentTrack.title}</p>
            {isAiGeneratedSong(currentTrack) && (
              <span className="ai-badge ai-badge--compact" aria-label="AI Generated">
                <Sparkles size={11} aria-hidden="true" />
                AI
              </span>
            )}
          </div>
          <p className="mini-player__artist">{currentTrack.artist_names?.join(', ')}</p>
        </div>
      </div>
      <AudioPlayer
        src={streamUrl(currentTrack.song_id, authToken)}
        autoPlay
        autoPlayAfterSrcChange
        showSkipControls
        onClickPrevious={playPrevious}
        onClickNext={playNext}
        onEnded={playNext}
        onPlay={() => setIsPlaying(true)}
        onPause={() => setIsPlaying(false)}
        onListen={(e) => setCurrentTime((e.target as HTMLAudioElement).currentTime)}
        listenInterval={500}
        className="mini-player__audio"
      />
      <motion.button
        className={`fp-like-btn ${isLiked(currentTrack.song_id) ? 'fp-like-btn--active' : ''}`}
        onClick={() => toggleLike(currentTrack.song_id)}
        whileTap={{ scale: 0.8 }}
        aria-label={isLiked(currentTrack.song_id) ? 'Unlike track' : 'Like track'}
      >
        <Heart size={18} fill={isLiked(currentTrack.song_id) ? 'currentColor' : 'none'} />
      </motion.button>
    </motion.div>
  );
}