/**
 * -------------------------------------------------------
 * Global Player — Unified Mini & Fullscreen Player
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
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
    ChevronUp
} from 'lucide-react';
import AudioPlayer from 'react-h5-audio-player';
import 'react-h5-audio-player/lib/styles.css';
import { usePlayerStore } from '../store/playerStore';
import { getLyrics, getSongMetadata, streamUrl } from '../api';
import type { LyricLine, SongMetadata } from '../types';
import { parseBlob } from 'music-metadata';


export function GlobalAudioPlayer() {
    const { getToken } = useAuth();
    const {
        currentTrack, playerOpen, setPlayerOpen, setQueueOpen,
        playNext, playPrevious, toggleLike, isLiked,
        isPlaying, setIsPlaying, lyricsVisible, setLyricsVisible,
    } = usePlayerStore();

    const [metadata, setMetadata] = useState<SongMetadata | null>(null);
    const [isExpanded, setIsExpanded] = useState(false);
    const [coverUrl, setCoverUrl] = useState<string | null>(null);
    const [currentTime, setCurrentTime] = useState<number>(0);
    const [lyrics, setLyrics] = useState<LyricLine[]>([]);
    const [authToken, setAuthToken] = useState<string | null>(null);
    const coverUrlRef = useRef<string | null>(null);
    const audioRef = useRef<AudioPlayer>(null);

    // ── Load metadata + cover + lyrics when track changes ──────────────────────
    useEffect(() => {
        if (!currentTrack) return;
        let cancelled = false;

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

        getToken().then((t) => {
            const tokenVal = t;
            setAuthToken(tokenVal);
            fetch(streamUrl(currentTrack.song_id), t ? { headers: { 'Authorization': `Bearer ${tokenVal}` } } : undefined)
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

        getLyrics(currentTrack.song_id).then((l) => { if (!cancelled) setLyrics(l); });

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
                        style={{ backgroundImage: `url(${coverUrl})` }}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                    />
                )}
            </AnimatePresence>

            <motion.div
                className={playerOpen ? "fp-glass" : ""}
                style={!playerOpen ? { display: 'contents' } : {}}
                layout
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
                            <button className="fp-icon-btn" onClick={() => setPlayerOpen(false)}>
                                <ChevronDown size={22} />
                            </button>
                            <span className="fp-topbar__title">Now Playing</span>
                            <button className="fp-icon-btn" onClick={() => { setQueueOpen(true); setPlayerOpen(false); }}>
                                <ListMusic size={22} />
                            </button>
                        </motion.div>
                    )}
                </AnimatePresence>

                <div
                    className={playerOpen ? "fp-body" : ""}
                    style={!playerOpen ? { display: 'contents' } : {}}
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
                                    animate={{ scale: isPlaying ? 1 : 0.92 }}
                                    transition={{ type: 'spring', stiffness: 200, damping: 20 }}
                                >
                                    {coverUrl
                                        ? <img src={coverUrl} alt={currentTrack.title} className="fp-art" />
                                        : <div className="fp-art fp-art--placeholder">♪</div>
                                    }
                                </motion.div>

                                <div className="fp-meta">
                                    <div className="fp-meta__row">
                                        <div>
                                            <h2 className="fp-meta__title">{currentTrack.title}</h2>
                                            <p className="fp-meta__artist">{currentTrack.artist_names?.join(', ')}</p>
                                        </div>
                                        <motion.button
                                            className={`fp-like-btn ${isLiked(currentTrack.song_id, 'song') ? 'fp-like-btn--active' : ''}`}
                                            onClick={() => toggleLike(authToken, currentTrack.song_id, 'song')}
                                            whileTap={{ scale: 0.8 }}
                                        >
                                            <Heart size={22} fill={isLiked(currentTrack.song_id, 'song') ? 'currentColor' : 'none'} />
                                        </motion.button>
                                    </div>
                                    {metadata?.description && (
                                        <div className="fp-meta__desc-container">
                                            <p className={`fp-meta__desc ${isExpanded ? 'is-expanded' : 'is-clamped'}`}>
                                                {metadata.description}
                                            </p>
                                            <button
                                                onClick={() => setIsExpanded(!isExpanded)}
                                                className="fp-meta__toggle-btn"
                                            >
                                                {isExpanded ? 'Show less' : 'Show more'}
                                            </button>
                                        </div>
                                    )}
                                    {metadata?.genres && (
                                        <p className="fp-meta__tags">
                                            {metadata.genres.join(' · ')} · {metadata.explicit ? 'Explicit' : 'Clean'}
                                        </p>
                                    )}
                                </div>
                            </motion.div>
                        ) : (
                            <motion.div
                                key="mini-info"
                                initial={{ opacity: 0, y: 10 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -10 }}
                                className="mini-player__info"
                                onClick={() => setPlayerOpen(true)}
                            >
                                <ChevronUp size={18} className="mini-player__expand" />
                                <div>
                                    <p className="mini-player__title">{currentTrack.title}</p>
                                    <p className="mini-player__artist">{currentTrack.artist_names?.join(', ')}</p>
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>

                    <AudioPlayer
                        ref={audioRef}
                        src={streamUrl(currentTrack.song_id)}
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
                            <motion.button
                                key="mini-like"
                                initial={{ opacity: 0 }}
                                animate={{ opacity: 1 }}
                                exit={{ opacity: 0 }}
                                className={`fp-like-btn ${isLiked(currentTrack.song_id, 'song') ? 'fp-like-btn--active' : ''}`}
                                onClick={() => toggleLike(authToken, currentTrack.song_id, 'song')}
                                whileTap={{ scale: 0.8 }}
                            >
                                <Heart size={18} fill={isLiked(currentTrack.song_id, 'song') ? 'currentColor' : 'none'} />
                            </motion.button>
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