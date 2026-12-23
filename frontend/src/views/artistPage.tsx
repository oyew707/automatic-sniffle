/**
 * -------------------------------------------------------
 * Artist Page Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-21"
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import { Shuffle, Radio, Play, ChevronDown, ChevronUp, Disc3 } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import { getArtist, getArtistSongs, getPlaylistIndex, getPlaylist } from '../api';
import { SongRow } from '../components/songRow';
import { getSongCoverArt, resolvePlaylistCoverArt } from '../utils/coverArt';
import type { Artist, Playlist, Song } from '../types';
import type { HeaderItem } from '../components/header';

// Constants
interface ArtistPageProps {
  artistId: string;
  onSelectItem: (item: HeaderItem) => void;
}

const INITIAL_SONGS_SHOWN = 6;
const INITIAL_ALBUMS_SHOWN = 8;

const fadeUp = {
  hidden: { opacity: 0, y: 12 },
  show:   { opacity: 1, y: 0, transition: { duration: 0.2, staggerChildren: 0.04 } },
};
const item = { hidden: { opacity: 0, y: 12 }, show: { opacity: 1, y: 0 } };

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
  const [albums, setAlbums]   = useState<Playlist[]>([]);

  const [songsCollapsed, setSongsCollapsed]   = useState(false);
  const [showAllSongs, setShowAllSongs]       = useState(false);
  const [albumsCollapsed, setAlbumsCollapsed] = useState(false);
  const [showAllAlbums, setShowAllAlbums]     = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(null);
    setSongsCollapsed(false);
    setShowAllSongs(false);
    setAlbumsCollapsed(false);
    setShowAllAlbums(false);

    Promise.all([getArtist(artistId), getArtistSongs(artistId), getPlaylistIndex()])
      .then(async ([a, s, p]) => {
        setArtist(a);
        setSongs(s);
        const artistPlaylistsIndex = p.filter((pl) => pl.user_ids.includes(artistId));
        const artistPlaylists = await Promise.all(
          artistPlaylistsIndex.map((pl) => getPlaylist(pl.playlist_id)),
        );
        setAlbums(artistPlaylists.filter(Boolean));
      })
      .catch(() => setError('Failed to load artist.'))
      .finally(() => setLoading(false));
  }, [artistId]);

  const heroArt = useMemo(() => {
    if (artist?.cover_art) return artist.cover_art;
    for (const song of songs) {
      const cover = getSongCoverArt(song);
      if (cover) return cover;
    }
    return null;
  }, [artist, songs]);

  const albumCovers = useMemo(() => {
    const map: Record<string, string | null> = {};
    for (const album of albums) {
      const matchingSongs = songs.filter(
        (s) => s.meta?.album === album.playlist_id || s.meta?.album === album.name,
      );
      map[album.playlist_id] = resolvePlaylistCoverArt(album, matchingSongs);
    }
    return map;
  }, [albums, songs]);

  function handleShuffle() {
    if (!songs.length) return;
    const shuffled = [...songs].sort(() => Math.random() - 0.5);
    const [first, ...rest] = shuffled;
    playSong(first, { kind: 'artist', artistId, songs: shuffled }, rest);
  }

  function handleMix() {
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

  const visibleSongs = showAllSongs ? songs : songs.slice(0, INITIAL_SONGS_SHOWN);
  const visibleAlbums = showAllAlbums ? albums : albums.slice(0, INITIAL_ALBUMS_SHOWN);

  return (
    <motion.div className="ar-page" variants={fadeUp} initial="hidden" animate="show">

      {/* ── Hero ─────────────────────────────────────────────── */}
      <motion.div className="ar-hero" variants={item}>
        {heroArt && (
          <div
            className="ar-hero__bg"
            style={{ backgroundImage: `url(${heroArt})` }}
          />
        )}
        <div className="ar-hero__overlay" />

        <div className="ar-hero__content">
          <p className="ar-hero__eyebrow">{artist.is_band ? 'Band' : 'Artist'}</p>
          <h1 className="ar-hero__name">{artist.name}</h1>
          <p className="ar-hero__meta">
            {songs.length.toLocaleString()} {songs.length === 1 ? 'song' : 'songs'}
            {albums.length > 0 && ` · ${albums.length.toLocaleString()} ${albums.length === 1 ? 'album' : 'albums'}`}
          </p>
          <div className="ar-hero__controls">
            <motion.button
              type="button"
              className="ar-ctrl ar-ctrl--play"
              onClick={handleMix}
              whileTap={{ scale: 0.96 }}
              disabled={songs.length === 0}
            >
              <Play size={16} fill="currentColor" aria-hidden="true" />
              Play
            </motion.button>
            <motion.button
              type="button"
              className="ar-ctrl ar-ctrl--secondary"
              onClick={handleShuffle}
              whileTap={{ scale: 0.96 }}
              disabled={songs.length === 0}
              aria-label="Shuffle"
            >
              <Shuffle size={16} aria-hidden="true" />
              Shuffle
            </motion.button>
            <motion.button
              type="button"
              className="ar-ctrl ar-ctrl--icon"
              onClick={handleMix}
              whileTap={{ scale: 0.92 }}
              disabled={songs.length === 0}
              aria-label="Start artist radio"
              title="Artist Radio"
            >
              <Radio size={17} aria-hidden="true" />
            </motion.button>
          </div>
        </div>
      </motion.div>

      {/* ── Songs ────────────────────────────────────────────── */}
      <motion.section className="ar-section" variants={item}>
        <div className="section-bar">
          <div className="section-bar__left">
            <h2 className="section-bar__title">Songs</h2>
            <span className="section-bar__count">{songs.length}</span>
          </div>
          {songs.length > 0 && (
            <button
              type="button"
              className="collapse-btn"
              aria-expanded={!songsCollapsed}
              onClick={() => setSongsCollapsed((prev) => !prev)}
            >
              {songsCollapsed ? (
                <>Expand <ChevronDown size={15} aria-hidden="true" /></>
              ) : (
                <>Collapse <ChevronUp size={15} aria-hidden="true" /></>
              )}
            </button>
          )}
        </div>

        {!songsCollapsed && (
          <>
            <ul className="song-list">
              {visibleSongs.map((song, i) => (
                <SongRow key={song.song_id} song={song} index={i} source={source} allSongs={songs} />
              ))}
            </ul>
            {songs.length === 0 && <p className="pg-empty">No songs available.</p>}
            {songs.length > INITIAL_SONGS_SHOWN && (
              <div className="show-more-wrap">
                <button
                  type="button"
                  className="show-more-btn"
                  onClick={() => setShowAllSongs((prev) => !prev)}
                >
                  {showAllSongs ? (
                    <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                  ) : (
                    <>Show all {songs.length} songs <ChevronDown size={15} aria-hidden="true" /></>
                  )}
                </button>
              </div>
            )}
          </>
        )}
      </motion.section>

      {/* ── Albums ───────────────────────────────────────────── */}
      {albums.length > 0 && (
        <motion.section className="ar-section" variants={item}>
          <div className="section-bar">
            <div className="section-bar__left">
              <h2 className="section-bar__title">Albums &amp; Releases</h2>
              <span className="section-bar__count">{albums.length}</span>
            </div>
            <button
              type="button"
              className="collapse-btn"
              aria-expanded={!albumsCollapsed}
              onClick={() => setAlbumsCollapsed((prev) => !prev)}
            >
              {albumsCollapsed ? (
                <>Expand <ChevronDown size={15} aria-hidden="true" /></>
              ) : (
                <>Collapse <ChevronUp size={15} aria-hidden="true" /></>
              )}
            </button>
          </div>

          {!albumsCollapsed && (
            <>
              <div className="media-grid">
                {visibleAlbums.map((album) => {
                  const cover = albumCovers[album.playlist_id];
                  return (
                    <motion.div
                      key={album.playlist_id}
                      className="media-card"
                      whileTap={{ scale: 0.98 }}
                      onClick={() => onSelectItem({ id: album.playlist_id, name: album.name, type: 'playlists' })}
                    >
                      <div className="media-card__art-wrap">
                        {cover ? (
                          <img src={cover} alt={album.name} className="media-card__art" loading="lazy" />
                        ) : (
                          <div className="media-card__art media-card__art--placeholder" aria-hidden="true">
                            <Disc3 size={30} />
                          </div>
                        )}
                        <span className="media-card__play-badge" aria-hidden="true">
                          <Play size={16} fill="currentColor" />
                        </span>
                      </div>
                      <div className="media-card__body">
                        <p className="media-card__title" title={album.name}>{album.name}</p>
                        <p className="media-card__sub">{album.is_album ? 'Album' : 'Playlist'}</p>
                      </div>
                    </motion.div>
                  );
                })}
              </div>

              {albums.length > INITIAL_ALBUMS_SHOWN && (
                <div className="show-more-wrap">
                  <button
                    type="button"
                    className="show-more-btn"
                    onClick={() => setShowAllAlbums((prev) => !prev)}
                  >
                    {showAllAlbums ? (
                      <>Show fewer <ChevronUp size={15} aria-hidden="true" /></>
                    ) : (
                      <>Show all {albums.length} albums <ChevronDown size={15} aria-hidden="true" /></>
                    )}
                  </button>
                </div>
              )}
            </>
          )}
        </motion.section>
      )}
    </motion.div>
  );
}
