# Phase 3 Handoff Notes: iOS Mobile App

**Status:** Not yet brainstormed — start Phase 3 brainstorming as soon as Phase 2 is complete (or immediately if the user wants to jump straight to iOS).  
**Branch / Worktree:** `feat/pi-queue-mobile` (`.worktrees/pi-queue-mobile`)

---

## 1. User Requirements Already Collected for Phase 3

1. **Design Direction (Reference + Existing Brand Consistency):**
   - **Reference mockup image** (copied into worktree for direct inspection):  
     `docs/superpowers/specs/assets/ios-reference-mockup.png`
     - Key layout cues from the mockup:
       - *Now Playing screen:* Large rounded-square album art framed by an outer rounded progress ring, centered track title + artist, like & share controls, horizontal waveform scrub/visualizer bar, clean transport controls (shuffle / prev / play-pause / next / repeat), compact "Next up" preview card at the bottom.
       - *Home screen:* Avatar + personal greeting (`"Hi, <Name>!"`), 2-column compact "Recently played" tiles, horizontal "Trending now" square cover cards with centered circular play overlays, ranked "Songs of the week" list with inline progress/percent indicators.
   - **Must stay consistent with Sniffle's web design system** ([frontend/src/App.css](../../../frontend/src/App.css)):
     - Dark Zinc-950 (`#09090b`), Zinc-900 (`#18181b`), Zinc-800 (`#27272a`), Violet-500 (`#8b5cf6`), Violet-600 (`#7c3aed`), `#fafafa`, `#a1a1aa`, subtle `rgba(255,255,255,0.08)` hairlines, glass surfaces, and the Sniffle brand logo (`frontend/src/assets/automatic_sniffle.png`).
     - Translate the light-mode reference mockup's layout & pacing into Sniffle's dark glass identity — do NOT blindly copy the mockup's white/royal-blue palette!
2. **Native Apple Tabs & Liquid Glass:**
   - "Make sure if you use tabs they are native to mac/apple eco system, so it can take advantage of things like liquid retina/ glass effect"
   - Must use real native iOS `UITabBarController` (which gets iOS 26 Liquid Glass automatically):
     - In **Expo / React Native**: `NativeTabs` from `expo-router/unstable-native-tabs` (explicitly recommended by `animate-expo/SKILL.md`!).
     - In **Swift / SwiftUI**: native SwiftUI `TabView`.
3. **Background & Lock-Screen Audio Playback:**
   - Audio MUST keep playing when the iPhone screen is locked, with Lock Screen / Control Center Now Playing metadata & controls (`AVAudioSession` playback category, `UIBackgroundModes: ["audio"]`, `MPNowPlayingInfoCenter` / `MPRemoteCommandCenter` or Expo audio/track-player equivalent).
   - Phase 1 backend already supports HTTP `Range` (`206 Partial Content`) + `Accept-Ranges: bytes` + MIME detection specifically so iOS `AVPlayer` / `AVQueuePlayer` can stream, scrub, and pre-buffer next tracks smoothly without gaps!
4. **Clerk Authentication:**
   - User uses **Clerk** for authentication (`@clerk/clerk-expo` for Expo or `clerk-ios` for Swift).
   - Remember Phase 1 backend requires Clerk sign-in (`Authorization: Bearer <token>`) to stream audio (`GET /api/stream/{song_id}`) and call `/api/songs/generate` & `/api/songs/generated`.
5. **AI-Generated Music Features:**
   - Include the **Generated** tab (calling `GET /api/songs/generated` — showing active queue jobs + completed `Sniffle AI` tracks), mood-based generation prompt (`POST /api/songs/generate`), and an **`AI Generated`** indicator in the mobile player for `Sniffle AI` tracks.
6. **Hardcoded / Mock Data Mode (Pi arrives Thursday):**
   - App MUST run cleanly with realistic hardcoded mock data (real titles, artists, lo-fi generated tracks, sample audio or demo playback) and a single clean toggle/config to flip over to the live Raspberry Pi FastAPI URL once the Pi is online.
7. **Nano Banana 3 Artwork (`image-generator` subagent):**
   - User wants to see what **Nano Banana 3** (`image-generator` subagent) can do for app artwork/covers!
   - **Budget constraint:** *"Be mindful of using too many credits on image generation."* Generate a small, curated set (e.g., **3–4 high-impact cohesive images**: e.g., 3 bespoke lo-fi / dark-violet album covers matching Sniffle's aesthetic + optionally 1 splash/hero visual — NOT 15–20 images!).
8. **Codebase Understandability:**
   - User noted: *"I'm not very familiar with Swift so the codebase needs to be understandable."*
9. **Design Skills & Per-Screen Audit Notes (ALL 4 ALREADY INSTALLED):**
   - `~/.agents/skills/ui-ux-pro-max/SKILL.md` (keep Sniffle's existing brand tokens; use for mobile/a11y rules & `references/pro-rules.md`)
   - `~/.agents/skills/impeccable/SKILL.md` (design & build every screen/component)
   - `~/.agents/skills/animate-expo/SKILL.md` (+ `RECIPES.md` — all motion, gestures, sheets, `NativeTabs`, haptics, Reanimated 4 `.get()`/`.set()`, `scheduleOnRN`, `useReducedMotion`, 120fps `CADisableMinimumFrameDurationOnPhone`)
   - `~/.agents/skills/no-ai-design-slop/SKILL.md` (+ `ARTICLE.md` — final check on every screen + short per-screen note on what was flagged and changed!)

---

## 2. Critical First Question to Ask User Before Designing Phase 3

Ask ONE clear multiple-choice question upfront: **Expo / React Native (TypeScript) vs. Native Swift / SwiftUI?**

Key facts discovered on this Mac (share briefly with the user when asking):
- **Why Expo / React Native (TypeScript) is strongly recommended here:**
  1. User explicitly asked to install **`animate-expo`** (an Expo + Reanimated 4 + Expo Router `NativeTabs` skill!).
  2. User explicitly said **"I'm not very familiar with Swift"** — whereas the web app is already React + TypeScript + Clerk + Zustand!
  3. Expo Router's **`NativeTabs`** (`expo-router/unstable-native-tabs`) renders a **real native iOS `UITabBarController`** with iOS 26 Liquid Glass automatically.
  4. Full **Xcode is not currently active** on this laptop (`xcode-select` points to `/Library/Developer/CommandLineTools`, not `Xcode.app`), AND the laptop has limited RAM — an Expo TypeScript project can be typechecked/tested cleanly right now on this laptop and built on-device via EAS Build or once Xcode is installed.
- **If the user still prefers Native Swift / SwiftUI:**
  - Keep architecture ultra-clean, heavily commented, modular MVVM with zero third-party bloat beyond Clerk iOS SDK, native SwiftUI `TabView` (Liquid Glass), `AVQueuePlayer` + `AVAudioSession(.playback)` + `MPNowPlayingInfoCenter`, and generate an Xcode project (`project.yml` / SwiftPM package + `.xcodeproj` structure).
