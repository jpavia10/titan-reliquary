#!/usr/bin/env python3
"""Independent check of the DUET-4 review fixes (stand-in reviewer). Lives only on review/duet-4-fixes-check; never merged.
1) classic Study's re-read before each save, with the storage listener switched off (and the same probe on main as a control);
2) the cross-tab refresh both ways; 3) "Ask an AI to read it" on every path (share, cancel, clipboard, no clipboard)."""
import base64, functools, http.server, json, os, socket, sys, threading
from playwright.sync_api import sync_playwright
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
KEY = "tr_study_albums_v1"
fails, notes = [], []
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
NOLISTEN = """(() => { const a = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (t, ...r) { if (t === 'storage') { window.__droppedStorage = (window.__droppedStorage || 0) + 1; return; } return a.call(this, t, ...r); };
  Object.defineProperty(window, 'onstorage', { set() {}, get() { return null; } }); })();"""
PHOTO = r"""() => { const c = document.createElement('canvas'); const W = 1600, H = 1200; c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#1b1b1b'; g.fillRect(0, 0, W, H); let s = 11; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const id = g.getImageData(0, 0, W, H); const d = id.data; const r = 500;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const dx = x - W / 2, dy = y - H / 2; if (dx * dx + dy * dy > r * r) continue; const i = 4 * (y * W + x);
    const v = 130 + Math.floor(rnd() * 100); d[i] = v; d[i + 1] = Math.floor(v * .85); d[i + 2] = Math.floor(v * .55); }
  g.putImageData(id, 0, 0); return c.toDataURL('image/jpeg', .9).split(',')[1]; }"""

def main():
    A, B = serve(os.getcwd()), serve(sys.argv[1])
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=GL)
        def ctxp():
            ctx = br.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True); errs = []
            return ctx, errs
        def page(ctx, errs, init=None, tag=""):
            p = ctx.new_page(); p.on("pageerror", lambda e: errs.append(tag + str(e)[:200]))
            if init: p.add_init_script(init)
            return p
        def classic(ctx, errs, root, vol="A001", init=None):
            c = page(ctx, errs, init, "classic: "); c.goto(root + "index.html?nosplash#study"); c.wait_for_function("!!window.TitanStudy", timeout=40000); c.wait_for_timeout(800)
            c.evaluate(f"TitanStudy.openInventory('{vol}')"); c.wait_for_selector("#study-inv-modal [data-slot]", timeout=15000); return c
        def nxt(ctx, errs, root, vol="A001"):
            p = page(ctx, errs, None, "next: "); p.goto(root + f"next.html?nosplash#/albums/{vol}"); p.wait_for_selector(".slots", timeout=20000); p.wait_for_timeout(400); return p
        def ntap(p, slot, brush="empty"):
            p.wait_for_timeout(500)
            if p.evaluate("document.querySelector('.check-toggle').getAttribute('aria-pressed') !== 'true'"): p.evaluate("document.querySelector('.check-toggle').click()"); p.wait_for_timeout(300)
            p.evaluate(f"document.querySelector(\".check-bar [data-brush='{brush}']\").click()"); p.wait_for_timeout(150)
            p.evaluate(f"document.querySelector(\"button.slot[data-slot='{slot}']\").click()"); p.wait_for_timeout(300)
        def cclick(c, sel): c.evaluate(f"document.querySelector(\"#study-inv-modal {sel}\").click()"); c.wait_for_timeout(250)
        def store(p): return json.loads(p.evaluate(f"localStorage.getItem('{KEY}') || 'null'") or "null")
        def raw(p): return p.evaluate(f"localStorage.getItem('{KEY}')")
        def marks(p, vol="A001"): return ((store(p) or {}).get("volumes", {}).get(vol) or {}).get("marks", {})
        def cseen(c, key, vol="A001"): return c.evaluate(f"(TitanStudy.buildVolume('{vol}').slots.find((x) => x.key === '{key}') || {{}}).mark || null")

        # slot keys both pages name for A001 and A008
        ctx, errs = ctxp(); c = classic(ctx, errs, A); n = nxt(ctx, errs, A)
        ck = c.evaluate("TitanStudy.buildVolume('A001').slots.map((x) => x.key)"); nk = n.evaluate("[...document.querySelectorAll('[data-slot]')].map((b) => b.dataset.slot)")
        K = [k for k in ck if k in nk][:12]; print("shared A001 holes:", K, len(ck), len(nk), ck[:5], nk[:5])
        n.close(); n = nxt(ctx, errs, A, "A008"); n.wait_for_selector("[data-slot='1986-P']"); n8 = n.evaluate("[...document.querySelectorAll('[data-slot]')].map((b) => b.dataset.slot)")
        c8 = c.evaluate("TitanStudy.buildVolume('A008').slots.map((x) => x.key)"); K8 = [k for k in c8 if k in n8][:2]; print("shared A008 holes:", K8); ctx.close()
        assert len(K) >= 10 and K8

        # ---------- 1) re-read before each save, storage listener switched off
        def isolated(root, label):
            print(f"probe 1 ({label}): classic tab opened first, storage listener off, new front marks after; then each classic change")
            res = {}
            for path in ("tap", "undo", "have-all", "add slot", "reset", "import"):
                ctx, errs = ctxp(); c = classic(ctx, errs, root, init=NOLISTEN)
                if path in ("undo", "reset"): cclick(c, f"[data-slot='{K[5]}']")            # a classic change first (Undo needs one; Reset is off with no marks)
                n = nxt(ctx, errs, root); ntap(n, K[0], "empty"); n.close(); n = nxt(ctx, errs, root, "A008"); n.wait_for_selector(f"[data-slot='{K8[0]}']"); ntap(n, K8[0], "not_applicable"); n.close()
                stale = cseen(c, K[0]) is None and c.evaluate("window.__droppedStorage || 0") > 0
                if path == "tap": cclick(c, f"[data-slot='{K[1]}']")
                elif path == "undo": cclick(c, "[data-study-undo]")
                elif path == "have-all": print("   bulk:", c.evaluate("(() => { const b = [...document.querySelectorAll('#study-inv-modal [data-study-bulk]')].find((x) => !x.disabled); if (b) b.click(); return b ? b.dataset.studyBulk : 'none enabled'; })()")); c.wait_for_timeout(300)
                elif path == "add slot": c.evaluate("document.getElementById('study-add-label').value = '1999 probe'"); cclick(c, "[data-study-add='one']")
                elif path == "reset": c.once("dialog", lambda d: (print("   dialog:", d.message[:80]), d.accept())); cclick(c, "[data-study-data='reset']"); c.wait_for_timeout(500)
                elif path == "import":
                    c.once("dialog", lambda d: d.accept())
                    f = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": {"A026": {"marks": {"1989": {"state": "not_applicable"}}, "added": []}}})
                    c.set_input_files("#study-import-file", files=[{"name": "x.json", "mimeType": "application/json", "buffer": f.encode()}]); c.wait_for_timeout(800)
                m1, m8 = marks(c), marks(c, "A008")
                kept8 = m8.get(K8[0], {}).get("state") == "not_applicable"
                kept1 = m1.get(K[0], {}).get("state") == "empty"
                vols = (store(c) or {}).get("volumes", {})
                own = {"tap": lambda: m1.get(K[1], {}).get("state") == "filled", "undo": lambda: K[5] not in m1,
                       "have-all": lambda: len(m1) > 5,
                       "add slot": lambda: any(a.get("label") == "1999 probe" for a in (vols.get("A001", {}).get("added") or [])),
                       "reset": lambda: not m1, "import": lambda: marks(c, "A026").get("1989", {}).get("state") == "not_applicable"}[path]()
                print(f"   {label} {path}: A001 {len(m1)} marks ({sum(1 for v in m1.values() if v.get('state') == 'filled')} filled), {K[0]}={m1.get(K[0])}, A008 {K8[0]}={m8.get(K8[0])}, albums {sorted(vols)}, dialogs {c.evaluate('window.__dlg || 0')}")
                want1 = path == "reset" or kept1      # reset clears A001 on purpose
                res[path] = (stale, want1 and kept8, own)
                if label == "fixes":
                    check(stale, f"{path}: the classic tab did not see the new mark (listener really off)")
                    check(want1 and kept8 and own, f"{path}: the new front's marks survive the classic save ({'A001 ' + K[0] if path != 'reset' else 'reset cleared only A001'}, A008 {K8[0]}), and the classic change landed")
                    if path == "have-all": check(m1.get(K[0], {}).get("state") == "empty", "the bulk button did not turn the new front's 'empty' into 'have'")
                check(not errs, f"{label} {path}: no page errors {errs[:2]}"); ctx.close()
            return res
        fx = isolated(A, "fixes"); mn = isolated(B, "main (control)")
        lost = [p for p, (s, k, o) in mn.items() if not k]
        print(f"   (main now carries the tr300 re-read, so no loss expected) control: the same probe on main loses the new front's marks on {lost} (so probe 1 isolates the re-read)")

        # ---------- 2) the cross-tab refresh, both ways (listener on, fixes)
        print("probe 2: cross-tab refresh both ways")
        ctx, errs = ctxp(); c = classic(ctx, errs, A); n = nxt(ctx, errs, A)
        ntap(n, K[0], "empty"); c.wait_for_timeout(400); r0 = raw(c)
        check(c.evaluate(f"document.querySelector(\"#study-inv-modal [data-slot='{K[0]}']\").className").find("st-empty") >= 0, "an open classic Study redraws the new front's mark without a reload")
        c.wait_for_timeout(600); check(raw(c) == r0, "the refresh itself writes nothing (record byte-equal after the event)")
        cclick(c, f"[data-slot='{K[1]}']"); ntap(n, K[2], "not_applicable"); cclick(c, f"[data-slot='{K[3]}']")
        m = marks(c); check(m.get(K[0], {}).get("state") == "empty" and K[1] in m and m.get(K[2], {}).get("state") == "not_applicable" and K[3] in m,
                            "classic, new front, classic in turn: all four marks kept")
        print("   in turn:", {k: (m.get(k) or {}).get("state") for k in K[:4]})
        ok = True
        for i in range(4, 10):
            if i % 2: cclick(c, f"[data-slot='{K[i]}']")
            else: ntap(n, K[i], "empty")
        m = marks(c); ok = all(k in m for k in K[:10]); check(ok, f"six more taps alternating between the two tabs: all ten holes kept ({len([k for k in K[:10] if k in m])}/10)")
        shown = n.evaluate(f"document.querySelector(\"button.slot[data-slot='{K[1]}']\").className")
        if "filled" not in shown: note(f"the new front has no cross-tab redraw: a classic mark shows there only after reopening the album (no data lost; it re-reads before every save) [{shown}]")
        # undo in classic after the new front changed the same hole
        cclick(c, f"[data-slot='{K[10]}']"); ntap(n, K[10], "not_applicable"); cclick(c, "[data-study-undo]")
        after = marks(c).get(K[10])
        if after is None: note(f"classic Undo after the new front changed the same hole puts back classic's own 'before' and drops the new front's later mark on that hole ({K[10]}); only that hole, only on Undo")
        else: print("   undo after the other tab changed the same hole left:", after)
        check(not errs, f"probe 2: no page errors {errs[:2]}")
        # corrupt / newer / removed records arriving through the event
        for lab, bad in (("not JSON", "{not json"), ("newer version", json.dumps({"schema": "titan-reliquary/album-inventory", "version": 2, "volumes": {}})), ("removed", None)):
            before = cseen(c, K[0])
            n.evaluate(f"localStorage.removeItem('{KEY}')" if bad is None else f"localStorage.setItem('{KEY}', {json.dumps(bad)})"); c.wait_for_timeout(500)
            check(cseen(c, K[0]) == before and before is not None, f"{lab} arriving from the other tab: classic keeps its marks in memory, no empty record")
            check(raw(c) == bad, f"{lab}: classic writes nothing on the event (record left as the other tab wrote it)")
            cclick(c, f"[data-slot='{K[11]}']"); st = store(c) if bad != "{not json" or raw(c) != bad else None
            if st and st.get("version") == 1 and st["volumes"]["A001"]["marks"].get(K[0]):
                note(f"{lab}: classic's next tap saves its last good copy over it (same as before the fixes; nothing lost, and the {lab} record is replaced)")
            # restore a good record for the next round
            cclick(c, f"[data-slot='{K[11]}']")
        check(not errs, f"probe 2 records: no page errors {errs[:2]}"); ctx.close()

        # ---------- 3) Ask an AI to read it
        print("probe 3: Ask an AI to read it")
        R = json.load(open("data/reshoot.json", encoding="utf-8")); x = R["items"][0]; side = x.get("side", "obv")
        def scan(init):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, accept_downloads=True); errs = []; reqs = []
            p = page(ctx, errs, init); p.on("request", lambda r: reqs.append((r.method, r.url)))
            p.goto(A + f"next.html?nosplash#/scan/{x['id']}/{side}"); p.wait_for_selector(".scan-file", state="attached", timeout=20000); p.wait_for_function("!!window.TitanScan", timeout=15000)
            buf = base64.b64decode(p.evaluate(PHOTO)); p.set_input_files(".scan-file", files=[{"name": "IMG_0001.jpg", "mimeType": "image/jpeg", "buffer": buf}])
            p.wait_for_selector(".scan-checks li", timeout=15000); p.wait_for_timeout(400)
            return ctx, p, errs, reqs, buf, p.evaluate("document.querySelector('.scan-name').textContent")
        say = lambda p: p.evaluate("(document.querySelector('.scan-send ~ .q-say, .scan-say, .scan-step .q-say') || {}).textContent || ''")
        SH = "navigator.canShare = () => true; navigator.share = (d) => { window.__shared = { name: d.files[0].name, size: d.files[0].size, text: d.text || '' }; return Promise.resolve(); };"
        # classic's prompt for the same coin
        ctx = br.new_context(viewport={"width": 390, "height": 844}); errs = []; cl = page(ctx, errs, SH); cl.goto(A + "index.html?nosplash#scan"); cl.wait_for_selector("[data-other]", timeout=40000)
        cl.fill("[data-other]", x["id"]); cl.dispatch_event("[data-other]", "change"); cl.wait_for_timeout(700)
        if side == "rev": cl.click("[data-side-set=rev]"); cl.wait_for_timeout(700)
        buf = base64.b64decode(cl.evaluate(PHOTO)); cl.set_input_files("[data-cam]", files=[{"name": "IMG_0001.jpg", "mimeType": "image/jpeg", "buffer": buf}]); cl.wait_for_selector(".sc-checks li", timeout=15000)
        cl.click("[data-send=ai]"); cl.wait_for_timeout(400); CP = cl.evaluate("window.__shared.text"); ctx.close(); print(f"   classic prompt: {len(CP)} characters")
        # a) can share
        ctx, p, errs, reqs, buf, name = scan(SH); p.click("[data-send=ai]"); p.wait_for_timeout(400); sh = p.evaluate("window.__shared")
        check(sh and sh["text"] == CP and sh["name"] == name and sh["size"] == len(buf), "share: the photo goes with classic's prompt, word for word")
        print("   says:", p.evaluate("document.body.innerText").split("Ask an AI")[-1][:200].replace("\n", " | ")); ctx.close()
        # b) share cancelled
        ctx, p, errs, reqs, buf, name = scan("navigator.canShare = () => true; navigator.share = () => Promise.reject(new DOMException('cancel', 'AbortError'));")
        dl = []; p.on("download", lambda d: dl.append(d)); p.click("[data-send=ai]"); p.wait_for_timeout(800)
        txt = p.evaluate("document.querySelector('.scan-say').textContent")
        check(not dl and "Not shared" in txt, "share cancelled: nothing saved, and it says the photo is still only on this phone"); ctx.close()
        # c) no file sharing, clipboard works
        CLIP_OK = "navigator.canShare = () => false; Object.defineProperty(navigator, 'clipboard', { value: { writeText: (t) => { window.__clip = t; return Promise.resolve(); } } });"
        ctx, p, errs, reqs, buf, name = scan(CLIP_OK)
        with p.expect_download() as d: p.click("[data-send=ai]")
        p.wait_for_timeout(400); txt = p.evaluate("document.querySelector('.scan-say').textContent")
        check(d.value.suggested_filename == name and open(d.value.path(), "rb").read() == buf, f"no file sharing: the original photo is saved as {name}")
        check(p.evaluate("window.__clip") == CP, "no file sharing: classic's prompt is on the clipboard, word for word")
        check("copied the reading prompt" in txt and p.evaluate("document.querySelector('.scan-prompt').hidden"), "it says the prompt was copied, and the prompt box stays hidden")
        sent = [r for r in reqs if not r[1].startswith(("blob:", "data:")) and (r[0] != "GET" or not r[1].startswith(A))]
        check(not sent, f"nothing sent anywhere {sent[:3]}"); check(not errs, f"clipboard path: no page errors {errs[:2]}"); ctx.close()
        # d) no file sharing, clipboard refused (and none at all)
        for lab, init in (("clipboard refused", "navigator.canShare = () => false; Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new DOMException('no', 'NotAllowedError')) } });"),
                          ("no clipboard, no share", "Object.defineProperty(navigator, 'canShare', { value: undefined }); Object.defineProperty(navigator, 'clipboard', { value: undefined });")):
            ctx, p, errs, reqs, buf, name = scan(init)
            with p.expect_download() as d: p.click("[data-send=ai]")
            p.wait_for_timeout(400); txt = p.evaluate("document.querySelector('.scan-say').textContent")
            pre = p.evaluate("(() => { const e = document.querySelector('.scan-prompt'); return { hidden: e.hidden, text: e.textContent, vis: e.getBoundingClientRect().height > 20 }; })()")
            check(d.value.suggested_filename == name, f"{lab}: the photo is saved as {name}")
            check(not pre["hidden"] and pre["vis"] and pre["text"] == CP, f"{lab}: classic's prompt is shown on the page to copy by hand, word for word")
            check("couldn't be copied" in txt, f"{lab}: it says so ({txt[-140:]!r})")
            check(not errs, f"{lab}: no page errors {errs[:2]}")
            if lab == "clipboard refused":
                p.evaluate("document.querySelector('.scan-prompt').scrollIntoView({block:'center'})"); p.wait_for_timeout(300); p.screenshot(path="prompt-shown.jpg", type="jpeg", quality=70)
                b = base64.b64encode(open("prompt-shown.jpg", "rb").read()).decode()
                for i in range(0, len(b), 4000): print(f"SHOT prompt-shown {i // 4000} {b[i:i + 4000]}")
                print("SHOTEND prompt-shown", flush=True)
            ctx.close()
        br.close()
    print(f"\n{len(fails)} FAIL, {len(notes)} notes"); [print("FAIL:", f) for f in fails]; [print("NOTE:", n) for n in notes]
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
