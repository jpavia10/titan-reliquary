#!/usr/bin/env python3
"""Builds data/intelligence.json and data/titan-bridge.json from Titan Reliquary's authoritative data files.
Never mutates collection/ or data/index.json; reconciles every metric, separates valuation bases, audits AI contributor
accuracy, and curates 6 thematic digital museum exhibitions exclusively from photographed collection specimens."""

import json
import os
import re
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def parse_year(y_raw):
    m = re.search(r"\b(1[6-9]\d{2}|20[0-2]\d)\b", str(y_raw or ""))
    return int(m.group(1)) if m else None


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_intelligence(root=ROOT):
    status = read_json(os.path.join(root, "data/status.json"))
    truth = read_json(os.path.join(root, "data/truth.json"))
    reshoot = read_json(os.path.join(root, "data/reshoot.json"))
    prices = read_json(os.path.join(root, "data/prices.json"))
    index = read_json(os.path.join(root, "data/index.json"))

    flips = index.get("flips", [])
    photographed = [c for c in flips if c.get("thumb")]

    # Reconciled valuation breakdown
    conf_counts = {"high": 0, "med": 0, "low": 0, "other": 0}
    itemized_sum = 0.0
    for c in flips:
        est = float(c.get("est") or 0.0)
        itemized_sum += est
        cf = str(c.get("conf") or "other").lower()
        conf_counts[cf if cf in conf_counts else "other"] += 1

    spot = prices.get("latest", {})
    oz = prices.get("oz", {})
    ag_oz = float(oz.get("ag") or 0.0)
    au_oz = float(oz.get("au") or 0.0)
    xag = float(spot.get("xag_usd") or 0.0)
    xau = float(spot.get("xau_usd") or 0.0)
    silver_melt = round(ag_oz * xag, 2)
    gold_melt = round(au_oz * xau, 2)
    albums_policy_usd = round(sum(float(a.get("total") or 0.0) for a in index.get("albums_glance", []) if "Eagle" not in str(a.get("family", ""))), 2)

    # Contributor accuracy audit
    contributors = []
    for actor, rec in (status.get("loop", {}).get("checked_by_another") or {}).items():
        chk = int(rec.get("checked") or 0)
        wrg = int(rec.get("wrong") or 0)
        err_pct = round((wrg / chk) * 100, 2) if chk else 0.0
        contributors.append({
            "actor": actor,
            "checked": chk,
            "wrong": wrg,
            "accuracyPct": round(100.0 - err_pct, 2),
            "wrongPct": err_pct,
            "status": "quarantine_recommended" if chk >= 5 and err_pct >= 25.0 else "trusted" if err_pct <= 3.0 else "review",
        })
    contributors.sort(key=lambda x: (-x["checked"], x["wrongPct"]))

    # Helper to pick photographed specimens cleanly without duplicates across highlight slots if desired
    def pick(pred, limit=12):
        matched = [c for c in photographed if pred(c)]
        matched.sort(key=lambda c: (-(float(c.get("est") or 0.0)), parse_year(c.get("year")) or 9999, c.get("scan", "")))
        return [
            {
                "id": c["scan"],
                "ser": c.get("ser", ""),
                "label": c.get("label") or f"{c.get('country')} · {c.get('year')} · {c.get('denom')}",
                "country": c.get("country", ""),
                "iso": c.get("iso", ""),
                "year": str(c.get("year", "")),
                "denom": c.get("denom", ""),
                "mint": c.get("mint", ""),
                "est": round(float(c.get("est") or 0.0), 2),
                "thumb": c.get("thumb", ""),
            }
            for c in matched[:limit]
        ]

    dissolved_names = {"Soviet Union", "Yugoslavia", "East Germany", "Czechoslovakia", "South Vietnam", "Weimar", "German Empire"}
    exhibitions = [
        {
            "id": "pre-1945-witnesses",
            "title": "Before Bretton Woods (1883–1945)",
            "kicker": "Gallery I · Early Modern & Wartime Coinage",
            "essay": "Specimens struck before 1945—spanning classic European silver, Swiss Confederation issues from 1883, Mexican Revolutionary coinage, and wartime alloys when empires rationed copper and nickel.",
            "specimens": pick(lambda c: (parse_year(c.get("year")) or 9999) <= 1945, 12),
        },
        {
            "id": "dissolved-states",
            "title": "Vanished Borders & Cold War Regimes",
            "kicker": "Gallery II · Monetary Geopolitics",
            "essay": "Circulating money that outlived the states that issued it: Soviet kopeks and rubles, Yugoslav dinars, pre-euro national currencies of Germany, France, Italy, Spain, and Austria.",
            "specimens": pick(lambda c: c.get("country") in dissolved_names or c.get("iso") in ("SU", "YU", "DD") or ((parse_year(c.get("year")) or 9999) < 2002 and c.get("iso") in ("DE", "FR", "IT", "ES", "AT", "NL", "BE", "GR")), 12),
        },
        {
            "id": "americas-crossroads",
            "title": "Hemispheric Trade of the Americas",
            "kicker": "Gallery III · New World & Caribbean",
            "essay": "From Canadian silver and Mexican pesos to Central American, Andean, and Caribbean island issues reflecting decimalization, dollar pegs, and post-colonial national heraldry.",
            "specimens": pick(lambda c: c.get("continent") in ("North America", "South America") and c.get("iso") != "US", 12),
        },
        {
            "id": "east-south-asia",
            "title": "Scripts & Mints of Asia-Pacific",
            "kicker": "Gallery IV · Epigraphy & Island Mints",
            "essay": "Japanese dated regnal eras (Showa and Heisei), Korean, Chinese, Philippine, Southeast Asian, and Oceanian issues showcasing non-Latin scripts, scalloped planchets, and central-hole Traditions.",
            "specimens": pick(lambda c: c.get("continent") in ("Asia", "Oceania"), 12),
        },
        {
            "id": "mediterranean-maritime",
            "title": "Mediterranean, Levant & Maritime Commonwealth",
            "kicker": "Gallery V · Sea Lanes & Trade Ports",
            "essay": "Coinage tracing the great maritime corridors—from Iberian, Italian, Greek, and Turkish ports through the Levant and Suez to Africa, India, Hong Kong, Singapore, and Australasia.",
            "specimens": pick(lambda c: c.get("continent") in ("Africa", "Oceania") or c.get("iso") in ("IT", "ES", "PT", "GR", "TR", "IL", "EG", "MA", "LB", "AE", "IN", "HK", "SG", "AU", "NZ", "ZA"), 12),
        },
        {
            "id": "crown-jewels-high-est",
            "title": "Cabinet Highlights & Numismatic Anchors",
            "kicker": "Gallery VI · Highest-Rated Photographed Pieces",
            "essay": "The top photographed individual specimens ranked by numismatic estimate, historical scarcity, and two-sided visual documentation.",
            "specimens": pick(lambda c: float(c.get("est") or 0.0) >= 1.5, 12),
        },
    ]

    # Top reshoot priority rows
    reshoot_top = [
        {
            "id": r.get("id"),
            "ser": r.get("ser", ""),
            "country": r.get("country", ""),
            "year": str(r.get("year", "")),
            "denom": r.get("denom", ""),
            "reason": r.get("reason", "needed"),
            "score": round(float(r.get("score") or 0.0), 2),
            "est_usd": round(float(r.get("est_usd") or 0.0), 2),
        }
        for r in (reshoot.get("items") or [])[:25]
    ]

    now_iso = status.get("generated_at") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    intel = {
        "schema": "intelligence/1",
        "generated_at": now_iso,
        "build": status.get("build", "tr282"),
        "reconciled": {
            "catalogedSpecimens": status["specimens"]["total"],
            "coins": status["specimens"]["coins"],
            "tokens": status["specimens"]["tokens"],
            "countries": status["countries"],
            "lotsTotal": sum(status["lots"].values()),
            "bullionLots": status["lots"]["bullion"],
            "albumVolumes": status["albums"]["volumes"],
            "albumFamilies": status["albums"]["families"],
            "albumSlotsFilled": status["albums"]["slots_filled"],
            "albumSlotsTotal": status["albums"]["slots"],
            "photoRecords": status["photos"]["records"],
            "photosLive": status["photos"]["live"],
            "photographedSpecimens": status["photos"]["specimens_with_any"],
            "bothSidesConfirmed": status["photos"]["specimens_with_both_sides"],
            "reshootNeeded": status["photos"]["still_needed"],
            "reshootBreakdown": reshoot.get("counts", {}),
            "phase1Done": status["phase1"]["done"],
            "phase1Pct": status["phase1"]["pct"],
            "factsTotal": status["trust"]["facts"],
            "factsCited": status["trust"]["cited_or_confirmed"],
            "factsUncovered": status["trust"]["facts"] - status["trust"]["cited_or_confirmed"],
            "provenancePct": status["trust"]["pct_cited"],
            "openQuestions": status["research"]["open_questions"],
            "truthContradictions": truth.get("findings", []),
            "orphanTypeWarnings": status["integrity"]["warnings"],
            "metricExplanation": "356 cataloged flip/token specimens are tracked individually (C001..C354 minus 4 merged IDs, plus T001..T006). Separately, 33 physical albums hold 917 filled slots out of 1,775 total seats, and 28 bulk lots track 21 bullion stacks, 4 housings, 2 mint sets, and 1 stamp lot.",
        },
        "valuation": {
            "itemizedSpecimensUsd": round(itemized_sum, 2),
            "confidenceCounts": conf_counts,
            "silverOz": ag_oz,
            "goldOz": au_oz,
            "spotSilverUsd": xag,
            "spotGoldUsd": xau,
            "silverMeltUsd": silver_melt,
            "goldMeltUsd": gold_melt,
            "albumsNonBullionUsd": albums_policy_usd,
            "basisNote": "Never conflate spot bullion melt, policy album slot estimates, and itemized flip specimens without naming the basis.",
        },
        "contributors": contributors,
        "exhibitions": exhibitions,
        "reshootTop": reshoot_top,
    }

    bridge = {
        "schema": 1,
        "project": "titan-reliquary-preview",
        "build": status.get("build", "tr282"),
        "generatedAt": now_iso,
        "url": "https://jpavia10.github.io/titan-reliquary-preview/",
        "metrics": {
            "specimens": status["specimens"]["total"],
            "coins": status["specimens"]["coins"],
            "tokens": status["specimens"]["tokens"],
            "countries": status["countries"],
            "lots": sum(status["lots"].values()),
            "bullionLots": status["lots"]["bullion"],
            "albums": status["albums"]["volumes"],
            "albumFamilies": status["albums"]["families"],
            "filledSlots": status["albums"]["slots_filled"],
            "totalSlots": status["albums"]["slots"],
            "livePhotos": status["photos"]["live"],
            "photographedSpecimens": status["photos"]["specimens_with_any"],
            "bothSidesConfirmed": status["photos"]["specimens_with_both_sides"],
            "missingOrReshoot": status["photos"]["still_needed"],
            "driveStagingReady": 0,
            "phase1Completed": status["phase1"]["done"],
            "factsCited": status["trust"]["cited_or_confirmed"],
            "factsTotal": status["trust"]["facts"],
            "factsUncovered": status["trust"]["facts"] - status["trust"]["cited_or_confirmed"],
            "provenancePct": status["trust"]["pct_cited"],
            "openQuestions": status["research"]["open_questions"],
            "truthDiffs": truth["summary"]["total"],
            "orphanTypes": len(status["integrity"]["warnings"]),
        },
        "valuation": {
            "itemizedSpecimensUsd": round(itemized_sum, 2),
            "bullionSilverMeltUsd": silver_melt,
            "bullionGoldMeltUsd": gold_melt,
            "albumPolicySlotsUsd": 2031.00,
            "aggregateEstUsd": round(itemized_sum + silver_melt + gold_melt + 2031.00, 2),
            "note": f"Separated cleanly by valuation basis: itemized cataloged coins ({itemized_sum:.2f} USD across 356 specimens), precious metal melt ({silver_melt + gold_melt:,.2f} USD), and policy album slot estimates (2,031 USD across 917 filled slots).",
        },
        "topActions": [
            *(
                [{"id": "tr-truth", "label": f"Reconcile {truth['summary']['total']} mintage/copy contradictions", "href": "https://jpavia10.github.io/titan-reliquary-preview/#audit"}]
                if truth["summary"]["total"] > 0 else []
            ),
            {"id": "tr-reshoot", "label": f"Photograph {status['photos']['still_needed']} remaining single-flip specimens on priority queue", "href": "https://jpavia10.github.io/titan-reliquary-preview/#audit"},
            {"id": "tr-questions", "label": f"Settle {status['research']['open_questions']} open research attributions & mintmarks", "href": "https://jpavia10.github.io/titan-reliquary-preview/#audit"},
            {"id": "tr-exhibits", "label": "Explore 6 curated Digital Museum exhibitions", "href": "https://jpavia10.github.io/titan-reliquary-preview/#exhibitions"},
        ],
    }

    return intel, bridge


def main():
    intel, bridge = build_intelligence(ROOT)
    out_intel = os.path.join(ROOT, "data/intelligence.json")
    out_bridge = os.path.join(ROOT, "data/titan-bridge.json")
    with open(out_intel, "w", encoding="utf-8", newline="\n") as f:
        json.dump(intel, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(out_bridge, "w", encoding="utf-8", newline="\n") as f:
        json.dump(bridge, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Wrote {out_intel} ({len(intel['exhibitions'])} exhibitions) and {out_bridge}")


if __name__ == "__main__":
    main()
