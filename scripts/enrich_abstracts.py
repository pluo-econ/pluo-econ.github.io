#!/usr/bin/env python3
"""
Batch-enriches data/radar.json with abstracts, citation counts, and open-access
PDF links from OpenAlex (50 DOIs per request, pure stdlib).
"""

from pathlib import Path
import json
import time
import urllib.parse
import urllib.request

ROOT       = Path(__file__).resolve().parents[1]
RADAR_FILE = ROOT / "data/radar.json"
BATCH_SIZE = 50


def reconstruct_abstract(inv_idx: dict | None) -> str:
    if not inv_idx:
        return ""
    pos = {}
    for w, idxs in inv_idx.items():
        for i in idxs:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def fetch_batch(dois: list[str]) -> list[dict]:
    doi_filter = "|".join(f"https://doi.org/{d}" for d in dois)
    params = {
        "filter": f"doi:{doi_filter}",
        "per-page": BATCH_SIZE,
        "select": "doi,abstract_inverted_index,cited_by_count,open_access,primary_location,keywords",
    }
    url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "LuopanLiteratureRadar/1.0 (https://luopan.com; mailto:pluoszu@gmail.com)"},
            )
            with urllib.request.urlopen(req, timeout=45) as f:
                return json.load(f).get("results", [])
        except Exception as e:
            if attempt == 3:
                print("BATCH ERR:", str(e)[:100], flush=True)
                return []
            time.sleep(2 * (attempt + 1))
    return []


def main() -> None:
    radar = json.loads(RADAR_FILE.read_text(encoding="utf-8"))
    rows  = radar["rows"]

    # Target rows missing abstract OR missing citation count OR missing keywords (with a valid DOI)
    targets = [r for r in rows if r.get("doi") and (not r.get("ab") or r.get("c") is None or "kw" not in r)]
    by_doi  = {r["doi"].lower(): r for r in targets}
    dois    = list(by_doi.keys())
    print(f"Enriching {len(dois)} unique DOIs in {(len(dois) + BATCH_SIZE - 1) // BATCH_SIZE} batches...", flush=True)

    added_ab = 0
    added_c  = 0
    added_oa = 0
    added_kw = 0

    for i in range(0, len(dois), BATCH_SIZE):
        chunk = dois[i : i + BATCH_SIZE]
        results = fetch_batch(chunk)
        for w in results:
            d = (w.get("doi") or "").replace("https://doi.org/", "").replace("http://doi.org/", "").strip().lower()
            r = by_doi.get(d)
            if not r:
                continue
            if not r.get("ab"):
                ab = reconstruct_abstract(w.get("abstract_inverted_index"))
                if ab:
                    r["ab"] = ab[:900]
                    added_ab += 1
            if r.get("c") is None and w.get("cited_by_count") is not None:
                r["c"] = w.get("cited_by_count")
                added_c += 1
            if not r.get("oa"):
                loc = w.get("primary_location") or {}
                oa  = (w.get("open_access") or {}).get("oa_url") or loc.get("pdf_url") or ""
                if oa:
                    r["oa"] = oa
                    added_oa += 1
            if "kw" not in r or not r["kw"]:
                kws = [
                    k.get("display_name", "").strip()
                    for k in sorted(w.get("keywords") or [], key=lambda x: x.get("score") or 0, reverse=True)
                    if k.get("display_name")
                ][:5]
                r["kw"] = kws
                if kws:
                    added_kw += 1

        if (i // BATCH_SIZE + 1) % 20 == 0 or i + BATCH_SIZE >= len(dois):
            print(
                f"Progress {min(i + BATCH_SIZE, len(dois))}/{len(dois)} | +abstract={added_ab} | +cited={added_c} | +oa={added_oa} | +kw={added_kw}",
                flush=True,
            )
        time.sleep(0.25)

    # Ensure every row has kw list
    for r in rows:
        if "kw" not in r:
            r["kw"] = []

    # Update journal abstract counts in stats
    jc = radar.get("stats", {}).get("journal_counts", {})
    for code, info in jc.items():
        enriched_cnt = sum(1 for r in rows if r.get("jc") == code and r.get("ab"))
        info["with_abstract"] = max(info.get("with_abstract", 0), enriched_cnt)
    radar["stats"]["with_abstract"] = sum(1 for r in rows if r.get("ab"))

    RADAR_FILE.write_text(json.dumps(radar, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total_ab = sum(1 for r in rows if r.get("ab"))
    total_kw = sum(1 for r in rows if r.get("kw"))
    print(f"DONE! Abstracts: {total_ab}/{len(rows)} ({total_ab / len(rows):.1%}) | Keywords: {total_kw}/{len(rows)} ({total_kw / len(rows):.1%}) | size={RADAR_FILE.stat().st_size / 1024 / 1024:.2f} MB", flush=True)


if __name__ == "__main__":
    main()
