#!/usr/bin/env python3
"""
Incremental daily updater for luopan.com/radar.
Checks the last 30 days of 29 target journals (Crossref, print + electronic ISSNs)
and 20 followed scholars (OpenAlex), deduplicates against data/baseline.json,
enriches missing abstracts via OpenAlex, updates data/radar.json, and writes
a structured daily digest to data/daily/YYYY-MM-DD.{md,ris} when new items arrive.
"""

from pathlib import Path
import datetime
import html
import json
import re
import time
import urllib.parse
import urllib.request

ROOT      = Path(__file__).resolve().parents[1]
CFG_DIR   = ROOT / "config"
DATA_DIR  = ROOT / "data"
DAILY_DIR = DATA_DIR / "daily"
DAILY_DIR.mkdir(parents=True, exist_ok=True)

LOOKBACK_DAYS = 30
TODAY_UTC     = datetime.datetime.now(datetime.timezone.utc)
TODAY_CST     = (TODAY_UTC + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")
START_DATE    = (TODAY_UTC - datetime.timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%d")

PATS = {
    "ISD 隐式得分动态": r"implicit(?:ly)?[\s–—-]+score[\s–—-]+driven|implicit[^.]{0,50}score.driven",
    "GAS / DCS 得分动态": r"generali[sz]ed\s+autoregressive\s+score|score[\s–—-]+driven|dynamic\s+conditional\s+score|beta[\s–—-]*t[\s–—-]*(?:e?garch)",
    "波动率 / GARCH": r"volatilit|(?:^|\W)(?:[a-z-]*garch|arch|fiaparch|bekk|dcc(?:[\s–—-]+(?:midas|garch|x))?|go[\s–—-]*garch|o[\s–—-]*garch|deco)(?:\W|$)|conditional\s+heteros[ck]edastic|overnight\s+and\s+intraday|split[\s–—-]+session",
    "协方差矩阵": r"covariance\s+(?:matri|forecast|estim|model|dynamic|regulari|shrink)|(?:dynamic|conditional|realized|realised|integrated|large|sparse|high.dimensional|spot)\s+covariance|covariances|covariance[^.]{0,50}matri|wishart|f[\s–—-]+riesz|(?:^|\W)(?:m[\s–—-]*garch|multivariate\s+[a-z-]*garch|bekk|go[\s–—-]*garch|o[\s–—-]*garch)(?:\W|$)",
    "相关矩阵 / 依赖": r"correlation\s+(?:matri|forecast|model|dynamic)|(?:dynamic|conditional|partial|realized|realised|block|factor|cluster(?:ed)?)\s+correlation|correlations|copula|dependence\s+(?:matri|model|dynamic)|(?:dynamic|conditional|tail)\s+dependence|clustered?\s+factor|parametri[sz]ation\s+of\s+correlation|balanced\s+parametri[sz]ation",
    "VaR / ES / 尾部风险": r"value[\s–—-]+at[\s–—-]+risk|expected\s+shortfall|(?:^|\W)covar(?:\W|$)|tail\s+(?:risk|dependence|index|estimat|forecast|heterogeneity|connectedness)|extremal\s+connectedness|convolution[\s–—-]+t|extremal|extreme[\s–—-]+value|extreme\s+risk|downside\s+risk|systemic\s+risk|risk\s+(?:forecast|backtest)|conditional\s+quantile|quantile\s+(?:forecast|backtest|connectedness)",
    "组合风险 / 对冲": r"minimum[\s–—-]+variance|portfolio\s+(?:risk|optim|volatil|allocat)|hedg(?:e|ing)\s+(?:ratio|effectiveness|strateg)|risk\s+(?:spillover|contagion|network)|volatility\s+spillover|connectedness",
}
RE      = {k: re.compile(v, re.I) for k, v in PATS.items()}
MATRIX  = re.compile(r"covariance|correlation|copula|wishart", re.I)
HIGH    = re.compile(r"high[\s–—-]*dimension|large[\s–—-]*dimension|large\s+(?:covariance|correlation)|shrinkage|regulari[sz]|sparse|block|cluster|factor|spectral|cholesky", re.I)
EXCLUDE = re.compile(r"^(?:editorial|editor.s\s+(?:note|introduction)|acknowledg|list\s+of\s+reviewers|referees|front\s+matter|back\s+matter)", re.I)

NON_ECON_FIELDS = {
    "Chemistry", "Materials Science", "Medicine",
    "Biochemistry, Genetics and Molecular Biology",
    "Agricultural and Biological Sciences",
    "Pharmacology, Toxicology and Pharmaceutics",
    "Immunology and Microbiology",
}


def plain(s: str) -> str:
    txt = re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", " ", s or ""))).strip()
    return re.sub(r"^(?:abstract|summary)\s*[:.\-–—]?\s+", "", txt, flags=re.I).strip()


def get_json(url: str, timeout: int = 45) -> dict:
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "LuopanLiteratureRadar/1.0 (https://luopan.com; mailto:pluoszu@gmail.com)"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.load(f)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))


def reconstruct_abstract(inv_idx: dict | None) -> str:
    if not inv_idx:
        return ""
    pos = {}
    for w, idxs in inv_idx.items():
        for i in idxs:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def get_date(item: dict, key: str) -> str:
    parts = item.get(key, {}).get("date-parts", [[]])[0]
    return "-".join(str(v).zfill(4 if i == 0 else 2) for i, v in enumerate(parts))


def classify(title: str, abstract: str, is_scholar: bool = False) -> tuple:
    tm = [k for k, rx in RE.items() if rx.search(title)]
    am = [k for k, rx in RE.items() if rx.search(abstract)]
    tags = list(dict.fromkeys(tm + am))
    if is_scholar:
        tags.append("关注学者")
    isd = "ISD 隐式得分动态" in tags
    gas = "GAS / DCS 得分动态" in tags
    if isd or gas or (tm and MATRIX.search(title) and HIGH.search(title)) or (is_scholar and (tm or am)):
        priority = "A 核心方法候选"
    elif tm:
        priority = "B 主题相关候选"
    elif is_scholar:
        priority = "B 关注学者论文"
    else:
        priority = "C 摘要命中待核验"
    basis = "标题＋摘要" if (tm and am) else ("标题" if tm else ("摘要" if am else ("关注学者追踪" if is_scholar else "未命中")))
    return tags, priority, basis


def enrich_via_openalex(doi: str) -> tuple[str, str, int | None, list[str]]:
    if not doi:
        return "", "", None, []
    try:
        w = get_json(f"https://api.openalex.org/works/https://doi.org/{urllib.parse.quote(doi)}", timeout=20)
        ab = reconstruct_abstract(w.get("abstract_inverted_index"))
        loc = w.get("primary_location") or {}
        oa = (w.get("open_access") or {}).get("oa_url") or loc.get("pdf_url") or ""
        kws = [
            k.get("display_name", "").strip()
            for k in sorted(w.get("keywords") or [], key=lambda x: x.get("score") or 0, reverse=True)
            if k.get("display_name")
        ][:5]
        return ab, oa, w.get("cited_by_count"), kws
    except Exception:
        return "", "", None, []


def main() -> None:
    journals_cfg = json.loads((CFG_DIR / "journals.json").read_text(encoding="utf-8"))["journals"]
    scholars_cfg = json.loads((CFG_DIR / "scholars.json").read_text(encoding="utf-8"))["scholars"]
    baseline     = json.loads((DATA_DIR / "baseline.json").read_text(encoding="utf-8"))
    radar        = json.loads((DATA_DIR / "radar.json").read_text(encoding="utf-8"))

    seen_dois   = set(d.lower() for d in baseline.get("all_retrieved_dois", []) if d)
    seen_oa_ids = set(x for x in baseline.get("scholar_openalex_ids", []) if x)
    existing_row_dois = set(r.get("doi", "").lower() for r in radar["rows"] if r.get("doi"))

    errors = []
    new_journal_candidates = []
    new_scholar_works      = []

    # 1. Check 29 journals (last 30 days, print + electronic ISSNs)
    j_ok = 0
    for j in journals_cfg:
        issns = [x for x in [j.get("print_issn"), j.get("electronic_issn")] if x]
        j_failed = False
        for issn in issns:
            params = {
                "filter": f"from-pub-date:{START_DATE},type:journal-article",
                "rows": 200,
                "select": "DOI,title,author,container-title,published,published-online,published-print,issued,abstract",
            }
            url = f"https://api.crossref.org/journals/{issn}/works?" + urllib.parse.urlencode(params)
            try:
                data = get_json(url)
                for x in data.get("message", {}).get("items", []):
                    doi = (x.get("DOI") or "").strip().lower()
                    if not doi or doi in seen_dois:
                        continue
                    seen_dois.add(doi)
                    title = plain(" ".join(x.get("title", [])))
                    if EXCLUDE.search(title):
                        continue
                    abstract = plain(x.get("abstract", ""))
                    tags, priority, basis = classify(title, abstract, is_scholar=False)
                    if not tags:
                        continue
                    oa_url, cited, kws = "", None, []
                    ab_oa, oa_url, cited, kws = enrich_via_openalex(doi)
                    if not abstract and ab_oa:
                        abstract = ab_oa
                        tags, priority, basis = classify(title, abstract, is_scholar=False)
                    dt = get_date(x, "published-online") or get_date(x, "published") or get_date(x, "issued") or TODAY_CST
                    authors = "; ".join(
                        " ".join(filter(None, [a.get("given"), a.get("family")])) or a.get("name", "")
                        for a in x.get("author", [])
                    )
                    new_journal_candidates.append({
                        "t": title,
                        "a": authors,
                        "j": j["name"],
                        "jc": j["code"],
                        "d": dt,
                        "y": dt[:4],
                        "doi": doi,
                        "u": f"https://doi.org/{doi}",
                        "oa": oa_url,
                        "c": cited,
                        "p": priority,
                        "tp": tags,
                        "kw": kws,
                        "sc": "期刊题录",
                        "fs": [],
                        "ab": abstract[:900],
                        "ev": basis,
                        "rec": False,
                        "rn": "",
                        "gi": False,
                    })
                time.sleep(0.35)
            except Exception as e:
                j_failed = True
                errors.append(f"Crossref {j['code']} ({issn}): {str(e)[:80]}")
        if not j_failed:
            j_ok += 1

    # 2. Check 20 followed scholars (last 30 days on OpenAlex)
    s_ok = 0
    for s in scholars_cfg:
        params = {
            "filter": f"author.id:{s['openalex_id']},from_publication_date:{START_DATE}",
            "per-page": 50,
            "sort": "publication_date:desc",
            "select": "id,doi,title,publication_date,publication_year,type,primary_location,authorships,abstract_inverted_index,cited_by_count,open_access,primary_topic,keywords",
        }
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
        try:
            data = get_json(url)
            for w in data.get("results", []):
                oa_id = w.get("id", "")
                doi   = (w.get("doi") or "").replace("https://doi.org/", "").replace("http://doi.org/", "").strip().lower()
                if (oa_id and oa_id in seen_oa_ids) or (doi and doi in existing_row_dois):
                    continue
                field = ((w.get("primary_topic") or {}).get("field") or {}).get("display_name") or ""
                if field in NON_ECON_FIELDS:
                    continue
                if oa_id:
                    seen_oa_ids.add(oa_id)
                if doi:
                    seen_dois.add(doi)
                    existing_row_dois.add(doi)
                title    = (w.get("title") or "").strip()
                abstract = reconstruct_abstract(w.get("abstract_inverted_index"))
                tags, priority, basis = classify(title, abstract, is_scholar=True)
                loc = w.get("primary_location") or {}
                src = loc.get("source") or {}
                dt  = w.get("publication_date") or TODAY_CST
                authors = "; ".join(
                    (a.get("author") or {}).get("display_name", "")
                    for a in w.get("authorships", [])
                    if (a.get("author") or {}).get("display_name")
                )
                new_scholar_works.append({
                    "t": title,
                    "a": authors,
                    "j": (src.get("display_name") or "").strip() or (w.get("type") or "working-paper"),
                    "jc": "SCHOLAR_EXT",
                    "d": dt,
                    "y": str(w.get("publication_year") or dt[:4]),
                    "doi": doi,
                    "u": f"https://doi.org/{doi}" if doi else (loc.get("landing_page_url") or oa_id),
                    "oa": (w.get("open_access") or {}).get("oa_url") or loc.get("pdf_url") or "",
                    "c": w.get("cited_by_count") or 0,
                    "p": priority,
                    "tp": tags,
                    "kw": [
                        k.get("display_name", "").strip()
                        for k in sorted(w.get("keywords") or [], key=lambda x: x.get("score") or 0, reverse=True)
                        if k.get("display_name")
                    ][:5],
                    "sc": "关注学者拓展（目标刊外/工作论文）",
                    "fs": [s["name"]],
                    "ab": abstract[:900],
                    "ev": basis,
                    "rec": False,
                    "rn": "",
                    "gi": False,
                })
            s_ok += 1
            time.sleep(0.25)
        except Exception as e:
            errors.append(f"OpenAlex {s['name']}: {str(e)[:80]}")

    # Merge new items
    all_new = new_scholar_works + [x for x in new_journal_candidates if x["doi"] not in existing_row_dois]
    tier1 = [x for x in all_new if x["fs"] or x["p"].startswith("A")]
    tier2 = [x for x in all_new if x not in tier1]

    # Always update baseline & radar metadata
    baseline["as_of"]                = TODAY_CST
    baseline["all_retrieved_dois"]   = sorted(seen_dois)
    baseline["scholar_openalex_ids"] = sorted(seen_oa_ids)
    (DATA_DIR / "baseline.json").write_text(json.dumps(baseline, ensure_ascii=False, indent=2), encoding="utf-8")

    radar["updated_at"] = TODAY_CST
    if all_new:
        radar["rows"] = all_new + radar["rows"]
        radar["stats"]["selected"] = len(radar["rows"])
        radar["stats"]["retrieved_unique"] = len(seen_dois)
    (DATA_DIR / "radar.json").write_text(json.dumps(radar, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    health = f"检查完成：{j_ok}/{len(journals_cfg)} 刊、{s_ok}/{len(scholars_cfg)} 学者"
    if errors:
        health += f"（{len(errors)} 项接口异常）"

    if not all_new:
        print(f"[{TODAY_CST}] No new candidates. {health}")
        return

    # Write daily Markdown digest
    md_lines = [
        f"# 风险计量日报 · {TODAY_CST}",
        "",
        f"新增 **{len(tier1)}** 篇必看（关注学者 / A类核心方法）· **{len(tier2)}** 篇主题速览",
        "",
    ]
    if tier1:
        md_lines.append("## 🔴 第一层：必看精读")
        for idx, r in enumerate(tier1, 1):
            sch_tag = f"（★ 关注学者：{', '.join(r['fs'])}）" if r["fs"] else ""
            oa_link = f" · [PDF/OA]({r['oa']})" if r["oa"] else ""
            md_lines.extend([
                f"{idx}. **{r['t']}**{sch_tag}",
                f"   - 作者：{r['a']}",
                f"   - 来源：*{r['j']}*（{r['d']}）· [链接]({r['u']}){oa_link}",
                f"   - 标签：{' / '.join(r['tp'])} · 依据：{r['ev']}",
                f"   - 摘要：{r['ab'][:300] + ('...' if len(r['ab']) > 300 else '') if r['ab'] else '元数据未提供摘要'}",
                "",
            ])
    if tier2:
        md_lines.extend([
            "## 🟡 第二层：主题速览",
            "| 期刊 | 论文 | 标签 | 依据 |",
            "|---|---|---|---|",
        ])
        for r in tier2:
            md_lines.append(f"| {r['jc']} | [{r['t']}]({r['u']}) | {' / '.join(r['tp'])} | {r['ev']} |")
        md_lines.append("")

    md_lines.extend(["---", f"⚙️ **{health}**"])
    if errors:
        md_lines.append("异常明细：" + "; ".join(errors[:5]))

    (DAILY_DIR / f"{TODAY_CST}.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Write daily RIS
    ris_blocks = []
    for r in all_new:
        blk = [f"TY  - JOUR", f"TI  - {r['t']}", f"JO  - {r['j']}", f"PY  - {r['y']}"]
        if r["doi"]:
            blk.append(f"DO  - {r['doi']}")
        if r["u"]:
            blk.append(f"UR  - {r['u']}")
        for a in (r["a"] or "").split("; "):
            if a:
                blk.append(f"AU  - {a}")
        for t in r["tp"]:
            blk.append(f"KW  - {t}")
        blk.append("ER  - \n")
        ris_blocks.append("\n".join(blk))
    (DAILY_DIR / f"{TODAY_CST}.ris").write_text("\n".join(ris_blocks), encoding="utf-8")

    # Update daily/index.json
    idx_file = DAILY_DIR / "index.json"
    daily_idx = json.loads(idx_file.read_text(encoding="utf-8")) if idx_file.exists() else []
    daily_idx = [d for d in daily_idx if d.get("date") != TODAY_CST]
    daily_idx.insert(0, {
        "date": TODAY_CST,
        "tier1_count": len(tier1),
        "tier2_count": len(tier2),
        "health": health,
        "highlights": [
            {"title": r["t"], "authors": r["a"], "journal": r["j"], "url": r["u"]}
            for r in tier1[:5]
        ],
    })
    idx_file.write_text(json.dumps(daily_idx[:90], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{TODAY_CST}] Added {len(all_new)} papers (Tier1={len(tier1)}, Tier2={len(tier2)}). {health}")


if __name__ == "__main__":
    main()
