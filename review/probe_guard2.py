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


GETTHROW = "(() => { window.__get = Storage.prototype.getItem; Storage.prototype.getItem = function () { throw new DOMException('denied', 'SecurityError'); }; return null; })()"
GETBACK = "(() => { Storage.prototype.getItem = window.__get; return null; })()"
SETTHROW = "(() => { window.__set = Storage.prototype.setItem; Storage.prototype.setItem = function () { throw new DOMException('full', 'QuotaExceededError'); }; return null; })()"
SETBACK = "(() => { Storage.prototype.setItem = window.__set; return null; })()"
COUNT = "(() => { window.__writes = 0; const s = Storage.prototype.setItem; Storage.prototype.setItem = function (k, ...r) { if (k === 'tr_study_albums_v1') window.__writes++; return s.call(this, k, ...r); }; })();"
FAILSAY = "couldn't be read just now"; HELDSAY = "can't be read by this page"

def main():
    A = serve(os.getcwd())
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=GL)
        def open_classic(seed=None, init=""):
            ctx = br.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True); errs = []
            if seed is not None:
                s = ctx.new_page(); s.goto(A + "robots.txt"); s.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, seed]); s.close()
            c = ctx.new_page(); c.on("pageerror", lambda e: errs.append(str(e)[:200])); c.on("dialog", lambda d: d.accept()); c.add_init_script(TOASTS + COUNT + init)
            c.goto(A + "index.html?nosplash#study"); c.wait_for_function("!!window.TitanStudy", timeout=40000); c.wait_for_timeout(600)
            return ctx, c, errs
        def inv(c, vol="A001"):
            c.evaluate(f"TitanStudy.openInventory('{vol}')"); c.wait_for_selector("#study-inv-modal [data-study-data]", timeout=15000)
        other = lambda ctx: (lambda p: (p.goto(A + "robots.txt"), p)[1])(ctx.new_page())
        cl = lambda c, sel: (c.evaluate(f"document.querySelector(\"#study-inv-modal {sel}\").click()"), c.wait_for_timeout(300))
        raw = lambda p: p.evaluate(f"localStorage.getItem('{KEY}')")
        put = lambda p, v: p.evaluate("([k, v]) => localStorage.setItem(k, v)", [KEY, v])
        said = lambda c: c.evaluate("window.__toasts.join(' | ')")
        clear = lambda c: c.evaluate("window.__toasts.length = 0")
        writes = lambda c: c.evaluate("window.__writes")
        marks = lambda p, vol="A001": sorted(json.loads(raw(p))["volumes"].get(vol, {}).get("marks", {}))
        S0 = GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}})

        print("1) reading throws while writing works (ChatGPT case 1), listener on and off")
        for init in ("", NOLISTEN):
            lab = "listener on" if not init else "listener off"
            ctx, c, errs = open_classic(S0, init); inv(c); o = other(ctx)
            mid = GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}, "1949": {"state": "filled"}}); put(o, mid); c.wait_for_timeout(300)
            c.evaluate(GETTHROW); clear(c); w0 = writes(c)
            for path in ("[data-slot='1942']", "[data-study-undo]", "[data-study-data='reset']"):
                cl(c, path)
            c.evaluate("(() => { const b = [...document.querySelectorAll('#study-inv-modal [data-study-bulk]')].find((x) => !x.disabled); if (b) b.click(); })()"); c.wait_for_timeout(300)
            f = json.dumps({"schema": "titan-reliquary/album-inventory", "version": 1, "volumes": {"A026": {"marks": {"1989": {"state": "not_applicable"}}, "added": []}}})
            c.set_input_files("#study-import-file", files=[{"name": "x.json", "mimeType": "application/json", "buffer": f.encode()}]); c.wait_for_timeout(600)
            check(writes(c) == w0, f"{lab}: tap, undo, clear, bulk and import write nothing while reads throw ({writes(c) - w0} writes)")
            c.evaluate(GETBACK)
            check(raw(o) == mid, f"{lab}: the saved bytes are exactly as the other tab left them, mark 1949 kept (case 4)")
            check(FAILSAY in said(c), f"{lab}: it says the checks couldn't be read just now (case 5): {said(c)[:110]!r}")
            check(not errs, f"{lab}: no page errors {errs[:2]}"); ctx.close()

        print("2) a read that fails, then storage recovers (case 2)")
        # failing at load: seed, then load with getItem throwing for the page only
        ctx, c, errs = open_classic(S0, "(() => { window.__get = Storage.prototype.getItem; Storage.prototype.getItem = function () { throw new DOMException('denied', 'SecurityError'); }; })();")
        inv(c); o = other(ctx); clear(c); cl(c, "[data-slot='1942']")
        check(raw(o) == S0 and writes(c) == 0 and FAILSAY in said(c), f"read fails at load: a tap writes nothing and says so ({said(c)[:80]!r})")
        put(o, GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}, "1950": {"state": "filled"}})); c.wait_for_timeout(300)
        c.evaluate(GETBACK); clear(c); cl(c, "[data-slot='1945']")
        check(marks(o) == ["1941", "1944", "1945", "1950"] and json.loads(raw(o))["volumes"].get("A008"), f"once reads work again the next change lands on top of everything saved ({marks(o)})")
        check(not said(c), f"and nothing alarming is said then ({said(c)[:60]!r})"); check(not errs, f"no page errors {errs[:2]}"); ctx.close()
        ctx, c, errs = open_classic(S0); inv(c); o = other(ctx)
        c.evaluate(GETTHROW); cl(c, "[data-slot='1942']"); c.evaluate(GETBACK); cl(c, "[data-slot='1943']")
        check(marks(o) == ["1941", "1943", "1944"], f"a failed read in the middle: the refused change is not made, the next one saves ({marks(o)})"); ctx.close()

        print("3) empty string versus absent (case 3)")
        ctx, c, errs = open_classic(""); inv(c); o = other(ctx); cl(c, "[data-slot='1942']")
        check(raw(o) == "" and writes(c) == 0 and HELDSAY in said(c), f"empty at load: left as an empty string, nothing written, and it says so ({said(c)[:60]!r})")
        ctx.close()
        ctx, c, errs = open_classic(S0); inv(c); o = other(ctx); put(o, ""); c.wait_for_timeout(300); clear(c); w0 = writes(c); cl(c, "[data-slot='1942']")
        check(raw(o) == "" and writes(c) == w0 and HELDSAY in said(c), "emptied after open: left empty and it says so"); ctx.close()
        ctx, c, errs = open_classic(None); inv(c); o = other(ctx); cl(c, "[data-slot='1942']")
        check(raw(o) is not None and marks(o) == ["1942"] and not said(c), f"truly absent: a fresh record starts with just the new mark ({marks(o) if raw(o) else None})"); ctx.close()

        print("4) failed saves: retried when nothing changed, set aside for download when it did")
        for init in ("", NOLISTEN):
            lab = "listener on" if not init else "listener off"
            ctx, c, errs = open_classic(S0, init); inv(c); o = other(ctx)
            c.evaluate(SETTHROW); cl(c, "[data-slot='1946']"); c.evaluate(SETBACK)
            check(raw(o) == S0, f"{lab}: the failed save left the record as it was")
            cl(c, "[data-slot='1947']")
            check(marks(o) == ["1941", "1944", "1946", "1947"], f"{lab}: nothing changed elsewhere, so the next change saves both ({marks(o)})")
            check(not c.query_selector("#study-inv-modal [data-study-data='recovery']"), f"{lab}: no download button then")
            c.evaluate(SETTHROW); clear(c); cl(c, "[data-slot='1948']"); c.evaluate(SETBACK)
            elsewhere = GOOD({"1941": {"state": "empty"}, "1944": {"state": "filled"}, "1946": {"state": "filled"}, "1947": {"state": "filled"}, "1960": {"state": "filled"}})
            put(o, elsewhere); c.wait_for_timeout(400); cl(c, "[data-slot='1951']")
            m = marks(o)
            check("1960" in m and "1951" in m and "1948" not in m, f"{lab}: changed elsewhere: the saved record wins, the new change lands on it, the unsaved one stays out ({m})")
            check("Download unsaved checks" in said(c), f"{lab}: it says so: {said(c)[:150]!r}")
            btn = c.query_selector("#study-inv-modal [data-study-data='recovery']")
            check(bool(btn), f"{lab}: the Download unsaved checks button appears")
            if btn:
                with c.expect_download() as d: btn.click()
                dl = d.value; path = dl.path(); data = json.load(open(path))
                rm = sorted(data["inventory"]["volumes"]["A001"]["marks"])
                print(f"   downloaded {dl.suggested_filename}: inventory A001 marks {rm}, albums {sorted(data['inventory']['volumes'])}")
                check("1948" in rm and "1960" not in rm, "the file holds the unsaved change (1948), not the other tab's")
                # import it into a fresh page on a fresh device
                ctx2 = br.new_context(); p2 = ctx2.new_page(); p2.on("dialog", lambda d: d.accept()); p2.add_init_script(TOASTS)
                p2.goto(A + "index.html?nosplash#study"); p2.wait_for_function("!!window.TitanStudy", timeout=40000); p2.wait_for_timeout(500)
                p2.evaluate("TitanStudy.openInventory('A001')"); p2.wait_for_selector("#study-inv-modal [data-study-data]")
                p2.set_input_files("#study-import-file", files=[{"name": dl.suggested_filename, "mimeType": "application/json", "buffer": open(path, "rb").read()}]); p2.wait_for_timeout(800)
                got = json.loads(p2.evaluate(f"localStorage.getItem('{KEY}')") or "{}").get("volumes", {})
                check(sorted(got.get("A001", {}).get("marks", {})) == rm and sorted(got) == sorted(data["inventory"]["volumes"]), f"the file imports as a checks file and brings those checks back ({sorted(got.get('A001', {}).get('marks', {}))})")
                ctx2.close()
                # import into the same page: replaces A001 with the earlier copy
                before = raw(o)
                c.set_input_files("#study-import-file", files=[{"name": "u.json", "mimeType": "application/json", "buffer": open(path, "rb").read()}]); c.wait_for_timeout(800)
                note(f"{lab}: importing the file back into the same device replaces the binders it holds, so marks saved elsewhere in A001 go: {marks(o)} (was {sorted(json.loads(before)['volumes']['A001']['marks'])}); asked first in a confirm")
            check(not errs, f"{lab}: no page errors {errs[:2]}"); ctx.close()

        print("5) export while saved checks can't be read")
        ctx, c, errs = open_classic("{not json"); inv(c)
        with c.expect_download() as d: cl(c, "[data-study-data='export']")
        data = json.load(open(d.value.path()))
        note(f"Export while the record can't be read gives a file with {len(data['inventory']['volumes'])} albums of checks (the page has none it could read); the damaged record itself stays as it is")
        ctx.close(); br.close()
    print(f"\n{len(fails)} FAIL, {len(notes)} notes"); [print("FAIL:", f) for f in fails]; [print("NOTE:", n) for n in notes]
    return 1 if fails else 0
if __name__ == "__main__":
    sys.exit(main())
