/**
 * -------------------------------------------------------
 * Global Mobile Player Store (Zustand)
 * Manages playback state, queue, shuffle/repeat, likes, and API mode
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { create } from 'zustand';
import {
  getApiBaseUrl,
  getUseMockData,
  setApiBaseUrl,
  setUseMockData,
} from '../api/client';
import { audioService } from '../audio/audioService';
import { MOCK_SONGS } from '../data/mockData';
import type { Song } from '../types';

export type RepeatMode = 'off' | 'all' | 'one';

interface MobilePlayerStore {
  currentTrack: Song | null;
  queue: Song[];
  history: Song[];
  isPlaying: boolean;
  position: number;
  duration: number;
  shuffle: boolean;
  repeatMode: RepeatMode;
  likedSongIds: string[];
  recentlyPlayed: Song[];
  useMockData: boolean;
  apiBaseUrl: string;
  authToken: string | null;

  setAuthToken: (token: string | null) => void;
  playSong: (song: Song, incomingQueue?: Song[]) => Promise<void>;
  togglePlayPause: () => void;
  playNext: () => Promise<void>;
  playPrevious: () => Promise<void>;
  seekTo: (seconds: number) => void;
  setProgress: (position: number, duration: number) => void;
  toggleLike: (songId: string) => void;
  isLiked: (songId: string) => boolean;
  toggleShuffle: () => void;
  cycleRepeat: () => void;
  setMockMode: (enabled: boolean) => void;
  updateApiBaseUrl: (url: string) => void;
}

export const useMobilePlayerStore = create<MobilePlayerStore>((set, get) => {
  audioService.setCallbacks({
    onProgress: (position, duration) => {
      const state = get();
      state.setProgress(position, duration);

      // Gapless preload trigger ~15s before end (or immediately for short tracks <= 45s)
      const nextTrack = state.queue[0];
      if (
        nextTrack &&
        state.isPlaying &&
        ((duration > 0 && duration <= 45) || (duration > 45 && duration - position <= 15))
      ) {
        audioService.preloadNextTrack(nextTrack, state.authToken);
      }
    },
    onTrackEnded: () => {
      const { repeatMode, currentTrack } = get();
      if (repeatMode === 'one' && currentTrack) {
        get().playSong(currentTrack, get().queue);
      } else {
        get().playNext();
      }
    },
  });

  return {
    currentTrack: MOCK_SONGS[0],
    queue: MOCK_SONGS.slice(1),
    history: [],
    isPlaying: false,
    position: 0,
    duration: MOCK_SONGS[0].meta.duration,
    shuffle: false,
    repeatMode: 'off',
    likedSongIds: ['song-ai-001', 'song-002'],
    recentlyPlayed: MOCK_SONGS.slice(0, 4),
    useMockData: getUseMockData(),
    apiBaseUrl: getApiBaseUrl(),
    authToken: null,

    setAuthToken: (token) => set({ authToken: token }),

    playSong: async (song, incomingQueue) => {
      const { currentTrack, history, recentlyPlayed, queue, authToken } = get();
      const updatedHistory =
        currentTrack && currentTrack.song_id !== song.song_id
          ? [...history, currentTrack].slice(-30)
          : history;
      const updatedRecent = [
        song,
        ...recentlyPlayed.filter((s) => s.song_id !== song.song_id),
      ].slice(0, 12);

      const nextQueue = incomingQueue !== undefined ? incomingQueue : queue;
      set({
        currentTrack: song,
        queue: nextQueue,
        history: updatedHistory,
        recentlyPlayed: updatedRecent,
        isPlaying: true,
        position: 0,
        duration: song.meta?.duration ?? 180,
      });

      await audioService.loadAndPlay(song, authToken);
    },

    togglePlayPause: () => {
      const { isPlaying, currentTrack } = get();
      if (!currentTrack) return;
      if (isPlaying) {
        audioService.pause();
        set({ isPlaying: false });
      } else {
        audioService.resume();
        set({ isPlaying: true });
      }
    },

    playNext: async () => {
      const { queue, currentTrack, history, shuffle, repeatMode, authToken } = get();
      if (queue.length === 0) {
        if (repeatMode === 'all' && history.length > 0) {
          const [first, ...rest] = history;
          const nextQueue = currentTrack ? [...rest, currentTrack] : rest;
          set({ currentTrack: first, queue: nextQueue, history: [], isPlaying: true, position: 0, duration: first.meta.duration });
          await audioService.loadAndPlay(first, authToken);
        } else {
          set({ isPlaying: false });
        }
        return;
      }

      const pickIndex = shuffle ? Math.floor(Math.random() * queue.length) : 0;
      const next = queue[pickIndex];
      const remaining = queue.filter((_, i) => i !== pickIndex);
      const updatedHistory = currentTrack ? [...history, currentTrack].slice(-30) : history;

      set({
        currentTrack: next,
        queue: remaining,
        history: updatedHistory,
        isPlaying: true,
        position: 0,
        duration: next.meta?.duration ?? 180,
      });

      await audioService.loadAndPlay(next, authToken);
    },

    playPrevious: async () => {
      const { history, currentTrack, queue, position, authToken } = get();
      if (position > 4) {
        audioService.seekTo(0);
        set({ position: 0 });
        return;
      }
      if (history.length === 0) {
        audioService.seekTo(0);
        set({ position: 0 });
        return;
      }
      const prev = history[history.length - 1];
      const nextQueue = currentTrack ? [currentTrack, ...queue] : queue;

      set({
        currentTrack: prev,
        history: history.slice(0, -1),
        queue: nextQueue,
        isPlaying: true,
        position: 0,
        duration: prev.meta?.duration ?? 180,
      });

      await audioService.loadAndPlay(prev, authToken);
    },

    seekTo: (seconds) => {
      audioService.seekTo(seconds);
      set({ position: seconds });
    },

    setProgress: (position, duration) => set({ position, duration }),

    toggleLike: (songId) =>
      set((state) => {
        const exists = state.likedSongIds.includes(songId);
        return {
          likedSongIds: exists
            ? state.likedSongIds.filter((id) => id !== songId)
            : [...state.likedSongIds, songId],
        };
      }),

    isLiked: (songId) => get().likedSongIds.includes(songId),

    toggleShuffle: () => set((state) => ({ shuffle: !state.shuffle })),

    cycleRepeat: () =>
      set((state) => ({
        repeatMode:
          state.repeatMode === 'off'
            ? 'all'
            : state.repeatMode === 'all'
              ? 'one'
              : 'off',
      })),

    setMockMode: (enabled) => {
      setUseMockData(enabled);
      set({ useMockData: enabled });
    },

    updateApiBaseUrl: (url) => {
      setApiBaseUrl(url);
      set({ apiBaseUrl: getApiBaseUrl() });
    },
  };
});
