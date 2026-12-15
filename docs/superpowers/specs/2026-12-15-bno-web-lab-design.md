# BNO Web Lab — Design

## Intent
Create a public browser-accessible lab shell to inspect authorized Better Naruto Online SWF assets and the Android APK as a local reference, then determine whether selected Flash SWFs run under Ruffle. The shell is public, but every APK/ZIP/SWF remains local in the browser; no game binary is hosted.

## Goals
- Serve a small browser UI from Cloudflare Workers.
- Load a user-selected SWF locally without uploading it.
- Load a user-selected resource ZIP locally and list candidate SWFs by path; allow selecting a SWF for playback.
- Use Ruffle WebAssembly as the initial AVM1/AVM2 compatibility experiment.
- Clearly report runtime errors and unsupported features.
- Keep session data, cookies, local storage, passwords, tokens and the supplied Pepper Flash DLL out of uploads and logs.
- Do not require Cloudflare Access/Zero Trust or R2; deploy only the public local-file shell on workers.dev.
- Keep all game assets private and local to the browser in this first milestone.

## Non-goals
- Do not re-host the official game server, bypass authentication, reproduce credentials, or modify gameplay.
- Do not execute pepflashplayer32.dll in a browser or Cloudflare Worker.
- Do not upload Roaming.zip, BetterNarutoOnline.zip, cache databases, cookies, account data or game binaries to GitHub/Cloudflare.
- Do not claim full-game compatibility based on an isolated SWF test.

## Approaches
1. Ruffle in a browser with local file/ZIP import (chosen): lowest risk and fastest compatibility spike; no binary asset upload, no R2 requirement, and no session transfer.
2. Windows client streamed from a remote machine: best fidelity for the original CEF/Pepper Flash but needs a continuously running Windows host and streaming infrastructure.
3. Full HTML5 port: highest control, but effectively a client rewrite.

## Architecture
A Cloudflare Worker serves the lab shell. The page loads Ruffle WebAssembly and a ZIP reader from pinned public package URLs. The user chooses a SWF or resource ZIP via the browser File Picker; the page reads the chosen file locally, lists SWF entries, and passes the selected SWF bytes to Ruffle. No file bytes are sent to the Worker. Access protects the hosted hostname. The UI explicitly warns that linked SWF dependencies may not resolve from a ZIP until a virtual resource resolver or private R2 asset store is implemented.

## Security
- No credentials, cookies, storage state, or game profile databases are read.
- No file upload endpoints, remote proxying, or server-side ZIP extraction.
- No arbitrary remote URLs entered by SWFs; test with Ruffle networking disabled where supported.
- Content Security Policy limits script origins to the page and explicitly selected Ruffle/ZIP CDNs; no inline eval.
- The workers.dev page is public, but has no file-upload endpoint; local user-selected bytes never leave the tab.
- All selected files remain in the browser tab; clearing the page drops references.

## Acceptance
- Hosted page is public on workers.dev; no Access, R2 or paid add-on is required.
- Page loads with no console-breaking error.
- Direct SWF selection reaches Ruffle player and surfaces load errors.
- ZIP/APK selection enumerates safe SWF entries without uploading the archive; AIR bootstrap metadata is displayed.
- Sensitive archive names such as Cookies, Local Storage, IndexedDB, Login Data, and profile databases are excluded from selectable resources.
- GitHub contains only source and documentation, never game binaries or DLLs.
- Tests validate archive path filtering, extension detection and no-network-upload behavior.
