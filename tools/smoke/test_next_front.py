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
            pg.click(".world:nth-child(3)"); pg.wait_for_timeout(1500); dbg = pg.evaluate("TitanPlate.debug()")
            check(dbg["canvases"] == 1 and dbg["id"] == pg.evaluate("document.documentElement.dataset.atmo"), f"picking a room changes the backdrop, one canvas ({dbg['id']})")
            pg.click(".page-head .btn"); pg.wait_for_timeout(700); check(pg.evaluate("TitanPlate.debug().mode") == "room" and pg.evaluate("document.body.classList.contains('in-room')"), "the room opens")
            pg.keyboard.press("Escape"); pg.wait_for_timeout(400); check(pg.evaluate("TitanPlate.debug().mode") == "backdrop" and not pg.evaluate("document.body.classList.contains('in-room')"), "Escape leaves the room")
            check(not errs, "no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
        duet1(b, base, idx)
        duet2(b, base)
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

if __name__ == "__main__":
    sys.exit(main())
