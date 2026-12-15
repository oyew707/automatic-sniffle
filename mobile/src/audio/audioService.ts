/**
 * -------------------------------------------------------
 * Background & Lock-Screen Audio Service (iOS AVAudioSession + expo-audio)
 * -------------------------------------------------------
 * - Configures iOS playback audio session (`playsInSilentMode`, `shouldPlayInBackground`)
 *   so audio continues smoothly when the iPhone screen is locked.
 * - Streams from Phase 1's Range-capable `/api/stream/{song_id}?token=<jwt>` endpoint.
 * - Pre-warms the next track's initial byte range (~15s before end) for gapless transitions.
 * - In offline mock mode (`useMockMode`), runs a lightweight 250ms playback clock so
 *   progress rings, waveform scrubbers, and skip controls work smoothly without a Pi server.
 */

import { setAudioModeAsync, createAudioPlayer, type AudioPlayer } from 'expo-audio';
import { buildStreamUrl, getUseMockData } from '../api/client';
import type { Song } from '../types';

export interface PlaybackCallbacks {
  onProgress: (positionSeconds: number, durationSeconds: number) => void;
  onTrackEnded: () => void;
}

class SniffleAudioService {
  private player: AudioPlayer | null = null;
  private mockTimer: ReturnType<typeof setInterval> | null = null;
  private mockPosition = 0;
  private mockDuration = 0;
  private mockPlaying = false;
  private audioModeConfigured = false;
  private preloadedSongId: string | null = null;
  private preloadAbort: AbortController | null = null;
  private callbacks: PlaybackCallbacks | null = null;

  setCallbacks(cb: PlaybackCallbacks): void {
    this.callbacks = cb;
  }

  async configureAudioSession(): Promise<void> {
    if (this.audioModeConfigured) return;
    try {
      await setAudioModeAsync({
        playsInSilentMode: true,
        shouldPlayInBackground: true,
        interruptionMode: 'doNotMix',
      });
      this.audioModeConfigured = true;
    } catch {
      // Safe fallback in Jest / web test environments
    }
  }

  async loadAndPlay(song: Song, authToken?: string | null): Promise<void> {
    this.stopMockTimer();
    this.releaseNativePlayer();
    this.preloadedSongId = null;

    const duration = song.meta?.duration ?? 180;
    this.mockPosition = 0;
    this.mockDuration = duration;

    if (getUseMockData()) {
      this.mockPlaying = true;
      this.callbacks?.onProgress(0, duration);
      this.startMockTimer();
      return;
    }

    await this.configureAudioSession();
    const uri = buildStreamUrl(song.song_id, authToken);
    const player = createAudioPlayer({ uri });
    player.addListener('playbackStatusUpdate', (status) => {
      const pos = typeof status.currentTime === 'number' ? status.currentTime : 0;
      const dur = typeof status.duration === 'number' && status.duration > 0 ? status.duration : duration;
      this.callbacks?.onProgress(pos, dur);
      if (status.didJustFinish) {
        this.callbacks?.onTrackEnded();
      }
    });
    this.player = player;
    player.play();
  }

  pause(): void {
    if (getUseMockData()) {
      this.mockPlaying = false;
      this.stopMockTimer();
      return;
    }
    this.player?.pause();
  }

  resume(): void {
    if (getUseMockData()) {
      this.mockPlaying = true;
      this.startMockTimer();
      return;
    }
    this.player?.play();
  }

  seekTo(seconds: number): void {
    const clamped = Math.max(0, Math.min(seconds, this.mockDuration || seconds));
    if (getUseMockData()) {
      this.mockPosition = clamped;
      this.callbacks?.onProgress(clamped, this.mockDuration);
      return;
    }
    this.player?.seekTo(clamped);
  }

  /**
   * Speculatively warms the first 256 KB of the next queued track using Phase 1's
   * HTTP Range (206 Partial Content) streaming endpoint.
   */
  preloadNextTrack(nextTrack: Song | undefined, authToken?: string | null): void {
    if (!nextTrack || getUseMockData()) return;
    if (this.preloadedSongId === nextTrack.song_id) return;

    this.preloadAbort?.abort();
    const controller = new AbortController();
    this.preloadAbort = controller;
    this.preloadedSongId = nextTrack.song_id;

    const headers: Record<string, string> = { Range: 'bytes=0-262143' };
    if (authToken) {
      headers.Authorization = `Bearer ${authToken}`;
    }

    fetch(buildStreamUrl(nextTrack.song_id), {
      headers,
      signal: controller.signal,
    }).catch(() => {
      // Ignore speculative prefetch aborts/errors
    });
  }

  cleanup(): void {
    this.stopMockTimer();
    this.releaseNativePlayer();
    this.preloadAbort?.abort();
    this.preloadAbort = null;
    this.preloadedSongId = null;
  }

  private startMockTimer(): void {
    this.stopMockTimer();
    this.mockTimer = setInterval(() => {
      if (!this.mockPlaying) return;
      this.mockPosition += 0.25;
      if (this.mockPosition >= this.mockDuration) {
        this.mockPosition = this.mockDuration;
        this.callbacks?.onProgress(this.mockPosition, this.mockDuration);
        this.stopMockTimer();
        this.callbacks?.onTrackEnded();
        return;
      }
      this.callbacks?.onProgress(this.mockPosition, this.mockDuration);
    }, 250);
  }

  private stopMockTimer(): void {
    if (this.mockTimer) {
      clearInterval(this.mockTimer);
      this.mockTimer = null;
    }
  }

  private releaseNativePlayer(): void {
    if (this.player) {
      try {
        this.player.remove();
      } catch {
        // Ignore already-released player
      }
      this.player = null;
    }
  }
}

export const audioService = new SniffleAudioService();
