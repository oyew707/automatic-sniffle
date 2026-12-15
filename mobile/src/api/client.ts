/**
 * -------------------------------------------------------
 * Sniffle Mobile API Client
 * Cleanly toggles between offline mock data and live Raspberry Pi FastAPI
 * -------------------------------------------------------
 */

import { API_BASE_URL, DEFAULT_USE_MOCK_DATA } from '../config/env';
import {
  enqueueMockGeneration,
  getMockGeneratedFeed,
  getMockSongs,
} from '../data/mockData';
import type {
  GeneratedFeedResponse,
  GenerateSongPayload,
  GenerateSongResponse,
  Song,
} from '../types';

let useMockMode = DEFAULT_USE_MOCK_DATA;
let activeBaseUrl = API_BASE_URL;

export function getUseMockData(): boolean {
  return useMockMode;
}

export function setUseMockData(enabled: boolean): void {
  useMockMode = enabled;
}

export function getApiBaseUrl(): string {
  return activeBaseUrl;
}

export function setApiBaseUrl(url: string): void {
  activeBaseUrl = url.replace(/\/+$/, '');
}

/**
 * Streaming endpoint URL with optional Clerk JWT query token for native AVPlayer
 * (matches Phase 1's stream-scoped `?token=` + HTTP Range 206 support).
 */
export function buildStreamUrl(songId: string, authToken?: string | null): string {
  const base = `${activeBaseUrl}/api/stream/${songId}`;
  if (authToken) {
    return `${base}?token=${encodeURIComponent(authToken)}`;
  }
  return base;
}

async function fetchJSON<T>(
  path: string,
  options: { method?: 'GET' | 'POST'; token?: string | null; body?: unknown } = {},
): Promise<T> {
  const { method = 'GET', token, body } = options;
  const headers: Record<string, string> = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }
  const response = await fetch(`${activeBaseUrl}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody && typeof errBody.detail === 'string' && errBody.detail.trim()) {
        throw new Error(errBody.detail);
      }
    } catch (parseErr) {
      if (parseErr instanceof Error && response.status === 429) {
        throw parseErr;
      }
    }
    throw new Error(`Request to ${path} failed (${response.status} ${response.statusText})`);
  }
  return response.json() as Promise<T>;
}

export async function fetchCatalogSongs(token?: string | null): Promise<Song[]> {
  if (useMockMode) return getMockSongs();
  return fetchJSON<Song[]>('/api/songs', { token });
}

export async function fetchGeneratedFeed(token?: string | null): Promise<GeneratedFeedResponse> {
  if (useMockMode) return getMockGeneratedFeed();
  if (!token) throw new Error('Sign in to view generated tracks.');
  return fetchJSON<GeneratedFeedResponse>('/api/songs/generated', { token });
}

export async function requestSongGeneration(
  payload: GenerateSongPayload,
  token?: string | null,
): Promise<GenerateSongResponse> {
  if (useMockMode) return enqueueMockGeneration(payload);
  if (!token) throw new Error('Sign in to generate AI tracks.');
  return fetchJSON<GenerateSongResponse>('/api/songs/generate', {
    method: 'POST',
    token,
    body: payload,
  });
}
