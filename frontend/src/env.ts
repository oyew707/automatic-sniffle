/**
 * -------------------------------------------------------
 * Frontend environment configuration (Vite import.meta.env)
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Constants
export const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');
export const CLERK_PUBLISHABLE_KEY = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY ?? '';
export const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA === 'true';
