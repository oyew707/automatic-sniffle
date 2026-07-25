/**
 * -------------------------------------------------------
 * Global Zustand Store — Player, Queue, Library, UI State
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { Song } from '../types';
import { getLikedItems, getRecentlyPlayedSongs, likeItem, unlikeItem, getSong } from '../api';

// Constants
export type ViewKey = 'home' | 'explore' | 'library';
export type LibraryTab = 'playlists' | 'liked' | 'liked-playlists';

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

    // ── Auth ──────────────────────────────────────────────
    authToken: string | null;

    // ── UI State ──────────────────────────────────────────
    activeView: ViewKey;
    libraryTab: LibraryTab;
    playerOpen: boolean;       // fullscreen portal player
    queueOpen: boolean;        // queue side-panel
    lyricsVisible: boolean;
    activePage: ActivePage;

    // ── Library ───────────────────────────────────────────
    likedSongIds: Set<string>;
    likedPlaylistIds: Set<string>;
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

    fetchLikedSongs: () => Promise<void>;
    fetchLikedPlaylists: () => Promise<void>;
    fetchRecentlyPlayed: () => Promise<void>;

    setAuthToken: (token: string | null) => void;
    setActiveView: (v: ViewKey) => void;
    setLibraryTab: (t: LibraryTab) => void;
    setPlayerOpen: (v: boolean) => void;
    setQueueOpen: (v: boolean) => void;
    setLyricsVisible: (v: boolean) => void;
    setActivePage: (p: ActivePage) => void;

    toggleLike: (itemId: string, targetType: 'song' | 'playlist') => void;
    isLiked: (itemId: string, targetType: 'song' | 'playlist') => boolean;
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
            authToken: null,
            activeView: 'home',
            libraryTab: 'playlists',
            playerOpen: false,
            queueOpen: false,
            lyricsVisible: false,
            likedSongIds: new Set<string>(),
            likedPlaylistIds: new Set<string>(),
            recentlyPlayed: [],
            activePage: { kind: 'view', view: 'home' },

            // ── Auth actions ──────────────────────────────────
            setAuthToken: (token: string | null) => set({ authToken: token }),


            // ── Playback actions ──────────────────────────────
            playSong: (song: Song, source: PlaySource, incomingQueue = []) => {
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

            setIsPlaying: (v: boolean) => set({ isPlaying: v }),
            setQueue: (songs: Song[]) => set({ queue: songs }),
            addToQueue: (song: Song) => set((s) => ({ queue: [...s.queue, song] })),
            removeFromQueue: (index: number) =>
                set((s) => ({ queue: s.queue.filter((_, i) => i !== index) })),
            reorderQueue: (oldIndex: number, newIndex: number) =>
                set((s) => {
                    const next = [...s.queue];
                    const [moved] = next.splice(oldIndex, 1);
                    next.splice(newIndex, 0, moved);
                    return { queue: next };
                }),

            // ── UI actions ────────────────────────────────────
            setActiveView: (v: ViewKey) => set({ activeView: v }),
            setLibraryTab: (t: LibraryTab) => set({ libraryTab: t }),
            setPlayerOpen: (v: boolean) => set({ playerOpen: v }),
            setQueueOpen: (v: boolean) => set({ queueOpen: v }),
            setLyricsVisible: (v: boolean) => set({ lyricsVisible: v }),
            setActivePage: (p: ActivePage) => set({ activePage: p }),

            // ── Library actions ───────────────────────────────
            fetchLikedSongs: async () => {
                const { authToken } = get();
                if (!authToken) return;
                try {
                    const likedIds = await getLikedItems(authToken, 'song');
                    set({ likedSongIds: new Set(likedIds) });
                } catch (error) {
                    console.error('Failed to fetch liked songs:', error);
                }
            },
            fetchLikedPlaylists: async () => {
                const { authToken } = get();
                if (!authToken) return;
                try {
                    const likedIds = await getLikedItems(authToken, 'playlist');
                    set({ likedPlaylistIds: new Set(likedIds) });
                } catch (error) {
                    console.error('Failed to fetch liked playlists:', error);
                }
            },
            fetchRecentlyPlayed: async () => {
                const { authToken } = get();
                if (!authToken) return;
                try {
                    const recentlyPlayedIds = await getRecentlyPlayedSongs(authToken);
                    const songPromises = recentlyPlayedIds.map(async (songId) => {
                        const song = await getSong(songId);
                        return song;
                    });
                    const recentlyPlayedSongs = await Promise.all(songPromises);
                    set({ recentlyPlayed: recentlyPlayedSongs });
                } catch (error) {
                    console.error('Failed to fetch recently played songs:', error);
                }
            },
            toggleLike: async (itemId: string, targetType: 'song' | 'playlist') => {
                const { authToken, likedSongIds, likedPlaylistIds } = get();
                if (!authToken) return;

                const isCurrentlyLiked = targetType === 'song' ? likedSongIds.has(itemId) : likedPlaylistIds.has(itemId);
                // Update the local state optimistically
                const next = targetType === 'song' ? new Set(likedSongIds) : new Set(likedPlaylistIds);
                if (isCurrentlyLiked) {
                    next.delete(itemId);
                } else {
                    next.add(itemId);
                }
                if (targetType === 'song' ) {
                    set({ likedSongIds: next });
                } else {
                    set({ likedPlaylistIds: next });
                }
                // Call the API to update the like status
                try {
                    if (isCurrentlyLiked) {
                        await unlikeItem(authToken, itemId, targetType);
                    } else {
                        await likeItem(authToken, itemId, targetType);
                    }
                } catch (error) {
                    console.error('Failed to update like status, rolling back:', error);
                    if (targetType === 'song') {
                        set({ likedSongIds: new Set(likedSongIds) });
                    } else {
                        set({ likedPlaylistIds: new Set(likedPlaylistIds) });
                    }
                }
            },
            isLiked: (itemId: string) => get().likedSongIds.has(itemId) || get().likedPlaylistIds.has(itemId),
        }),
        {
            name: 'sniffle-player',
            // Sets aren't JSON-serializable; convert for storage
            partialize: (s) => ({
                likedSongIds: [...s.likedSongIds],
                likedPlaylistIds: [...s.likedPlaylistIds],
                recentlyPlayed: s.recentlyPlayed,
                activeView: s.activeView,
                activePage: s.activePage,
                authToken: s.authToken,
            }),
           merge: (persisted: unknown, current) => {
                const p = persisted as {
                    likedPlaylistIds: string[];
                    likedSongIds: string[];
                    recentlyPlayed: Song[];
                    activeView: ViewKey;
                    authToken: string | null;
                };
                return {
                    ...current,
                    ...p,
                    likedSongIds: new Set<string>(p.likedSongIds ?? []),
                    likedPlaylistIds: new Set<string>(p.likedPlaylistIds ?? []),
                } as PlayerStore;
            },
        }
    )
);