#!/usr/bin/env python3
"""DUET-4 before and after screenshots (CLAUDE.md, design first): phone 390x844 and desktop 1440x900.

  after:  this checkout's new front: a volume page while checking (synthetic marks), the shelves' checks panel, the shoot list (#/lab),
          Scan a coin with a synthetic photo checked (#/scan), and the Hall's doors
  before: the new front as it is at --before (files under next/ served from git, everything else from this checkout), and the classic
          app's Study, Lab and Scan pages, where these features live today
  python3 tools/smoke/shots_duet4.py --out next-shots [--before origin/main]
Pictures only: no pass or fail. Marks are synthetic and live only in the test browser."""
import argparse, functools, http.server, json, os, socket, subprocess, sys, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke import ROOT
from playwright.sync_api import sync_playwright
from test_next_front import GL, PHOTO, photo

MARKS = {"schema": "titan-reliquary/album-inventory", "version": 1, "updated": None, "volumes": {"A001": {"marks": {"1941": {"state": "empty"}, "1942": {"state": "not_applicable"}, "1941-D": {"key": True}, "1943": {"state": "filled"}}, "added": [], "updated": None}}}

def serve(overlay):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            p = self.path.split("?", 1)[0].lstrip("/")
            if overlay is not None and p in overlay:
                body = overlay[p]; self.send_response(200); self.send_header("Content-Type", "text/javascript" if p.endswith(".js") else "text/css" if p.endswith(".css") else "text/html")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
            return super().do_GET()
    class S(http.server.ThreadingHTTPServer):
        def handle_error(self, *a): pass
    httpd = S(("127.0.0.1", port), functools.partial(H, directory=ROOT)); threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{port}/"

def before_files(ref):
    out = {}
    for p in ("next.html", "next/app.js", "next/next.css", "next/sound.js", "sw.js"):
        try: out[p] = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{p}"], capture_output=True, check=True).stdout
        except Exception: return None
    return out

LOG = os.environ.get("SHOTS_TO_LOG") == "1"   # also print each picture into the job log (base64 JPEG in 4000-character lines), for reviewers without artifact access
def shoot(pg, out, name):
    path = os.path.join(out, name + ".jpg"); pg.screenshot(path=path, type="jpeg", quality=78); print("  " + name, flush=True)
    if LOG:
        import base64
        b = base64.b64encode(open(path, "rb").read()).decode()
        for i in range(0, len(b), 4000): print(f"SHOT {name} {i // 4000} {b[i:i + 4000]}")
        print(f"SHOTEND {name}", flush=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="next-shots"); ap.add_argument("--before", default="origin/main"); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    after = serve(None); old = before_files(a.before); before = serve(old) if old else None
    if not old: print(f"  (no before shots of the new front: {a.before} not in this checkout)")
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=GL)
        for dev, vp, touch in (("phone", {"width": 390, "height": 844}, True), ("desktop", {"width": 1440, "height": 900}, False)):
            ctx = b.new_context(viewport=vp, has_touch=touch, is_mobile=touch, device_scale_factor=2 if touch else 1); pg = ctx.new_page()
            pg.add_init_script(f"localStorage.setItem('tr_study_albums_v1', {json.dumps(json.dumps(MARKS))}); localStorage.setItem('tr_atmo_v1', 'afterhours');")
            def go(base, view, sel, wait=1800):
                pg.goto(base + "next.html?nosplash" + view); pg.wait_for_selector(sel, timeout=20000); pg.wait_for_timeout(wait)
            # after
            go(after, "#/", ".doors"); pg.evaluate("document.querySelector('.doors').scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(600); shoot(pg, a.out, f"after_{dev}_hall-doors")
            go(after, "#/albums/A001", ".slots"); shoot(pg, a.out, f"after_{dev}_volume")
            pg.click(".check-toggle"); pg.click(".check-bar [data-brush='empty']"); pg.wait_for_timeout(300)
            pg.evaluate("document.querySelector('.album-page').scrollIntoView({ block: 'start' }); document.querySelector('#stage').scrollTop -= 90"); pg.wait_for_timeout(500); shoot(pg, a.out, f"after_{dev}_volume-checking")
            pg.evaluate("document.querySelector('#stage').scrollTop = 0"); pg.wait_for_timeout(400); shoot(pg, a.out, f"after_{dev}_volume-checking-top")
            go(after, "#/albums", ".checks"); pg.evaluate("document.querySelector('.checks').scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(500); shoot(pg, a.out, f"after_{dev}_shelves-checks")
            go(after, "#/lab", ".shoot"); shoot(pg, a.out, f"after_{dev}_lab")
            go(after, f"#/scan", ".scan-pick", 1000); pg.click(".scan-pick"); pg.wait_for_selector(".scan-file", state="attached"); pg.set_input_files(".scan-file", files=[photo(pg, True)])
            pg.wait_for_selector(".scan-checks li", timeout=10000); pg.evaluate("document.querySelector('.scan-prev').scrollIntoView({ block: 'start' }); document.querySelector('#stage').scrollTop -= 80"); pg.wait_for_timeout(600); shoot(pg, a.out, f"after_{dev}_scan")
            pg.evaluate("document.querySelector('.scan-send').scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(400); shoot(pg, a.out, f"after_{dev}_scan-send")
            # before: the new front at the base ref, and the classic pages
            if before:
                go(before, "#/", ".doors"); pg.evaluate("document.querySelector('.doors').scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(600); shoot(pg, a.out, f"before_{dev}_hall-doors")
                go(before, "#/albums/A001", ".slots"); shoot(pg, a.out, f"before_{dev}_volume")
            for h, ready, nm in (("#study", "!!document.querySelector('#study-body') && document.querySelector('#study-body').children.length > 0", "classic-study"),
                                 ("#study", "!!window.TitanStudy", "classic-study-checks"),
                                 ("#lab", "!!document.querySelector('#lab-body') && document.querySelector('#lab-body').children.length > 0", "classic-lab"),
                                 ("#scan", "!!document.querySelector('.sc-pick')", "classic-scan")):
                try:
                    pg.goto(after + "index.html?nosplash" + h); pg.wait_for_function(ready, timeout=40000); pg.wait_for_timeout(2500)
                    if nm == "classic-study-checks": pg.evaluate("TitanStudy.openInventory('A001')"); pg.wait_for_timeout(1500)
                    shoot(pg, a.out, f"before_{dev}_{nm}")
                except Exception as e: print(f"  ({nm}: {str(e)[:120]})")
            ctx.close()
        b.close()
    return 0

if __name__ == "__main__":
    sys.exit(main())
