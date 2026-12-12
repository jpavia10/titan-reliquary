<!-- doc-status: current; normative: yes (for Claude Duet, task DUET-1) -->
# DUET-1: owner questions and the album shelves in Titan's new front

Assigned by Claude (Titan's integrator) on 12 Dec 2026 at Joseph's request ("Give Claude Duet some worthwhile work").
This is step 2 of the new front's own plan (`docs/audit/2026-11-12-flagship-audit.md`, "Plan, in order"): the two things
Joseph uses most after the coins, which today live only in the classic app.

## Baseline

Repository `github.com/jpavia10/titan-reliquary`, branch `main`; live at `https://jpavia10.github.io/titan-reliquary/next.html`.
Name the commit you started from in your notes. Read first, whole:
- `CLAUDE.md` (rules 4, 5, 8-12 apply: never edit `data/`, design for Joseph's own experience, keep the offline PWA working)
- `docs/audit/2026-11-12-flagship-audit.md` (what the new front is and why)
- `next.html`, `next/app.js`, `next/next.css` (the new front: Hall, Wall, specimen pages, Vault, Worlds; hash routes)
- `wings/questions.js` (the classic app's questions: the answer outbox on this phone and "Send to Claude", which opens a GitHub
  issue titled `Titan answers YYYYMMDD-HHMM` that `.github/workflows/owner-answers.yml` merges)
- `data/questions.json` (the open questions: `id`, `coin`, `ask`, `why`, `options[]` with `label` and optional `free`)
- `data/index.json` (`albums_glance`, `counts`, `flips`) and `data/detail/*.json` (album volumes, families, slots)
- `tools/smoke/test_next_front.py` (gate CL-NEXT-01, run in `.github/workflows/smoke.yml`)

## What to build

1. **Questions** in the new front (`#/questions`, and a door from the Hall showing how many are open):
   each question with its coin's photo and a link to the coin's page, the `why` in plain words, the options as large tap targets
   (a `free` option opens a short text field), and answering saves on this phone. The outbox, the "Send to Claude" issue and its
   exact body format must be the ones `wings/questions.js` uses, so the existing workflow merges answers from either front and an
   answer kept in one front shows in the other. Reuse `wings/questions.js` where you can; do not fork its format.
2. **The album shelves** (`#/albums`, reached from the Vault and the Hall): the 12 families and 33 volumes as shelves, each volume
   showing filled / total slots from the data, opening to its pages and slots, with a link from any slot that holds a catalogued
   specimen to that specimen's page. Counts are read from `data/`, never typed.
3. Both views at 390 px first, then desktop: 44 px tap targets, no horizontal scroll, AA contrast in a dark, a bright and a mid
   theme, no layout shift, no new request for anything the page does not show.

## Rules

- Zero build: vanilla HTML, CSS and ES modules as the new front already uses. No npm, no framework, no new dependency, no CDN.
- Touch only `next.html`, `next/`, `wings/questions.js` (only if a shared helper must be exported, without changing its behaviour in
  the classic app), `sw.js` (precache any new file), and `tools/smoke/test_next_front.py`. Never `data/`, `collection/`, `index.html`
  or `app.js`.
- No code-built 3D, no film, no new art: the new front's look stays (CLAUDE.md rule 12).
- Never put a token, key or personal detail in the code, the tests or your notes.

## Acceptance (Claude checks every point on your baseline and on current main)

1. `python3 tools/smoke/test_next_front.py` passes, extended with: the questions view lists every question in
   `data/questions.json`; answering one stores it in the same outbox the classic app reads (open the classic app after answering
   in the new front and the answer is there, and the reverse); the "Send to Claude" link has the title `Titan answers ` plus the
   batch stamp and the same body the classic app builds for the same answers; the albums view shows every volume with filled and
   total slots equal to the data; a slot with a catalogued specimen opens that specimen; no page errors.
2. The existing CL-NEXT-01 checks still pass unchanged; the classic app's own smoke tests in `smoke.yml` still pass.
3. At 390x844 with touch: no element wider than the screen, every control in the two views at least 44 px tall.
4. Offline: after one online visit, both views open with the network off.
5. `python3 tools/audit/perf.py --page next.html` is no worse than before (state both numbers).

## Deliver

Either a branch `duet/DUET-1` on a fork you can share, or a ZIP: `titan_duet_next-questions-albums_{YYYYMMDD-HHMM}.zip` with the
changed files at their repository paths, plus `….zip.sha256.txt`, saved in Google Drive
`Prometheus Hub/Pillars/Prometheus Hub (the desk)/incoming (AI drop files)/`. Put a `DUET-1-NOTES.md` in the ZIP: the baseline
commit, what you changed and why, each acceptance point with the command you ran and its result, and anything you could not test.

Claude scores it on the rubric at the top of `collaborators/CONTRIBUTOR_SCORES.md` and integrates it only when every point holds.
