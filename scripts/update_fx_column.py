#!/usr/bin/env python3
"""Harvest Exchange Rate Comovement & Dollar Factor literature (2000-present).

Dedicated to the European Economic Review project column:
"Exchange Rate Comovement Beyond the Dollar".

Sources:
1. 8 international macro/finance top journals in config/fx_journals.json (Crossref + OpenAlex).
2. Existing 39-journal + working-paper catalog in data/radar.json (2000-present) matching FX themes.

Supports:
- --backfill : full 2000-present Crossref harvest of the 8 journals + full cross-extract from radar.json.
- (default)  : fast incremental 30-day Crossref update + cross-extract from radar.json.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "config" / "fx_journals.json"
RADAR_PATH = ROOT / "data" / "radar.json"
OUT_PATH = ROOT / "data" / "fx_comovement.json"

FIELDS = "DOI,title,author,container-title,published,published-online,published-print,issued,abstract"
EXCLUDE = re.compile(
    r"^(?:editorial|editor.s\s+(?:note|introduction)|acknowledg|list\s+of\s+reviewers|referees|front\s+matter|back\s+matter|book\s+review|erratum|corrigendum)",
    re.I,
)

# FX context gate (must be present for broad macro/shock terms)
FX_CTX = re.compile(
    r"exchange[\s\-–—]+rate|foreign[\s\-–—]+exchange|(?:^|\W)(?:fx|forex|currencies|currency)(?:\W|$)|"
    r"(?:u\.?s\.?\s+)?dollar|euro[\s\-–—]+area|exchange[\s\-–—]+market",
    re.I,
)

# Strong standalone FX-comovement/dollar phrases (no extra context needed)
STRONG_THEMES = {
    "FX Comovement & Dollar Factor": re.compile(
        r"(?:exchange[\s\-–—]+rate|currenc(?:y|ies)|fx)[\s\-–—]+(?:co[\s\-–—]*movement|correlation|dependence|factor|synchronicit)|"
        r"(?:co[\s\-–—]*movement|correlation)s?\s+(?:of|in|among|across)\s+(?:exchange[\s\-–—]+rate|currenc|fx)|"
        r"(?:global|broad|common)\s+dollar|dollar\s+(?:factor|cycle|dominance|safe[\s\-–—]+haven|smile|risk[\s\-–—]+factor)|"
        r"exchange[\s\-–—]+rate\s+disconnect",
        re.I,
    ),
    "Reference Currencies & Dominant Currency": re.compile(
        r"reference\s+currenc|anchor\s+currenc|currenc(?:y|ies)\s+bloc|dominant\s+currenc|"
        r"invoicing\s+currenc|vehicle\s+currenc|international\s+currenc(?:y|ies)|"
        r"(?:exchange[\s\-–—]+rate|currenc(?:y|ies))\s+(?:regime|peg|anchor|floor)",
        re.I,
    ),
    "GFC, Dollar Credit & Monetary Shocks": re.compile(
        r"global\s+financial\s+cycle|dollar\s+(?:funding|credit|debt|borrowing|liquidity|swap)|"
        r"foreign[\s\-–—]+currenc(?:y|ies)\s+(?:borrowing|debt|credit|funding|lending)",
        re.I,
    ),
    "Trade, GVC & Policy Uncertainty": re.compile(
        r"(?:trade\s+policy\s+uncertainty|global\s+value\s+chain|intermediate\s+goods|trade\s+network|trade\s+linkage)",
        re.I,
    ),
    "Geopolitical Risk, FXI & Spillovers": re.compile(
        r"(?:exchange[\s\-–—]+rate|currenc(?:y|ies)|fx)\s+(?:spillover|contagion|network|connectedness|intervention)|"
        r"foreign[\s\-–—]+exchange\s+intervention|(?:^|\W)fxi(?:\W|$)|"
        r"(?:geopolitical\s+risk|russia[\s\-–—]+ukraine|ukraine\s+war)|"
        r"(?:robust\s+similarity|equicorrelation|\bdeco\b)",
        re.I,
    ),
}

# Secondary combo terms that require FX_CTX in the title (or title+abstract)
MONETARY_SHOCK = re.compile(
    r"fomc|monetary\s+policy\s+(?:surprise|shock)|forward\s+guidance|path\s+factor|fed(?:eral\s+reserve)?\s+(?:tightening|easing|announcement|shock)",
    re.I,
)
TRADE_COMBO = re.compile(
    r"trade\s+policy\s+uncertainty|global\s+value\s+chain|intermediate\s+(?:goods|inputs)|trade\s+(?:integration|linkage|network|openness)",
    re.I,
)
GEO_COMBO = re.compile(
    r"geopolitical\s+risk|russia[\s\-–—]+ukraine|ukraine\s+war|sanction|robust\s+similarity|equicorrelation|\bdeco\b",
    re.I,
)

CORE_FX = re.compile(
    r"(?:exchange[\s\-–—]+rate|currenc(?:y|ies)|fx)[\s\-–—]+(?:co[\s\-–—]*movement|correlation|spillover|connectedness|network)|"
    r"dollar\s+(?:factor|cycle|dominance|funding|credit)|dominant\s+currenc|reference\s+currenc|anchor\s+currenc|"
    r"global\s+financial\s+cycle|foreign[\s\-–—]+exchange\s+intervention|invoicing\s+currenc",
    re.I,
)


def plain(s: str) -> str:
    txt = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", s or ""))).strip()
    return re.sub(r"^(?:abstract|summary)\s*[:.\-–—]?\s+", "", txt, flags=re.I).strip()


def recon_abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = {i: w for w, idxs in inv.items() for i in idxs}
    return plain(" ".join(pos[i] for i in sorted(pos)))


def get_date(item: dict, key: str) -> str:
    parts = item.get(key, {}).get("date-parts", [[]])[0]
    return "-".join(str(v).zfill(4 if i == 0 else 2) for i, v in enumerate(parts))


def fetch_json(url: str, timeout: int = 45) -> dict | None:
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "PluoEconLiteratureRadar/1.0 (mailto:pluoszu@gmail.com)"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.load(f)
        except Exception:
            if attempt == 3:
                return None
            time.sleep(min(3 * (attempt + 1), 12))
    return None


def classify_fx(title: str, abstract: str = "") -> tuple[list[str], str]:
    """Classify a paper into the 5 EER FX Comovement themes.

    Requires FX context in the title (or standalone FX/dollar/GFC phrase in the title)
    to maintain high precision across 27 years of general economics journals.
    """
    if not title or EXCLUDE.search(title):
        return [], ""
    has_fx_title = bool(FX_CTX.search(title))
    text = f"{title} {abstract}"
    tags: list[str] = []

    if STRONG_THEMES["FX Comovement & Dollar Factor"].search(title) or (
        has_fx_title and STRONG_THEMES["FX Comovement & Dollar Factor"].search(abstract)
    ):
        tags.append("FX Comovement & Dollar Factor")

    if STRONG_THEMES["Reference Currencies & Dominant Currency"].search(title) or (
        has_fx_title and STRONG_THEMES["Reference Currencies & Dominant Currency"].search(abstract)
    ):
        tags.append("Reference Currencies & Dominant Currency")

    if STRONG_THEMES["GFC, Dollar Credit & Monetary Shocks"].search(title) or (
        has_fx_title and (STRONG_THEMES["GFC, Dollar Credit & Monetary Shocks"].search(text) or MONETARY_SHOCK.search(title))
    ):
        tags.append("GFC, Dollar Credit & Monetary Shocks")

    if has_fx_title and TRADE_COMBO.search(text):
        tags.append("Trade, GVC & Policy Uncertainty")

    if (
        re.search(
            r"(?:exchange[\s\-–—]+rate|currenc(?:y|ies)|fx)\s+(?:spillover|contagion|network|connectedness|intervention)|foreign[\s\-–—]+exchange\s+intervention",
            title,
            re.I,
        )
        or (has_fx_title and GEO_COMBO.search(text))
    ):
        tags.append("Geopolitical Risk, FXI & Spillovers")

    if not tags:
        return [], ""
    prio = "A Core" if CORE_FX.search(title) else "B Related"
    return tags, prio


def harvest_crossref_journal(j: dict, start_date: str, end_date: str) -> tuple[int, list[dict]]:
    issn = j.get("print_issn") or j.get("electronic_issn")
    if not issn:
        return 0, []
    cursor = "*"
    total_seen = 0
    matched: list[dict] = []
    seen_local: set[str] = set()
    while cursor:
        url = f"https://api.crossref.org/journals/{issn}/works?" + urllib.parse.urlencode(
            {
                "filter": f"from-pub-date:{start_date},until-pub-date:{end_date},type:journal-article",
                "rows": 1000,
                "cursor": cursor,
                "select": FIELDS,
            }
        )
        raw = fetch_json(url, timeout=60)
        if not raw:
            break
        msg = raw.get("message", {})
        batch = msg.get("items", [])
        total_seen += len(batch)
        for x in batch:
            doi = (x.get("DOI") or "").strip().lower()
            if not doi or doi in seen_local:
                continue
            seen_local.add(doi)
            title = plain(" ".join(x.get("title", [])))
            ab = plain(x.get("abstract", ""))
            tags, prio = classify_fx(title, ab)
            if not tags:
                continue
            dstr = get_date(x, "published-online") or get_date(x, "published") or get_date(x, "issued") or start_date[:4]
            authors = "; ".join(
                " ".join(filter(None, [a.get("given"), a.get("family")])) or a.get("name", "")
                for a in x.get("author", [])
            )
            matched.append(
                {
                    "t": title,
                    "a": authors,
                    "j": j["name"],
                    "jc": j["code"],
                    "d": dstr,
                    "y": dstr[:4],
                    "doi": doi,
                    "u": f"https://doi.org/{doi}",
                    "oa": "",
                    "c": None,
                    "p": prio,
                    "tp": tags,
                    "kw": [],
                    "ab": ab[:900],
                }
            )
        cursor = msg.get("next-cursor") if len(batch) == 1000 else None
        time.sleep(0.35)
    return total_seen, matched


def enrich_openalex_batch(rows: list[dict]) -> None:
    need = [r for r in rows if r.get("doi") and (not r.get("ab") or r.get("c") is None or not r.get("kw"))]
    by_doi = {r["doi"].lower(): r for r in need}
    dois = list(by_doi.keys())
    for i in range(0, len(dois), 50):
        chunk = dois[i : i + 50]
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
            {
                "filter": "doi:" + "|".join(f"https://doi.org/{d}" for d in chunk),
                "per-page": 50,
                "select": "doi,abstract_inverted_index,cited_by_count,open_access,primary_location,keywords",
            }
        )
        d = fetch_json(url, timeout=45)
        if isinstance(d, dict):
            for w in d.get("results", []):
                dd = (w.get("doi") or "").replace("https://doi.org/", "").replace("http://doi.org/", "").strip().lower()
                r = by_doi.get(dd)
                if not r:
                    continue
                if not r.get("ab"):
                    r["ab"] = recon_abstract(w.get("abstract_inverted_index"))[:900]
                if r.get("c") is None and w.get("cited_by_count") is not None:
                    r["c"] = w.get("cited_by_count")
                if not r.get("oa"):
                    loc = w.get("primary_location") or {}
                    r["oa"] = (w.get("open_access") or {}).get("oa_url") or loc.get("pdf_url") or ""
                if not r.get("kw"):
                    r["kw"] = [
                        k.get("display_name", "").strip()
                        for k in sorted(w.get("keywords") or [], key=lambda x: x.get("score") or 0, reverse=True)
                        if k.get("display_name")
                    ][:5]
        time.sleep(0.2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true", help="Full 2000-present backfill of the 8 FX macro/intl journals")
    args = ap.parse_args()

    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    today_cst = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)).strftime("%Y-%m-%d")
    start_date = cfg["date_range"]["start"] if (args.backfill or not OUT_PATH.exists()) else (
        dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)
    ).strftime("%Y-%m-%d")

    existing = {"rows": [], "stats": {"journal_counts": {}}}
    if OUT_PATH.exists():
        try:
            existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    by_key: dict[str, dict] = {}
    for r in existing.get("rows", []):
        k = (r.get("doi") or re.sub(r"\W+", "", (r.get("t") or "").lower())).strip().lower()
        if k:
            by_key[k] = r

    j_counts = existing.get("stats", {}).get("journal_counts", {})
    new_rows: list[dict] = []

    # 1. Harvest the 8 dedicated macro/international economics top journals via Crossref
    for j in cfg["journals"]:
        seen, matched = harvest_crossref_journal(j, start_date, today_cst)
        jc = j_counts.get(j["code"], {"journal": j["name"], "retrieved": 0, "selected": 0})
        jc["journal"] = j["name"]
        if args.backfill or not OUT_PATH.exists():
            jc["retrieved"] = seen
        added = 0
        for r in matched:
            k = r["doi"].lower()
            if k not in by_key:
                by_key[k] = r
                new_rows.append(r)
                added += 1
        j_counts[j["code"]] = jc
        print(f"[FX Crossref] {j['code']:<6} ({start_date}..{today_cst}): scanned={seen:>5}, matched={len(matched):>3}, +new={added:>3}", flush=True)

    # Enrich newly added Crossref items via OpenAlex
    if new_rows:
        enrich_openalex_batch(new_rows)

    # 2. Cross-extract matching 2000+ FX comovement papers from our existing 39-journal & WP radar.json
    cross_added = 0
    if RADAR_PATH.exists():
        radar = json.loads(RADAR_PATH.read_text(encoding="utf-8"))
        for r in radar.get("rows", []):
            yr = str(r.get("y") or "")
            if yr.isdigit() and int(yr) < 2000:
                continue
            tags, prio = classify_fx(r.get("t", ""), r.get("ab", ""))
            if not tags:
                continue
            k = (r.get("doi") or re.sub(r"\W+", "", (r.get("t") or "").lower())).strip().lower()
            if not k or k in by_key:
                continue
            by_key[k] = {
                "t": r.get("t", ""),
                "a": r.get("a", ""),
                "j": r.get("j", ""),
                "jc": r.get("jc", ""),
                "d": r.get("d", ""),
                "y": yr,
                "doi": r.get("doi", ""),
                "u": r.get("u", ""),
                "oa": r.get("oa", ""),
                "c": r.get("c"),
                "p": prio,
                "tp": tags,
                "kw": r.get("kw", [])[:5],
                "ab": (r.get("ab") or "")[:900],
            }
            cross_added += 1
    print(f"[FX Cross-Extract from 39-journal radar.json (2000+)]: +new={cross_added}", flush=True)

    rows = sorted(by_key.values(), key=lambda r: (r.get("d") or "", r.get("t") or ""), reverse=True)
    for code, jc in j_counts.items():
        jc["selected"] = sum(1 for r in rows if r.get("jc") == code)

    out = {
        "updated_at": today_cst,
        "date_range": "2000-present",
        "stats": {
            "total": len(rows),
            "core_count": sum(1 for r in rows if (r.get("p") or "").startswith("A")),
            "with_abstract": sum(1 for r in rows if r.get("ab")),
            "journals_represented": len({r.get("j") for r in rows if r.get("j")}),
            "journal_counts": j_counts,
        },
        "rows": rows,
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"FX COLUMN DONE! total={len(rows)}, core={out['stats']['core_count']}, with_abs={out['stats']['with_abstract']}, size={OUT_PATH.stat().st_size/1024:.1f} KB",
        flush=True,
    )


if __name__ == "__main__":
    main()
