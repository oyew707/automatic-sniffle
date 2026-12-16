/**
 * -------------------------------------------------------
 * Fullscreen Player Portal — Ambient bg, Metadata, Lyrics
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = \"2026-12-15\"
 * -------------------------------------------------------
 */

// Imports
import { useAuth } from "@clerk/clerk-react";
import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
    Heart,
    ListMusic, ChevronDown, Mic2, Sparkles,
} from 'lucide-react';
import AudioPlayer from 'react-h5-audio-player';
import 'react-h5-audio-player/lib/styles.css';
import { usePlayerStore } from '../store/playerStore';
import { getLyrics, getSongMetadata, streamUrl } from '../api';
import { USE_MOCK_DATA } from '../env';
import { isAiGeneratedSong } from '../types';
import type { LyricLine, SongMetadata } from '../types';
import { useTrackPreload } from '../hooks/useTrackPreload';
import { parseBlob } from 'music-metadata';

// Constants

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
export function FullscreenPlayer() {
    const {
        currentTrack, queue, playerOpen, setPlayerOpen, setQueueOpen,
        playNext, playPrevious, toggleLike, isLiked,
        isPlaying, setIsPlaying, lyricsVisible, setLyricsVisible, setActivePage,
    } = usePlayerStore();

    const [metadata, setMetadata] = useState<SongMetadata | null>(null);
    const [coverUrl, setCoverUrl] = useState<string | null>(null);
    const [lyrics, setLyrics] = useState<LyricLine[]>([]);
    const [currentTime, setCurrentTime] = useState(0);
    const [authToken, setAuthToken] = useState<string | null>(null);
    const coverUrlRef = useRef<string | null>(null);
    const audioRef = useRef<AudioPlayer>(null);

    const { getToken } = useAuth();

    // ── Load metadata + cover + lyrics + auth token when track changes ─────────
    useEffect(() => {
        if (!currentTrack) return;
        let cancelled = false;

        setCurrentTime(0);

        // Revoke previous blob URL
        if (coverUrlRef.current) {
            URL.revokeObjectURL(coverUrlRef.current);
            coverUrlRef.current = null;
            setCoverUrl(null);
        }

        getSongMetadata(currentTrack.song_id).then((meta) => {
            if (cancelled) return;
            setMetadata(meta);
            if (meta.cover_art) setCoverUrl(meta.cover_art);
        }).catch(console.error);

        // Resolve Clerk token for authenticated audio streaming + embedded cover fallback
        getToken().then((t) => {
            if (cancelled) return;
            setAuthToken(t ?? null);
            if (USE_MOCK_DATA) return;
            fetch(streamUrl(currentTrack.song_id), t ? { headers: { 'Authorization': `Bearer ${t}` } } : undefined)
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

        // Lyrics
        getLyrics(
            currentTrack.song_id,
        ).then((l) => { if (!cancelled) setLyrics(l); });

        return () => { cancelled = true; };
    }, [currentTrack, getToken]);

    const duration = metadata?.duration ?? currentTrack?.meta?.duration ?? 0;
    const shouldPreloadNext = Boolean(
        currentTrack &&
        queue[0] &&
        isPlaying &&
        ((duration > 0 && duration <= 45) || (duration > 45 && duration - currentTime <= 15)),
    );
    useTrackPreload(queue[0], authToken, shouldPreloadNext);

    useEffect(() => () => {
        if (coverUrlRef.current) URL.revokeObjectURL(coverUrlRef.current);
    }, []);

    // Active lyric line
    const activeLine = lyricsVisible
        ? lyrics.reduce((best, line, i) =>
            line.time <= currentTime ? i : best, -1)
        : -1;

    if (!currentTrack) return null;

    const playerContent = (
        <AnimatePresence>
            {playerOpen && (
                <motion.div
                    className="fp-overlay"
                    initial={{ opacity: 0, scale: 0.96 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.96 }}
                    transition={{ type: 'spring', stiffness: 260, damping: 28 }}
                >
                    {/* Ambient background */}
                    {coverUrl && (
                        <div
                            className="fp-ambient"
                            style={{ backgroundImage: `url(${coverUrl})` }}
                        />
                    )}

                    {/* Glass card */}
                    <div className="fp-glass">
                        {/* Top bar */}
                        <div className="fp-topbar">
                            <button className="fp-icon-btn" onClick={() => setPlayerOpen(false)} title="Minimise">
                                <ChevronDown size={22} />
                            </button>
                            <span className="fp-topbar__title">Now Playing</span>
                            <button className="fp-icon-btn" onClick={() => setQueueOpen(true)} title="Queue">
                                <ListMusic size={22} />
                            </button>
                        </div>

                        <div className="fp-body">
                            {/* Album art */}
                            <motion.div
                                className="fp-art-wrap"
                                animate={{ scale: isPlaying ? 1 : 0.92 }}
                                transition={{ type: 'spring', stiffness: 200, damping: 20 }}
                            >
                                {coverUrl
                                    ? <img src={coverUrl} alt={currentTrack.title} className="fp-art" />
                                    : <div className="fp-art fp-art--placeholder">♪</div>
                                }
                            </motion.div>

                            {/* Meta */}
                            <div className="fp-meta">
                                <div className="fp-meta__row">
                                    <div>
                                        <div className="fp-meta__title-row">
                                            <h2 className="fp-meta__title">{currentTrack.title}</h2>
                                            {isAiGeneratedSong(currentTrack) && (
                                                <span className="ai-badge" aria-label="AI Generated track">
                                                    <Sparkles size={12} aria-hidden="true" />
                                                    AI Generated
                                                </span>
                                            )}
                                        </div>
                                        {currentTrack.artist_ids?.[0] && currentTrack.artist_names?.[0] ? (
                                            <button
                                                type="button"
                                                className="fp-meta__artist-btn"
                                                onClick={() => {
                                                    setPlayerOpen(false);
                                                    setActivePage({ kind: 'artist', id: currentTrack.artist_ids![0] });
                                                }}
                                            >
                                                {currentTrack.artist_names.join(', ')}
                                            </button>
                                        ) : (
                                            <p className="fp-meta__artist">{currentTrack.artist_names?.join(', ')}</p>
                                        )}
                                    </div>
                                    <motion.button
                                        className={`fp-like-btn ${isLiked(currentTrack.song_id) ? 'fp-like-btn--active' : ''}`}
                                        onClick={() => toggleLike(currentTrack.song_id)}
                                        whileTap={{ scale: 0.8 }}
                                        aria-label={isLiked(currentTrack.song_id) ? 'Unlike track' : 'Like track'}
                                    >
                                        <Heart size={22} fill={isLiked(currentTrack.song_id) ? 'currentColor' : 'none'} />
                                    </motion.button>
                                </div>
                                {(metadata?.generation_mood || currentTrack.meta?.generation_mood) && (
                                    <p className="fp-meta__prompt">
                                        Prompt: {metadata?.generation_mood ?? currentTrack.meta?.generation_mood}
                                    </p>
                                )}
                                {metadata?.description && (
                                    <p className="fp-meta__desc">{metadata.description}</p>
                                )}
                                {metadata?.genres && (
                                    <p className="fp-meta__tags">
                                        {metadata.genres.join(' · ')} · {metadata.explicit ? 'Explicit' : 'Clean'}
                                    </p>
                                )}
                            </div>

                            {/* Audio controls */}
                            <AudioPlayer
                                ref={audioRef}
                                src={streamUrl(currentTrack.song_id, authToken)}
                                autoPlay
                                autoPlayAfterSrcChange
                                showSkipControls
                                onClickPrevious={playPrevious}
                                onClickNext={playNext}
                                onEnded={playNext}
                                onPlay={() => setIsPlaying(true)}
                                onPause={() => setIsPlaying(false)}
                                onListen={(e) => setCurrentTime((e.target as HTMLAudioElement).currentTime)}
                                listenInterval={250}
                                className="fp-audio-player"
                            />

                            {/* Lyrics toggle */}
                            <button
                                className={`fp-lyrics-toggle ${lyricsVisible ? 'fp-lyrics-toggle--active' : ''}`}
                                onClick={() => setLyricsVisible(!lyricsVisible)}
                            >
                                <Mic2 size={16} />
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
                                            : lyrics.map((line, i) => (
                                                <motion.p
                                                    key={i}
                                                    className={`fp-lyrics__line ${i === activeLine ? 'fp-lyrics__line--active' : ''}`}
                                                    animate={{ opacity: i === activeLine ? 1 : 0.4, scale: i === activeLine ? 1.04 : 1 }}
                                                >
                                                    {line.text || '♪'}
                                                </motion.p>
                                            ))
                                        }
                                    </motion.div>
                                )}
                            </AnimatePresence>
                        </div>
                    </div>
                </motion.div>
            )}
        </AnimatePresence>
    );

    return createPortal(playerContent, document.body);
}