export const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '';
export const CLERK_PUBLISHABLE_KEY = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY ?? '';
/** Set VITE_USE_MOCK_DATA=true to preview the app with in-memory data (no backend needed). */
export const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA === 'true';
