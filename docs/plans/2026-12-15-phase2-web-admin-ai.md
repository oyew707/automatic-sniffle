# Phase 2: Web App (Admin Page, Generated Tab, AI Badge & Preloading) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use subagent-driven-development (recommended) or executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the Admin catalog management page (single + batch folder upload, inline edit, delete, requeue, scan-missing), wire Explore mood generation and the Library `Generated` tab, add `AI Generated` indicators, fix authenticated streaming, and add gapless next-track preloading—with an optional `VITE_USE_MOCK_DATA=true` preview mode.

**Architecture:** Extend the existing React 19 + TypeScript + Vite + Zustand + Clerk web app (`frontend/`) strictly within Sniffle's Dark Zinc-950 (`#09090b`) + Violet-500 (`#8b5cf6`) design system. Every API call routes to Phase 1's FastAPI endpoints or falls back to realistic in-memory mock fixtures when `VITE_USE_MOCK_DATA=true`.

**Tech Stack:** React 19, TypeScript, Vite 8, Zustand 5, `@clerk/clerk-react`, `lucide-react`, `framer-motion`, `react-h5-audio-player`, Jest 30 + React Testing Library.

## Global Constraints

- Work strictly inside `/Users/einsteinoyewole/PycharmProjects/automatic-sniffle/.worktrees/pi-queue-mobile` on branch `feat/pi-queue-mobile`; never touch `main`.
- **Read all 4 globally installed design skills BEFORE writing any UI code:**
  - `/Users/einsteinoyewole/.agents/skills/ui-ux-pro-max/SKILL.md`
  - `/Users/einsteinoyewole/.agents/skills/impeccable/SKILL.md` (+ `reference/craft-floor.md` & `reference/operate.md`)
  - `/Users/einsteinoyewole/.agents/skills/no-ai-design-slop/SKILL.md` (+ `ARTICLE.md`)
  - `/Users/einsteinoyewole/.agents/skills/animate-expo/SKILL.md`
- **One design system:** Keep Sniffle's existing tokens in `frontend/src/App.css` (`#09090b`, `#18181b`, `#27272a`, `#8b5cf6`, `#7c3aed`, `#fafafa`, `#a1a1aa`, `Inter`). Never introduce one-off colors, fonts, eyebrows, nested cards, pulsing halos, or lorem ipsum.
- **Per-screen audit requirement:** Finish every screen with a short note on what `no-ai-design-slop` flagged and what you changed.
- **Low RAM:** Symlink `.worktrees/pi-queue-mobile/frontend/node_modules` → `../../../frontend/node_modules` (already installed in main workspace, gitignored) instead of duplicating `node_modules`.
- **Git commits in worktree:** `.git` writes inside the worktree require `BypassSandbox: true` on `git add`/`git commit` commands only; run `npm test` and `npm run build` in standard sandbox mode.

---

## Pre-Flight Setup Step

- [ ] **Symlink `node_modules` and verify baseline frontend tests**
```bash
ln -sfn ../../../frontend/node_modules .worktrees/pi-queue-mobile/frontend/node_modules
cd .worktrees/pi-queue-mobile/frontend && npm test
```
Expected: Existing Jest tests (`trieSearch.test.tsx`, `api.test.tsx`, `App.test.tsx`, `header.test.tsx`) pass.

---

### Task 1: Types, Env Toggle, Realistic Mock Data & Phase 1 API Client

**Files:**
- Modify: `frontend/src/env.ts`
- Modify: `frontend/src/env.mock.ts`
- Modify: `frontend/src/types.tsx`
- Create: `frontend/src/mockData.ts`
- Modify: `frontend/src/api.tsx`
- Modify: `frontend/src/store/playerStore.ts`
- Test: `frontend/tests/api.test.tsx`

**Interfaces:**
- Produces:
  - `USE_MOCK_DATA` in `env.ts` / `env.mock.ts`
  - `isAiGeneratedSong(song)` in `types.tsx`
  - `streamUrl(songId, authToken?)`
  - `generateSong`, `getGeneratedFeed`, `getAdminMe`, `getAdminSongs`, `uploadAdminSong`, `uploadAdminSongsBatch`, `updateAdminSong`, `deleteAdminSong`, `requeueAdminSong`, `scanMissingEnrichments` in `api.tsx`
  - `ViewKey = 'home' | 'explore' | 'library' | 'admin'`, `LibraryTab = 'playlists' | 'liked' | 'liked-playlists' | 'generated'` in `playerStore.ts` (and `setActiveView` resets `activePage` to `{ kind: 'view', view }`)

- [ ] **Step 1 (RED):** Add Jest tests in `frontend/tests/api.test.tsx` covering `streamUrl` with/without token, `generateSong`, `getGeneratedFeed`, `getAdminMe`, `getAdminSongs`, `uploadAdminSong`, `uploadAdminSongsBatch`, `updateAdminSong`, `deleteAdminSong`, `requeueAdminSong`, `scanMissingEnrichments`, and `isAiGeneratedSong`.
- [ ] **Step 2:** Run `cd .worktrees/pi-queue-mobile/frontend && npm test -- tests/api.test.tsx` — verify RED.
- [ ] **Step 3 (GREEN):** Implement `env.ts`, `env.mock.ts`, `types.tsx`, `mockData.ts` (realistic catalog + lo-fi `Sniffle AI` tracks with in-memory CRUD/generate state), `api.tsx`, and `playerStore.ts`.
- [ ] **Step 4:** Run `cd .worktrees/pi-queue-mobile/frontend && npm test` — verify all tests PASS.
- [ ] **Step 5:** Commit: `feat(web): add Phase 1 API clients, mock preview data, and store views for admin & generated`.

---

### Task 2: Explore `Made For You` Wiring & Library `Generated` Tab

**Files:**
- Modify: `frontend/src/views/explorePage.tsx`
- Modify: `frontend/src/views/libraryPage.tsx`
- Modify: `frontend/src/App.css`
- Test: `frontend/tests/generatedFlow.test.tsx`

**Interfaces:**
- Consumes: Task 1 (`generateSong`, `getGeneratedFeed`, `usePlayerStore` with `libraryTab: 'generated'`)
- Produces:
  - Explore mood generator with optional duration chips (`Auto` / `30s` / `45s` / `90s`), inline confirmation, and `"View in Generated"` action
  - Library `Generated` tab rendering active queue jobs (gentle polling while active) + completed `Sniffle AI` tracks + actionable empty state

- [ ] **Step 1 (RED):** Create `frontend/tests/generatedFlow.test.tsx` testing Explore mood submission (`POST /api/songs/generate`), blank-mood guard, duration selection, navigation to Library `Generated`, and `GeneratedSongsPanel` (pending jobs, completed songs, failed job display, empty state CTA).
- [ ] **Step 2:** Run `npm test -- tests/generatedFlow.test.tsx` — verify RED.
- [ ] **Step 3 (GREEN):** Update `explorePage.tsx`, `libraryPage.tsx`, and `App.css` (removing `.ai-prompt-box`'s infinite `glow-pulse` animation and adding clean focus-within + generated panel styles using existing CSS custom properties).
- [ ] **Step 4:** Run `no-ai-design-slop` audit on Explore & Library Generated tab, fix anything flagged, and record the short audit note.
- [ ] **Step 5:** Run `npm test` — verify PASS.
- [ ] **Step 6:** Commit: `feat(web): wire mood-based AI generation on Explore and add Library Generated tab`.

---

### Task 3: Player `AI Generated` Indicator, Auth Token Streaming & Gapless Next-Track Preloading

**Files:**
- Create: `frontend/src/hooks/useTrackPreload.ts`
- Modify: `frontend/src/components/fullscreenPlayer.tsx`
- Modify: `frontend/src/components/miniPlayer.tsx`
- Modify: `frontend/src/components/songRow.tsx`
- Modify: `frontend/src/App.css`
- Test: `frontend/tests/playerAiAndPreload.test.tsx`

**Interfaces:**
- Consumes: Task 1 (`streamUrl`, `isAiGeneratedSong`), `useAuth().getToken()`, `usePlayerStore` (`queue`, `setActivePage`)
- Produces:
  - `useTrackPreload(nextTrack, authToken, shouldPreload)`
  - `AI Generated` badge + clickable `Sniffle AI` link + generation mood caption in `FullscreenPlayer`; compact `AI` badge in `MiniPlayer` & `SongRow`
  - Authenticated stream URLs (`?token=<jwt>`) in `FullscreenPlayer` & `MiniPlayer`

- [ ] **Step 1 (RED):** Create `frontend/tests/playerAiAndPreload.test.tsx` testing:
  - `AI Generated` badge shown for `Sniffle AI` track and hidden for regular track across `FullscreenPlayer`, `MiniPlayer`, and `SongRow`.
  - Stream URL includes `?token=...` once Clerk `getToken()` resolves.
  - `useTrackPreload` issues a single `Range: bytes=0-262143` prefetch when `shouldPreload` becomes true and aborts/cleans up on track change or unmount.
- [ ] **Step 2:** Run `npm test -- tests/playerAiAndPreload.test.tsx` — verify RED.
- [ ] **Step 3 (GREEN):** Implement `useTrackPreload.ts` and update `fullscreenPlayer.tsx`, `miniPlayer.tsx`, `songRow.tsx`, and `App.css`.
- [ ] **Step 4:** Run `no-ai-design-slop` audit on Player & SongRow, fix anything flagged, and record the short audit note.
- [ ] **Step 5:** Run `npm test` — verify PASS.
- [ ] **Step 6:** Commit: `feat(web): add AI Generated player badge, authenticated streaming, and next-track preloading`.

---

### Task 4: Admin Catalog Page (`adminPage.tsx`) & Conditional Sidebar Navigation

**Files:**
- Create: `frontend/src/views/adminPage.tsx`
- Modify: `frontend/src/components/sidebar.tsx`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/App.css`
- Test: `frontend/tests/adminPage.test.tsx`
- Modify: `frontend/tests/App.test.tsx`

**Interfaces:**
- Consumes: Task 1 (all Admin API functions + `USE_MOCK_DATA`), `useAuth().getToken()`, `usePlayerStore`
- Produces:
  - `AdminPage` view (top action bar + inline single/batch upload workspace + searchable/filterable catalog table with enrichment health, inline edit row, requeue, inline two-step delete, scan-missing)
  - Conditional `Admin` sidebar nav item (visible when `getAdminMe` returns `is_admin: true` or `USE_MOCK_DATA=true`)

- [ ] **Step 1 (RED):** Create `frontend/tests/adminPage.test.tsx` covering:
  - Catalog load + search + `Missing Enrichment` / `AI Generated` filters
  - Single track upload form submission & queued tasks confirmation
  - Batch folder file selection pairing preview & submission report
  - Inline edit expansion, save (`PATCH`), and cancel
  - Re-queue missing tasks and Scan Missing global trigger
  - Inline two-step Delete confirmation (`DELETE`)
  - Update `frontend/tests/App.test.tsx` to verify `activeView === 'admin'` renders `AdminPage`.
- [ ] **Step 2:** Run `npm test -- tests/adminPage.test.tsx tests/App.test.tsx` — verify RED.
- [ ] **Step 3 (GREEN):** Implement `adminPage.tsx`, update `sidebar.tsx`, `App.tsx`, and `App.css` (Operate-mode table, inline editor, segmented upload toggle, accessible health pills, skeleton loading rows, `tabular-nums`, keyboard focus rings).
- [ ] **Step 4:** Run `no-ai-design-slop` audit on `AdminPage`, fix anything flagged, and record the short audit note.
- [ ] **Step 5:** Run full verification:
```bash
cd .worktrees/pi-queue-mobile/frontend && npm test && npm run build
```
Expected: All Jest suites PASS, `tsc -b && vite build` succeeds with 0 errors.
- [ ] **Step 6:** Commit: `feat(web): add Admin catalog upload and management page`.

---

### Task 5: Phase 2 Final Review & Polish

- [ ] Run a read-only whole-Phase-2 diff review checking TypeScript strictness, accessibility (keyboard nav, focus rings, ARIA labels, contrast >= 4.5:1), `no-ai-design-slop` compliance, and live-vs-mock parity.
- [ ] Fix any Important findings, re-run `npm test && npm run build`, and report all per-screen `no-ai-design-slop` audit notes to the user before moving to Phase 3 (iOS App).
