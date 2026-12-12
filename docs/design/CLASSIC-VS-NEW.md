<!-- doc-status: current; normative: no -->
# Titan: the classic app against the new front (12 Dec 2026)

Joseph, 12 Dec: "I did like the new design better... keep the classic as an option... not permanently, but to compare and contrast."
Both stay live side by side. Classic: `https://jpavia10.github.io/titan-reliquary/` (index.html). New front: `https://jpavia10.github.io/titan-reliquary/next.html`.
The new front links to the classic from the Hall ("The classic app"); the classic does not yet link back (item 1 under "Before classic can go").

Read from the code at titan-reliquary main 1aff6c7 (classic: index.html, app.js 7,237 lines, wings/*; new: next.html, next/app.js 339 lines, next/sound.js).
Nothing here changes either app. Classic is retired only on Joseph's word, and only once ChatGPT (HUB-GPT-20) agrees every "must move" row has moved.

## What both have
| Feature | Classic | New front |
|---|---|---|
| Hall with the collection's total, metal ounces and metal share | Grand Hall | Hall (hero) |
| Every coin, searchable and filterable | Vault list + command palette | The Wall (search, chips, sorts) |
| A coin's full record (story, facts, references, notes), prev / next | Dossier drawer | Coin page |
| Turn a coin over | Exhibit flip, dossier flip | "Turn it over" |
| Metal: silver and gold ounces, value at recorded spot, bullion lots | Vault totals, melt bar | Vault (ingots, lots) |
| Album shelves, filled / total, volumes | Album inspector | Albums, volume pages |
| Want list (album holes) | Want-list modal | Wants (read) |
| Questions to answer, and sending them | Questions wing (outbox, file, copy for chat, GitHub) | Questions (same outbox; GitHub send) |
| Worlds / themes and a 3D room | Atmosphere sheet (55 rooms), room shell | Worlds grid (same rooms), "Step into the room" |
| Sound | Scene engine, soundscape, recorded music, UI sounds | One sound switch over the same engine (off by default) |
| Works offline after one visit | Service worker | Same service worker |
| Opening film | Motion splash | Opening (film, then plate) |

## What only the classic has
**Must move before classic can go** (Joseph uses these, or they protect the collection):
1. A link to the new front from the classic, so the two can be compared both ways.
2. Study wing: inventory mode (mark each album slot have / missing / not in album / key date), export and import of those marks, the computed "years missing".
3. Conservation Lab: the on-device photo workspace (quality checks, side pairing) feeding Phase 2 intake.
4. Scan a coin: camera capture with sharpness, size and glare checks and pipeline file naming.
5. Health and the truthful Refresh: which build and data are running, offline copy, collection counts.
6. Questions extras: copy for chat, save answers file, "where coins came from".
7. Want list: copy and print.
8. Dossier print.

**Worth moving, as design** (the immersive part he liked; the new front should earn these, not copy them):
9. Gigapixel deep zoom with raking-light slider, reticle, scale and coordinates.
10. 3D museum room per coin: lighting and format switches, edge / front views, AR, USDZ download, QR to a phone.
11. Exhibit loupe and reticle on the hero coin.
12. Gallery with a photo lightbox.
13. Exhibitions and collection intelligence (data/intelligence.json).
14. Scene Studio: choose lighting, ambient sound and music per room; rain button.
15. Graphics quality tiers (auto / low ... max), photo relief and cut-out coin sprites.

**Probably frivolous** (listed because he asked for everything; keep or drop is his call):
16. Precious-metals "trading desk": price chart with timeframes and series, ticker tape and market marquee.
17. Spot simulator: gold and silver sliders and premium, with the effect on the grand total.
18. Keyboard shortcuts sheet; auto-refresh toggle; ledger chip and live-status line; toast messages.
19. Crest art for each of the 55 rooms in the atmosphere sheet (the new front shows card art instead).

## What only the new front has
- A phone-first layout with one wing per screen and a wing nav (Hall, Wall, Albums, Vault, Questions).
- A view-transition from the wall tile into the coin page.
- Sound off until he turns it on, one switch, kept separate from the classic's mute.

## Recommendation (Claude, product architect)
Keep the new front as the one Joseph opens and the classic as the comparison, which is how he described it. Next work, in this order:
items 1 (link back), 2 (Study's inventory marks) and 5 (Health) move first, because they are small and protect his data; then 9 and 10
(deep zoom and the 3D coin room) as the new front's showpiece, designed fresh and judged with screenshots. Items 16 to 19 wait for his word.
Titan stays minimal attention while the Hub city is redesigned (Joseph, 12 Dec).
