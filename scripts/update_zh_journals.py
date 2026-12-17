#!/usr/bin/env python3
"""Harvest Chinese economics/finance/statistics journals matching Pan Luo's research.

Combines:
1. OpenAlex historical records for the 16 tracked Chinese journals (--backfill or initial run).
2. Live official open journal websites (Magtech, JMSC, JQTE, SUFE, AJCASS, MWM) for 2024-2026 issues.
Strictly skips any CAPTCHA-gated or blocked pages.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import ssl
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "config" / "zh_journals.json"
OUT_PATH = ROOT / "data" / "zh_radar.json"

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

# 5-direction Chinese + English hybrid keyword screening
STRONG_PATS = {
    "得分驱动 / GAS / ISD": re.compile(
        r"得分驱动|广义自回归得分|动态条件得分|隐式得分|score[\s\-–—]+driven|implicit[\s\-–—]+score|"
        r"(?:^|[^a-zA-Z])(?:GAS|DCS|ISD)(?:[^a-zA-Z]|$)|beta[\s\-–—]*t[\s\-–—]*e?garch",
        re.I,
    ),
    "波动率 / GARCH / MGARCH": re.compile(
        r"(?:^|[^a-zA-Z])(?:[a-z-]*garch|arch|mgarch|bekk|dcc(?:[\s\-–—]+(?:midas|garch|x))?|deco|har[\s\-–—]*rv)(?:[^a-zA-Z]|$)|"
        r"已实现波动|高频波动|条件异方差|波动率预测|跳跃波动|随机波动|混频波动|日内波动|隔夜.*波动|非对称波动",
        re.I,
    ),
    "协方差 / 相关矩阵": re.compile(
        r"协方差矩阵|相关矩阵|相关系数矩阵|块相关|高维协方差|高维相关|动态相关|已实现协方差|稀疏协方差|压缩估计|"
        r"wishart|copula|covariance\s+matri|correlation\s+matri|dynamic\s+correlation|block\s+correlation",
        re.I,
    ),
    "厚尾 / VaR / ES / 尾部风险": re.compile(
        r"风险价值|期望亏空|预期损失|极值理论|厚尾|重尾|尾部风险|极端风险|下行风险|条件分位数|尾部相依|尾部指数|"
        r"(?:^|[^a-zA-Z])(?:VaR|CoVaR|MES|ES\s*回测)(?:[^a-zA-Z]|$)|value[\s\-–—]+at[\s\-–—]+risk|expected\s+shortfall|tail\s+risk",
        re.I,
    ),
    "风险网络 / 溢出 / 对冲": re.compile(
        r"风险溢出|尾部溢出|波动率溢出|极端风险溢出|风险传染|尾部连通|连通性|关联网络|风险网络|金融网络|"
        r"最小方差组合|动态对冲|最优套期保值|套期保值比率|spillover|connectedness|minimum[\s\-–—]+variance",
        re.I,
    ),
}

# Secondary combo patterns (broad Chinese term + quantitative/financial context)
COMBO_VOL = re.compile(r"波动率|volatilit", re.I)
COMBO_VOL_CTX = re.compile(r"建模|预测|估计|高频|日内|隔夜|非对称|杠杆|混频|MIDAS|跳跃|期权|股市|市场|期货|汇率|原油", re.I)

COMBO_SYS = re.compile(r"系统性(?:金融)?风险|systemic\s+risk", re.I)
COMBO_SYS_CTX = re.compile(r"测度|度量|溢出|传染|网络|尾部|分位数|预测|动态|预警|时变|高维|关联", re.I)

COMBO_DEP = re.compile(r"相依结构|动态相依|相依性|dependence", re.I)
COMBO_DEP_CTX = re.compile(r"金融|资产|股票|股市|市场|估计|建模|尾部|组合|风险", re.I)

# Noise exclusion if NO strong quantitative method keyword appears
STRONG_METHOD = re.compile(
    r"GARCH|ARCH|MGARCH|DCC|BEKK|GAS|ISD|VaR|CoVaR|Copula|Wishart|MIDAS|HAR|"
    r"得分驱动|协方差矩阵|相关矩阵|块相关|波动率|已实现|期望亏空|极值|厚尾|重尾|尾部风险|风险溢出|风险传染|连通性|分位数|套期保值|最小方差",
    re.I,
)
NOISE_EXCLUDE = re.compile(
    r"企业风险承担|风险投资|创业风险|供应链风险|征稿|启事|目录|编委|综述|书评|卷首语|会议纪要|致辞|勘误|撤稿|投稿须知|关于我们|下载全文|摘要\s*（",
    re.I,
)

CORE_A = re.compile(
    r"得分驱动|广义自回归得分|隐式得分|(?:^|[^a-zA-Z])(?:GAS|ISD|DCS|MGARCH|DCC|BEKK)(?:[^a-zA-Z]|$)|"
    r"协方差矩阵|相关矩阵|块相关|高维协方差|高维相关|已实现协方差|Wishart|期望亏空|极值理论|厚尾|重尾|尾部相依|尾部溢出|极端风险溢出",
    re.I,
)


def clean_text(s: str) -> str:
    txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()
    return re.sub(r"^(?:摘要|Abstract|Summary)\s*[:：.\-–—]?\s*", "", txt, flags=re.I).strip()


def fetch_text(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as r:
        raw = r.read(350000)
    txt = raw.decode("utf-8", "ignore")
    if "gb2312" in txt.lower() or "charset=gb" in txt.lower():
        txt = raw.decode("gb18030", "ignore")
    if "human-captcha" in txt.lower() or "safedog" in txt.lower():
        return ""
    return txt


def fetch_json(url: str, timeout: int = 30) -> dict | None:
    for attempt in range(3):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "PluoEconLiteratureRadar/1.0 (mailto:pluoszu@gmail.com)"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception:
            if attempt == 2:
                return None
            time.sleep(2 * (attempt + 1))
    return None


def recon_abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = {i: w for w, idxs in inv.items() for i in idxs}
    return clean_text(" ".join(pos[i] for i in sorted(pos)))


def has_chinese(s: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))


def classify_paper(title: str, abstract: str = "") -> tuple[list[str], str]:
    if not title or len(title) < 5 or not has_chinese(title):
        return [], ""
    if NOISE_EXCLUDE.search(title) and not STRONG_METHOD.search(title):
        return [], ""
    text = f"{title} {abstract}"
    tags: list[str] = []
    for k, rx in STRONG_PATS.items():
        if rx.search(text):
            tags.append(k)
    if "波动率 / GARCH / MGARCH" not in tags and COMBO_VOL.search(text) and COMBO_VOL_CTX.search(text):
        tags.append("波动率 / GARCH / MGARCH")
    if "厚尾 / VaR / ES / 尾部风险" not in tags and COMBO_SYS.search(text) and COMBO_SYS_CTX.search(text):
        tags.append("厚尾 / VaR / ES / 尾部风险")
    if "协方差 / 相关矩阵" not in tags and COMBO_DEP.search(text) and COMBO_DEP_CTX.search(text):
        tags.append("协方差 / 相关矩阵")
    if not tags:
        return [], ""
    prio = "A 核心方法" if CORE_A.search(title) else "B 主题相关"
    return tags, prio


def harvest_cnki_rss(journal: dict) -> list[dict]:
    """Fetch latest Chinese articles from CNKI's official native RSS feed."""
    cc = journal.get("cnki_code")
    if not cc:
        return []
    url = f"https://rss.cnki.net/kns/rss.aspx?Journal={cc}&Virtual=kns"
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"},
        )
        with urllib.request.urlopen(req, timeout=12, context=SSL_CTX) as r:
            xml_bytes = r.read()
        root = ET.fromstring(xml_bytes)
    except Exception:
        return []

    out: list[dict] = []
    for it in root.findall(".//item"):
        ti = clean_text(it.findtext("title", ""))
        ab = clean_text(it.findtext("description", ""))
        tags, prio = classify_paper(ti, ab)
        if not tags:
            continue
        au_raw = clean_text(it.findtext("author", ""))
        authors = "; ".join(x.strip() for x in re.split(r"[;；,，]", au_raw) if x.strip())
        link = (it.findtext("link", "") or "").strip()
        pdate_raw = (it.findtext("pubDate", "") or "").strip()
        pub_date = str(dt.date.today())
        if pdate_raw:
            try:
                pub_date = parsedate_to_datetime(pdate_raw).strftime("%Y-%m-%d")
            except Exception:
                pass
        out.append({
            "t": ti,
            "a": authors,
            "j": journal["name"],
            "jc": journal["code"],
            "d": pub_date,
            "y": pub_date[:4],
            "doi": "",
            "u": link,
            "oa": "",
            "c": None,
            "p": prio,
            "tp": tags,
            "kw": [],
            "ab": ab[:900],
            "src": "CNKI RSS",
        })
    return out


def extract_live_links(journal: dict) -> list[dict]:
    mode = journal.get("live_mode", "cnki_rss_only")
    if mode in ("openalex_only", "cnki_rss_only"):
        return []

    found: list[dict] = []
    seen_u: set[str] = set()

    def add(href: str, title: str, base_url: str, date_hint: str = ""):
        ti = clean_text(title)
        # Strip English translation after " * " if overly long, keep concise bilingual
        if len(ti) < 6 or NOISE_EXCLUDE.search(ti):
            return
        full_u = urllib.parse.urljoin(base_url, html.unescape(href.strip()))
        if full_u in seen_u:
            return
        seen_u.add(full_u)
        yr_m = re.search(r"(202[0-6]|201\d)", full_u + " " + date_hint)
        y = yr_m.group(1) if yr_m else str(dt.date.today().year)
        found.append({"t": ti, "u": full_u, "y": y, "d": date_hint or f"{y}-01-01"})

    for url in journal.get("toc_urls", []):
        try:
            page = fetch_text(url)
        except Exception:
            continue
        if not page:
            continue

        if mode == "magtech":
            # Magtech: abstract links, Y2026/V.../I... links, or CN/10.xxxx links
            for m in re.finditer(
                r'<a[^>]+href=["\']([^"\']*(?:abstract\d+|/CN/Y20\d\d/|/CN/10\.\d+)[^"\']*)["\'][^>]*>(.*?)</a>',
                page,
                re.I | re.S,
            ):
                add(m.group(1), m.group(2), url)
        elif mode == "jmsc":
            for m in re.finditer(
                r'<a[^>]+href=["\']([^"\']*article/abstract/\d+[^"\']*)["\'][^>]*>(.*?)</a>',
                page,
                re.I | re.S,
            ):
                href, ti = m.group(1), m.group(2)
                ym = re.search(r"abstract/(20\d\d)(\d\d)", href)
                dh = f"{ym.group(1)}-{ym.group(2)}" if ym else ""
                add(href, ti, url, dh)
        elif mode == "jqte":
            for m in re.finditer(
                r'<a[^>]+href=["\']([^"\']*view_abstract\.aspx\?file_no=\d+[^"\']*)["\'][^>]*>(.*?)</a>',
                page,
                re.I | re.S,
            ):
                href, ti = m.group(1), m.group(2)
                ym = re.search(r"file_no=(20\d\d)(\d\d)", href)
                dh = f"{ym.group(1)}-{ym.group(2)}" if ym else ""
                add(href, ti, url, dh)
        elif mode == "sufe":
            # Current page + discover recent issue links (2025-2026)
            issue_pages = [(url, page)]
            for im in re.finditer(r'href=["\'](/J/CJYJ\.html\?year=(202[456])&amp;issue=\d+)["\']', page):
                iu = urllib.parse.urljoin(url, html.unescape(im.group(1)))
                if len(issue_pages) < 8 and all(iu != x[0] for x in issue_pages):
                    try:
                        ip = fetch_text(iu)
                        if ip:
                            issue_pages.append((iu, ip))
                    except Exception:
                        pass
            for bu, pg in issue_pages:
                ym = re.search(r"year=(202\d)&issue=(\d+)", bu)
                dh = f"{ym.group(1)}-{ym.group(2).zfill(2)}" if ym else str(dt.date.today().year)
                for m in re.finditer(
                    r'<a[^>]+href=["\'](/J/j00001/Article/Details/[^"\']+)["\'][^>]*>(.*?)</a>',
                    pg,
                    re.I | re.S,
                ):
                    add(m.group(1), m.group(2), bu, dh)
        elif mode == "ajcass":
            for m in re.finditer(
                r'<a[^>]+href=["\']([^"\']*Magazine/Show\?id=\d+[^"\']*)["\'][^>]*>(.*?)</a>',
                page,
                re.I | re.S,
            ):
                add(m.group(1), m.group(2), url)
        elif mode == "mwm":
            for m in re.finditer(
                r'<a[^>]+href=["\']([^"\']*web/xq\?[^"\']*docId=\d+[^"\']*)["\'][^>]*>(.*?)</a>',
                page,
                re.I | re.S,
            ):
                add(m.group(1), m.group(2), url)
        time.sleep(0.3)

    return found


def enrich_detail_page(rec: dict) -> None:
    """Fetch article detail page for matched live articles to extract author/abstract/date/PDF."""
    try:
        pg = fetch_text(rec["u"], timeout=10)
    except Exception:
        return
    if not pg:
        return

    # Standard citation meta tags (supported by Magtech, JMSC, JQTE, AJCASS, SUFE)
    def meta(name: str) -> list[str]:
        vals = re.findall(
            rf'<meta[^>]+name=["\']{name}["\'][^>]+content=["\']([^"\']+)["\']', pg, re.I
        )
        vals += re.findall(
            rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']{name}["\']', pg, re.I
        )
        return [clean_text(v) for v in vals if clean_text(v)]

    ti_meta = [v for v in (meta("citation_title") + meta("DC.Title")) if has_chinese(v)]
    if ti_meta and (len(ti_meta[0]) > len(rec["t"]) or rec["t"].endswith("...")):
        rec["t"] = ti_meta[0]
    au_raw = meta("citation_authors") + meta("citation_author") + meta("DC.Creator")
    au_zh = [v for v in au_raw if has_chinese(v)]
    au_pick = au_zh if au_zh else au_raw
    if au_pick:
        names = []
        for v in au_pick[:1] if len(au_pick) > 1 and ("," in au_pick[0] or "，" in au_pick[0]) else au_pick:
            names.extend([x.strip() for x in re.split(r"[;；,，、]", v) if x.strip()])
        rec["a"] = "; ".join(dict.fromkeys(names))
    dt_meta = meta("citation_publication_date") or meta("citation_date") or meta("DC.Date") or meta("citation_online_date")
    if dt_meta:
        dstr = dt_meta[0].replace("/", "-")
        rec["d"] = dstr[:10]
        if re.match(r"^\d{4}", dstr):
            rec["y"] = dstr[:4]
    doi_meta = meta("citation_doi")
    if doi_meta:
        rec["doi"] = doi_meta[0].lower()
    pdf_meta = meta("citation_pdf_url")
    if pdf_meta:
        rec["oa"] = urllib.parse.urljoin(rec["u"], pdf_meta[0])
    kw_meta = meta("citation_keywords")
    if kw_meta:
        kws = []
        for k in kw_meta:
            kws.extend([x.strip() for x in re.split(r"[;；,，]", k) if x.strip() and has_chinese(x)])
        rec["kw"] = list(dict.fromkeys(kws))[:6]
    ab_meta = meta("description") or meta("citation_abstract")
    if ab_meta:
        # Filter out generic site descriptions
        cand = max(ab_meta, key=len)
        if len(cand) >= 40 and "编辑部" not in cand[:20]:
            rec["ab"] = cand[:900]


def harvest_openalex_journal(j: dict) -> tuple[int, list[dict]]:
    oa_id = j.get("openalex_id")
    if not oa_id:
        return 0, []
    total_seen = 0
    matched: list[dict] = []
    page = 1
    while page <= 15:  # up to 3,000 works per Chinese journal
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(
            {
                "filter": f"primary_location.source.id:{oa_id},from_publication_date:1982-01-01",
                "per-page": 200,
                "page": page,
                "sort": "publication_date:desc",
                "select": "id,doi,title,publication_year,publication_date,authorships,cited_by_count,open_access,primary_location,abstract_inverted_index,keywords",
            }
        )
        d = fetch_json(url, timeout=30)
        if not d:
            break
        res = d.get("results", [])
        if not res:
            break
        total_seen += len(res)
        for w in res:
            title = clean_text(w.get("title") or "")
            ab = recon_abstract(w.get("abstract_inverted_index"))
            tags, prio = classify_paper(title, ab)
            if not tags:
                continue
            doi = (w.get("doi") or "").replace("https://doi.org/", "").replace("http://doi.org/", "").strip().lower()
            loc = w.get("primary_location") or {}
            landing = loc.get("landing_page_url") or (f"https://doi.org/{doi}" if doi else w.get("id", ""))
            oa_url = (w.get("open_access") or {}).get("oa_url") or loc.get("pdf_url") or ""
            authors = "; ".join(
                (a.get("author") or {}).get("display_name", "")
                for a in (w.get("authorships") or [])
                if (a.get("author") or {}).get("display_name")
            )
            kws = [
                k.get("display_name", "").strip()
                for k in sorted(w.get("keywords") or [], key=lambda x: x.get("score") or 0, reverse=True)
                if k.get("display_name") and has_chinese(k.get("display_name"))
            ][:5]
            pub_date = w.get("publication_date") or str(w.get("publication_year") or "")
            matched.append(
                {
                    "t": title,
                    "a": authors,
                    "j": j["name"],
                    "jc": j["code"],
                    "d": pub_date,
                    "y": str(w.get("publication_year") or pub_date[:4]),
                    "doi": doi,
                    "u": landing,
                    "oa": oa_url,
                    "c": w.get("cited_by_count"),
                    "p": prio,
                    "tp": tags,
                    "kw": kws,
                    "ab": ab[:900],
                    "src": "OpenAlex",
                }
            )
        if len(res) < 200:
            break
        page += 1
        time.sleep(0.15)
    return total_seen, matched


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true", help="Also harvest OpenAlex historical baseline for all 16 journals")
    args = ap.parse_args()

    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    journals = cfg["journals"]

    existing = {"rows": [], "stats": {"journal_counts": {}}}
    if OUT_PATH.exists():
        try:
            existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass

    by_key: dict[str, dict] = {}
    for r in existing.get("rows", []):
        if not has_chinese(r.get("t", "")):
            continue
        if r.get("src") == "期刊官网" and not (r.get("a") or "").strip() and r.get("u"):
            enrich_detail_page(r)
        if r.get("t", "").endswith("...") and not (r.get("a") or "").strip():
            continue
        k = (r.get("doi") or r.get("t") or "").strip().lower()
        if k:
            by_key[k] = r

    j_counts = existing.get("stats", {}).get("journal_counts", {})
    new_live = 0
    new_rss = 0
    new_oa = 0

    for j in journals:
        code = j["code"]
        jc = j_counts.get(code, {"journal": j["name"], "retrieved": 0, "live_checked": 0, "selected": 0})
        jc["journal"] = j["name"]

        # 1. OpenAlex backfill if requested or if journal has never been backfilled
        if args.backfill or not OUT_PATH.exists():
            oa_seen, oa_rows = harvest_openalex_journal(j)
            jc["retrieved"] = max(jc.get("retrieved", 0), oa_seen)
            for r in oa_rows:
                k = (r.get("doi") or r.get("t") or "").strip().lower()
                if k and k not in by_key:
                    by_key[k] = r
                    new_oa += 1
            print(f"[OpenAlex] {j['name']} ({code}): scanned={oa_seen}, matched={len(oa_rows)}", flush=True)

        # 2. CNKI Official Native RSS (primary live channel for all 15 journals)
        rss_rows = harvest_cnki_rss(j)
        rss_added = 0
        for r in rss_rows:
            k = r["t"].strip().lower()
            if k not in by_key:
                by_key[k] = r
                rss_added += 1
                new_rss += 1
            else:
                # Enrich existing record with Chinese abstract/author/CNKI link if missing
                cur = by_key[k]
                if not cur.get("ab") and r.get("ab"):
                    cur["ab"] = r["ab"]
                if not cur.get("a") and r.get("a"):
                    cur["a"] = r["a"]
        print(f"[CNKI RSS] {j['name']} ({code}): matched={len(rss_rows)}, +new={rss_added}", flush=True)
        time.sleep(0.2)

        # 3. Live official website crawl (supplementary free PDF / extra issues)
        live_items = extract_live_links(j)
        jc["live_checked"] = len(live_items)
        live_matched = 0
        for item in live_items:
            tags, prio = classify_paper(item["t"])
            if not tags:
                continue
            k = item["t"].strip().lower()
            if k in by_key:
                # Prefer live official URL if existing record had no URL
                if not by_key[k].get("u"):
                    by_key[k]["u"] = item["u"]
                continue
            rec = {
                "t": item["t"],
                "a": "",
                "j": j["name"],
                "jc": code,
                "d": item["d"],
                "y": item["y"],
                "doi": "",
                "u": item["u"],
                "oa": "",
                "c": None,
                "p": prio,
                "tp": tags,
                "kw": [],
                "ab": "",
                "src": "期刊官网",
            }
            enrich_detail_page(rec)
            # Re-classify with enriched abstract if available
            tags2, prio2 = classify_paper(rec["t"], rec["ab"])
            if tags2:
                rec["tp"], rec["p"] = tags2, prio2
            dk = (rec.get("doi") or rec["t"]).strip().lower()
            if dk not in by_key:
                by_key[dk] = rec
                live_matched += 1
                new_live += 1
            time.sleep(0.25)
        if live_items:
            print(f"[LiveWeb ] {j['name']} ({code}): scanned={len(live_items)}, +new={live_matched}", flush=True)

        j_counts[code] = jc

    rows = sorted(by_key.values(), key=lambda r: (r.get("d") or "", r.get("t") or ""), reverse=True)
    for code, jc in j_counts.items():
        jc["selected"] = sum(1 for r in rows if r.get("jc") == code)

    out = {
        "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M CST"),
        "stats": {
            "journals_total": len(journals),
            "selected": len(rows),
            "with_abstract": sum(1 for r in rows if r.get("ab")),
            "journal_counts": j_counts,
        },
        "rows": rows,
    }
    OUT_PATH.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"ZH DONE! total={len(rows)}, +new_oa={new_oa}, +new_rss={new_rss}, +new_live={new_live}, size={OUT_PATH.stat().st_size/1024:.1f} KB",
        flush=True,
    )


if __name__ == "__main__":
    main()
