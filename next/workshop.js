/* Titan Reliquary, the new front: the workshop (DUET-4, 12 Dec 2026). Three things that only the classic app had:
   1. Album checks on a volume page (#/albums/A001): tap a hole to mark it have / missing / not in this album / key date. The marks live on this
      phone in the classic Study's own record (localStorage "tr_study_albums_v1", schema titan-reliquary/album-inventory v1), keyed by album and
      slot, so a mark made here shows in the classic app and the reverse. Export and import use the classic file format. The slots come from
      data/wants.json (the file the shelves read); this module never writes any data file.
   2. The shoot list (#/lab): data/reshoot.json, best first, each row opening its coin. The full Lab workspace stays in the classic app (DUET-4b).
   3. Scan a coin (#/scan, #/scan/C001/obv): the camera, the classic photo checks (wings/scan.js TitanScan.analyse), the pipeline's file name, then
      the phone's share sheet. The photo stays on this phone until Joseph shares or saves it: nothing is uploaded by this page. */

/* ------------------------------------------------------------------ the checks record (shared with wings/study.js) ------------------------------------------------------------------ */
export const STORE_KEY = "tr_study_albums_v1", SCHEMA = "titan-reliquary/album-inventory", VERSION = 1;
const normLabel = (s) => String(s || "").trim().toUpperCase().replace(/\s+/g, " ");
export const slugKey = (s) => normLabel(s).replace(/[^A-Z0-9]+/g, "-").replace(/^-|-$/g, "");
const empty = () => ({ schema: SCHEMA, version: VERSION, updated: null, volumes: {} });

/** The record on this phone. ok:false means something is stored there that this page can't read: then nothing is written over it. */
export function readStore() {
  let raw = null;
  try { raw = localStorage.getItem(STORE_KEY); } catch (e) { return { ok: false, why: "blocked" }; }
  if (!raw) return { ok: true, store: empty() };
  try {
    const o = JSON.parse(raw);
    if (!o || o.schema !== SCHEMA || o.version !== VERSION || !o.volumes || typeof o.volumes !== "object") return { ok: false, why: "unreadable" };
    return { ok: true, store: o };
  } catch (e) { return { ok: false, why: "unreadable" }; }
}
function writeStore(store) {
  store.updated = new Date().toISOString();
  try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); return true; } catch (e) { return false; }
}

/* The classic Study keys a bare year as "1988-P" when the album is a P/D grid it derives from the title (wings/study.js derivedLayout);
   the same rule here keeps a mark on the same hole in both apps. */
function pGrid(v) {
  const r = String(v.title || "").match(/(\d{4})\s*[-–]\s*(\d{4})/);
  if (!r || !v.slots_total || v.slots_total_approx) return false;
  if (/state|park|presidential|women|innovation|type|native|anthony|eisenhower/i.test(v.title)) return false;
  const n = +r[2] - +r[1] + 1; return n * 2 === v.slots_total || n * 3 === v.slots_total;
}
export function slotKeys(v, s) {
  if (s.added) return ["u:" + slugKey(s.label)];
  const bare = /^\d{4}$/.test(String(s.label || "").trim());
  const plain = slugKey(s.label), withP = slugKey(`${String(s.label).trim()}-P`);
  if (!bare) return [plain];
  return pGrid(v) ? [withP, plain] : [plain, withP];   // [where a new mark goes, the other spelling it may already sit under]
}
export function markOf(store, v, s) {
  const vs = store && store.volumes && store.volumes[v.id]; const marks = (vs && vs.marks) || {};
  for (const k of slotKeys(v, s)) if (marks[k]) return marks[k];
  return null;
}
/** Apply a change to one hole: fn(previous mark) returns the new mark or null. Returns { ok, prev }. Re-reads the record first. */
export function setMark(v, s, fn) {
  const r = readStore(); if (!r.ok) return { ok: false, why: r.why };
  const store = r.store; const vs = store.volumes[v.id] || (store.volumes[v.id] = { marks: {}, added: [], updated: null });
  vs.marks = vs.marks || {}; vs.added = vs.added || [];
  const [key, other] = slotKeys(v, s); const prev = vs.marks[key] || (other && vs.marks[other]) || null;
  const next = fn(prev ? { ...prev } : {});
  if (other) delete vs.marks[other];
  if (next && (next.state || next.key)) vs.marks[key] = { ...next, at: new Date().toISOString() }; else delete vs.marks[key];
  vs.updated = new Date().toISOString();
  return writeStore(store) ? { ok: true, prev } : { ok: false, why: "blocked" };
}
/** Put a hole back to exactly what it was (undo). */
export function restoreMark(v, s, prev) { return setMark(v, s, () => (prev ? { ...prev } : null)).ok; }

/** The holes of a volume with the owner's marks applied. state: filled | empty | not_applicable. */
export function holes(v, slots, store) {
  const out = slots.map((s) => { const m = markOf(store, v, s); return Object.assign({}, s, { ledgerState: s.state, mark: m && m.state ? m.state : null, keyDate: !!(m && m.key), state: (m && m.state) || s.state }); });
  const vs = store && store.volumes && store.volumes[v.id]; const have = new Set(out.map((s) => normLabel(s.label)));
  for (const a of (vs && vs.added) || []) {   // holes the owner added in the classic app: shown and markable, keyed "u:" as there
    if (!a || !a.label || have.has(normLabel(a.label))) continue; have.add(normLabel(a.label));
    const m = markOf(store, v, { label: a.label, added: true }); const y = String(a.label).match(/\b(1[6-9]\d\d|20\d\d)\b/);
    out.push({ label: String(a.label), year: y ? +y[1] : null, added: true, ledgerState: null, mark: m && m.state ? m.state : null, keyDate: !!(m && m.key), state: (m && m.state) || "unchecked" });
  }
  return out;
}
export function summary(v, hs) {
  const c = { filled: 0, empty: 0, not_applicable: 0, unchecked: 0, you: 0 };
  for (const s of hs) { c[s.state] = (c[s.state] || 0) + 1; if (s.mark || s.keyDate) c.you++; }
  const open = hs.filter((s) => s.state === "empty");
  const years = [...new Set(open.map((s) => s.year).filter((y) => y != null))].sort((a, b) => a - b);
  return { counts: c, open, years, keys: open.filter((s) => s.keyDate) };
}

/* Export in the classic file format (wings/study.js exportData): the raw record under "inventory" is what import reads, in either app. */
export function exportFile(W, slotsOf) {
  const r = readStore(); if (!r.ok) return null;
  const vols = (W.volumes || []).map((v) => { const hs = holes(v, slotsOf(v), r.store); const sm = summary(v, hs);
    return { id: v.id, family: v.family, title: v.title, evidence: v.evidence, slots_total: v.slots_total, slots_approx: !!v.slots_total_approx, filled_count_ledger: v.filled,
      slots: hs.map((s) => ({ slot: slotKeys(v, s)[0], label: s.label, year: s.year, mint: s.mint || null, key: s.keyDate, state: s.state, source: s.mark ? "you" : s.ledgerState ? "ledger" : null, ledger_state: s.ledgerState, added_by_owner: !!s.added })),
      counts: { filled: sm.counts.filled, empty: sm.counts.empty, not_applicable: sm.counts.not_applicable, unchecked: sm.counts.unchecked || 0, checked_by_owner: sm.counts.you },
      missing: sm.open.map((s) => s.label) }; });
  return { schema: SCHEMA, version: VERSION, exported_at: new Date().toISOString(), app_build: "next", ledger_source: "data/wants.json",
    note: "state: filled | empty | not_applicable | unchecked. source: 'you' = checked in the app, 'ledger' = from the album record, null = not checked. 'inventory' is the raw record used for import.",
    inventory: JSON.parse(JSON.stringify(r.store)), volumes: vols };
}
/** Import an export file (either app's) or a raw record: replaces the checks for the albums in the file, as the classic app does. Returns the ids. */
/** Checks a file before anything is asked or written: the right format, a record on this phone that can be read,
    and at least one album this app knows. Returns those album ids, or throws the reason in plain words. */
export function checkFile(obj, W) {
  const inv = obj && obj.inventory ? obj.inventory : obj;
  if (!inv || inv.schema !== SCHEMA || !inv.volumes || typeof inv.volumes !== "object") throw new Error("This is not an album checks file, so nothing was changed.");
  if (inv.version !== VERSION) throw new Error("This checks file is from a newer version, so nothing was changed.");
  if (!readStore().ok) throw new Error("The checks already on this phone can't be read, so nothing was replaced.");
  const known = new Set((W.volumes || []).map((v) => v.id)); const ids = Object.keys(inv.volumes).filter((id) => known.has(id));
  if (!ids.length) throw new Error("This file has no checks for these albums, so nothing was changed.");
  return ids;
}
export function importFile(obj, W) {
  const ids = checkFile(obj, W); const inv = obj && obj.inventory ? obj.inventory : obj;
  const r = readStore(); if (!r.ok) throw new Error("The checks already on this phone can't be read, so nothing was replaced.");
  for (const id of ids) { const v = inv.volumes[id] || {};
    r.store.volumes[id] = { marks: { ...(v.marks || {}) }, added: Array.isArray(v.added) ? v.added.filter((a) => a && a.label).map((a) => ({ label: String(a.label).slice(0, 80) })) : [], updated: v.updated || new Date().toISOString() }; }
  if (!writeStore(r.store)) throw new Error("This phone would not save the checks (storage blocked).");
  return ids;
}

/* ------------------------------------------------------------------ the shoot list (#/lab) ------------------------------------------------------------------ */
let shootAsked = null;
export function loadShoot() { return shootAsked || (shootAsked = fetch("data/reshoot.json").then((r) => { if (!r.ok) throw new Error("http " + r.status); return r.json(); }).catch(() => { shootAsked = null; return null; })); }
/** Best first: the coins with no usable photo (front), then the other sides. The same order as the classic Scan page (wings/scan.js nextUp). */
export function nextUp(R) {
  const a = (R.items || []).map((x) => Object.assign({ side: "obv" }, x)), b = ((R.other_side || {}).items || []).map((x) => Object.assign({ side: x.side || "rev", other: true }, x));
  const seen = new Set(), out = []; for (const x of a.concat(b)) { const k = x.id + x.side; if (!seen.has(k)) { seen.add(k); out.push(x); } } return out;
}
const short = (d) => String(d || "").split(" · ")[0];

export async function lab(root, X) {
  const { h, svg, IC, S, coinImg, plural } = X;
  const R = await loadShoot(); if (!root.isConnected) return;
  if (!R) { root.append(h("div.glass.q-fail", h("b", "The shoot list did not load"), h("p.q-note", "It needs a connection the first time."), h("button.btn", { type: "button", onclick: () => { root.replaceChildren(); lab(root, X); } }, "Try again"))); return; }
  const why = (x) => (R.reasons && R.reasons[x.reason]) || "";
  const row = (x) => { const c = S.byId.get(x.id); const first = (x.settles || [])[0];
    return h("article.shoot", { dataset: { id: x.id, side: x.side } },
      h("a.shoot-coin", { href: `#/coin/${x.id}`, "aria-label": `Open ${x.id}, ${x.country} ${x.year || ""} ${short(x.denom)}` }, h("span.disc", c ? coinImg(c) : h("span.blank", h("b", x.id))),
        h("span.shoot-t", h("b", `${x.rank ? x.rank + ". " : ""}${x.id}`), h("small", `${x.country} · ${x.year || "n.d."} · ${short(x.denom)}`))),
      h("p.shoot-why", x.other ? `The ${x.side === "rev" ? "back" : "front"}: ${first ? first.text : "the other side has no photo yet"}` : [why(x), first ? " " + first.text : ""].join("")),
      h("a.pill.shoot-go", { href: `#/scan/${x.id}/${x.side}`, "aria-label": `Scan the ${x.side === "rev" ? "back" : "front"} of ${x.id}` }, svg(IC.cam, 16), "Scan")); };
  const items = (R.items || []).map((x) => Object.assign({ side: "obv" }, x)); const others = ((R.other_side || {}).items || []).map((x) => Object.assign({ other: true, side: x.side || "rev" }, x));
  const otherList = h("div.shoot-list"); let shown = 0;
  const more = h("button.pill.shoot-more", { type: "button", onclick: () => drawMore() });
  function drawMore() { const next = others.slice(shown, shown + 20); shown += next.length; otherList.append(...next.map(row)); more.textContent = `Show more (${others.length - shown} left)`; more.hidden = shown >= others.length; }
  root.append(h("header.page-head.glass-head", h("p.eyebrow", "The Lab · photographs"), h("h1", "The shoot list"), h("small.count", `${plural(items.length, "coin")} first, then ${plural(others.length, "other side")}`),
      h("p.lead", "The photos that settle an open question come first, then the most valuable doubts, then the oldest. Each row opens the coin, or the camera for that side.")),
    h("section.glass", h("header", h("h2", "Photograph these first"), h("small", Object.entries(R.counts || {}).filter(([, n]) => n).map(([k, n]) => `${n} ${k.replace("_", " ")}`).join(" · "))), h("div.shoot-list", items.map(row))),
    h("section.glass", h("header", h("h2", "The other side"), h("small", `${others.length} coins have one side`)), otherList, more),
    h("a.door", { href: "#/workspace" }, svg(IC.lab), h("span", h("b", "The photo workspace"), h("small", "Check, crop and pair your scans, then export the session")), svg(IC.next, 18)),
    h("p.glass.q-note", `Shoot list made ${String(R.generated_at || "").replace("T", " ").replace(/:\d\dZ$/, " UTC")} from the photo records.`));
  drawMore();
}

/* ------------------------------------------------------------------ Scan a coin (#/scan) ------------------------------------------------------------------ */
let scanAsked = null;
/** The classic photo checks, loaded once: wings/scan.js only adds its own #scan view to the classic page, which this page never opens. */
export function loadScanChecks() {
  return scanAsked || (scanAsked = new Promise((ok) => { if (window.TitanScan) return ok(window.TitanScan); const s = document.createElement("script"); s.src = "wings/scan.js"; s.onload = () => ok(window.TitanScan || null); s.onerror = () => { scanAsked = null; ok(null); }; document.head.append(s); }));
}
/* The pipeline's file name, as wings/scan.js names it: {id}_{Country}_{year}_{Denomination}_{obv|rev}.jpeg, _v2 when that side already has a photo. */
const slugWord = (s) => String(s || "").replace(/\s*·.*$/, "").replace(/\b1\/2\b/g, "Half").replace(/[^A-Za-z0-9 ]+/g, " ").trim()
  .split(/\s+/).map((w) => (/^\d/.test(w) ? w : w.charAt(0).toUpperCase() + w.slice(1))).join("");
export function fileName(pick, flip) {
  if (!pick) return "";
  if (pick.isNew) return `NOID_${slugWord(pick.newText || "coin")}_${pick.side}.jpeg`;
  const f = flip || {};
  return `${pick.id}_${slugWord(f.country || pick.country)}_${String(f.year || pick.year || "ND").replace(/[^0-9A-Za-z-]/g, "")}_${slugWord(f.denom || pick.denom)}_${pick.side}${pick.hasSide ? "_v2" : ""}.jpeg`;
}
/* The classic verdicts (wings/scan.js verdicts), same thresholds. */
// The reading prompt, word for word as wings/scan.js send() writes it, so either page asks the AI the same thing.
export function readPrompt(pick, name) {
  return `Titan Reliquary, Phase 1 photo read. Photo: ${name}. Read only what you can see: country, year (Western), denomination, mint mark (or none), `
    + `and write a Phase 1 change file as https://raw.githubusercontent.com/jpavia10/titan-reliquary/main/AI_START_HERE.md says ${pick.isNew ? "(a new coin: NEW-1)" : "(coin " + pick.id + " is already in the master: check it, do not create it)"}. `
    + "Upload the photo to Drive STAGING under this exact name first. Say null for anything you are not sure of.";
}

export function verdicts(a) {
  return [
    { ok: a.found, text: a.found ? "Coin found in the middle" : "Could not find the coin: put it on a plain background that is darker or lighter than the coin" },
    { ok: a.coinPx >= 900, warn: a.coinPx >= 500, text: `Coin is ${a.coinPx} pixels across` + (a.coinPx >= 900 ? " (good)" : a.coinPx >= 500 ? " (usable; move closer for Phase 2)" : ": too small, move closer") },
    { ok: a.sharp >= 60, warn: a.sharp >= 25, text: a.sharp >= 60 ? "Sharp" : a.sharp >= 25 ? "A little soft: hold still, or tap the coin on the screen to focus" : "Blurry: hold still and tap the coin to focus, then retake" },
    { ok: a.glare <= 0.02, warn: a.glare <= 0.08, text: a.glare <= 0.02 ? "No glare" : "Glare on the coin: tilt the light or the coin, no flash" },
  ];
}

export async function scan(root, X, wantId, wantSide) {
  const { h, svg, IC, S, coinImg } = X;
  const R = await loadShoot(); if (!root.isConnected) return;
  const list = R ? nextUp(R).slice(0, 8) : [];
  let pick = null, shot = null;
  const body = h("div.scan-body"); const say = h("p.q-say.scan-say", { role: "status" });
  root.append(h("header.page-head.glass-head", h("p.eyebrow", "The Lab · camera"), h("h1", "Scan a coin"),
      h("p.lead", "Take the photo here: it is checked, named the way the pipeline expects, and handed to your phone's share sheet. The photo stays on this phone until you share or save it.")),
    body, say);
  async function choose(p) {
    pick = p; shot = null; say.textContent = "";
    if (p && !p.isNew) {
      const c = S.byId.get(p.id); if (c) Object.assign(p, { country: c.country, year: c.year, denom: c.denom });
      try { if (c && c.iso) { if (!S.detail.has(c.iso)) S.detail.set(c.iso, fetch(`data/detail/${c.iso}.json`).then((r) => r.json())); const d = (await S.detail.get(c.iso))[p.id];
        const role = p.side === "obv" ? "obverse" : "reverse"; p.hasSide = !!((d && d.photos) || []).some((x) => (x.role || x.side) === role || x.side === p.side); } } catch (e) { p.hasSide = false; }
    }
    draw();
  }
  function onPhoto(file) {
    if (!file) return;
    const url = URL.createObjectURL(file), img = new Image();
    img.onload = async () => { const T = await loadScanChecks(); shot = { file, url, w: img.naturalWidth, h: img.naturalHeight, a: T ? T.analyse(img) : null }; draw(); const v = body.querySelector(".scan-checks"); if (v) v.scrollIntoView({ block: "nearest" }); };
    img.onerror = () => { shot = null; draw(); say.textContent = "This photo could not be opened here. Try again, or share it from the Photos app."; };
    img.src = url;
  }
  async function send(how) {
    const name = fileName(pick, (S.D.flips || []).find((x) => x.scan === pick.id)); const out = new File([shot.file], name, { type: shot.file.type || "image/jpeg" });
    const prompt = readPrompt(pick, name);
    if (how !== "save" && navigator.canShare && navigator.canShare({ files: [out] })) {
      try {
        await navigator.share(how === "ai" ? { files: [out], title: name, text: prompt } : { files: [out], title: name, text: "Save to Drive: Titan Reliquary / STAGING (drop coin photos here)" });
        say.textContent = how === "ai" ? "Shared with the reading prompt. The AI's change file comes back through Drive." : "Shared. In Drive, pick the STAGING folder."; return;
      } catch (e) { if (e && e.name === "AbortError") { say.textContent = "Not shared. The photo is still only on this phone."; return; } }
    }
    let copied = false;
    if (how === "ai") { try { await navigator.clipboard.writeText(prompt); copied = true; } catch (e) { /* no clipboard */ } }
    const a = document.createElement("a"); a.href = URL.createObjectURL(out); a.download = name; document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    say.textContent = how === "ai" ? (copied ? `Saved ${name} and copied the reading prompt: paste both into the AI app.` : `Saved ${name}. The prompt couldn't be copied here; it is shown below the buttons.`)
      : how === "share" ? `This browser can't share files, so ${name} was saved to this phone instead. Put it in Drive, folder STAGING.` : `Saved ${name} on this phone.`;
    if (how === "ai" && !copied) { const pre = body.querySelector(".scan-prompt"); if (pre) pre.hidden = false; }
  }
  function draw() {
    const name = pick ? fileName(pick, (S.D.flips || []).find((x) => x.scan === pick.id)) : "";
    const other = h("input", { type: "text", maxlength: 5, placeholder: "e.g. C123", autocomplete: "off", value: pick && !pick.isNew && !list.some((x) => x.id === pick.id) ? pick.id : "",
      onchange: (e) => { const id = e.target.value.trim().toUpperCase(); if (!id) return; if (S.byId.get(id)) choose({ id, side: "obv" }); else say.textContent = `${id} is not in the app. For a new coin, use the field below.`; } });
    const fresh = h("input", { type: "text", maxlength: 60, placeholder: "e.g. Mexico 1985 50 pesos", autocomplete: "off", value: pick && pick.isNew ? pick.newText : "", onchange: (e) => { const v = e.target.value.trim(); if (v) choose({ isNew: true, newText: v, side: "obv" }); } });
    const step1 = h("section.glass.scan-step", h("header", h("h2", "1. Which coin?"), h("small", list.length ? "next on the shoot list" : "")),
      list.length ? h("div.scan-picks", list.map((x) => { const on = pick && !pick.isNew && pick.id === x.id && pick.side === x.side; const c = S.byId.get(x.id);
        return h("button.scan-pick" + (on ? ".on" : ""), { type: "button", "aria-pressed": String(!!on), dataset: { pick: x.id, side: x.side }, onclick: () => choose({ id: x.id, side: x.side }) },
          h("span.disc", c ? coinImg(c) : h("span.blank", h("b", x.id))), h("span.shoot-t", h("b", x.id), h("small", `${x.country} · ${x.year || "n.d."} · ${x.side === "rev" ? "back" : "front"}`))); })) : null,
      h("label.q-free", h("span", "Or another coin's id"), other), h("label.q-free", h("span", "Or a coin not in the app yet: country, year, value"), fresh));
    const step2 = pick ? h("section.glass.scan-step", h("header", h("h2", "2. Which side?"), h("small", pick.isNew ? "a new coin" : pick.id)),
      h("div.q-opts", { role: "group", "aria-label": "Side" }, [["obv", "Front (obverse)"], ["rev", "Back (reverse)"]].map(([k, t]) => h("button.q-opt" + (pick.side === k ? ".on" : ""), { type: "button", "aria-pressed": String(pick.side === k), dataset: { sideSet: k }, onclick: () => { pick.side = k; choose(pick); } }, t)))) : null;
    const cam = h("input.scan-file", { type: "file", accept: "image/*", capture: "environment", onchange: (e) => onPhoto(e.target.files && e.target.files[0]) });
    const step3 = pick ? h("section.glass.scan-step", h("header", h("h2", "3. Take the photo")),
      h("p.q-note", "Plain background, the coin in the middle third, light from one side, no flash. Tap the coin on the screen to focus."),
      h("label.btn.scan-cam", svg(IC.cam, 18), "Open the camera", cam),
      shot ? h("div.scan-prev", h("img", { src: shot.url, alt: "Your photo" }), shot.a ? h("span.scan-ring", { style: { left: (shot.a.circle.cx * 100).toFixed(1) + "%", top: (shot.a.circle.cy * 100).toFixed(1) + "%", width: (shot.a.circle.r * 200 * Math.min(shot.w, shot.h) / shot.w).toFixed(1) + "%", height: (shot.a.circle.r * 200 * Math.min(shot.w, shot.h) / shot.h).toFixed(1) + "%" } }) : null) : null,
      shot ? (shot.a ? h("ul.scan-checks", verdicts(shot.a).map((v) => h("li." + (v.ok ? "ok" : v.warn ? "warn" : "bad"), h("b", { "aria-hidden": "true" }, v.ok ? "✓" : v.warn ? "!" : "✕"), " ", v.text)))
        : h("p.q-note", "The photo checks need a connection the first time; the photo itself is fine to send.")) : null) : null;
    const step4 = pick && shot ? h("section.glass.scan-step", h("header", h("h2", "4. Send it")),
      h("p.q-note", "File name: ", h("code.scan-name", name)),
      h("div.scan-send", h("button.btn", { type: "button", dataset: { send: "share" }, onclick: () => send("share") }, "Share to Drive (STAGING)"),
        h("button.pill", { type: "button", dataset: { send: "ai" }, onclick: () => send("ai") }, "Ask an AI to read it"),
        h("button.pill", { type: "button", dataset: { send: "save" }, onclick: () => send("save") }, "Save to this phone")),
      h("p.q-how", "Share opens your phone's share sheet: choose Drive, then the folder Titan Reliquary / STAGING. Ask an AI shares the photo with the reading prompt to the AI app you pick. Nothing leaves the phone until you choose."),
      h("pre.scan-prompt.glass", { hidden: true }, readPrompt(pick, name))) : null;
    body.replaceChildren(...[step1, step2, step3, step4].filter(Boolean));
  }
  draw();
  if (wantId) { const id = String(wantId).toUpperCase(); if (S.byId.get(id)) choose({ id, side: wantSide === "rev" ? "rev" : "obv" }); }
  loadScanChecks();   // the checks are ready before the photo is
}

/* ------------------------------------------------------------------ the photo workspace (#/workspace) ------------------------------------------------------------------
   DUET-4b. The classic Lab's workspace (wings/lab.js: quality checks, side pairing, masters, manifests, bench tools) mounted in the new front.
   It is the same engine, loaded as is, so there is one set of checks and one session: the classic Lab and this page read and write the same
   saved session (localStorage tr_lab_session_v1, IndexedDB titan-lab). styles/lab.css is scoped to #pane-lab and reads theme tokens only;
   next.css maps those tokens to the new front's. Photos stay on this phone: the engine reads them with the File API and uploads nothing. */
let labAsked = null;
const addScript = (src) => new Promise((res) => { const sc = document.createElement("script"); sc.src = src; sc.onload = () => res(true); sc.onerror = () => { sc.remove(); res(false); }; document.head.append(sc); });
export function loadLab() {
  if (window.TitanLab) return Promise.resolve(window.TitanLab);
  return labAsked || (labAsked = (async () => {
    if (!document.querySelector("link[data-lab-css]")) { const l = document.createElement("link"); l.rel = "stylesheet"; l.href = "styles/lab.css"; l.dataset.labCss = "1"; document.head.append(l); }
    if (!window.fflate) await addScript("js/fflate.min.js");   // the ZIP export (crops + manifest); without it only the manifest download is offered
    if (!(await addScript("wings/lab.js")) || !window.TitanLab) { labAsked = null; return null; }
    return window.TitanLab;
  })());
}
export async function workspace(root, X) {
  const { h, svg, IC, S } = X;
  if (!window.vault) window.vault = S.D;   // the engine reads the ledger as window.vault (classic's name for data/index.json); it never writes to it
  root.append(h("header.page-head.glass-head", h("p.eyebrow", "The Lab · workspace"), h("h1", "The photo workspace"),
    h("p.lead", "Drop front and back scans, see what each one needs, pair it with its coin and side, then export the session for the staging folder. It is the same workspace as the classic Lab, with one saved session between them."),
    h("a.pill.ws-back", { href: "#/lab" }, svg(IC.shoot, 16), "The shoot list")));
  const T = await loadLab(); if (!root.isConnected) return;
  if (!T) { root.append(h("div.glass.q-fail", h("b", "The photo workspace did not load"), h("p.q-note", "It needs a connection the first time."), h("button.btn", { type: "button", onclick: () => { root.replaceChildren(); workspace(root, X); } }, "Try again"))); return; }
  const say = h("p.q-say.ws-say", { role: "status", "aria-live": "polite" });
  root.append(h("div.lab-pane", { id: "pane-lab" }, h("div", { id: "lab-ws" }), h("div", { id: "lab-bench" })), say);
  T.mount({ openDrawer: (scan) => { location.hash = `#/coin/${encodeURIComponent(scan)}`; }, showToast: (m) => { say.textContent = m; }, playClick: () => {} });
}

