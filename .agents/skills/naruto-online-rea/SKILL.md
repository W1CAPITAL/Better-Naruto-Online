---
name: naruto-online-rea-investigation
description: Use REA with Better Naruto Online for Stage 1 discovery of the Windows CEF client, browser UI, JavaScript bundle, runtime navigation, local assets, and native artifacts. Do not start Stage 2 or Stage 3 unless the user explicitly says ETAPA 2 or ETAPA 3.
---

# Better Naruto Online — REA workflow

Use this skill together with REA's `reverse-engineer-anything` skill.

## Hard phase boundary

- Current scope is **Etapa 1 only**: working local tools, client-side discovery, analysis, experiments and demonstrations.
- Do not begin protection/hardening work until the user explicitly writes `ETAPA 2`.
- Do not begin private-server work until the user explicitly writes `ETAPA 3`.
- Do not reinterpret a request about discovery or testing as permission to skip a phase.

## Target routing

1. Start with the Windows Naruto Online client already launched by Better Naruto Online.
2. Use o endpoint CDP de loopback na porta exibida pelo launcher (ele escolhe uma porta livre entre 9222 e 9232; 9222 é apenas o padrão deste guia).
3. Call `list_browser_targets`; never guess a target ID.
4. Use `inspect_web_page` for passive DOM, accessibility, scripts, resources, network metadata, console metadata and worker inventory.
5. Use `analyze_web_bundle` for static JavaScript chunk, route and endpoint candidates.
6. Use `observe_web_session` while the user performs navigation. Wait for the explicit armed/progress event before asking the user to act.
7. Keep REA Evidence and Better PC Scraper capture as separate sources; correlate only with matching URLs, hashes, timestamps and known build tags.

## Avoid disrupting the live game

- Prefer passive `inspect_web_page` and user-driven `observe_web_session`.
- Do not use `capture_browser_scenario` connect mode on the user's main session without warning: it navigates to `start_url` and may clear the current page state.
- If automated click/type scenarios are required, use a separate test session and harmless navigation actions.
- Never read cookies, storage values, credentials or account tokens. Do not retain raw form values.
- Do not execute purchase, recharge, currency, coupon, gift-code or account-state writes during discovery.

## Flash boundary

REA's supported-target catalogue does not advertise a dedicated SWF/ABC decompiler. CDP inspection of the CEF host does not establish full Flash visibility.

For Flash content, use the Better PC Scraper's SWF/cache pipeline and JPEXS/FFDec. Record SWF header type, declared length, SHA-256, ABC/class/method inventory, source build tag and extraction confidence. Never claim that a missing SWF from CDP proves it was not loaded by Flash.

## Native boundary

When the original Windows game EXE or DLLs are available locally, inventory them with REA. Use a configured Ghidra/Hopper/IDA/Kuna provider only for a specific native question. Do not substitute the Better Naruto Online launcher binary for the original game client.

## Evidence rules

- Preserve original Evidence files and hashes.
- Keep observations local until scripts, query strings, console text and URLs have been reviewed for secrets.
- State coverage, truncation, unsupported targets and unknowns.
- A static route/endpoint candidate does not prove runtime reachability.
- A runtime scriptParsed event proves script presence, not feature execution or call causality.
- A partial capture cannot prove that an unseen feature does not exist.

## Deliverable for each session

Produce:
1. target inventory and selected target identity;
2. page DOM/accessibility and script/resource inventory;
3. JavaScript bundle graph, route and endpoint candidates;
4. user-driven navigation timeline;
5. correlation with PC Scraper HTTP/loader/cache events;
6. SWF/CFG/XML assets discovered separately;
7. evidence hashes, client build and explicit unknowns.
