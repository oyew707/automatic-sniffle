# Phase 2 Design Spec: Web App — Admin Catalog Page, AI Generated Features & Preloading

**Date:** 2026-12-15  
**Branch / Worktree:** `feat/pi-queue-mobile` (`.worktrees/pi-queue-mobile`)  
**Depends On:** Phase 1 Backend (`42fc7f2..f3d19fc`, complete and verified with 103 unit tests)

---

## 1. Goals & Design System Constraints

1. **Preserve Sniffle's established design system** ([frontend/src/App.css](../../../frontend/src/App.css)):
   - Existing brand tokens win first: `--bg: #09090b` (Zinc-950), `--surface: #18181b` (Zinc-900), `--surface-2: #27272a` (Zinc-800), `--border: rgba(255,255,255,0.08)`, `--text: #fafafa`, `--text-muted: #a1a1aa`, `--accent: #8b5cf6` (Violet-500), `--accent-hover: #7c3aed`, `--glass: rgba(24,24,27,0.72)`, `--radius: 12px`, `Inter` / system sans, and the `automatic_sniffle.png` logo.
   - Add restrained semantic operational tokens only where real state demands them: `--success: #22c55e`, `--warning: #f59e0b`, `--danger: #ef4444`.
   - Use **one design system** across every screen — zero one-off hex colors, font families, or arbitrary corner radii.
2. **Design skill discipline** (all 4 skills already installed globally in `~/.agents/skills/` — read each `SKILL.md` fully before writing UI code):
   - **`ui-ux-pro-max`**: Do NOT replace Sniffle's existing tokens/fonts; consult only for accessibility/interaction craft.
   - **`impeccable` (`Operate` mode — read `reference/craft-floor.md` & `reference/operate.md`)**:
     - Scan-first density, earned familiarity, zero eyebrows/kickers above headings, zero nested cards inside cards, zero section numbers (`01 / 02`), zero decorative pulsing glows/halos, zero emoji as icons (`lucide-react` icons only), tabular numerals (`font-variant-numeric: tabular-nums`) on durations/counts/BPMs, full interaction states (default, hover, focus-visible, active, disabled, loading skeletons, actionable empty states, error with recovery, success confirmation), inline progressive disclosure over heavy modals, crisp 150–250ms state transitions only.
   - **`no-ai-design-slop` (read `SKILL.md` & `ARTICLE.md`)**: Audit every new/updated screen before marking done, fix anything flagged, and output a short per-screen audit note listing what was flagged and what was changed.
3. **Dual Live + Preview Mode (`VITE_USE_MOCK_DATA=true`):**
   - Wire all new UI directly to Phase 1's live FastAPI endpoints.
   - Support an optional `VITE_USE_MOCK_DATA=true` env toggle backed by realistic in-memory catalog & lo-fi generated mock data (`frontend/src/mockData.ts`) with working upload, edit, delete, requeue, scan-missing, and generate mutations so the user can preview everything locally before their Raspberry Pi arrives.
   - Never use lorem ipsum or fake placeholder stats.

---

## 2. Frontend API, Types & Mock Layer

### 2.1 Environment (`frontend/src/env.ts` & `frontend/src/env.mock.ts`)
- Export `USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA === 'true'` in `env.ts` (and `export const USE_MOCK_DATA = false;` in `env.mock.ts` for Jest).

### 2.2 Types (`frontend/src/types.tsx`)
Extend existing types (backwards-compatible):
- `SongIndexEntry`: add optional `cover_art?: string | null`, `duration?: number`, `genres?: string[]`, `ai_generated?: boolean`, `generated_for_user_id?: string | null`.
- `SongMetadata`: add optional `bpm?: number`, `key?: string`, `sampling_rate?: number`, `generated_for_user_id?: string | null`, `generation_mood?: string | null`, `generation_model?: string | null`.
- Add:
  - `GeneratedJob`: `{ job_id: string; status: 'pending' | 'processing' | 'completed' | 'failed'; mood: string; duration_seconds?: number | null; error?: string | null; created_at?: string | null }`
  - `GeneratedFeedResponse`: `{ songs: Song[]; jobs: GeneratedJob[] }`
  - `GenerateSongPayload`: `{ mood: string; duration_seconds?: number | null }`
  - `GenerateSongResponse`: `{ job_id: string; status: string; mood: string; duration_seconds?: number | null; created_at?: string | null }`
  - `AdminSongRecord`: `{ song_id: string; title: string; artist_ids: string[]; artist_names: string[]; ai_generated: boolean; meta: SongMetadata; has_embedding: boolean; has_genres: boolean; has_lyrics: boolean; has_audio_features: boolean; missing_tasks: string[]; pending_tasks: string[] }`
  - `AdminBatchUploadResult`: `{ succeeded: Array<{ filename: string; song: Song; enqueued_tasks: string[] }>; failed: Array<{ filename: string; error: string }> }`
  - `AdminScanMissingResult`: `{ songs_scanned: number; jobs_enqueued: number; by_task: Record<string, number> }`
  - `AdminUpdateSongPayload`: `{ title?: string; artists?: string[]; album?: string | null; release_date?: string; explicit?: boolean; genres?: string[]; description?: string | null; cover_art?: string | null }`
- Add helper `isAiGeneratedSong(song: Partial<Song> | null | undefined): boolean` checking `Boolean(song?.ai_generated || song?.artist_names?.includes('Sniffle AI') || song?.meta?.generated_for_user_id)`.

### 2.3 API Client (`frontend/src/api.tsx`)
- **`streamUrl(songId: string, authToken?: string | null): string`**:
  - Returns `${BASE_URL}/api/stream/${songId}` (or appends `?token=${encodeURIComponent(authToken)}` when `authToken` is truthy, matching Phase 1's stream-scoped `?token=` support in `app/server/security.py`).
- Add `mutateFormData<T>(path, formData, authtoken)` (no manual `Content-Type` header so browser sets multipart boundary automatically).
- Add Phase 1 API functions (each short-circuiting to `mockData.ts` when `USE_MOCK_DATA` is true):
  - `generateSong(payload: GenerateSongPayload, authtoken: string): Promise<GenerateSongResponse>` → `POST /api/songs/generate`
  - `getGeneratedFeed(authtoken: string): Promise<GeneratedFeedResponse>` → `GET /api/songs/generated`
  - `getAdminMe(authtoken: string): Promise<{ is_admin: boolean; user_id: string }>` → `GET /api/admin/me`
  - `getAdminSongs(authtoken: string): Promise<AdminSongRecord[]>` → `GET /api/admin/songs`
  - `uploadAdminSong(formData: FormData, authtoken: string): Promise<{ song: Song; enqueued_tasks: string[] }>` → `POST /api/admin/songs`
  - `uploadAdminSongsBatch(formData: FormData, authtoken: string): Promise<AdminBatchUploadResult>` → `POST /api/admin/songs/batch`
  - `updateAdminSong(songId: string, payload: AdminUpdateSongPayload, authtoken: string): Promise<Song>` → `PATCH /api/admin/songs/{songId}`
  - `deleteAdminSong(songId: string, authtoken: string): Promise<{ message: string; song_id: string; deleted_s3_keys: string[]; s3_warnings?: string[] }>` → `DELETE /api/admin/songs/{songId}`
  - `requeueAdminSong(songId: string, tasks: string[] | null, authtoken: string): Promise<{ song_id: string; enqueued_tasks: string[] }>` → `POST /api/admin/songs/{songId}/requeue`
  - `scanMissingEnrichments(authtoken: string): Promise<AdminScanMissingResult>` → `POST /api/admin/songs/scan-missing`
- Note: Fix existing `createPlaylist` payload mismatch in `libraryPage.tsx` vs `app/server/schema.py` only if touched; stay focused on Phase 2 scope.

---

## 3. Store & Navigation Updates (`frontend/src/store/playerStore.ts`, `sidebar.tsx`, `App.tsx`)

- Extend `ViewKey = 'home' | 'explore' | 'library' | 'admin'`.
- Extend `LibraryTab = 'playlists' | 'liked' | 'liked-playlists' | 'generated'`.
- Clear `activePage` back to `{ kind: 'view', view }` inside `setActiveView(v)` so clicking a sidebar nav item always leaves Artist/Playlist detail pages cleanly.
- In `Sidebar`: check `getAdminMe(token)` when signed in (or immediately show in `USE_MOCK_DATA` mode). Render the `Admin` nav button (`SlidersHorizontal` lucide icon) ONLY when `isAdmin === true`.
- In `App.tsx`: render `<AdminPage />` when `activeView === 'admin'`.

---

## 4. Screen 1: Admin Catalog Page (`frontend/src/views/adminPage.tsx`)

**Surface mode:** `Operate` (dense, scan-first, restrained; zero eyebrows, zero nested cards, zero hero stat counters).

### Layout & Interactions
1. **Top Action Bar:**
   - `<h1>Catalog Admin</h1>` with live inline catalog summary text beside it (`"{N} tracks · {M} need enrichment"`, tabular numerals, no giant stat tiles).
   - Two clearly tiered buttons:
     - Primary (`lib-btn--primary`): `"Upload Songs"` (toggles inline collapsible Upload Workspace).
     - Secondary (`lib-btn`): `"Scan Missing"` (calls `scanMissingEnrichments()`, shows inline status feedback: `"Scanned 42 tracks — queued 6 tasks"` or error with retry).
2. **Inline Collapsible Upload Workspace (Segmented Toggle: `Single Track` | `Batch Folder`):**
   - **Single Track form:**
     - Audio file dropzone/input accepting `.flac,.mp3,.wav,.m4a` (required, shows filename & size).
     - Optional Cover Image input (`.png,.jpg,.jpeg,.webp`) and optional `.info.json` input.
     - Compact 2-column grid of optional metadata overrides: Title, Artists (comma-separated), Album, Genres (comma-separated), Release Date (`YYYY-MM-DD`), Explicit checkbox, Description.
     - Submit button `"Upload & Queue Enrichment"` with disabled/loading state; inline validation errors next to fields; on success prepends/reloads catalog and displays `"Uploaded '<title>' — queued: embedding, genre, lyrics, audio features"`.
   - **Batch Folder form:**
     - Folder picker (`<input type="file" webkitdirectory multiple />`) plus multi-file picker accepting audio + `.info.json` + cover images.
     - Pre-upload pairing preview table showing each detected audio file alongside matched `.info.json` and cover art indicators (mirrors `populate_music_catalog.py` pairing rules!).
     - Submit button `"Upload {N} Tracks"`; after upload displays clear per-file succeeded / failed summary list.
3. **Catalog Filter Bar & Table:**
   - Search input (filters by title, artist, genre) + segmented filter (`All` | `Missing Enrichment` | `AI Generated`).
   - Loading state: subtle skeleton rows (not a centered spinner).
   - Empty state: actionable guidance (`"No songs in catalog yet — upload a track or folder above to get started."`).
   - Table columns (responsive — collapses gracefully on narrow viewports):
     - **Track:** 40×40 cover thumb (or `Music` lucide icon), title, artists, subtle `"AI"` tag if `ai_generated`.
     - **Duration:** `m:ss` in `tabular-nums`.
     - **Enrichment Health:** 4 compact labeled pills (`Embed`, `Genre`, `Lyrics`, `Audio`) showing `Ready` (muted green check), `Queued` (violet clock when in `pending_tasks`), or `Missing` (amber alert). Accessible `aria-label` + visible text — never color alone.
     - **Actions:**
       - `Edit` button → expands an **inline edit row** directly beneath the track row (no modal!) with fields for Title, Artists, Album, Genres, Release Date, Explicit, Description, Cover Art URL + `Save` / `Cancel` buttons.
       - `Re-queue` button (shown when `missing_tasks.length > 0`, or dropdown/action to requeue missing tasks) → calls `requeueAdminSong(song_id, null)` with inline confirmation.
       - `Delete` button → inline two-step confirmation (`"Confirm Delete"` / `"Cancel"`) to prevent accidental deletion without `window.confirm`.

---

## 5. Screen 2: Explore `Made For You` & Library `Generated` Tab

### 5.1 Explore Page (`frontend/src/views/explorePage.tsx`)
- Keep existing Browse Genres and Top Charts structure untouched (refinement, not unsolicited redesign).
- Upgrade the **Made For You** section:
  - Remove infinite `@keyframes glow-pulse` animation on `.ai-prompt-box` in `App.css` (flagged by `no-ai-design-slop` & `impeccable` craft floor); replace with crisp `1px solid var(--border)` that transitions cleanly to `var(--accent)` on `:focus-within`.
  - Add compact duration selector pills (`Auto`, `30s`, `45s`, `90s` — matching Stable Audio timing conditioning) next to the mood input.
  - Wire submit to `generateSong({ mood, duration_seconds }, token)` (prompting sign-in cleanly if signed out).
  - On `202 Accepted`, show inline confirmation (`"Queued '<mood>' for Stable Audio generation."`) with a `"View in Generated"` action button that switches to `activeView = 'library'` and `libraryTab = 'generated'`.

### 5.2 Library `Generated` Tab (`frontend/src/views/libraryPage.tsx`)
- Add `{ key: 'generated', label: 'Generated' }` to `TABS` in `LibraryPage`.
- Create `GeneratedSongsPanel`:
  - Fetches `getGeneratedFeed(token)` on mount.
  - Only polls (every 10s) when `jobs.some(j => j.status === 'pending' || j.status === 'processing')`, stopping automatically when idle.
  - **Active Queue section** (only rendered when `jobs.length > 0`): compact rows showing mood prompt, honest static status badge (`Queued` / `Generating` / `Failed` — NO fake pulsing dot!), optional duration, and failure reason if `failed`.
  - **Completed Tracks section:** renders user's `Sniffle AI` songs using `SongRow` (showing generation mood subtitle and AI badge, playable immediately into queue).
  - **Empty state** (when both `songs` and `jobs` are empty): explains how offline lo-fi generation works and provides a direct `"Generate a Lo-Fi Track"` button navigating to `Explore`.

---

## 6. Screen 3: Player AI Indicator, Auth Streaming & Next-Track Preloading

### 6.1 Authenticated Streaming (`fullscreenPlayer.tsx`, `miniPlayer.tsx`)
- Resolve Clerk JWT via `useAuth().getToken()` into state whenever `currentTrack?.song_id` changes, and pass `streamUrl(currentTrack.song_id, authToken)` to `<AudioPlayer src={...} />` so Phase 1's `require_auth` check succeeds seamlessly.
- In `USE_MOCK_DATA` mode, handle mock audio gracefully (e.g. short silent/WebAudio or clear demo playback state without crashing `AudioPlayer`).

### 6.2 `AI Generated` Indicator (`fullscreenPlayer.tsx`, `miniPlayer.tsx`, `songRow.tsx`)
- Render a compact, consistent **`AI Generated`** badge (`Sparkles` 12px icon + `"AI Generated"`, styled with `--accent-bg` / `--accent` tokens — no glow, no gradient text) whenever `isAiGeneratedSong(track)` is true:
  - **`FullscreenPlayer`**: Inline badge next to track metadata + clickable `"Sniffle AI"` artist name (opens `ArtistPage`) + subtle mood line (`"Prompt: rainy midnight coffee shop lo-fi"`) if `meta.generation_mood` exists.
  - **`MiniPlayer`**: Compact `"AI"` tag beside the track title so listeners immediately know what's playing even when minimized.
  - **`SongRow`**: Compact `"AI"` tag inline with track title.

### 6.3 Gapless Next-Track Preloading (`frontend/src/hooks/useTrackPreload.ts`)
- Create a small dedicated hook `useTrackPreload(nextTrack: Song | undefined, authToken: string | null, shouldPreload: boolean)`:
  - Triggered when the current track is within ~15 seconds of finishing (or immediately once playback starts if `duration <= 45`).
  - Once per `nextTrack.song_id`, warms the browser cache by issuing a lightweight Range fetch (`Range: bytes=0-262143` with `Authorization: Bearer <token>`, abortable on unmount/track change) AND creating a hidden `<audio preload="auto">` element pointed at `streamUrl(nextTrack.song_id, authToken)`.
  - Cleans up the `<audio>` element and `AbortController` on track change/unmount so RAM stays low on the user's laptop.

---

## 7. Verification & Acceptance Criteria

- Symlink `.worktrees/pi-queue-mobile/frontend/node_modules -> ../../../frontend/node_modules` (gitignored) so Jest & Vite run cleanly with zero duplicate disk/RAM usage.
- Unit tests (Jest + React Testing Library):
  - `frontend/tests/adminPage.test.tsx`: single upload, batch folder pairing & upload, catalog search/filter, inline edit, requeue, delete two-step confirmation, scan-missing.
  - `frontend/tests/generatedFlow.test.tsx`: Explore mood submit → `POST /api/songs/generate` + navigation to Library `Generated` tab; Library `Generated` tab rendering pending jobs, completed tracks, and empty state.
  - `frontend/tests/playerAiAndPreload.test.tsx`: `AI Generated` badge visibility on `Sniffle AI` vs regular tracks, auth token appended to stream URL, next-track preload trigger & cleanup.
  - Update `frontend/tests/App.test.tsx` and `frontend/tests/api.test.tsx` so all existing + new Jest tests pass (`npm test`).
- Production build check: `npm run build` (`tsc -b && vite build`) passes with zero TypeScript or bundler errors.
- **`no-ai-design-slop` audit pass:** Review Admin Page, Explore/Generated Tab, and Player changes against `no-ai-design-slop`, fix anything flagged, and report a short per-screen audit note to the user.
