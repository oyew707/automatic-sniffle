/**
 * -------------------------------------------------------
 * Home View — Greeting, Recently Played, Trending
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-21"
 * -------------------------------------------------------
 */

// Imports
import { motion } from 'framer-motion';
import { useAuth, useUser } from '@clerk/clerk-react';
import { Play, Music } from 'lucide-react';
import { usePlayerStore } from '../store/playerStore';
import type { Song, TrendingResponse } from '../types';
import { useEffect, useState } from 'react';
import { getTrendingItems } from '../api';
import { getSongCoverArt } from '../utils/coverArt';
import type { HeaderItem } from '../components/header';

// Constants
const fadeUp = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0, transition: { duration: 0.18, staggerChildren: 0.05 } },
};
const item = { hidden: { opacity: 0, y: 12 }, show: { opacity: 1, y: 0 } };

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
      fetchRecentlyPlayed(authToken, 8);
    });
    getTrendingItems("song", 8).then((trending) => {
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
          {greeting()}{user?.firstName ? `, ${user.firstName}` : ''}
        </h1>
        <p className="home-hero__sub">Pick up where you left off or explore what is spinning now.</p>
      </motion.section>

      {/* Recently Played */}
      {recentlyPlayed.length > 0 && (
        <motion.section className="home-section" variants={item}>
          <div className="section-bar">
            <div className="section-bar__left">
              <h2 className="section-bar__title">Recently Played</h2>
            </div>
          </div>
          <div className="media-grid media-grid--rail-mobile">
            {recentlyPlayed.map((song: Song) => {
              const cover = getSongCoverArt(song);
              return (
                <motion.div
                  key={song.song_id}
                  className="media-card"
                  whileTap={{ scale: 0.98 }}
                  onClick={() => onSelectItem({ id: song.song_id, name: song.title, type: 'songs' })}
                >
                  <div className="media-card__art-wrap">
                    {cover ? (
                      <img src={cover} alt={song.title} className="media-card__art" loading="lazy" />
                    ) : (
                      <div className="media-card__art media-card__art--placeholder" aria-hidden="true">
                        <Music size={28} />
                      </div>
                    )}
                    <span className="media-card__play-badge" aria-hidden="true">
                      <Play size={16} fill="currentColor" />
                    </span>
                  </div>
                  <div className="media-card__body">
                    <p className="media-card__title" title={song.title}>{song.title}</p>
                    <p className="media-card__sub">{song.artist_names?.join(', ') || 'Unknown Artist'}</p>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </motion.section>
      )}

      {/* Trending Now */}
      <motion.section className="home-section" variants={item}>
        <div className="section-bar">
          <div className="section-bar__left">
            <h2 className="section-bar__title">Trending Now</h2>
          </div>
        </div>
        {trendingSongs.length > 0 ? (
          <div className="media-grid media-grid--rail-mobile">
            {trendingSongs.map((song: TrendingResponse) => (
              <motion.div
                key={song.id}
                className="media-card"
                whileTap={{ scale: 0.98 }}
                onClick={() => onSelectItem({ id: song.id, name: song.name, type: 'songs' })}
              >
                <div className="media-card__art-wrap">
                  {song.cover_art ? (
                    <img src={song.cover_art} alt={song.name} className="media-card__art" loading="lazy" />
                  ) : (
                    <div className="media-card__art media-card__art--placeholder" aria-hidden="true">
                      <Music size={28} />
                    </div>
                  )}
                  <span className="media-card__play-badge" aria-hidden="true">
                    <Play size={16} fill="currentColor" />
                  </span>
                </div>
                <div className="media-card__body">
                  <p className="media-card__title" title={song.name}>{song.name}</p>
                  <p className="media-card__sub">
                    {song.count.toLocaleString()} {song.count === 1 ? 'play' : 'plays'}
                  </p>
                </div>
              </motion.div>
            ))}
          </div>
        ) : (
          <p className="section-placeholder">No trending tracks yet.</p>
        )}
      </motion.section>
    </motion.div>
  );
}
