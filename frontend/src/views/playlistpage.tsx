/**
 * -------------------------------------------------------
 * Playlist Page Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Bookmark, Play, MoreHorizontal } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import { getPlaylist, getPlaylistSongs } from '../api';
import { SongRow } from '../components/songRow';
import type { Playlist, Song } from '../types';
import { useAuth } from '@clerk/clerk-react';

// Constants
interface PlaylistPageProps {
  playlistId: string;
}

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
export function PlaylistPage({ playlistId }: PlaylistPageProps) {
  const { playSong, addToQueue, isLiked, toggleLike, fetchLikedSongs, fetchLikedPlaylists } = usePlayerStore();
  const { getToken } = useAuth();

  const [playlist, setPlaylist] = useState<Playlist | null>(null);
  const [songs, setSongs] = useState<Song[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);
  let liked = isLiked(playlistId, 'playlist');
  const [authToken, setAuthToken] = useState<string | null>(null);

  useEffect(() => {
    const loadPlaylist = async () => {
      const token = await getToken();
      setAuthToken(token);
      try {
        const [pl, sgs] = await Promise.all([
          token ? getPlaylist(playlistId, token) : getPlaylist(playlistId),
          token ? getPlaylistSongs(playlistId, token) : getPlaylistSongs(playlistId)
        ]);
        setPlaylist(pl);
        setSongs(sgs);

        // Refresh liked songs and playlists to ensure the like status is up-to-date
        await fetchLikedSongs(authToken);
        await fetchLikedPlaylists(authToken);
      } catch (e) {
        console.error(e);
        setError('Failed to load playlist.');
      } finally {
        setLoading(false);
      }
    };

    loadPlaylist();
  }, [playlistId, authToken]);

  // Close menu on outside click
  useEffect(() => {
    function handler(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  function handlePlay() {
    if (!songs.length) return;
    const [first, ...rest] = songs;
    playSong(first, { kind: 'playlist', playlistId, songs }, rest);
  }

  function handleAddToQueue() {
    songs.forEach(addToQueue);
    setMenuOpen(false);
  }

  function handleShuffle() {
    if (!songs.length) return;
    const shuffled = [...songs].sort(() => Math.random() - 0.5);
    const [first, ...rest] = shuffled;
    playSong(first, { kind: 'playlist', playlistId, songs: shuffled }, rest);
    setMenuOpen(false);
  }

  function handleToggleLike() {
    toggleLike(authToken, playlistId, 'playlist');
  }

  const year = playlist
    ? new Date().getFullYear()   // swap for real created_at if the API returns it
    : null;

  const source = { kind: 'playlist' as const, playlistId, songs };

  if (loading) return (
    <div className="pg-loading">
      <div className="pg-spinner" />
    </div>
  );

  if (error || !playlist) return (
    <p className="pg-error">{error ?? 'Playlist not found.'}</p>
  );

  return (
    <div className="pl-page">
      {/* Hero */}
      <div className="pl-hero">
        <motion.div
          className="pl-hero__art-wrap"
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.35 }}
        >
          {playlist.cover_art
            ? <img src={playlist.cover_art} alt={playlist.name} className="pl-hero__art" />
            : <div className="pl-hero__art pl-hero__art--placeholder">♪</div>
          }
        </motion.div>

        <motion.div
          className="pl-hero__info"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.05 }}
        >
          <p className="pl-hero__type">{playlist.is_album ? 'Album' : 'Playlist'} · {year}</p>
          <h1 className="pl-hero__title">{playlist.name}</h1>
          {playlist.description && (
            <p className="pl-hero__desc">{playlist.description}</p>
          )}

          <div className="pl-hero__controls">
            <button 
              className={`pl-ctrl pl-ctrl--bookmark ${liked ? 'pl-ctrl--bookmark--active' : ''}`} 
              aria-label="Bookmark"
              onClick={handleToggleLike}
            >
              <Bookmark size={20} fill={liked ? "currentColor" : "none"} />
            </button>

            <motion.button
              className="pl-ctrl pl-ctrl--play"
              onClick={handlePlay}
              whileTap={{ scale: 0.92 }}
              aria-label="Play playlist"
            >
              <Play size={22} fill="currentColor" />
            </motion.button>

            <div className="pl-meatball-wrap" ref={menuRef}>
              <button
                className="pl-ctrl pl-ctrl--menu"
                onClick={() => setMenuOpen(v => !v)}
                aria-label="More options"
              >
                <MoreHorizontal size={20} />
              </button>

              <AnimatePresence>
                {menuOpen && (
                  <motion.div
                    className="pl-dropdown"
                    initial={{ opacity: 0, scale: 0.93, y: -6 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.93, y: -6 }}
                    transition={{ duration: 0.15 }}
                  >
                    <button className="pl-dropdown__item" onClick={handleAddToQueue}>Add to Queue</button>
                    <button className="pl-dropdown__item" onClick={handleShuffle}>Shuffle</button>
                    <button
                      className="pl-dropdown__item"
                      onClick={() => { setMenuOpen(false); document.getElementById('pl-song-list')?.scrollIntoView({ behavior: 'smooth' }); }}
                    >
                      Find in Playlist
                    </button>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>
        </motion.div>
      </div>

      {/* Song list */}
      <div className="pl-songs" id="pl-song-list">
        <ul className="song-list">
          {songs.map((song, i) => (
            <SongRow key={song.song_id} song={song} index={i} source={source} allSongs={songs} />
          ))}
        </ul>
        {songs.length === 0 && <p className="pg-empty">No songs in this playlist yet.</p>}
      </div>
    </div>
  );
}
