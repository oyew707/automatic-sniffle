/**
 * -------------------------------------------------------
 * Global Zustand Store — Player, Queue, Library, UI State
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = \"2026-12-15\"
 * -------------------------------------------------------
 */

// Imports
import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { Song } from '../types';


// Constants
export type ViewKey = 'home' | 'explore' | 'library' | 'admin';
export type LibraryTab = 'playlists' | 'liked' | 'liked-playlists' | 'generated';

export type ActivePage =
  | { kind: 'view'; view: ViewKey }
  | { kind: 'playlist'; id: string }
  | { kind: 'artist'; id: string };
export type PlaySource =
    | { kind: 'artist'; artistId: string; songs: Song[] }
    | { kind: 'playlist'; playlistId: string; songs: Song[] }
    | { kind: 'catalog' };

interface PlayerStore {
    // ── Playback ──────────────────────────────────────────
    currentTrack: Song | null;
    queue: Song[];
    history: Song[];
    isPlaying: boolean;
    source: PlaySource | null;

    // ── UI State ──────────────────────────────────────────
    activeView: ViewKey;
    libraryTab: LibraryTab;
    playerOpen: boolean;       // fullscreen portal player
    queueOpen: boolean;        // queue side-panel
    lyricsVisible: boolean;
    activePage: ActivePage;

    // ── Library ───────────────────────────────────────────
    likedSongIds: Set<string>;
    recentlyPlayed: Song[];    // capped at 20

    // ── Actions ───────────────────────────────────────────
    playSong: (song: Song, source: PlaySource, incomingQueue?: Song[]) => void;
    playNext: () => void;
    playPrevious: () => void;
    setIsPlaying: (v: boolean) => void;
    setQueue: (songs: Song[]) => void;
    addToQueue: (song: Song) => void;
    removeFromQueue: (index: number) => void;
    reorderQueue: (oldIndex: number, newIndex: number) => void;

    setActiveView: (v: ViewKey) => void;
    setLibraryTab: (t: LibraryTab) => void;
    setPlayerOpen: (v: boolean) => void;
    setQueueOpen: (v: boolean) => void;
    setLyricsVisible: (v: boolean) => void;
    setActivePage: (p: ActivePage) => void;

    toggleLike: (songId: string) => void;
    isLiked: (songId: string) => boolean;
}


/**
 * -------------------------------------------------------
 * Hook to access the player store
 * -------------------------------------------------------
 * @returns PlayerStore - The current state and actions of the player store
 * -------------------------------------------------------
 */
export const usePlayerStore = create<PlayerStore>()(
    persist(
        (set, get) => ({
            // ── Initial state ─────────────────────────────────
            currentTrack: null,
            queue: [],
            history: [],
            isPlaying: false,
            source: null,
            activeView: 'home',
            libraryTab: 'playlists',
            playerOpen: false,
            queueOpen: false,
            lyricsVisible: false,
            likedSongIds: new Set<string>(),
            recentlyPlayed: [],
            activePage: { kind: 'view', view: 'home' },

            // ── Playback actions ──────────────────────────────
            playSong: (song, source, incomingQueue = []) => {
                const { currentTrack, history, recentlyPlayed } = get();
                const updatedHistory = currentTrack
                    ? [...history, currentTrack].slice(-50)
                    : history;
                const updatedRecent = [
                    song,
                    ...recentlyPlayed.filter((s) => s.song_id !== song.song_id),
                ].slice(0, 20);
                set({
                    currentTrack: song,
                    queue: incomingQueue,
                    history: updatedHistory,
                    isPlaying: true,
                    source,
                    playerOpen: true,
                    recentlyPlayed: updatedRecent,
                });
            },

            playNext: () => {
                const { queue, currentTrack, history } = get();
                if (!queue.length) return;
                const [next, ...rest] = queue;
                const updatedHistory = currentTrack
                    ? [...history, currentTrack].slice(-50)
                    : history;
                set({ currentTrack: next, queue: rest, history: updatedHistory, isPlaying: true });
            },

            playPrevious: () => {
                const { history, currentTrack, queue } = get();
                if (!history.length) return;
                const prev = history[history.length - 1];
                set({
                    currentTrack: prev,
                    history: history.slice(0, -1),
                    queue: currentTrack ? [currentTrack, ...queue] : queue,
                    isPlaying: true,
                });
            },

            setIsPlaying: (v) => set({ isPlaying: v }),
            setQueue: (songs) => set({ queue: songs }),
            addToQueue: (song) => set((s) => ({ queue: [...s.queue, song] })),
            removeFromQueue: (index) =>
                set((s) => ({ queue: s.queue.filter((_, i) => i !== index) })),
            reorderQueue: (oldIndex, newIndex) =>
                set((s) => {
                    const next = [...s.queue];
                    const [moved] = next.splice(oldIndex, 1);
                    next.splice(newIndex, 0, moved);
                    return { queue: next };
                }),

            // ── UI actions ────────────────────────────────────
            setActiveView: (v) => set({ activeView: v, activePage: { kind: 'view', view: v } }),
            setLibraryTab: (t) => set({ libraryTab: t }),
            setPlayerOpen: (v) => set({ playerOpen: v }),
            setQueueOpen: (v) => set({ queueOpen: v }),
            setLyricsVisible: (v) => set({ lyricsVisible: v }),
            setActivePage: (p) => set({ activePage: p }),

            // ── Library actions ───────────────────────────────
            toggleLike: (songId) =>
                set((s) => {
                    const next = new Set(s.likedSongIds);
                    if (next.has(songId)) {
                        next.delete(songId);
                    } else {
                        next.add(songId);
                    }
                    return { likedSongIds: next };
                }),
            isLiked: (songId) => get().likedSongIds.has(songId),
        }),
        {
            name: 'sniffle-player',
            // Sets aren't JSON-serializable; convert for storage
            partialize: (s) => ({
                likedSongIds: [...s.likedSongIds],
                recentlyPlayed: s.recentlyPlayed,
                activeView: s.activeView,
                activePage: s.activePage,
                
            }),
           merge: (persisted: unknown, current) => {
                const p = persisted as {
                    likedSongIds: string[];
                    recentlyPlayed: Song[];
                    activeView: ViewKey;
                };
                return {
                    ...current,
                    ...p,
                    likedSongIds: new Set<string>(p.likedSongIds ?? []),
                } as PlayerStore;
            },
        }
    )
);