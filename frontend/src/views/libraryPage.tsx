/**
 * -------------------------------------------------------
 * Library View — Playlists / Liked Songs / Liked Playlists
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useAuth, SignedIn, SignedOut } from "@clerk/clerk-react"; 
import { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Plus, Trash2 } from 'lucide-react';
import { usePlayerStore, type LibraryTab } from '../store/playerStore';
import {
  getPlaylistIndex, createPlaylist, deletePlaylist,
  getPlaylistSongs,
} from '../api';
import type { PlaylistIndexEntry } from '../types';

// Constants
const TABS: { key: LibraryTab; label: string }[] = [
  { key: 'playlists',       label: 'Playlists' },
  { key: 'liked',           label: 'Liked Songs' },
  { key: 'liked-playlists', label: 'Liked Playlists' },
];

/**
 * -------------------------------------------------------
 * Library Page — Playlists / Liked Songs / Liked Playlists
 * -------------------------------------------------------
 * @returns The rendered LibraryPage component
 * -------------------------------------------------------
 */
export function LibraryPage() {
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

      <SignedIn>
        <AnimatePresence mode="wait">
          <motion.div
            key={libraryTab}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.2 }}
          >
            {libraryTab === 'playlists'       && <PlaylistsPanel />}
            {libraryTab === 'liked'           && <LikedSongsPanel />}
            {libraryTab === 'liked-playlists' && <LikedPlaylistsPanel />}
          </motion.div>
        </AnimatePresence>
      </SignedIn>
      <SignedOut>
        <div className="auth-prompt">
          <h2>Please sign in to access your library</h2>
          {/* You could put a Login button here */}
        </div>
      </SignedOut>
    </motion.div>
  );
}

/**
 * -------------------------------------------------------
 * Playlists Panel
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
function PlaylistsPanel() {
  const [playlists, setPlaylists] = useState<PlaylistIndexEntry[]>([]);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState('');
  const { playSong } = usePlayerStore();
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

  const handlePlay = async (id: string) => {
    const token = await getToken();
    const songs = await getPlaylistSongs(id, token ?? '');
    if (songs[0]) playSong(songs[0], { kind: 'playlist', playlistId: id, songs }, songs.slice(1));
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
            onClick={() => handlePlay(p.playlist_id)}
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
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
function LikedSongsPanel() {
  const { likedSongIds, toggleLike } = usePlayerStore();
  // In a real app you'd maintain a likedSongs: Song[] array in the store.
  // For now, show IDs with a play action; enhance once getSongById is available.
  const ids = [...likedSongIds];

  if (!ids.length) return <p className="section-placeholder">No liked songs yet. Hit ♥ on any track!</p>;

  return (
    <div className="lib-panel">
      <ul className="lib-list">
        {ids.map((id) => (
          <motion.li key={id} className="lib-list__item" whileHover={{ backgroundColor: 'rgba(255,255,255,0.06)' }}>
            <div className="result-thumb">♥</div>
            <span className="lib-list__name">{id}</span>
            <button className="lib-list__delete" onClick={() => toggleLike(id, 'song')}>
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
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
function LikedPlaylistsPanel() {
    const { likedPlaylistIds, toggleLike } = usePlayerStore();
  // In a real app you'd maintain a likedSongs: Song[] array in the store.
  // For now, show IDs with a play action; enhance once getSongById is available.
  const ids = [...likedPlaylistIds];

  if (!ids.length) return <p className="section-placeholder">No liked playlists yet. Hit ♥ on any playlist!</p>;

  return (
    <div className="lib-panel">
      <ul className="lib-list">
        {ids.map((id) => (
          <motion.li key={id} className="lib-list__item" whileHover={{ backgroundColor: 'rgba(255,255,255,0.06)' }}>
            <div className="result-thumb">♥</div>
            <span className="lib-list__name">{id}</span>
            <button className="lib-list__delete" onClick={() => toggleLike(id, 'playlist')}>
              <Trash2 size={16} />
            </button>
          </motion.li>
        ))}
      </ul>
    </div>
  );
}
