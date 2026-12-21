/**
 * -------------------------------------------------------
 * Playlist / Album Page Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-21"
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useMemo, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Bookmark,
  Play,
  MoreHorizontal,
  Shuffle,
  ChevronDown,
  ChevronUp,
  Search,
  Disc3,
} from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import { getPlaylist, getPlaylistSongs } from '../api';
import { SongRow } from '../components/songRow';
import { resolvePlaylistCoverArt } from '../utils/coverArt';
import type { Playlist, Song } from '../types';
import { useAuth } from '@clerk/clerk-react';

// Constants
interface PlaylistPageProps {
  playlistId: string;
}

const INITIAL_TRACKS_SHOWN = 10;

function formatTotalRuntime(songs: Song[]): string {
  const totalSec = songs.reduce((acc, s) => acc + (s.meta?.duration ?? s.duration ?? 0), 0);
  if (totalSec <= 0) return '';
  const hours = Math.floor(totalSec / 3600);
  const mins = Math.max(1, Math.round((totalSec % 3600) / 60));
  if (hours > 0) return `${hours} hr ${mins} min`;
  return `${mins} min`;
}

/**
 * -------------------------------------------------------
 * Playlist / Album Page — Sticky hero with first-song cover
 * fallback, quick actions, and collapsible/expandable tracklist
 * -------------------------------------------------------
 * @param playlistId The ID of the playlist or album to display
 * @returns The playlist page component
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
  const [tracksCollapsed, setTracksCollapsed] = useState(false);
  const [showAllTracks, setShowAllTracks] = useState(false);
  const [filterOpen, setFilterOpen] = useState(false);
  const [filterQuery, setFilterQuery] = useState('');
  const menuRef = useRef<HTMLDivElement>(null);
  const filterInputRef = useRef<HTMLInputElement>(null);
  const liked = isLiked(playlistId, 'playlist');
  const [authToken, setAuthToken] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setTracksCollapsed(false);
    setShowAllTracks(false);
    setFilterOpen(false);
    setFilterQuery('');

    const loadPlaylist = async () => {
      const token = await getToken();
      if (cancelled) return;
      setAuthToken(token);
      try {
        const [pl, sgs] = await Promise.all([
          token ? getPlaylist(playlistId, token) : getPlaylist(playlistId),
          token ? getPlaylistSongs(playlistId, token) : getPlaylistSongs(playlistId),
        ]);
        if (cancelled) return;
        setPlaylist(pl);
        setSongs(sgs);

        if (token) {
          await Promise.all([
            fetchLikedSongs(token),
            fetchLikedPlaylists(token),
          ]);
        }
      } catch (e) {
        if (!cancelled) {
          console.error(e);
          setError('Failed to load playlist.');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    loadPlaylist();
    return () => { cancelled = true; };
  }, [playlistId, getToken, fetchLikedSongs, fetchLikedPlaylists]);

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

  const resolvedCover = useMemo(
    () => resolvePlaylistCoverArt(playlist, songs),
    [playlist, songs],
  );

  const filteredSongs = useMemo(() => {
    const q = filterQuery.trim().toLowerCase();
    if (!q) return songs;
    return songs.filter((s) =>
      s.title.toLowerCase().includes(q) ||
      (s.artist_names ?? []).some((a) => a.toLowerCase().includes(q)),
    );
  }, [songs, filterQuery]);

  const visibleSongs = useMemo(() => {
    if (showAllTracks || filterQuery.trim().length > 0) return filteredSongs;
    return filteredSongs.slice(0, INITIAL_TRACKS_SHOWN);
  }, [filteredSongs, showAllTracks, filterQuery]);

  const runtimeLabel = useMemo(() => formatTotalRuntime(songs), [songs]);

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

  function handleOpenFilter() {
    setMenuOpen(false);
    setTracksCollapsed(false);
    setFilterOpen(true);
    window.setTimeout(() => {
      filterInputRef.current?.focus();
    }, 50);
  }

  const source = { kind: 'playlist' as const, playlistId, songs };

  if (loading) return (
    <div className="pg-loading">
      <div className="pg-spinner" />
    </div>
  );

  if (error || !playlist) return (
    <p className="pg-error">{error ?? 'Playlist not found.'}</p>
  );

  const hasMoreTracks = !filterQuery.trim() && filteredSongs.length > INITIAL_TRACKS_SHOWN;

  return (
    <div className="pl-page">
      {/* Hero */}
      <div className="pl-hero">
        {resolvedCover && (
          <div
            className="pl-hero__ambient"
            style={{ backgroundImage: `url(${resolvedCover})` }}
            aria-hidden="true"
          />
        )}
        <motion.div
          className="pl-hero__art-wrap"
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.24 }}
        >
          {resolvedCover ? (
            <img src={resolvedCover} alt={playlist.name} className="pl-hero__art" />
          ) : (
            <div className="pl-hero__art pl-hero__art--placeholder" aria-hidden="true">
              <Disc3 size={48} />
            </div>
          )}
        </motion.div>

        <motion.div
          className="pl-hero__info"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.24, delay: 0.04 }}
        >
          <p className="pl-hero__type">
            {playlist.is_album ? 'Album' : 'Playlist'} · {songs.length} {songs.length === 1 ? 'song' : 'songs'}
            {runtimeLabel ? ` · ${runtimeLabel}` : ''}
          </p>
          <h1 className="pl-hero__title">{playlist.name}</h1>
          {playlist.description && (
            <p className="pl-hero__desc">{playlist.description}</p>
          )}

          <div className="pl-hero__controls">
            <motion.button
              type="button"
              className="pl-ctrl pl-ctrl--play"
              onClick={handlePlay}
              whileTap={{ scale: 0.94 }}
              disabled={songs.length === 0}
              aria-label="Play playlist"
            >
              <Play size={20} fill="currentColor" aria-hidden="true" />
            </motion.button>

            <motion.button
              type="button"
              className="pl-ctrl pl-ctrl--secondary"
              onClick={handleShuffle}
              whileTap={{ scale: 0.94 }}
              disabled={songs.length === 0}
              aria-label="Shuffle playlist"
              title="Shuffle"
            >
              <Shuffle size={18} aria-hidden="true" />
            </motion.button>

            <button
              type="button"
              className={`pl-ctrl pl-ctrl--bookmark ${liked ? 'pl-ctrl--bookmark--active' : ''}`}
              aria-label={liked ? 'Remove bookmark' : 'Bookmark'}
              title={liked ? 'Saved to Library' : 'Save to Library'}
              onClick={handleToggleLike}
            >
              <Bookmark size={19} fill={liked ? 'currentColor' : 'none'} aria-hidden="true" />
            </button>

            <div className="pl-meatball-wrap" ref={menuRef}>
              <button
                type="button"
                className="pl-ctrl pl-ctrl--menu"
                onClick={() => setMenuOpen((v) => !v)}
                aria-label="More options"
                aria-expanded={menuOpen}
              >
                <MoreHorizontal size={20} aria-hidden="true" />
              </button>

              <AnimatePresence>
                {menuOpen && (
                  <motion.div
                    className="pl-dropdown"
                    initial={{ opacity: 0, scale: 0.95, y: -4 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    exit={{ opacity: 0, scale: 0.95, y: -4 }}
                    transition={{ duration: 0.14 }}
                  >
                    <button type="button" className="pl-dropdown__item" onClick={handleAddToQueue}>Add to Queue</button>
                    <button type="button" className="pl-dropdown__item" onClick={handleShuffle}>Shuffle</button>
                    <button type="button" className="pl-dropdown__item" onClick={handleOpenFilter}>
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
        <div className="section-bar">
          <div className="section-bar__left">
            <h2 className="section-bar__title">Tracks</h2>
            <span className="section-bar__count">{filteredSongs.length}</span>
          </div>
          <div className="section-bar__right">
            {songs.length > 6 && (
              <button
                type="button"
                className="collapse-btn"
                aria-label="Filter tracks"
                onClick={() => {
                  if (filterOpen) {
                    setFilterOpen(false);
                    setFilterQuery('');
                  } else {
                    handleOpenFilter();
                  }
                }}
              >
                <Search size={14} aria-hidden="true" />
                {filterOpen ? 'Close' : 'Filter'}
              </button>
            )}
            {songs.length > 0 && (
              <button
                type="button"
                className="collapse-btn"
                aria-expanded={!tracksCollapsed}
                onClick={() => setTracksCollapsed((prev) => !prev)}
              >
                {tracksCollapsed ? (
                  <>Expand <ChevronDown size={15} aria-hidden="true" /></>
                ) : (
                  <>Collapse <ChevronUp size={15} aria-hidden="true" /></>
                )}
              </button>
            )}
          </div>
        </div>

        {filterOpen && !tracksCollapsed && (
          <div className="pl-filter-wrap">
            <Search size={15} className="lib-filter__icon" aria-hidden="true" />
            <input
              ref={filterInputRef}
              type="search"
              className="lib-filter__input"
              placeholder="Filter tracks by title or artist…"
              aria-label="Filter tracks in playlist"
              value={filterQuery}
              onChange={(e) => setFilterQuery(e.target.value)}
            />
          </div>
        )}

        {!tracksCollapsed && (
          <>
            <ul className="song-list">
              {visibleSongs.map((song, i) => (
                <SongRow key={song.song_id} song={song} index={i} source={source} allSongs={filteredSongs} />
              ))}
            </ul>
            {filteredSongs.length === 0 && (
              <p className="pg-empty">
                {filterQuery.trim()
                  ? `No tracks matching "${filterQuery.trim()}".`
                  : 'No songs in this playlist yet.'}
              </p>
            )}
            {hasMoreTracks && (
              <div className="show-more-wrap">
                <button
                  type="button"
                  className="show-more-btn"
                  onClick={() => setShowAllTracks((prev) => !prev)}
                >
                  {showAllTracks ? (
                    <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                  ) : (
                    <>Show all {filteredSongs.length} songs <ChevronDown size={15} aria-hidden="true" /></>
                  )}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
