/* Titan Reliquary: the new front (preview). A museum at night: the theme's photograph behind smoked glass, the coins lit like jewelry.
   It reads the same published data (data/index.json, data/detail/{ISO}.json) and stands on the photograph engine (wings/plate.js).
   Views: Hall (#/), the Wall (#/wall), a specimen (#/coin/C001), the Vault (#/vault), Worlds (#/worlds), the owner's questions (#/questions)
   the album shelves (#/albums, #/albums/A001) with their checks, the shoot list (#/lab) and Scan a coin (#/scan): those three in next/workshop.js,
   loaded when first opened (DUET-4). Nothing here writes data: answers wait on this phone in the classic app's own outbox
   (wings/questions.js) until Joseph sends them to Claude. */
const $ = (s, r = document) => r.querySelector(s);
const params = new URLSearchParams(location.search);
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
function h(tag, attrs, ...kids) {
  if (attrs != null && (attrs.nodeType || typeof attrs !== "object" || Array.isArray(attrs))) { kids.unshift(attrs); attrs = null; }
  const [name, ...cls] = tag.split("."); const el = document.createElement(name || "div"); if (cls.length) el.className = cls.join(" ");
  if (attrs) for (const [k, v] of Object.entries(attrs)) { if (v == null || v === false) continue; if (k.startsWith("on")) el.addEventListener(k.slice(2), v); else if (k === "style" && typeof v === "object") Object.assign(el.style, v); else if (k === "dataset") Object.assign(el.dataset, v); else el.setAttribute(k, v === true ? "" : v); }
  for (const k of kids.flat(Infinity)) if (k != null && k !== false && k !== "") el.append(k.nodeType ? k : document.createTextNode(String(k)));
  return el;
}
const svg = (d, size = 22) => { const el = document.createElementNS("http://www.w3.org/2000/svg", "svg"); el.setAttribute("viewBox", "0 0 24 24"); el.setAttribute("width", size); el.setAttribute("height", size); el.setAttribute("fill", "none"); el.setAttribute("stroke", "currentColor"); el.setAttribute("stroke-width", "1.5"); el.setAttribute("stroke-linecap", "round"); el.setAttribute("stroke-linejoin", "round"); el.setAttribute("aria-hidden", "true"); const p = document.createElementNS("http://www.w3.org/2000/svg", "path"); p.setAttribute("d", d); el.append(p); return el; };
const IC = { lab: "M10.5 4a6.5 6.5 0 1 0 0 13a6.5 6.5 0 0 0 0-13M15.2 15.2L20 20M8 10.5h5M10.5 8v5", hall: "M3 10.5L12 4l9 6.5M5.5 9.5V20h13V9.5M9.5 20v-5.5h5V20", wall: "M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z", vault: "M4 5h16v14H4zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 0 0 0-5M12 6.5v3M12 14.5v3M6.5 12h3M14.5 12h3",
  world: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.200 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.400 5.600 12 3", back: "M14.5 5l-7 7l7 7", next: "M9.500 5l7 7l-7 7", search: "M10.5 17a6.500 6.500 0 1 0 0-13a6.500 6.500 0 0 0 0 13M20 20l-4.500-4.500", x: "M6 6l12 12M18 6L6 18", flip: "M4 12a8 8 0 0 1 13.700-5.600L20 9M20 4v5h-5M20 12a8 8 0 0 1-13.700 5.600L4 15M4 20v-5h5", door: "M6 21V4h12v17M4 21h16M14.500 12.500h.010",
  ask: "M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M9.6 9.4a2.5 2.5 0 1 1 3.4 2.4c-.6.3-1 .9-1 1.6v.6M12 17.2h.01", cam: "M4 8.5h3l1.6-2.5h6.8L17 8.5h3V19H4zM12 10.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 0 0 0-7", shoot: "M4 6h10M4 12h10M4 18h7M17 5l3 3l-3 3M17 13l3 3l-3 3", album: "M5 4.5h11.5a2.500 2.500 0 0 1 2.500 2.500V20H7.500A2.500 2.500 0 0 1 5 17.500zM5 17.500A2.500 2.500 0 0 1 7.500 15H19M9 8.500h6" };
const usd = (n, d = 2) => (n == null || isNaN(n) ? "—" : "$" + Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }));
const oz = (n, d = 2) => Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const cut = (u) => (u ? u.replace("photos/p1/", "photos/cut/") : null);
const theme = () => document.documentElement.dataset.atmo || "afterhours";
/** The calendar year of a piece: the Gregorian year in brackets when the coin carries another era ("AH 1378 (1958)"), else its first four digits. */
const yearOf = (c) => { const s = String(c.year || ""); const m = s.match(/\((\d{4})\)/) || s.match(/(\d{4})/); return m ? parseInt(m[1], 10) : 9999; };

const S = { D: null, coins: [], byId: new Map(), detail: new Map(), q: "", cont: "All", sort: "country", wallTop: 0, last: null, room: null };
const stage = $("#stage");

/* ------------------------------------------------------------------ pieces ------------------------------------------------------------------ */
function coinImg(c, cls = "", eager = false) {
  if (!c.thumb) return h("span.blank" + (cls ? "." + cls : ""), { "aria-hidden": "true" }, h("b", c.iso || "?"), h("small", String(c.year || "")));
  const img = h("img" + (cls ? "." + cls : ""), { src: cut(c.thumb), alt: "", loading: eager ? "eager" : "lazy", fetchpriority: eager ? "high" : null, decoding: "async", width: 512, height: 512, draggable: "false" });
  img.addEventListener("error", () => { if (!img.dataset.fb) { img.dataset.fb = "1"; img.src = c.thumb; } }, { once: true });
  return img;
}
function tile(c, grouped) {
  const a = h("a.tile", { href: `#/coin/${c.scan}`, "aria-label": c.label, dataset: { id: c.scan } }, h("span.disc", coinImg(c)), h("span.cap", h("b", grouped ? c.denom : c.country), h("small", grouped ? String(c.year || "n.d.") : `${c.year || "n.d."} · ${c.denom}`)));
  a.addEventListener("click", () => { const im = $("img", a); if (im) im.style.viewTransitionName = "coin"; S.last = c.scan; });
  return a;
}
function go(hash) { location.hash = hash; }

/* ------------------------------------------------------------------ Hall ------------------------------------------------------------------ */
function hall(root) {
  const D = S.D, B = D.board, M = D.metals; const total = B.grand; const [whole, cents] = usd(total).split(".");
  const melt = (M.melt.ag_usd || 0) + (M.melt.au_usd || 0);
  const best = S.coins.filter((c) => c.thumb).sort((a, b) => (b.est || 0) - (a.est || 0)).slice(0, 14);
  const newest = S.coins.filter((c) => c.thumb).sort((a, b) => String(b.added).localeCompare(String(a.added)) || b.scan.localeCompare(a.scan)).slice(0, 14);
  const yr = yearOf; const oldest = S.coins.slice().sort((x, y) => yr(x) - yr(y))[0]; const deep = (D.world || []).slice().sort((x, y) => y.count - x.count)[0];
  const qNote = h("small.one", "Things only you can settle"); const qDoor = h("a.door", { href: "#/questions" }, svg(IC.ask), h("span", h("b", "Questions for you"), qNote), svg(IC.next, 18));
  afterFirst.then(loadQuestions).then((Q) => Q && Q.count()).then((n) => { if (n == null || !qNote.isConnected) return; const p = window.TitanQuestions.answers().filter((a) => a.q).length;
    qNote.textContent = (n ? `${n} open` : "None open right now") + (p ? ` · ${p} saved here, not sent` : ""); });
  const shelf = (title, list, note, lead) => h("section.shelf", h("header", h("h2", title), h("small", note)), h("div.shelf-row", list.map((c, i) => { const a = tile(c); a.classList.add("big"); if (lead && i < 2) { const im = $("img", a); if (im) { im.loading = "eager"; im.setAttribute("fetchpriority", "high"); } } return a; })));
  root.append(
    h("section.hero",
      h("p.eyebrow", "The collection · held, not for sale"),
      h("h1.grand", { "aria-label": usd(total) }, h("span", whole), h("small", "." + cents)),
      h("p.hero-line", `${oz(M.oz.ag)} oz silver · ${oz(M.oz.au, 4)} oz gold · ${usd(melt, 0)} in metal`),
      h("div.trio",
        h("a", { href: "#/wall" }, h("b", D.counts.vault.toLocaleString("en-US")), h("small", "pieces")),
        h("a", { href: "#/wall" }, h("b", String(D.counts.countries)), h("small", "countries")),
        h("a", { href: "#/vault" }, h("b", String(B.albums.folders)), h("small", "albums"))),
      h("p.hero-note", `${D.counts.flips} specimens in flips; the rest of the ${D.counts.vault.toLocaleString("en-US")} pieces sit in albums, bullion lots and sets.`)),   // what a piece counts (Muse, 12 Dec 2026)
    shelf("Crown of the collection", best, "by estimate", true),
    shelf("Latest arrivals", newest, newest[0] ? "added " + newest[0].added : ""),
    h("section.glass", h("header", h("h2", "By the numbers")), h("div.facts4",
      oldest ? h("a", { href: `#/coin/${oldest.scan}` }, h("small", "Oldest piece"), h("b", String(yr(oldest))), h("span", `${oldest.country} · ${oldest.denom}`)) : null,
      deep ? h("a", { href: "#/wall" }, h("small", "Deepest bench"), h("b", String(deep.count)), h("span", `pieces from ${deep.country}`)) : null,
      h("a", { href: "#/wall" }, h("small", "Photographed"), h("b", `${D.photos.coins_with_photos}`), h("span", `of ${D.counts.flips} specimens`)),
      h("a", { href: "#/vault" }, h("small", "In metal"), h("b", `${Math.round((melt / total) * 100)}%`), h("span", "of the estimate is silver and gold")))),
    h("section.doors",
      h("a.door", { href: "#/wall" }, svg(IC.wall), h("span", h("b", "The Wall"), h("small", `${D.counts.flips} specimens, ${D.photos.coins_with_photos} photographed`)), svg(IC.next, 18)),
      qDoor,
      h("a.door", { href: "#/vault" }, svg(IC.vault), h("span", h("b", "The Vault"), h("small", `${D.counts.bullion} bullion lots · ${B.albums.folders} albums`)), svg(IC.next, 18)),
      h("a.door", { href: "#/albums" }, svg(IC.album), h("span", h("b", "The album shelves"), h("small", `${B.albums.folders} volumes, slot by slot`)), svg(IC.next, 18)),
      h("a.door", { href: "#/lab" }, svg(IC.shoot), h("span", h("b", "The shoot list"), h("small", "The photos that settle the most, best first")), svg(IC.next, 18)),
      h("a.door", { href: "#/scan" }, svg(IC.cam), h("span", h("b", "Scan a coin"), h("small", "Checked, named and shared from this phone")), svg(IC.next, 18)),
      h("a.door", { href: "#/worlds" }, svg(IC.world), h("span", h("b", "Worlds"), h("small", "50 rooms to stand in")), svg(IC.next, 18)),
      h("a.door.quiet", { href: "index.html" }, svg(IC.door), h("span", h("b", "The classic app"), h("small", "Study charts and Scene Studio until they move here")), svg(IC.next, 18))),
    h("footer.foot", `Ledger ${D.generated_at_pt || ""} · metal at the recorded spot of ${M.as_of_local || M.as_of || ""}`));
}

/* ------------------------------------------------------------------ the Wall ------------------------------------------------------------------ */
function wall(root) {
  const conts = ["All", ...Array.from(new Set(S.coins.map((c) => c.continent).filter(Boolean))).sort()];
  const grid = h("div.wall-body"); const count = h("small.count");
  const input = h("input", { type: "search", placeholder: "Country, year, denomination, number", value: S.q, "aria-label": "Search the wall", autocomplete: "off", enterkeyhint: "search" });
  const chips = h("div.chips", { role: "radiogroup", "aria-label": "Continent" }); const sorts = h("div.chips.sorts", { role: "radiogroup", "aria-label": "Order" });
  const draw = () => {
    chips.replaceChildren(...conts.map((n) => h("button" + (n === S.cont ? ".on" : ""), { type: "button", role: "radio", "aria-checked": String(n === S.cont), onclick: () => { S.cont = n; draw(); } }, n)));
    sorts.replaceChildren(...[["country", "By country"], ["year", "Oldest first"], ["est", "By estimate"], ["added", "Newest in"]].map(([k, n]) => h("button" + (k === S.sort ? ".on" : ""), { type: "button", role: "radio", "aria-checked": String(k === S.sort), onclick: () => { S.sort = k; draw(); } }, n)));
    const q = S.q.trim().toLowerCase(); const yr = yearOf;
    let list = S.coins.filter((c) => (S.cont === "All" || c.continent === S.cont) && (!q || `${c.label} ${c.scan} ${c.ser} ${c.country} ${c.year} ${c.denom}`.toLowerCase().includes(q)));
    list = list.sort(S.sort === "year" ? (a, b) => yr(a) - yr(b) : S.sort === "est" ? (a, b) => (b.est || 0) - (a.est || 0) : S.sort === "added" ? (a, b) => String(b.added).localeCompare(String(a.added)) || b.scan.localeCompare(a.scan) : (a, b) => a.country.localeCompare(b.country) || yr(a) - yr(b));
    count.textContent = `${list.length} of ${S.coins.length}`;
    if (!list.length) { grid.replaceChildren(h("div.empty", h("b", "Nothing on the wall matches"), h("small", "Try a country, a year or a number like C242."), h("button.btn", { type: "button", onclick: () => { S.q = ""; S.cont = "All"; input.value = ""; draw(); } }, "Show everything"))); return; }
    if (S.sort === "country") { const groups = new Map(); for (const c of list) { if (!groups.has(c.country)) groups.set(c.country, []); groups.get(c.country).push(c); }
      grid.replaceChildren(...Array.from(groups, ([name, cs]) => h("section.group", h("header", h("h2", name), h("small", String(cs.length))), h("div.grid", cs.map(tile)))));
    } else grid.replaceChildren(h("div.grid", list.map((c) => tile(c))));
    if (S.last) { const t = grid.querySelector(`[data-id="${S.last}"] img`); if (t) t.style.viewTransitionName = "coin"; }
  };
  let timer; input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { S.q = input.value; draw(); }, 120); });
  root.append(h("header.page-head", h("p.eyebrow", "Wing I"), h("h1", "The Wall"), count), h("div.filters", h("label.search", svg(IC.search, 18), input), chips, sorts), grid);
  draw();
  requestAnimationFrame(() => { if (S.last) { const t = grid.querySelector(`[data-id="${S.last}"]`); if (t) t.scrollIntoView({ block: "center" }); } else stage.scrollTop = S.wallTop; });
  return () => { S.wallTop = stage.scrollTop; };
}

/* ------------------------------------------------------------------ a specimen ------------------------------------------------------------------ */
async function coin(root, id) {
  const c = S.byId.get(id); if (!c) { root.append(h("div.empty", h("b", "No such piece"), h("a.btn", { href: "#/wall" }, "Back to the wall"))); return; }
  S.last = id; const i = S.coins.indexOf(c), prev = S.coins[i - 1], next = S.coins[i + 1];
  const face = h("div.face", coinImg(c, "hero-coin", true)); const im = $("img", face); if (im) im.style.viewTransitionName = "coin";
  const flipBtn = h("button.pill", { type: "button", hidden: true }, svg(IC.flip, 16), h("span", "Turn it over"));
  const facts = h("dl.facts"); const story = h("p.story");
  root.append(
    h("div.spec-top", h("a.round", { href: "#/wall", "aria-label": "Back to the wall" }, svg(IC.back)), h("span.ser", c.ser || c.scan), h("span.spacer"),
      prev ? h("a.round", { href: `#/coin/${prev.scan}`, "aria-label": "Previous piece" }, svg(IC.back, 18)) : null, next ? h("a.round", { href: `#/coin/${next.scan}`, "aria-label": "Next piece" }, svg(IC.next, 18)) : null),
    h("section.spec", h("div.plinth", face, h("i.glow"), flipBtn),
      h("p.eyebrow", `${c.country}${c.continent ? " · " + c.continent : ""}`), h("h1", `${c.denom}`), h("p.year", String(c.year || "n.d."), c.mint ? h("small", " · mint " + c.mint) : null),
      h("div.trio", h("span", h("b", usd(c.est)), h("small", "estimate")), h("span", h("b", c.conf || "—"), h("small", "confidence")), h("span", h("b", c.dia ? String(c.dia) : "—"), h("small", "mm across")))),
    h("section.glass", story, facts), h("footer.foot", `${c.scan} · added ${c.added || ""}${c.thumb ? "" : " · not yet photographed"}`));
  try {
    if (!S.detail.has(c.iso)) S.detail.set(c.iso, fetch(`data/detail/${c.iso}.json`).then((r) => r.json()));
    const d = (await S.detail.get(c.iso))[id]; if (!d || !root.isConnected) return;
    story.textContent = d.story || "";
    const rows = [["Year", d.year_line], ["Denomination", d.denom_line], ["Made of", d.metal], ["Specifications", d.specs], ["Mintage", d.mintage], ["Design", d.design], ["Period", d.period], ["Face value", d.face_line], ["References", d.refs], ["Notes", Array.isArray(d.notes) ? d.notes.join(" · ") : d.notes]];
    facts.replaceChildren(...rows.filter(([, v]) => v && String(v).trim()).flatMap(([k, v]) => [h("dt", k), h("dd", String(v))]));
    const sides = (d.photos || []).filter((p) => p.url); const other = sides.find((p) => p.role && p.role !== c.thumb_side);
    if (other && im) { let showing = 0; const urls = [cut(c.thumb), cut(other.url)]; new Image().src = urls[1]; flipBtn.hidden = false;
      const turn = () => { showing = 1 - showing; face.classList.add("turn"); setTimeout(() => { im.src = urls[showing]; }, reduced() ? 0 : 210); setTimeout(() => face.classList.remove("turn"), reduced() ? 0 : 440); };
      flipBtn.addEventListener("click", turn); face.addEventListener("click", turn); face.classList.add("can-turn"); }
  } catch (e) { story.textContent = "The full record needs a connection the first time this country is opened."; }
}

/* ------------------------------------------------------------------ the Vault ------------------------------------------------------------------ */
function vault(root) {
  const D = S.D, M = D.metals, B = D.board; const ag = M.melt.ag_usd, au = M.melt.au_usd, metal = ag + au; const share = metal / B.grand;
  const bar = (label, v, total, cls) => h("div.bar-row", h("span", label), h("span.bar", h("i." + cls, { style: { width: Math.max(2, (v / total) * 100) + "%" } })), h("b", usd(v, 0)));
  const lots = [...(D.bullion || [])].sort((a, b) => (b.est || 0) - (a.est || 0));
  root.append(h("header.page-head", h("p.eyebrow", "Wing II"), h("h1", "The Vault"), h("small.count", "HOLD · do not sell")),
    h("section.glass.metal", h("div.metal-two",
        h("div.ingot.ag", h("small", "Silver"), h("b", oz(M.oz.ag), h("i", " oz")), h("span", `${usd(ag)} at ${usd(M.spot.ag_usd_oz)}`)),
        h("div.ingot.au", h("small", "Gold"), h("b", oz(M.oz.au, 4), h("i", " oz")), h("span", `${usd(au)} at ${usd(M.spot.au_usd_oz)}`))),
      h("p.hero-line", `Metal is ${(share * 100).toFixed(0)}% of the ${usd(B.grand, 0)} estimate · spot recorded ${M.as_of_local || M.as_of || ""}`)),
    h("section.glass", h("header", h("h2", "Where the value sits")),
      bar("Bullion", B.bullion.usd, B.grand, "ag"), bar("Albums", B.albums.usd, B.grand, "au"), bar("Flips", B.flips.usd, B.grand, "cu"), bar("Housing", B.housing.usd, B.grand, "st"), bar("Sets", B.sets.usd, B.grand, "st"),
      ...(B.stamps && B.stamps.usd ? [bar("Stamps", B.stamps.usd, B.grand, "st")] : []),
      /* the rows add up to the estimate they are shares of: what no row names is shown as its own line (Muse, 12 Dec 2026: $17 short) */
      ...(() => { const rest = B.grand - ["bullion", "albums", "flips", "housing", "sets", "stamps"].reduce((t, k) => t + ((B[k] && B[k].usd) || 0), 0); return rest > 0.5 ? [bar("Other (later records)", rest, B.grand, "st")] : []; })()),
    h("section.glass", h("header", h("h2", "Bullion lots"), h("small", String(lots.length))), h("div.rows", lots.map((l) => h("div.row", h("span.mark" + (l.is_gold ? ".au" : ".ag"), l.is_gold ? "Au" : "Ag"), h("span.row-main", h("b", l.label || l.denom), h("small", [l.asw_oz ? l.asw_oz + " oz" : "", l.melt_raw || "", l.scan].filter(Boolean).join(" · "))), h("b.num", usd(l.est, 0)))))),
    h("section.glass", h("header", h("h2", "Albums"), h("small", `${B.albums.folders} volumes · about ${B.albums.coins} coins`)), h("div.rows", [...(D.albums_glance || [])].sort((a, b) => (b.total || 0) - (a.total || 0)).slice(0, 14).map((a) => h("div.row", h("span.row-main", h("b", a.family), h("small", `${a.coins} coins · ${a.pulse || a.ids || ""}`)), h("b.num", usd(a.total, 0))))), h("a.more", { href: "#/albums" }, "Open the album shelves", svg(IC.next, 16))),
    h("footer.foot", "Totals are the ledger's own (collection/board.json). Estimates, not appraisals."));
}

/* ------------------------------------------------------------------ owner questions ------------------------------------------------------------------ */
/* The classic app's own questions code (wings/questions.js) keeps the outbox ("titan.answers"), the answers file and the "Send to Claude" issue,
   so an answer saved here shows there and the reverse, and .github/workflows/owner-answers.yml merges either. It loads after the first coins. */
let qsAsked = null;
function loadQuestions() { return qsAsked || (qsAsked = import("../wings/questions.js").then(() => window.TitanQuestions || null, () => { qsAsked = null; return null; })); }
const when = (iso) => { try { return new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }); } catch (e) { return iso; } };
const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
async function questions(root) {
  const count = h("small.count", "Loading the questions"); const list = h("div.q-list"); const out = h("section.glass.q-send"); const say = h("p.q-say", { role: "status" });
  root.append(h("header.page-head.glass-head", h("p.eyebrow", "Only you can settle these"), h("h1", "Questions for you"), count,
    h("p.lead", "Each one needs a look at the coin in your hand. Tap an answer and it waits on this phone; send them all to Claude at the end.")), list, out);
  const Q = await loadQuestions(); const d = Q ? await Q.load() : { questions: [], error: true }; if (!root.isConnected) return;
  if (!Q || d.error) {   // a failed load is never "no questions" (Grok's review GRK-3-02, same rule as the classic app)
    count.textContent = "Not loaded"; list.replaceChildren(h("div.glass.q-fail", h("b", "Can't load the questions right now"), h("p.q-note", "No connection, and they aren't saved on this phone yet."),
      h("button.btn", { type: "button", onclick: () => { root.replaceChildren(); questions(root); } }, "Try again"))); out.remove(); return; }
  const qs = d.questions || [];
  const mine = () => new Map(Q.answers().filter((a) => a.q).map((a) => [a.q, a]));
  const waiting = () => { const m = new Map(); for (const b of Q.sent()) if (!b.received) for (const a of b.items || []) if (a.q) m.set(a.q, a.choice); return m; };
  const card = (x, focus) => {
    const got = mine().get(x.id), sentAs = waiting().get(x.id), c = S.byId.get(x.coin); const chosen = got && x.options.find((o) => o.label === got.choice);
    const input = chosen && chosen.free ? h("input", { type: "text", maxlength: 200, value: got.text || "", autocomplete: "off", oninput: (e) => { Q.answer(x.id, got.choice, e.target.value.trim()); drawSend(); } }) : null;
    const el = h("article.glass.q" + (got ? ".answered" : ""), { dataset: { q: x.id } },
      c ? h("a.q-coin", { href: `#/coin/${c.scan}`, "aria-label": `Open ${c.label}` }, h("span.disc", coinImg(c)), h("span.q-coin-t", h("b", c.scan), h("small", `${c.country} · ${c.year || "n.d."} · ${c.denom}`)), svg(IC.next, 18))
        : x.coin ? h("p.q-note", x.coin) : null,
      h("p.q-ask", x.ask), x.why ? h("p.q-why", x.why) : null,
      h("div.q-opts", { role: "group", "aria-label": "Your answer" }, x.options.map((o) => h("button.q-opt" + (got && got.choice === o.label ? ".on" : ""), { type: "button", "aria-pressed": String(!!got && got.choice === o.label),
        onclick: () => { Q.answer(x.id, o.label, ""); const n = card(x, true); el.replaceWith(n); drawHead(); drawSend(); } }, o.label))),
      input ? h("label.q-free", h("span", chosen.free), input) : null,
      got ? h("p.q-saved", "Saved on this phone: ", h("b", got.choice + (got.text ? ` (${got.text})` : "")), ". Not sent yet.")
        : sentAs ? h("p.q-saved", "Sent to Claude: ", h("b", sentAs), ". Waiting for it to arrive.") : null);
    if (focus && input) requestAnimationFrame(() => input.focus({ preventScroll: true }));
    return el;
  };
  const drawHead = () => { const m = mine(); const open = qs.filter((x) => !m.has(x.id)).length; count.textContent = qs.length ? `${open} open of ${qs.length}` : "None open"; };
  const drawCards = () => list.replaceChildren(...(qs.length ? qs.map((x) => card(x)) : [h("div.glass.q-fail", h("b", "No open questions right now"), h("p.q-note", "Thank you."))]));
  function drawSend(msg) {
    const items = Q.answers(); const iss = items.length ? Q.githubIssue(items) : null; const extra = items.filter((a) => !a.q).length;
    const sentList = Q.sent().slice().reverse();
    out.replaceChildren(h("header", h("h2", "Send your answers"), h("small", items.length ? "not sent yet" : "")),
      h("p.q-note", items.length ? h("b", `${plural(items.length, "answer")} saved on this phone only.`) : "Nothing new to send. Tap an answer above.",
        items.length && extra ? ` That includes ${plural(extra, "fact confirmation or note", "fact confirmations and notes")} from the classic app.` : ""),
      iss && iss.url.length <= 7800 ? h("a.btn.q-go", { href: iss.url, target: "_blank", rel: "noopener", dataset: { made: iss.made },
        onclick: (e) => { if (navigator.onLine === false) { e.preventDefault(); return drawSend("You're offline. Your answers stay saved on this phone; send them when you're back online."); }
          setTimeout(() => { Q.markSent(iss.items, iss.made, iss.name, "github"); drawHead(); drawCards(); drawSend("GitHub opened with your answers: press Submit there. This page says Received once they are in."); }, 0); } }, "Send to Claude")
        : iss ? h("p.q-note", "Too many answers for one GitHub page: use Copy for chat or Save answers file in the classic app.") : null,
      items.length ? h("p.q-how", "Send to Claude opens GitHub with your answers filled in: press Submit. A robot merges them within minutes.") : null,
      msg ? h("p.q-say", { role: "status" }, msg) : null,
      sentList.length ? h("ul.q-sent", sentList.map((b) => h("li", b.received ? [h("b", `Received ${when(b.received.at)}:`), ` ${plural(b.n || 0, "answer")} sent ${when(b.at)}.`]
        : [h("b", `Sent ${when(b.at)}:`), ` ${plural(b.n || 0, "answer")}, not received yet. ${b.via === "github" ? "If you did not press Submit on GitHub, send it again from the classic app." : "Claude merges it at the next session."}`]))) : null,
      h("a.more", { href: "index.html#questions" }, "Copy for chat, a file, or where coins came from: the classic app", svg(IC.next, 16)));
  }
  drawHead(); drawCards(); drawSend();
  if (Q.sent().some((b) => !b.received)) Q.checkReceipts().then(() => { if (root.isConnected) { drawCards(); drawSend(); } });   // receipts only when a batch waits
}

/* ------------------------------------------------------------------ the album shelves ------------------------------------------------------------------ */
/* data/wants.json (tools/pipeline/build_wants.py): every volume with its slot counts and its named slots, filled and empty. Counts come from
   the data, never typed. A slot links to a specimen's page when the record names the catalogued coin in it (slot "occupant", a Phase 2 field). */
let wantsAsked = null;
function loadWants() { return wantsAsked || (wantsAsked = fetch("data/wants.json").then((r) => { if (!r.ok) throw new Error("http " + r.status); return r.json(); }).catch(() => { wantsAsked = null; return null; })); }
const MINT = ["P", "", "D", "S", "W", "O", "CC"];
const mintRank = (m) => { const i = MINT.indexOf(m == null ? "" : String(m)); return i < 0 ? MINT.length : i; };
const slotsOf = (v) => [...(v.have_named || []), ...(v.maybe_missing || []), ...(v.missing_named || [])].map((s, i) => Object.assign({ i }, s))
  .sort((a, b) => (a.year == null) - (b.year == null) || (a.year || 0) - (b.year || 0) || mintRank(a.mint) - mintRank(b.mint) || a.i - b.i);
const ofTotal = (v) => `${v.slots_total_approx ? "≈" : ""}${v.slots_total == null ? "?" : v.slots_total}`;
/* DUET-4: the workshop (album checks, shoot list, scan), loaded the first time one of them opens */
let wsAsked = null; const workshop = () => wsAsked || (wsAsked = import("./workshop.js").catch((e) => { wsAsked = null; throw e; }));
const WX = () => ({ h, svg, IC, S, coinImg, plural });
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
async function albums(root, id) {
  const [W, Wk] = await Promise.all([loadWants(), workshop().catch(() => null)]); if (!root.isConnected) return;
  if (!W) { root.append(h("div.glass.q-fail", h("b", "The albums did not load"), h("p.q-note", "They need a connection the first time."), h("button.btn", { type: "button", onclick: () => { root.replaceChildren(); albums(root, id); } }, "Try again"))); return; }
  const vols = W.volumes || [];
  if (id) return volume(root, vols, vols.find((v) => v.id === id), Wk);
  const rs = Wk ? Wk.readStore() : null; const marked = (v) => { const vs = rs && rs.ok && rs.store.volumes[v.id]; return vs && vs.marks ? Object.keys(vs.marks).length : 0; };
  const fams = new Map(); for (const v of vols) { if (!fams.has(v.family)) fams.set(v.family, []); fams.get(v.family).push(v); }
  const sum = (vs, k) => vs.reduce((t, v) => t + (v[k] || 0), 0); const approx = (vs) => vs.some((v) => v.slots_total_approx);
  const volCard = (v) => h("a.vol", { href: `#/albums/${v.id}`, dataset: { id: v.id } },
    h("span.vol-main", h("b", v.title || v.id), h("small", [v.id, v.year_start ? `${v.year_start}-${v.year_end || ""}` : v.denomination, marked(v) ? `${plural(marked(v), "hole")} checked by you` : ""].filter(Boolean).join(" · "))),
    h("span.vol-fill", h("b", String(v.filled || 0)), ` / ${ofTotal(v)}`), h("span.bar", h("i.au", { style: { width: (v.slots_total ? Math.min(100, Math.max(1.5, (100 * (v.filled || 0)) / v.slots_total)) : 0) + "%" } })));
  root.append(h("header.page-head.glass-head", h("p.eyebrow", "The Vault · albums"), h("h1", "The album shelves"), h("small.count", `${plural(vols.length, "volume")} in ${plural(fams.size, "family", "families")}`),
      h("p.lead", `${sum(vols, "filled")} of ${approx(vols) ? "about " : ""}${sum(vols, "slots_total")} slots filled, read hole by hole from the album photos. Album holes are counted, not catalogued one by one like the coins in flips.`)),
    ...Array.from(fams, ([fam, vs]) => h("section.glass.album-shelf", h("header", h("h2", fam), h("small", `${sum(vs, "filled")} of ${approx(vs) ? "≈" : ""}${sum(vs, "slots_total")}`)), h("div.vols", vs.map(volCard)))),
    Wk ? checksPanel(W, Wk, vols.reduce((t, v) => t + marked(v), 0), rs) : null);
}
/* Export and import the checks in the classic file format, so a file from either app reads in the other. */
function checksPanel(W, Wk, n, rs) {
  const say = h("p.q-say", { role: "status" });
  const pickFile = h("input.scan-file", { type: "file", accept: "application/json,.json", onchange: async (e) => { const f = e.target.files && e.target.files[0]; e.target.value = ""; if (!f) return;
    say.textContent = "";
    try { let obj; try { obj = JSON.parse(await f.text()); } catch (x) { throw new Error("This is not an album checks file, so nothing was changed."); }
      const ids = Wk.checkFile(obj, W);
      if (!confirm(`Replace your checks for ${plural(ids.length, "album")} (${ids.join(", ")}) with the ones in this file?`)) { say.textContent = "Not imported. Your checks are as they were."; return; }
      const done = Wk.importFile(obj, W); say.textContent = `Read the checks for ${plural(done.length, "album")}.`; setTimeout(() => { if (say.isConnected) render(); }, 900); }
    catch (err) { say.textContent = (err && err.message) || "This file could not be read."; } } });
  const exp = () => { const data = Wk.exportFile(W, slotsOf); if (!data) { say.textContent = "The checks on this phone can't be read, so there is nothing to export here. The classic app's Study may still open them."; return; }
    const a = h("a", { href: URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" })), download: `titan-album-checks-${today()}.json` }); document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
    say.textContent = "Saved the checks file on this phone. It opens in either app."; };
  return h("section.glass.checks", h("header", h("h2", "Your album checks"), h("small", rs && !rs.ok ? "can't be read here" : n ? `${plural(n, "hole")} marked on this phone` : "none yet")),
    h("p.q-note", rs && !rs.ok ? "Something is saved under the album checks on this phone that this page can't read, so it won't write over it. The classic app's Study may still open it."
      : "Open an album and tap Check this album to mark what you have. The marks stay on this phone. The classic app's Study shows them on the holes its own album list names, and keeps the rest."),
    h("div.scan-send", h("button.pill", { type: "button", onclick: exp, disabled: rs && !rs.ok ? true : null }, "Export the checks"), h("label.pill.file-pill", "Import a checks file", pickFile)), say);
}
/* A volume page. With the workshop loaded, "Check this album" turns the holes into buttons: pick what a tap means, then tap holes.
   The marks are the owner's own (next/workshop.js, the classic Study's record); the ledger's view stays what the data says. */
const STATE_TEXT = { filled: "in the album", empty: "open hole", not_applicable: "not in this album", unchecked: "not checked" };
const BRUSHES = [["filled", "Have"], ["empty", "Missing"], ["not_applicable", "Not in album"], ["key", "Key date"], ["clear", "Clear"]];
function volume(root, vols, v, Wk) {
  if (!v) { root.append(h("div.empty", h("b", "No such album"), h("a.btn", { href: "#/albums" }, "Back to the shelves"))); return; }
  const i = vols.indexOf(v), prev = vols[i - 1], next = vols[i + 1]; const slots = slotsOf(v); const unnamed = Math.max(0, (v.slots_total || 0) - slots.length);
  let checking = false, brush = "filled"; const undo = [];
  const say = h("p.q-say.check-say", { role: "status" }); const body = h("div.vol-body"); const mine = h("p.vol-mine");
  const toggle = Wk ? h("button.pill.check-toggle", { type: "button", "aria-pressed": "false", onclick: () => { checking = !checking; say.textContent = ""; draw(); } }) : null;
  const apply = (s) => {
    const res = Wk.setMark(v, s, (m) => (brush === "clear" ? null : brush === "key" ? Object.assign(m, { key: !m.key }) : Object.assign(m, { state: brush })));
    if (!res.ok) { say.textContent = res.why === "unreadable" ? "The checks already on this phone can't be read here, so nothing was saved over them." : "This phone would not save the mark (storage blocked)."; return; }
    undo.push({ s, prev: res.prev }); say.textContent = `${s.label}: ${brush === "clear" ? "your mark cleared" : brush === "key" ? "key date changed" : STATE_TEXT[brush]}. Saved on this phone.`; draw(true);
  };
  function draw(keepScroll) {
    const rs = Wk ? Wk.readStore() : null; const hs = Wk ? Wk.holes(v, slots, rs && rs.ok ? rs.store : null) : slots; const sm = Wk ? Wk.summary(v, hs) : null;
    const pages = new Map(); for (const s of hs) { const k = s.year ? `${Math.floor(s.year / 10) * 10}s` : "Without a year"; if (!pages.has(k)) pages.set(k, []); pages.get(k).push(s); }
    const slotEl = (s) => { const occ = s.occupant || s.scan || s.specimen; const spec = occ ? S.byId.get(occ) : null; const st = s.state; const cls = st === "filled" ? ".filled" : st === "empty" ? ".empty" : st === "not_applicable" ? ".na" : ".unchecked";
      const tag = (s.keyDate ? "key date · " : "") + (s.mark ? "you: " : "");
      const kids = [h("b", s.label || "?"), h("small", tag + (spec && !checking ? `${spec.scan} · open` : STATE_TEXT[st] || String(st || "")))];
      if (checking) return h("button.slot" + cls + (s.mark ? ".mine" : "") + (s.keyDate ? ".key" : ""), { type: "button", "aria-label": `${s.label}: ${tag}${STATE_TEXT[st] || st}. Tap to mark ${({ filled: "have", empty: "missing", not_applicable: "not in this album", key: "key date", clear: "clear my mark" })[brush]}`, dataset: { slot: s.label }, onclick: () => apply(s) }, ...kids);
      return spec ? h("a.slot.has-coin" + cls + (s.mark ? ".mine" : "") + (s.keyDate ? ".key" : ""), { href: `#/coin/${spec.scan}`, "aria-label": `${s.label}: ${spec.label}`, dataset: { coin: spec.scan, slot: s.label } }, ...kids)
        : h("span.slot" + cls + (s.mark ? ".mine" : "") + (s.keyDate ? ".key" : ""), { dataset: { slot: s.label } }, ...kids); };
    if (toggle) { toggle.textContent = checking ? "Done checking" : "Check this album"; toggle.setAttribute("aria-pressed", String(checking)); }
    mine.textContent = !sm ? "" : rs && !rs.ok ? "Checks saved on this phone can't be read here; the classic app's Study may open them." : sm.counts.you ? `${plural(sm.counts.you, "hole")} checked by you on this phone.` : "";
    const bar = checking ? h("div.check-bar.glass", { role: "group", "aria-label": "What a tap marks" },
      h("div.chips.check-row", BRUSHES.map(([k, t]) => h("button" + (brush === k ? ".on" : ""), { type: "button", "aria-pressed": String(brush === k), dataset: { brush: k }, onclick: () => { brush = k; draw(true); } }, t)),
        h("button.check-undo", { type: "button", disabled: undo.length ? null : true, onclick: () => { const u = undo.pop(); if (u && Wk.restoreMark(v, u.s, u.prev)) { say.textContent = `${u.s.label}: put back.`; draw(true); } } }, "Undo")), say) : null;
    const open = sm ? h("section.glass.vol-open", h("header", h("h2", "Still open"), h("small", sm.open.length ? `${plural(sm.open.length, "hole")} · ${plural(sm.years.length, "year")}` : "none")),
      sm.open.length ? h("p.vol-open-list", sm.open.slice().sort((a, b) => b.keyDate - a.keyDate).map((s, k) => [k ? ", " : "", s.keyDate ? h("b", s.label + " (key date)") : s.label])) : h("p.q-note", "Every named hole is filled or marked not in this album."),
      sm.years.length ? h("p.q-note", "Years missing: ", sm.years.join(", ")) : null) : null;
    const top = keepScroll ? stage.scrollTop : null;
    body.replaceChildren(...[bar, open, ...Array.from(pages, ([k, ss]) => h("section.glass.album-page", h("header", h("h2", k), h("small", `${ss.filter((s) => s.state === "filled").length} of ${ss.length} filled`)), h("div.slots", ss.map(slotEl))))].filter(Boolean),
      h("p.glass.q-note", unnamed ? `${plural(unnamed, "more slot")} ${unnamed === 1 ? "is" : "are"} counted in this album but not named in the record. ` : "",
        checking ? "Your marks change what this phone shows, not the album record." : "A hole links to its coin's page once the record names the catalogued coin in it."));
    if (top != null) stage.scrollTop = top;
  }
  root.append(
    h("div.spec-top", h("a.round", { href: "#/albums", "aria-label": "Back to the album shelves" }, svg(IC.back)), h("span.spacer"),
      prev ? h("a.round", { href: `#/albums/${prev.id}`, "aria-label": "Previous album" }, svg(IC.back, 18)) : null, next ? h("a.round", { href: `#/albums/${next.id}`, "aria-label": "Next album" }, svg(IC.next, 18)) : null),
    h("header.page-head.glass-head", h("p.eyebrow", `${v.family} · ${v.id}`), h("h1", v.title || v.id), h("small.count", [v.binder, v.metal].filter(Boolean).join(" · ")),
      h("div.trio.vol-trio", h("span", h("b", String(v.filled || 0)), h("small", "filled")), h("span", h("b", v.missing == null ? "?" : String(v.missing)), h("small", "open")), h("span", h("b", ofTotal(v)), h("small", "slots"))),
      v.note ? h("p.lead", v.note) : null, toggle || mine.textContent ? h("div.vol-check", toggle, mine) : null),
    body);
  draw();
}

/* ------------------------------------------------------------------ Worlds ------------------------------------------------------------------ */
async function worlds(root) {
  await loadPlate(); const P = window.TitanPlate; const ids = P ? P.list : [];
  if (!P) { root.append(h("div.empty", h("b", "The rooms did not load"), h("small", "They need a connection the first time."))); return; }
  const pick = (id) => { document.documentElement.setAttribute("data-atmo", id); try { localStorage.setItem("tr_atmo_v1", id); } catch (e) { /* this visit only */ } draw(); };
  const grid = h("div.world-grid"); const head = h("header.page-head");
  const draw = () => { const cur = theme(); const name = P && P.cfg(cur) ? P.cfg(cur).name : cur;
    head.replaceChildren(h("p.eyebrow", "You are in"), h("h1", name), h("button.btn", { type: "button", onclick: enterRoom }, svg(IC.door, 18), "Step into the room"));
    grid.replaceChildren(...ids.map((id) => h("button.world" + (id === cur ? ".on" : ""), { type: "button", "aria-pressed": String(id === cur), onclick: () => pick(id) }, h("img", { src: `art/themes/${id}-card.webp`, alt: "", loading: "lazy", decoding: "async" }), h("span", P.cfg(id).name)))); };
  root.append(head, grid); draw();
}
function enterRoom() {
  const P = window.TitanPlate; if (!P || S.room) return; const r = P.room(theme()); S.room = r; let last = null, dist = 0;
  const pts = new Map(); const layer = h("div.room", { role: "dialog", "aria-label": r.name + ": drag to look around" },
    h("div.room-cap", h("p.eyebrow", "A room of your own"), h("h1", r.name), h("small", "Drag to look around · pinch to lean in · tap the light")), h("button.round.room-x", { type: "button", "aria-label": "Leave the room", onclick: leave }, svg(IC.x)));
  function leave() { r.stop(); S.room = null; layer.remove(); document.body.classList.remove("in-room"); }
  layer.addEventListener("pointerdown", (e) => { if (e.target.closest("button")) return; layer.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); last = [e.clientX, e.clientY, e.clientX, e.clientY]; });
  layer.addEventListener("pointermove", (e) => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) { const [a, b] = [...pts.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (dist) r.pinch(d / dist); dist = d; return; }
    r.drag(e.clientX - last[0], e.clientY - last[1]); last[0] = e.clientX; last[1] = e.clientY; layer.classList.add("moved"); });
  const up = (e) => { if (pts.size === 1 && last && Math.hypot(e.clientX - last[2], e.clientY - last[3]) < 6) r.tap(e.clientX / innerWidth, 1 - e.clientY / innerHeight); pts.delete(e.pointerId); dist = 0; r.release(); };
  layer.addEventListener("pointerup", up); layer.addEventListener("pointercancel", up);
  layer.addEventListener("wheel", (e) => { e.preventDefault(); r.pinch(e.deltaY < 0 ? 1.06 : 0.94); }, { passive: false });
  addEventListener("keydown", function esc(e) { if (e.key === "Escape") { leave(); removeEventListener("keydown", esc); } });
  document.body.classList.add("in-room"); document.body.append(layer);
}

/* ------------------------------------------------------------------ the workshop doors (DUET-4) ------------------------------------------------------------------ */
async function shop(root, view, p) {
  let Wk = null; try { Wk = await workshop(); } catch (e) { /* offline before the first visit */ }
  if (!root.isConnected) return;
  if (!Wk) { root.append(h("div.glass.q-fail", h("b", view === "lab" ? "The shoot list did not load" : view === "workspace" ? "The photo workspace did not load" : "Scan a coin did not load"), h("p.q-note", "It needs a connection the first time."), h("button.btn", { type: "button", onclick: () => { root.replaceChildren(); shop(root, view, p); } }, "Try again"))); return; }
  return view === "lab" ? Wk.lab(root, WX()) : view === "workspace" ? Wk.workspace(root, WX()) : Wk.scan(root, WX(), p[1], p[2]);
}

/* ------------------------------------------------------------------ shell ------------------------------------------------------------------ */
const NAV = [["", "Hall", IC.hall], ["wall", "Wall", IC.wall], ["vault", "Vault", IC.vault], ["worlds", "Worlds", IC.world]];
let cleanup = null;
function render() {
  const p = location.hash.replace(/^#\/?/, "").split("/"); const view = p[0] || ""; const tab = view === "coin" ? "wall" : view === "albums" ? "vault" : ["questions", "lab", "scan", "workspace"].includes(view) ? "" : view;
  const swap = () => { if (cleanup) { cleanup(); cleanup = null; } const box = h("div.view", { dataset: { view: view || "hall" } }); stage.replaceChildren(box); stage.scrollTop = 0; document.body.dataset.view = view || "hall";
    cleanup = (view === "wall" ? wall(box) : view === "coin" ? (coin(box, p[1]), null) : view === "vault" ? vault(box) : view === "worlds" ? (worlds(box), null) : view === "questions" ? (questions(box), null) : view === "albums" ? (albums(box, p[1]), null) : view === "lab" || view === "scan" || view === "workspace" ? (shop(box, view, p), null) : hall(box)) || null;
    $("#nav").replaceChildren(...NAV.map(([id, name, ic]) => h("a" + (id === tab ? ".on" : ""), { href: "#/" + id, "aria-current": id === tab ? "page" : null }, svg(ic), h("span", name))));
    document.title = view === "coin" && S.byId.get(p[1]) ? `${S.byId.get(p[1]).label} · Titan Reliquary` : view === "questions" ? "Questions · Titan Reliquary" : view === "lab" ? "The shoot list · Titan Reliquary" : view === "scan" ? "Scan a coin · Titan Reliquary" : view === "workspace" ? "The photo workspace · Titan Reliquary" : view === "albums" ? `${p[1] || "The album shelves"} · Titan Reliquary` : "Titan Reliquary"; };
  if (document.startViewTransition && !reduced() && stage.firstChild) { const vt = document.startViewTransition(swap); vt.ready.catch(() => {}); vt.finished.catch(() => {}); vt.updateCallbackDone.catch(() => {}); } else swap();   // a newer change may skip an older transition: that is fine
}

/* The opening keeps its order: the film first, then the theme's own opening on its photograph, then the collection. Once a session. */
function opening() {
  return new Promise((done) => {
    let seen = false; try { seen = !!sessionStorage.getItem("tn_opened"); sessionStorage.setItem("tn_opened", "1"); } catch (e) { /* private mode: play it */ }
    /* a link straight to a view (#/wall, #/coin/C001, #/questions) opens that view: the opening is for arriving at the Hall
       (Muse's phone walk, 12 Dec 2026: on a deep link the opening sat over the Wall and took the first taps) */
    const deep = location.hash.replace(/^#\/?/, "") !== "";
    if (params.has("nosplash") || seen || reduced() || deep) return done();
    const tall = innerHeight >= innerWidth; const films = tall ? ["titan_9x16", "hoard_9x16", "cathedral_9x16", "forge1_9x16", "coinrain_9x16", "zoom1_9x16"] : ["hoard_16x9", "cathedral_16x9", "forge_16x9", "zoom1_16x9"];
    const v = h("video", { src: `/titan-media/art/splash/${films[Math.floor(Math.random() * films.length)]}.mp4`, playsinline: true, muted: true, autoplay: true, preload: "auto", poster: "art/splash_poster.webp" }); v.muted = true;
    const title = h("div.open-title", h("p.eyebrow", "Titan Reliquary"), h("h1", ""));
    const layer = h("div.opening", { onclick: () => stepTwo() }, v, h("small.skip", "Tap to continue")); document.body.append(layer); let two = false, over = false; loadPlate();
    const end = () => { if (over) return; over = true; layer.classList.add("out"); setTimeout(() => layer.remove(), 700); done(); };
    async function stepTwo() { if (two) return end(); two = true; v.pause(); v.classList.add("out"); sound().then((m) => m.afterFilm()).catch(() => {}); await loadPlate(); const P = window.TitanPlate;
      if (!P || !P.has(theme())) return end(); title.lastChild.textContent = P.cfg(theme()).name; layer.append(title); setTimeout(end, 8500);
      P.whenReady(theme(), 3000).then(() => { layer.classList.add("theme"); P.opening({ dur: 4.6, onTitle: () => title.classList.add("in"), onEnd: end }); }); }
    v.addEventListener("ended", stepTwo); v.addEventListener("error", stepTwo); setTimeout(() => { if (!two) stepTwo(); }, 14000);
    const pl = v.play(); if (pl && pl.catch) pl.catch(stepTwo);
  });
}

/* The room's photograph loads after the first coins are on screen (it is the backdrop, not the content). */
/* DUET-2: the one sound switch (next/sound.js), loaded on its own after the first render so it never holds up the page */
let soundAsked = null; const sound = () => soundAsked || (soundAsked = import("./sound.js"));
let plateAsked = null; let firstUp; const afterFirst = new Promise((ok) => { firstUp = ok; });
function loadPlate() {
  return plateAsked || (plateAsked = new Promise((ok) => { if (window.TitanPlate) return ok(true); const s = document.createElement("script"); s.src = "wings/plate.js"; s.onload = () => ok(true); s.onerror = () => ok(false); document.head.append(s); }));
}
async function boot() {
  try { S.D = await (await fetch("data/index.json")).json(); } catch (e) { stage.replaceChildren(h("div.empty", h("b", "The ledger did not load"), h("small", "Check the connection and open the page again."), h("button.btn", { type: "button", onclick: () => location.reload() }, "Try again"))); document.documentElement.classList.add("ready"); return; }
  S.coins = (S.D.flips || []).slice().sort((a, b) => a.country.localeCompare(b.country) || String(a.year).localeCompare(String(b.year)) || a.scan.localeCompare(b.scan)); for (const c of S.coins) S.byId.set(c.scan, c);
  render(); addEventListener("hashchange", render);
  afterFirst.then(() => (window.requestIdleCallback ? (f) => requestIdleCallback(f, { timeout: 2000 }) : (f) => setTimeout(f, 200))(() => sound().then((m) => m.mount()).catch(() => {})));   // DUET-2: the sound switch loads after the first coins, never before
  const lead = Array.from(document.querySelectorAll('img[fetchpriority="high"]')).slice(0, 2);
  Promise.race([Promise.all(lead.map((im) => (im.complete ? 1 : new Promise((ok) => { im.addEventListener("load", ok, { once: true }); im.addEventListener("error", ok, { once: true }); })))), new Promise((ok) => setTimeout(ok, 1500))]).then(() => { loadPlate(); firstUp(); });
  await opening(); document.documentElement.classList.add("ready");
}
/* Offline (DUET-1): the classic app's own service worker and its "save the data" step, so the new front opens with the network off after one
   online visit. Registered on https only, like the classic app (app.js); local tests register sw.js themselves (tools/smoke/smoke.py). */
if ("serviceWorker" in navigator) {
  if (location.protocol === "https:") navigator.serviceWorker.register("sw.js").catch(() => { /* no offline copy this visit */ });
  window.TitanWarm = window.TitanWarm || ((withPhotos) => navigator.serviceWorker.ready.then((reg) => new Promise((res) => {
    if (!reg.active) return res({ ok: false }); const ch = new MessageChannel(); ch.port1.onmessage = (ev) => res(ev.data || { ok: false });
    reg.active.postMessage({ type: withPhotos ? "titan:warm-photos" : "titan:warm" }, [ch.port2]); setTimeout(() => res({ ok: false, timeout: true }), 120000); })));
  addEventListener("load", () => (window.requestIdleCallback || ((f) => setTimeout(f, 4000)))(() => { if (navigator.onLine && navigator.serviceWorker.controller) window.TitanWarm(false).catch(() => {}); }), { once: true });
  /* the first visit: the worker takes the page only after it installs, so save the data then, not on the next visit */
  if (!navigator.serviceWorker.controller) navigator.serviceWorker.addEventListener("controllerchange", () => { if (navigator.onLine) window.TitanWarm(false).catch(() => {}); }, { once: true });
}
boot();
