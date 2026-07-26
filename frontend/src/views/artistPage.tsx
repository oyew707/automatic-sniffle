/**
 * -------------------------------------------------------
 * Artist Page Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Shuffle, Radio } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import { getArtist, getArtistSongs, getPlaylistIndex, getPlaylist } from '../api';
import { SongRow } from '../components/songRow';
import type { Artist, Playlist, Song } from '../types';
import type { HeaderItem } from '../components/header';

// Constants
interface ArtistPageProps {
  artistId: string;
  onSelectItem: (item: HeaderItem) => void;
}

const fadeUp = {
  hidden: { opacity: 0, y: 20 },
  show:   { opacity: 1, y: 0, transition: { staggerChildren: 0.06 } },
};
const item = { hidden: { opacity: 0, y: 20 }, show: { opacity: 1, y: 0 } };

/**
 * -------------------------------------------------------
 * Artist Page Component — Displays artist information, songs, and albums
 * -------------------------------------------------------
 * @param artistId The ID of the artist to display
 * @param onSelectItem Optional callback for handling Album selection
 * @returns The artist page component
 * -------------------------------------------------------
 */
export function ArtistPage({ artistId, onSelectItem }: ArtistPageProps) {
  const { playSong } = usePlayerStore();

  const [artist, setArtist]   = useState<Artist | null>(null);
  const [songs, setSongs]     = useState<Song[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState<string | null>(null);
  const [albums, setAlbums] = useState<Playlist[]>([]);

  useEffect(() => {
    Promise.all([getArtist(artistId), getArtistSongs(artistId), ])
      .then(([a, s]) => { setArtist(a); setSongs(s); })
      .catch(() => setError('Failed to load artist.'))
      .finally(() => setLoading(false));
  }, [artistId]);

  useEffect(() => {
    Promise.all([getPlaylistIndex(),])
      .then(async([p]) => { 
        const artistPlaylistsIndex = p.filter(pl => pl.user_ids.includes(artistId));
        const artistPlaylists = await Promise.all(artistPlaylistsIndex.map(pl => getPlaylist(pl.playlist_id)));
        setAlbums(artistPlaylists);
       })
      .catch(() => setError('Failed to load playlist.'))
  }, []);

  function handleShuffle() {
    if (!songs.length) return;
    const shuffled = [...songs].sort(() => Math.random() - 0.5);
    const [first, ...rest] = shuffled;
    playSong(first, { kind: 'artist', artistId, songs: shuffled }, rest);
  }

  function handleMix() {
    // Play in order for now; swap for a "radio" API call when ready
    if (!songs.length) return;
    const [first, ...rest] = songs;
    playSong(first, { kind: 'artist', artistId, songs }, rest);
  }

  const source = { kind: 'artist' as const, artistId, songs };

  if (loading) return (
    <div className="pg-loading"><div className="pg-spinner" /></div>
  );
  if (error || !artist) return (
    <p className="pg-error">{error ?? 'Artist not found.'}</p>
  );

  return (
    <motion.div className="ar-page" variants={fadeUp} initial="hidden" animate="show">

      {/* ── Hero ─────────────────────────────────────────────── */}
      <motion.div className="ar-hero" variants={item}>
        {artist.cover_art && (
          <div
            className="ar-hero__bg"
            style={{ backgroundImage: `url(${artist.cover_art})` }}
          />
        )}
        <div className="ar-hero__overlay" />

        <div className="ar-hero__content">
          <h1 className="ar-hero__name">{artist.name}</h1>
          <p className="ar-hero__meta">
            {artist.is_band ? 'Band' : 'Artist'} · {songs.length.toLocaleString()} songs
          </p>
          <div className="ar-hero__controls">
            <button className="ar-ctrl ar-ctrl--subscribe">Subscribe</button>
            <motion.button
              className="ar-ctrl ar-ctrl--icon"
              onClick={handleShuffle}
              whileTap={{ scale: 0.9 }}
              aria-label="Shuffle"
            >
              <Shuffle size={18} />
            </motion.button>
            <motion.button
              className="ar-ctrl ar-ctrl--icon"
              onClick={handleMix}
              whileTap={{ scale: 0.9 }}
              aria-label="Mix"
            >
              <Radio size={18} />
            </motion.button>
          </div>
        </div>
      </motion.div>

      {/* ── Songs ────────────────────────────────────────────── */}
      <motion.section className="ar-section" variants={item}>
        <h2 className="section-title">Songs</h2>
        <ul className="song-list">
          {songs.map((song, i) => (
            <SongRow key={song.song_id} song={song} index={i} source={source} allSongs={songs} />
          ))}
        </ul>
        {songs.length === 0 && <p className="pg-empty">No songs available.</p>}
      </motion.section>

      {/* ── Albums ───────────────────────────────────────────── */}
      {albums.length > 0 && (
        <motion.section className="ar-section" variants={item}>
          <h2 className="section-title">Albums</h2>
          <div className="cards-scroll">
            {albums.map((album) => (
              <motion.div
                key={album.playlist_id}
                className="album-card"
                whileHover={{ scale: 1.04 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onSelectItem({ id: album.playlist_id, name: album.name, type: 'playlists' })}
              >
                {album.cover_art
                  ? <img src={album.cover_art} alt={album.name} className="album-card__art" />
                  : <div className="album-card__art album-card__art--placeholder">♪</div>
                }
                <p className="album-card__title">{album.name}</p>
              </motion.div>
            ))}
          </div>
        </motion.section>
      )}
    </motion.div>
  );
}

