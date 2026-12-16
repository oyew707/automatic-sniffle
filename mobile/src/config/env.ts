/**
 * -------------------------------------------------------
 * Environment configuration for Sniffle iOS App
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Constants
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
