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
import { useAuth, useUser } from '@clerk/clerk-react';
import { usePlayerStore } from '../store/playerStore';
import type { Song, TrendingResponse } from '../types';
import { useEffect, useState } from 'react';
import { getTrendingItems } from '../api';
import type { HeaderItem } from '../components/header';

// Constants
const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { staggerChildren: 0.07 } },
};
const item = { hidden: { opacity: 0, y: 24 }, show: { opacity: 1, y: 0 } };

interface InputProps {
  onSelectItem: (item: HeaderItem) => void;
}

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
export function HomePage({ onSelectItem }: InputProps) {
  const { user } = useUser();
  const { recentlyPlayed, fetchRecentlyPlayed } = usePlayerStore();
  const [trendingSongs, setTrendingSongs] = useState<TrendingResponse[]>([]);
  const { getToken } = useAuth();

  // Fetch recently played songs 
  useEffect(() => {
    getToken().then((authToken) => {
      fetchRecentlyPlayed(authToken, 5);
    });
    getTrendingItems("song", 5).then((trending) => {
      console.log('Trending songs:', trending);
      setTrendingSongs(trending);
    }).catch((error) => {
      console.error('Error fetching trending songs:', error);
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
                onClick={() => onSelectItem({id: song.song_id, name: song.title, type: 'songs'})}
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
        <div className="cards-scroll">
            {trendingSongs.map((song: TrendingResponse) => (
              <motion.div
                key={song.id}
                className="album-card"
                whileHover={{ scale: 1.04 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => onSelectItem({id: song.id, name: song.name, type: 'songs'})}
              >
                {song.cover_art
                  ? <img src={song.cover_art} alt={song.name} className="album-card__art" />
                  : <div className="album-card__art album-card__art--placeholder">♪</div>}
                <p className="album-card__title">{song.name}</p>
              </motion.div>
            ))}
          </div>
      </motion.section>
    </motion.div>
  );
}