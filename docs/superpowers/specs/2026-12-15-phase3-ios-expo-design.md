# Phase 3 Design Spec: iOS Mobile App (Expo / React Native + TypeScript)

**Date:** 2026-12-15  
**Branch / Worktree:** `feat/pi-queue-mobile` (`.worktrees/pi-queue-mobile`)  
**Directory:** `mobile/`  
**Depends On:** Phase 1 Backend (`42fc7f2..f3d19fc`) & Phase 2 Web App (`c6f13b3..ba3e50c`)

---

## 1. Visual Direction & Design System Continuity

- **Brand tokens (exact match to Sniffle Web `frontend/src/App.css`):**
  - `bg`: `#09090b` (Zinc-950)
  - `surface`: `#18181b` (Zinc-900)
  - `surface2`: `#27272a` (Zinc-800)
  - `border`: `rgba(255, 255, 255, 0.08)`
  - `text`: `#fafafa`
  - `textMuted`: `#a1a1aa`
  - `accent`: `#8b5cf6` (Violet-500)
  - `accentHover`: `#7c3aed` (Violet-600)
  - `accentBg`: `rgba(139, 92, 246, 0.14)`
  - Semantic operational tokens: `success: #22c55e`, `warning: #f59e0b`, `danger: #ef4444`.
- **Reference mockup translation (`docs/superpowers/specs/assets/ios-reference-mockup.png`):**
  - Translate the mockup's layout and rhythm into Sniffle's Dark Zinc-950 + Violet-500 Liquid Glass world (do NOT copy its light white/royal-blue palette):
    - **Home screen:** Avatar + personal greeting (`"Hi, <Name>!"`), 2-column compact "Recently played" tiles, horizontal "Trending now" square cover cards with centered circular play overlays, ranked "Songs of the week" list with inline progress/duration indicators.
    - **Now Playing sheet:** Large rounded-square album art framed by an outer rounded progress ring (SVG stroke), centered track title + `AI Generated` badge (when applicable) + artist + mood caption, like & share controls, interactive horizontal waveform scrub bar, clean transport controls (shuffle / prev / play-pause / next / repeat), compact "Next up" preview card at the bottom.
- **Bespoke Artwork (Nano Banana 3):** 3 cohesive square dark-violet covers in `mobile/assets/covers/` (`cover-rainy-lofi.png`, `cover-vinyl-midnight.png`, `cover-tokyo-ambient.png`) + Sniffle's official `automatic_sniffle.png` brand mark.

---

## 2. Native iOS Architecture

- **Native Liquid Glass Tabs:** `NativeTabs` from `expo-router/unstable-native-tabs` (`UITabBarController` under the hood — gets iOS 26 Liquid Glass automatically) with SF Symbols (`house.fill`, `sparkles`, `waveform`, `music.note.list`), zero JS-rebuilt tab bar, `animation: 'none'` between tabs.
- **Navigation:** Native Expo Router `<Stack>` wrapped in `<GestureHandlerRootView>` with `presentation: 'formSheet'` / `'modal'` for `/player`, honoring `useReducedMotion()` (`animation: reduced ? 'fade' : 'default'`).
- **120fps ProMotion & Background Audio (`mobile/app.json`):**
  - `ios.infoPlist.UIBackgroundModes: ["audio"]`
  - `ios.infoPlist.CADisableMinimumFrameDurationOnPhone: true`
- **Background & Lock-Screen Audio (`mobile/src/audio/audioService.ts`):**
  - Configures iOS playback audio session (`playsInSilentMode: true`, `shouldPlayInBackground: true`), lock-screen Now Playing metadata (`title`, `artist`, `artwork`, `duration`), remote command hooks (play/pause/next/prev/seek), HTTP Range streaming (`GET /api/stream/{song_id}?token=<jwt>`), next-track pre-buffering, and seamless offline timer simulation in `EXPO_PUBLIC_USE_MOCK_DATA=true` mode.
- **Clerk Authentication (`@clerk/clerk-expo` + `expo-secure-store`):**
  - Clean token cache + ClerkProvider wrapper that cleanly bypasses auth when `EXPO_PUBLIC_USE_MOCK_DATA=true` so the app runs offline out of the box before the Raspberry Pi is online.
- **Motion Discipline (`animate-expo`):**
  - `PressableScale` using Reanimated CSS transitions (`scale: 0.97`, `120ms`, `cubic-bezier(0.23, 1, 0.32, 1)`), `hitSlop`, `pressRetentionOffset`, ≥44×44pt touch targets.
  - Waveform scrub gesture uses `Gesture.Pan()` + `useSharedValue` (`.get()`/`.set()`) + `scheduleOnRN` + `Haptics.selectionAsync()` on detent/commit, respecting `useReducedMotion()`.
  - No `entering` on virtualized list rows, no `PanResponder`, no `runOnJS`, no `Easing.in`.
