/**
 * -------------------------------------------------------
 * Home View — Greeting, Recently Played, Trending
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { motion } from 'framer-motion';
import { useUser, useAuth } from '@clerk/clerk-react';
import { usePlayerStore } from '../store/playerStore';
import type { Song } from '../types';
import { useEffect } from 'react';

// Constants
const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { staggerChildren: 0.07 } },
};
const item = { hidden: { opacity: 0, y: 24 }, show: { opacity: 1, y: 0 } };


/**
 * -------------------------------------------------------
 * Simple greeting function that returns a greeting based on the current time of day.
 * -------------------------------------------------------
 * @returns a string greeting based on the current time of day (morning, afternoon, evening)
 * -------------------------------------------------------
 */
function greeting() {
  const h = new Date().getHours();
  if (h < 12) return 'Good morning';
  if (h < 18) return 'Good afternoon';
  return 'Good evening';
}


/**
 * -------------------------------------------------------
 * Home View — Greeting, Recently Played, Trending
 * -------------------------------------------------------
 * @returns The rendered HomePage component
 * -------------------------------------------------------
 */
export function HomePage() {
  const { user } = useUser();
  const { recentlyPlayed, playSong, fetchRecentlyPlayed, setAuthToken } = usePlayerStore();
  const { getToken } = useAuth();

  // Fetch recently played songs if not already loaded
  useEffect(() => {
    getToken().then(async (t: string | null) => {
      const tokenVal = t ?? '';
      setAuthToken(tokenVal);
      await fetchRecentlyPlayed();
    });
  }, []);

  return (
    <motion.div
      className="view home-view"
      variants={fadeUp}
      initial="hidden"
      animate="show"
    >
      {/* Hero */}
      <motion.section className="home-hero" variants={item}>
        <h1 className="home-hero__greeting">
          {greeting()}{user?.firstName ? `, ${user.firstName}` : ''} 👋
        </h1>
        <p className="home-hero__sub">What do you want to listen to today?</p>
      </motion.section>

      {/* Recently Played */}
      {recentlyPlayed.length > 0 && (
        <motion.section className="home-section" variants={item}>
          <h2 className="section-title">Recently Played</h2>
          <div className="cards-scroll">
            {recentlyPlayed.map((song: Song) => (
              <motion.div
                key={song.song_id}
                className="album-card"
                whileHover={{ scale: 1.04 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => playSong(song, { kind: 'catalog' })}
              >
                {song.meta.cover_art
                  ? <img src={song.meta.cover_art} alt={song.title} className="album-card__art" />
                  : <div className="album-card__art album-card__art--placeholder">♪</div>}
                <p className="album-card__title">{song.title}</p>
                <p className="album-card__sub">{song.artist_names?.join(', ')}</p>
              </motion.div>
            ))}
          </div>
        </motion.section>
      )}

      {/* Trending placeholder — wire to a /api/trending endpoint when ready */}
      <motion.section className="home-section" variants={item}>
        <h2 className="section-title">Trending Now</h2>
        <p className="section-placeholder">Connect a /api/trending endpoint to populate this section.</p>
      </motion.section>
    </motion.div>
  );
}