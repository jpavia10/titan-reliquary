<!-- doc-status: current; normative: no -->
# Titan against the Prometheus Hub standards (audit, 4 Dec 2026)

Owner, 2026-12-04: Titan becomes the main app (`jpavia10/titan-reliquary`) and is brought to the hub's standards; "audit first".
Standards used: the hub's `docs/CHARTER.md` (sections 7 to 10: architecture, design system, performance, reliability, privacy,
accessibility), its `CLAUDE.md` (Galaxy S24 Ultra 384 x 832 first, offline PWA, proofs after every deploy) and what Gemini's
expedition (3 Dec) made the bar for every pillar (shared backup, live summary to the hub, offline-cache and integrity gates).
Measured on `main` (52d954d3) in a phone-size Chromium (384 x 832, touch) and in the repository. Gemini's expedition scored
Titan 7.1/10 from a partial scan (3.5k lines); this audit reads the whole app (app.js 7.2k lines, 26 wings 19k, styles 11.6k).

## Already at or above the hub's bar
- **Checks:** smoke, integrity, the world gate, live checks after each deploy (`verify-live.yml`), a monthly restore drill and a
  daily site backup; 57 pipeline tests and the parity check pass. Most hub pillars have less.
- **Data:** one master (`collection/`), a pipeline that refuses bad change files, provenance on every fact.
- **Phone layout:** no sideways scroll at 384 px on either front; no script errors, no missing files.
- **Motion and focus:** reduced motion is honoured (23 places), focus styles exist.
- **Offline:** its own service worker with a versioned app-shell cache.

## Gaps
| # | Standard | What Titan does now | Size of fix |
|---|---|---|---|
| 1 | Part of the system (charter 4, 6) | No way back to Prometheus from Titan; the hub's Titan card reads a snapshot (`data/titan-bridge.json`) that changes only when Titan publishes | small |
| 2 | No silent data loss (charter 10) | The hub's device backup skips Titan (`excludedExternal`), so Titan's 10 on-device settings (theme, lab bench, filters, sound) are in no backup. The collection itself is safe (GitHub, Drive, daily zip) | small |
| 3 | Light first load (charter 10) | A cold first open moves 16.7 MB on the old front and 12.3 MB on the new one; 11.6 MB of it is the opening film | small to medium |
| 4 | Repository and site size | 797 MB checked out (audio 420 MB, art 283 MB, photos 33 MB). GitHub Pages stops publishing a site over 1 GB, and every new session clones all of it | medium |
| 5 | One front | Two fronts: the old `index.html` (app.js 7.2k lines, styles 11.6k) and the new `next.html` (12 Nov: Hall, Wall, specimen pages, Vault, Worlds; not yet questions, Study, Lab, Scene Studio, sound). Plan: `docs/audit/2026-11-12-flagship-audit.md` | large |
| 6 | Cohesion (charter 8) | Its own look throughout; no shared header, type scale or contrast tokens with the hub. The worlds stay Titan's own; only the frame and the way home would be shared | medium |
| 7 | Touch targets (S24 first) | 5 controls on the first screen of the old front are smaller than 32 px | small |
| 8 | Explicit errors (charter 10) | 23 empty `catch {}` blocks in app.js and the wings | small |

## Progress
- 2026-12-04: step 1 (the address) done: `jpavia10/titan-reliquary`, the old address forwards.
- 2026-12-05: step 2 done (tr284): a Prometheus button in both fronts; the hub's Titan card reads `data/titan-bridge.json` directly; the device backup carries Titan's settings and unsent answers.
- 2026-12-05: step 3 closed by the owner ("1": keep the opening film as it is, a random film every open).
- 2026-12-05: step 4 done (tr285): films, music and score (655 MB, 199 files) moved to `jpavia10/titan-media`; this site is about 140 MB.

## Plan (each step small, checked in a phone-size browser and by the live checks before the next)
1. **The address** (in progress): `titan-reliquary` is the main repo, the old address forwards (prepared on `claude/titan-reliquary-7nkug7` and the hub's `claude/titan-main-address`).
2. **Into the system:** a "Prometheus" link in Titan's header; Titan publishes its live summary (specimens, metals, value, open questions) for the hub's card (`prometheus.bridge.titan`, the expedition's contract, rewritten for this app); Titan's settings join the device backup.
3. **Lighter first open:** the opening film plays from a still first and streams only when it starts; nothing large before the first paint.
4. **Weight:** audio and large art move out of the site repo (a `titan-media` repo or Releases, like the photo shards), so the site stays far under 1 GB and clones in seconds.
5. **One front:** finish the new front (questions, Study, Lab, Scene Studio, sound) after the owner's taste pass on his phone, then swap (new front becomes `index.html`, the old one `classic.html`).
6. **Clean-up:** the 5 small controls and the 23 silent catches. **Done 2026-12-06 (tr288):** the 23 empty catches in app.js and the wings (and 2 in `js/app-ui.js`) either report to `window.titanQuiet(where, e)` (a 60-entry ring read with `titanErrors()` in the console, defined first thing in `index.html` and `next.html`) or say in a comment why nothing is lost (storage blocked, pointer already gone, fetch already done, audio resume waits for a tap). The small controls: a phone-size check (384 x 832, `?nosplash`) finds no control on the first screen under 32 px on either front now (the smallest is the Exhibitions pill at 36 px, below the fold), so nothing was changed for them. The other 45 empty catches are in the opening film (`splash.js`), `ambient.js` and the sound engine and are left for the one-front step.
