/**
 * -------------------------------------------------------
 * Library View — Playlists / Liked Songs / Liked Playlists / Generated
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-21"
 * -------------------------------------------------------
 */

// Imports
import { useAuth, SignedIn, SignedOut } from "@clerk/clerk-react";
import { useCallback, useEffect, useMemo, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Plus,
  Trash2,
  Sparkles,
  Clock,
  AlertCircle,
  RefreshCw,
  ChevronDown,
  ChevronUp,
  Play,
  Disc3,
  Music,
  Search,
} from 'lucide-react';
import { usePlayerStore, type LibraryTab } from '../store/playerStore';
import {
  getPlaylistIndex, createPlaylist, deletePlaylist,
  getSong, getPlaylist, getPlaylistSongs, getGeneratedFeed,
} from '../api';
import { USE_MOCK_DATA } from '../env';
import { SongRow } from '../components/songRow';
import { getSongCoverArt, resolvePlaylistCoverArt } from '../utils/coverArt';
import type { GeneratedJob, PlaylistIndexEntry, Song } from '../types';
import type { HeaderItem } from '../components/header';

// Constants
const TABS: { key: LibraryTab; label: string }[] = [
  { key: 'playlists', label: 'Playlists' },
  { key: 'liked', label: 'Liked Songs' },
  { key: 'liked-playlists', label: 'Liked Playlists' },
  { key: 'generated',       label: 'Generated' },
];

const INITIAL_GRID_COUNT = 12;
const INITIAL_LIST_COUNT = 10;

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
      transition={{ duration: 0.16 }}
    >
      <header className="page-header">
        <h1 className="page-title">Your Library</h1>
      </header>
      <div className="lib-tabs" role="tablist" aria-label="Library sections">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={libraryTab === t.key}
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
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.14 }}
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
 * Playlists Panel — Wrapping grid with collapse & show-more controls
 * -------------------------------------------------------
 * @param onSelectItem - Function to handle item selection
 * @returns JSX.Element representing the playlists panel
 * -------------------------------------------------------
 */
function PlaylistsPanel({ onSelectItem }: InputProps) {
  const [playlists, setPlaylists] = useState<PlaylistIndexEntry[]>([]);
  const [fallbackCovers, setFallbackCovers] = useState<Record<string, string>>({});
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState('');
  const [filterQuery, setFilterQuery] = useState('');
  const [sectionCollapsed, setSectionCollapsed] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const { getToken } = useAuth();

  const reload = useCallback(() => {
    getToken()
      .then((t) => getPlaylistIndex(t ?? ''))
      .then(setPlaylists)
      .catch(console.error);
  }, [getToken]);

  useEffect(() => {
    reload();
  }, [reload]);

  const filteredPlaylists = useMemo(() => {
    const q = filterQuery.trim().toLowerCase();
    if (!q) return playlists;
    return playlists.filter((p) => p.name.toLowerCase().includes(q));
  }, [playlists, filterQuery]);

  const visiblePlaylists = useMemo(() => {
    if (showAll || filterQuery.trim().length > 0) return filteredPlaylists;
    return filteredPlaylists.slice(0, INITIAL_GRID_COUNT);
  }, [filteredPlaylists, showAll, filterQuery]);

  // Fallback cover resolution from first song if index entry omitted cover_art
  useEffect(() => {
    if (typeof getPlaylistSongs !== 'function' || visiblePlaylists.length === 0) return;
    const missing = visiblePlaylists.filter(
      (p) => !p.cover_art && !fallbackCovers[p.playlist_id],
    );
    if (missing.length === 0) return;

    let cancelled = false;
    getToken().then(async (token) => {
      const updates: Record<string, string> = {};
      await Promise.all(
        missing.slice(0, 12).map(async (pl) => {
          try {
            const songs = await getPlaylistSongs(pl.playlist_id, token ?? undefined);
            const cover = resolvePlaylistCoverArt(pl, songs);
            if (cover) updates[pl.playlist_id] = cover;
          } catch {
            // Ignore individual playlist cover lookup errors
          }
        }),
      );
      if (!cancelled && Object.keys(updates).length > 0) {
        setFallbackCovers((prev) => ({ ...prev, ...updates }));
      }
    }).catch(() => {});

    return () => { cancelled = true; };
  }, [visiblePlaylists, fallbackCovers, getToken]);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    const token = await getToken();
    if (!token) {
      alert("Please sign in to perform this action.");
      return;
    }
    await createPlaylist({ playlist_name: newName.trim(), description: '', public: false }, token);
    setNewName('');
    setCreating(false);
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

  const hasMore = !filterQuery.trim() && filteredPlaylists.length > INITIAL_GRID_COUNT;

  return (
    <div className="lib-panel">
      <div className="lib-toolbar">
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
              <button type="button" className="lib-btn lib-btn--primary" onClick={handleCreate}>Create</button>
              <button type="button" className="lib-btn" onClick={() => setCreating(false)}>Cancel</button>
            </div>
          ) : (
            <button type="button" className="lib-btn lib-btn--primary" onClick={() => setCreating(true)}>
              <Plus size={16} aria-hidden="true" /> New Playlist
            </button>
          )}
        </div>

        {playlists.length > 6 && (
          <div className="lib-filter">
            <Search size={15} className="lib-filter__icon" aria-hidden="true" />
            <input
              type="search"
              className="lib-filter__input"
              placeholder="Filter playlists & albums…"
              aria-label="Filter playlists and albums"
              value={filterQuery}
              onChange={(e) => setFilterQuery(e.target.value)}
            />
          </div>
        )}
      </div>

      <div className="section-bar">
        <div className="section-bar__left">
          <h2 className="section-bar__title">Collections</h2>
          <span className="section-bar__count">{filteredPlaylists.length}</span>
        </div>
        {filteredPlaylists.length > 0 && (
          <button
            type="button"
            className="collapse-btn"
            aria-expanded={!sectionCollapsed}
            onClick={() => setSectionCollapsed((prev) => !prev)}
          >
            {sectionCollapsed ? (
              <>Expand <ChevronDown size={15} aria-hidden="true" /></>
            ) : (
              <>Collapse <ChevronUp size={15} aria-hidden="true" /></>
            )}
          </button>
        )}
      </div>

      {!sectionCollapsed && (
        filteredPlaylists.length === 0 ? (
          <p className="section-placeholder">
            {filterQuery.trim()
              ? `No playlists matching "${filterQuery.trim()}".`
              : 'No playlists yet. Create one above to get started.'}
          </p>
        ) : (
          <>
            <div className="media-grid">
              {visiblePlaylists.map((p) => {
                const cover = p.cover_art || fallbackCovers[p.playlist_id] || null;
                return (
                  <motion.div
                    key={p.playlist_id}
                    className="media-card"
                    whileTap={{ scale: 0.98 }}
                    onClick={() => onSelectItem?.({ id: p.playlist_id, name: p.name, type: 'playlists' })}
                  >
                    <div className="media-card__art-wrap">
                      {cover ? (
                        <img src={cover} alt={p.name} className="media-card__art" loading="lazy" />
                      ) : (
                        <div className="media-card__art media-card__art--placeholder" aria-hidden="true">
                          <Disc3 size={30} />
                        </div>
                      )}
                      <span className="media-card__play-badge" aria-hidden="true">
                        <Play size={16} fill="currentColor" />
                      </span>
                      {!p.is_album && (
                        <button
                          type="button"
                          className="media-card__delete"
                          onClick={(e) => handleDelete(p.playlist_id, e)}
                          title="Delete playlist"
                          aria-label={`Delete ${p.name}`}
                        >
                          <Trash2 size={14} aria-hidden="true" />
                        </button>
                      )}
                    </div>
                    <div className="media-card__body">
                      <p className="media-card__title" title={p.name}>{p.name}</p>
                      <p className="media-card__sub">{p.is_album ? 'Album' : 'Playlist'}</p>
                    </div>
                  </motion.div>
                );
              })}
            </div>

            {hasMore && (
              <div className="show-more-wrap">
                <button
                  type="button"
                  className="show-more-btn"
                  onClick={() => setShowAll((prev) => !prev)}
                >
                  {showAll ? (
                    <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                  ) : (
                    <>Show all {filteredPlaylists.length} collections <ChevronDown size={15} aria-hidden="true" /></>
                  )}
                </button>
              </div>
            )}
          </>
        )
      )}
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
  const ids = useMemo(() => [...likedSongIds], [likedSongIds]);
  const idsKey = ids.join(',');
  const [songs, setSongs] = useState<{ id: string; name: string; artist: string; cover_art: string | null }[]>([]);
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    getToken().then((token) => {
      if (token) setAuthToken(token);
    });
  }, [getToken]);

  useEffect(() => {
    if (!ids.length) {
      setSongs([]);
      return;
    }
    let cancelled = false;
    const fetchSongs = async () => {
      try {
        const songData = await Promise.all(ids.map((id) => getSong(id)));
        if (cancelled) return;
        setSongs(
          songData.map((s) => ({
            id: s.song_id,
            name: s.title,
            artist: s.artist_names?.join(', ') ?? '',
            cover_art: getSongCoverArt(s),
          })),
        );
      } catch (error) {
        console.error("Error fetching liked songs:", error);
      }
    };
    fetchSongs();
    return () => { cancelled = true; };
  }, [idsKey]);

  if (!ids.length) return <p className="section-placeholder">No liked songs yet. Tap the heart on any track to save it here.</p>;

  const visibleSongs = showAll ? songs : songs.slice(0, INITIAL_LIST_COUNT);

  return (
    <div className="lib-panel">
      <div className="section-bar">
        <div className="section-bar__left">
          <h2 className="section-bar__title">Liked Songs</h2>
          <span className="section-bar__count">{songs.length}</span>
        </div>
        <button
          type="button"
          className="collapse-btn"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((prev) => !prev)}
        >
          {collapsed ? (
            <>Expand <ChevronDown size={15} aria-hidden="true" /></>
          ) : (
            <>Collapse <ChevronUp size={15} aria-hidden="true" /></>
          )}
        </button>
      </div>

      {!collapsed && (
        <>
          <ul className="lib-list">
            {visibleSongs.map((song) => (
              <motion.li
                key={song.id}
                className="lib-list__item"
                whileHover={{ backgroundColor: 'rgba(255,255,255,0.05)' }}
                onClick={() => onSelectItem?.({ id: song.id, name: song.name, type: 'songs' })}
              >
                {song.cover_art ? (
                  <img src={song.cover_art} alt={song.name} className="result-thumb" loading="lazy" />
                ) : (
                  <div className="result-thumb" aria-hidden="true"><Music size={18} /></div>
                )}
                <div className="lib-list__meta">
                  <span className="lib-list__name">{song.name}</span>
                  {song.artist && <span className="lib-list__sub">{song.artist}</span>}
                </div>
                <button
                  type="button"
                  className="lib-list__delete"
                  aria-label={`Remove ${song.name} from liked songs`}
                  onClick={(e) => {
                    e.stopPropagation();
                    toggleLike(authToken, song.id, 'song');
                  }}
                >
                  <Trash2 size={16} aria-hidden="true" />
                </button>
              </motion.li>
            ))}
          </ul>

          {songs.length > INITIAL_LIST_COUNT && (
            <div className="show-more-wrap">
              <button
                type="button"
                className="show-more-btn"
                onClick={() => setShowAll((prev) => !prev)}
              >
                {showAll ? (
                  <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                ) : (
                  <>Show all {songs.length} liked songs <ChevronDown size={15} aria-hidden="true" /></>
                )}
              </button>
            </div>
          )}
        </>
      )}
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
  const ids = useMemo(() => [...likedPlaylistIds], [likedPlaylistIds]);
  const idsKey = ids.join(',');
  const [playlists, setPlaylists] = useState<{ id: string; name: string; cover_art: string | null; is_album: boolean }[]>([]);
  const [authToken, setAuthToken] = useState<string | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    getToken().then((token) => {
      if (token) setAuthToken(token);
    });
  }, [getToken]);

  useEffect(() => {
    if (!authToken || !ids.length) {
      if (!ids.length) setPlaylists([]);
      return;
    }
    let cancelled = false;
    const fetchPlaylists = async () => {
      try {
        const playlistData = await Promise.all(ids.map((id) => getPlaylist(id, authToken)));
        if (cancelled) return;
        setPlaylists(
          playlistData
            .filter(Boolean)
            .map((p) => ({
              id: p.playlist_id,
              name: p.name,
              cover_art: p.cover_art ?? null,
              is_album: Boolean(p.is_album),
            })),
        );
      } catch (error) {
        console.error("Error fetching liked playlists:", error);
      }
    };
    fetchPlaylists();
    return () => { cancelled = true; };
  }, [authToken, idsKey]);

  if (!ids.length) return <p className="section-placeholder">No liked playlists yet. Bookmark any playlist or album to save it here.</p>;

  const visiblePlaylists = showAll ? playlists : playlists.slice(0, INITIAL_GRID_COUNT);

  return (
    <div className="lib-panel">
      <div className="section-bar">
        <div className="section-bar__left">
          <h2 className="section-bar__title">Saved Collections</h2>
          <span className="section-bar__count">{playlists.length}</span>
        </div>
        <button
          type="button"
          className="collapse-btn"
          aria-expanded={!collapsed}
          onClick={() => setCollapsed((prev) => !prev)}
        >
          {collapsed ? (
            <>Expand <ChevronDown size={15} aria-hidden="true" /></>
          ) : (
            <>Collapse <ChevronUp size={15} aria-hidden="true" /></>
          )}
        </button>
      </div>

      {!collapsed && (
        <>
          <div className="media-grid">
            {visiblePlaylists.map((playlist) => (
              <motion.div
                key={playlist.id}
                className="media-card"
                whileTap={{ scale: 0.98 }}
                onClick={() => onSelectItem?.({ id: playlist.id, name: playlist.name, type: 'playlists' })}
              >
                <div className="media-card__art-wrap">
                  {playlist.cover_art ? (
                    <img src={playlist.cover_art} alt={playlist.name} className="media-card__art" loading="lazy" />
                  ) : (
                    <div className="media-card__art media-card__art--placeholder" aria-hidden="true">
                      <Disc3 size={30} />
                    </div>
                  )}
                  <span className="media-card__play-badge" aria-hidden="true">
                    <Play size={16} fill="currentColor" />
                  </span>
                  <button
                    type="button"
                    className="media-card__delete"
                    aria-label={`Remove ${playlist.name} from liked playlists`}
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleLike(authToken, playlist.id, 'playlist');
                    }}
                  >
                    <Trash2 size={14} aria-hidden="true" />
                  </button>
                </div>
                <div className="media-card__body">
                  <p className="media-card__title" title={playlist.name}>{playlist.name}</p>
                  <p className="media-card__sub">{playlist.is_album ? 'Album' : 'Playlist'}</p>
                </div>
              </motion.div>
            ))}
          </div>

          {playlists.length > INITIAL_GRID_COUNT && (
            <div className="show-more-wrap">
              <button
                type="button"
                className="show-more-btn"
                onClick={() => setShowAll((prev) => !prev)}
              >
                {showAll ? (
                  <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                ) : (
                  <>Show all {playlists.length} saved collections <ChevronDown size={15} aria-hidden="true" /></>
                )}
              </button>
            </div>
          )}
        </>
      )}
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
  const [showAllSongs, setShowAllSongs] = useState(false);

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

  const visibleGenerated = showAllSongs ? songs : songs.slice(0, INITIAL_LIST_COUNT);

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
            {visibleGenerated.map((song, idx) => (
              <SongRow
                key={song.song_id}
                song={song}
                index={idx}
                source={{ kind: 'catalog' }}
                allSongs={songs}
              />
            ))}
          </ul>
          {songs.length > INITIAL_LIST_COUNT && (
            <div className="show-more-wrap">
              <button
                type="button"
                className="show-more-btn"
                onClick={() => setShowAllSongs((prev) => !prev)}
              >
                {showAllSongs ? (
                  <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                ) : (
                  <>Show all {songs.length} generated tracks <ChevronDown size={15} aria-hidden="true" /></>
                )}
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
