/**
 * -------------------------------------------------------
 * Main Web Application Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { ClerkProvider, useAuth } from '@clerk/clerk-react';
import { AnimatePresence, motion } from 'framer-motion';
import { CLERK_PUBLISHABLE_KEY } from './env';
import { usePlayerStore } from './store/playerStore';
import { Sidebar } from './components/sidebar';
import { Header } from './components/header';
import { GlobalAudioPlayer } from './components/GlobalAudioPlayer';
import { QueuePanel } from './components/queuePanel';
import { HomePage } from './views/homePage';
import { ExplorePage } from './views/explorePage';
import { LibraryPage } from './views/libraryPage';
import { ArtistPage } from './views/artistPage';
import { PlaylistPage } from './views/playlistpage';
import type { HeaderItemType } from './types';
import { useState, useEffect } from 'react';
import { getSong, getRecommendations } from './api';
import './App.css'

// Constants
type HeaderItem = {
  id: string;
  name: string;
  type: HeaderItemType;
  owners?: string[];
}


/**
 * -------------------------------------------------------
 * Component for rendering the active view based on the current state
 * -------------------------------------------------------
 * @returns View component corresponding to the active view or page
 * -------------------------------------------------------
 */
function ActiveView() {
  const { playSong, setPlayerOpen, recentlyPlayed, activePage, setActivePage, setAuthToken, authToken } = usePlayerStore();
  const { getToken, isSignedIn, isLoaded } = useAuth();

  useEffect(() => {
    if (!isLoaded) return; // Wait until auth is loaded
    if (isSignedIn) {
      console.log('User is signed in, fetching token...');
      getToken().then(token => {
        setAuthToken(token);
      });
    } else {
      console.log('User is not signed in.');
      setAuthToken(null);
    }
  }, [isSignedIn, isLoaded, getToken, setAuthToken]);

  function handleSelectHeaderItem(item: HeaderItem) {
    if (item.type === 'artists') {
      // Open artist page
      setActivePage({ kind: 'artist', id: item.id });
    } else if (item.type === 'playlists') {
      // Open playlist page
      setActivePage({ kind: 'playlist', id: item.id });
    } else {
      // For songs, play the song and open the player
      getRecommendations([item.id], 10, authToken).then(recommendedSongs => {
        const queueIds = Array.from(new Set([item.id, ...recommendedSongs.recommendations]));
        const songPromises = queueIds.map(id => getSong(id));
        return Promise.all(songPromises);
      }).then(songs => {
        if (songs.length > 0) {
          const [firstSong, ...rest] = songs;
          playSong(firstSong, { kind: 'catalog' }, rest);
        }
      }).catch(error => {
        console.error('Error fetching song or recommendations:', error);
        const cachedSong = recentlyPlayed.find(s => s.song_id === item.id);
        if (cachedSong) {
          playSong(cachedSong, { kind: 'catalog' });
        } else {
          getSong(item.id).then(song => {
            playSong(song, { kind: 'catalog' });
          });
        }
      });
      setPlayerOpen(true);

    }
  }

  // Playlist / artist pages override the sidebar-driven view
  if (activePage.kind === 'artist') {
    return <ArtistPage artistId={activePage.id} onSelectItem={handleSelectHeaderItem} />;
  } else if (activePage.kind === 'playlist') {
    return <PlaylistPage playlistId={activePage.id} />;
  }

  const views = { home: <HomePage onSelectItem={handleSelectHeaderItem} />, explore: <ExplorePage onSelectItem={handleSelectHeaderItem} />, library: <LibraryPage onSelectItem={handleSelectHeaderItem} /> };
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={activePage.view}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -12 }}
        transition={{ duration: 0.2 }}
      >
        {views[activePage.view]}
      </motion.div>
    </AnimatePresence>
  );
}

/**
 * -------------------------------------------------------
 * Layout component that includes the sidebar, header, and main content area
 * -------------------------------------------------------
 * @returns JSX.Element - The layout component
 * -------------------------------------------------------
 */
function Layout() {
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const { playSong, setPlayerOpen, setActivePage, recentlyPlayed, authToken } = usePlayerStore();


  function handleSelectHeaderItem(item: HeaderItem) {
    if (item.type === 'artists') {
      // Open artist page
      setActivePage({ kind: 'artist', id: item.id });
    } else if (item.type === 'playlists') {
      // Open playlist page
      setActivePage({ kind: 'playlist', id: item.id });
    } else {
      // For songs, play the song and open the player
      getRecommendations([item.id], 10, authToken).then(recommendedSongs => {
        const queueIds = Array.from(new Set([item.id, ...recommendedSongs.recommendations]));
        const songPromises = queueIds.map(id => getSong(id));
        return Promise.all(songPromises);
      }).then(songs => {
        if (songs.length > 0) {
          const [firstSong, ...rest] = songs;
          playSong(firstSong, { kind: 'catalog' }, rest);
        }
      }).catch(error => {
        console.error('Error fetching song or recommendations:', error);
        const cachedSong = recentlyPlayed.find(s => s.song_id === item.id);
        if (cachedSong) {
          playSong(cachedSong, { kind: 'catalog' });
        } else {
          getSong(item.id).then(song => {
            playSong(song, { kind: 'catalog' });
          });
        }
      });

      setPlayerOpen(true);

    }
  }

  return (
    <div className="app-shell">
      <Sidebar isMobileOpen={isMobileOpen} onClose={() => setIsMobileOpen(false)} />
      <div className="app-content">
        <Header onMenuClick={() => setIsMobileOpen(prev => !prev)} onSelectItem={handleSelectHeaderItem} />
        <main className="app-main">
          <ActiveView />
        </main>
      </div>
      {/* Global portals */}
      <GlobalAudioPlayer />
      <QueuePanel />
    </div>
  );
}

/**
 * -------------------------------------------------------
 * Main Web Application Component
 * -------------------------------------------------------
 * @returns JSX.Element - The main application component
 * -------------------------------------------------------
 */
export default function App() {
  return (
    <ClerkProvider publishableKey={CLERK_PUBLISHABLE_KEY}>
      <Layout />
    </ClerkProvider>
  );
}