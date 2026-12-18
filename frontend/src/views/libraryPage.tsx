/**
 * -------------------------------------------------------
 * Library View — Playlists / Liked Songs / Liked Playlists
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useAuth, SignedIn, SignedOut } from "@clerk/clerk-react";
import { useCallback, useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Trash2, Sparkles, Clock, AlertCircle, RefreshCw } from 'lucide-react';
import { usePlayerStore, type LibraryTab } from '../store/playerStore';
import {
  getPlaylistIndex, createPlaylist, deletePlaylist,
  getSong, getPlaylist, getGeneratedFeed,
} from '../api';
import { USE_MOCK_DATA } from '../env';
import { SongRow } from '../components/songRow';
import type { GeneratedJob, PlaylistIndexEntry, Song } from '../types';
import type { HeaderItem } from '../components/header';

// Constants
const TABS: { key: LibraryTab; label: string }[] = [
  { key: 'playlists', label: 'Playlists' },
  { key: 'liked', label: 'Liked Songs' },
  { key: 'liked-playlists', label: 'Liked Playlists' },
  { key: 'generated',       label: 'Generated' },
];

interface InputProps {
  onSelectItem?: (item: HeaderItem) => void;
}

/**
 * -------------------------------------------------------
 * Library Page — Playlists / Liked Songs / Liked Playlists / Generated
 * -------------------------------------------------------
 * @param props - Optional item selection callback (InputProps)
 * @returns The rendered LibraryPage component
 * -------------------------------------------------------
 */
export function LibraryPage({ onSelectItem }: InputProps = {}) {
  const { libraryTab, setLibraryTab } = usePlayerStore();

  return (
    <motion.div
      className="view library-view"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
    >
      <h1 className="section-title" style={{ fontSize: '1.75rem', marginBottom: '1.5rem' }}>
        Your Library
      </h1>
      <div className="lib-tabs">
        {TABS.map((t) => (
          <button
            key={t.key}
            className={`lib-tab ${libraryTab === t.key ? 'lib-tab--active' : ''}`}
            onClick={() => setLibraryTab(t.key)}
          >
            {t.label}
            {libraryTab === t.key && (
              <motion.div layoutId="lib-underline" className="lib-tab__underline" />
            )}
          </button>
        ))}
      </div>

      {USE_MOCK_DATA ? (
        <div key={libraryTab}>
          {libraryTab === 'playlists'       && <PlaylistsPanel onSelectItem={onSelectItem} />}
          {libraryTab === 'liked'           && <LikedSongsPanel onSelectItem={onSelectItem} />}
          {libraryTab === 'liked-playlists' && <LikedPlaylistsPanel onSelectItem={onSelectItem} />}
          {libraryTab === 'generated'       && <GeneratedSongsPanel />}
        </div>
      ) : (
        <>
          <SignedIn>
            <AnimatePresence mode="wait">
              <motion.div
                key={libraryTab}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                transition={{ duration: 0.2 }}
              >
                {libraryTab === 'playlists'       && <PlaylistsPanel onSelectItem={onSelectItem} />}
                {libraryTab === 'liked'           && <LikedSongsPanel onSelectItem={onSelectItem} />}
                {libraryTab === 'liked-playlists' && <LikedPlaylistsPanel onSelectItem={onSelectItem} />}
                {libraryTab === 'generated'       && <GeneratedSongsPanel />}
              </motion.div>
            </AnimatePresence>
          </SignedIn>
          <SignedOut>
            <div className="auth-prompt">
              <h2>Please sign in to access your library</h2>
            </div>
          </SignedOut>
        </>
      )}
    </motion.div>
  );
}

/**
 * -------------------------------------------------------
 * Playlists Panel
 * -------------------------------------------------------
 * @param onSelectItem - Function to handle item selection
 * @returns JSX.Element representing the playlists panel
 * -------------------------------------------------------
 */
function PlaylistsPanel({ onSelectItem }: InputProps) {
  const [playlists, setPlaylists] = useState<PlaylistIndexEntry[]>([]);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState('');
  const { getToken } = useAuth();

  const reload = () => getToken().then((t) => getPlaylistIndex(t ?? '')).then(setPlaylists).catch(console.error);
  useEffect(() => { reload(); }, []);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    const token = await getToken();
    if (!token) {
      alert("Please sign in to perform this action.");
      return;
    }
    await createPlaylist({ playlist_name: newName.trim(), description: '', public: false }, token);
    setNewName(''); setCreating(false);
    reload();
  };

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    const token = await getToken();
    if (!token) {
      alert("Please sign in to perform this action.");
      return;
    }
    await deletePlaylist(id, token);
    reload();
  };

  return (
    <div className="lib-panel">
      <div className="lib-panel__actions">
        {creating ? (
          <div className="lib-create-row">
            <input
              className="lib-create-input"
              placeholder="Playlist name…"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
              autoFocus
            />
            <button className="lib-btn lib-btn--primary" onClick={handleCreate}>Create</button>
            <button className="lib-btn" onClick={() => setCreating(false)}>Cancel</button>
          </div>
        ) : (
          <button className="lib-btn lib-btn--primary" onClick={() => setCreating(true)}>
            <Plus size={16} /> New Playlist
          </button>
        )}
      </div>
      <ul className="lib-list">
        {playlists.map((p) => (
          <motion.li
            key={p.playlist_id}
            className="lib-list__item"
            whileHover={{ backgroundColor: 'rgba(255,255,255,0.06)' }}
            onClick={() => onSelectItem?.({ id: p.playlist_id, name: p.name, type: 'playlists' })}
          >
            <div className="result-thumb">▶</div>
            <span className="lib-list__name">{p.name}</span>
            <button
              className="lib-list__delete"
              onClick={(e) => handleDelete(p.playlist_id, e)}
              title="Delete playlist"
            >
              <Trash2 size={16} />
            </button>
          </motion.li>
        ))}
      </ul>
    </div>
  );
}

/**
 * -------------------------------------------------------
 * Liked Songs Panel
 * -------------------------------------------------------
 * @param onSelectItem - Function to handle item selection
 * @returns JSX.Element representing the liked songs panel
 * -------------------------------------------------------
 */
function LikedSongsPanel({ onSelectItem }: InputProps) {
  const { likedSongIds, toggleLike } = usePlayerStore();
  const { getToken } = useAuth();
  const ids = [...likedSongIds];
  const [songs, setSongs] = useState<{ id: string; name: string, cover_art: string }[]>([]);
  const [authToken, setAuthToken] = useState<string | null>(null);

  useEffect(() => {
    getToken().then((token) => {
      if (token) {
        setAuthToken(token);
      }
    });
  }, [getToken]);

  useEffect(() => {
    if (!ids.length) return;
    const fetchSongs = async () => {
      try {
        // TODO: Consider batching requests or using a single endpoint to fetch multiple songs to reduce the number of API calls.
        const songPromises = ids.map((id) => getSong(id));
        const songData = await Promise.all(songPromises);
        setSongs(songData.map((s) => ({ id: s.song_id, name: s.title, cover_art: s.meta.cover_art ?? '' })));
      } catch (error) {
        console.error("Error fetching liked songs:", error);
      }
    };
    fetchSongs();
  }, []);

  if (!ids.length) return <p className="section-placeholder">No liked songs yet. Hit ♥ on any track!</p>;

  return (
    <div className="lib-panel">
      <ul className="lib-list">
        {songs.map((song: { id: string; name: string, cover_art: string }) => (
          <motion.li
            key={song.id}
            className="lib-list__item"
            whileHover={{ backgroundColor: 'rgba(255,255,255,0.06)' }}
            onClick={() => onSelectItem?.({ id: song.id, name: song.name, type: 'songs' })}
          >
            {song.cover_art
              ? <img src={song.cover_art} alt={song.name} className="result-thumb" />
              : <img src={song.cover_art} alt={song.name} className="result-thumb" />
            }
            <span className="lib-list__name">{song.name}</span>
            <button className="lib-list__delete" onClick={() => toggleLike(authToken, song.id, 'song')}>
              <Trash2 size={16} />
            </button>
          </motion.li>
        ))}
      </ul>
    </div>
  );
}

/**
 * -------------------------------------------------------
 * Liked Playlists Panel
 * -------------------------------------------------------
 * @param onSelectItem - Function to handle item selection
 * @returns JSX.Element representing the liked playlists panel
 * -------------------------------------------------------
 */
function LikedPlaylistsPanel({ onSelectItem }: InputProps) {
  const { likedPlaylistIds, toggleLike } = usePlayerStore();
  const { getToken } = useAuth();
  const ids = [...likedPlaylistIds];
  const [playlists, setPlaylists] = useState<{ id: string; name: string, cover_art: string }[]>([]);
  const [authToken, setAuthToken] = useState<string | null>(null);

  useEffect(() => {
    getToken().then((token) => {
      if (token) {
        setAuthToken(token);
      }
    });
  }, [getToken]);

  useEffect(() => {
    const fetchPlaylists = async () => {
      if (!authToken) return;
      try {
        // TODO: Consider batching requests or using a single endpoint to fetch multiple playlists to reduce the number of API calls.
        const playlistPromises = ids.map((id) => getPlaylist(id, authToken));
        const playlistData = await Promise.all(playlistPromises);
        setPlaylists(playlistData.map((p) => ({ id: p?.playlist_id ?? '', name: p?.name ?? '', cover_art: p?.cover_art ?? '' })));
      } catch (error) {
        console.error("Error fetching liked playlists:", error);
      }
    };
    fetchPlaylists();
  }, []);

  if (!ids.length) return <p className="section-placeholder">No liked playlists yet. Hit ♥ on any playlist!</p>;

  return (
    <div className="lib-panel">
      <ul className="lib-list">
        {playlists.map((playlist) => (
          <motion.li
            key={playlist.id}
            className="lib-list__item"
            whileHover={{ backgroundColor: 'rgba(255,255,255,0.06)' }}
            onClick={() => onSelectItem?.({ id: playlist.id, name: playlist.name, type: 'playlists' })}
          >
            {playlist.cover_art
              ? <img src={playlist.cover_art} alt={playlist.name} className="result-thumb" />
              : <img src={playlist.cover_art} alt={playlist.name} className="result-thumb" />
            }
            <span className="lib-list__name">{playlist.name}</span>
            <button className="lib-list__delete" onClick={() => toggleLike(authToken, playlist.id, 'playlist')}>
              <Trash2 size={16} />
            </button>
          </motion.li>
        ))}
      </ul>
    </div>
  );
}

const JOB_STATUS_LABELS: Record<GeneratedJob['status'], string> = {
  pending: 'Queued',
  processing: 'Generating',
  completed: 'Completed',
  failed: 'Failed',
};

/**
 * -------------------------------------------------------
 * Generated Songs Panel — displays active generation jobs,
 * completed Sniffle AI tracks, and remaining generation quota.
 * -------------------------------------------------------
 * @returns The rendered GeneratedSongsPanel component (JSX.Element)
 * -------------------------------------------------------
 */
function GeneratedSongsPanel() {
  const { getToken } = useAuth();
  const { setActivePage } = usePlayerStore();
  const [songs, setSongs] = useState<Song[]>([]);
  const [jobs, setJobs] = useState<GeneratedJob[]>([]);
  const [quota, setQuota] = useState<{ limit: number; remaining: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadFeed = useCallback(async () => {
    try {
      const token = USE_MOCK_DATA ? 'mock-token' : await getToken();
      if (!token) {
        setError('Sign in to view your generated tracks.');
        setLoading(false);
        return;
      }
      const feed = await getGeneratedFeed(token);
      setSongs(feed.songs ?? []);
      setJobs(feed.jobs ?? []);
      if (typeof feed.limit === 'number' && typeof feed.remaining === 'number') {
        setQuota({ limit: feed.limit, remaining: feed.remaining });
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load generated tracks.');
    } finally {
      setLoading(false);
    }
  }, [getToken]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const hasActiveJobs = jobs.some((j) => j.status === 'pending' || j.status === 'processing');

  useEffect(() => {
    if (!hasActiveJobs) return;
    const id = window.setInterval(() => {
      loadFeed();
    }, 10_000);
    return () => window.clearInterval(id);
  }, [hasActiveJobs, loadFeed]);

  if (loading) {
    return (
      <div className="lib-panel" aria-busy="true" aria-label="Loading generated tracks">
        <div className="skeleton-row" />
        <div className="skeleton-row" />
        <div className="skeleton-row" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="lib-panel">
        <div className="ai-feedback ai-feedback--error" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          <span className="ai-feedback__text">{error}</span>
          <button type="button" className="lib-btn" onClick={() => { setLoading(true); loadFeed(); }}>
            <RefreshCw size={14} aria-hidden="true" /> Retry
          </button>
        </div>
      </div>
    );
  }

  if (songs.length === 0 && jobs.length === 0) {
    return (
      <div className="gen-empty">
        <Sparkles size={24} className="gen-empty__icon" aria-hidden="true" />
        <h2 className="gen-empty__title">No generated tracks yet</h2>
        <p className="gen-empty__copy">
          Describe a mood on Explore and Stable Audio will render an offline lo-fi track for your library.
        </p>
        <button
          type="button"
          className="lib-btn lib-btn--primary"
          onClick={() => setActivePage({ kind: 'view', view: 'explore' })}
        >
          Generate a Lo-Fi Track
        </button>
      </div>
    );
  }

  return (
    <div className="lib-panel gen-panel">
      {quota && (
        <p className="admin-header__summary">
          {quota.limit - quota.remaining} / {quota.limit} generated tracks used
        </p>
      )}
      {jobs.length > 0 && (
        <section className="gen-section">
          <h2 className="gen-section__title">Active Queue</h2>
          <ul className="gen-job-list">
            {jobs.map((job) => (
              <li key={job.job_id} className="gen-job-row">
                <div className="gen-job-row__main">
                  <span className="gen-job-row__mood">{job.mood}</span>
                  {job.error && (
                    <span className="gen-job-row__error">{job.error}</span>
                  )}
                </div>
                {job.duration_seconds ? (
                  <span className="gen-job-row__dur">{job.duration_seconds}s</span>
                ) : null}
                <span className={`gen-status gen-status--${job.status}`}>
                  {job.status === 'failed'
                    ? <AlertCircle size={13} aria-hidden="true" />
                    : <Clock size={13} aria-hidden="true" />
                  }
                  {JOB_STATUS_LABELS[job.status]}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      {songs.length > 0 && (
        <section className="gen-section">
          <h2 className="gen-section__title">Completed Tracks</h2>
          <ul className="song-list">
            {songs.map((song, idx) => (
              <SongRow
                key={song.song_id}
                song={song}
                index={idx}
                source={{ kind: 'catalog' }}
                allSongs={songs}
              />
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
