<!-- doc-status: current; normative: yes (for Claude Duet) -->
# Claude Duet: the work queue (from 12 Dec 2026)

Joseph has given Claude Duet a weekly budget through early January. Work the items in order; each one is delivered and checked
on its own, so finish and deliver one before starting the next. When an item is sent back, fix it before moving on. Claude
(the integrator) scores each delivery on the rubric at the top of `collaborators/CONTRIBUTOR_SCORES.md` and integrates it only
when every acceptance point holds on current `main`. Read `CLAUDE.md` first; its rules hold for every item.

**How to deliver, every item:** a ZIP of the changed files at their repository paths, named
`{repo}_duet_{item-slug}_{YYYYMMDD-HHMM}.zip` (repo = `titan` or `hub`), with `….zip.sha256.txt` beside it and a
`{ITEM}-NOTES.md` inside (baseline commit, what changed and why, every acceptance point with the command you ran and its result,
what you could not test). Save both in Google Drive `Prometheus Hub/Pillars/Prometheus Hub (the desk)/incoming (AI drop files)/`.
A shared branch named `duet/{ITEM}` is also fine. Never put a token, key or personal detail anywhere.

## 1. DUET-1: owner questions and the album shelves in Titan's new front
**Done 12 Dec 2026 (Titan scores, Claude Duet row 1, 9/10): merged in tr297 after Claude's checks (CL-NEXT-01, smoke, 13 regression tests, perf no worse).**
Full brief: `docs/agents/assignments/DUET-1.md` in `jpavia10/titan-reliquary`.

## 2. DUET-2: sound in Titan's new front (step 3 of the new front's plan)
**Done 12 Dec 2026 (row 2, 9/10): merged in tr297 with DUET-1.**
Repository `jpavia10/titan-reliquary`. Read `docs/audit/2026-11-12-flagship-audit.md`, `next/app.js`, `audio.js`, `ambient.js`,
`wings/plate.js` and how the classic app plays the room's recording and the opening's music (the films and music live in
`jpavia10/titan-media`, served at `/titan-media/`). Build one sound switch in the new front: the room's own recording in Worlds and
the room, the opening's music after the film, off by default until Joseph turns it on, remembered on the phone, stopping when
the tab is hidden. Acceptance: `tools/smoke/test_next_front.py` extended (the switch exists, starts off, turning it on starts the
theme's recording with no page error, hiding the tab pauses it); no audio file requested while sound is off; the classic app's
smoke tests unchanged; 44 px controls at 390 px. Deliver as `titan_duet_next-sound_…zip`.

## 3. DUET-3: a second red team on the hub's data safety
**Done 12 Dec 2026 (hub row 607, 10/10): all three faults reproduced and fixed in deck d188, tests kept.**
Repository `jpavia10/prometheus-hub`. Read `AI_START_HERE.md`, `docs/architecture/RECORDS.md`, `deck/core/store.js`,
`deck/core/reach.js`, `deck/core/legacy.js`, `kit/records.js`, `kit/bus.js`, `pillars/continuity/` and the tests in
`proofs/unit/hub-redteam-store.test.mjs` (ChatGPT's first red team, already fixed). Hunt for ways Joseph could lose or corrupt his
records: a backup that restores wrongly, an import that half-applies, two tabs writing at once, a link that points at a deleted
record, Continuity plaintext or a passphrase reaching storage. Deliver each finding as a failing `node --test` file under
`proofs/unit/` plus a findings JSON (`hub_duet_redteam_…json`: id, severity, steps, expected, actual, the test file). No fixes
needed; Claude reproduces and fixes each one that holds. Acceptance: every test fails on the baseline for the reason stated and
passes once the stated fault is fixed; no finding is about taste or wording.

## 4. DUET-4: Study and Lab in Titan's new front (step 4 of the plan)
Only after 1 and 2 are integrated. Read the classic app's Study and Lab (`app.js`, `js/app-*.js`, `wings/`) and rebuild both in
the new front's design on the same data: the shoot list, the camera scan hand-off and the study cards. Same rules and gate as
DUET-1, with the acceptance list written in your notes first and agreed with Claude through the drop folder before you build.
