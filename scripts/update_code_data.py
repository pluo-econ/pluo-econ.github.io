#!/usr/bin/env python3
"""
Daily (13:00 CST) harvester for the Data & Code section of pluo-econ.github.io.
Collects and cleanly separates public econometric code/data into TWO categories:
  1. "Paper Replication" — replication code & datasets tied to specific papers
  2. "Model Package"     — reusable econometric toolboxes & model libraries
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

CORE_GH_USERS = [
    "reinhardhansen",
    "bashtage",
    "tongchen-volatility",
    "IlyaArchakov",
    "rossiniluca",
    "martemova",
]

SCHOLAR_CODE_PAGES = [
    ("Francisco Blasques",    "https://www.fblasques.com/resources",                     "Model Package"),
    ("Enzo D'Innocenzo",      "https://www.enzodinnocenzo.com/codes/",                   "Paper Replication"),
    ("Peter Reinhard Hansen", "https://reinhardhansen.github.io/software.html",          "Paper Replication"),
    ("Shiqi Ye",              "https://shiqi-ye.com/software",                           "Paper Replication"),
    ("Yicong Lin",            "https://yiconglin.com/code-and-data/",                    "Paper Replication"),
    ("Bernd Schwaab",         "http://www.berndschwaab.eu/",                             "Paper Replication"),
    ("Andrew J. Patton",      "https://public.econ.duke.edu/~ap172/code.html",           "Paper Replication"),
]

CURATED_TOOLBOXES = [
    {
        "id": "curated:mfe-toolbox",
        "title": "MFE Toolbox for MATLAB (Kevin Sheppard)",
        "desc": "Comprehensive MATLAB financial econometrics toolbox covering univariate & multivariate GARCH (DCC, BEKK, CCC), realized volatility, distributions, and bootstrap.",
        "url": "https://www.kevinsheppard.com/code/matlab/mfe-toolbox/",
        "paper_url": "https://github.com/bashtage/mfe-toolbox",
        "author": "Kevin Sheppard",
        "category": "Model Package",
        "lang": "MATLAB",
        "stars": None,
        "updated": "",
        "topics": ["Volatility / GARCH", "Correlation / Covariance"],
        "source": "kevinsheppard.com",
    },
    {
        "id": "curated:patton-matlab-code",
        "title": "Andrew J. Patton — Financial Econometrics MATLAB Code Library",
        "desc": "Official MATLAB replication & toolbox code for copulas, volatility forecasting, VaR / Expected Shortfall backtesting, and dynamic dependence models.",
        "url": "https://public.econ.duke.edu/~ap172/code.html",
        "paper_url": "https://public.econ.duke.edu/~ap172/",
        "author": "Andrew J. Patton",
        "category": "Model Package",
        "lang": "MATLAB",
        "stars": None,
        "updated": "",
        "topics": ["Volatility / GARCH", "Correlation / Covariance", "VaR / ES / Tail Risk"],
        "source": "public.econ.duke.edu",
    },
    {
        "id": "curated:blasques-resources",
        "title": "Francisco Blasques — Score-Driven Code Resources (MATLAB / R / Python)",
        "desc": "Curated MATLAB, R, and Python code for score-driven (GAS) time-varying parameter models, filtering, and estimation.",
        "url": "https://www.fblasques.com/resources",
        "paper_url": "https://www.fblasques.com/research",
        "author": "Francisco Blasques",
        "category": "Model Package",
        "lang": "MATLAB",
        "stars": None,
        "updated": "",
        "topics": ["GAS / Score-Driven"],
        "source": "fblasques.com",
    },
]

GH_QUERIES = [
    '("score-driven" OR "GAS model" OR "generalized autoregressive score") (volatility OR correlation OR econometrics OR GARCH)',
    '("MGARCH" OR "DCC-GARCH" OR "BEKK" OR "Realized GARCH" OR "Cluster GARCH" OR "rugarch" OR "rmgarch") (econometrics OR volatility OR MATLAB OR Python OR R)',
    '("correlation matrix" OR "covariance matrix") ("log-correlation" OR "block correlation" OR "factor correlation" OR "realized covariance" OR "Wishart")',
    '("Value-at-Risk" OR "Expected Shortfall" OR "CoVaR" OR "tail risk") (backtest OR forecasting OR GARCH OR replication)',
    '("tail connectedness" OR "quantile connectedness" OR "Diebold-Yilmaz" OR "volatility spillover" OR "ConnectednessApproach") (R OR Python OR MATLAB OR replication)',
    '("replication" OR "replication package") (GARCH OR "score-driven" OR "realized volatility" OR "expected shortfall" OR "correlation matrix")',
]

RELEVANT_RE = re.compile(
    r"garch|mgarch|arch\b|volatilit|score[\s-]*driven|\bgas\b|\bdcs\b|\bisd\b|"
    r"correlation|covariance|copula|wishart|matrix|value[\s-]*at[\s-]*risk|"
    r"expected\s+shortfall|covar|tail\s+risk|connectedness|spillover|"
    r"econometric|time[\s-]*series|heavy[\s-]*tail|realized|realised|factor|filter|lkj|mgf|tweedie|oasis",
    re.I,
)
NOISE_RE = re.compile(
    r"trading[\s-]*bot|binance[\s-]*bot|arbitrage[\s-]*bot|homework|assignment|"
    r"leetcode|interview|tutorial[\s-]*only|awesome-list|coursework|my[\s-]*first|"
    r"gas[\s-]*station|natural[\s-]*gas[\s-]*pipeline|ethereum[\s-]*gas|gas[\s-]*fee|"
    r"-wheels$|personal\s+site|website\s+of\s+the\s+research\s+grant|sphinx-material|"
    r"python-introduction|youtube\s+excel|co-creation|mingei|groundwater|virusvariants|"
    r"randomgen|voigtinference|multinetmetrics|map-of-melees|mnemet|marseille2022|linearmodels$",
    re.I,
)
SKIP_LANGS = {"CSS", "HTML", "Shell", "JavaScript", "TypeScript", "Makefile"}

PACKAGE_RE = re.compile(
    r"\b(?:package|toolbox|library)\b|bashtage/arch|mfe-toolbox|rugarch|rmgarch|"
    r"betategarch|lgarch|gasmodel|scoredrivenmodels|connectednessapproach|evim|mitisem",
    re.I,
)
REPLICATION_RE = re.compile(
    r"replicat|code\s+(?:for|corresponding\s+to)|data\s+archive|journal\s+data\s+archive|"
    r"zenodo|figshare|dataverse|zbw|supplement|\(20\d\d\)|\(19\d\d\)|for\s+['\"“]",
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


def classify_two_way(title: str, desc: str, source: str = "") -> str:
    blob = f"{title} {desc} {source}"
    # Explicit replication packages / paper-specific code always go to Paper Replication
    if REPLICATION_RE.search(blob) and not re.search(r"\b(?:r|python|julia|matlab)\s+package\b|toolbox", title, re.I):
        return "Paper Replication"
    if PACKAGE_RE.search(blob):
        return "Model Package"
    if re.search(r"for\s+hansen|for\s+.*\(\d{4}\)|paper|manuscript", blob, re.I):
        return "Paper Replication"
    return "Model Package"


def detect_topics(text: str) -> list[str]:
    t = []
    if re.search(r"score[\s-]*driven|generalized\s+autoregressive\s+score|\bgas\b|\bisd\b|implicit\s+score|gasmodel|betategarch", text, re.I):
        t.append("GAS / Score-Driven")
    if re.search(r"garch|mgarch|volatilit|bekk|dcc|realized|realised|arch\b", text, re.I):
        t.append("Volatility / GARCH")
    if re.search(r"correlation|covariance|copula|wishart|block\s+matrix|matrix|gft|lkj", text, re.I):
        t.append("Correlation / Covariance")
    if re.search(r"value[\s-]*at[\s-]*risk|expected\s+shortfall|covar|tail\s+risk|heavy[\s-]*tail|extreme\s+value|evim", text, re.I):
        t.append("VaR / ES / Tail Risk")
    if re.search(r"connectedness|spillover|risk\s+network|diebold", text, re.I):
        t.append("Risk Networks")
    return t or ["Financial Econometrics"]


def norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def harvest_github() -> list[dict]:
    items_by_url = {}

    def ingest_repo(repo: dict, from_core_user: bool = False) -> None:
        if repo.get("fork") or repo.get("archived"):
            return
        url  = repo.get("html_url", "")
        name = repo.get("full_name") or repo.get("name") or ""
        desc = (repo.get("description") or "").strip()
        lang = repo.get("language") or "Other"
        topics_raw = repo.get("topics") or []
        blob = f"{name} {desc} {' '.join(topics_raw)}"

        if NOISE_RE.search(blob) or lang in SKIP_LANGS:
            return
        if name.lower().endswith(".github.io") or name.lower().endswith("/web"):
            return
        if not from_core_user:
            if (repo.get("stargazers_count") or 0) < 5:
                return
            if not RELEVANT_RE.search(blob):
                return
        else:
            if not RELEVANT_RE.search(blob):
                return

        pushed = (repo.get("pushed_at") or repo.get("updated_at") or "")[:10]
        items_by_url[url.lower()] = {
            "id": f"gh:{name.lower()}",
            "title": name,
            "desc": desc or "Open-source econometric code repository.",
            "url": url,
            "paper_url": repo.get("homepage") or "",
            "author": (repo.get("owner") or {}).get("login") or "",
            "category": classify_two_way(name, desc, "GitHub"),
            "lang": lang,
            "stars": repo.get("stargazers_count") or 0,
            "updated": pushed,
            "topics": detect_topics(blob),
            "source": "GitHub",
        }

    for user in CORE_GH_USERS:
        data = fetch_json(
            f"https://api.github.com/users/{user}/repos?per_page=50&sort=updated",
            headers=gh_headers(),
        )
        if isinstance(data, list):
            for repo in data:
                ingest_repo(repo, from_core_user=True)
        time.sleep(0.35)

    for q in GH_QUERIES:
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": q, "sort": "stars", "order": "desc", "per_page": 20}
        )
        data = fetch_json(url, headers=gh_headers())
        if isinstance(data, dict):
            for repo in data.get("items", []):
                ingest_repo(repo, from_core_user=False)
        time.sleep(0.75)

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
            if len(txt) < 15 or not it["links"] or NOISE_RE.search(txt):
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
            clean_txt = re.sub(r"^(?:Computer\s+code|R\s+code|Ox\s+code)\s+(?:corresponding\s+to|for\s+(?:simulation|examples)\s+in|for)\s+", "", txt, flags=re.I).strip()
            title = it["links"][0]["text"].strip()
            title = re.sub(r"^(?:Computer\s+code|R\s+code)\s+(?:corresponding\s+to|for\s+(?:simulation|examples)\s+in|for)\s+", "", title, flags=re.I).strip() or clean_txt[:85]
            cat = "Model Package" if re.search(r"\b(?:package|toolbox|program)\b", txt, re.I) and not re.search(r"\(\d{4}\)", txt) else "Paper Replication"
            out.append({
                "id": f"gascode:{idx}:{href}",
                "title": title,
                "desc": clean_txt[:260],
                "url": href,
                "paper_url": "https://www.gasmodel.com/code.htm",
                "author": "GAS Model Archive",
                "category": cat,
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
    radar_file = DATA_DIR / "radar.json"
    if not radar_file.exists():
        return []
    rows = json.loads(radar_file.read_text(encoding="utf-8")).get("rows", [])
    out = []
    for r in rows:
        t = r.get("t") or ""
        j = r.get("j") or ""
        blob = f"{t} {j}"
        if NOISE_RE.search(blob):
            continue
        if not re.search(r"replication\s+(?:code|data|package)|data\s+archive|journal\s+data\s+archive|zenodo|figshare|dataverse|software\s+package|r\s+package|matlab\s+toolbox", blob, re.I):
            continue
        if not RELEVANT_RE.search(blob + " " + (r.get("ab") or "")):
            continue
        u = r.get("u") or r.get("oa") or ""
        if not u:
            continue
        lang = "Multi / Data"
        if re.search(r"\bmatlab\b", blob, re.I):
            lang = "MATLAB"
        elif re.search(r"\bpython\b", blob, re.I):
            lang = "Python"
        elif re.search(r"\bR\b|cran|creditr|rugarch|mitisem", blob, re.I):
            lang = "R"
        out.append({
            "id": f"rep:{r.get('doi') or u}",
            "title": t,
            "desc": f"{r.get('a', '')} · {j}".strip(" ·"),
            "url": r.get("oa") or u,
            "paper_url": u,
            "author": (r.get("a") or "").split(";")[0].strip(),
            "category": classify_two_way(t, j, j),
            "lang": lang,
            "stars": None,
            "updated": r.get("d") or r.get("y") or "",
            "topics": detect_topics(blob + " " + " ".join(r.get("kw") or [])),
            "source": j or "Data Archive",
        })
    return out


def harvest_scholar_code_pages() -> list[dict]:
    """Extracts direct code / archive / GitHub links from followed scholars' code subpages."""
    out = list(CURATED_TOOLBOXES)
    code_link_re = re.compile(
        r"github\.com/|gitlab\.com/|cran\.r-project\.org|pypi\.org|mathworks\.com|"
        r"\.(?:zip|tar\.gz|tgz|m|r|py|jl|ox|rar)(?:$|\?)|"
        r"zenodo\.org|dataverse|figshare|drive\.google\.com|dropbox\.com",
        re.I,
    )
    for scholar, page_url, default_cat in SCHOLAR_CODE_PAGES:
        try:
            req = urllib.request.Request(page_url, headers={"User-Agent": "Mozilla/5.0"})
            raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="replace")
            # Parse <li> or <p> blocks containing direct code links
            blocks = re.findall(r"<(?:li|p|tr)[^>]*>(.*?)</(?:li|p|tr)>", raw, re.I | re.S)
            if not blocks:
                blocks = [raw]
            seen_href = set()
            for blk in blocks:
                links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', blk, re.I | re.S)
                if not links:
                    continue
                txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", blk))).strip()
                if len(txt) < 12 or len(txt) > 700 or NOISE_RE.search(txt):
                    continue
                for href, atext in links:
                    full = urllib.parse.urljoin(page_url, href).strip()
                    if full in seen_href or not code_link_re.search(full):
                        continue
                    if full.rstrip("/").lower() in {
                        "https://github.com",
                        "https://github.com/reinhardhansen",
                        "https://github.com/bashtage",
                    }:
                        continue
                    seen_href.add(full)
                    atext_clean = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", atext))).strip()
                    blob = f"{txt} {atext_clean} {full}"
                    lang = "Multi / Data"
                    if re.search(r"\bmatlab\b|\.m\b", blob, re.I):
                        lang = "MATLAB"
                    elif re.search(r"\bpython\b|\.py\b|pypi", blob, re.I):
                        lang = "Python"
                    elif re.search(r"\bjulia\b|\.jl\b", blob, re.I):
                        lang = "Julia"
                    elif re.search(r"\bR\b|cran|\.r\b", blob):
                        lang = "R"
                    elif re.search(r"\box\b|\.ox\b", blob, re.I):
                        lang = "Ox / C++"
                    # Derive a clean title
                    title = txt
                    if len(title) > 110:
                        title = title[:107].rsplit(" ", 1)[0] + "..."
                    if len(title) < 15 and atext_clean:
                        title = f"{scholar} — {atext_clean}"
                    cat = "Model Package" if re.search(r"\b(?:package|toolbox|library)\b", blob, re.I) and not re.search(r"replicat|\(\d{4}\)", blob, re.I) else default_cat
                    out.append({
                        "id": f"schpage:{scholar}:{full}",
                        "title": title,
                        "desc": f"{scholar} · {txt[:240]}",
                        "url": full,
                        "paper_url": page_url,
                        "author": scholar,
                        "category": cat,
                        "lang": lang,
                        "stars": None,
                        "updated": "",
                        "topics": detect_topics(blob),
                        "source": urllib.parse.urlparse(page_url).netloc,
                    })
                    break
        except Exception as e:
            print(f"Scholar code page skipped ({scholar}): {str(e)[:70]}", flush=True)
    return out


def harvest_zbw_datacite() -> list[dict]:
    """Fetches official JAE / ZBW Journal Data Archive replication packages via DataCite API."""
    out = []
    queries = [
        'publisher:*ZBW* AND (GARCH OR MGARCH OR "realized volatility" OR "stochastic volatility")',
        'publisher:*ZBW* AND ("score-driven" OR "correlation matrix" OR "covariance matrix" OR Wishart OR copula)',
        'publisher:*ZBW* AND ("Value-at-Risk" OR "expected shortfall" OR "tail risk" OR connectedness OR spillover)',
    ]
    for q in queries:
        url = "https://api.datacite.org/dois?" + urllib.parse.urlencode(
            {"query": q, "page[size]": 40, "sort": "-created"}
        )
        data = fetch_json(url)
        if not isinstance(data, dict):
            continue
        for item in data.get("data", []):
            attr = item.get("attributes") or {}
            doi  = (attr.get("doi") or "").strip().lower()
            titles = attr.get("titles") or []
            title = (titles[0].get("title") if titles else "") or ""
            title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", title))).strip()
            if not title or not doi or NOISE_RE.search(title):
                continue
            descs = attr.get("descriptions") or []
            desc_raw = (descs[0].get("description") if descs else "") or ""
            desc_raw = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", desc_raw))).strip()
            blob = f"{title} {desc_raw}"
            if not RELEVANT_RE.search(blob):
                continue
            creators = "; ".join(c.get("name", "") for c in (attr.get("creators") or [])[:5] if c.get("name"))
            pub_year = str(attr.get("publicationYear") or "")
            created  = (attr.get("created") or pub_year)[:10]
            lang = "Multi / Data"
            if re.search(r"\bmatlab\b", blob, re.I):
                lang = "MATLAB"
            elif re.search(r"\bpython\b", blob, re.I):
                lang = "Python"
            elif re.search(r"\bjulia\b", blob, re.I):
                lang = "Julia"
            elif re.search(r"\bR\b|RStudio", blob):
                lang = "R"
            elif re.search(r"\box\b|oxmetrics", blob, re.I):
                lang = "Ox / C++"
            out.append({
                "id": f"zbw:{doi}",
                "title": title,
                "desc": (f"{creators} · {desc_raw}" if desc_raw else creators)[:280],
                "url": f"https://doi.org/{doi}",
                "paper_url": "",
                "author": creators.split(";")[0].strip(),
                "category": "Paper Replication",
                "lang": lang,
                "stars": None,
                "updated": created,
                "topics": detect_topics(blob),
                "source": "ZBW / JAE Data Archive",
            })
        time.sleep(0.35)
    return out


def harvest_harvard_dataverse() -> list[dict]:
    """Fetches official REStat / JBES / Econ replication datasets via Harvard Dataverse Search API."""
    out = []
    queries = [
        'GARCH OR "realized volatility" OR "stochastic volatility"',
        '"score-driven" OR "correlation matrix" OR "covariance matrix" OR "expected shortfall"',
        '"Value-at-Risk" OR "tail risk" OR "tail connectedness" OR "volatility spillover"',
    ]
    for q in queries:
        url = "https://dataverse.harvard.edu/api/search?" + urllib.parse.urlencode(
            {"q": q, "type": "dataset", "per_page": 25, "sort": "date", "order": "desc"}
        )
        data = fetch_json(url)
        if not isinstance(data, dict):
            continue
        for it in (data.get("data") or {}).get("items", []):
            title = (it.get("name") or "").strip()
            link  = (it.get("url") or "").strip()
            desc  = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", it.get("description") or ""))).strip()
            blob  = f"{title} {desc}"
            if not title or not link or NOISE_RE.search(blob) or not RELEVANT_RE.search(blob):
                continue
            authors = "; ".join((it.get("authors") or [])[:5])
            pub = (it.get("published_at") or "")[:10]
            dv_name = it.get("name_of_dataverse") or "Harvard Dataverse"
            lang = "Multi / Data"
            if re.search(r"\bmatlab\b", blob, re.I):
                lang = "MATLAB"
            elif re.search(r"\bpython\b", blob, re.I):
                lang = "Python"
            elif re.search(r"\bR\b", blob):
                lang = "R"
            elif re.search(r"\bstata\b", blob, re.I):
                lang = "Stata"
            out.append({
                "id": f"dv:{it.get('global_id') or link}",
                "title": title,
                "desc": (f"{authors} · {desc}" if desc else f"{authors} · {dv_name}")[:280],
                "url": link,
                "paper_url": "",
                "author": authors.split(";")[0].strip(),
                "category": "Paper Replication",
                "lang": lang,
                "stars": None,
                "updated": pub,
                "topics": detect_topics(blob),
                "source": dv_name[:28],
            })
        time.sleep(0.35)
    return out


def harvest_zenodo() -> list[dict]:
    """Fetches econometric replication packages & software from Zenodo REST API."""
    out = []
    queries = [
        '("score-driven" OR "GARCH" OR "realized volatility" OR "expected shortfall") AND (replication OR econometrics)',
        '("correlation matrix" OR "covariance matrix" OR "tail connectedness") AND (replication OR econometrics)',
    ]
    for q in queries:
        url = "https://zenodo.org/api/records?" + urllib.parse.urlencode(
            {"q": q, "size": 20, "sort": "mostrecent"}
        )
        data = fetch_json(url, timeout=20)
        if not isinstance(data, dict):
            continue
        for hit in (data.get("hits") or {}).get("hits", []):
            meta = hit.get("metadata") or {}
            rtype = (meta.get("resource_type") or {}).get("type") or ""
            if rtype not in {"software", "dataset"}:
                continue
            title = (meta.get("title") or "").strip()
            desc  = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", meta.get("description") or ""))).strip()
            blob  = f"{title} {desc}"
            if not title or NOISE_RE.search(blob) or not RELEVANT_RE.search(blob):
                continue
            link = (hit.get("links") or {}).get("self_html") or (f"https://doi.org/{meta['doi']}" if meta.get("doi") else "")
            if not link:
                continue
            creators = "; ".join(c.get("name", "") for c in (meta.get("creators") or [])[:5] if c.get("name"))
            pub = (meta.get("publication_date") or "")[:10]
            lang = "Multi / Data"
            if re.search(r"\bmatlab\b", blob, re.I):
                lang = "MATLAB"
            elif re.search(r"\bpython\b", blob, re.I):
                lang = "Python"
            elif re.search(r"\bjulia\b", blob, re.I):
                lang = "Julia"
            elif re.search(r"\bR\b", blob):
                lang = "R"
            out.append({
                "id": f"zenodo:{hit.get('id')}",
                "title": title,
                "desc": (f"{creators} · {desc}" if desc else creators)[:280],
                "url": link,
                "paper_url": "",
                "author": creators.split(";")[0].strip(),
                "category": "Model Package" if rtype == "software" and not REPLICATION_RE.search(blob) else "Paper Replication",
                "lang": lang,
                "stars": None,
                "updated": pub,
                "topics": detect_topics(blob),
                "source": "Zenodo",
            })
        time.sleep(0.35)
    return out


def harvest_jss() -> list[dict]:
    """Fetches statistical & econometric model packages published in Journal of Statistical Software (ISSN 1548-7660)."""
    out = []
    queries = [
        "GARCH volatility realized ARCH",
        "score-driven GAS copula tail risk",
        "covariance correlation matrix factor time series",
    ]
    for q in queries:
        url = "https://api.crossref.org/journals/1548-7660/works?" + urllib.parse.urlencode(
            {"query": q, "rows": 20, "select": "DOI,title,author,issued,published,abstract"}
        )
        data = fetch_json(url)
        if not isinstance(data, dict):
            continue
        for x in (data.get("message") or {}).get("items", []):
            doi = (x.get("DOI") or "").strip().lower()
            title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", " ".join(x.get("title", []))))).strip()
            ab = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x.get("abstract", "")))).strip()
            blob = f"{title} {ab}"
            if not title or not doi or NOISE_RE.search(blob):
                continue
            if not re.search(r"garch|volatilit|score[\s-]*driven|\bgas\b|copula|tail\s+risk|value[\s-]*at[\s-]*risk|expected\s+shortfall|covariance|correlation|wishart|stochastic\s+volatilit|connectedness|extreme\s+value", blob, re.I):
                continue
            authors = "; ".join(" ".join(filter(None, [a.get("given"), a.get("family")])) for a in x.get("author", [])[:5])
            parts = (x.get("issued") or x.get("published") or {}).get("date-parts", [[]])[0]
            dt = "-".join(str(v).zfill(4 if i == 0 else 2) for i, v in enumerate(parts))
            lang = "R"
            if re.search(r"\bmatlab\b", blob, re.I):
                lang = "MATLAB"
            elif re.search(r"\bpython\b", blob, re.I):
                lang = "Python"
            elif re.search(r"\bjulia\b", blob, re.I):
                lang = "Julia"
            out.append({
                "id": f"jss:{doi}",
                "title": title,
                "desc": (f"{authors} · Journal of Statistical Software" + (f" — {ab[:180]}" if ab else ""))[:280],
                "url": f"https://doi.org/{doi}",
                "paper_url": f"https://doi.org/{doi}",
                "author": authors.split(";")[0].strip(),
                "category": "Model Package",
                "lang": lang,
                "stars": None,
                "updated": dt,
                "topics": detect_topics(blob),
                "source": "J. Stat. Software",
            })
        time.sleep(0.35)
    return out


def main() -> None:
    gh_items   = harvest_github()
    page_items = harvest_scholar_code_pages()
    zbw_items  = harvest_zbw_datacite()
    dv_items   = harvest_harvard_dataverse()
    zen_items  = harvest_zenodo()
    jss_items  = harvest_jss()
    rep_items  = harvest_radar_replications()
    gas_items  = harvest_gasmodel_code()

    merged_url = {}
    seen_titles = set()
    for item in gh_items + page_items + zbw_items + dv_items + zen_items + jss_items + rep_items + gas_items:
        ukey = (item.get("url") or item["id"]).strip().lower().rstrip("/")
        tkey = norm_title(item.get("title", ""))
        if ukey in merged_url or (len(tkey) > 16 and tkey in seen_titles):
            continue
        merged_url[ukey] = item
        if len(tkey) > 16:
            seen_titles.add(tkey)

    rows = sorted(
        merged_url.values(),
        key=lambda x: (x.get("updated") or "0000", x.get("stars") or 0),
        reverse=True,
    )
    rep_cnt = sum(1 for r in rows if r["category"] == "Paper Replication")
    pkg_cnt = sum(1 for r in rows if r["category"] == "Model Package")
    payload = {
        "updated_at": TODAY_CST,
        "count": len(rows),
        "paper_replications": rep_cnt,
        "model_packages": pkg_cnt,
        "rows": rows,
    }
    OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[{TODAY_CST}] Data & Code clean build: total={len(rows)} (Paper Replications={rep_cnt}, Model Packages={pkg_cnt})", flush=True)


if __name__ == "__main__":
    main()
