/**
 * -------------------------------------------------------
 * Main Web Application Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { ClerkProvider } from '@clerk/clerk-react';
import { AnimatePresence, motion } from 'framer-motion';
import { CLERK_PUBLISHABLE_KEY } from './env';
import { usePlayerStore } from './store/playerStore';
import { Sidebar }           from './components/sidebar';
import { Header }            from './components/header';
import { FullscreenPlayer }  from './components/fullscreenPlayer';
import { MiniPlayer }        from './components/miniPlayer';
import { QueuePanel }        from './components/queuePanel';
import { HomePage }          from './views/homePage';
import { ExplorePage }       from './views/explorePage';
import { LibraryPage }       from './views/libraryPage';
import { useState } from 'react';
import './App.css'




/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @returns 
 * -------------------------------------------------------
 */
function ActiveView() {
  const { activeView } = usePlayerStore();
  const views = { home: <HomePage />, explore: <ExplorePage />, library: <LibraryPage /> };
  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={activeView}
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -12 }}
        transition={{ duration: 0.2 }}
      >
        {views[activeView]}
      </motion.div>
    </AnimatePresence>
  );
}

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @returns 
 * -------------------------------------------------------
 */
function Layout() {
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  return (
    <div className="app-shell">
      <Sidebar isMobileOpen={isMobileOpen} onClose={() => setIsMobileOpen(false)}/>
      <div className="app-content">
        <Header onMenuClick={() => setIsMobileOpen(prev => !prev)} />
        <main className="app-main">
          <ActiveView />
        </main>
      </div>
      {/* Global portals */}
      <FullscreenPlayer />
      <MiniPlayer />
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