/**
 * Environment configuration for Sniffle iOS App.
 * Flip EXPO_PUBLIC_USE_MOCK_DATA=false and set EXPO_PUBLIC_API_BASE_URL
 * once the Raspberry Pi FastAPI server is online.
 */

export const API_BASE_URL =
  process.env.EXPO_PUBLIC_API_BASE_URL?.replace(/\/+$/, '') ?? 'http://sniffle-pi.local:8000';

export const CLERK_PUBLISHABLE_KEY =
  process.env.EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY ?? '';

/**
 * Defaults to true when no live API URL is configured so the app runs cleanly
 * with realistic hardcoded mock data until the Raspberry Pi arrives.
 */
export const DEFAULT_USE_MOCK_DATA =
  process.env.EXPO_PUBLIC_USE_MOCK_DATA !== 'false';
