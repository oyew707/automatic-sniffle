/**
 * -------------------------------------------------------
 * Sniffle Mobile API Client
 * Toggles cleanly between offline mock fixtures and live FastAPI
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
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

/**
 * -------------------------------------------------------
 * Return whether the mobile client is currently in offline mock mode.
 * -------------------------------------------------------
 * @returns true when offline mock mode is enabled (boolean)
 * -------------------------------------------------------
 */
export function getUseMockData(): boolean {
  return useMockMode;
}

/**
 * -------------------------------------------------------
 * Toggle between offline mock fixtures and the live Raspberry Pi API.
 * -------------------------------------------------------
 * @param enabled - whether to enable offline mock mode (boolean)
 * -------------------------------------------------------
 */
export function setUseMockData(enabled: boolean): void {
  useMockMode = enabled;
}

/**
 * -------------------------------------------------------
 * Return the active FastAPI server base URL.
 * -------------------------------------------------------
 * @returns normalized API base URL without trailing slash (string)
 * -------------------------------------------------------
 */
export function getApiBaseUrl(): string {
  return activeBaseUrl;
}

/**
 * -------------------------------------------------------
 * Update the active FastAPI server base URL.
 * -------------------------------------------------------
 * @param url - server base URL (string)
 * -------------------------------------------------------
 */
export function setApiBaseUrl(url: string): void {
  activeBaseUrl = url.replace(/\/+$/, '');
}

/**
 * -------------------------------------------------------
 * Build the Range-capable streaming URL for a song with optional JWT token.
 * -------------------------------------------------------
 * @param songId - Unique song identifier (string)
 * @param authToken - Optional Clerk JWT token for native AVPlayer (string | null)
 * @returns Full streaming endpoint URL (string)
 * -------------------------------------------------------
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

/**
 * -------------------------------------------------------
 * Fetch catalog songs from mock fixtures or the live FastAPI server.
 * -------------------------------------------------------
 * @param token - optional Clerk JWT bearer token (string | null)
 * @returns list of catalog songs (Promise<Song[]>)
 * -------------------------------------------------------
 */
export async function fetchCatalogSongs(token?: string | null): Promise<Song[]> {
  if (useMockMode) return getMockSongs();
  return fetchJSON<Song[]>('/api/songs', { token });
}

/**
 * -------------------------------------------------------
 * Fetch completed AI songs, active jobs, and quota for the signed-in user.
 * -------------------------------------------------------
 * @param token - optional Clerk JWT bearer token (string | null)
 * @returns generated feed payload (Promise<GeneratedFeedResponse>)
 * -------------------------------------------------------
 */
export async function fetchGeneratedFeed(token?: string | null): Promise<GeneratedFeedResponse> {
  if (useMockMode) return getMockGeneratedFeed();
  if (!token) throw new Error('Sign in to view generated tracks.');
  return fetchJSON<GeneratedFeedResponse>('/api/songs/generated', { token });
}

/**
 * -------------------------------------------------------
 * Submit a mood-based AI generation job to mock data or FastAPI.
 * -------------------------------------------------------
 * @param payload - mood prompt and optional duration (GenerateSongPayload)
 * @param token - optional Clerk JWT bearer token (string | null)
 * @returns queued job metadata (Promise<GenerateSongResponse>)
 * -------------------------------------------------------
 */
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
