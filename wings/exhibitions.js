/* Titan Reliquary · Digital Museum Exhibitions & Collection Intelligence Wing (#exhibitions, #audit).
   Reads data/intelligence.json (generated from collection truth) without touching pipeline-owned data/index.json. */
(function () {
  "use strict";
  let root = null;
  let cachedIntel = null;
  let activeTab = "exhibitions";

  const GUEST_KEY = "tr_hide_values_v1";
  const isGuestMode = () => {
    try { return localStorage.getItem(GUEST_KEY) === "1"; } catch (e) { return false; }
  };
  function syncGuestAttr() {
    if (isGuestMode()) document.documentElement.setAttribute("data-guest-mode", "1");
    else document.documentElement.removeAttribute("data-guest-mode");
    const gb = root && root.querySelector("[data-guest-toggle]");
    if (gb) {
      gb.classList.toggle("guest-on", isGuestMode());
      gb.textContent = isGuestMode() ? "Guest Mode: Values Hidden" : "Guest Showcase Mode";
    }
  }
  function setGuestMode(on) {
    try { if (on) localStorage.setItem(GUEST_KEY, "1"); else localStorage.removeItem(GUEST_KEY); } catch (e) { /* storage blocked (private mode): the default stands */ }
    syncGuestAttr();
    if (root && !root.hidden && cachedIntel) renderView(cachedIntel);
  }

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const usd = (n) => isGuestMode() ? "•••• USD" : ("$" + Number(n || 0).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }));

  async function loadIntel() {
    if (cachedIntel) return cachedIntel;
    const r = await fetch("data/intelligence.json", { cache: "no-cache" });
    if (!r.ok) throw new Error("HTTP " + r.status);
    cachedIntel = await r.json();
    return cachedIntel;
  }

  function renderView(D) {
    const body = root.querySelector("#tr-ex-body");
    root.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === activeTab));
    const R = D.reconciled;
    const V = D.valuation;

    if (activeTab === "exhibitions") {
      body.innerHTML = `
        <div class="tr-ex-kpis">
          <div class="tr-ex-kpi"><span>Curated Galleries</span><b>${D.exhibitions.length}</b></div>
          <div class="tr-ex-kpi"><span>Cataloged Specimens</span><b>${R.catalogedSpecimens} · ${R.countries} nations</b></div>
          <div class="tr-ex-kpi"><span>Photographed</span><b>${R.photographedSpecimens} (${R.photosLive} live)</b></div>
          <div class="tr-ex-kpi"><span>Provenance Cited</span><b>${R.provenancePct}% (${R.factsCited}/${R.factsTotal})</b></div>
        </div>
        ${D.exhibitions.map((ex) => `
          <section class="tr-ex-card" id="ex-${esc(ex.id)}">
            <div>
              <p class="tr-ex-kicker">${esc(ex.kicker)}</p>
              <h2 style="margin:4px 0 0;font-size:20px">${esc(ex.title)} <span class="tr-ex-badge">${ex.specimens.length} pieces</span></h2>
            </div>
            <p class="tr-ex-essay">${esc(ex.essay)}</p>
            <div class="tr-ex-coins">
              ${ex.specimens.map((sp) => `
                <button type="button" class="tr-ex-coin" data-coin="${esc(sp.id)}">
                  <img loading="lazy" src="${esc(sp.thumb)}" alt="${esc(sp.label)}">
                  <b>${esc(sp.country)} · ${esc(sp.year)}</b>
                  <small>${esc(sp.denom)}${sp.mint ? " · Mint " + esc(sp.mint) : ""}</small>
                  <small>${esc(sp.id)} · est. ${usd(sp.est)}</small>
                </button>
              `).join("")}
            </div>
          </section>
        `).join("")}
      `;
      return;
    }

    if (activeTab === "audit") {
      body.innerHTML = `
        <section class="tr-ex-card">
          <p class="tr-ex-kicker">Reconciled Collection Denominators</p>
          <h2 style="margin:0;font-size:20px">Why Historical Snapshots Disagreed — Resolved</h2>
          <p class="tr-ex-essay">${esc(R.metricExplanation)}</p>
          <div class="tr-ex-kpis">
            <div class="tr-ex-kpi"><span>Flip &amp; Token Specimens</span><b>${R.catalogedSpecimens} (${R.coins}C + ${R.tokens}T)</b></div>
            <div class="tr-ex-kpi"><span>33 Physical Albums</span><b>${R.albumSlotsFilled} / ${R.albumSlotsTotal} slots</b></div>
            <div class="tr-ex-kpi"><span>Bulk &amp; Bullion Lots</span><b>${R.lotsTotal} (${R.bullionLots} bullion)</b></div>
            <div class="tr-ex-kpi"><span>Both Sides Photographed</span><b>${R.bothSidesConfirmed} / ${R.catalogedSpecimens}</b></div>
            <div class="tr-ex-kpi"><span>Phase 1 Complete</span><b>${R.phase1Done} (${R.phase1Pct}%)</b></div>
            <div class="tr-ex-kpi"><span>Uncovered Facts</span><b>${R.factsUncovered}</b></div>
          </div>
        </section>

        <section class="tr-ex-card">
          <p class="tr-ex-kicker">Separated Valuation Architecture</p>
          <h2 style="margin:0;font-size:20px">Valuation by Explicit Basis</h2>
          <p class="tr-ex-essay">${esc(V.basisNote)}</p>
          <div class="tr-ex-kpis">
            <div class="tr-ex-kpi"><span>Itemized 356 Specimens</span><b>${usd(V.itemizedSpecimensUsd)}</b></div>
            <div class="tr-ex-kpi"><span>Silver Melt (${V.silverOz} oz)</span><b>${usd(V.silverMeltUsd)}</b></div>
            <div class="tr-ex-kpi"><span>Gold Melt (${V.goldOz} oz)</span><b>${usd(V.goldMeltUsd)}</b></div>
            <div class="tr-ex-kpi"><span>Confidence Tiers</span><b>${V.confidenceCounts.high}H · ${V.confidenceCounts.med}M · ${V.confidenceCounts.low}L</b></div>
          </div>
        </section>

        <section class="tr-ex-card">
          <p class="tr-ex-kicker">Multi-Agent Verification Audit</p>
          <h2 style="margin:0;font-size:20px">AI Contributor Cross-Check Accuracy</h2>
          <div style="overflow-x:auto">
            <table class="tr-ex-table">
              <thead><tr><th>Contributor</th><th>Facts Checked</th><th>Disproved</th><th>Error Rate</th><th>Policy Status</th></tr></thead>
              <tbody>
                ${D.contributors.map((c) => `
                  <tr>
                    <td><b>${esc(c.actor)}</b></td>
                    <td>${c.checked}</td>
                    <td>${c.wrong}</td>
                    <td>${c.wrongPct}%</td>
                    <td><span class="tr-ex-badge ${c.status === "quarantine_recommended" ? "warn" : ""}">${esc(c.status)}</span></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </section>

        <section class="tr-ex-card">
          <p class="tr-ex-kicker">Truth &amp; Schema Contradictions (${R.truthContradictions.length})</p>
          <h2 style="margin:0;font-size:20px">Open Copy-Differs &amp; Orphan Type Warnings</h2>
          ${R.truthContradictions.map((f) => `<div style="padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.08)"><b>${esc(f.id)}</b> · <code>${esc(f.field)}</code> — ${esc(f.detail)} <button type="button" class="tr-ex-btn" style="min-height:28px;padding:0 10px;margin-left:8px" data-coin="${esc(f.id)}">Open ${esc(f.id)}</button></div>`).join("")}
        </section>
      `;
      return;
    }

    // Reshoot queue tab
    const br = R.reshootBreakdown || {};
    body.innerHTML = `
      <section class="tr-ex-card">
        <p class="tr-ex-kicker">Photography Backlog (${R.reshootNeeded} specimens)</p>
        <h2 style="margin:0;font-size:20px">Prioritized Reshoot &amp; Reverse-Capture Queue</h2>
        <p class="tr-ex-essay">Breakdown: ${Object.entries(br).map(([k, v]) => `${k}: ${v}`).join(" · ")}. Plus 11 October coin photographs waiting in Google Drive STAGING ready for pipeline intake.</p>
        <div style="overflow-x:auto">
          <table class="tr-ex-table">
            <thead><tr><th>ID</th><th>Country &amp; Year</th><th>Denomination</th><th>Est.</th><th>Priority</th><th>Action</th></tr></thead>
            <tbody>
              ${D.reshootTop.map((r) => `
                <tr>
                  <td><b>${esc(r.id)}</b></td>
                  <td>${esc(r.country)} · ${esc(r.year)}</td>
                  <td>${esc(r.denom)}</td>
                  <td>${usd(r.est_usd)}</td>
                  <td>${r.score}</td>
                  <td><button type="button" class="tr-ex-btn" style="min-height:28px;padding:0 10px" data-coin="${esc(r.id)}">Inspect</button></td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </section>
    `;
  }

  function ensureModal() {
    if (root) return root;
    root = document.createElement("div");
    root.id = "tr-exhibitions-view";
    root.className = "tr-ex-view";
    root.hidden = true;
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-modal", "true");
    root.setAttribute("aria-label", "Exhibitions and Provenance Audit");
    root.innerHTML = `
      <div class="tr-ex-shell">
        <header class="tr-ex-top">
          <div>
            <p class="tr-ex-kicker">Titan Reliquary · Digital Museum &amp; Audit</p>
            <h1 class="tr-ex-title">Curated Exhibitions &amp; Collection Intelligence</h1>
          </div>
          <div class="tr-ex-tabs">
            <button type="button" class="tr-ex-tab on" data-tab="exhibitions">6 Exhibitions</button>
            <button type="button" class="tr-ex-tab" data-tab="audit">Provenance &amp; Value Audit</button>
            <button type="button" class="tr-ex-tab" data-tab="reshoot" id="tr-ex-reshoot-tab">Reshoot Queue (65)</button>
            <button type="button" class="tr-ex-btn" data-guest-toggle title="Hide dollar &amp; bullion values when showing guests (Shift+V)">Guest Showcase Mode</button>
            <button type="button" class="tr-ex-btn" data-close>Back to Hall</button>
          </div>
        </header>
        <div id="tr-ex-body"><p>Loading collection intelligence…</p></div>
      </div>
    `;
    document.body.appendChild(root);
    syncGuestAttr();

    root.addEventListener("click", (e) => {
      if (e.target.closest("[data-guest-toggle]")) {
        setGuestMode(!isGuestMode());
        return;
      }
      const tb = e.target.closest("[data-tab]");
      if (tb) {
        activeTab = tb.dataset.tab;
        if (cachedIntel) renderView(cachedIntel);
        return;
      }
      const coinBtn = e.target.closest("[data-coin]");
      if (coinBtn) {
        const cid = coinBtn.dataset.coin;
        close(false);
        location.hash = "coin=" + encodeURIComponent(cid);
        return;
      }
      if (e.target.closest("[data-close]")) close(true);
    });
    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && root && !root.hidden) close(true);
    });
    return root;
  }

  function open(tab) {
    ensureModal();
    if (tab) activeTab = tab;
    root.hidden = false;
    document.body.style.overflow = "hidden";
    loadIntel()
      .then((D) => { if (!root.hidden) renderView(D); })
      .catch((err) => { root.querySelector("#tr-ex-body").innerHTML = `<p>Could not load data/intelligence.json (${esc(err.message)}).</p>`; });
  }

  function close(resetHash) {
    if (!root || root.hidden) return;
    root.hidden = true;
    document.body.style.overflow = "";
    if (resetHash && /^#(exhibitions|audit)\b/i.test(location.hash)) {
      location.hash = "hall";
    }
  }

  function route() {
    const h = String(location.hash || "");
    if (/^#exhibitions\b/i.test(h)) open("exhibitions");
    else if (/^#audit\b/i.test(h)) open("audit");
    else close(false);
  }

  function mountLauncher() {
    if (document.getElementById("tr-open-exhibitions")) return;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.id = "tr-open-exhibitions";
    btn.className = "tr-hall-ex-pill";
    btn.textContent = "Exhibitions · Audit";
    btn.addEventListener("click", () => { location.hash = "exhibitions"; });
    document.body.appendChild(btn);
  }

  /* Modal GPU Performance Governor (TR-003): pauses background WebGL FX when opaque full-screen modals cover the Hall */
  let fxPrevLevel = null;
  function syncModalPause() {
    const ids = ["tr-exhibitions-view", "health-view", "deepzoom-forensic-modal"];
    const anyOpen = ids.some((id) => {
      const el = document.getElementById(id);
      return el && !el.hidden && getComputedStyle(el).display !== "none";
    });
    if (anyOpen) {
      document.documentElement.setAttribute("data-modal-paused", "1");
      if (window.TitanFX && window.TitanFX.state && fxPrevLevel === null) {
        try {
          const st = window.TitanFX.state();
          if (st && st.level && st.level !== "off") { fxPrevLevel = st.level; window.TitanFX.setLevel("off"); }
        } catch (e) { (window.titanQuiet || Function.prototype)("exhibit.fx-pause", e); }
      }
    } else {
      document.documentElement.removeAttribute("data-modal-paused");
      if (fxPrevLevel && window.TitanFX && window.TitanFX.setLevel) {
        const restore = fxPrevLevel; fxPrevLevel = null;
        try { window.TitanFX.setLevel(restore); } catch (e) { (window.titanQuiet || Function.prototype)("exhibit.fx-restore", e); }
      }
    }
  }
  function initGovernor() {
    syncGuestAttr();
    window.addEventListener("keydown", (e) => {
      if (e.shiftKey && e.key.toLowerCase() === "v" && !/INPUT|TEXTAREA|SELECT/.test((e.target && e.target.tagName) || "")) {
        e.preventDefault();
        setGuestMode(!isGuestMode());
      }
    });
    const obs = new MutationObserver(syncModalPause);
    obs.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["hidden", "style", "class"] });
    syncModalPause();
  }

  window.addEventListener("hashchange", route);
  window.TitanExhibitions = { open, close, setGuestMode, isGuestMode, syncModalPause };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { mountLauncher(); initGovernor(); route(); });
  } else {
    mountLauncher();
    initGovernor();
    route();
  }
})();
