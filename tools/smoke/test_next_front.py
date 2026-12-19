#!/usr/bin/env python3
"""Regression test CL-NEXT-01 (2026-11-12): the new front (next.html), phone and desktop.

The new front is a second page on the same published data and the same photograph engine. In a real browser:
  1. the Hall shows the ledger's own total and two shelves of coins; no page errors; nothing wider than the screen
  2. the Wall shows every specimen in data/index.json; a search narrows it; an empty search result offers a way back
  3. a specimen page shows the coin and its facts from data/detail/{ISO}.json
  4. the Vault shows the ledger's silver and gold ounces
  5. Worlds lists every theme the photograph engine has; picking one changes the backdrop (one canvas); the room opens and closes
  6. the opening runs in order (film layer first, then the theme's title on its photograph) and ends with the collection visible
  DUET-1 (2026-12-12), owner questions (#/questions) and the album shelves (#/albums):
  7. the Hall's door counts the open questions; the questions view lists every question in data/questions.json, each with its coin
  8. an answer saved in the new front is in the classic app's outbox and the reverse; "Send to Claude" builds the classic app's own issue
  9. the albums view shows every volume with filled / total slots equal to data/wants.json; a volume's holes match its data; a hole that
     names a catalogued coin opens that coin (synthetic data: no hole names one yet)
 10. both views at 390x844 with touch: nothing wider than the screen, every control at least 44 px tall, no layout shift, AA contrast over a
     white room photograph (the worst case for any theme) in a dark, a bright and a mid theme, no request for anything the view does not show
 11. offline: after one online visit (service worker + the app's own "save the data" step, run when the worker first takes the page),
     a reload with the network off opens the Hall, and both views open
 DUET-2 (one sound switch):
 12. the switch is in the top bar, at least 44 px, and starts off; its code loads after the page is up; nothing for sound is requested
     while it is off, even after picking a room; it never changes the classic app's own mute
 13. turning it on plays the theme's recordings with no page error and keeps the choice; hiding the tab pauses it, showing it plays again;
     another room changes it; it carries on in the room; turning it off stops it
 14. a new visit remembers it is on and fetches nothing for sound before the first tap; the opening film is muted and the theme's music
     starts after it
 DUET-4 (album checks, the shoot list, Scan a coin), synthetic marks and synthetic photos:
 15. the Hall has doors to the shoot list and the camera; a mark made on a volume page is in the classic Study's own record, under the slot
     key the classic Study uses (plain, -P grid, year-only), changes "Still open" and "Years missing", and Undo puts it back; the shelves'
     counts stay the data's; a record this page can't read is never written over
 16. export from the new front imports in the classic app on another phone, and the classic app's export imports here; a wrong file is
     turned down before anything is asked, and Cancel leaves the checks alone; a classic Study tab opened earlier keeps the new marks;
     classic Study never writes its copy over a saved record it can't read (damaged or a newer version), whether it was so when the
     page opened or became so after, and a record removed elsewhere is not brought back by an open classic tab; a read that throws
     never leads to a write (the saved bytes stay exactly as they were) and the page says so, the next change after storage recovers
     is saved on top of what was saved meanwhile, an empty record counts as damaged while a truly absent one starts afresh, and a
     change whose save failed is saved later or, if the checks changed elsewhere first, kept for download as an importable file
 17. the shoot list shows data/reshoot.json in its order, every row opening its coin and the camera for that side; the other sides come 20
     at a time; the full Lab is one tap away (since DUET-4b, the photo workspace here)
 18. Scan a coin gives the same photo checks and the same file name as the classic Scan page for the same photo and coin (_v2 included);
     Share hands over the original photo under that name, Ask an AI shares it with classic's reading prompt, Save downloads it; nothing is
     sent anywhere by the page
 19. phone and desktop: nothing wider than the screen, controls at least 44 px (phone), no layout shift on load, AA contrast in a dark, a
     bright and a mid theme with marks showing; the shoot list and the camera open offline after one visit (point 11)
 DUET-4b (the photo workspace, #/workspace), synthetic scans:
 20. the shoot list opens the workspace in the new front with every section of the classic Lab; scans named after a coin pair themselves
     front and back; the checks are the classic Lab's for the same scans; the inspector opens; the manifest downloads; the ZIP is offered;
     the classic Lab opens the same session; "Open dossier" opens the coin here; nothing is sent anywhere with the scans
 21. phone and desktop: nothing wider than the screen (a strip that scrolls sideways counts as inside it), controls at least 44 px (a
     box inside a 44 px label counts as the label), AA contrast in three themes; the workspace opens offline after one visit (point 11)
  python3 tools/smoke/test_next_front.py      Exit code 0 = all pass.
"""
import functools, http.server, json, os, socket, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke import ROOT
from playwright.sync_api import sync_playwright

GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--autoplay-policy=no-user-gesture-required"]
fails = []
def check(ok, what):
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok: fails.append(what)

def main():
    idx = json.load(open(os.path.join(ROOT, "data", "index.json"), encoding="utf-8")); n = len(idx["flips"]); grand = idx["board"]["grand"]
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class S(http.server.ThreadingHTTPServer):
        def handle_error(self, *a): pass
    httpd = S(("127.0.0.1", port), functools.partial(H, directory=ROOT)); threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}/next.html"
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=GL)
        for name, vp in (("phone", {"width": 390, "height": 844}), ("desktop", {"width": 1440, "height": 900})):
            print(name); ctx = b.new_context(viewport=vp); pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000); pg.wait_for_timeout(1500)
            total = pg.evaluate("document.querySelector('.grand').getAttribute('aria-label')")
            check(total == "$" + format(grand, ",.2f"), f"Hall total is the ledger's ({total})")
            check(pg.evaluate("document.querySelectorAll('.shelf .tile').length") >= 10, "Hall shelves hold coins")
            check(pg.evaluate("document.documentElement.scrollWidth") <= vp["width"], "nothing wider than the screen")
            pg.goto(base + "?nosplash#/wall"); pg.wait_for_selector(".wall-body .tile"); tiles = pg.evaluate("document.querySelectorAll('.wall-body .tile').length")
            check(tiles == n, f"the Wall shows all {n} specimens ({tiles})")
            pg.fill(".search input", "switzerland"); pg.wait_for_timeout(400); few = pg.evaluate("document.querySelectorAll('.wall-body .tile').length")
            check(0 < few < n, f"search narrows the Wall ({few})")
            pg.fill(".search input", "zzzz no such coin"); pg.wait_for_timeout(400); check(pg.evaluate("!!document.querySelector('.wall-body .empty .btn')"), "an empty search offers a way back")
            first = idx["flips"][0]; pg.goto(base + f"?nosplash#/coin/{first['scan']}"); pg.wait_for_selector(".facts dt", timeout=10000)
            check(pg.evaluate("document.querySelectorAll('.facts dt').length") >= 3 and pg.evaluate("!!document.querySelector('.face img, .face .blank')"), f"specimen {first['scan']} shows the coin and its facts")
            pg.goto(base + "?nosplash#/vault"); pg.wait_for_selector(".ingot"); txt = pg.evaluate("document.querySelector('.metal-two').textContent")
            check(format(idx["metals"]["oz"]["ag"], ",.2f") in txt, "the Vault shows the ledger's silver ounces")
            pg.goto(base + "?nosplash#/worlds"); pg.wait_for_selector(".world", timeout=15000); worlds = pg.evaluate("document.querySelectorAll('.world').length")
            check(worlds == pg.evaluate("TitanPlate.list.length") and worlds >= 50, f"Worlds lists every room ({worlds})")
            before = pg.evaluate("document.documentElement.dataset.atmo"); pg.click(".world:nth-child(3)")
            # wait for the plate to switch rather than a fixed 1.5 s (CI's phone pass once missed it, tr306 19 Dec)
            try: pg.wait_for_function("(b) => { const d = TitanPlate.debug(), a = document.documentElement.dataset.atmo; return a !== b && d.canvases === 1 && d.id === a; }", arg=before, timeout=10000)
            except Exception: pg.wait_for_timeout(500)
            dbg = pg.evaluate("TitanPlate.debug()")
            check(dbg["canvases"] == 1 and dbg["id"] == pg.evaluate("document.documentElement.dataset.atmo"), f"picking a room changes the backdrop, one canvas ({dbg['id']})")
            pg.click(".page-head .btn"); pg.wait_for_timeout(700); check(pg.evaluate("TitanPlate.debug().mode") == "room" and pg.evaluate("document.body.classList.contains('in-room')"), "the room opens")
            pg.keyboard.press("Escape"); pg.wait_for_timeout(400); check(pg.evaluate("TitanPlate.debug().mode") == "backdrop" and not pg.evaluate("document.body.classList.contains('in-room')"), "Escape leaves the room")
            check(not errs, "no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
        duet1(b, base, idx)
        duet2(b, base)
        duet4(b, base, idx)
        duet4b(b, base, idx)
        print("opening"); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(base + "#/", wait_until="load"); pg.wait_for_timeout(900)
        check(pg.evaluate("!!document.querySelector('.opening video') && !document.documentElement.classList.contains('ready')"), "the film layer comes first, the collection waits")
        pg.mouse.click(190, 400); pg.wait_for_timeout(3600)
        check(pg.evaluate("!!document.querySelector('.opening .open-title')"), "then the theme's opening with its title")
        pg.wait_for_timeout(6500); check(pg.evaluate("document.documentElement.classList.contains('ready') && !document.querySelector('.opening')"), "then the collection")
        check(not errs, "no page errors in the opening"); ctx.close(); b.close()
    print("CL-NEXT-01:", "PASS" if not fails else f"FAIL ({len(fails)})"); return 1 if fails else 0

# ---------------------------------------------------------------- DUET-1: questions and album shelves ----------------------------------------------------------------
CONTRAST = r"""(() => {
  const parse = (c) => { const m = String(c).match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[\s,\/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
  const over = (t, b) => { const a = t[3]; return [t[0] * a + b[0] * (1 - a), t[1] * a + b[1] * (1 - a), t[2] * a + b[2] * (1 - a), 1]; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const base = over([9, 7, 4, .46], [255, 255, 255, 1]);   // a pure white photograph under the night layer at its lightest (next.css body::before)
  const out = [];
  for (const el of document.querySelectorAll("#stage .view *")) {
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); if (!r.width || !r.height || cs.visibility === "hidden") continue;
    let bgs = [base]; const chain = []; for (let e = el; e && e !== document.body; e = e.parentElement) chain.unshift(e);
    for (const e of chain) { const s = getComputedStyle(e); const bc = parse(s.backgroundColor); const gs = s.backgroundImage !== "none" ? (s.backgroundImage.match(/rgba?\([^)]+\)/g) || []).map(parse) : [];
      bgs = bgs.map((b) => (bc && bc[3] ? over(bc, b) : b)); if (gs.length) bgs = bgs.flatMap((b) => gs.map((g) => over(g, b))); }
    const fg = parse(cs.color); const worst = Math.min(...bgs.map((b) => ratio(over(fg, b), b)));
    const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700; const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5;
    if (worst < need) out.push(`${el.tagName.toLowerCase()}.${el.className} "${el.textContent.trim().slice(0, 24)}" ${worst.toFixed(2)} < ${need}`);
  }
  return out;
})()"""
TAPS = r"""(() => [...document.querySelectorAll("#stage .view a, #stage .view button, #stage .view input, #stage .view select, #nav a, #top a")]
  .filter((e) => { const r = e.getBoundingClientRect(); return r.width && r.height < 43.5; }).map((e) => `${e.tagName.toLowerCase()}.${e.className} "${(e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 24)}" ${Math.round(e.getBoundingClientRect().height)}px`))()"""
WIDE = r"""(() => [...document.querySelectorAll("#stage .view *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1); })
  .map((e) => `${e.tagName.toLowerCase()}.${e.className}`).slice(0, 5))()"""
CLS = "window.__cls = 0; new PerformanceObserver((l) => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: 'layout-shift', buffered: false });"
NOT_SHOWN = {"questions": ("data/detail/", "data/wants.json", "data/search.json", "/audio/", "titan-media", ".mp4"),
             "albums": ("data/detail/", "data/questions.json", "wings/questions.js", "data/search.json", "/audio/", "titan-media", ".mp4")}

def issue_parts(url):
    import urllib.parse
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query); title, body = q["title"][0], q["body"][0]
    head, js = body.split("```json\n", 1); j = json.loads(js.split("\n```", 1)[0]); made = j.pop("made")
    return title, head, j, made

WARMED = "caches.keys().then((ks) => Promise.all(ks.map((k) => caches.open(k).then((c) => c.keys())))).then((ls) => ls.flat().some((r) => r.url.includes('/data/.warm-')))"

def duet1(b, base, idx):
    root = base.rsplit("/", 1)[0] + "/"
    qs = json.load(open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8"))["questions"]
    W = json.load(open(os.path.join(ROOT, "data", "wants.json"), encoding="utf-8"))["volumes"]
    scans = {f["scan"] for f in idx["flips"]}
    free_q = next(q for q in qs if any(o.get("free") for o in q["options"])); plain_q = next(q for q in qs if q is not free_q and len(q["options"]) > 1)
    third_q = next(q for q in qs if q not in (free_q, plain_q))
    for name, vp, touch in (("phone", {"width": 390, "height": 844}, True), ("desktop", {"width": 1440, "height": 900}, False)):
        print(f"DUET-1 {name}"); ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch); pg = ctx.new_page(); errs, reqs = [], []
        pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("request", lambda r: reqs.append(r.url)); pg.add_init_script(CLS)
        pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000)
        try: pg.wait_for_function("/open|None open/.test((document.querySelector('.door .one') || {}).textContent || '')", timeout=15000)
        except Exception: pass
        door = pg.evaluate("(document.querySelector('.door .one') || {}).textContent || ''")
        check(door.startswith(f"{len(qs)} open"), f"the Hall's door counts the open questions ({door})")
        check(pg.evaluate("!!document.querySelector('.door[href=\"#/albums\"]') && !!document.querySelector('.door[href=\"#/questions\"]')"), "the Hall has doors to the questions and the albums")
        # ---- questions
        reqs.clear(); pg.evaluate("location.hash = '#/questions'"); pg.wait_for_selector(".q", timeout=15000); pg.wait_for_timeout(1200)
        ids = pg.evaluate("[...document.querySelectorAll('.q')].map((e) => e.dataset.q)")
        check(ids == [q["id"] for q in qs], f"the questions view lists every question in data/questions.json ({len(ids)} of {len(qs)})")
        want = [q["id"] for q in qs if q.get("coin") in scans]
        linked = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.q')].map((e) => [e.dataset.q, (e.querySelector('.q-coin') || {}).getAttribute ? e.querySelector('.q-coin').getAttribute('href') : null]))")
        check(all(linked.get(q["id"]) == f"#/coin/{q['coin']}" for q in qs if q.get("coin") in scans), f"each question shows its coin and links to its page ({len(want)} coins)")
        bad = [r for r in reqs if any(x in r for x in NOT_SHOWN["questions"])]; check(not bad, "the questions view asks for nothing it does not show" + (f": {bad[:3]}" if bad else ""))
        if touch:
            check(not pg.evaluate(WIDE) and pg.evaluate("document.documentElement.scrollWidth") <= vp["width"], f"questions: nothing wider than the screen {pg.evaluate(WIDE)}")
            taps = pg.evaluate(TAPS); check(not taps, "questions: every control at least 44 px tall" + (f": {taps[:4]}" if taps else ""))
        pg.evaluate("window.__cls = 0")
        pg.click(f".q[data-q='{plain_q['id']}'] .q-opt >> nth=1"); pg.click(f".q[data-q='{free_q['id']}'] .q-opt:has-text('{next(o for o in free_q['options'] if o.get('free'))['label']}')")
        pg.fill(f".q[data-q='{free_q['id']}'] .q-free input", "14, counted twice"); pg.wait_for_timeout(300)
        cls = pg.evaluate("window.__cls"); check(cls < 0.01, f"questions: answering shifts nothing ({cls:.4f})")
        out = pg.evaluate("JSON.parse(localStorage.getItem('titan.answers') || '[]')"); by = {a.get("q"): a for a in out}
        check(by.get(plain_q["id"], {}).get("choice") == plain_q["options"][1]["label"] and by.get(free_q["id"], {}).get("text") == "14, counted twice",
              "answers are saved in the classic app's outbox (titan.answers), with the free text")
        check(pg.evaluate(f"document.querySelector(\".q[data-q='{plain_q['id']}'] .q-opt[aria-pressed=true]\") !== null"), "the chosen answer shows as chosen")
        # ---- the classic app reads them, and an answer kept there shows here
        cl = ctx.new_page(); cl.on("pageerror", lambda e: errs.append("classic: " + str(e)[:200])); cl.goto(root + "?nosplash#questions"); cl.wait_for_selector(".qv-q", timeout=30000); cl.wait_for_timeout(600)
        check(cl.evaluate(f"document.querySelector('.qv-opt[data-q=\"{plain_q['id']}\"][aria-pressed=true]') !== null") and cl.evaluate(f"(document.querySelector('[data-free=\"{free_q['id']}\"]') || {{}}).value") == "14, counted twice",
              "the classic app shows the answers given in the new front")
        cl.click(f".qv-opt[data-q='{third_q['id']}'][data-i='0']"); cl.wait_for_timeout(300)
        pg.evaluate("location.hash = '#/wall'"); pg.wait_for_timeout(300); pg.evaluate("location.hash = '#/questions'"); pg.wait_for_selector(".q"); pg.wait_for_timeout(500)
        check(pg.evaluate(f"document.querySelector(\".q[data-q='{third_q['id']}'] .q-opt[aria-pressed=true]\") !== null"), "an answer given in the classic app shows in the new front")
        href = pg.evaluate("(document.querySelector('.q-go') || {}).href || ''")
        cl.evaluate("window.open = (u) => { window.__sent = u; return {}; }"); cl.click(".qv-send [data-send=github]"); cl.wait_for_timeout(400); classic = cl.evaluate("window.__sent || ''")
        if href and classic:
            t1, h1, j1, m1 = issue_parts(href); t2, h2, j2, m2 = issue_parts(classic)
            import re as _re
            stamp = lambda m: m[0:4] + m[5:7] + m[8:10] + "-" + m[11:13] + m[14:16]
            check(_re.fullmatch(r"Titan answers \d{8}-\d{4}", t1) is not None and t1 == "Titan answers " + stamp(m1), f"Send to Claude: the title is 'Titan answers ' + the batch stamp ({t1})")
            check(h1 == h2 and j1 == j2 and len(j1["answers"]) == 3, "Send to Claude: the same body the classic app builds for the same answers")
        else: check(False, f"Send to Claude link and the classic app's issue both exist ({bool(href)}, {bool(classic)})")
        cl.close()
        # ---- albums
        reqs.clear(); pg.evaluate("window.__cls = 0; location.hash = '#/albums'"); pg.wait_for_selector(".vol", timeout=15000); pg.wait_for_timeout(1200)
        fills = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.vol')].map((e) => [e.dataset.id, e.querySelector('.vol-fill').textContent.trim()]))")
        wrong = [v["id"] for v in W if fills.get(v["id"]) != f"{v['filled']} / {'≈' if v['slots_total_approx'] else ''}{v['slots_total']}"]
        check(len(fills) == len(W) and not wrong, f"the albums view shows all {len(W)} volumes with filled / total slots equal to the data" + (f" (wrong: {wrong[:5]})" if wrong else ""))
        fams = len({v["family"] for v in W}); check(pg.evaluate("document.querySelectorAll('.album-shelf').length") == fams, f"one shelf for each of the {fams} families")
        cls = pg.evaluate("window.__cls"); check(cls < 0.01, f"albums: no layout shift ({cls:.4f})")
        bad = [r for r in reqs if any(x in r for x in NOT_SHOWN["albums"])]; check(not bad, "the albums view asks for nothing it does not show" + (f": {bad[:3]}" if bad else ""))
        if touch:
            check(not pg.evaluate(WIDE) and pg.evaluate("document.documentElement.scrollWidth") <= vp["width"], f"albums: nothing wider than the screen {pg.evaluate(WIDE)}")
            taps = pg.evaluate(TAPS); check(not taps, "albums: every control at least 44 px tall" + (f": {taps[:4]}" if taps else ""))
        badvol = []
        for v in W:
            pg.evaluate(f"location.hash = '#/albums/{v['id']}'")
            pg.wait_for_function("(id) => ((document.querySelector('.glass-head .eyebrow') || {}).textContent || '').endsWith(' · ' + id) && !!document.querySelector('.slots')", arg=v["id"], timeout=10000)
            n, f = pg.evaluate("[document.querySelectorAll('.slot').length, document.querySelectorAll('.slot.filled').length]")
            if n != len(v["have_named"]) + len(v["maybe_missing"]) + len(v["missing_named"]) or f != len(v["have_named"]): badvol.append(f"{v['id']} {n}/{f}")
        check(not badvol, "every volume opens to its holes, filled and open as in the data" + (f" ({badvol[:4]})" if badvol else ""))
        if touch:
            pg.evaluate("location.hash = '#/albums/A001'"); pg.wait_for_selector(".slots"); pg.wait_for_timeout(1000)
            check(not pg.evaluate(WIDE) and pg.evaluate("document.documentElement.scrollWidth") <= vp["width"], "a volume: nothing wider than the screen")
            taps = pg.evaluate(TAPS); check(not taps, "a volume: every control at least 44 px tall" + (f": {taps[:4]}" if taps else ""))
            for theme in ("afterhours", "saltflat", "sahel"):   # dark, bright, mid
                pg.evaluate(f"localStorage.setItem('tr_atmo_v1', '{theme}')")
                for view in ("#/questions", "#/albums", "#/albums/A001"):
                    pg.goto(base + "?nosplash" + view); pg.wait_for_selector(".q, .vol, .slots", timeout=15000); pg.wait_for_timeout(1100)
                    low = pg.evaluate(CONTRAST); check(not low, f"AA contrast in {theme} on {view}" + (f": {low[:3]}" if low else ""))
        check(not errs, "DUET-1: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
    # ---- a hole that names a catalogued coin opens it (synthetic data: data/wants.json names none yet, slot "occupant" is a Phase 2 field)
    print("DUET-1 slot link (synthetic data)"); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    syn = json.load(open(os.path.join(ROOT, "data", "wants.json"), encoding="utf-8")); coin = idx["flips"][0]["scan"]; syn["volumes"][0]["have_named"][0]["occupant"] = coin
    pg.route("**/data/wants.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(syn)))
    pg.goto(base + f"?nosplash#/albums/{syn['volumes'][0]['id']}"); pg.wait_for_selector(".slots", timeout=15000)
    check(pg.evaluate("document.querySelectorAll('.slot.has-coin').length") == 1, "only the hole that names a coin is a link")
    pg.click(".slot.has-coin"); pg.wait_for_selector(".facts dt", timeout=10000)
    check(pg.evaluate("location.hash") == f"#/coin/{coin}", f"the hole opens its coin's page ({coin})"); check(not errs, "no page errors (slot link)"); ctx.close()
    # ---- offline after one online visit
    print("DUET-1 offline"); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000)
    pg.evaluate("navigator.serviceWorker.register('sw.js').catch(() => null)")   # next/app.js registers it on https only, like the classic app
    ok = False
    for _ in range(90):
        pg.wait_for_timeout(1000)
        if pg.evaluate("!!(navigator.serviceWorker && navigator.serviceWorker.controller)"): ok = True; break
    check(ok, "the service worker installs and takes the page")
    if ok:
        # the page saves the data itself when the worker first takes it (no TitanWarm call here): wait for the save's end mark
        saved = False
        for _ in range(90):
            pg.wait_for_timeout(1000)
            if pg.evaluate(WARMED): saved = True; break
        check(saved, "the page saves the data for offline on the first visit by itself")
        ctx.set_offline(True)
        try:
            pg.reload(); pg.wait_for_selector(".grand, .empty", timeout=20000)
            check(pg.evaluate("!!document.querySelector('.grand')"), "offline: a reload after one visit opens the Hall")
            pg.goto(base + "?nosplash#/questions"); pg.wait_for_selector(".q, .q-fail", timeout=20000)
            check(pg.evaluate("document.querySelectorAll('.q').length") == len(qs), "offline: the questions open")
            pg.evaluate("location.hash = '#/albums'"); pg.wait_for_selector(".vol, .q-fail", timeout=20000)
            check(pg.evaluate("document.querySelectorAll('.vol').length") == len(W), "offline: the album shelves open")
            pg.evaluate("location.hash = '#/albums/A001'"); pg.wait_for_selector(".slots", timeout=10000); check(True, "offline: a volume opens")
            pg.evaluate("location.hash = '#/lab'"); pg.wait_for_selector(".shoot, .q-fail", timeout=10000)
            check(pg.evaluate("document.querySelectorAll('.shoot').length") > 0, "offline: the shoot list opens (DUET-4)")
            pg.evaluate("location.hash = '#/scan'"); pg.wait_for_selector(".scan-pick, .q-fail", timeout=10000)
            check(pg.evaluate("document.querySelectorAll('.scan-pick').length") > 0, "offline: Scan a coin opens (DUET-4)")
            pg.evaluate("location.hash = '#/workspace'"); pg.wait_for_selector("#lab-ws .lx-nav, .q-fail", timeout=15000)
            check(pg.evaluate("!!document.querySelector('#lab-ws .lx-nav') && !!document.querySelector('#lx-drop')"), "offline: the photo workspace opens (DUET-4b)")
        except Exception as e: check(False, f"offline: {str(e)[:160]}")
        finally: ctx.set_offline(False)
    print("  (page errors while offline, not gated: " + ("; ".join(errs[:2]) or "none") + ")"); ctx.close()

# ---------------------------------------------------------------- DUET-2: one sound switch ----------------------------------------------------------------
SOUND_LATE = "(() => { const r = performance.getEntriesByType('resource').find((e) => e.name.includes('next/sound.js')); const n = performance.getEntriesByType('navigation')[0]; return r ? (r.startTime >= n.domContentLoadedEventEnd || ('started at ' + Math.round(r.startTime) + ' ms, page ready at ' + Math.round(n.domContentLoadedEventEnd))) : 'never requested'; })()"
SOUND_FILES = ("/audio/", "scene-engine.js", "wings/score.js", "music-recorded.js", "themes/manifest.js", "titan-media/audio")
HIDE = "(h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h }); Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => (h ? 'hidden' : 'visible') }); document.dispatchEvent(new Event('visibilitychange')); }"

def duet2(b, base):
    print("DUET-2 sound"); ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); pg = ctx.new_page(); errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("request", lambda r: reqs.append(r.url))
    pg.add_init_script("try { if (!sessionStorage.getItem('seeded')) { localStorage.setItem('tr_mute_v1', '1'); sessionStorage.setItem('seeded', '1'); } } catch (e) {}")   # the classic app is muted
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000); pg.wait_for_selector("#top #sound", timeout=15000)
    check(pg.evaluate("document.getElementById('sound').getAttribute('aria-pressed')") == "false", "the sound switch is in the top bar and starts off")
    late = pg.evaluate(SOUND_LATE); check(late is True, f"the sound code loads after the page is up, never holding up its start ({late})")
    check(pg.evaluate("document.getElementById('sound').getBoundingClientRect().height") >= 44, "the sound switch is at least 44 px")
    pg.goto(base + "?nosplash#/worlds"); pg.wait_for_selector(".world", timeout=15000); pg.click(".world:nth-child(3)"); pg.wait_for_timeout(1500)
    bad = [r for r in reqs if any(x in r for x in SOUND_FILES)]; check(not bad, "no sound file or sound script is requested while sound is off" + (f": {bad[:3]}" if bad else ""))
    atmo = pg.evaluate("document.documentElement.dataset.atmo")
    pg.click("#sound")
    try: pg.wait_for_function("window.TitanNextSound && TitanNextSound.debug().playing", timeout=20000)
    except Exception: pass
    d = pg.evaluate("TitanNextSound.debug()"); check(d["playing"] and pg.evaluate("document.getElementById('sound').getAttribute('aria-pressed')") == "true", f"turning it on starts the theme's sound ({atmo}: {d['current']})")
    pg.wait_for_timeout(4000)
    check(any("/audio/ambience/" in r for r in reqs), "the theme's recordings are requested once it is on")
    check(pg.evaluate("localStorage.getItem('titan.next.sound.v1')") == "on", "the choice is kept on the phone")
    check(pg.evaluate("localStorage.getItem('tr_mute_v1')") == "1", "turning it on leaves the classic app's own mute as it was")
    pg.evaluate(HIDE, True); pg.wait_for_timeout(600); check(pg.evaluate("TitanGen.isPaused()"), "hiding the tab pauses it")
    pg.evaluate(HIDE, False); pg.wait_for_timeout(600); check(pg.evaluate("TitanGen.isPlaying()"), "showing the tab again plays it again")
    before = d["current"]; pg.click(".world:nth-child(5)"); pg.wait_for_timeout(2500); d2 = pg.evaluate("TitanNextSound.debug()")
    check(d2["playing"] and d2["current"] and (d2["current"] != before or pg.evaluate("document.documentElement.dataset.atmo") == atmo), f"picking another room changes the sound ({before} -> {d2['current']})")
    check(pg.evaluate("!!document.querySelector('.page-head .btn')"), "the room's door is there"); pg.click(".page-head .btn"); pg.wait_for_timeout(800)
    check(pg.evaluate("TitanNextSound.debug().playing"), "the sound carries on in the room"); pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    pg.click("#sound"); pg.wait_for_timeout(1500)
    check(not pg.evaluate("TitanGen.isPlaying()") and pg.evaluate("document.getElementById('sound').getAttribute('aria-pressed')") == "false", "turning it off stops it")
    check(pg.evaluate("localStorage.getItem('tr_mute_v1')") == "1", "the classic app's mute is still on after the switch goes off")
    check(not errs, "DUET-2: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
    # remembered on: a new visit plays nothing and asks for nothing before a tap, then the first tap starts it
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("request", lambda r: reqs.append(r.url)); pg.add_init_script("try { localStorage.setItem('titan.next.sound.v1', 'on'); } catch (e) {}")
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000); pg.wait_for_selector("#top #sound", timeout=15000); pg.wait_for_timeout(1000)
    check(pg.evaluate("document.getElementById('sound').getAttribute('aria-pressed')") == "true", "a new visit remembers the switch is on")
    check(not [r for r in reqs if any(x in r for x in SOUND_FILES)], "nothing is fetched for sound before the first tap")
    pg.evaluate("document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))")
    try: pg.wait_for_function("window.TitanNextSound && TitanNextSound.debug().playing", timeout=20000)
    except Exception: pass
    check(pg.evaluate("TitanNextSound.debug().playing"), "the first tap starts the theme's sound")
    check(not errs, "DUET-2: no page errors (remembered on)" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
    # the opening: the film plays muted, then the theme's music starts after it
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.add_init_script("try { localStorage.setItem('titan.next.sound.v1', 'on'); } catch (e) {}")
    pg.route("**/*.mp4*", lambda r: None)   # the film is still loading: nothing may play under it
    pg.goto(base + "#/", wait_until="load"); pg.wait_for_selector(".opening video", timeout=15000); pg.wait_for_timeout(1500)
    check(pg.evaluate("document.querySelector('.opening video').muted") and not pg.evaluate("TitanNextSound.debug().playing"), "the film plays muted, no music under it")
    pg.click(".opening")
    try: pg.wait_for_function("TitanNextSound.debug().playing", timeout=20000)
    except Exception: pass
    check(pg.evaluate("TitanNextSound.debug().playing"), "the theme's music starts after the film")
    check(not errs, "DUET-2: no page errors (opening)" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()

# ---------------------------------------------------------------- DUET-4: album checks, the shoot list, Scan a coin ----------------------------------------------------------------
KEY = "tr_study_albums_v1"
# synthetic photos drawn in the page: a sharp, big, glare-free coin, and a small soft one with a burnt-out patch
PHOTO = r"""(good) => { const c = document.createElement('canvas'); const W = good ? 1600 : 640, H = good ? 1200 : 480; c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#1e1e1e'; g.fillRect(0, 0, W, H); let s = 7; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const r = good ? 520 : 70; const id = g.getImageData(0, 0, W, H); const d = id.data;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const dx = x - W / 2, dy = y - H / 2; if (dx * dx + dy * dy > r * r) continue; const i = 4 * (y * W + x);
    const v = good ? 120 + Math.floor(rnd() * 110) : (dx * dx + dy * dy < (r * .45) ** 2 ? 255 : 170 + Math.round(20 * Math.sin(x / 40))); d[i] = d[i + 1] = d[i + 2] = v; }
  g.putImageData(id, 0, 0); return c.toDataURL('image/png').split(',')[1]; }"""

def photo(pg, good):
    import base64
    return {"name": f"IMG_{'good' if good else 'soft'}.png", "mimeType": "image/png", "buffer": base64.b64decode(pg.evaluate(PHOTO, good))}

def checks_texts(pg, sel):
    return pg.evaluate(f"[...document.querySelectorAll('{sel} li')].map((e) => e.textContent.replace(/\\s+/g, ' ').trim())")

def duet4(b, base, idx):
    root = base.rsplit("/", 1)[0] + "/"
    W = {v["id"]: v for v in json.load(open(os.path.join(ROOT, "data", "wants.json"), encoding="utf-8"))["volumes"]}
    R = json.load(open(os.path.join(ROOT, "data", "reshoot.json"), encoding="utf-8")); items = R["items"]; others = R["other_side"]["items"]
    print("DUET-4 album checks"); ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, accept_downloads=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000)
    check(pg.evaluate("!!document.querySelector('.door[href=\"#/lab\"]') && !!document.querySelector('.door[href=\"#/scan\"]')"), "the Hall has doors to the shoot list and Scan a coin")
    def vol(id):
        pg.evaluate(f"location.hash = '#/albums/{id}'")
        pg.wait_for_function("(id) => ((document.querySelector('.glass-head .eyebrow') || {}).textContent || '').endsWith(' · ' + id) && !!document.querySelector('.slots')", arg=id, timeout=10000)
    def tap(label, brush):
        if not pg.evaluate("document.querySelector('.check-toggle').getAttribute('aria-pressed') === 'true'"): pg.click(".check-toggle")
        pg.click(f".check-bar [data-brush='{brush}']"); pg.click(f"button.slot[data-slot='{label}']"); pg.wait_for_timeout(150)
    def store(): return pg.evaluate(f"JSON.parse(localStorage.getItem('{KEY}') || 'null')")
    def open_n(): return pg.evaluate("(document.querySelector('.vol-open header small') || {}).textContent || ''")
    a1 = W["A001"]; n_open = len(a1["missing_named"]) + len(a1["maybe_missing"])
    vol("A001"); check(open_n().startswith(f"{n_open} holes"), f"Still open starts at the data's {n_open} ({open_n()})")
    tap("1941", "empty"); st = store()
    check(st and st.get("schema") == "titan-reliquary/album-inventory" and st.get("version") == 1 and st["volumes"]["A001"]["marks"].get("1941", {}).get("state") == "empty",
          "a mark is saved in the classic Study's record, under the classic key (A001 1941)")
    check(open_n().startswith(f"{n_open + 1} holes") and "1941" in pg.evaluate("document.querySelector('.vol-open').textContent"), f"Still open counts the mark ({open_n()})")
    tap("1941-D", "key"); check(pg.evaluate("document.querySelector('.vol-open-list b') && document.querySelector('.vol-open-list b').textContent") == "1941-D (key date)", "a key date shows first in Still open")
    tap("1942", "not_applicable"); check(pg.evaluate("!!document.querySelector('button.slot.na[data-slot=\"1942\"]')"), "not in this album shows on the hole")
    pg.click(".check-undo"); pg.wait_for_timeout(150)
    check("1942" not in store()["volumes"]["A001"]["marks"] and pg.evaluate("!document.querySelector('.slot.na')"), "Undo puts the hole back")
    yrs = pg.evaluate("[...document.querySelectorAll('.vol-open .q-note')].map((e) => e.textContent).join(' ')")
    want_years = sorted({s["year"] for s in a1["missing_named"] + a1["maybe_missing"] if s.get("year")} | {1941})
    check(yrs.startswith("Years missing: ") and yrs.split(": ", 1)[1] == ", ".join(map(str, want_years)), f"Years missing is computed from the data and the marks ({yrs[:60]})")
    vol("A008"); tap("1986-P", "empty"); vol("A026"); tap("1988", "filled")
    st = store(); check(st["volumes"]["A008"]["marks"].get("1986-P", {}).get("state") == "empty" and st["volumes"]["A026"]["marks"].get("1988", {}).get("state") == "filled",
                        "P/D grid and year-only albums use the classic keys (A008 1986-P, A026 1988)")
    cl = ctx.new_page(); cl.on("pageerror", lambda e: errs.append("classic: " + str(e)[:200])); cl.goto(root + "?nosplash#study"); cl.wait_for_function("!!window.TitanStudy", timeout=30000)
    got = cl.evaluate("""() => { const f = (id, k) => { const s = TitanStudy.buildVolume(id).slots.find((x) => x.key === k); return s ? [s.mark, s.keyDate] : null; };
      return { a: f('A001', '1941'), d: f('A001', '1941-D'), p: f('A008', '1986-P'), y: f('A026', '1988') }; }""")
    check(got == {"a": ["empty", False], "d": [None, True], "p": ["empty", False], "y": ["filled", False]}, f"the classic Study shows the new front's marks on the same holes ({got})")
    cl.close()
    pg.evaluate("location.hash = '#/albums'"); pg.wait_for_selector(".vol", timeout=10000); pg.wait_for_timeout(400)
    fills = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.vol')].map((e) => [e.dataset.id, e.querySelector('.vol-fill').textContent.trim()]))")
    check(all(fills.get(i) == f"{v['filled']} / {'≈' if v['slots_total_approx'] else ''}{v['slots_total']}" for i, v in W.items()), "the shelves' counts stay the data's with marks on this phone")
    check("2 holes checked by you" in pg.evaluate("document.querySelector('.vol[data-id=\"A001\"]').textContent"), "a volume with marks says so on its shelf")
    # ---- export here, import in the classic app on another phone; the classic export imports here
    with pg.expect_download() as dl: pg.click(".checks .pill >> text=Export the checks")
    exp = json.load(open(dl.value.path(), encoding="utf-8"))
    check(dl.value.suggested_filename.startswith("titan-album-checks-") and exp["schema"] == "titan-reliquary/album-inventory" and exp["inventory"]["volumes"]["A001"]["marks"]["1941"]["state"] == "empty"
          and "1941" in next(v for v in exp["volumes"] if v["id"] == "A001")["missing"], "Export writes the classic checks file format, with the marks and what is still open")
    c2 = b.new_context(viewport={"width": 390, "height": 844}); cp = c2.new_page(); cp.on("pageerror", lambda e: errs.append("classic 2: " + str(e)[:200]))
    cp.goto(root + "?nosplash#study"); cp.wait_for_function("!!window.TitanStudy", timeout=30000)
    n_imp = cp.evaluate("(o) => TitanStudy.importData(o)", exp)
    check(n_imp == len(exp["inventory"]["volumes"]) and cp.evaluate("TitanStudy.buildVolume('A008').slots.find((s) => s.key === '1986-P').mark") == "empty", f"the classic app imports the new front's file ({n_imp} albums)")
    cexp = cp.evaluate("""() => { const o = TitanStudy.exportData(); o.inventory.volumes.A026 = o.inventory.volumes.A026 || { marks: {}, added: [] };
      o.inventory.volumes.A026.marks['1989'] = { state: 'not_applicable', at: new Date().toISOString() }; return o; }""")
    c2.close()
    c3 = b.new_context(viewport={"width": 390, "height": 844}); p3 = c3.new_page(); p3.on("pageerror", lambda e: errs.append("import: " + str(e)[:200]))
    asked = {"n": 0, "accept": True}
    def on_dialog(d):
        asked["n"] += 1; d.accept() if asked["accept"] else d.dismiss()
    p3.on("dialog", on_dialog)
    p3.goto(base + "?nosplash#/albums", wait_until="load"); p3.wait_for_selector(".checks", timeout=20000)
    def imp_say(): return p3.evaluate("document.querySelector('.checks .q-say').textContent")
    p3.set_input_files(".checks input[type=file]", files=[{"name": "notes.json", "mimeType": "application/json", "buffer": b'{"hello": 1}'}]); p3.wait_for_timeout(600)
    check(asked["n"] == 0 and "not an album checks file" in imp_say(), f"a wrong file is turned down before anything is asked ({imp_say()})")
    asked["accept"] = False
    p3.set_input_files(".checks input[type=file]", files=[{"name": "titan-album-checks.json", "mimeType": "application/json", "buffer": json.dumps(cexp).encode()}]); p3.wait_for_timeout(600)
    check(asked["n"] == 1 and imp_say() == "Not imported. Your checks are as they were." and not p3.evaluate(f"localStorage.getItem('{KEY}')"),
          "Cancel on Replace leaves the checks alone and says so, with the earlier message gone")
    asked["accept"] = True
    p3.set_input_files(".checks input[type=file]", files=[{"name": "titan-album-checks.json", "mimeType": "application/json", "buffer": json.dumps(cexp).encode()}]); p3.wait_for_timeout(1600)
    p3.evaluate("location.hash = '#/albums/A026'"); p3.wait_for_selector(".slots", timeout=10000)
    check(p3.evaluate("!!document.querySelector('.slot.na[data-slot=\"1989\"]') && !!document.querySelector('.slot.filled.mine[data-slot=\"1988\"]')"), "the classic app's export imports here, marks on the right holes")
    c3.close()
    # ---- a record this page can't read is left alone
    pg.evaluate(f"localStorage.setItem('{KEY}', '{{not json')"); vol("A001"); tap("1943", "empty")
    check(pg.evaluate(f"localStorage.getItem('{KEY}')") == "{not json" and "can't be read" in pg.evaluate("document.querySelector('.check-say').textContent"), "a record this page can't read is not written over, and it says so")
    pg.evaluate(f"localStorage.removeItem('{KEY}')")
    # ---- a classic Study tab opened before a new-front mark keeps that mark when it saves its own
    c4 = ctx.new_page(); c4.on("pageerror", lambda e: errs.append("classic tab: " + str(e)[:200])); c4.goto(root + "?nosplash#study"); c4.wait_for_function("!!window.TitanStudy", timeout=30000)
    c4.evaluate("TitanStudy.openInventory('A001')"); c4.wait_for_selector("#study-inv-modal [data-slot='1945']", timeout=10000)
    vol("A001"); tap("1944", "empty")
    # wait for the other tab's storage event rather than a fixed 0.3 s (CI missed it once, 19 Dec)
    try: c4.wait_for_function("(TitanStudy.buildVolume('A001').slots.find((x) => x.key === '1944') || {}).mark === 'empty'", timeout=5000)
    except Exception: pass
    seen = c4.evaluate("TitanStudy.buildVolume('A001').slots.find((x) => x.key === '1944').mark")
    c4.click("#study-inv-modal [data-slot='1945']"); c4.wait_for_timeout(300)
    m = (store() or {}).get("volumes", {}).get("A001", {}).get("marks", {})
    check(m.get("1944", {}).get("state") == "empty" and "1945" in m, f"an open classic Study keeps a mark the new front saved after it opened ({sorted(m)})")
    check(seen == "empty", f"the open classic Study shows that mark without a reload ({seen})")
    c4.close(); pg.evaluate(f"localStorage.removeItem('{KEY}')")
    # ---- classic Study never writes its copy over a saved record it can't read, or back over one removed elsewhere
    def classic_tab():
        c = ctx.new_page(); c.on("pageerror", lambda e: errs.append("classic tab: " + str(e)[:200])); c.goto(root + "?nosplash#study"); c.wait_for_function("!!window.TitanStudy", timeout=30000)
        c.evaluate("TitanStudy.openInventory('A001')"); c.wait_for_selector("#study-inv-modal [data-slot='1945']", timeout=10000); return c
    toast = lambda c: c.evaluate("(document.querySelector('#toast') || {}).textContent || ''")
    pg.evaluate(f"localStorage.setItem('{KEY}', '{{not json')"); c5 = classic_tab()
    c5.click("#study-inv-modal [data-slot='1945']"); c5.wait_for_timeout(300)
    check(pg.evaluate(f"localStorage.getItem('{KEY}')") == "{not json" and "can't be read" in toast(c5), f"classic Study leaves a saved record it can't read as it is when it opens on one, and says so ({toast(c5)[:60]})")
    c5.close(); pg.evaluate(f"localStorage.removeItem('{KEY}')")
    c6 = classic_tab(); c6.click("#study-inv-modal [data-slot='1945']"); c6.wait_for_timeout(300)
    newer = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 2, "volumes": {"A001": {"marks": {"1950": {"state": "filled"}}}}})
    pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, newer]); c6.wait_for_timeout(300)
    c6.click("#study-inv-modal [data-slot='1946']"); c6.wait_for_timeout(300)
    check(pg.evaluate(f"localStorage.getItem('{KEY}')") == newer, "an open classic Study does not write its older copy over a newer-version record saved after it opened")
    pg.evaluate(f"localStorage.setItem('{KEY}', '{{not json')"); c6.click("#study-inv-modal [data-study-undo]"); c6.wait_for_timeout(300)
    check(pg.evaluate(f"localStorage.getItem('{KEY}')") == "{not json", "nor over a record damaged after it opened (Undo)")
    pg.evaluate(f"localStorage.removeItem('{KEY}')"); c6.wait_for_timeout(300)
    c6.click("#study-inv-modal [data-slot='1947']"); c6.wait_for_timeout(300)
    m = (store() or {}).get("volumes", {}).get("A001", {}).get("marks", {})
    check(sorted(m) == ["1947"], f"after the checks were removed elsewhere, the open classic Study saves only its new mark, not its old copy ({sorted(m)})")
    c6.close(); pg.evaluate(f"localStorage.removeItem('{KEY}')")
    # ---- a failed read never lets classic Study write; an empty record is damaged, not absent; unsaved changes are kept or downloadable
    FAULTS = """(() => { const k = 'tr_study_albums_v1', g = Storage.prototype.getItem, st = Storage.prototype.setItem; window.__failRead = false; window.__failWrite = false;
      Storage.prototype.getItem = function (x) { if (window.__failRead && x === k) throw new Error('read refused'); return g.call(this, x); };
      Storage.prototype.setItem = function (x, v) { if (window.__failWrite && x === k) throw new Error('write refused'); return st.call(this, x, v); }; })()"""
    raw = lambda: pg.evaluate(f"localStorage.getItem('{KEY}')")
    put = lambda v: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, v])
    marks = lambda: sorted(((store() or {}).get("volumes", {}).get("A001", {}) or {}).get("marks", {}))
    tap7 = lambda slot: (c7.click(f"#study-inv-modal [data-slot='{slot}']"), c7.wait_for_timeout(300))
    orig = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "updated": "2026-12-01T00:00:00Z",
                       "volumes": {"A001": {"marks": {"1950": {"state": "filled", "note": "M\u00fcnze \u2116 7"}}, "added": [], "updated": None}}}, indent=1, ensure_ascii=False)
    put(orig); c7 = classic_tab(); c7.evaluate(FAULTS)
    c7.evaluate("window.__failRead = true"); tap7("1945")
    check(raw() == orig, "a read that throws while writes still work changes nothing: the saved bytes are exactly as they were")
    check("couldn't be read just now" in toast(c7), f"and the page says the checks couldn't be read just now ({toast(c7)[:70]})")
    newer = json.loads(orig); newer["volumes"]["A001"]["marks"]["1951"] = {"state": "empty"}; newer = json.dumps(newer); put(newer); c7.wait_for_timeout(300)
    tap7("1946")
    check(raw() == newer, "a mark saved elsewhere during the failed read is not written over")
    c7.evaluate("window.__failRead = false"); tap7("1946")
    check(marks() == ["1946", "1950", "1951"], f"once storage reads again, the next change is saved on top of everything saved ({marks()})")
    put(""); c7.wait_for_timeout(300); tap7("1947")
    check(raw() == "" and "can't be read" in toast(c7), "an empty saved record counts as damaged: left as it is, and the page says so")
    pg.evaluate(f"localStorage.removeItem('{KEY}')"); c7.wait_for_timeout(300); tap7("1947")
    check(marks() == ["1947"], f"a record that is truly absent is started afresh ({marks()})")
    c7.evaluate("window.__failWrite = true"); tap7("1948"); c7.evaluate("window.__failWrite = false"); tap7("1949")
    check(marks() == ["1947", "1948", "1949"], f"a change whose save failed is kept and saved with the next one when nothing changed elsewhere ({marks()})")
    c7.evaluate("window.__failWrite = true"); tap7("1945"); c7.evaluate("window.__failWrite = false")
    elsewhere = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "updated": "2026-12-02T00:00:00Z", "volumes": {"A001": {"marks": {"1960": {"state": "filled"}}, "added": [], "updated": None}}})
    put(elsewhere); c7.wait_for_timeout(400)
    rb = c7.query_selector("#study-inv-modal [data-study-data='recovery']")
    check(raw() == elsewhere and rb is not None, "when checks change elsewhere before an unsaved change could be saved, the saved record wins and Download unsaved checks appears")
    if rb:
        with c7.expect_download() as dl: rb.click()
        rec = json.load(open(dl.value.path(), encoding="utf-8")); rm = sorted(rec["inventory"]["volumes"]["A001"]["marks"])
        check(dl.value.suggested_filename.startswith("titan-album-checks-unsaved-") and "1945" in rm and "1960" not in rm, f"the download holds the unsaved checks as an importable file ({rm})")
    c7.close(); pg.evaluate(f"localStorage.removeItem('{KEY}')")
    check(not errs, "DUET-4 checks: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()

    # ---- the shoot list
    print("DUET-4 shoot list"); ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.add_init_script(CLS)
    pg.goto(base + "?nosplash#/lab", wait_until="load"); pg.wait_for_selector(".shoot", timeout=20000); pg.wait_for_timeout(1200)
    first = pg.evaluate("[...document.querySelectorAll('section:nth-of-type(1) .shoot')].map((e) => e.dataset.id)")
    check(first == [x["id"] for x in items], f"the shoot list shows data/reshoot.json's {len(items)} coins in its order")
    rows = pg.evaluate("[...document.querySelectorAll('.shoot')].map((e) => [e.dataset.id, e.dataset.side, e.querySelector('.shoot-coin').getAttribute('href'), e.querySelector('.shoot-go').getAttribute('href')])")
    check(all(r[2] == f"#/coin/{r[0]}" and r[3] == f"#/scan/{r[0]}/{r[1]}" for r in rows), "each row opens its coin and the camera for that side")
    n_o = pg.evaluate("document.querySelectorAll('section:nth-of-type(2) .shoot').length"); pg.click(".shoot-more"); n_o2 = pg.evaluate("document.querySelectorAll('section:nth-of-type(2) .shoot').length")
    check(n_o == min(20, len(others)) and n_o2 == min(40, len(others)), f"the other sides come 20 at a time ({n_o}, {n_o2} of {len(others)})")
    check(pg.evaluate("!!document.querySelector('a.door[href=\"#/workspace\"]')"), "the full Lab is one tap away (the photo workspace, DUET-4b)")
    cls = pg.evaluate("window.__cls"); check(cls < 0.01, f"shoot list: no layout shift on load ({cls:.4f})")
    pg.click(f".shoot[data-id='{items[0]['id']}'] .shoot-coin"); pg.wait_for_selector(".facts dt", timeout=10000); check(pg.evaluate("location.hash") == f"#/coin/{items[0]['id']}", "a row opens the coin's page")
    check(not errs, "DUET-4 shoot list: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()

    # ---- Scan a coin, against the classic Scan page
    print("DUET-4 scan"); ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, accept_downloads=True); pg = ctx.new_page(); errs, reqs = [], []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("request", lambda r: reqs.append((r.method, r.url)))
    SHARE = "navigator.canShare = () => true; navigator.share = (d) => { const f = d.files[0]; window.__shared = { name: f.name, size: f.size, type: f.type, n: d.files.length, text: d.text || '' }; return Promise.resolve(); };"
    pg.add_init_script(SHARE)
    cl = ctx.new_page(); cl.on("pageerror", lambda e: errs.append("classic: " + str(e)[:200])); cl.add_init_script(SHARE)
    cl.goto(root + "?nosplash#scan"); cl.wait_for_selector(".sc-pick", timeout=40000)
    for x, good in ((items[0], True), (next(i for i in items if i["reason"] == "unusable"), False), (others[0], True)):
        side = x.get("side", "obv"); reqs.clear()
        pg.goto(base + f"?nosplash#/scan/{x['id']}/{side}"); pg.wait_for_selector(".scan-file", state="attached", timeout=20000); pg.wait_for_function("!!window.TitanScan", timeout=10000)
        ph = photo(pg, good); pg.set_input_files(".scan-file", files=[ph]); pg.wait_for_selector(".scan-checks li", timeout=30000)
        mine, name = checks_texts(pg, ".scan-checks"), pg.evaluate("document.querySelector('.scan-name').textContent")
        cl.evaluate("location.hash = '#hall'"); cl.wait_for_timeout(200); cl.evaluate("location.hash = '#scan'"); cl.wait_for_selector("[data-other]", timeout=10000)
        cl.fill("[data-other]", x["id"]); cl.dispatch_event("[data-other]", "change"); cl.wait_for_timeout(700)
        if side == "rev": cl.click("[data-side-set=rev]"); cl.wait_for_timeout(700)
        cl.set_input_files("[data-cam]", files=[ph]); cl.wait_for_selector(".sc-checks li", timeout=10000); cl.wait_for_timeout(200)
        theirs, cname = checks_texts(cl, ".sc-checks"), cl.evaluate("TitanScan.fileName()")
        check(mine == theirs and len(mine) == 4, f"{x['id']} {side}: the same photo checks as the classic Scan page ({'good' if good else 'soft'} photo)" + ("" if mine == theirs else f": {mine} vs {theirs}"))
        check(name == cname, f"{x['id']} {side}: the same file name as the classic Scan page ({name})")
        pg.click("[data-send=share]"); pg.wait_for_timeout(300); sh = pg.evaluate("window.__shared")
        check(sh and sh["name"] == name and sh["size"] == len(ph["buffer"]) and sh["n"] == 1, f"Share hands over the original photo under that name ({sh and sh['size']} bytes)")
        pg.click("[data-send=ai]"); pg.wait_for_timeout(300); mine_ai = pg.evaluate("window.__shared")
        cl.click("[data-send=ai]"); cl.wait_for_timeout(300); their_ai = cl.evaluate("window.__shared")
        check(mine_ai and their_ai and mine_ai["text"] and mine_ai["text"] == their_ai["text"] and mine_ai["name"] == name and mine_ai["size"] == len(ph["buffer"]),
              f"Ask an AI shares the photo with the same reading prompt as the classic Scan page ({len((mine_ai or {}).get('text', ''))} characters)")
        with pg.expect_download() as dl: pg.click("[data-send=save]")
        check(dl.value.suggested_filename == name, "Save downloads it under the same name")
        sent = [r for r in reqs if not r[1].startswith(("blob:", "data:")) and (r[0] != "GET" or not r[1].startswith(root))]   # blob: is the photo on this phone
        check(not sent, "the page sends nothing anywhere with the photo" + (f": {sent[:3]}" if sent else ""))
    cl.close()
    check(not errs, "DUET-4 scan: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()

    # ---- layout, phone and desktop, and contrast with marks showing
    for name, vp, touch in (("phone", {"width": 390, "height": 844}, True), ("desktop", {"width": 1440, "height": 900}, False)):
        print(f"DUET-4 layout {name}"); ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        marks = {"schema": "titan-reliquary/album-inventory", "version": 1, "updated": None, "volumes": {"A001": {"marks": {"1941": {"state": "empty"}, "1942": {"state": "not_applicable"}, "1941-D": {"key": True}}, "added": [], "updated": None}}}
        pg.add_init_script(f"localStorage.setItem('{KEY}', {json.dumps(json.dumps(marks))});")
        views = (("#/lab", ".shoot"), ("#/scan", ".scan-pick"), ("#/albums/A001", ".slots"))
        for theme in (("afterhours", "saltflat", "sahel") if touch else ("afterhours",)):
            pg.add_init_script(f"localStorage.setItem('tr_atmo_v1', '{theme}')")
            for view, sel in views:
                pg.goto(base + "?nosplash" + view); pg.wait_for_selector(sel, timeout=20000)
                if view.startswith("#/albums"): pg.click(".check-toggle")
                if view == "#/scan": pg.click(".scan-pick"); pg.wait_for_selector(".scan-file", state="attached"); pg.set_input_files(".scan-file", files=[photo(pg, False)]); pg.wait_for_selector(".scan-checks li", timeout=10000)
                pg.wait_for_timeout(900)
                wide = pg.evaluate(WIDE); check(not wide and pg.evaluate("document.documentElement.scrollWidth") <= vp["width"], f"{name} {view}: nothing wider than the screen {wide}")
                if touch:
                    if theme == "afterhours": taps = pg.evaluate(TAPS); check(not taps, f"{view}: every control at least 44 px tall" + (f": {taps[:4]}" if taps else ""))
                    low = pg.evaluate(CONTRAST); check(not low, f"AA contrast in {theme} on {view}" + (f": {low[:3]}" if low else ""))
        check(not errs, f"DUET-4 layout {name}: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()

# ---------------------------------------------------------------- DUET-4b: the photo workspace ----------------------------------------------------------------
WIDE_WS = r"""(() => { const inStrip = (e) => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const o = getComputedStyle(p).overflowX; if (o === "auto" || o === "scroll" || o === "hidden") { const r = p.getBoundingClientRect(); return r.right <= innerWidth + 1 && r.left >= -1; } } return false; };
  return [...document.querySelectorAll("#stage .view *")].filter((e) => { const r = e.getBoundingClientRect(); return r.width && (r.right > innerWidth + 1 || r.left < -1) && !inStrip(e); })
    .map((e) => `${e.tagName.toLowerCase()}.${e.className}${e.id ? "#" + e.id : ""}`).slice(0, 5); })()"""
TAPS_WS = r"""(() => [...document.querySelectorAll("#stage .view a, #stage .view button, #stage .view input, #stage .view select, #stage .view summary")]
  .filter((e) => { const r = e.getBoundingClientRect(); if (!r.width || r.height >= 43.5) return false; const l = e.closest("label"); return !(l && l.getBoundingClientRect().height >= 43.5); })
  .map((e) => `${e.tagName.toLowerCase()}.${e.className}${e.id ? "#" + e.id : ""} "${(e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 24)}" ${Math.round(e.getBoundingClientRect().height)}px`))()"""
B64BLOB = "async ([b64, name]) => { const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); const r = await TitanLab._analyzeBlob(new Blob([u], { type: 'image/png' }), name); return { overall: r.overall, checks: (r.checks || []).map((c) => [c.id || c.key || c.label, c.level]) }; }"

def duet4b(b, base, idx):
    import base64
    root = base.rsplit("/", 1)[0] + "/"
    scan = next(f["scan"] for f in idx["flips"] if f.get("status") != "Removed" and len(f["scan"]) == 4 and f["scan"][0] in "CT")
    print("DUET-4b photo workspace"); ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, accept_downloads=True)
    pg = ctx.new_page(); errs, reqs = [], []; pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("request", lambda r: reqs.append((r.method, r.url))); pg.on("dialog", lambda d: d.dismiss())
    pg.goto(base + "?nosplash#/lab", wait_until="load"); pg.wait_for_selector(".shoot", timeout=20000)
    check(pg.evaluate("!!document.querySelector('a.door[href=\"#/workspace\"]') && !document.querySelector('a[href=\"index.html#lab\"]')"), "the shoot list opens the photo workspace here, not in the classic app")
    pg.click("a.door[href='#/workspace']"); pg.wait_for_selector("#lab-ws .lx-nav", timeout=20000)
    secs = pg.evaluate("['lx-board', 'lx-intake', 'lx-inspect', 'lx-export'].filter((id) => !!document.getElementById(id))")
    check(pg.evaluate("location.hash") == "#/workspace" and len(secs) == 4 and pg.evaluate("document.querySelector('#lab-bench').children.length") > 0,
          f"the workspace opens in the new front with every section of the classic Lab (board, scans, inspect and pair, export, bench tools) ({secs})")
    n = len([f for f in idx["flips"] if f.get("status") != "Removed"])
    check(f"of {n} flips" in pg.evaluate("document.querySelector('#lx-board-body').textContent"), f"the status board reads the ledger ({n} flips)")
    good, soft = photo(pg, True), photo(pg, False)
    reqs.clear()
    pg.set_input_files("#lx-file", files=[dict(good, name=f"{scan}_front.png"), dict(soft, name=f"{scan}_back.png")])
    pg.wait_for_function("() => { const s = TitanLab._state(); return s.order.length === 2 && s.order.every((id) => s.images[id].overall); }", timeout=40000); pg.wait_for_timeout(400)
    st = pg.evaluate("TitanLab._state()"); ims = [st["images"][i] for i in st["order"]]
    check([(i["scan"], i["side"]) for i in ims] == [(scan, "front"), (scan, "back")], f"scans named after a coin pair themselves, front and back ({[(i['scan'], i['side']) for i in ims]})")
    check(pg.evaluate("document.querySelectorAll('#lx-tray [data-sel]').length") == 2, "both scans show on the bench with their checks")
    cl = ctx.new_page(); cl.on("pageerror", lambda e: errs.append("classic: " + str(e)[:200])); cl.goto(root + "?nosplash#lab"); cl.wait_for_function("!!window.TitanLab", timeout=40000)
    cst = cl.evaluate("TitanLab._state()")
    check(cst["order"] == st["order"] and all(cst["images"][i]["scan"] == scan for i in cst["order"]), f"the classic Lab opens the same session ({len(cst['order'])} scans, same pairings)")
    theirs = [cl.evaluate(B64BLOB, [base64.b64encode(p["buffer"]).decode(), "x"]) for p in (good, soft)]
    mine = [pg.evaluate(B64BLOB, [base64.b64encode(p["buffer"]).decode(), "x"]) for p in (good, soft)]
    check(mine == theirs and [i["overall"] for i in ims] == [t["overall"] for t in theirs], f"the checks are the classic Lab's for the same scans ({[t['overall'] for t in theirs]})")
    cl.close()
    pg.click(f"#lx-tray [data-sel='{st['order'][0]}']"); pg.wait_for_selector("#lx-canvas", timeout=10000)
    check(pg.evaluate("!!document.querySelector('#lx-inspect-body #lx-canvas')"), "the inspector opens the scan to check, crop and pair")
    with pg.expect_download() as dl: pg.click("#lx-exp-json")
    man = json.load(open(dl.value.path(), encoding="utf-8"))
    check(dl.value.suggested_filename.startswith("titan-lab-session_") and man["summary"]["scans"] == 2 and any(c.get("scan") == scan for c in man["coins"]), "the manifest downloads with both scans and the coin")
    check(pg.evaluate("!!window.fflate && !document.querySelector('#lx-exp-zip').disabled"), "the crops + manifest ZIP is offered")
    sent = [r for r in reqs if not r[1].startswith(("blob:", "data:")) and (r[0] != "GET" or not r[1].startswith(root))]
    check(not sent, "nothing is sent anywhere with the scans" + (f": {sent[:3]}" if sent else ""))
    dos = pg.evaluate("(() => { const d = document.querySelector('#lab-ws [data-dossier]'); return d ? d.dataset.dossier : null; })()")
    if dos: pg.click(f"#lab-ws [data-dossier='{dos}']"); pg.wait_for_selector(".facts dt", timeout=10000)
    check(dos and pg.evaluate("location.hash") == f"#/coin/{dos}", f"Open dossier opens the coin in the new front ({dos})")
    pg.evaluate("location.hash = '#/workspace'"); pg.wait_for_selector("#lab-ws .lx-nav", timeout=10000); pg.wait_for_timeout(300)
    check(pg.evaluate("document.querySelectorAll('#lx-tray [data-sel]').length") == 2, "coming back to the workspace keeps the session")
    check(not errs, "DUET-4b workspace: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
    for name, vp, touch in (("phone", {"width": 390, "height": 844}, True), ("desktop", {"width": 1440, "height": 900}, False)):
        print(f"DUET-4b layout {name}"); ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        for theme in (("afterhours", "saltflat", "sahel") if touch else ("afterhours",)):
            pg.add_init_script(f"localStorage.setItem('tr_atmo_v1', '{theme}')")
            pg.goto(base + "?nosplash#/workspace"); pg.wait_for_selector("#lab-ws .lx-nav", timeout=20000)
            if not pg.evaluate("TitanLab._state().order.length"):
                pg.set_input_files("#lx-file", files=[dict(photo(pg, True), name=f"{scan}_front.png")])
                pg.wait_for_function("() => { const s = TitanLab._state(); return s.order.length && s.order.every((id) => s.images[id].overall); }", timeout=40000)
            if not pg.evaluate("!!document.querySelector('#lx-canvas')"): pg.click("#lx-tray [data-sel]"); pg.wait_for_selector("#lx-canvas", timeout=10000)
            pg.wait_for_timeout(900)
            wide = pg.evaluate(WIDE_WS); check(not wide and pg.evaluate("document.documentElement.scrollWidth") <= vp["width"], f"{name} #/workspace: nothing wider than the screen {wide}")
            if touch:
                if theme == "afterhours": taps = pg.evaluate(TAPS_WS); check(not taps, "#/workspace: every control at least 44 px tall" + (f": {taps[:4]}" if taps else ""))
                low = pg.evaluate(CONTRAST); check(not low, f"AA contrast in {theme} on #/workspace" + (f": {low[:3]}" if low else ""))
        check(not errs, f"DUET-4b layout {name}: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()

if __name__ == "__main__":
    sys.exit(main())
