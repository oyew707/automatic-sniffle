/**
 * -------------------------------------------------------
 * Global Player — Unified Mini & Fullscreen Player
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-17"
 * -------------------------------------------------------
 */

// Imports
import { useAuth } from "@clerk/clerk-react";
import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Heart,
    ListMusic,
    ChevronDown,
    Mic2,
    ChevronUp,
    Sparkles,
} from 'lucide-react';
import AudioPlayer from 'react-h5-audio-player';
import 'react-h5-audio-player/lib/styles.css';
import { usePlayerStore } from '../store/playerStore';
import { getLyrics, getSongMetadata, streamUrl } from '../api';
import { USE_MOCK_DATA } from '../env';
import { useTrackPreload } from '../hooks/useTrackPreload';
import { isAiGeneratedSong, type LyricLine, type SongMetadata } from '../types';
import { parseBlob } from 'music-metadata';


/**
 * -------------------------------------------------------
 * Unified mini and fullscreen portal audio player with lyrics,
 * AI attribution, Clerk streaming auth, and next-track preloading.
 * -------------------------------------------------------
 * @returns Rendered player portal or null when no track is loaded (React.ReactPortal | null)
 * -------------------------------------------------------
 */
export function GlobalAudioPlayer() {
    const { getToken } = useAuth();
    const {
        currentTrack, queue, playerOpen, setPlayerOpen, setQueueOpen,
        setActivePage, playNext, playPrevious, toggleLike, isLiked,
        isPlaying, setIsPlaying, lyricsVisible, setLyricsVisible,
    } = usePlayerStore();

    const [metadata, setMetadata] = useState<SongMetadata | null>(null);
    const [isExpanded, setIsExpanded] = useState(false);
    const [coverUrl, setCoverUrl] = useState<string | null>(null);
    const [currentTime, setCurrentTime] = useState<number>(0);
    const [duration, setDuration] = useState<number>(0);
    const [lyrics, setLyrics] = useState<LyricLine[]>([]);
    const [authToken, setAuthToken] = useState<string | null>(null);
    const coverUrlRef = useRef<string | null>(null);
    const audioRef = useRef<AudioPlayer>(null);

    const nextTrack = queue[0];
    const remainingSeconds = duration > 0 ? duration - currentTime : Infinity;
    useTrackPreload(nextTrack, authToken, Boolean(currentTrack && nextTrack && remainingSeconds <= 15));

    // ── Load metadata + cover + lyrics when track changes ──────────────────────
    useEffect(() => {
        if (!currentTrack) return;
        let cancelled = false;
        setCurrentTime(0);
        setDuration(currentTrack.meta?.duration ?? currentTrack.duration ?? 0);

        if (coverUrlRef.current) {
            URL.revokeObjectURL(coverUrlRef.current);
            coverUrlRef.current = null;
            setCoverUrl(null);
        }

        getSongMetadata(currentTrack.song_id).then((meta) => {
            if (cancelled) return;
            setMetadata(meta);
            if (meta?.cover_art) setCoverUrl(meta.cover_art);
            if (meta?.duration) setDuration(meta.duration);
        }).catch(console.error);

        const tokenPromise = USE_MOCK_DATA ? Promise.resolve<string | null>('mock-token') : getToken();
        tokenPromise.then((t) => {
            if (cancelled) return;
            const tokenVal = t;
            setAuthToken(tokenVal);
            if (USE_MOCK_DATA) return;
            fetch(streamUrl(currentTrack.song_id), tokenVal ? { headers: { 'Authorization': `Bearer ${tokenVal}` } } : undefined)
                .then((r) => r.blob())
                .then((b) => parseBlob(b))
                .then((parsed) => {
                    if (cancelled) return;
                    const pic = parsed.common.picture?.[0];
                    if (pic && !coverUrlRef.current) {
                        const url = URL.createObjectURL(
                            new Blob([new Uint8Array(pic.data)], { type: pic.format })
                        );
                        coverUrlRef.current = url;
                        setCoverUrl(url);
                    }
                }).catch(() => { });
        }).catch(console.error);

        getLyrics(currentTrack.song_id).then((l) => { if (!cancelled) setLyrics(l); }).catch(() => { });

        return () => { cancelled = true; };
    }, [currentTrack, getToken]);

    useEffect(() => () => {
        if (coverUrlRef.current) URL.revokeObjectURL(coverUrlRef.current);
    }, []);

    const activeLine = lyricsVisible
        ? lyrics.reduce((best, line, i) =>
            line.start <= currentTime && (!line.end || line.end > currentTime) ? i : best, -1)
        : -1;

    if (!currentTrack) return null;

    const isAiTrack = isAiGeneratedSong(currentTrack) || Boolean(metadata?.generated_for_user_id);
    const generationMood = metadata?.generation_mood ?? currentTrack.meta?.generation_mood ?? null;
    const primaryArtistId = currentTrack.artist_ids?.[0] ?? null;
    const artistLabel = currentTrack.artist_names?.join(', ') ?? '';
    const resolvedCover = coverUrl || currentTrack.meta?.cover_art || currentTrack.cover_art || null;
    const liked = isLiked(currentTrack.song_id, 'song');

    const handleOpenArtist = (artistId: string) => {
        setActivePage({ kind: 'artist', id: artistId });
        setPlayerOpen(false);
    };

    const renderFullscreen = () => (
        <motion.div
            className={playerOpen ? "fp-overlay" : "mini-player"}
            initial={false}
            animate={{ y: 0 }}
        >
            <AnimatePresence>
                {playerOpen && (
                    <motion.div
                        key="ambient"
                        className="fp-ambient"
                        style={resolvedCover ? { backgroundImage: `url(${resolvedCover})` } : undefined}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                    />
                )}
            </AnimatePresence>

            <motion.div
                className={playerOpen ? "fp-glass" : "mini-player__inner"}
                layout={playerOpen}
            >
                <AnimatePresence>
                    {playerOpen && (
                        <motion.div
                            key="topbar"
                            className="fp-topbar"
                            initial={{ opacity: 0, y: -10 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -10 }}
                        >
                            <button
                                type="button"
                                className="fp-icon-btn"
                                aria-label="Minimize player"
                                onClick={() => setPlayerOpen(false)}
                            >
                                <ChevronDown size={22} aria-hidden="true" />
                            </button>
                            <span className="fp-topbar__title">Now Playing</span>
                            <button
                                type="button"
                                className="fp-icon-btn"
                                aria-label="Open queue"
                                onClick={() => { setQueueOpen(true); setPlayerOpen(false); }}
                            >
                                <ListMusic size={22} aria-hidden="true" />
                            </button>
                        </motion.div>
                    )}
                </AnimatePresence>

                <div
                    className={playerOpen ? "fp-body" : "mini-player__content"}
                >
                    <AnimatePresence mode="wait">
                        {playerOpen ? (
                            <motion.div
                                key="full-meta"
                                initial={{ opacity: 0, scale: 0.96 }}
                                animate={{ opacity: 1, scale: 1 }}
                                exit={{ opacity: 0, scale: 0.96 }}
                                className="fp-meta-wrapper"
                            >
                                <motion.div
                                    className="fp-art-wrap"
                                    animate={{ scale: isPlaying ? 1 : 0.94 }}
                                    transition={{ type: 'spring', stiffness: 220, damping: 24 }}
                                >
                                    {resolvedCover
                                        ? <img src={resolvedCover} alt={currentTrack.title} className="fp-art" />
                                        : <div className="fp-art fp-art--placeholder">♪</div>
                                    }
                                </motion.div>

                                <div className="fp-meta">
                                    <div className="fp-meta__row">
                                        <div>
                                            <div className="fp-meta__title-row">
                                                <h2 className="fp-meta__title">{currentTrack.title}</h2>
                                                {isAiTrack && (
                                                    <span className="ai-badge" title="Generated by Sniffle AI">
                                                        <Sparkles size={12} aria-hidden="true" /> AI Generated
                                                    </span>
                                                )}
                                            </div>
                                            {primaryArtistId && artistLabel ? (
                                                <button
                                                    type="button"
                                                    className="fp-meta__artist-btn"
                                                    onClick={() => handleOpenArtist(primaryArtistId)}
                                                >
                                                    {artistLabel}
                                                </button>
                                            ) : (
                                                <p className="fp-meta__artist">{artistLabel}</p>
                                            )}
                                            {generationMood && (
                                                <p className="fp-meta__prompt">Prompt: {generationMood}</p>
                                            )}
                                        </div>
                                        <motion.button
                                            type="button"
                                            className={`fp-like-btn ${liked ? 'fp-like-btn--active' : ''}`}
                                            aria-label={liked ? 'Unlike track' : 'Like track'}
                                            onClick={() => toggleLike(authToken, currentTrack.song_id, 'song')}
                                            whileTap={{ scale: 0.86 }}
                                        >
                                            <Heart size={22} fill={liked ? 'currentColor' : 'none'} aria-hidden="true" />
                                        </motion.button>
                                    </div>
                                    {metadata?.description && (
                                        <div className="fp-meta__desc-container">
                                            <p className={`fp-meta__desc ${isExpanded ? 'is-expanded' : 'is-clamped'}`}>
                                                {metadata.description}
                                            </p>
                                            <button
                                                type="button"
                                                onClick={() => setIsExpanded(!isExpanded)}
                                                className="fp-meta__toggle-btn"
                                            >
                                                {isExpanded ? 'Show less' : 'Show more'}
                                            </button>
                                        </div>
                                    )}
                                    {metadata?.genres && metadata.genres.length > 0 && (
                                        <p className="fp-meta__tags">
                                            {metadata.genres.join(' · ')} · {metadata.explicit ? 'Explicit' : 'Clean'}
                                        </p>
                                    )}
                                </div>
                            </motion.div>
                        ) : (
                            <motion.div
                                key="mini-info"
                                initial={{ opacity: 0, y: 6 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -6 }}
                                className="mini-player__header"
                            >
                                <button
                                    type="button"
                                    className="mini-player__info"
                                    onClick={() => setPlayerOpen(true)}
                                    aria-label={`Open full player for ${currentTrack.title}`}
                                >
                                    {resolvedCover ? (
                                        <img
                                            src={resolvedCover}
                                            alt={currentTrack.title}
                                            className="mini-player__thumb"
                                        />
                                    ) : (
                                        <div className="mini-player__thumb mini-player__thumb--placeholder" aria-hidden="true">
                                            ♪
                                        </div>
                                    )}
                                    <div className="mini-player__track">
                                        <div className="mini-player__title-row">
                                            <p className="mini-player__title">{currentTrack.title}</p>
                                            {isAiTrack && (
                                                <span className="ai-badge ai-badge--compact" title="Generated by Sniffle AI">
                                                    <Sparkles size={11} aria-hidden="true" /> AI
                                                </span>
                                            )}
                                        </div>
                                        {artistLabel && <p className="mini-player__artist">{artistLabel}</p>}
                                    </div>
                                    <ChevronUp size={16} className="mini-player__expand" aria-hidden="true" />
                                </button>

                                <div className="mini-player__mobile-actions">
                                    <motion.button
                                        type="button"
                                        className={`fp-like-btn ${liked ? 'fp-like-btn--active' : ''}`}
                                        aria-label={liked ? 'Unlike track' : 'Like track'}
                                        onClick={() => toggleLike(authToken, currentTrack.song_id, 'song')}
                                        whileTap={{ scale: 0.86 }}
                                    >
                                        <Heart size={18} fill={liked ? 'currentColor' : 'none'} aria-hidden="true" />
                                    </motion.button>
                                    <button
                                        type="button"
                                        className="fp-icon-btn"
                                        aria-label="Open queue"
                                        onClick={() => setQueueOpen(true)}
                                    >
                                        <ListMusic size={18} aria-hidden="true" />
                                    </button>
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>

                    <AudioPlayer
                        ref={audioRef}
                        src={streamUrl(currentTrack.song_id, authToken)}
                        autoPlay
                        autoPlayAfterSrcChange
                        showSkipControls
                        showJumpControls
                        progressJumpSteps={{ backward: 10000, forward: 10000 }}
                        onClickPrevious={playPrevious}
                        onClickNext={playNext}
                        onEnded={playNext}
                        onPlay={() => setIsPlaying(true)}
                        onPause={() => setIsPlaying(false)}
                        onListen={(e) => {
                            const audioEl = e.target as HTMLAudioElement;
                            setCurrentTime(audioEl.currentTime);
                            if (Number.isFinite(audioEl.duration) && audioEl.duration > 0) {
                                setDuration(audioEl.duration);
                            }
                        }}
                        listenInterval={250}
                        className={playerOpen ? "fp-audio-player" : "mini-player__audio"}
                    />

                    <AnimatePresence mode="wait">
                        {playerOpen ? (
                            <motion.div
                                key="full-lyrics"
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                exit={{ opacity: 0 }}
                                className="fp-lyrics-section"
                            >
                                <button
                                    type="button"
                                    className={`fp-lyrics-toggle ${lyricsVisible ? 'fp-lyrics-toggle--active' : ''}`}
                                    onClick={() => setLyricsVisible(!lyricsVisible)}
                                >
                                    <Mic2 size={16} aria-hidden="true" />
                                    {lyricsVisible ? 'Hide Lyrics' : 'Show Lyrics'}
                                </button>

                                <AnimatePresence>
                                    {lyricsVisible && (
                                        <motion.div
                                            className="fp-lyrics"
                                            initial={{ opacity: 0, height: 0 }}
                                            animate={{ opacity: 1, height: 'auto' }}
                                            exit={{ opacity: 0, height: 0 }}
                                        >
                                            {lyrics.length === 0
                                                ? <p className="fp-lyrics__empty">No lyrics available.</p>
                                                : (() => {
                                                    const startIndex = Math.max(0, activeLine - 2);
                                                    const endIndex = Math.min(lyrics.length, activeLine + 3);
                                                    const visibleLyrics = lyrics.slice(startIndex, endIndex);

                                                    return visibleLyrics.map((line, i) => {
                                                        const originalIndex = startIndex + i;
                                                        return (
                                                            <motion.p
                                                                key={originalIndex}
                                                                className={`fp-lyrics__line ${originalIndex === activeLine ? 'fp-lyrics__line--active' : ''}`}
                                                                initial={{ opacity: 0, y: 10 }}
                                                                animate={{
                                                                    opacity: originalIndex === activeLine ? 1 : 0.4,
                                                                    scale: originalIndex === activeLine ? 1.04 : 1,
                                                                    y: 0
                                                                }}
                                                                exit={{ opacity: 0, y: -10 }}
                                                            >
                                                                {line.text || '♪'}
                                                            </motion.p>
                                                        );
                                                    });
                                                })()
                                            }
                                        </motion.div>
                                    )}
                                </AnimatePresence>
                            </motion.div>
                        ) : (
                            <div key="mini-actions" className="mini-player__desktop-actions">
                                <motion.button
                                    type="button"
                                    className={`fp-like-btn ${liked ? 'fp-like-btn--active' : ''}`}
                                    aria-label={liked ? 'Unlike track' : 'Like track'}
                                    onClick={() => toggleLike(authToken, currentTrack.song_id, 'song')}
                                    whileTap={{ scale: 0.86 }}
                                >
                                    <Heart size={18} fill={liked ? 'currentColor' : 'none'} aria-hidden="true" />
                                </motion.button>
                                <button
                                    type="button"
                                    className="fp-icon-btn"
                                    aria-label="Open queue"
                                    onClick={() => setQueueOpen(true)}
                                >
                                    <ListMusic size={18} aria-hidden="true" />
                                </button>
                            </div>
                        )}
                    </AnimatePresence>
                </div>
            </motion.div>
        </motion.div>
    );
    // Use a portal to ensure the fullscreen overlay can cover everything
    return createPortal(
        renderFullscreen(),
        document.body
    );
}