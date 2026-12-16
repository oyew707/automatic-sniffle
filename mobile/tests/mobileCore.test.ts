/**
 * -------------------------------------------------------
 * Unit tests for Sniffle Mobile types, API client, quota cap & player store
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { describe, expect, test, beforeEach, afterEach, jest } from '@jest/globals';

jest.mock('expo-audio', () => ({
  setAudioModeAsync: jest.fn(() => Promise.resolve()),
  createAudioPlayer: jest.fn(() => ({
    addListener: jest.fn(),
    play: jest.fn(),
    pause: jest.fn(),
    seekTo: jest.fn(),
    remove: jest.fn(),
  })),
}), { virtual: true });

import {
  buildStreamUrl,
  fetchCatalogSongs,
  fetchGeneratedFeed,
  requestSongGeneration,
  setApiBaseUrl,
  setUseMockData,
} from '../src/api/client';
import { audioService } from '../src/audio/audioService';
import { resetMockJobsForTest } from '../src/data/mockData';
import { useMobilePlayerStore } from '../src/store/playerStore';
import { formatDuration, isAiGeneratedSong } from '../src/types';

beforeEach(() => {
  jest.clearAllMocks();
  setUseMockData(true);
  setApiBaseUrl('http://sniffle-pi.local:8000');
  resetMockJobsForTest();
});

afterEach(() => {
  audioService.cleanup();
});

describe('Mobile Types & Helpers', () => {
  test('isAiGeneratedSong detects Sniffle AI tracks accurately', () => {
    expect(isAiGeneratedSong({ ai_generated: true })).toBe(true);
    expect(isAiGeneratedSong({ artist_names: ['Sniffle AI'] })).toBe(true);
    expect(isAiGeneratedSong({ meta: { generated_for_user_id: 'u-1' } })).toBe(true);
    expect(isAiGeneratedSong({ artist_names: ['Nujabes'], ai_generated: false })).toBe(false);
  });

  test('formatDuration formats seconds into m:ss', () => {
    expect(formatDuration(0)).toBe('0:00');
    expect(formatDuration(45)).toBe('0:45');
    expect(formatDuration(175)).toBe('2:55');
    expect(formatDuration(-5)).toBe('0:00');
  });
});

describe('Mobile API Client (Mock + Live Parity)', () => {
  test('buildStreamUrl encodes Clerk JWT token query param', () => {
    expect(buildStreamUrl('song-1')).toBe('http://sniffle-pi.local:8000/api/stream/song-1');
    expect(buildStreamUrl('song-1', 'jwt+a/b=c')).toBe(
      'http://sniffle-pi.local:8000/api/stream/song-1?token=jwt%2Ba%2Fb%3Dc',
    );
  });

  test('offline mock mode returns catalog songs, generated feed, and enqueues new jobs', async () => {
    const catalog = await fetchCatalogSongs();
    expect(catalog.length).toBeGreaterThanOrEqual(6);

    const before = await fetchGeneratedFeed();
    expect(before.songs.every((s) => isAiGeneratedSong(s))).toBe(true);
    const initialJobs = before.jobs.length;

    const created = await requestSongGeneration({ mood: 'rainy jazz study', duration_seconds: 45 });
    expect(created.status).toBe('pending');
    expect(created.mood).toBe('rainy jazz study');

    const after = await fetchGeneratedFeed();
    expect(after.jobs.length).toBe(initialJobs + 1);
    expect(after.limit).toBe(20);
    expect(after.remaining).toBe(16);

    // Enqueue remaining 16 jobs -> reaches 20/20 cap, next request throws
    for (let i = 0; i < 16; i += 1) {
      await requestSongGeneration({ mood: `mood-${i}` });
    }
    await expect(requestSongGeneration({ mood: 'one-too-many' })).rejects.toThrow(/20\/20/);
  });

  test('live mode calls FastAPI endpoints with Bearer token', async () => {
    setUseMockData(false);
    const fetchMock = jest.fn(() =>
      Promise.resolve({
        ok: true,
        status: 202,
        statusText: 'Accepted',
        json: () => Promise.resolve({ job_id: 'live-1', status: 'pending', mood: 'chill' }),
      } as Response),
    );
    global.fetch = fetchMock as unknown as typeof fetch;

    const res = await requestSongGeneration({ mood: 'chill', duration_seconds: 30 }, 'live-jwt');
    expect(res.job_id).toBe('live-1');
    expect(fetchMock).toHaveBeenCalledWith(
      'http://sniffle-pi.local:8000/api/songs/generate',
      expect.objectContaining({
        method: 'POST',
        headers: {
          Authorization: 'Bearer live-jwt',
          'Content-Type': 'application/json',
        },
      }),
    );
  });
});

describe('Mobile Player Store', () => {
  test('plays track, advances queue, toggles likes, and flips mock mode cleanly', async () => {
    const catalog = await fetchCatalogSongs();
    const store = useMobilePlayerStore.getState();

    await store.playSong(catalog[0], [catalog[1]]);
    expect(useMobilePlayerStore.getState().currentTrack?.song_id).toBe(catalog[0].song_id);
    expect(useMobilePlayerStore.getState().isPlaying).toBe(true);

    await useMobilePlayerStore.getState().playNext();
    expect(useMobilePlayerStore.getState().currentTrack?.song_id).toBe(catalog[1].song_id);

    useMobilePlayerStore.getState().toggleLike(catalog[1].song_id);
    expect(useMobilePlayerStore.getState().isLiked(catalog[1].song_id)).toBe(true);

    useMobilePlayerStore.getState().setMockMode(false);
    expect(useMobilePlayerStore.getState().useMockData).toBe(false);
    useMobilePlayerStore.getState().setMockMode(true);
  });
});
