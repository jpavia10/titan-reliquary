#!/usr/bin/env python3
"""Independent DUET-4 review (Claude Duet as stand-in reviewer). Not part of the product; lives only on review/duet-4-check.
Click-through screenshots (phone + desktop, main vs branch) and data-safety probes the builder's tests do not cover."""
import base64, functools, http.server, json, os, socket, subprocess, sys, threading
from playwright.sync_api import sync_playwright
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
KEY = "tr_study_albums_v1"
fails = []; notes = []
def check(ok, what):
    print(("  ok    " if ok else "  FAIL  ") + what, flush=True)
    if not ok: fails.append(what)
def note(what): print("  NOTE  " + what, flush=True); notes.append(what)

def serve(root):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class S(http.server.ThreadingHTTPServer):
        def handle_error(self, *a): pass
    httpd = S(("127.0.0.1", port), functools.partial(H, directory=root)); threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{port}/"

OUT = "review-shots"; os.makedirs(OUT, exist_ok=True)
def shot(pg, name, full=False):
    p = os.path.join(OUT, name + ".jpg"); pg.screenshot(path=p, type="jpeg", quality=72, full_page=full); print("  shot " + name, flush=True)
    b = base64.b64encode(open(p, "rb").read()).decode()
    for i in range(0, len(b), 4000): print(f"SHOT {name} {i // 4000} {b[i:i + 4000]}")
    print(f"SHOTEND {name}", flush=True)

PHOTO = r"""(good) => { const c = document.createElement('canvas'); const W = 1600, H = 1200; c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#1b1b1b'; g.fillRect(0, 0, W, H); let s = 11; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const id = g.getImageData(0, 0, W, H); const d = id.data; const r = 500;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const dx = x - W / 2, dy = y - H / 2; if (dx * dx + dy * dy > r * r) continue; const i = 4 * (y * W + x);
    const v = 130 + Math.floor(rnd() * 100); d[i] = v; d[i + 1] = Math.floor(v * .85); d[i + 2] = Math.floor(v * .55); }
  g.putImageData(id, 0, 0); return c.toDataURL('image/jpeg', .9).split(',')[1]; }"""

def main():
    after_root = os.getcwd(); before_root = sys.argv[1]
    A, B = serve(after_root), serve(before_root)
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=GL)
        # ---------------- screenshots: before (main) and after (branch), phone and desktop, clicking through
        for dev, vp, touch in (() if os.environ.get('PROBES_ONLY') else (("phone", {"width": 390, "height": 844}, True), ("desktop", {"width": 1440, "height": 900}, False))):
            for tag, base in (("before", B), ("after", A)):
                ctx = br.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2 if touch else 1, accept_downloads=True); pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)[:200])); pg.on("dialog", lambda d: d.accept())
                pg.add_init_script("localStorage.setItem('tr_atmo_v1', 'afterhours'); navigator.canShare = () => true; navigator.share = (d) => { const f = d.files[0]; window.__shared = { name: f.name, size: f.size }; return Promise.resolve(); };")
                pg.goto(base + "next.html?nosplash#/"); pg.wait_for_selector(".doors", timeout=30000); pg.wait_for_timeout(2500)
                shot(pg, f"{tag}_{dev}_01-hall")
                pg.evaluate("document.querySelector('.doors').scrollIntoView({block:'center'})"); pg.wait_for_timeout(700); shot(pg, f"{tag}_{dev}_02-hall-doors")
                pg.click(".door[href='#/albums']"); pg.wait_for_selector(".vol", timeout=15000); pg.wait_for_timeout(1500); shot(pg, f"{tag}_{dev}_03-shelves")
                pg.click(".vol[data-id='A008']"); pg.wait_for_selector(".slots", timeout=15000); pg.wait_for_timeout(1500); shot(pg, f"{tag}_{dev}_04-volume-A008")
                if tag == "after":
                    pg.click(".check-toggle"); pg.wait_for_timeout(300)
                    for brush, slot in (("empty", "1986-P"), ("not_applicable", "1987-D"), ("key", "1996-D"), ("empty", "1996-D"), ("filled", "1988-P")):
                        pg.click(f".check-bar [data-brush='{brush}']"); pg.click(f"button.slot[data-slot='{slot}']"); pg.wait_for_timeout(200)
                    pg.evaluate("document.querySelector('#stage').scrollTop = 0"); pg.wait_for_timeout(500); shot(pg, f"{tag}_{dev}_05-volume-checking-top")
                    pg.evaluate("document.querySelector('.album-page').scrollIntoView({block:'start'}); document.querySelector('#stage').scrollTop -= 100"); pg.wait_for_timeout(600); shot(pg, f"{tag}_{dev}_06-volume-checking-holes")
                    st = json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')"))
                    m = st["volumes"]["A008"]["marks"]
                    check(m.get("1986-P", {}).get("state") == "empty" and m.get("1987-D", {}).get("state") == "not_applicable" and m.get("1996-D", {}).get("key") and m.get("1996-D", {}).get("state") == "empty" and m.get("1988-P", {}).get("state") == "filled", f"{dev}: click-through marks saved under classic keys")
                    pg.click(".check-undo"); pg.wait_for_timeout(200); st = json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')"))
                    check("1988-P" not in st["volumes"]["A008"]["marks"], f"{dev}: Undo removes the last mark")
                    pg.click(".check-toggle"); pg.wait_for_timeout(300); pg.evaluate("document.querySelector('#stage').scrollTop = 0"); pg.wait_for_timeout(400); shot(pg, f"{tag}_{dev}_07-volume-done")
                    pg.evaluate("location.hash = '#/albums'"); pg.wait_for_selector(".checks", timeout=15000); pg.wait_for_timeout(800)
                    pg.evaluate("document.querySelector('.checks').scrollIntoView({block:'center'})"); pg.wait_for_timeout(500); shot(pg, f"{tag}_{dev}_08-shelves-checks")
                    with pg.expect_download() as dl: pg.click(".checks .pill >> text=Export the checks")
                    ex = json.load(open(dl.value.path())); check(ex["inventory"]["volumes"]["A008"]["marks"]["1986-P"]["state"] == "empty", f"{dev}: export holds the marks")
                    pg.evaluate("location.hash = '#/'"); pg.wait_for_selector(".doors", timeout=15000); pg.wait_for_timeout(600)
                    pg.click(".door[href='#/lab']"); pg.wait_for_selector(".shoot", timeout=15000); pg.wait_for_timeout(1800); shot(pg, f"{tag}_{dev}_09-shoot-list")
                    pg.evaluate("document.querySelector('.shoot-more').scrollIntoView({block:'center'})"); n0 = pg.evaluate("document.querySelectorAll('.shoot').length"); pg.click(".shoot-more"); pg.wait_for_timeout(500)
                    check(pg.evaluate("document.querySelectorAll('.shoot').length") > n0, f"{dev}: Show more adds the other sides"); shot(pg, f"{tag}_{dev}_10-shoot-other-side")
                    first = pg.evaluate("document.querySelector('.shoot').dataset.id"); pg.click(".shoot .shoot-go"); pg.wait_for_selector(".scan-file", state="attached", timeout=15000); pg.wait_for_timeout(1200)
                    check(pg.evaluate("location.hash").startswith(f"#/scan/{first}/"), f"{dev}: a shoot row's Scan opens the camera for that coin"); shot(pg, f"{tag}_{dev}_11-scan-picked")
                    pg.wait_for_function("!!window.TitanScan", timeout=15000)
                    buf = base64.b64decode(pg.evaluate(PHOTO, True)); pg.set_input_files(".scan-file", files=[{"name": "IMG_0001.jpg", "mimeType": "image/jpeg", "buffer": buf}])
                    pg.wait_for_selector(".scan-checks li", timeout=15000); pg.wait_for_timeout(800)
                    pg.evaluate("document.querySelector('.scan-prev').scrollIntoView({block:'start'}); document.querySelector('#stage').scrollTop -= 80"); pg.wait_for_timeout(500); shot(pg, f"{tag}_{dev}_12-scan-checked")
                    pg.evaluate("document.querySelector('.scan-send').scrollIntoView({block:'center'})"); pg.wait_for_timeout(400); shot(pg, f"{tag}_{dev}_13-scan-send")
                    name = pg.evaluate("document.querySelector('.scan-name').textContent"); pg.click("[data-send=share]"); pg.wait_for_timeout(300); sh = pg.evaluate("window.__shared")
                    check(sh and sh["name"] == name and sh["size"] == len(buf) and name.startswith(first + "_"), f"{dev}: share gets the original photo as {name}")
                    print("  checks shown:", pg.evaluate("[...document.querySelectorAll('.scan-checks li')].map(e=>e.textContent.trim())"))
                    pg.evaluate("location.hash = '#/coin/' + arguments[0]" if False else f"location.hash = '#/coin/{first}'"); pg.wait_for_timeout(1500)
                check(not errs, f"{tag} {dev}: no page errors" + (": " + "; ".join(errs[:3]) if errs else "")); ctx.close()
            # classic Study for comparison (before shot of where the feature lives today)
            ctx = br.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2 if touch else 1); pg = ctx.new_page()
            try:
                pg.goto(A + "index.html?nosplash#study"); pg.wait_for_function("!!window.TitanStudy", timeout=40000); pg.wait_for_timeout(2500); pg.evaluate("TitanStudy.openInventory('A008')"); pg.wait_for_timeout(1500); shot(pg, f"classic_{dev}_study-A008")
            except Exception as e: note(f"classic study shot {dev}: {str(e)[:120]}")
            ctx.close()

        # ---------------- data safety probes (phone)
        def fresh(init=None, routes=()):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, accept_downloads=True); pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            if init: pg.add_init_script(init)
            for pat, how in routes: pg.route(pat, how)
            return ctx, pg, errs
        def vol(pg, id):
            pg.goto(A + f"next.html?nosplash#/albums/{id}"); pg.wait_for_selector(".slots", timeout=20000); pg.wait_for_timeout(500)
        def tap(pg, slot, brush="empty"):
            if pg.evaluate("document.querySelector('.check-toggle').getAttribute('aria-pressed') !== 'true'"): pg.click(".check-toggle")
            pg.click(f".check-bar [data-brush='{brush}']"); pg.click(f"button.slot[data-slot='{slot}']"); pg.wait_for_timeout(200)
        GOOD = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "updated": None, "volumes": {"A003": {"marks": {"2005-P": {"state": "filled"}}, "added": [], "updated": None}, "A008": {"marks": {"1986-P": {"state": "empty"}}, "added": [{"label": "1999 error coin"}], "updated": None}}})
        seed = lambda raw: f"if (!sessionStorage.getItem('seeded')) {{ localStorage.setItem('{KEY}', {json.dumps(raw)}); sessionStorage.setItem('seeded', '1'); }}"
        print("probe: unreadable records are never written over")
        for label, raw in (("not JSON", "{not json"), ("wrong schema", json.dumps({"schema": "other", "version": 1, "volumes": {}})), ("newer version", json.dumps({"schema": "titan-reliquary/album-inventory", "version": 2, "volumes": {"A008": {"marks": {"1986-P": {"state": "empty"}}}}})), ("volumes missing", json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1}))):
            ctx, pg, errs = fresh(seed(raw)); vol(pg, "A008"); tap(pg, "1987-P")
            check(pg.evaluate(f"localStorage.getItem('{KEY}')") == raw, f"{label}: tapping a hole leaves the record byte-equal")
            pg.goto(A + "next.html?nosplash#/albums"); pg.wait_for_selector(".checks", timeout=15000)
            check(pg.evaluate("document.querySelector('.checks .pill').disabled"), f"{label}: Export is off")
            pg.on("dialog", lambda d: d.accept())
            pg.set_input_files(".checks input[type=file]", files=[{"name": "c.json", "mimeType": "application/json", "buffer": GOOD.encode()}]); pg.wait_for_timeout(800)
            check(pg.evaluate(f"localStorage.getItem('{KEY}')") == raw, f"{label}: importing a good file over it leaves the record byte-equal")
            check(not errs, f"{label}: no page errors {errs[:2]}"); ctx.close()
        print("probe: failures while the record is good")
        for label, routes in (("wants.json 500", [("**/data/wants.json*", lambda r: r.fulfill(status=500, body="x"))]),
                              ("wants.json truncated", [("**/data/wants.json*", lambda r: r.fulfill(status=200, body='{"volumes":[', content_type="application/json"))]),
                              ("workshop.js blocked", [("**/next/workshop.js*", lambda r: r.abort())]),
                              ("reshoot.json blocked", [("**/data/reshoot.json*", lambda r: r.abort())])):
            ctx, pg, errs = fresh(seed(GOOD), routes)
            for view in ("#/albums", "#/albums/A008", "#/lab", "#/scan"):
                pg.goto(A + "next.html?nosplash" + view); pg.wait_for_timeout(2500)
                if view == "#/albums/A008" and pg.query_selector(".check-toggle"): tap(pg, "1987-P"); pg.click(".check-undo"); pg.wait_for_timeout(200)
            after = json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')"))
            check(after["volumes"]["A003"]["marks"] == {"2005-P": {"state": "filled"}} and after["volumes"]["A008"]["marks"].get("1986-P") == {"state": "empty"} and after["volumes"]["A008"]["added"] == [{"label": "1999 error coin"}], f"{label}: saved marks intact after visiting every view")
            body = pg.evaluate("document.querySelector('#stage').innerText.slice(0,200)")
            print("   ", label, "scan view says:", body.replace("\n", " | ")[:160])
            check(not errs, f"{label}: no page errors {errs[:2]}"); ctx.close()
        print("probe: storage blocked on write")
        ctx, pg, errs = fresh(seed(GOOD) + " const _s = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === 'tr_study_albums_v1' && sessionStorage.getItem('seeded')) throw new DOMException('full', 'QuotaExceededError'); return _s.call(this, k, v); };")
        vol(pg, "A008"); tap(pg, "1987-P"); said = pg.evaluate("document.querySelector('.check-say').textContent")
        check(json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')"))["volumes"]["A008"]["marks"] == {"1986-P": {"state": "empty"}} and "would not save" in said, f"quota full: nothing changed and it says so ({said})"); ctx.close()
        print("probe: bad import files")
        ctx, pg, errs = fresh(seed(GOOD)); pg.goto(A + "next.html?nosplash#/albums"); pg.wait_for_selector(".checks", timeout=15000)
        mode = {"accept": True, "seen": 0}
        def on_dialog(d):
            mode["seen"] += 1
            (d.accept if mode["accept"] else d.dismiss)()
        pg.on("dialog", on_dialog)
        for label, buf, acc in (("not JSON", b"hello", True), ("wrong schema", json.dumps({"schema": "x", "volumes": {"A008": {}}}).encode(), True), ("unknown albums only", json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": {"Z999": {"marks": {}}}}).encode(), True),
                                ("good file, cancelled", json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": {"A008": {"marks": {}}}}).encode(), False)):
            mode["accept"] = acc; n0 = mode["seen"]
            before = pg.evaluate(f"localStorage.getItem('{KEY}')")
            pg.set_input_files(".checks input[type=file]", files=[{"name": "c.json", "mimeType": "application/json", "buffer": buf}]); pg.wait_for_timeout(800)
            check(pg.evaluate(f"localStorage.getItem('{KEY}')") == before, f"import {label}: record unchanged, {mode['seen'] - n0} confirm asked ({pg.evaluate('document.querySelector(\".checks .q-say\").textContent')})")
        mode["accept"] = True
        pg.set_input_files(".checks input[type=file]", files=[{"name": "c.json", "mimeType": "application/json", "buffer": json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": {"A008": {"marks": {"1990-P": {"state": "filled"}}, "added": []}}}).encode()}]); pg.wait_for_timeout(800)
        st = json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')"))
        check(st["volumes"]["A008"]["marks"] == {"1990-P": {"state": "filled"}} and st["volumes"]["A003"]["marks"] == {"2005-P": {"state": "filled"}}, "import accepted: replaces only the albums in the file, others untouched")
        ctx.close()
        print("probe: classic keeps the new front's marks")
        ctx, pg, errs = fresh(seed(GOOD)); vol(pg, "A003"); tap(pg, "2006-D", "empty")
        cl = ctx.new_page(); cl.goto(A + "index.html?nosplash#study"); cl.wait_for_function("!!window.TitanStudy", timeout=40000); cl.wait_for_timeout(1500)
        seen = cl.evaluate("(() => { const s = TitanStudy.buildVolume('A008').slots.find(x => x.key === '1986-P'); return s ? s.mark : null; })()")
        check(seen == "empty", f"classic Study shows the new front's A008 1986-P mark ({seen})")
        a3 = cl.evaluate("TitanStudy.buildVolume('A003').slots.length"); note(f"classic Study lists {a3} holes in A003, so the new front's A003 marks are kept but not shown there")
        cl.evaluate("(() => { const o = TitanStudy.exportData(); o.inventory.volumes.A009 = { marks: { '1999-P': { state: 'filled' } }, added: [] }; return TitanStudy.importData(o); })()"); cl.wait_for_timeout(300)
        st = json.loads(cl.evaluate(f"localStorage.getItem('{KEY}')"))
        check(st["volumes"]["A003"]["marks"].get("2006-D", {}).get("state") == "empty" and st["volumes"]["A003"]["marks"].get("2005-P") and st["volumes"]["A009"]["marks"].get("1999-P"), "a classic save keeps the new front's marks on holes classic doesn't list")
        cl.close(); ctx.close()
        print("probe: classic open in another tab while marking in the new front")
        ctx = br.new_context(viewport={"width": 390, "height": 844}); setup = ctx.new_page(); setup.goto(A + "robots.txt"); setup.evaluate(f"localStorage.setItem('{KEY}', {json.dumps(GOOD)})"); setup.close()
        cl = ctx.new_page(); cl.goto(A + "index.html?nosplash#study"); cl.wait_for_function("!!window.TitanStudy", timeout=40000); cl.wait_for_timeout(1000)
        pg = ctx.new_page(); pg.goto(A + "next.html?nosplash#/albums/A008"); pg.wait_for_selector(".slots", timeout=20000); pg.wait_for_timeout(500)
        pg.click(".check-toggle"); pg.click(".check-bar [data-brush='empty']"); pg.click("button.slot[data-slot='1990-P']"); pg.wait_for_timeout(200)
        mid = json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')")); print("    after the new front's mark:", mid["volumes"]["A008"]["marks"].get("1990-P"))
        cl.evaluate("TitanStudy.importData({ schema: 'titan-reliquary/album-inventory', version: 1, volumes: { A030: { marks: {}, added: [] } } })"); cl.wait_for_timeout(300)
        st = json.loads(pg.evaluate(f"localStorage.getItem('{KEY}')")); kept = (st["volumes"].get("A008") or {}).get("marks", {}).get("1990-P")
        note("a classic save in a tab opened before the new front's mark: " + ("the mark was kept" if kept else "the new front's mark was LOST (classic saved its older copy)"))
        ctx.close()
        br.close()
    print(f"\nREVIEW PROBES: {len(fails)} FAIL, {len(notes)} notes"); [print("  FAIL", f) for f in fails]; [print("  NOTE", n) for n in notes]
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
