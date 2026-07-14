/**
 * -------------------------------------------------------
 * Main Web Application Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import automatic_sniffle_logo from './assets/automatic_sniffle.png'
import { usePlayer } from './context/PlayerAccessor';
import { PlayerProvider } from './context/PlayerProvider';
import { SongsTab } from './tabs/SongsTab';
import { PlaylistsTab } from './tabs/PlaylistsTab';
import { ArtistsTab } from './tabs/ArtistsTab';
import type { TabKey } from './types';
import './App.css'
import { useEffect, useRef, useState } from 'react';
import AudioPlayer from 'react-h5-audio-player';
import { getSongMetadata, streamUrl } from './api';
import type { SongMetadata } from './types';
import 'react-h5-audio-player/lib/styles.css';
import { parseBlob } from 'music-metadata';

// Constants
const TABS: { key: TabKey; label: string }[] = [
  { key: 'playlists', label: 'Playlist' },
  { key: 'songs', label: 'Songs' },
  { key: 'artists', label: 'Artist' },
];


/**
 * -------------------------------------------------------
 * TabBar Component
 * -------------------------------------------------------
 * @returns JSX.Element - The tab bar component
 * -------------------------------------------------------
 */
function TabBar() {
  const { activeTab, setActiveTab } = usePlayer();
  return (
    <nav className="tab-bar">
      {TABS.map((tab) => (
        <button
          key={tab.key}
          type="button"
          className={activeTab === tab.key ? 'tab-bar__item tab-bar__item--active' : 'tab-bar__item'}
          onClick={() => setActiveTab(tab.key)}
        >
          {tab.label}
        </button>
      ))}
    </nav>
  );
}

/**
 * -------------------------------------------------------
 * Gets the currently active tab component based on the activeTab state from the Player context.
 * -------------------------------------------------------
 * @returns JSX.Element - The component corresponding to the currently active tab
 * -------------------------------------------------------
 */
function ActiveTab() {
  const { activeTab } = usePlayer();
  switch (activeTab) {
    case 'songs':
      return <SongsTab />;
    case 'playlists':
      return <PlaylistsTab />;
    case 'artists':
      return <ArtistsTab />;
    default:
      return <SongsTab />;
  }
}

/**
 * -------------------------------------------------------
 * Main Web Application Component
 * -------------------------------------------------------
 * @returns JSX.Element - The main application component
 * -------------------------------------------------------
 * This component serves as the entry point for the web application.
 * It sets up the overall layout, including the header, tab bar, and main content area.
 * The PlayerProvider context is used to manage the state of the music player across different tabs.
 * The ActiveTab component dynamically renders the content based on the currently selected tab.
 * The application also includes a hero section with branding and a logo.
 * -------------------------------------------------------
 */
function App() {
  return (
    <>
      <div className="ticks"></div>
      <section id="app">
        <PlayerProvider>
          <header className="app-header">
            <img src={automatic_sniffle_logo} className="logo" alt="Sniffle Logo" />
            <h1>Sniffle Player</h1>
          </header>
          <TabBar />
          <main className="app-main">
            <NowPlayingBar />
            <ActiveTab />
          </main>
        </PlayerProvider>
      </section>
      <div className="ticks"></div>
      <section id="spacer"></section>
    </>
  );
}

function NowPlayingBar() {
  const { nowPlaying, playNext, playPrevious } = usePlayer();
  const [metadata, setMetadata] = useState<SongMetadata | null>(null);
  const [coverUrl, setCoverUrl] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const coverUrlRef = useRef<string | null>(null);

  useEffect(() => {
    if (!nowPlaying) {
      return;
    }
    let cancelled = false;
    let officialCoverSet = false; // local flag, not state — coordinates the two racing fetches below

    if (coverUrlRef.current) {
      URL.revokeObjectURL(coverUrlRef.current);
      coverUrlRef.current = null;
      setCoverUrl(null);
    }
    getSongMetadata(nowPlaying.song_id)
      .then((meta) => {
        if (cancelled) return;
        setMetadata(meta);
        if (meta.cover_art) {
          if (coverUrlRef.current) {
            URL.revokeObjectURL(coverUrlRef.current);
            coverUrlRef.current = null;
          }
          officialCoverSet = true;
          setCoverUrl(meta.cover_art);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        console.error('Error loading song metadata:', err);
        setLoadError('Failed to load song metadata.');
      });

    fetch(streamUrl(nowPlaying.song_id))
      .then((response) => response.blob())
      .then((blob) => parseBlob(blob))
      .then((parsed) => {
        if (cancelled || officialCoverSet) return;
        const picture = parsed.common.picture?.[0];
        if (picture) {
          const url = URL.createObjectURL(
            new Blob([new Uint8Array(picture.data)], { type: picture.format })
          );
          coverUrlRef.current = url;
          setCoverUrl(url);
        }
      })
      .catch((err) => {
        if (cancelled) return;
        console.error('Error parsing embedded artwork:', err);
      });

    return () => {
      cancelled = true;
      if (coverUrlRef.current) {
        URL.revokeObjectURL(coverUrlRef.current);
        coverUrlRef.current = null;
      }
    };
  }, [nowPlaying]);

  useEffect(() => () => {
    if (coverUrlRef.current) URL.revokeObjectURL(coverUrlRef.current);
  }, []);

  if (!nowPlaying) return null;

  return (
    <div className="now-playing">
      <div className="now-playing__header">
        {coverUrl && (
          <img
            className="now-playing__cover"
            src={coverUrl}
            alt={nowPlaying.title ? `${nowPlaying.title} cover art` : 'Album cover'}
          />
        )}
      <div>
        <h2>{nowPlaying.title ?? 'Loading…'}</h2>
        {metadata ? (
          <p className="now-playing__tags">
            {metadata.genres ? metadata.genres.join(', ') : ''} · {metadata.explicit ? 'Explicit' : 'Clean'}
          </p>
        ) : loadError ? (
          <p className="list-status list-status--error">{loadError}</p>
        ) : (
          <p className="list-status">Loading metadata…</p>
        )}
      </div>
    </div>
      <AudioPlayer
        src={streamUrl(nowPlaying.song_id)}
        autoPlay
        autoPlayAfterSrcChange
        showSkipControls
        onClickPrevious={playPrevious}
        onClickNext={playNext}
        onEnded={playNext}
      />
    </div>
  );
}

export default App
