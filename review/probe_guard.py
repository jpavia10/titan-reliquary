#!/usr/bin/env python3
"""Independent check of the classic Study guard (stand-in reviewer). Lives only on review/study-guard-check; never merged."""
import functools, http.server, json, os, socket, sys, threading
from playwright.sync_api import sync_playwright
GL = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
KEY = "tr_study_albums_v1"; fails, notes = [], []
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
NOLISTEN = """(() => { const a = EventTarget.prototype.addEventListener; EventTarget.prototype.addEventListener = function (t, ...r) { if (t === 'storage') return; return a.call(this, t, ...r); }; })();"""
TOASTS = "window.__toasts = []; Object.defineProperty(window, 'showToast', { configurable: true, get() { return (m) => window.__toasts.push(String(m)); }, set(v) {} });"
GOOD = lambda marks: json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "updated": None, "volumes": {"A001": {"marks": marks, "added": [], "updated": None}, "A008": {"marks": {"1986-P": {"state": "not_applicable"}}, "added": [], "updated": None}}})
BAD = {"not JSON": "{not json", "newer version": json.dumps({"schema": "titan-reliquary/album-inventory", "version": 2, "volumes": {"A001": {"marks": {"1950": {"state": "filled"}}}}}),
       "wrong schema": json.dumps({"schema": "other", "version": 1, "volumes": {}}), "volumes an array": json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": []}),
       "null": "null", "empty string": ""}

def main():
    A, B = serve(os.getcwd()), serve(sys.argv[1])
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=GL)
        def open_classic(root, seed=None, init=""):
            ctx = br.new_context(viewport={"width": 1440, "height": 900}); errs = []
            if seed is not None:
                s = ctx.new_page(); s.goto(root + "robots.txt"); s.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, seed]); s.close()
            c = ctx.new_page(); c.on("pageerror", lambda e: errs.append(str(e)[:200])); c.on("dialog", lambda d: d.accept()); c.add_init_script(TOASTS + init)
            c.goto(root + "index.html?nosplash#study"); c.wait_for_function("!!window.TitanStudy", timeout=40000); c.wait_for_timeout(600)
            c.evaluate("TitanStudy.openInventory('A001')"); c.wait_for_selector("#study-inv-modal [data-slot='1941']", timeout=15000)
            return ctx, c, errs
        def other(ctx, root):
            p = ctx.new_page(); p.goto(root + "robots.txt"); return p
        cl = lambda c, sel: (c.evaluate(f"document.querySelector(\"#study-inv-modal {sel}\").click()"), c.wait_for_timeout(250))
        raw = lambda p: p.evaluate(f"localStorage.getItem('{KEY}')")
        said = lambda c: c.evaluate("window.__toasts.join(' | ')")
        def act(c, path):
            if path == "tap": cl(c, "[data-slot='1942']")
            elif path == "undo": cl(c, "[data-study-undo]")
            elif path == "bulk": c.evaluate("(() => { const b = [...document.querySelectorAll('#study-inv-modal [data-study-bulk]')].find((x) => !x.disabled); if (b) b.click(); })()"); c.wait_for_timeout(250)
            elif path == "add slot": c.evaluate("document.getElementById('study-add-label').value = '1999 probe'"); cl(c, "[data-study-add='one']")
            elif path == "reset": cl(c, "[data-study-data='reset']")
            elif path == "import":
                f = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": {"A026": {"marks": {"1989": {"state": "not_applicable"}}, "added": []}}})
                c.set_input_files("#study-import-file", files=[{"name": "x.json", "mimeType": "application/json", "buffer": f.encode()}]); c.wait_for_timeout(700)

        print("1) a record classic can't read when the page opens")
        for lab, bad in BAD.items():
            for root, tag in ((A, "fix"), (B, "main")):
                ctx, c, errs = open_classic(root, bad); cl(c, "[data-slot='1942']"); r = raw(c)
                if tag == "fix":
                    if lab == "empty string": print(f"   empty string at load: after a tap the record is {str(r)[:60]!r}; said {said(c)[:80]!r}")
                    else: check(r == bad and "can't be read" in said(c), f"{lab}: left byte-equal after a tap, and it says so ({said(c)[:70]})")
                else: print(f"   main, {lab}: after a tap the record is {'unchanged' if r == bad else 'REPLACED'}")
                check(not errs, f"{tag} {lab}: no page errors {errs[:2]}"); ctx.close()

        print("2) the record becomes unreadable after the page opened, every change, listener on and off")
        for listen in (True, False):
            for path in ("tap", "undo", "bulk", "add slot", "reset", "import"):
                for lab in ("not JSON", "newer version"):
                    ctx, c, errs = open_classic(A, GOOD({"1941": {"state": "empty"}}), "" if listen else NOLISTEN)
                    cl(c, "[data-slot='1943']")    # a classic change first (Undo needs one; Reset is off with no marks)
                    o = other(ctx, A); o.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, BAD[lab]]); c.wait_for_timeout(300)
                    act(c, path); r = raw(o)
                    check(r == BAD[lab] and "can't be read" in said(c), f"{'listener on' if listen else 'listener off'}, {path}, {lab}: left byte-equal and it says so")
                    check(not errs, f"no page errors {errs[:2]}"); ctx.close()

        print("3) back to readable: classic picks up the good record and saves onto it")
        ctx, c, errs = open_classic(A, "{not json"); cl(c, "[data-slot='1942']")
        o = other(ctx, A); o.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, GOOD({"1944": {"state": "filled"}})]); c.wait_for_timeout(300)
        cl(c, "[data-slot='1945']"); m = json.loads(raw(o))["volumes"]["A001"]["marks"]
        check("1944" in m and "1945" in m and "1942" not in m and json.loads(raw(o))["volumes"].get("A008"), f"after the record is readable again a tap saves onto it, keeping its marks ({sorted(m)})")
        check(not errs, f"no page errors {errs[:2]}"); ctx.close()

        print("4) removed elsewhere stays removed, listener on and off; a failed save keeps its marks")
        for listen in (True, False):
            ctx, c, errs = open_classic(A, GOOD({"1941": {"state": "empty"}}), "" if listen else NOLISTEN); cl(c, "[data-slot='1943']")
            o = other(ctx, A); o.evaluate(f"localStorage.removeItem('{KEY}')"); c.wait_for_timeout(300); cl(c, "[data-slot='1947']")
            v = json.loads(raw(o))["volumes"]; check(sorted(v.get("A001", {}).get("marks", {})) == ["1947"] and "A008" not in v, f"{'listener on' if listen else 'listener off'}: only the new mark is saved ({sorted(v.get('A001', {}).get('marks', {}))}, albums {sorted(v)})")
            ctx.close()
        ctx, c, errs = open_classic(A, None)
        c.evaluate("(() => { window.__set = Storage.prototype.setItem; Storage.prototype.setItem = function () { throw new DOMException('full', 'QuotaExceededError'); }; return null; })()")
        cl(c, "[data-slot='1941']"); full = said(c)
        c.evaluate("(() => { Storage.prototype.setItem = window.__set; return null; })()"); cl(c, "[data-slot='1942']")
        m = json.loads(raw(c) or "{}").get("volumes", {}).get("A001", {}).get("marks", {})
        check("Could not save" in full and "1941" in m and "1942" in m, f"a save that failed is kept in memory and saved with the next change ({sorted(m)})")
        ctx.close()

        print("5) the open case: reading throws while writing still works")
        ctx, c, errs = open_classic(A, GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}}), "")
        o = other(ctx, A); before = GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}, "1948": {"state": "filled"}})
        o.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, before]); c.wait_for_timeout(300)
        c.evaluate("(() => { window.__get = Storage.prototype.getItem; Storage.prototype.getItem = function () { throw new DOMException('denied', 'SecurityError'); }; return null; })()")
        o2 = other(ctx, A); o2.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}, "1948": {"state": "filled"}, "1949": {"state": "filled"}})])
        c.wait_for_timeout(300); cl(c, "[data-slot='1942']"); c.evaluate("(() => { Storage.prototype.getItem = window.__get; return null; })()")
        m = json.loads(raw(c))["volumes"]["A001"]["marks"]
        if "1949" not in m: note(f"read throws, write works: classic saves its copy over a mark saved meanwhile (1949 lost; now {sorted(m)}); this is the case ChatGPT left open")
        else: check(True, "read throws: nothing lost")
        ctx.close(); br.close()
    print(f"\n{len(fails)} FAIL, {len(notes)} notes"); [print("FAIL:", f) for f in fails]; [print("NOTE:", n) for n in notes]
    return 1 if fails else 0
if __name__ == "__main__":
    sys.exit(main())
