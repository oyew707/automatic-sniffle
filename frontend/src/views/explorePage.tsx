/**
 * -------------------------------------------------------
 * Explore View — Genres, Top Charts, AI Prompt
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import { useAuth } from '@clerk/clerk-react';
import { motion } from 'framer-motion';
import { Sparkles, CheckCircle2, AlertCircle, ArrowRight, Music, User } from 'lucide-react';
import { generateSong, getTrendingItems } from '../api';
import { USE_MOCK_DATA } from '../env';
import { usePlayerStore } from '../store/playerStore';
import type { HeaderItem } from '../components/header';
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

const DURATION_OPTIONS: Array<{ label: string; value: number | null }> = [
  { label: 'Auto', value: null },
  { label: '30s',  value: 30 },
  { label: '45s',  value: 45 },
  { label: '90s',  value: 90 },
];

const fadeUp = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0, transition: { duration: 0.18, staggerChildren: 0.04 } },
};
const item = { hidden: { opacity: 0, y: 12 }, show: { opacity: 1, y: 0 } };

interface InputProps {
  onSelectItem?: (item: HeaderItem) => void;
}

/**
 * -------------------------------------------------------
 * Explore View — Genres, Top Charts, AI Prompt
 * -------------------------------------------------------
 * @param props - Optional item selection callback (InputProps)
 * @returns The rendered ExplorePage component
 * -------------------------------------------------------
 */
export function ExplorePage({ onSelectItem }: InputProps = {}) {
  const [mood, setMood] = useState('');
  const [durationSeconds, setDurationSeconds] = useState<number | null>(null);
  const [generating, setGenerating] = useState(false);
  const [statusMessage, setStatusMessage] = useState<{ kind: 'success' | 'error'; text: string } | null>(null);
  const [trendingSongs, setTrendingSongs] = useState<TrendingResponse[]>([]);
  const [trendingArtists, setTrendingArtists] = useState<TrendingResponse[]>([]);
  const { getToken } = useAuth();
  const { setActivePage, setLibraryTab } = usePlayerStore();

  const handleGenerate = async () => {
    const trimmed = mood.trim();
    if (!trimmed || generating) return;

    setGenerating(true);
    setStatusMessage(null);
    try {
      const token = USE_MOCK_DATA ? 'mock-token' : await getToken();
      if (!token) {
        setStatusMessage({
          kind: 'error',
          text: 'Please sign in to generate AI tracks.',
        });
        return;
      }
      await generateSong({ mood: trimmed, duration_seconds: durationSeconds }, token);
      setMood('');
      setStatusMessage({
        kind: 'success',
        text: `Queued "${trimmed}" for Stable Audio generation.`,
      });
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to queue track generation.';
      setStatusMessage({
        kind: 'error',
        text: `${message} Check your connection and try again.`,
      });
    } finally {
      setGenerating(false);
    }
  };

  const handleViewGenerated = () => {
    setLibraryTab('generated');
    setActivePage({ kind: 'view', view: 'library' });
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
              {trendingSongs.map((song, idx) => (
                <div
                  key={song.id}
                  className="trending-item"
                  onClick={() => onSelectItem?.({ id: song.id, name: song.name, type: 'songs' })}
                >
                  <span className="trending-item__rank">{idx + 1}</span>
                  {song.cover_art ? (
                    <img src={song.cover_art} alt={song.name} className="trending-item__image" loading="lazy" />
                  ) : (
                    <div className="trending-item__image trending-item__image--placeholder" aria-hidden="true">
                      <Music size={16} />
                    </div>
                  )}
                  <div className="trending-item__info">
                    <span className="trending-item__name">{song.name}</span>
                    <span className="trending-item__count">
                      {song.count.toLocaleString()} {song.count === 1 ? 'play' : 'plays'}
                    </span>
                  </div>
                </div>
              ))}
              {trendingSongs.length === 0 && <p className="section-placeholder">No trending songs found</p>}
            </div>
          </div>
          <div className="charts-col">
            <h3 className="charts-col__title">Top Artists</h3>
            <div className="trending-list">
              {trendingArtists.map((artist, idx) => (
                <div
                  key={artist.id}
                  className="trending-item"
                  onClick={() => onSelectItem?.({ id: artist.id, name: artist.name, type: 'artists' })}
                >
                  <span className="trending-item__rank">{idx + 1}</span>
                  {artist.cover_art ? (
                    <img
                      src={artist.cover_art}
                      alt={artist.name}
                      className="trending-item__image trending-item__image--round"
                      loading="lazy"
                    />
                  ) : (
                    <div
                      className="trending-item__image trending-item__image--round trending-item__image--placeholder"
                      aria-hidden="true"
                    >
                      <User size={16} />
                    </div>
                  )}
                  <div className="trending-item__info">
                    <span className="trending-item__name">{artist.name}</span>
                    <span className="trending-item__count">
                      {artist.count.toLocaleString()} {artist.count === 1 ? 'listen' : 'listens'}
                    </span>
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
          <Sparkles size={18} className="ai-prompt__icon" aria-hidden="true" />
          <input
            className="ai-prompt__input"
            aria-label="Mood prompt for AI music generation"
            placeholder="Describe a mood to generate music…"
            value={mood}
            onChange={(e) => setMood(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleGenerate()}
            disabled={generating}
          />
          <div className="ai-duration-row" role="group" aria-label="Track duration">
            {DURATION_OPTIONS.map((opt) => (
              <button
                key={opt.label}
                type="button"
                className={`ai-duration-chip ${durationSeconds === opt.value ? 'ai-duration-chip--active' : ''}`}
                aria-pressed={durationSeconds === opt.value}
                onClick={() => setDurationSeconds(opt.value)}
                disabled={generating}
              >
                {opt.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            className="ai-prompt__btn"
            onClick={handleGenerate}
            disabled={generating || !mood.trim()}
          >
            {generating ? 'Queuing…' : 'Generate'}
          </button>
        </div>

        {statusMessage && (
          <div
            className={`ai-feedback ai-feedback--${statusMessage.kind}`}
            role={statusMessage.kind === 'error' ? 'alert' : 'status'}
          >
            {statusMessage.kind === 'success'
              ? <CheckCircle2 size={16} aria-hidden="true" />
              : <AlertCircle size={16} aria-hidden="true" />
            }
            <span className="ai-feedback__text">{statusMessage.text}</span>
            {statusMessage.kind === 'success' && (
              <button
                type="button"
                className="ai-feedback__cta"
                onClick={handleViewGenerated}
              >
                View in Generated <ArrowRight size={14} aria-hidden="true" />
              </button>
            )}
          </div>
        )}
      </motion.section>

    </motion.div>
  );
}
