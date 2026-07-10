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
            <ActiveTab />
          </main>
        </PlayerProvider>
      </section>

      <div className="ticks"></div>
      <section id="spacer"></section>
    </>
  );
}

export default App
