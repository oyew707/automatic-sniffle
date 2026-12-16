/**
 * -------------------------------------------------------
 * Sniffle Mobile Design Tokens
 * Exact parity with frontend/src/App.css (Dark Zinc-950 + Violet-500)
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Constants
export const colors = {
  bg: '#09090b',
  surface: '#18181b',
  surface2: '#27272a',
  border: 'rgba(255, 255, 255, 0.08)',
  borderStrong: 'rgba(255, 255, 255, 0.14)',
  text: '#fafafa',
  textMuted: '#a1a1aa',
  accent: '#8b5cf6',
  accentHover: '#7c3aed',
  accentBg: 'rgba(139, 92, 246, 0.14)',
  accentBorder: 'rgba(139, 92, 246, 0.35)',
  glass: 'rgba(24, 24, 27, 0.78)',
  success: '#22c55e',
  successBg: 'rgba(34, 197, 94, 0.12)',
  warning: '#f59e0b',
  warningBg: 'rgba(245, 158, 11, 0.12)',
  danger: '#ef4444',
  dangerBg: 'rgba(239, 68, 68, 0.12)',
  like: '#ec4899',
} as const;

export const spacing = {
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
} as const;

export const radii = {
  sm: 8,
  md: 12,
  lg: 16,
  xl: 22,
  pill: 999,
} as const;

export const iconSizes = {
  sm: 16,
  md: 20,
  lg: 24,
} as const;

/** Minimum iOS HIG touch target (44pt) */
export const MIN_TOUCH_TARGET = 44;
