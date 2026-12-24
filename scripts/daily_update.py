#!/usr/bin/env python3
"""
Incremental daily updater for luopan.com/radar.
Checks the last 30 days of configured target journals (Crossref, print + electronic ISSNs)
and followed scholars (OpenAlex), deduplicates against data/baseline.json,
enriches missing abstracts via OpenAlex, updates data/radar.json, and writes
a structured daily digest to data/daily/YYYY-MM-DD.{md,ris} when new items arrive.
"""

from __future__ import annotations

from email.message import EmailMessage
from pathlib import Path
import datetime
import html
import json
import os
import re
import smtplib
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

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


def build_ris_text(items: list[dict]) -> str:
    blocks = []
    for r in items:
        blk = ["TY  - JOUR", f"TI  - {r['t']}", f"JO  - {r['j']}", f"PY  - {r['y']}"]
        if r.get("doi"):
            blk.append(f"DO  - {r['doi']}")
        if r.get("u"):
            blk.append(f"UR  - {r['u']}")
        if r.get("oa"):
            blk.append(f"L1  - {r['oa']}")
        if r.get("ab"):
            blk.append(f"AB  - {r['ab'].replace(chr(10), ' ').replace(chr(13), ' ')}")
        for a in (r.get("a") or "").split("; "):
            if a:
                blk.append(f"AU  - {a}")
        for t in (r.get("kw") or r.get("tp") or []):
            if t != "关注学者":
                blk.append(f"KW  - {t}")
        blk.append("ER  - \n")
        blocks.append("\n".join(blk))
    return "\n".join(blocks)


def send_email_digest(
    date_str: str,
    tier1: list[dict],
    total_new: int,
    health: str,
    ris_bytes: bytes,
    is_test: bool = False,
) -> bool:
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_pass = os.environ.get("SMTP_PASS", "").strip()
    email_to  = os.environ.get("EMAIL_TO", "").strip() or smtp_user or "pluoszu@gmail.com"
    smtp_host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", "465"))

    if not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP credentials unavailable; retaining pending digest")

    receipt_path = DATA_DIR / "email_delivery.json"
    receipts = json.loads(receipt_path.read_text()) if receipt_path.exists() else {}
    previous = receipts.get(date_str, {}).get("status") if not is_test else None
    if previous == "sent":
        print("[EMAIL] Daily digest already sent; retaining new items for the next day.")
        return False
    if previous in ("sending", "delivery_unknown"):
        raise RuntimeError("Prior SMTP delivery uncertain; check delivery before manually retrying")

    def receipt(status):
        if is_test:
            return
        receipts[date_str] = {"status": status, "at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        tmp = receipt_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(receipts, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(receipt_path)

    # Sort Tier 1: followed scholars first, then GAS/ISD, then newest; cap at 5
    def rank_key(r: dict) -> tuple:
        has_sch = 0 if r.get("fs") else 1
        has_gas = 0 if any("GAS" in x or "ISD" in x for x in r.get("tp", [])) else 1
        return (has_sch, has_gas, -(int(r.get("y") or 0)))

    picks = sorted(tier1, key=rank_key)[:5]
    sch_cnt  = sum(1 for r in picks if r.get("fs"))
    core_cnt = len(picks) - sch_cnt
    venues   = ", ".join(list(dict.fromkeys((r.get("jc") if r.get("jc") and r.get("jc") != "SCHOLAR_EXT" else (r.get("j") or "Working Paper")[:18]) for r in picks))[:3])

    prefix = "[TEST] " if is_test else ""
    parts = []
    if sch_cnt:
        parts.append(f"{sch_cnt} 篇关注学者")
    if core_cnt:
        parts.append(f"{core_cnt} 篇核心方法")
    subj_summary = " · ".join(parts) if parts else f"{len(picks)} 篇精选"
    subject = f"{prefix}[Research Digest · {date_str[5:]}] {subj_summary}" + (f"（{venues}）" if venues else "")

    # Build clean HTML cards (matching pluo-econ.github.io editorial palette)
    cards_html = []
    plain_lines = [f"Financial Econometrics & Risk Research · {date_str}", f"今日新增 {total_new} 篇，精选 {len(picks)} 篇：", ""]
    for i, r in enumerate(picks, 1):
        badge = f"★ {', '.join(r['fs'])}" if r.get("fs") else "Core Method"
        badge_bg = "#efe9fb" if r.get("fs") else "#e9f3f3"
        badge_fg = "#4f2d8c" if r.get("fs") else "#0f6266"
        kws = ", ".join((r.get("kw") or [])[:5])
        ab_snip = (r.get("ab") or "")[:240]
        if len(r.get("ab") or "") > 240:
            ab_snip += "..."
        oa_html = (
            f' &middot; <a href="{html.escape(r["oa"])}" style="color:#1e6b45;font-weight:600;text-decoration:none">Free PDF ↗</a>'
            if r.get("oa") else ""
        )
        doi_html = (
            f'<div style="font-size:12px;color:#5a6a78;font-family:ui-monospace,Menlo,monospace;margin-top:4px">DOI: {html.escape(r["doi"])}</div>'
            if r.get("doi") else ""
        )
        cards_html.append(f"""
        <div style="padding:16px 0;border-bottom:1px solid #e5e9ee">
          <div style="margin-bottom:6px">
            <span style="display:inline-block;font-size:11.5px;font-weight:600;padding:2px 8px;border-radius:4px;background:{badge_bg};color:{badge_fg}">{html.escape(badge)}</span>
          </div>
          <a href="{html.escape(r['u'])}" style="font-family:Georgia,serif;font-size:17px;font-weight:600;color:#16202a;text-decoration:none;line-height:1.35">{html.escape(r['t'])}</a>
          <div style="font-size:13px;color:#5a6a78;margin-top:5px">
            {html.escape(r.get('a', ''))}<br>
            <strong style="color:#2b3b48">{html.escape(r.get('j', ''))}</strong> &middot; {html.escape(r.get('d', ''))}{oa_html}
          </div>
          {f'<div style="font-size:12.5px;color:#0f6266;margin-top:6px">Keywords: {html.escape(kws)}</div>' if kws else ''}
          {f'<div style="font-size:13.5px;color:#2f3e4b;margin-top:6px;line-height:1.6">{html.escape(ab_snip)}</div>' if ab_snip else ''}
          {doi_html}
        </div>
        """)
        plain_lines.append(f"{i}. {r['t']} ({r['j']}, {r['d']})\n   {r['a']}\n   {r['u']}" + (f"\n   PDF: {r['oa']}" if r.get("oa") else ""))

    more_note = (
        f"（其余 {total_new - len(picks)} 篇已自动收录至网站）"
        if total_new > len(picks) else ""
    )
    html_body = f"""<!doctype html>
<html><body style="margin:0;padding:24px;background:#fafaf8;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#16202a">
  <div style="max-width:680px;margin:0 auto;background:#ffffff;border:1px solid #e5e9ee;border-top:3px solid #0f6266;border-radius:6px;padding:26px 28px">
    <h2 style="font-family:Georgia,serif;font-size:22px;font-weight:600;margin:0 0 6px;color:#16202a">Financial Econometrics &amp; Risk Research</h2>
    <p style="margin:0 0 16px;font-size:13.5px;color:#5a6a78">
      {date_str} 每日精选 · 今日共新增 <strong>{total_new}</strong> 篇，精选 <strong>{len(picks)}</strong> 篇{more_note}
    </p>
    {''.join(cards_html)}
    <div style="margin-top:18px;font-size:13px;color:#5a6a78;line-height:1.7">
      <a href="https://pluo-econ.github.io/?watchlist=1" style="color:#0f6266;font-weight:600;text-decoration:none">打开完整文献库（含关注学者视图）→</a><br>
      <span>附件 <code>{date_str}.ris</code> 可双击直接导入 Zotero（含免费 PDF 链接、摘要与关键词）。</span><br>
      <span style="font-size:12px;color:#7b8a97">运行体检：{html.escape(health)}</span>
    </div>
  </div>
</body></html>"""

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"]    = f"Research Digest <{smtp_user}>"
    msg["To"]      = email_to
    msg.set_content("\n".join(plain_lines))
    msg.add_alternative(html_body, subtype="html")
    msg.add_attachment(
        ris_bytes,
        maintype="application",
        subtype="x-research-info-systems",
        filename=f"{date_str}.ris",
    )

    with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30) as server:
        server.login(smtp_user, smtp_pass)
        receipt("sending")
        try:
            server.send_message(msg)
        except Exception:
            receipt("delivery_unknown")
            raise
    receipt("sent")
    print(f"[EMAIL] Sent digest to {email_to}: {subject}", flush=True)
    return True


def record_email_error(error):
    path = DATA_DIR / "health.json"
    report = json.loads(path.read_text()) if path.exists() else {}
    report["email_error"] = str(error)[:300]
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


def harvest_working_papers(
    seen_dois: set[str],
    existing_titles: set[str],
    start_date: str,
    errors: list[str],
    max_per_source: int = 120,
) -> tuple[list[dict], int]:
    """Harvest recent English working papers from arXiv, NBER, Tinbergen Institute, and SSRN.

    Uses strict title-level keyword matching to keep high signal-to-noise ratio.
    """
    results: list[dict] = []
    wp_ok = 0

    def maybe_add(
        title: str,
        authors: str,
        venue: str,
        jc: str,
        pub_date: str,
        doi: str,
        url: str,
        oa: str,
        abstract: str,
        kws: list[str] | None = None,
    ) -> None:
        ti = plain(title)
        if not ti or EXCLUDE.search(ti):
            return
        dl = (doi or "").strip().lower()
        tl = re.sub(r"\W+", "", ti.lower())
        if (dl and dl in seen_dois) or (tl in existing_titles):
            return
        # Strict title-level match for working papers to prevent catalog noise
        tm = [k for k, rx in RE.items() if rx.search(ti)]
        if not tm:
            return
        ab = plain(abstract)
        tags, priority, basis = classify(ti, ab, is_scholar=False)
        if not tags:
            return
        if dl:
            seen_dois.add(dl)
        existing_titles.add(tl)
        results.append({
            "t": ti,
            "a": authors,
            "j": venue,
            "jc": jc,
            "d": pub_date or TODAY_CST,
            "y": (pub_date or TODAY_CST)[:4],
            "doi": dl,
            "u": url or (f"https://doi.org/{dl}" if dl else ""),
            "oa": oa,
            "c": None,
            "p": priority,
            "tp": tags,
            "kw": (kws or [])[:5],
            "sc": f"工作论文（{jc}）",
            "fs": [],
            "ab": ab[:900],
            "ev": basis,
            "rec": False,
            "rn": "",
            "gi": False,
        })

    # 1. arXiv (econ.EM, q-fin.ST, q-fin.RM, stat.ME)
    try:
        q = urllib.parse.quote("(cat:econ.EM OR cat:q-fin.ST OR cat:q-fin.RM OR cat:stat.ME)")
        ns = {"a": "http://www.w3.org/2005/Atom"}
        entries = []
        page_size = min(max_per_source, 200)
        for page in range(200):
            arxiv_url = (
                f"https://export.arxiv.org/api/query?search_query={q}"
                f"&sortBy=submittedDate&sortOrder=descending&start={page * page_size}&max_results={page_size}"
            )
            req = urllib.request.Request(arxiv_url, headers={"User-Agent": "PluoEconLiteratureRadar/1.0"})
            with urllib.request.urlopen(req, timeout=35) as response:
                root = ET.fromstring(response.read())
            batch = root.findall("a:entry", ns)
            # Atom errors can also be encoded as an entry; do not count them as success.
            if any((e.findtext("a:id", "", ns) or "").endswith('/errors') for e in batch):
                raise RuntimeError("arXiv API error feed")
            entries.extend(batch)
            dates = [(e.findtext("a:published", "", ns) or "")[:10] for e in batch]
            if len(batch) < page_size or any(d and d < start_date for d in dates):
                break
            time.sleep(3)
        else:
            raise RuntimeError("arXiv pagination limit reached; incomplete source")
        for entry in entries:
            pub = (entry.findtext("a:published", "", ns) or "")[:10]
            if pub and pub < start_date:
                continue
            eid = (entry.findtext("a:id", "", ns) or "").strip()
            aid = eid.split("/abs/")[-1].split("v")[0] if "/abs/" in eid else ""
            title = entry.findtext("a:title", "", ns) or ""
            summary = entry.findtext("a:summary", "", ns) or ""
            authors = "; ".join(
                (au.findtext("a:name", "", ns) or "").strip()
                for au in entry.findall("a:author", ns)
                if (au.findtext("a:name", "", ns) or "").strip()
            )
            cats = [c.attrib.get("term", "") for c in entry.findall("a:category", ns)][:3]
            doi = f"10.48550/arxiv.{aid}" if aid else ""
            pdf_u = f"https://arxiv.org/pdf/{aid}.pdf" if aid else ""
            maybe_add(
                title=title,
                authors=authors,
                venue=f"arXiv ({cats[0]})" if cats else "arXiv",
                jc="arXiv",
                pub_date=pub,
                doi=doi,
                url=eid,
                oa=pdf_u,
                abstract=summary,
                kws=cats,
            )
        wp_ok += 1
    except Exception as e:
        errors.append(f"WP arXiv: {str(e)[:80]}")

    # 2. NBER Working Papers (Crossref prefix 10.3386)
    try:
        nber_url = "https://api.crossref.org/prefixes/10.3386/works?" + urllib.parse.urlencode({
            "filter": f"from-pub-date:{start_date}",
            "rows": min(max_per_source, 200),
            "select": "DOI,title,author,published,issued,abstract",
        })
        raw = get_paginated_metadata(nber_url)
        for x in raw.get("message", {}).get("items", []):
            doi = (x.get("DOI") or "").strip().lower()
            title = " ".join(x.get("title", []))
            authors = "; ".join(
                " ".join(filter(None, [a.get("given"), a.get("family")])) or a.get("name", "")
                for a in x.get("author", [])
            )
            pub = get_date(x, "published") or get_date(x, "issued") or TODAY_CST
            maybe_add(
                title=title,
                authors=authors,
                venue="NBER Working Paper",
                jc="NBER",
                pub_date=pub,
                doi=doi,
                url=f"https://doi.org/{doi}" if doi else "",
                oa="",
                abstract=x.get("abstract", ""),
            )
        wp_ok += 1
    except Exception as e:
        errors.append(f"WP NBER: {str(e)[:80]}")

    # 3. Independent official Tinbergen catalogue, with year-aware pagination.
    try:
        from tinbergen_source import harvest
        for paper in harvest(start_date, lambda title: any(rx.search(title) for rx in RE.values())):
            maybe_add(**paper)
        wp_ok += 1
    except Exception as e:
        errors.append(f"WP Tinbergen: {str(e)[:160]}")

    # 4. SSRN Working Papers (Crossref prefix 10.2139, focused econometrics queries)
    try:
        ssrn_queries = [
            "GARCH MGARCH score-driven GAS volatility",
            "covariance matrix correlation matrix high-dimensional",
            "value-at-risk expected shortfall tail risk connectedness",
        ]
        for sq in ssrn_queries:
            ssrn_url = "https://api.crossref.org/prefixes/10.2139/works?" + urllib.parse.urlencode({
                "query.title": sq,
                "filter": f"from-pub-date:{start_date}",
                "rows": 50,
                "select": "DOI,title,author,published,issued,abstract",
            })
            raw = get_paginated_metadata(ssrn_url)
            for x in raw.get("message", {}).get("items", []):
                doi = (x.get("DOI") or "").strip().lower()
                title = " ".join(x.get("title", []))
                authors = "; ".join(
                    " ".join(filter(None, [a.get("given"), a.get("family")])) or a.get("name", "")
                    for a in x.get("author", [])
                )
                pub = get_date(x, "published") or get_date(x, "issued") or TODAY_CST
                maybe_add(
                    title=title,
                    authors=authors,
                    venue="SSRN Working Paper",
                    jc="SSRN",
                    pub_date=pub,
                    doi=doi,
                    url=f"https://doi.org/{doi}" if doi else "",
                    oa="",
                    abstract=x.get("abstract", ""),
                )
            time.sleep(0.25)
        wp_ok += 1
    except Exception as e:
        errors.append(f"WP SSRN: {str(e)[:80]}")

    # 5. IDEAS / RePEc NEP official RSS (Time Series, Econometrics, Risk Management, Financial Markets)
    try:
        nep_feeds = [
            ("nep-ets", "IDEAS/RePEc (NEP-ETS)"),
            ("nep-ecm", "IDEAS/RePEc (NEP-ECM)"),
            ("nep-rmg", "IDEAS/RePEc (NEP-RMG)"),
            ("nep-fmk", "IDEAS/RePEc (NEP-FMK)"),
        ]
        rss_ns = "{http://purl.org/rss/1.0/}"
        dc_ns  = "{http://purl.org/dc/elements/1.1/}"
        for code, venue_lbl in nep_feeds:
            nep_url = f"https://nep.repec.org/rss/{code}.rss.xml"
            req = urllib.request.Request(
                nep_url,
                headers={"User-Agent": "PluoEconLiteratureRadar/1.0 (mailto:pluoszu@gmail.com)"},
            )
            with urllib.request.urlopen(req, timeout=25) as r:
                xml_bytes = r.read()
            root = ET.fromstring(xml_bytes)
            items = root.findall(f".//{rss_ns}item") or root.findall(".//item")
            for it in items:
                title = (it.findtext(f"{rss_ns}title") or it.findtext("title") or "").strip()
                link  = (it.findtext(f"{rss_ns}link") or it.findtext("link") or "").strip()
                desc  = (it.findtext(f"{rss_ns}description") or it.findtext("description") or "").strip()
                pub   = (it.findtext(f"{dc_ns}date") or "").strip()
                if pub and len(pub) == 7:
                    pub = f"{pub}-01"
                authors = "; ".join(
                    (c.text or "").strip()
                    for c in it.findall(f"{dc_ns}creator")
                    if (c.text or "").strip()
                )
                maybe_add(
                    title=title,
                    authors=authors,
                    venue=venue_lbl,
                    jc="IDEAS/RePEc",
                    pub_date=pub or TODAY_CST,
                    doi="",
                    url=link,
                    oa="",
                    abstract=desc,
                    kws=[code],
                )
            time.sleep(0.2)
        wp_ok += 1
    except Exception as e:
        errors.append(f"WP IDEAS/RePEc: {str(e)[:80]}")

    return results, wp_ok


def get_paginated_metadata(url):
    """Collect all pages; a request failure aborts this source instead of claiming completeness."""
    parts = urllib.parse.urlsplit(url)
    params = dict(urllib.parse.parse_qsl(parts.query))
    crossref = "api.crossref.org" in parts.netloc
    if crossref:
        # Crossref rejects combining cursor pagination with sort/order on published dates.
        params.pop("sort", None)
        params.pop("order", None)
    cursor = "*"
    items = []
    first = None
    for page in range(200):
        params["cursor"] = cursor
        request_url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(params), parts.fragment))
        data = get_json(request_url)
        if first is None:
            first = data
        batch = data.get("message", {}).get("items", []) if crossref else data.get("results", [])
        items.extend(batch)
        if crossref:
            cursor = data.get("message", {}).get("next-cursor")
            if not cursor or len(batch) < int(params.get("rows", 200)):
                first["message"]["items"] = items
                return first
        else:
            cursor = data.get("meta", {}).get("next_cursor")
            if not cursor or not batch:
                first["results"] = items
                return first
        time.sleep(0.35)
    raise RuntimeError("Pagination safety limit reached; source is incomplete")


def main() -> None:
    if "--test-email" in sys.argv:
        radar = json.loads((DATA_DIR / "radar.json").read_text(encoding="utf-8"))
        sample = [r for r in radar["rows"] if r.get("p", "").startswith("A") or r.get("fs")][:3]
        ris_bytes = build_ris_text(sample).encode("utf-8")
        send_email_digest(
            TODAY_CST,
            sample,
            total_new=len(sample),
            health="测试模式：仅测试邮件投递，未执行本次来源抓取",
            ris_bytes=ris_bytes,
            is_test=True,
        )
        return

    journals_cfg = json.loads((CFG_DIR / "journals.json").read_text(encoding="utf-8"))["journals"]
    scholars_cfg = json.loads((CFG_DIR / "scholars.json").read_text(encoding="utf-8"))["scholars"]
    baseline     = json.loads((DATA_DIR / "baseline.json").read_text(encoding="utf-8"))
    radar        = json.loads((DATA_DIR / "radar.json").read_text(encoding="utf-8"))

    seen_dois   = set(d.lower() for d in baseline.get("all_retrieved_dois", []) if d)
    seen_oa_ids = set(x for x in baseline.get("scholar_openalex_ids", []) if x)
    existing_row_dois = set(r.get("doi", "").lower() for r in radar["rows"] if r.get("doi"))

    existing_rows_by_doi = {r.get("doi", "").lower(): r for r in radar["rows"] if r.get("doi")}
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
                "filter": f"from-index-date:{START_DATE},from-pub-date:1982-01-01,type:journal-article",
                "rows": 200,
                "select": "DOI,title,author,container-title,published,published-online,published-print,issued,abstract",
            }
            url = f"https://api.crossref.org/journals/{issn}/works?" + urllib.parse.urlencode(params)
            try:
                data = get_paginated_metadata(url)
                for x in data.get("message", {}).get("items", []):
                    doi = (x.get("DOI") or "").strip().lower()
                    if not doi:
                        continue
                    if doi in seen_dois:
                        old = existing_rows_by_doi.get(doi)
                        indexed_abstract = plain(x.get("abstract", ""))
                        if old is not None:
                            if not old.get("ab") and indexed_abstract:
                                tags, priority, basis = classify(old.get("t", ""), indexed_abstract, is_scholar=bool(old.get("fs")))
                                old.update(ab=indexed_abstract[:900], tp=tags, p=priority, ev=basis,
                                           abstract_reassessment={"at": TODAY_CST, "source": "Crossref indexed update"})
                            continue
                        if not indexed_abstract:
                            continue
                    seen_dois.add(doi)
                    title = plain(" ".join(x.get("title", [])))
                    if EXCLUDE.search(title):
                        continue
                    abstract = plain(x.get("abstract", ""))
                    tags, priority, basis = classify(title, abstract, is_scholar=False)
                    oa_url, cited, kws = "", None, []
                    ab_oa, oa_url, cited, kws = enrich_via_openalex(doi)
                    if not abstract and ab_oa:
                        abstract = ab_oa
                        tags, priority, basis = classify(title, abstract, is_scholar=False)
                    if not tags:
                        # Retry classification on later runs if the abstract is still missing.
                        if not abstract:
                            seen_dois.discard(doi)
                        continue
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
            data = get_paginated_metadata(url)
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

    # 3. English working papers (arXiv, NBER, Tinbergen/RePEc, SSRN)
    existing_titles = {re.sub(r"\W+", "", (r.get("t") or "").lower()) for r in radar["rows"]}
    for r in new_scholar_works + new_journal_candidates:
        existing_titles.add(re.sub(r"\W+", "", (r.get("t") or "").lower()))
    new_wp_works, wp_ok = harvest_working_papers(seen_dois, existing_titles, START_DATE, errors)

    # Persist health even when no candidates were discovered.
    (DATA_DIR / "health.json").write_text(json.dumps({
        "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "journals_ok": j_ok, "journals_total": len(journals_cfg),
        "scholars_ok": s_ok, "scholars_total": len(scholars_cfg),
        "working_paper_sources_ok": wp_ok, "working_paper_sources_total": 5,
        "errors": errors,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    # Merge new items
    all_new = new_scholar_works + [x for x in new_journal_candidates if x["doi"] not in existing_row_dois] + new_wp_works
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
    radar["stats"]["core_count"] = sum(1 for r in radar["rows"] if (r.get("p") or "").startswith("A"))
    radar["stats"]["gas_count"]  = sum(1 for r in radar["rows"] if any(t.startswith("GAS /") or t.startswith("ISD") for t in (r.get("tp") or [])))
    (DATA_DIR / "radar.json").write_text(json.dumps(radar, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Write ultra-light first-paint slice (60 newest rows, ~20 KB gzipped) for instant loading worldwide
    recent_rows = sorted(radar["rows"], key=lambda r: r.get("d") or "", reverse=True)[:60]
    radar_recent = {
        "updated_at": radar["updated_at"],
        "is_recent_slice": True,
        "stats": radar["stats"],
        "rows": recent_rows,
    }
    (DATA_DIR / "radar_recent.json").write_text(json.dumps(radar_recent, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    health = f"检查完成：{j_ok}/{len(journals_cfg)} 刊、{s_ok}/{len(scholars_cfg)} 学者、{wp_ok}/5 工作论文源"
    if errors:
        health += f"（{len(errors)} 项接口异常）"

    if not all_new:
        print(f"[{TODAY_CST}] No new candidates. {health}")
        # Still flush any pending Tier-1 items queued from the 01:00 CST run at 13:00 CST
        pending_file = DATA_DIR / "pending_email.json"
        if "--no-email" not in sys.argv and pending_file.exists():
            pending_list = json.loads(pending_file.read_text(encoding="utf-8"))
            if pending_list:
                try:
                    sent = send_email_digest(
                        TODAY_CST,
                        pending_list,
                        total_new=len(pending_list),
                        health=health,
                        ris_bytes=build_ris_text(pending_list[:5]).encode("utf-8"),
                    )
                    if sent:
                        pending_file.write_text("[]", encoding="utf-8")
                except Exception as e:
                    record_email_error(e)
                    print(f"[EMAIL] Error flushing pending digest: {e}", flush=True)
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
    ris_text = build_ris_text(all_new)
    (DAILY_DIR / f"{TODAY_CST}.ris").write_text(ris_text, encoding="utf-8")

    # Queue Tier-1 items so 01:00 CST silent crawl discoveries are included in the 13:00 CST email
    pending_file = DATA_DIR / "pending_email.json"
    pending_list = json.loads(pending_file.read_text(encoding="utf-8")) if pending_file.exists() else []
    seen_pending = {(r.get("doi") or r.get("t", "")).lower() for r in pending_list}
    for r in tier1:
        k = (r.get("doi") or r.get("t", "")).lower()
        if k and k not in seen_pending:
            pending_list.append(r)
            seen_pending.add(k)

    # Persist before SMTP so authentication/transport failures never lose new items.
    pending_file.write_text(json.dumps(pending_list, ensure_ascii=False, indent=2), encoding="utf-8")
    no_email = "--no-email" in sys.argv
    if no_email:
        pending_file.write_text(json.dumps(pending_list, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{TODAY_CST}] Silent crawl (--no-email): queued {len(pending_list)} Tier-1 items for 13:00 CST email.", flush=True)
    elif pending_list:
        try:
            sent = send_email_digest(
                TODAY_CST,
                pending_list,
                total_new=max(len(all_new), len(pending_list)),
                health=health,
                ris_bytes=build_ris_text(pending_list[:5]).encode("utf-8"),
            )
            if sent:
                pending_file.write_text("[]", encoding="utf-8")
        except Exception as e:
            record_email_error(e)
            print(f"[EMAIL] Error sending digest: {e}", flush=True)
    else:
        print(f"[{TODAY_CST}] No Tier-1 items to email; email suppressed.", flush=True)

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
            {
                "title": r["t"],
                "authors": r["a"],
                "journal": r["j"],
                "url": r["u"],
                "doi": r.get("doi", ""),
                "oa": r.get("oa", ""),
                "topics": r.get("tp", []),
            }
            for r in tier1[:8]
        ],
        "quick_scan": [
            {
                "jc": r.get("jc", ""),
                "journal": r.get("j", ""),
                "title": r["t"],
                "url": r["u"],
                "topics": r.get("tp", []),
            }
            for r in tier2[:50]
        ],
    })
    idx_file.write_text(json.dumps(daily_idx[:90], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{TODAY_CST}] Added {len(all_new)} papers (Tier1={len(tier1)}, Tier2={len(tier2)}). {health}")


if __name__ == "__main__":
    main()
