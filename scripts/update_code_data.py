#!/usr/bin/env python3
"""
Daily (13:00 CST) harvester for the Data & Code section of pluo-econ.github.io.
Collects high-signal public replication packages, econometric toolboxes, and datasets
relevant to GARCH/MGARCH, correlation/block-correlation matrices, GAS/ISD models,
heavy tails/VaR/ES, and risk networks/tail connectedness from:
  1. Curated core scholar GitHub accounts (Hansen, Sheppard, Tong, Archakov, etc.)
  2. GitHub Search API (strictly filtered for econometrics/volatility/risk code)
  3. gasmodel.com/code.htm (official GAS code index)
  4. Replication packages & datasets in data/radar.json (ZBW, Zenodo, Figshare, JAE)
Writes deduplicated output to data/code_data.json.
"""

from html.parser import HTMLParser
from pathlib import Path
import datetime
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

ROOT      = Path(__file__).resolve().parents[1]
DATA_DIR  = ROOT / "data"
OUT_FILE  = DATA_DIR / "code_data.json"
TODAY_CST = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")

# Curated core econometricians / research GitHub accounts to always track
CORE_GH_USERS = [
    "reinhardhansen",
    "bashtage",
    "tongchen-volatility",
    "IlyaArchakov",
    "rossiniluca",
    "martemova",
]

# High-signal GitHub search queries (econometrics/volatility/matrix/risk)
GH_QUERIES = [
    '("score-driven" OR "GAS model" OR "generalized autoregressive score") (volatility OR correlation OR econometrics OR GARCH)',
    '("MGARCH" OR "DCC-GARCH" OR "BEKK" OR "Realized GARCH" OR "Cluster GARCH") (econometrics OR volatility OR MATLAB OR Python OR R)',
    '("correlation matrix" OR "covariance matrix") ("log-correlation" OR "block correlation" OR "factor correlation" OR "realized covariance" OR "Wishart")',
    '("Value-at-Risk" OR "Expected Shortfall" OR "CoVaR" OR "tail risk") (backtest OR forecasting OR GARCH OR replication)',
    '("tail connectedness" OR "quantile connectedness" OR "Diebold-Yilmaz" OR "volatility spillover") (R OR Python OR MATLAB OR replication)',
    '("replication" OR "replication package") (GARCH OR "score-driven" OR "realized volatility" OR "expected shortfall" OR "correlation matrix")',
]

RELEVANT_RE = re.compile(
    r"garch|mgarch|arch\b|volatilit|score[\s-]*driven|\bgas\b|\bdcs\b|\bisd\b|"
    r"correlation|covariance|copula|wishart|matrix|value[\s-]*at[\s-]*risk|"
    r"expected\s+shortfall|covar|tail\s+risk|connectedness|spillover|"
    r"econometric|time[\s-]*series|heavy[\s-]*tail|realized|realised|factor|filter|kalman|ssm",
    re.I,
)
NOISE_RE = re.compile(
    r"trading[\s-]*bot|binance[\s-]*bot|arbitrage[\s-]*bot|homework|assignment|"
    r"leetcode|interview|tutorial[\s-]*only|awesome-list|coursework|my[\s-]*first|"
    r"gas[\s-]*station|natural[\s-]*gas[\s-]*pipeline|ethereum[\s-]*gas|gas[\s-]*fee",
    re.I,
)
REPLICATION_RE = re.compile(
    r"replicat|paper|journal|jeconom|jbes|jae|jfec|econometrica|restat|jasa|manuscript|code\s+for|supplement",
    re.I,
)
DATASET_RE = re.compile(
    r"dataset|data\s+archive|data\s+set|replication\s+data|benchmark\s+data|zenodo|figshare|dataverse|zbw",
    re.I,
)


def gh_headers() -> dict:
    h = {
        "User-Agent": "PluoEconLiteratureRadar/1.0 (https://pluo-econ.github.io; mailto:pluoszu@gmail.com)",
        "Accept": "application/vnd.github+json",
    }
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def fetch_json(url: str, headers: dict | None = None, timeout: int = 30) -> dict | list | None:
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "PluoEconLiteratureRadar/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.load(f)
        except Exception:
            if attempt == 2:
                return None
            time.sleep(2 * (attempt + 1))
    return None


def classify_category(text: str, is_dataset_src: bool = False) -> str:
    if is_dataset_src or DATASET_RE.search(text):
        return "Dataset"
    if REPLICATION_RE.search(text):
        return "Replication"
    return "Package"


def detect_topics(text: str) -> list[str]:
    t = []
    if re.search(r"score[\s-]*driven|generalized\s+autoregressive\s+score|\bgas\b|\bisd\b|implicit\s+score", text, re.I):
        t.append("GAS / Score-Driven")
    if re.search(r"garch|mgarch|volatilit|bekk|dcc|realized|realised|arch\b", text, re.I):
        t.append("Volatility / GARCH")
    if re.search(r"correlation|covariance|copula|wishart|block\s+matrix|matrix", text, re.I):
        t.append("Correlation / Covariance")
    if re.search(r"value[\s-]*at[\s-]*risk|expected\s+shortfall|covar|tail\s+risk|heavy[\s-]*tail", text, re.I):
        t.append("VaR / ES / Tail Risk")
    if re.search(r"connectedness|spillover|risk\s+network|diebold", text, re.I):
        t.append("Risk Networks")
    return t or ["Financial Econometrics"]


def harvest_github() -> list[dict]:
    items_by_url = {}

    def ingest_repo(repo: dict, from_core_user: bool = False) -> None:
        if repo.get("fork") or repo.get("archived"):
            return
        url  = repo.get("html_url", "")
        name = repo.get("full_name") or repo.get("name") or ""
        desc = (repo.get("description") or "").strip()
        topics_raw = repo.get("topics") or []
        blob = f"{name} {desc} {' '.join(topics_raw)}"

        if NOISE_RE.search(blob):
            return
        if not from_core_user:
            if (repo.get("stargazers_count") or 0) < 3:
                return
            if not RELEVANT_RE.search(blob):
                return
        else:
            # Skip personal website repos like *.github.io
            if name.lower().endswith(".github.io") or name.lower().endswith("/web"):
                return
            if not RELEVANT_RE.search(blob) and not desc:
                return

        lang = repo.get("language") or "Other"
        pushed = (repo.get("pushed_at") or repo.get("updated_at") or "")[:10]
        items_by_url[url.lower()] = {
            "id": f"gh:{name.lower()}",
            "title": name,
            "desc": desc or "Open-source econometric code repository.",
            "url": url,
            "paper_url": repo.get("homepage") or "",
            "author": (repo.get("owner") or {}).get("login") or "",
            "category": classify_category(blob),
            "lang": lang,
            "stars": repo.get("stargazers_count") or 0,
            "updated": pushed,
            "topics": detect_topics(blob),
            "source": "GitHub",
        }

    # 1. Core scholar GitHub accounts
    for user in CORE_GH_USERS:
        data = fetch_json(
            f"https://api.github.com/users/{user}/repos?per_page=50&sort=updated",
            headers=gh_headers(),
        )
        if isinstance(data, list):
            for repo in data:
                ingest_repo(repo, from_core_user=True)
        time.sleep(0.4)

    # 2. High-signal GitHub search queries
    for q in GH_QUERIES:
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": q, "sort": "stars", "order": "desc", "per_page": 20}
        )
        data = fetch_json(url, headers=gh_headers())
        if isinstance(data, dict):
            for repo in data.get("items", []):
                ingest_repo(repo, from_core_user=False)
        time.sleep(0.8)

    return list(items_by_url.values())


class GasCodeParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.curr = None
        self.link = None

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.curr = {"text": "", "links": []}
        if tag == "a" and self.curr is not None:
            self.link = {"url": dict(attrs).get("href", ""), "text": ""}

    def handle_data(self, data):
        if self.curr is not None:
            self.curr["text"] += data
        if self.link is not None:
            self.link["text"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.curr is not None and self.link is not None:
            self.curr["links"].append(self.link)
            self.link = None
        if tag == "li" and self.curr is not None:
            self.items.append(self.curr)
            self.curr = None


def harvest_gasmodel_code() -> list[dict]:
    out = []
    try:
        req = urllib.request.Request(
            "https://www.gasmodel.com/code.htm",
            headers={"User-Agent": "PluoEconLiteratureRadar/1.0"},
        )
        raw = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="replace")
        parser = GasCodeParser()
        parser.feed(raw)
        for idx, it in enumerate(parser.items):
            txt = re.sub(r"\s+", " ", html.unescape(it["text"])).strip()
            if len(txt) < 15 or not it["links"]:
                continue
            href = it["links"][0]["url"]
            if href and not href.startswith("http"):
                href = urllib.parse.urljoin("https://www.gasmodel.com/", href)
            lang = "Ox / C++"
            if re.search(r"\bmatlab\b", txt, re.I):
                lang = "MATLAB"
            elif re.search(r"\bpython\b", txt, re.I):
                lang = "Python"
            elif re.search(r"\bjulia\b", txt, re.I):
                lang = "Julia"
            elif re.search(r"\bR\b|CRAN", txt):
                lang = "R"
            title = it["links"][0]["text"].strip() or txt[:75]
            out.append({
                "id": f"gascode:{idx}:{href}",
                "title": title,
                "desc": txt[:280],
                "url": href,
                "paper_url": "https://www.gasmodel.com/code.htm",
                "author": "GAS Model Archive",
                "category": "Package" if re.search(r"package|toolbox|library", txt, re.I) else "Replication",
                "lang": lang,
                "stars": None,
                "updated": "",
                "topics": ["GAS / Score-Driven"],
                "source": "gasmodel.com",
            })
    except Exception as e:
        print("gasmodel.com/code.htm skipped:", str(e)[:80], flush=True)
    return out


def harvest_radar_replications() -> list[dict]:
    """Extracts replication packages & data archives already discovered in data/radar.json."""
    radar_file = DATA_DIR / "radar.json"
    if not radar_file.exists():
        return []
    rows = json.loads(radar_file.read_text(encoding="utf-8")).get("rows", [])
    out = []
    seen = set()
    for r in rows:
        t = r.get("t") or ""
        j = r.get("j") or ""
        blob = f"{t} {j}"
        if not re.search(r"replication\s+(?:code|data|package)|data\s+archive|journal\s+data\s+archive|zenodo|figshare|software\s+package|r\s+package|matlab\s+toolbox", blob, re.I):
            continue
        u = r.get("u") or r.get("oa") or ""
        if not u or u.lower() in seen:
            continue
        seen.add(u.lower())
        lang = "Other"
        if re.search(r"\bmatlab\b", blob, re.I):
            lang = "MATLAB"
        elif re.search(r"\bpython\b", blob, re.I):
            lang = "Python"
        elif re.search(r"\bR\b|cran|creditr|rugarch", blob, re.I):
            lang = "R"
        out.append({
            "id": f"rep:{r.get('doi') or u}",
            "title": t,
            "desc": f"{r.get('a', '')} · {j}".strip(" ·"),
            "url": r.get("oa") or u,
            "paper_url": u,
            "author": (r.get("a") or "").split(";")[0].strip(),
            "category": classify_category(blob, is_dataset_src=bool(re.search(r"data\s+archive|dataset|replication\s+data", blob, re.I))),
            "lang": lang,
            "stars": None,
            "updated": r.get("d") or r.get("y") or "",
            "topics": detect_topics(blob + " " + " ".join(r.get("kw") or [])),
            "source": j or "Data Archive",
        })
    return out


def main() -> None:
    gh_items   = harvest_github()
    gas_items  = harvest_gasmodel_code()
    rep_items  = harvest_radar_replications()

    merged = {}
    for item in gh_items + rep_items + gas_items:
        key = (item.get("url") or item["id"]).strip().lower().rstrip("/")
        if key not in merged:
            merged[key] = item

    rows = sorted(
        merged.values(),
        key=lambda x: (x.get("updated") or "0000", x.get("stars") or 0),
        reverse=True,
    )
    payload = {
        "updated_at": TODAY_CST,
        "count": len(rows),
        "rows": rows,
    }
    OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[{TODAY_CST}] Data & Code updated: total={len(rows)} "
        f"(GitHub={len(gh_items)}, Replications={len(rep_items)}, GAS={len(gas_items)})",
        flush=True,
    )


if __name__ == "__main__":
    main()
