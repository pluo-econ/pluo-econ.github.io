const TOPIC_EN = {
  "ISD 隐式得分动态": "Implicit Score-Driven (ISD)",
  "GAS / DCS 得分动态": "GAS / Score-Driven",
  "波动率 / GARCH": "Volatility / GARCH",
  "协方差矩阵": "Covariance Matrices",
  "相关矩阵 / 依赖": "Correlation Matrices / Dependence",
  "VaR / ES / 尾部风险": "VaR / ES / Tail Risk",
  "组合风险 / 对冲": "Portfolio Risk / Hedging",
  "GAS网站索引候选": "GAS Website Index"
};

const PRIO_EN = {
  "A 核心方法候选": "A · Core Method",
  "B 主题相关候选": "B · Topic Relevant",
  "B 关注学者论文": "B · Topic Relevant",
  "C 摘要命中待核验": "C · Abstract Match",
  "C 索引补漏待核验": "C · Index Match"
};

let PROFILE = null;
let DATA = null;
let SCHOLARS = [];
let DAILY_INDEX = [];
let filtered = [];
let page = 0;
let showSavedOnly = false;
const WATCHLIST_MODE = new URLSearchParams(window.location.search).get("watchlist") === "1";
const PAGE_SIZE = 35;
const SAVED_KEY = "luopan_zotero_saved_v1";
let savedSet = new Set(JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"));

const rowKey = r => (r.doi ? r.doi.toLowerCase() : r.t);

function persistSaved() {
  localStorage.setItem(SAVED_KEY, JSON.stringify([...savedSet]));
  updateSavedBtn();
}

function updateSavedBtn() {
  const btn = $("btn-toggle-saved");
  if (!btn) return;
  btn.textContent = showSavedOnly
    ? `Showing Reading List (${savedSet.size}) ×`
    : `Reading List (${savedSet.size})`;
  btn.style.background = showSavedOnly ? "var(--accent)" : "var(--surface)";
  btn.style.color = showSavedOnly ? "#ffffff" : "var(--accent)";
}

function buildRisItem(r) {
  let out = `TY  - JOUR\nTI  - ${r.t}\nJO  - ${r.j}\nPY  - ${r.y}\n`;
  if (r.doi) out += `DO  - ${r.doi}\n`;
  if (r.u) out += `UR  - ${r.u}\n`;
  if (r.oa) out += `L1  - ${r.oa}\n`;
  if (r.ab) out += `AB  - ${cleanAbs(r.ab).replace(/\r?\n/g, " ")}\n`;
  for (const a of (r.a || "").split("; ")) if (a) out += `AU  - ${a}\n`;
  const kws = (r.kw && r.kw.length) ? r.kw : (r.tp || []).filter(x => x !== "关注学者").map(mapTopic);
  for (const k of kws) out += `KW  - ${fmtKw(k)}\n`;
  return out + "ER  - \n";
}

function downloadRis(items, filename) {
  const text = items.map(buildRisItem).join("\n");
  const blob = new Blob([text], { type: "application/x-research-info-systems;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
}

function buildCoins(r) {
  const params = new URLSearchParams({
    ctx_ver: "Z39.88-2004",
    rft_val_fmt: "info:ofi/fmt:kev:mtx:journal",
    "rft.genre": "article",
    "rft.atitle": r.t || "",
    "rft.jtitle": r.j || "",
    "rft.date": r.y || ""
  });
  if (r.doi) params.append("rft_id", `info:doi/${r.doi}`);
  if (r.oa) params.append("rft_id", r.oa);
  return params.toString();
}

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[c]));

const mapTopic = t => TOPIC_EN[t] || t;
const cleanAbs = s => String(s || "").replace(/^(?:abstract|summary)\s*[:.\-–—]?\s+/i, "").trim();
const mapPrio  = p => PRIO_EN[p] || p;
const MINOR_WORDS = new Set(["of", "and", "in", "on", "for", "to", "the", "with", "by", "at", "a", "an", "from", "as", "or", "nor", "but", "per", "via", "into", "over", "under"]);
function capToken(token, forceCap) {
  if (!token) return "";
  if (/[A-Z]{2,}/.test(token) || /^[a-z][A-Z]/.test(token)) return token;
  if (token.includes("-") || token.includes("‐") || token.includes("–")) {
    return token.split(/([-‐–])/).map((part, i) => {
      if (part === "-" || part === "‐" || part === "–") return part;
      return capToken(part, forceCap && i === 0);
    }).join("");
  }
  const m = token.match(/^([^A-Za-z]*)([A-Za-z]+)(.*)$/);
  if (!m) return token;
  const [, pre, core, post] = m;
  if (!forceCap && MINOR_WORDS.has(core.toLowerCase())) return pre + core.toLowerCase() + post;
  return pre + core.charAt(0).toUpperCase() + core.slice(1) + post;
}
function fmtTitle(s) {
  const words = String(s || "").trim().split(/\s+/);
  let afterColon = false;
  return words.map((w, idx) => {
    const forceCap = idx === 0 || idx === words.length - 1 || afterColon;
    const out = capToken(w, forceCap);
    afterColon = /[:?!—]$/.test(w);
    return out;
  }).join(" ");
}
function fmtKw(s) {
  return fmtTitle(s);
}

function renderHeader() {
  if (!PROFILE) return;
  document.title = `${PROFILE.name} · ${PROFILE.title}`;
  $("radar-title").textContent = PROFILE.title;
  const byline = $("author-byline");
  if (byline) {
    const parts = [esc(PROFILE.name)];
    if (PROFILE.affiliation) parts.push(esc(PROFILE.affiliation));
    if (PROFILE.email) parts.push(`<a href="mailto:${esc(PROFILE.email)}" style="color:var(--muted);border-bottom:1px dotted #b8c4cf">${esc(PROFILE.email)}</a>`);
    byline.innerHTML = parts.join(" &middot; ");
  }
  $("interests-list").innerHTML = (PROFILE.interests || [])
    .map(x => `<li>${esc(x)}</li>`)
    .join("");
}

function populateFilters() {
  const rows = DATA.rows;
  const fill = (id, vals, rev = false) => {
    const sel = $(id);
    while (sel.options.length > 1) sel.remove(1);
    const uniq = [...new Set(vals.filter(Boolean))].sort();
    if (rev) uniq.reverse();
    for (const v of uniq) sel.add(new Option(v, v));
  };
  fill("f-topic", rows.flatMap(r => (r.tp || []).filter(x => x !== "关注学者").map(mapTopic)));
  fill("f-year", rows.map(r => r.y), true);
  fill("f-priority", rows.map(r => mapPrio(r.p)));
  if (WATCHLIST_MODE) {
    const sel = $("f-scholar");
    while (sel.options.length > 3) sel.remove(3);
    const names = [...new Set(rows.flatMap(r => r.fs || []))].sort();
    for (const n of names) sel.add(new Option(n, n));
  }
}

function renderList() {
  const q = $("q").value.trim().toLowerCase();
  const scholar = WATCHLIST_MODE ? $("f-scholar").value : "";
  const topic = $("f-topic").value;
  const year = $("f-year").value;
  const prio = $("f-priority").value;
  const rec = $("f-rec").checked;
  const sort = $("f-sort").value;

  filtered = DATA.rows.filter(r => {
    const topicsEn = (r.tp || []).filter(x => x !== "关注学者").map(mapTopic);
    const prioEn   = mapPrio(r.p);
    const scholarMatch =
      !scholar ||
      (scholar === "__ANY__" ? (r.fs && r.fs.length > 0) :
       scholar === "__EXT__" ? (r.sc !== "期刊题录") :
       (r.fs && r.fs.includes(scholar)));
    return (
      (!showSavedOnly || savedSet.has(rowKey(r))) &&
      scholarMatch &&
      (!topic || topicsEn.includes(topic)) &&
      (!year || r.y === year) &&
      (!prio || prioEn === prio) &&
      (!rec || r.rec) &&
      (!q || [r.t, r.a, r.doi, r.ab, topicsEn.join(" "), (r.kw || []).join(" ")].join(" ").toLowerCase().includes(q))
    );
  });

  filtered.sort((a, b) => {
    if (sort === "old") return (a.d || "").localeCompare(b.d || "");
    if (sort === "priority") return mapPrio(a.p).localeCompare(mapPrio(b.p)) || (b.d || "").localeCompare(a.d || "");
    if (sort === "cited") return (b.c || 0) - (a.c || 0);
    return (b.d || "").localeCompare(a.d || "");
  });

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  if (page >= totalPages) page = totalPages - 1;
  $("match-count").textContent = `${filtered.length.toLocaleString()} matching papers`;
  $("page-info").textContent = `${page + 1} / ${totalPages}`;
  $("prev").disabled = page === 0;
  $("next").disabled = (page + 1) * PAGE_SIZE >= filtered.length;

  const slice = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  $("lit-list").innerHTML = slice.map(r => {
    const topicsEn = (r.tp || []).filter(x => x !== "关注学者").map(mapTopic);
    const kwsShow  = (r.kw && r.kw.length) ? r.kw.slice(0, 5) : topicsEn.slice(0, 4);
    const key      = rowKey(r);
    const isSaved  = savedSet.has(key);
    return `
    <article class="lit-card">
      <span class="Z3988" title="${esc(buildCoins(r))}"></span>
      <a class="lit-title" href="${esc(r.u)}" target="_blank" rel="noopener">${esc(fmtTitle(r.t))}</a>
      <div class="lit-meta">
        ${esc(r.a)}<br>
        <strong>${esc(r.j)}</strong> · ${esc(r.d)}
        ${r.c != null ? ` · Cited ${r.c}` : ""}
      </div>
      ${kwsShow.length ? `
      <div class="kw-row">
        ${kwsShow.map(k => `<button type="button" class="kw-chip" data-kw="${esc(k)}">${esc(fmtKw(k))}</button>`).join("")}
      </div>` : ""}
      ${r.ab ? `
      <details>
        <summary>View abstract</summary>
        <p class="lit-abs">${esc(cleanAbs(r.ab))}</p>
      </details>` : ""}
      <div class="lit-actions">
        <button class="act-btn${isSaved ? " saved" : ""}" type="button" data-save="${esc(key)}">${isSaved ? "✓ Saved" : "+ Reading List"}</button>
        ${r.doi ? `<button class="act-btn" type="button" data-copydoi="${esc(r.doi)}">Copy DOI</button>` : ""}
        <button class="act-btn" type="button" data-ris="${esc(key)}" title="Download RIS with metadata, abstract, keywords & PDF link for Zotero">Zotero (.ris)</button>
        <a class="act-link" href="${esc(r.u)}" target="_blank" rel="noopener">Publisher ↗</a>
        ${r.oa ? `<a class="act-link oa" href="${esc(r.oa)}" target="_blank" rel="noopener">Free PDF ↗</a>` : ""}
        <a class="act-link muted" href="https://scholar.google.com/scholar?q=${encodeURIComponent(r.t)}" target="_blank" rel="noopener">Google Scholar ↗</a>
      </div>
    </article>
  `;
  }).join("");
}

function renderScholars() {
  if (!WATCHLIST_MODE) return;
  const counts = {};
  for (const s of (DATA.stats.scholar_counts || [])) counts[s.id] = s.kept;
  $("scholars-tbody").innerHTML = SCHOLARS.map(s => `
    <tr>
      <td><a href="${esc(s.homepage)}" target="_blank" rel="noopener"><strong>${esc(s.name)}</strong></a></td>
      <td>${esc(s.affiliation)}</td>
      <td style="font-family:var(--font-mono);font-size:12.5px"><a href="https://openalex.org/${esc(s.openalex_id)}" target="_blank" rel="noopener">${esc(s.openalex_id)}</a></td>
      <td>${counts[s.id] ?? "—"}</td>
      <td><button class="small-btn" type="button" onclick="jumpScholar('${esc(s.name).replace(/'/g, "\\'")}')">Filter papers →</button></td>
    </tr>
  `).join("");
}

window.jumpScholar = function (name) {
  $("f-scholar").value = name;
  page = 0;
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === "catalog"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.id === "panel-catalog"));
  renderList();
  window.scrollTo(0, 0);
};

function renderJournals() {
  const jc = DATA.stats.journal_counts || {};
  $("journals-tbody").innerHTML = Object.entries(jc).map(([code, s]) => `
    <tr>
      <td style="font-family:var(--font-mono);font-weight:600">${esc(code)}</td>
      <td>${esc(s.journal)}</td>
      <td>${s.retrieved.toLocaleString()}</td>
      <td>${s.selected.toLocaleString()}</td>
      <td>${s.with_abstract.toLocaleString()}</td>
    </tr>
  `).join("");
}

function renderDaily() {
  const box = $("daily-container");
  if (!DAILY_INDEX.length) {
    box.innerHTML = `<div class="paper"><p style="margin:0;color:var(--muted)">No incremental daily digests yet. The automated GitHub Action runs daily at 13:00 CST (05:00 UTC) and publishes new papers here whenever detected.</p></div>`;
    return;
  }
  box.innerHTML = DAILY_INDEX.map(d => `
    <article class="paper">
      <div class="paper-title">${esc(d.date)} · ${d.tier1_count} Must-Read · ${d.tier2_count} Quick Scan</div>
      <div class="paper-meta"><a href="./data/daily/${esc(d.date)}.md" target="_blank">Markdown</a> · <a href="./data/daily/${esc(d.date)}.ris" download>RIS</a></div>
      ${(d.highlights || []).map(h => `<div style="margin:6px 0">• <a href="${esc(h.url)}" target="_blank" rel="noopener"><strong>${esc(h.title)}</strong></a> — ${esc(h.authors)} (<em>${esc(h.journal)}</em>)</div>`).join("")}
    </article>
  `).join("");
}

$("lit-list").addEventListener("click", e => {
  const kwBtn = e.target.closest("button[data-kw]");
  if (kwBtn) {
    $("q").value = kwBtn.dataset.kw;
    page = 0;
    renderList();
    window.scrollTo(0, 0);
    return;
  }
  const saveBtn = e.target.closest("button[data-save]");
  if (saveBtn) {
    const key = saveBtn.dataset.save;
    if (savedSet.has(key)) savedSet.delete(key);
    else savedSet.add(key);
    persistSaved();
    renderList();
    return;
  }
  const risBtn = e.target.closest("button[data-ris]");
  if (risBtn) {
    const key = risBtn.dataset.ris;
    const item = DATA.rows.find(r => rowKey(r) === key);
    if (item) {
      const slug = (item.doi || item.t || "paper").replace(/[^a-zA-Z0-9]+/g, "_").slice(0, 48);
      downloadRis([item], `${slug}.ris`);
    }
    return;
  }
  const doiBtn = e.target.closest("button[data-copydoi]");
  if (doiBtn) {
    const doi = doiBtn.dataset.copydoi;
    navigator.clipboard?.writeText(doi).then(() => {
      const old = doiBtn.textContent;
      doiBtn.textContent = "Copied!";
      setTimeout(() => { doiBtn.textContent = old; }, 1200);
    });
  }
});

$("btn-toggle-saved").addEventListener("click", () => {
  showSavedOnly = !showSavedOnly;
  page = 0;
  updateSavedBtn();
  renderList();
});

$("btn-copy-dois").addEventListener("click", () => {
  const source = savedSet.size > 0
    ? DATA.rows.filter(r => savedSet.has(rowKey(r)))
    : filtered.slice(0, 100);
  const dois = source.map(r => r.doi).filter(Boolean).join("\n");
  if (!dois) return;
  navigator.clipboard?.writeText(dois).then(() => {
    const btn = $("btn-copy-dois");
    btn.textContent = `Copied ${dois.split("\n").length} DOIs!`;
    setTimeout(() => { btn.textContent = "Copy DOIs (Zotero)"; }, 1800);
  });
});

$("btn-export-ris").addEventListener("click", () => {
  const source = savedSet.size > 0
    ? DATA.rows.filter(r => savedSet.has(rowKey(r)))
    : filtered.slice(0, 500);
  const name = savedSet.size > 0
    ? `zotero_reading_list_${new Date().toISOString().slice(0, 10)}.ris`
    : `literature_radar_${new Date().toISOString().slice(0, 10)}.ris`;
  downloadRis(source, name);
});

document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    $(`panel-${btn.dataset.tab}`).classList.add("active");
  });
});

for (const id of ["q", "f-scholar", "f-topic", "f-year", "f-priority", "f-sort", "f-rec"]) {
  $(id).addEventListener(id === "q" ? "input" : "change", () => {
    page = 0;
    renderList();
  });
}
$("prev").addEventListener("click", () => { if (page > 0) { page--; renderList(); window.scrollTo(0, 0); } });
$("next").addEventListener("click", () => { if ((page + 1) * PAGE_SIZE < filtered.length) { page++; renderList(); window.scrollTo(0, 0); } });

const loaders = [
  fetch("./data/profile.json").then(r => r.json()),
  fetch("./data/radar.json?v=4").then(r => r.json()),
  fetch("./data/daily/index.json").then(r => r.json()).catch(() => [])
];
if (WATCHLIST_MODE) {
  loaders.push(fetch("./config/scholars.json").then(r => r.json()).catch(() => ({ scholars: [] })));
}

Promise.all(loaders).then(([profileData, radarData, dailyIdx, scholarsCfg]) => {
  PROFILE = profileData;
  DATA = radarData;
  DAILY_INDEX = dailyIdx || [];
  SCHOLARS = (scholarsCfg && scholarsCfg.scholars) || [];

  if (WATCHLIST_MODE) {
    $("f-scholar").style.display = "";
    $("tab-scholars").style.display = "";
  }

  $("st-total").textContent = (DATA.stats.retrieved_unique || 0).toLocaleString();
  $("st-sel").textContent = DATA.rows.length.toLocaleString();
  $("st-core").textContent = DATA.rows.filter(r => (r.p || "").startsWith("A")).length.toLocaleString();
  $("st-gas").textContent = DATA.rows.filter(r => (r.tp || []).some(t => t.startsWith("GAS /") || t.startsWith("ISD"))).length.toLocaleString();
  $("footer-updated").textContent = `Updated ${DATA.updated_at || "—"}`;

  renderHeader();
  populateFilters();
  renderScholars();
  renderDaily();
  updateSavedBtn();
  renderList();
});
