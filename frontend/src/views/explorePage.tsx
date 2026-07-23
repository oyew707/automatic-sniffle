/**
 * -------------------------------------------------------
 * Explore View — Genres, Top Charts, AI Prompt
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useState } from 'react';
import { motion } from 'framer-motion';
import { Sparkles } from 'lucide-react';

// Constants
const GENRES = [
  { label: 'Pop',        color: '#ec4899' },
  { label: 'Rock',       color: '#f97316' },
  { label: 'Jazz',       color: '#a78bfa' },
  { label: 'Electronic', color: '#38bdf8' },
  { label: 'Hip-Hop',    color: '#facc15' },
  { label: 'Classical',  color: '#4ade80' },
  { label: 'R&B',        color: '#fb923c' },
  { label: 'Country',    color: '#a3e635' },
];

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show:   { opacity: 1, y: 0, transition: { staggerChildren: 0.06 } },
};
const item = { hidden: { opacity: 0, y: 24 }, show: { opacity: 1, y: 0 } };

/**
 * -------------------------------------------------------
 * Explore View — Genres, Top Charts, AI Prompt
 * -------------------------------------------------------
 * @returns The rendered ExplorePage component
 * -------------------------------------------------------
 */
export function ExplorePage() {
  const [mood, setMood] = useState('');
  const [generating, setGenerating] = useState(false);

  const handleGenerate = () => {
    if (!mood.trim()) return;
    setGenerating(true);
    // TODO: wire to AI/recommendations endpoint
    setTimeout(() => setGenerating(false), 1500);
  };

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
            <p className="section-placeholder">Wire to /api/trending/songs</p>
          </div>
          <div className="charts-col">
            <h3 className="charts-col__title">Top Artists</h3>
            <p className="section-placeholder">Wire to /api/trending/artists</p>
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
