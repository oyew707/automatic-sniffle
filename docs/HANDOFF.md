# Agent Handoff — Automatic Sniffle (Raspberry Pi + Queue + Web Admin + iOS App)

**Date:** 2026-12-15  
**Isolated Worktree:** `/Users/einsteinoyewole/PycharmProjects/automatic-sniffle/.worktrees/pi-queue-mobile`  
**Active Branch:** `feat/pi-queue-mobile` (`main` is untouched and clean — NEVER commit to `main`)

---

## 1. Current Status Across the 3 Phases

| Phase | Scope | Status | Key Docs |
|---|---|---|---|
| **Phase 1** | Backend, `homelab-queue`, Pi Infra, Open Signed-In Range Streaming, Admin API, Capable-Machine Worker CLI | **COMPLETE** (`42fc7f2..f3d19fc`, 103 tests + 48 subtests passing, full whole-branch review + fix wave verified) | [Phase 1 Spec](superpowers/specs/2026-12-15-backend-queue-infra-design.md), [Phase 1 Plan](plans/2026-12-15-phase1-backend-queue-infra.md) |
| **Phase 2** | Web App — Admin Catalog Page, Explore Mood Generator, Library `Generated` Tab, Player `AI Generated` Badge, Auth Streaming, Gapless Preloading, `VITE_USE_MOCK_DATA=true` | **SPEC & PLAN READY** (Design was presented to user; confirm & execute!) | [Phase 2 Spec](superpowers/specs/2026-12-15-phase2-web-admin-ai-design.md), [Phase 2 Plan](plans/2026-12-15-phase2-web-admin-ai.md) |
| **Phase 3** | iOS Mobile App (Liquid Glass native tabs, lock-screen audio, Clerk auth, Nano Banana 3 artwork, mock data, 4 design skills) | **HANDOFF BRIEF READY** (Needs 1 question: Expo/RN vs SwiftUI, then spec → plan → build) | [Phase 3 Notes](superpowers/specs/2026-12-15-phase3-ios-handoff-notes.md), [Reference Image](superpowers/specs/assets/ios-reference-mockup.png) |

---

## 2. Environment & Constraints to Remember

- **Low-RAM Laptop:** Do NOT spin up Docker containers or load PyTorch/ML model weights during tests on this laptop!
- **Python Environment:** Use `/Library/Frameworks/Python.framework/Versions/3.13/bin/python3` for all backend unit tests (all 9 non-Docker test files pass in ~7.5s).
- **Frontend `node_modules`:** Already installed in the root workspace (`/Users/einsteinoyewole/PycharmProjects/automatic-sniffle/frontend/node_modules`). Symlink `.worktrees/pi-queue-mobile/frontend/node_modules -> ../../../frontend/node_modules` instead of running `npm install`.
- **Shared Homelab Infra (`https://github.com/oyew707/homelab`, private repo accessible via `git`):**
  - Owns PostgreSQL (`QUEUE_DB_NAME=queue`), Garage S3, and Python package `packages/homelab-queue` (`homelab_queue.QueueClient`).
  - Phase 1 removed `nosql`, `reldb`, and `objstore` from `docker/compose.yaml` and wired `app/queue/` directly to `homelab_queue.QueueClient`.
- **Raspberry Pi arrives Thursday:** No live Postgres/Garage DB is running right now; both Phase 2 (`VITE_USE_MOCK_DATA=true`) and Phase 3 (hardcoded realistic mock data) must work cleanly offline with a clean flip to the live FastAPI API.
- **4 Global Design Skills ALREADY INSTALLED** in `~/.agents/skills/`:
  1. `/Users/einsteinoyewole/.agents/skills/impeccable/SKILL.md` (+ `reference/craft-floor.md`, `reference/operate.md`)
  2. `/Users/einsteinoyewole/.agents/skills/ui-ux-pro-max/SKILL.md` (+ `references/pro-rules.md`)
  3. `/Users/einsteinoyewole/.agents/skills/no-ai-design-slop/SKILL.md` (+ `ARTICLE.md`)
  4. `/Users/einsteinoyewole/.agents/skills/animate-expo/SKILL.md` (+ `RECIPES.md`)
  - **Rule:** Read each `SKILL.md` fully before writing any UI code. Keep Sniffle's existing Dark Zinc-950 (`#09090b`) + Violet-500 (`#8b5cf6`) brand tokens. Finish EVERY screen with a short note on what `no-ai-design-slop` flagged and what you changed.

---

## 3. Exact Next Step for the Incoming Agent

1. Read this file (`docs/HANDOFF.md`), [Phase 2 Spec](superpowers/specs/2026-12-15-phase2-web-admin-ai-design.md), and [Phase 2 Plan](plans/2026-12-15-phase2-web-admin-ai.md).
2. Read the 4 installed design `SKILL.md` files listed above.
3. Confirm with the user whether to execute **Phase 2** immediately (using `subagent-driven-development` or inline execution) or review any tweaks to the Phase 2 spec first.
4. Once Phase 2 is complete and verified (`npm test && npm run build` + per-screen `no-ai-design-slop` audit notes), read [Phase 3 Notes](superpowers/specs/2026-12-15-phase3-ios-handoff-notes.md) + `docs/superpowers/specs/assets/ios-reference-mockup.png`, ask the Expo/RN vs. SwiftUI stack question, and build Phase 3 on the same `feat/pi-queue-mobile` branch.
