#!/usr/bin/env python3
"""Stand-in review of DUET-1 and DUET-2 (review branch only, never merged). Checks the author's own tests do not make:
real tab hiding (headful, a second tab in front), sound off stopping the soundscape too, the classic mute key, offline after a
first visit without calling TitanWarm by hand, and the album total shown against data/status.json. Prints facts; exit 0 always."""
import json, os, sys, time
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
sys.path.insert(0, os.path.join(ROOT, "tools", "audit"))
from serve import serve
base = serve(ROOT).rstrip("/") + "/next.html"
out = []
def say(k, v): out.append((k, v)); print(f"{k}: {v}", flush=True)
ST = "({vis: document.visibilityState, playing: !!(window.TitanGen && TitanGen.isPlaying()), paused: !!(window.TitanGen && TitanGen.isPaused && TitanGen.isPaused()), ctx: (window.TitanGen && TitanGen.uiBus && TitanGen.uiBus() && TitanGen.uiBus().ctx && TitanGen.uiBus().ctx.state) || null, scape: (window.TitanScapeApp && TitanScapeApp.current()) || null, media: [...document.querySelectorAll('audio,video')].filter((m) => !m.paused && !m.muted).length})"
with sync_playwright() as pw:
    b = pw.chromium.launch(headless=False, args=["--autoplay-policy=no-user-gesture-required", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    # ---- A/B: real tab hiding, then turning sound off
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    pg.goto(base + "?nosplash#/worlds", wait_until="load"); pg.wait_for_selector(".world", timeout=20000); pg.wait_for_timeout(1500)
    pg.click("#sound")
    try: pg.wait_for_function("window.TitanGen && TitanGen.isPlaying()", timeout=20000)
    except Exception: pass
    pg.wait_for_timeout(5000); say("A on, visible", pg.evaluate(ST))
    cdp = ctx.new_cdp_session(pg); wid = cdp.send("Browser.getWindowForTarget")["windowId"]
    cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "minimized"}}); time.sleep(3)
    say("A after minimizing the window", pg.evaluate(ST))
    cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}}); time.sleep(3); say("A window restored", pg.evaluate(ST))
    pg.click("#sound"); pg.wait_for_timeout(4000); say("B after turning sound off", pg.evaluate(ST))
    say("A/B page errors", errs[:3]); ctx.close()
    # ---- C: the classic app's global mute
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
    pg.add_init_script("if (!sessionStorage.getItem('seeded')) { localStorage.setItem('tr_mute_v1', '1'); sessionStorage.setItem('seeded', '1'); }")
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000)
    m0 = pg.evaluate("localStorage.getItem('tr_mute_v1')"); pg.click("#sound"); pg.wait_for_timeout(3000); m1 = pg.evaluate("localStorage.getItem('tr_mute_v1')")
    pg.click("#sound"); pg.wait_for_timeout(1500); m2 = pg.evaluate("localStorage.getItem('tr_mute_v1')")
    say("C classic mute key: before / after switch on / after switch off", [m0, m1, m2]); ctx.close()
    # ---- D: offline after ONE online visit, as on https (sw registered at load), without calling TitanWarm by hand
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    pg.add_init_script("addEventListener('DOMContentLoaded', () => navigator.serviceWorker && navigator.serviceWorker.register('sw.js'))")
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000)
    for _ in range(60):
        if pg.evaluate("!!navigator.serviceWorker.controller"): break
        pg.wait_for_timeout(1000)
    pg.wait_for_timeout(10000)
    def offline_try(tag):
        pg.goto("about:blank"); ctx.set_offline(True); r = {}
        try:
            pg.goto(base + "?nosplash#/questions"); pg.wait_for_selector(".q, .q-fail, .empty", timeout=15000); pg.wait_for_timeout(1000)
            r["questions"] = pg.evaluate("[document.querySelectorAll('.q').length, (document.querySelector('.q-fail, .empty') || {}).textContent || '']")
            pg.evaluate("location.hash = '#/albums'"); pg.wait_for_selector(".vol, .q-fail", timeout=15000); pg.wait_for_timeout(500)
            r["albums"] = pg.evaluate("[document.querySelectorAll('.vol').length, (document.querySelector('.q-fail') || {}).textContent || '']")
        except Exception as e: r["error"] = str(e)[:160]
        finally: ctx.set_offline(False)
        say(f"D offline {tag}", r)
    offline_try("after the first visit")
    pg.goto(base + "?nosplash#/", wait_until="load"); pg.wait_for_selector(".grand", timeout=20000); pg.wait_for_timeout(15000)
    say("D cached after second visit", pg.evaluate("caches.keys().then(async (ks) => { const o = {}; for (const k of ks) if (k.startsWith('titan-data')) { const c = await caches.open(k); o[k] = (await c.keys()).map((r) => r.url.split('/').pop()).filter((u) => /wants|questions|index/.test(u)); } return o; })"))
    offline_try("after a second online visit")
    say("D page errors", errs[:3]); ctx.close()
    # ---- E: album totals shown vs data/status.json
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
    pg.goto(base + "?nosplash#/albums", wait_until="load"); pg.wait_for_selector(".vol", timeout=20000)
    say("E shelves lead text", pg.evaluate("document.querySelector('.page-head .lead').textContent"))
    st = json.load(open(os.path.join(ROOT, "data", "status.json")))["albums"]; say("E data/status.json albums", st); ctx.close()
    b.close()
json.dump(out, open(os.path.join(ROOT, "review-out.json"), "w"), indent=1, default=str)
