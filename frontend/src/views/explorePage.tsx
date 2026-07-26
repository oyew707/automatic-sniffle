/**
 * -------------------------------------------------------
 * Explore View — Genres, Top Charts, AI Prompt
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Sparkles } from 'lucide-react';
import type { HeaderItem } from '../components/header';
import { getTrendingItems } from "../api";
import type { TrendingResponse } from '../types';

// Constants
const GENRES = [
  { label: 'Pop', color: '#ec4899' },
  { label: 'Rock', color: '#f97316' },
  { label: 'Jazz', color: '#a78bfa' },
  { label: 'Electronic', color: '#38bdf8' },
  { label: 'Hip-Hop', color: '#facc15' },
  { label: 'Classical', color: '#4ade80' },
  { label: 'R&B', color: '#fb923c' },
  { label: 'Country', color: '#a3e635' },
];

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: { opacity: 1, y: 0, transition: { staggerChildren: 0.06 } },
};
const item = { hidden: { opacity: 0, y: 24 }, show: { opacity: 1, y: 0 } };

interface InputProps {
  onSelectItem: (item: HeaderItem) => void;
}

/**
 * -------------------------------------------------------
 * Explore View — Genres, Top Charts, AI Prompt
 * -------------------------------------------------------
 * @returns The rendered ExplorePage component
 * -------------------------------------------------------
 */
export function ExplorePage({ onSelectItem }: InputProps) {
  const [mood, setMood] = useState('');
  const [generating, setGenerating] = useState(false);
  const [trendingSongs, setTrendingSongs] = useState<TrendingResponse[]>([]);
  const [trendingArtists, setTrendingArtists] = useState<TrendingResponse[]>([]);

  const handleGenerate = () => {
    if (!mood.trim()) return;
    setGenerating(true);
    // TODO: wire to AI/recommendations endpoint
    setTimeout(() => setGenerating(false), 1500);
  };

  useEffect(() => {
    getTrendingItems("song", 5).then((trending) => {
      console.log("Trending songs:", trending);
      setTrendingSongs(trending);
    }).catch((error) => {
      console.error("Error fetching trending songs:", error);
    });
    getTrendingItems("artist", 5).then((trending) => {
      console.log("Trending artists:", trending);
      setTrendingArtists(trending);
    }).catch((error) => {
      console.error("Error fetching trending artists:", error);
    });
  }, []);

  return (
    <motion.div className="view explore-view" variants={fadeUp} initial="hidden" animate="show">

      {/* Genre Grid */}
      <motion.section className="home-section" variants={item}>
        <h2 className="section-title">Browse Genres</h2>
        <div className="genre-grid">
          {GENRES.map(({ label, color }) => (
            <motion.div
              key={label}
              className="genre-card"
              style={{ '--genre-color': color } as React.CSSProperties}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.96 }}
            >
              {label}
            </motion.div>
          ))}
        </div>
      </motion.section>

      {/* Top Charts */}
      <motion.section className="home-section charts-section" variants={item}>
        <h2 className="section-title">Top Charts</h2>
        <div className="charts-columns">
          <div className="charts-col">
            <h3 className="charts-col__title">Top Songs</h3>
            <div className="trending-list">
              {trendingSongs.map((song) => (
                <div
                  key={song.id}
                  className="trending-item"
                  onClick={() => onSelectItem({ id: song.id, name: song.name, type: 'songs' })}
                >
                  {song.cover_art && <img src={song.cover_art} alt={song.name} className="trending-item__image" />}
                  <div className="trending-item__info">
                    <span className="trending-item__name">{song.name}</span>
                    <span className="trending-item__count">{song.count} plays</span>
                  </div>
                </div>
              ))}
              {trendingSongs.length === 0 && <p className="section-placeholder">No trending songs found</p>}
            </div>
          </div>
          <div className="charts-col">
            <h3 className="charts-col__title">Top Artists</h3>
            <div className="trending-list">
              {trendingArtists.map((artist) => (
                <div
                  key={artist.id}
                  className="trending-item"
                  onClick={() => onSelectItem({ id: artist.id, name: artist.name, type: 'artists' })}
                >
                  {artist.cover_art && <img src={artist.cover_art} alt={artist.name} className="trending-item__image" />}
                  <div className="trending-item__info">
                    <span className="trending-item__name">{artist.name}</span>
                    <span className="trending-item__count">{artist.count} listeners</span>
                  </div>
                </div>
              ))}
              {trendingArtists.length === 0 && <p className="section-placeholder">No trending artists found</p>}
            </div>
          </div>
        </div>
      </motion.section>

      {/* AI Mood Prompt */}
      <motion.section className="home-section" variants={item}>
        <h2 className="section-title">Made For You</h2>
        <div className="ai-prompt-box">
          <Sparkles size={20} className="ai-prompt__icon" />
          <input
            className="ai-prompt__input"
            placeholder="Describe a mood to generate music…"
            value={mood}
            onChange={(e) => setMood(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
          />
          <motion.button
            className="ai-prompt__btn"
            onClick={handleGenerate}
            whileTap={{ scale: 0.95 }}
          >
            {generating ? '…' : 'Generate'}
          </motion.button>
        </div>
      </motion.section>

    </motion.div>
  );
}
