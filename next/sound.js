/* next/sound.js: the new front's one sound switch (DUET-2, Claude Duet, 2026-12-12; the new front's plan step 3).
   The classic app's own sound engine, unchanged: wings/scene-engine.js (TitanGen: the theme's recorded beds and its real recorded
   music, wings/music-recorded.js and wings/score.js) and audio/scape/bridge.js (the theme's soundscape, audio/scape/engine.js).
   A theme's sound is the scene its world names in wings/themes/manifest.js, built the way wings/scene.js builds it (pickScene).
   - Off by default. Nothing under audio/ (and no sound script) is requested until the owner turns it on; the choice is kept on the
     phone (localStorage "titan.next.sound.v1").
   - On: the current theme's sound, from the tap that turned it on (browsers allow sound only after a tap). Picking another room in
     Worlds changes it (the bridge follows <html data-atmo> by itself; the scene is swapped here). The opening's music follows the film.
   - A hidden tab pauses it (TitanGen background pause, the scape's own context suspend) and it comes back on return.
   - Turning it on also lifts the classic app's global mute (tr_mute_v1, "titan:mute"), since the switch is the one sound control here.
   API (window.TitanNextSound): on() -> bool, set(bool) -> Promise, theme(id) -> Promise, debug() */
const KEY = "titan.next.sound.v1";
const FILES = ["wings/themes/manifest.js", "wings/music-recorded.js", "wings/score.js", "wings/scene-engine.js", "audio/scape/bridge.js"];
let loaded = null, want = false, current = null;
try { want = localStorage.getItem(KEY) === "on"; } catch (e) { /* storage blocked: off */ }

const script = (u) => new Promise((ok, no) => { const s = document.createElement("script"); s.src = u; s.onload = ok; s.onerror = () => no(new Error("could not load " + u)); document.head.append(s); });
function load() {
  if (!loaded) loaded = FILES.reduce((p, f) => p.then(() => script(f)), Promise.resolve()).then(() => {
    const G = window.TitanGen; if (!G) throw new Error("no sound engine");
    G.setBackgroundPause(true); G.setVolume(0.55); G.setLevels(0.9, 0.9);   // the classic Scene Studio's defaults (wings/scene.js DEF)
    return G;
  }).catch((e) => { loaded = null; throw e; });
  return loaded;
}
/* the theme's scene, as wings/scene.js themeScene + pickScene build it */
function mixOf(G, id) {
  const w = (window.TITAN_WORLDS || []).find((x) => x.id === id); let s = w && w.scene;
  if (s && G.ALIASES && G.ALIASES[s]) s = G.ALIASES[s];
  if (!s || !G.SCENES[s]) s = Object.keys(G.SCENES).find((k) => G.SCENES[k].atmo === id) || null;
  const S = s && G.SCENES[s]; if (!S) return null;
  const mix = JSON.parse(JSON.stringify({ beds: S.beds, pad: S.pad, piano: S.piano, bells: S.bells, beat: S.beat, root: S.root, mode: S.mode, prog: S.prog,
    chordSec: S.chordSec, gap: S.gap, bpm: S.bpm, arc: S.arc, spat: S.spat, rec: S.rec, score: S.score }));
  return { id: s, name: S.name || s, mix };
}
const atmo = () => document.documentElement.getAttribute("data-atmo") || "afterhours";
async function theme(id) {
  if (!want) return false;
  const G = await load(); const sc = mixOf(G, id || atmo()); if (!sc) { current = null; G.stop(1); return false; }
  if (current === sc.id && G.isPlaying()) return true;
  current = sc.id; return G.play(sc.mix, { name: sc.name, fade: 2.5 });
}
function unmute() {
  try { if (localStorage.getItem("tr_mute_v1") === "1") { localStorage.setItem("tr_mute_v1", "0"); window.dispatchEvent(new CustomEvent("titan:mute", { detail: { muted: false } })); } } catch (e) { /* storage blocked */ }
}
async function set(on) {
  want = !!on; try { localStorage.setItem(KEY, want ? "on" : "off"); } catch (e) { /* this visit only */ }
  sync();
  if (!want) { current = null; const G = window.TitanGen; if (G) G.stop(1); return false; }
  unmute(); return theme();
}
/* the switch: a round button in the top bar, aria-pressed, 44 px */
const SPK = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5L6 9H3v6h3l5 4z"/>';
let btn = null;
function sync() {
  if (!btn) return;
  btn.setAttribute("aria-pressed", want ? "true" : "false"); btn.setAttribute("aria-label", want ? "Sound on: turn it off" : "Sound off: turn it on");
  btn.innerHTML = SPK + (want ? '<path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/></svg>' : '<path d="M16 9l5 6M21 9l-5 6"/></svg>');
}
export function mount() {
  const bar = document.querySelector("#top .top-r"); if (!bar || btn) return;
  btn = document.createElement("button"); btn.type = "button"; btn.className = "round sound"; btn.id = "sound";
  btn.addEventListener("click", () => { set(!want).catch(() => { btn.dataset.fail = "1"; }); });
  bar.prepend(btn); sync();
  /* remembered on: the sound starts at the first tap anywhere (a browser plays nothing before one) */
  if (want) addEventListener("pointerdown", (e) => { if (want && !(btn && btn.contains(e.target))) theme().catch(() => {}); }, { once: true, capture: true });
  new MutationObserver(() => { if (want && window.TitanGen) theme().catch(() => {}); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-atmo"] });
}
/* the opening: the film plays muted; its theme's music starts when the film ends (the tap on "Tap to continue" counts as the gesture) */
export function afterFilm() { if (want) theme().catch(() => {}); }
window.TitanNextSound = { on: () => want, set, theme, debug: () => ({ want, current, loaded: !!window.TitanGen, playing: !!(window.TitanGen && window.TitanGen.isPlaying()) }) };
