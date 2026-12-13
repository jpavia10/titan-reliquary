#!/usr/bin/env python3
"""Independent DUET-4b review (stand-in reviewer). Lives only on review/duet-4b-check; never merged.
Screenshots before/after on phone and desktop, the shared Lab session both ways, export ZIP contents vs classic, uploads, collection data."""
import base64, functools, hashlib, http.server, io, json, os, socket, sys, threading, zipfile
from playwright.sync_api import sync_playwright
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
LS = "tr_lab_session_v1"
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
OUT = "review-shots"; os.makedirs(OUT, exist_ok=True)
def shot(pg, name, full=False):
    p = os.path.join(OUT, name + ".jpg"); pg.screenshot(path=p, type="jpeg", quality=70, full_page=full); print("  shot " + name, flush=True)
    b = base64.b64encode(open(p, "rb").read()).decode()
    for i in range(0, len(b), 4000): print(f"SHOT {name} {i // 4000} {b[i:i + 4000]}")
    print(f"SHOTEND {name}", flush=True)
PHOTO = r"""(seed) => { const c = document.createElement('canvas'); const W = 1600, H = 1200; c.width = W; c.height = H; const g = c.getContext('2d');
  g.fillStyle = '#e8e8e4'; g.fillRect(0, 0, W, H); let s = seed; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  g.fillStyle = '#f6f6f2'; g.fillRect(400, 200, 800, 800);
  const id = g.getImageData(0, 0, W, H); const d = id.data; const r = 300;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const dx = x - W / 2, dy = y - 600, q = dx * dx + dy * dy; if (q > r * r) continue; const i = 4 * (y * W + x);
    const v = 110 + Math.floor(rnd() * 90) + ((x >> 3) % 2) * 20; d[i] = v; d[i + 1] = Math.floor(v * .82); d[i + 2] = Math.floor(v * .5); }
  g.putImageData(id, 0, 0); g.fillStyle = '#222'; g.font = '40px sans-serif'; g.fillText('PROBE ' + seed, 520, 1120); return c.toDataURL('image/jpeg', .92).split(',')[1]; }"""

def main():
    A, B = serve(os.getcwd()), serve(sys.argv[1])
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=GL)
        reqs = []
        def ctxn(phone=False, init=None):
            ctx = br.new_context(viewport={"width": 390, "height": 844} if phone else {"width": 1440, "height": 900}, has_touch=phone, is_mobile=phone,
                                 device_scale_factor=2 if phone else 1, accept_downloads=True)
            ctx.add_init_script("localStorage.getItem('tr_atmo_v1') || localStorage.setItem('tr_atmo_v1', 'afterhours');" + (init or ""))
            ctx.on("request", lambda r: reqs.append((r.method, r.url)))
            return ctx
        def pg_(ctx, errs, tag):
            p = ctx.new_page(); p.on("pageerror", lambda e: errs.append(tag + ": " + str(e)[:200])); p.on("dialog", lambda d: d.accept()); return p
        wreqs = []
        def ws(ctx, errs, root):
            p = pg_(ctx, errs, "workspace"); p.on("request", lambda r: wreqs.append((r.method, r.url))); p.goto(root + "next.html?nosplash#/workspace"); p.wait_for_selector("#lab-ws .lx-nav", timeout=40000); p.wait_for_timeout(800); return p
        def classic(ctx, errs, root, lab=True):
            p = pg_(ctx, errs, "classic"); p.goto(root + "index.html?nosplash" + ("#lab" if lab else "#hall")); p.wait_for_function("!!window.TitanLab", timeout=40000)
            if lab: p.wait_for_selector("#lab-ws .lx-nav", timeout=40000)
            p.wait_for_timeout(800); return p
        def photo(p, seed): return base64.b64decode(p.evaluate(PHOTO, seed))
        def add(p, names):
            files = [{"name": n, "mimeType": "image/jpeg", "buffer": photo(p, 7 + i * 13 + len(n))} for i, n in enumerate(names)]
            p.set_input_files("#lx-file", files=files)
            p.wait_for_function(f"(() => {{ const S = TitanLab._state(); return {json.dumps(names)}.every((n) => Object.values(S.images).some((im) => im.name === n && (im.overall || im.error))); }})()", timeout=60000)
            p.wait_for_timeout(600)
        def mem(p): return p.evaluate("(() => { const S = TitanLab._state(); return S.order.map((id) => S.images[id]).filter(Boolean).map((im) => [im.name, im.scan || null, im.side || null, im.overall || im.error || null]); })()")
        def stored(p):
            s = p.evaluate(f"localStorage.getItem('{LS}')"); d = json.loads(s) if s else {"images": {}, "order": []}
            return sorted(im.get("name") for im in d.get("images", {}).values())
        def blobs(p): return p.evaluate("""new Promise((res) => { const r = indexedDB.open('titan-lab', 1); r.onsuccess = () => { const db = r.result; const t = db.transaction('blobs'); const q = t.objectStore('blobs').getAllKeys(); q.onsuccess = () => res(q.result.filter((k) => String(k).startsWith('b:')).length); q.onerror = () => res(-1); }; r.onerror = () => res(-1); })""")

        # ---------------- screenshots, before (main) and after (branch), phone and desktop
        if not os.environ.get("PROBES_ONLY"):
            for dev, phone in (("phone", True), ("desktop", False)):
                for tag, root in (("before", B), ("after", A)):
                    ctx = ctxn(phone); errs = []; p = pg_(ctx, errs, tag)
                    p.goto(root + "next.html?nosplash#/lab"); p.wait_for_selector(".shoot", timeout=30000); p.wait_for_timeout(1500)
                    p.evaluate("[...document.querySelectorAll('.view a.door')].pop().scrollIntoView({block:'center'})"); p.wait_for_timeout(600); shot(p, f"{tag}_{dev}_01-shoot-list-door")
                    if tag == "after":
                        p.evaluate("[...document.querySelectorAll('.view a.door')].pop().click()"); p.wait_for_selector("#lab-ws .lx-nav", timeout=40000); p.wait_for_timeout(1500)
                        check(p.evaluate("location.hash") == "#/workspace", f"{dev}: the shoot list's door opens the workspace in the new front")
                        p.evaluate("document.querySelector('#stage').scrollTop = 0"); p.wait_for_timeout(400); shot(p, f"{tag}_{dev}_02-workspace-top")
                        p.evaluate("document.getElementById('lx-board').scrollIntoView({block:'start'})"); p.wait_for_timeout(500); shot(p, f"{tag}_{dev}_03-status-board")
                        add(p, ["C001_front.jpg", "C001_back.jpg"])
                        p.evaluate("document.getElementById('lx-intake').scrollIntoView({block:'start'})"); p.wait_for_timeout(600); shot(p, f"{tag}_{dev}_04-intake-two-scans")
                        p.evaluate("(document.querySelector('#lx-tray [data-id], #lx-tray button') || {}).click && document.querySelector('#lx-tray [data-id], #lx-tray button').click()"); p.wait_for_timeout(1500)
                        p.evaluate("document.getElementById('lx-inspect').scrollIntoView({block:'start'})"); p.wait_for_timeout(700); shot(p, f"{tag}_{dev}_05-inspector")
                        p.evaluate("document.getElementById('lx-export').scrollIntoView({block:'start'})"); p.wait_for_timeout(500); shot(p, f"{tag}_{dev}_06-export")
                        p.evaluate("document.getElementById('lab-bench').scrollIntoView({block:'start'})"); p.wait_for_timeout(800); shot(p, f"{tag}_{dev}_07-bench")
                    c = classic(ctx, errs, root); c.evaluate("document.getElementById('lab-ws').scrollIntoView({block:'start'})"); c.wait_for_timeout(1200); shot(c, f"{tag}_{dev}_08-classic-lab")
                    if tag == "after": check(len(mem(c)) == 2, f"{dev}: classic Lab, opened after, shows the workspace's two scans ({mem(c)})")
                    check(not errs, f"{tag} {dev}: no page errors {errs[:3]}"); ctx.close()

        # ---------------- 1) classic Lab the same: same engine file, same results on main and branch
        print("probe 1: classic Lab on main and on the branch")
        res = {}
        for tag, root in (("main", B), ("branch", A)):
            ctx = ctxn(); errs = []; c = classic(ctx, errs, root); add(c, ["C001_front.jpg", "C001_back.jpg", "C002_front.jpg"]); res[tag] = mem(c)
            res[tag + "_m"] = c.evaluate("TitanLab._manifest().then((m) => ({ coins: m.coins.length, scans: (m.coins || []).map((x) => [x.scan || x.ser, Object.keys(x.sides || x.images || {}).length]) }))")
            check(not errs, f"classic Lab {tag}: no page errors {errs[:2]}"); ctx.close()
        print("   main:", res["main"], res["main_m"]); print("   branch:", res["branch"], res["branch_m"])
        check(res["main"] == res["branch"] and res["main_m"] == res["branch_m"], "classic Lab gives the same pairings, checks and manifest on main and on the branch")

        # ---------------- 2) one session, in turn (no tab open at the same time)
        print("probe 2: one session between the two, in turn")
        ctx = ctxn(); errs = []; reqs.clear()
        vault0 = None
        w = ws(ctx, errs, A); vault0 = w.evaluate("JSON.stringify(window.vault).length + ':' + (window.vault.flips || []).length")
        keys0 = w.evaluate("Object.keys(localStorage).sort()")
        add(w, ["C001_front.jpg", "C001_back.jpg"]); wm = mem(w)
        keysw = w.evaluate("Object.keys(localStorage).sort()"); print("   keys the workspace page wrote:", sorted(set(keysw) - set(keys0)))
        check(set(keysw) - set(keys0) <= {LS, "tr_lab_bench_v1"}, "the workspace writes only the Lab's own saved session (and bench settings)"); w.close()
        c = classic(ctx, errs, A); check(mem(c) == wm, f"classic opened afterwards shows the workspace's scans, pairs and checks ({mem(c)})")
        add(c, ["C002_front.jpg"]); c.close()
        w = ws(ctx, errs, A); check(len(mem(w)) == 3 and blobs(w) == 3, f"the workspace opened afterwards shows classic's scan too ({len(mem(w))} scans, {blobs(w)} photos stored)")
        check(w.evaluate("JSON.stringify(window.vault).length + ':' + (window.vault.flips || []).length") == vault0, f"the ledger in memory is untouched ({vault0})")
        keys1 = w.evaluate("Object.keys(localStorage).sort()"); print("   new storage keys:", sorted(set(keys1) - set(keys0)))
        # export: ZIP and manifest from both
        print("probe 3: the exported session, workspace vs classic")
        def export(p):
            p.evaluate("document.getElementById('lx-export').scrollIntoView()"); p.wait_for_timeout(300)
            with p.expect_download(timeout=90000) as d: p.evaluate("document.getElementById('lx-exp-zip').click()")
            z = zipfile.ZipFile(io.BytesIO(open(d.value.path(), "rb").read())); names = sorted(z.namelist()); man = json.loads(z.read("manifest.json"))
            with p.expect_download() as d2: p.evaluate("document.getElementById('lx-exp-json').click()")
            mj = json.load(open(d2.value.path()))
            return d.value.suggested_filename, names, man, mj, {n: hashlib.sha256(z.read(n)).hexdigest()[:12] for n in names if n != "manifest.json"}
        wz = export(w); w.close(); c = classic(ctx, errs, A); cz = export(c)
        print("   workspace ZIP:", wz[0], wz[1]); print("   classic ZIP:", cz[0], cz[1])
        strip = lambda m: json.loads(json.dumps(m).replace(m.get("generated_at", "@@") or "@@", "T"))
        def norm(m): m = dict(m); [m.pop(k, None) for k in ("generated_at", "generated", "exported_at", "app_build")]; return m
        check(wz[1] == cz[1] and len(wz[1]) > 1, f"the ZIP holds the same files from either page ({len(wz[1])} files)")
        check(wz[4] == cz[4], "every crop in it is byte-identical between the two pages")
        check(norm(wz[2]) == norm(cz[2]) and norm(wz[3]) == norm(wz[2]), "the manifest is the same from either page (apart from its time), and the ZIP's manifest equals the .json download")
        print("   manifest keys:", sorted(wz[2].keys()), "coins:", [(x.get("scan") or x.get("ser")) for x in wz[2].get("coins", [])])
        out = [r for r in wreqs if r[0] != "GET" or not (r[1].startswith(A) or r[1].startswith(("blob:", "data:")))]
        check(not out, f"the workspace page sends nothing anywhere: drop, checks, crops and export make only same-site GETs ({len(wreqs)} requests) {out[:3]}")
        print("   classic page's own outside requests (metal prices, as before):", sorted({r[1].split('?')[0] for r in reqs if not r[1].startswith((A, 'blob:', 'data:'))})[:4])
        check(not errs, f"probes 2-3: no page errors {errs[:3]}"); ctx.close()

        # ---------------- 4) both open at the same time, either way
        print("probe 4: both open at once")
        def both(root_c, root_w, label, first):
            ctx = ctxn(); errs = []
            if first == "classic":
                c = classic(ctx, errs, root_c, lab=False)          # a classic tab open on another page; the Lab engine loads with it
                w = ws(ctx, errs, root_w) if root_w else classic(ctx, errs, root_c)
                add(w, ["C001_front.jpg", "C001_back.jpg"])
                c.evaluate("location.hash = '#lab'"); c.wait_for_selector("#lab-ws .lx-nav", timeout=30000); c.wait_for_timeout(600)
                seen = len(mem(c)); add(c, ["C002_front.jpg"])
            else:
                w = ws(ctx, errs, root_w); c = classic(ctx, errs, root_c)
                add(c, ["C002_front.jpg"]); seen = len(mem(w)); add(w, ["C001_front.jpg", "C001_back.jpg"])
            c.wait_for_timeout(500); st = stored(c); nb = blobs(c)
            print(f"   {label}: the later page saw {seen} earlier scans; saved session lists {st}; photos stored {nb}")
            check(not errs, f"{label}: no page errors {errs[:2]}"); ctx.close()
            return st, nb
        s1 = both(A, A, "classic tab first, workspace adds two, then classic adds one", "classic")
        s2 = both(A, A, "workspace first, classic adds one, then workspace adds two", "workspace")
        s0 = both(B, None, "control on main: two classic tabs, same steps", "classic")
        for lab_, (st, nb) in (("classic first", s1), ("workspace first", s2)):
            if len(st) < 3: note(f"{lab_}: the saved session keeps {len(st)} of 3 scans; the page that saves last writes its older copy over the other page's scans ({nb} photos still stored, now unlisted)")
            else: check(True, f"{lab_}: all three scans kept")
        if len(s0[0]) < 3: print(f"   control: two classic tabs on main lose the same way ({len(s0[0])} of 3), so the engine did this before DUET-4b")
        # clear in one page while the other is open
        ctx = ctxn(); errs = []; w = ws(ctx, errs, A); add(w, ["C001_front.jpg", "C001_back.jpg"]); c = classic(ctx, errs, A)
        c.evaluate("document.querySelector('#lx-export details.lx-clear').open = true"); c.evaluate("document.getElementById('lx-clear').click()"); c.wait_for_timeout(800)
        w.evaluate("document.getElementById('lx-export').scrollIntoView()"); add(w, ["C003_front.jpg"]); w.wait_for_timeout(500)
        st, nb = stored(w), blobs(w); print(f"   clear in classic, then the open workspace adds a scan: saved session {st}, photos stored {nb}")
        if len(st) > nb: note(f"after Clear in one page, the other open page's next save lists {len(st)} scans with only {nb} photos left (the cleared ones come back as broken entries)")
        check(not errs, f"clear probe: no page errors {errs[:2]}"); ctx.close()
        br.close()
    print(f"\n{len(fails)} FAIL, {len(notes)} notes"); [print("FAIL:", f) for f in fails]; [print("NOTE:", n) for n in notes]
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
