/**
 * -------------------------------------------------------
 * Gapless Next-Track Preload Hook
 * Warms the browser cache with a 256 KB Range request and
 * hidden <audio preload="auto"> element before track end
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useRef } from 'react';
import { streamUrl } from '../api';
import { USE_MOCK_DATA } from '../env';
import type { Song } from '../types';

// Constants
const PRELOAD_RANGE = 'bytes=0-262143';

/**
 * -------------------------------------------------------
 * Speculatively pre-buffers the next queued track once playback
 * approaches the end of the current track.
 * -------------------------------------------------------
 * @param nextTrack - Next Song in the playback queue (Song | undefined)
 * @param authToken - Clerk JWT bearer token for authenticated stream requests (string | null)
 * @param shouldPreload - Whether preloading threshold has been reached (boolean)
 * @returns void
 * -------------------------------------------------------
 */
export function useTrackPreload(
  nextTrack: Song | undefined,
  authToken: string | null,
  shouldPreload: boolean,
): void {
  const preloadedIdRef = useRef<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);
  const audioElRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    const songId = nextTrack?.song_id;

    if (!shouldPreload || !songId || USE_MOCK_DATA) {
      return;
    }

    if (preloadedIdRef.current === songId) {
      return;
    }

    // Abort any previous track's preload before starting a new one
    controllerRef.current?.abort();
    if (audioElRef.current) {
      audioElRef.current.src = '';
      audioElRef.current = null;
    }

    preloadedIdRef.current = songId;
    const controller = new AbortController();
    controllerRef.current = controller;

    const headers: Record<string, string> = { Range: PRELOAD_RANGE };
    if (authToken) {
      headers.Authorization = `Bearer ${authToken}`;
    }

    fetch(streamUrl(songId), { headers, signal: controller.signal }).catch(() => {
      // Ignore abort or network errors on speculative prefetch
    });

    if (typeof Audio !== 'undefined') {
      const audio = new Audio();
      audio.preload = 'auto';
      audio.src = streamUrl(songId, authToken);
      audioElRef.current = audio;
    }
  }, [nextTrack?.song_id, authToken, shouldPreload]);

  // Clean up on unmount
  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
      if (audioElRef.current) {
        audioElRef.current.src = '';
        audioElRef.current = null;
      }
      preloadedIdRef.current = null;
    };
  }, []);
}
