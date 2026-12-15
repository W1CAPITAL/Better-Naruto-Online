# BNO Web Lab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deploy a private Cloudflare-hosted SWF lab that uses Ruffle and imports local SWF/ZIP assets without uploading game files.

**Architecture:** A Worker serves a single-page lab. The browser reads selected files locally, uses a ZIP parser to index SWFs, and loads selected SWF bytes into Ruffle. The workers.dev shell is public; the UI contains no game assets and has no upload endpoint.

**Tech Stack:** Cloudflare Workers, vanilla HTML/CSS/JS, Ruffle WebAssembly, JSZip.

**Spec:** `docs/superpowers/specs/2026-12-15-bno-web-lab-design.md`

## Global Constraints
- No game binaries, DLLs, cache databases, Cookies, session data or credentials in GitHub/Cloudflare.
- No server-side file upload or proxy.
- No auth/gameplay/server modifications.
- Do not claim full game compatibility until proven.

## Review Focus
- ZIP entries with traversal paths or absolute paths must not be exposed.
- Sensitive profile files and cache databases must not be selectable.
- Large archives must not freeze the UI; cap entry count and per-entry size.
- Ruffle load errors must be visible and not leave a stale player.
- The public Worker accepts only GET/HEAD for fixed asset paths.

---

### Task 1: Browser shell and import logic

**Files:**
- Create: `play/web-lab/index.html`
- Create: `play/web-lab/app.js`
- Create: `play/web-lab/styles.css`
- Test: `play/web-lab/tests.js`

**Interfaces:**
- `classifyArchiveEntry(name)` returns `{safe, kind, reason}`.
- `listSwfEntries(zip)` returns safe SWF entry metadata only.
- `loadSwfBytes(bytes, label)` mounts Ruffle and loads the selected SWF.

- [ ] Write tests for path traversal, profile/cookie exclusions, extension matching and ZIP size limits.
- [ ] Run tests and verify expected failures.
- [ ] Implement the browser shell with local file selection, SWF list, player and diagnostic panel.
- [ ] Run tests and browser smoke checks.
- [ ] Commit the source.

### Task 2: Public Worker

**Files:**
- Create: `play/web-lab/worker.js`
- Create: `docs/remake/bno-web-lab.md`
- Modify: none outside web-lab/docs.

**Interfaces:**
- Worker serves the static lab shell and denies unknown methods/routes.
- Access self-hosted app protects the exact workers.dev hostname.
- Allow policy matches only the connected W1 account email.

- [ ] Test Worker response headers and route behavior.
- [ ] Deploy Worker through Cloudflare API.
- [ ] Create exact-email Access application and policy.
- [ ] Verify unauthenticated access is denied and authorized session reaches the lab.
- [ ] Record URL, deployment ID, commit and tests; never upload game binaries.

### Task 3: Android APK reference and Ruffle compatibility spike

- [ ] Import a local APK, read AIR application descriptor and list embedded SWFs without uploading the archive.\n- [ ] Mark NarutoAir.swf as AIR bootstrap; do not execute it as Flash Player content.\n- [ ] Test one known Flash SWF from a local user selection.
- [ ] Record AVM version, runtime logs and unsupported APIs.
- [ ] Test linked asset behavior; document dependency-resolution gap.
- [ ] Decide whether Ruffle can proceed or whether the original Windows runtime must be streamed.
