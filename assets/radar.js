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

const UI = {
  en: {
    lang_btn: "中文",
    lbl_interests: "Research Interests",
    lbl_total: "39-Journal Records",
    lbl_sel: "Screened Candidates",
    lbl_core: "Core Method (A)",
    lbl_gas: "GAS / ISD Hits",
    tab_catalog: "Catalog",
    tab_fx: "FX Comovement",
    tab_codedata: "Data & Code",
    tab_daily: "Daily Digests",
    tab_scholars: "31 Scholars",
    cd_q_ph: "Search paper, model, package, language...",
    cd_tab_rep: n => `Paper Replications (${n})`,
    cd_tab_pkg: n => `Model Packages (${n})`,
    cd_lang: "All Languages",
    cd_sort_new: "Newest Updated",
    cd_sort_stars: "Most Stars",
    cd_matched: n => `${n.toLocaleString()} items`,
    cd_open: "Code / Data ↗",
    cd_paper: "Related Paper ↗",
    q_ph: "Search title, authors, DOI, GAS, ISD...",
    f_scholar: "All Scholars",
    f_scholar_any: "★ Watchlist Only",
    f_scholar_ext: "Working Papers & External",
    f_journal: "All Journals",
    j_th_code: "Code",
    j_th_name: "Journal",
    j_th_tier: "Tier",
    j_th_issn: "ISSN",
    j_th_ret: "Records (1982+)",
    j_th_sel: "Screened",
    j_th_act: "Action",
    f_topic: "All Topics",
    f_year: "All Years",
    f_priority: "All Priorities",
    sort_new: "Newest First",
    sort_old: "Oldest First",
    sort_priority: "Core Method First",
    sort_cited: "Most Cited",
    lbl_rec: "Priority Reading",
    reading_list: n => `Reading List (${n})`,
    showing_list: n => `Showing Reading List (${n}) ×`,
    copy_dois: "Copy DOIs (Zotero)",
    copied_dois: n => `Copied ${n} DOIs!`,
    export_ris: "Export RIS",
    prev: "Prev",
    next: "Next",
    matched: n => `${n.toLocaleString()} matching papers`,
    cited: n => `Cited ${n}`,
    view_abs: "View abstract",
    add_list: "+ Reading List",
    saved: "✓ Saved",
    copy_doi: "Copy DOI",
    copied: "Copied!",
    zotero_ris: "Zotero (.ris)",
    publisher: "Publisher ↗",
    free_pdf: "Free PDF ↗",
    gscholar: "Google Scholar ↗",
    daily_empty: "No incremental daily digests yet. The automated GitHub Action runs daily at 13:00 CST (05:00 UTC) and publishes new papers here whenever detected.",
    filter_papers: "Filter papers →",
    updated: d => `Updated ${d || "—"}`,
    v_eyebrow: "Visitor Log",
    v_heading: "Visitors by Region",
    v_all: "All time",
    v_30d: "Last 30 days",
    v_visitors: "visitors",
    v_visits: "visits",
    v_countries: "countries & regions",
    v_th_region: "Country or region",
    v_th_visitors: "Visitors",
    v_th_visits: "Visits",
    v_since: s => `Since ${s}`,
    v_more: n => `Show ${n} more`,
    v_less: "Show less"
  },
  zh: {
    lang_btn: "EN",
    lbl_interests: "研究兴趣",
    lbl_total: "39 刊去重题录",
    lbl_sel: "筛选文献总数",
    lbl_core: "核心方法 (A)",
    lbl_gas: "GAS / ISD 命中",
    tab_catalog: "文献目录",
    tab_fx: "汇率共动专栏",
    tab_codedata: "代码与数据",
    tab_daily: "每日简报",
    tab_scholars: "31 位学者",
    cd_q_ph: "搜索论文、模型、工具包、语言...",
    cd_tab_rep: n => `论文复现 (${n})`,
    cd_tab_pkg: n => `模型方法 (${n})`,
    cd_lang: "全部语言",
    cd_sort_new: "按最近更新",
    cd_sort_stars: "按 Star 最高",
    cd_matched: n => `共匹配 ${n.toLocaleString()} 项`,
    cd_open: "代码 / 数据入口 ↗",
    cd_paper: "对应论文 ↗",
    q_ph: "搜索标题、作者、DOI、GAS、ISD...",
    f_scholar: "全部学者",
    f_scholar_any: "★ 仅看关注学者",
    f_scholar_ext: "工作论文与刊外文献",
    f_journal: "全部期刊",
    j_th_code: "缩写",
    j_th_name: "期刊名称",
    j_th_tier: "级别",
    j_th_issn: "ISSN",
    j_th_ret: "题录数 (1982+)",
    j_th_sel: "入库数",
    j_th_act: "操作",
    f_topic: "全部主题",
    f_year: "全部年份",
    f_priority: "全部优先级",
    sort_new: "按日期最新",
    sort_old: "按日期最早",
    sort_priority: "按核心方法优先",
    sort_cited: "按被引数最高",
    lbl_rec: "优先阅读",
    reading_list: n => `想读清单 (${n})`,
    showing_list: n => `仅看想读清单 (${n}) ×`,
    copy_dois: "复制 DOI (Zotero)",
    copied_dois: n => `已复制 ${n} 条 DOI！`,
    export_ris: "导出 RIS",
    prev: "上一页",
    next: "下一页",
    matched: n => `共匹配 ${n.toLocaleString()} 篇文献`,
    cited: n => `被引 ${n}`,
    view_abs: "查看摘要",
    add_list: "+ 想读清单",
    saved: "✓ 已加入",
    copy_doi: "复制 DOI",
    copied: "已复制！",
    zotero_ris: "导入 Zotero (.ris)",
    publisher: "出版社 ↗",
    free_pdf: "免费 PDF ↗",
    gscholar: "谷歌学术 ↗",
    daily_empty: "暂无增量日报记录。每日北京时间 13:00（UTC 05:00）云端自动检查 39 刊的新增论文，有新增时自动发布到此页面。",
    filter_papers: "查看论文 →",
    updated: d => `更新于 ${d || "—"}`,
    v_eyebrow: "访客记录",
    v_heading: "按国家与地区统计",
    v_all: "累计全部",
    v_30d: "近 30 天",
    v_visitors: "位访客",
    v_visits: "次访问",
    v_countries: "个国家与地区",
    v_th_region: "国家或地区",
    v_th_visitors: "访客数",
    v_th_visits: "访问次数",
    v_since: s => `统计自 ${s}`,
    v_more: n => `展开其余 ${n} 个地区`,
    v_less: "收起"
  }
};

let lang = localStorage.getItem("pluo_lang") || "en";
let PROFILE = null;
let DATA = null;
let FULL_ARCHIVE_LOADED = false;
let SCHOLARS = [];
let JOURNALS = [];
let ZH_DATA = null;
let zhFiltered = [];
let zhPage = 0;
let FX_DATA = null;
let fxFiltered = [];
let fxPage = 0;
let DAILY_INDEX = [];
let CODE_DATA = null;
let codeCategory = "Paper Replication";
let VISITOR_DATA = null;
let visitorRange = "all_time";
let visitorExpanded = false;
let filtered = [];
let page = 0;
let showSavedOnly = false;
const _wlParam = new URLSearchParams(window.location.search).get("watchlist");
if (_wlParam === "1") localStorage.setItem("pluo_watchlist_unlocked", "1");
else if (_wlParam === "0") localStorage.removeItem("pluo_watchlist_unlocked");
const WATCHLIST_MODE = localStorage.getItem("pluo_watchlist_unlocked") === "1";
const PAGE_SIZE = 35;
const SAVED_KEY = "luopan_zotero_saved_v1";
let savedSet = new Set(JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"));

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[c]));
const rowKey = r => (r.doi ? r.doi.toLowerCase() : r.t);

const mapTopic = t => (lang === "zh" ? t : (TOPIC_EN[t] || t));
const mapPrio  = p => (lang === "zh" ? (p === "B 关注学者论文" ? "B 主题相关候选" : p) : (PRIO_EN[p] || p));
const cleanAbs = s => String(s || "").replace(/^(?:abstract|summary)\s*[:.\-–—]?\s+/i, "").trim();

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
function fmtKw(s) { return fmtTitle(s); }

function persistSaved() {
  localStorage.setItem(SAVED_KEY, JSON.stringify([...savedSet]));
  updateSavedBtn();
}

function updateSavedBtn() {
  const btn = $("btn-toggle-saved");
  if (!btn) return;
  const t = UI[lang];
  btn.textContent = showSavedOnly ? t.showing_list(savedSet.size) : t.reading_list(savedSet.size);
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
  const kws = (r.kw && r.kw.length) ? r.kw : (r.tp || []).filter(x => x !== "关注学者").map(x => TOPIC_EN[x] || x);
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

function renderHeader() {
  if (!PROFILE) return;
  const name = typeof PROFILE.name === "object" ? PROFILE.name[lang] : PROFILE.name;
  const title = typeof PROFILE.title === "object" ? PROFILE.title[lang] : PROFILE.title;
  const aff = typeof PROFILE.affiliation === "object" ? PROFILE.affiliation[lang] : PROFILE.affiliation;
  const ints = Array.isArray(PROFILE.interests) ? PROFILE.interests : (PROFILE.interests[lang] || []);

  document.documentElement.lang = lang === "zh" ? "zh-CN" : "en";
  document.title = "Pan Luo (罗攀)";
  $("radar-title").textContent = title;
  const byline = $("author-byline");
  if (byline) {
    const parts = [];
    if (aff) parts.push(esc(aff));
    if (PROFILE.email) parts.push(`<a href="mailto:${esc(PROFILE.email)}" style="color:var(--muted);border-bottom:1px dotted #b8c4cf">${esc(PROFILE.email)}</a>`);
    byline.innerHTML = parts.join(" &middot; ");
  }
  const collabEl = $("author-collab");
  if (collabEl) {
    const collabTxt = PROFILE.collab ? (typeof PROFILE.collab === "object" ? PROFILE.collab[lang] : PROFILE.collab) : "";
    if (collabTxt && PROFILE.email) {
      const linkText = lang === "zh" ? "邮件联系" : "get in touch";
      collabEl.innerHTML = lang === "zh"
        ? `如果对以上方向感兴趣，欢迎随时 <a href="mailto:${esc(PROFILE.email)}" style="color:var(--accent);border-bottom:1px dotted var(--accent)">${linkText}</a> 交流与合作！`
        : `Always happy to discuss ideas or collaborate on these topics &mdash; feel free to <a href="mailto:${esc(PROFILE.email)}" style="color:var(--accent);border-bottom:1px dotted var(--accent)">${linkText}</a>!`;
    } else {
      collabEl.textContent = collabTxt;
    }
    collabEl.style.fontStyle = "normal";
    collabEl.style.display = collabTxt ? "" : "none";
  }
  const mottoEl = $("author-motto");
  if (mottoEl) {
    const rawMotto = PROFILE.motto ? (typeof PROFILE.motto === "object" && !Array.isArray(PROFILE.motto) ? PROFILE.motto[lang] : PROFILE.motto) : "";
    const lines = Array.isArray(rawMotto) ? rawMotto : (rawMotto ? [rawMotto] : []);
    mottoEl.innerHTML = lines.map(l => `<span>${esc(l)}</span>`).join("");
    mottoEl.style.fontStyle = lang === "en" ? "italic" : "normal";
    mottoEl.style.display = lines.length ? "" : "none";
  }
  $("interests-list").innerHTML = ints.map(x => `<li>${esc(x)}</li>`).join("");
}

function populateFilters() {
  const rows = DATA.rows;
  const prevTopic = $("f-topic").value;
  const prevPrio  = $("f-priority").value;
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

    const jsel = $("f-journal");
    if (jsel) {
      const prevJ = jsel.value;
      while (jsel.options.length > 1) jsel.remove(1);
      const jlist = [...JOURNALS].sort((a, b) => (a.tier - b.tier) || a.code.localeCompare(b.code));
      for (const j of jlist) jsel.add(new Option(`${j.code} · ${j.name}`, j.code));
      if (prevJ) jsel.value = prevJ;
    }
  }
  if (prevTopic) $("f-topic").value = "";
  if (prevPrio) $("f-priority").value = "";
}

function applyLang() {
  const t = UI[lang];
  $("lang-btn").textContent = t.lang_btn;
  $("lbl-interests").textContent = t.lbl_interests;
  $("lbl-total").textContent = t.lbl_total;
  $("lbl-sel").textContent = t.lbl_sel;
  $("lbl-core").textContent = t.lbl_core;
  $("lbl-gas").textContent = t.lbl_gas;
  $("tab-catalog").textContent = t.tab_catalog;
  if ($("tab-fx")) $("tab-fx").textContent = t.tab_fx;
  $("tab-codedata").textContent = t.tab_codedata;
  $("tab-daily").textContent = t.tab_daily;
  $("tab-scholars").textContent = lang === "zh" ? `${SCHOLARS.length || 31} 位学者` : `${SCHOLARS.length || 31} Scholars`;
  $("tab-journals").textContent = lang === "zh" ? `${JOURNALS.length || 39} 本期刊` : `${JOURNALS.length || 39} Journals`;
  if ($("tab-zh")) $("tab-zh").textContent = lang === "zh" ? "20 本中文期刊" : "20 Chinese Journals";
  $("cd-q").placeholder = t.cd_q_ph;
  $("cd-lang").options[0].text = t.cd_lang;
  $("cd-sort").options[0].text = t.cd_sort_new;
  $("cd-sort").options[1].text = t.cd_sort_stars;
  if (CODE_DATA) {
    const rows = CODE_DATA.rows || [];
    const repN = rows.filter(r => r.category === "Paper Replication").length;
    const pkgN = rows.filter(r => r.category === "Model Package").length;
    $("cd-tab-rep").textContent = t.cd_tab_rep(repN);
    $("cd-tab-pkg").textContent = t.cd_tab_pkg(pkgN);
  }
  $("q").placeholder = t.q_ph;
  $("f-scholar").options[0].text = t.f_scholar;
  $("f-scholar").options[1].text = t.f_scholar_any;
  $("f-scholar").options[2].text = t.f_scholar_ext;
  if ($("f-journal")) $("f-journal").options[0].text = t.f_journal;
  if ($("j-th-code")) {
    $("j-th-code").textContent = t.j_th_code;
    $("j-th-name").textContent = t.j_th_name;
    $("j-th-tier").textContent = t.j_th_tier;
    $("j-th-issn").textContent = t.j_th_issn;
    $("j-th-ret").textContent = t.j_th_ret;
    $("j-th-sel").textContent = t.j_th_sel;
    $("j-th-act").textContent = t.j_th_act;
  }
  $("f-topic").options[0].text = t.f_topic;
  $("f-year").options[0].text = t.f_year;
  $("f-priority").options[0].text = t.f_priority;
  $("f-sort").options[0].text = t.sort_new;
  $("f-sort").options[1].text = t.sort_old;
  $("f-sort").options[2].text = t.sort_priority;
  $("f-sort").options[3].text = t.sort_cited;
  $("lbl-rec").textContent = t.lbl_rec;
  $("btn-copy-dois").textContent = t.copy_dois;
  $("btn-export-ris").textContent = t.export_ris;
  $("prev").textContent = t.prev;
  $("next").textContent = t.next;
  renderHeader();
  updateSavedBtn();
  if (DATA) {
    $("footer-updated").textContent = t.updated(DATA.updated_at);
    const mail = (PROFILE && PROFILE.email) ? PROFILE.email : "pluoszu@gmail.com";
    if ($("footer-disclaimer")) {
      $("footer-disclaimer").innerHTML = lang === "zh"
        ? `免责声明：本站所有文献信息、数据与代码链接均整理自公开渠道，仅供学术研究与交流参考；如有侵权，请联系 <a href="mailto:${esc(mail)}" style="color:var(--accent)">${esc(mail)}</a> 及时删除。`
        : `Disclaimer: All literature metadata, data, and code links on this site are compiled from publicly available sources for academic reference only. If any content infringes upon your rights, please contact <a href="mailto:${esc(mail)}" style="color:var(--accent)">${esc(mail)}</a> for prompt removal.`;
    }
    if ($("footer-credit")) {
      $("footer-credit").textContent = lang === "zh"
        ? "罗攀 · 本站搭建得益于 Gemini 4 Neon 的协助"
        : "Pan Luo · Built with the assistance of Gemini 4 Neon";
    }
    populateFilters();
    renderScholars();
    renderJournals();
    renderZh();
    renderFx();
    renderCodeData();
    renderDaily();
    renderVisitors();
    renderList();
  }
}

function renderList() {
  const t = UI[lang];
  const q = $("q").value.trim().toLowerCase();
  const scholar = WATCHLIST_MODE ? $("f-scholar").value : "";
  const journal = WATCHLIST_MODE && $("f-journal") ? $("f-journal").value : "";
  const topic = $("f-topic").value;
  const year = $("f-year").value;
  const prio = $("f-priority").value;
  const rec = $("f-rec").checked;
  const sort = $("f-sort").value;

  filtered = DATA.rows.filter(r => {
    const topicsLbl = (r.tp || []).filter(x => x !== "关注学者").map(mapTopic);
    const prioLbl   = mapPrio(r.p);
    const scholarMatch =
      !scholar ||
      (scholar === "__ANY__" ? (r.fs && r.fs.length > 0) :
       scholar === "__EXT__" ? (r.sc !== "期刊题录") :
       (r.fs && r.fs.includes(scholar)));
    return (
      (!showSavedOnly || savedSet.has(rowKey(r))) &&
      scholarMatch &&
      (!journal || r.jc === journal) &&
      (!topic || topicsLbl.includes(topic)) &&
      (!year || r.y === year) &&
      (!prio || prioLbl === prio) &&
      (!rec || r.rec) &&
      (!q || [r.t, r.a, r.doi, r.ab, topicsLbl.join(" "), (r.kw || []).join(" ")].join(" ").toLowerCase().includes(q))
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
  if (FULL_ARCHIVE_LOADED) {
    $("match-count").textContent = t.matched(filtered.length);
  } else {
    const totalAll = (DATA.stats && DATA.stats.selected) || filtered.length;
    const msg = lang === "zh"
      ? `最新 ${filtered.length} 篇（全库 ${totalAll.toLocaleString()} 篇）`
      : `Showing latest ${filtered.length} of ${totalAll.toLocaleString()} papers`;
    const btnLbl = FULL_ARCHIVE_PROMISE
      ? (lang === "zh" ? "正在加载全库…" : "Loading full archive…")
      : (lang === "zh" ? "加载全部历史文献" : "Load full archive");
    $("match-count").innerHTML = `${esc(msg)} <button type="button" class="act-btn" id="btn-load-full" style="margin-left:6px;color:var(--accent);border-color:var(--accent)">${esc(btnLbl)}</button>`;
    $("btn-load-full")?.addEventListener("click", () => { loadFullArchive(); renderList(); });
  }
  $("page-info").textContent = `${page + 1} / ${totalPages}`;
  $("prev").disabled = page === 0;
  $("next").disabled = (page + 1) * PAGE_SIZE >= filtered.length;

  const slice = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  $("lit-list").innerHTML = slice.map(r => {
    const topicsEn = (r.tp || []).filter(x => x !== "关注学者").map(x => TOPIC_EN[x] || x);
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
        ${r.c != null ? ` · ${t.cited(r.c)}` : ""}
      </div>
      ${kwsShow.length ? `
      <div class="kw-row">
        ${kwsShow.map(k => `<button type="button" class="kw-chip" data-kw="${esc(k)}">${esc(fmtKw(k))}</button>`).join("")}
      </div>` : ""}
      ${r.ab ? `
      <details>
        <summary>${t.view_abs}</summary>
        <p class="lit-abs">${esc(cleanAbs(r.ab))}</p>
      </details>` : ""}
      <div class="lit-actions">
        <button class="act-btn${isSaved ? " saved" : ""}" type="button" data-save="${esc(key)}">${isSaved ? t.saved : t.add_list}</button>
        ${r.doi ? `<button class="act-btn" type="button" data-copydoi="${esc(r.doi)}">${t.copy_doi}</button>` : ""}
        <button class="act-btn" type="button" data-ris="${esc(key)}">${t.zotero_ris}</button>
        <a class="act-link" href="${esc(r.u)}" target="_blank" rel="noopener">${t.publisher}</a>
        ${r.oa ? `<a class="act-link oa" href="${esc(r.oa)}" target="_blank" rel="noopener">${t.free_pdf}</a>` : ""}
        <a class="act-link muted" href="https://scholar.google.com/scholar?q=${encodeURIComponent(r.t)}" target="_blank" rel="noopener">${t.gscholar}</a>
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
      <td><button class="small-btn" type="button" onclick="jumpScholar('${esc(s.name).replace(/'/g, "\\'")}')">${esc(UI[lang].filter_papers)}</button></td>
    </tr>
  `).join("");
}

window.jumpScholar = function (name) {
  $("f-scholar").value = name;
  if ($("f-journal")) $("f-journal").value = "";
  page = 0;
  if (!FULL_ARCHIVE_LOADED) loadFullArchive();
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === "catalog"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.id === "panel-catalog"));
  renderList();
  window.scrollTo(0, 0);
};

function renderJournals() {
  if (!WATCHLIST_MODE || !JOURNALS.length) return;
  const jCounts = DATA.stats.journal_counts || {};
  const liveSel = {};
  for (const r of DATA.rows) {
    if (r.jc) liveSel[r.jc] = (liveSel[r.jc] || 0) + 1;
  }
  const sorted = [...JOURNALS].sort((a, b) =>
    (a.tier - b.tier) || ((liveSel[b.code] || 0) - (liveSel[a.code] || 0))
  );
  $("journals-tbody").innerHTML = sorted.map(j => {
    const jc = jCounts[j.code] || {};
    const ret = jc.retrieved != null ? jc.retrieved.toLocaleString() : "—";
    const sel = (liveSel[j.code] || 0).toLocaleString();
    const issn = j.print_issn || j.electronic_issn || "—";
    return `
    <tr>
      <td style="font-family:var(--font-mono);font-size:12.5px"><strong>${esc(j.code)}</strong></td>
      <td>${esc(j.name)}</td>
      <td style="font-size:12.5px;color:var(--muted)">Tier ${esc(j.tier)}</td>
      <td style="font-family:var(--font-mono);font-size:12.5px;color:var(--muted)">${esc(issn)}</td>
      <td style="text-align:right;font-family:var(--font-mono);font-size:12.5px">${ret}</td>
      <td style="text-align:right;font-family:var(--font-mono);font-size:12.5px"><strong>${sel}</strong></td>
      <td><button class="small-btn" type="button" onclick="jumpJournal('${esc(j.code).replace(/'/g, "\\'")}')">${esc(UI[lang].filter_papers)}</button></td>
    </tr>`;
  }).join("");
}

window.jumpJournal = function (code) {
  if ($("f-journal")) $("f-journal").value = code;
  $("f-scholar").value = "";
  page = 0;
  if (!FULL_ARCHIVE_LOADED) loadFullArchive();
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === "catalog"));
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.toggle("active", p.id === "panel-catalog"));
  renderList();
  window.scrollTo(0, 0);
};

function populateZhFilters() {
  if (!WATCHLIST_MODE || !ZH_DATA) return;
  const rows = ZH_DATA.rows || [];
  const fill = (id, vals, rev = false) => {
    const sel = $(id);
    if (!sel) return;
    while (sel.options.length > 1) sel.remove(1);
    const uniq = [...new Set(vals.filter(Boolean))].sort();
    if (rev) uniq.reverse();
    for (const v of uniq) sel.add(new Option(v, v));
  };
  fill("zh-journal", rows.map(r => r.j));
  fill("zh-topic", rows.flatMap(r => r.tp || []));
  fill("zh-year", rows.map(r => r.y), true);
}

function renderZh() {
  if (!WATCHLIST_MODE || !ZH_DATA || !$("zh-list")) return;
  const q = ($("zh-q").value || "").trim().toLowerCase();
  const j = $("zh-journal").value;
  const tp = $("zh-topic").value;
  const yr = $("zh-year").value;
  const sort = $("zh-sort").value;

  zhFiltered = (ZH_DATA.rows || []).filter(r =>
    (!j || r.j === j) &&
    (!tp || (r.tp || []).includes(tp)) &&
    (!yr || r.y === yr) &&
    (!q || [r.t, r.a, r.j, r.ab, (r.tp || []).join(" "), (r.kw || []).join(" ")].join(" ").toLowerCase().includes(q))
  );
  zhFiltered.sort((a, b) =>
    sort === "cited"
      ? (b.c || 0) - (a.c || 0) || (b.d || "").localeCompare(a.d || "")
      : (b.d || "").localeCompare(a.d || "")
  );

  const totalPages = Math.max(1, Math.ceil(zhFiltered.length / PAGE_SIZE));
  if (zhPage >= totalPages) zhPage = totalPages - 1;
  $("zh-count").textContent = lang === "zh"
    ? `共匹配 ${zhFiltered.length.toLocaleString()} 篇中文文献`
    : `${zhFiltered.length.toLocaleString()} matching Chinese papers`;
  $("zh-updated").textContent = ZH_DATA.updated_at ? `Mac mini 更新于 ${ZH_DATA.updated_at}` : "";
  $("zh-page-info").textContent = `${zhPage + 1} / ${totalPages}`;
  $("zh-prev").disabled = zhPage === 0;
  $("zh-next").disabled = (zhPage + 1) * PAGE_SIZE >= zhFiltered.length;

  const slice = zhFiltered.slice(zhPage * PAGE_SIZE, (zhPage + 1) * PAGE_SIZE);
  $("zh-list").innerHTML = slice.map((r, idx) => {
    const gidx = zhPage * PAGE_SIZE + idx;
    const zhKws = (r.kw || []).filter(k => /[\u4e00-\u9fff]/.test(k));
    const chips = zhKws.length ? zhKws.slice(0, 5) : (r.tp || []);
    return `
    <article class="lit-card">
      <a class="lit-title" href="${esc(r.u || `https://scholar.google.com/scholar?q=${encodeURIComponent(r.t)}`)}" target="_blank" rel="noopener">${esc(r.t)}</a>
      <div class="lit-meta">
        ${r.a ? `${esc(r.a)}<br>` : ""}
        <strong>《${esc(r.j)}》</strong> · ${esc(r.d || r.y)}
        ${r.c != null ? ` · 被引 ${r.c}` : ""}
        ${r.p ? ` · ${esc(r.p)}` : ""}
      </div>
      ${chips.length ? `<div class="kw-row">${chips.map(k => `<button type="button" class="kw-chip" data-zhkw="${esc(k)}">${esc(k)}</button>`).join("")}</div>` : ""}
      ${r.ab ? `<details><summary>查看摘要</summary><p class="lit-abs">${esc(cleanAbs(r.ab))}</p></details>` : ""}
      <div class="lit-actions">
        <button class="act-btn" type="button" data-zhris="${gidx}">导入 Zotero (.ris)</button>
        ${r.u ? `<a class="act-link" href="${esc(r.u)}" target="_blank" rel="noopener">官网原文 ↗</a>` : ""}
        ${r.oa ? `<a class="act-link oa" href="${esc(r.oa)}" target="_blank" rel="noopener">免费 PDF ↗</a>` : ""}
        <a class="act-link muted" href="https://kns.cnki.net/kns8s/defaultresult/index?kw=${encodeURIComponent(r.t)}" target="_blank" rel="noopener">知网检索 ↗</a>
        <a class="act-link muted" href="https://scholar.google.com/scholar?q=${encodeURIComponent(r.t)}" target="_blank" rel="noopener">谷歌学术 ↗</a>
      </div>
    </article>`;
  }).join("");
}

for (const id of ["zh-q", "zh-journal", "zh-topic", "zh-year", "zh-sort"]) {
  $(id)?.addEventListener(id === "zh-q" ? "input" : "change", () => { zhPage = 0; renderZh(); });
}
$("zh-prev")?.addEventListener("click", () => { if (zhPage > 0) { zhPage--; renderZh(); window.scrollTo(0, 0); } });
$("zh-next")?.addEventListener("click", () => { if ((zhPage + 1) * PAGE_SIZE < zhFiltered.length) { zhPage++; renderZh(); window.scrollTo(0, 0); } });
$("zh-export-ris")?.addEventListener("click", () => {
  downloadRis(zhFiltered.slice(0, 500), `zh_literature_${new Date().toISOString().slice(0, 10)}.ris`);
});
$("zh-list")?.addEventListener("click", e => {
  const kw = e.target.closest("button[data-zhkw]");
  if (kw) { $("zh-q").value = kw.dataset.zhkw; zhPage = 0; renderZh(); return; }
  const rb = e.target.closest("button[data-zhris]");
  if (rb) {
    const item = zhFiltered[Number(rb.dataset.zhris)];
    if (item) downloadRis([item], `zh_paper_${Number(rb.dataset.zhris)}.ris`);
  }
});

const FX_TOPIC_ZH = {
  "FX Comovement & Dollar Factor": "汇率共动与美元因子",
  "Reference Currencies & Dominant Currency": "参考货币锚与主导货币",
  "GFC, Dollar Credit & Monetary Shocks": "全球金融周期与美元信贷/货币冲击",
  "Trade, GVC & Policy Uncertainty": "贸易一体化、价值链与贸易政策不确定性",
  "Geopolitical Risk, FXI & Spillovers": "地缘风险、外汇干预与溢出/稳健相关"
};
const mapFxTopic = tp => (lang === "zh" ? (FX_TOPIC_ZH[tp] || tp) : tp);

function populateFxFilters() {
  if (!FX_DATA) return;
  const rows = FX_DATA.rows || [];
  const fill = (id, vals, rev = false) => {
    const sel = $(id);
    if (!sel) return;
    while (sel.options.length > 1) sel.remove(1);
    const uniq = [...new Set(vals.filter(Boolean))].sort();
    if (rev) uniq.reverse();
    for (const v of uniq) sel.add(new Option(v, v));
  };
  fill("fx-topic", rows.flatMap(r => r.tp || []).map(mapFxTopic));
  fill("fx-journal", rows.map(r => r.j));
  fill("fx-year", rows.map(r => r.y), true);
}

function renderFx() {
  if (!$("fx-list")) return;
  const t = UI[lang];
  if ($("fx-intro")) {
    $("fx-intro").textContent = lang === "zh"
      ? "专题文献库（2000–至今）：聚焦非美元汇率共动、参考货币锚与主导货币、全球金融周期与美元融资、贸易价值链与政策/地缘冲击（覆盖 EER、JIE、JME、IMFER、AER、QJE、JPE、REStud 及 39 本核心刊）。"
      : "Special Topic Column (2000–present): Exchange Rate Comovement Beyond the Dollar, Reference Currencies, Global Financial Cycle, Trade Linkages & Policy Shocks across EER, JIE, JME, IMFER, AER, QJE, JPE, REStud & 39 core journals.";
  }
  if ($("fx-q")) $("fx-q").placeholder = lang === "zh" ? "搜索汇率共动、美元因子、参考货币、GFC、DOI..." : "Search exchange rate, dollar factor, reference currency, GFC...";
  if ($("fx-topic")) $("fx-topic").options[0].text = lang === "zh" ? "全部 5 大主题" : "All Themes";
  if ($("fx-journal")) $("fx-journal").options[0].text = lang === "zh" ? "全部期刊" : "All Journals";
  if ($("fx-year")) $("fx-year").options[0].text = lang === "zh" ? "全部年份 (2000+)" : "All Years (2000+)";
  if ($("fx-sort")) {
    $("fx-sort").options[0].text = t.sort_new;
    $("fx-sort").options[1].text = t.sort_cited;
    $("fx-sort").options[2].text = lang === "zh" ? "核心文献优先" : "Core Papers First";
  }
  if ($("fx-copy-dois")) $("fx-copy-dois").textContent = t.copy_dois;
  if ($("fx-export-ris")) $("fx-export-ris").textContent = t.export_ris;
  if ($("fx-prev")) $("fx-prev").textContent = t.prev;
  if ($("fx-next")) $("fx-next").textContent = t.next;

  if (!FX_DATA) return;
  const q = ($("fx-q").value || "").trim().toLowerCase();
  const tp = $("fx-topic").value;
  const j = $("fx-journal").value;
  const yr = $("fx-year").value;
  const sort = $("fx-sort").value;

  fxFiltered = (FX_DATA.rows || []).filter(r => {
    const tps = (r.tp || []).map(mapFxTopic);
    return (
      (!tp || tps.includes(tp)) &&
      (!j || r.j === j) &&
      (!yr || r.y === yr) &&
      (!q || [r.t, r.a, r.j, r.doi, r.ab, tps.join(" "), (r.kw || []).join(" ")].join(" ").toLowerCase().includes(q))
    );
  });

  fxFiltered.sort((a, b) => {
    if (sort === "cited") return (b.c || 0) - (a.c || 0) || (b.d || "").localeCompare(a.d || "");
    if (sort === "core") return (a.p || "").localeCompare(b.p || "") || (b.d || "").localeCompare(a.d || "");
    return (b.d || "").localeCompare(a.d || "");
  });

  const totalPages = Math.max(1, Math.ceil(fxFiltered.length / PAGE_SIZE));
  if (fxPage >= totalPages) fxPage = totalPages - 1;
  $("fx-count").textContent = t.matched(fxFiltered.length);
  $("fx-page-info").textContent = `${fxPage + 1} / ${totalPages}`;
  $("fx-prev").disabled = fxPage === 0;
  $("fx-next").disabled = (fxPage + 1) * PAGE_SIZE >= fxFiltered.length;

  const slice = fxFiltered.slice(fxPage * PAGE_SIZE, (fxPage + 1) * PAGE_SIZE);
  $("fx-list").innerHTML = slice.map((r, idx) => {
    const gidx = fxPage * PAGE_SIZE + idx;
    const chips = (r.tp || []).map(mapFxTopic);
    return `
    <article class="lit-card">
      <span class="Z3988" title="${esc(buildCoins(r))}"></span>
      <a class="lit-title" href="${esc(r.u)}" target="_blank" rel="noopener">${esc(fmtTitle(r.t))}</a>
      <div class="lit-meta">
        ${esc(r.a)}<br>
        <strong>${esc(r.j)}</strong> · ${esc(r.d || r.y)}
        ${r.c != null ? ` · ${t.cited(r.c)}` : ""}
      </div>
      ${chips.length ? `<div class="kw-row">${chips.map(k => `<button type="button" class="kw-chip" data-fxkw="${esc(k)}">${esc(k)}</button>`).join("")}</div>` : ""}
      ${r.ab ? `<details><summary>${t.view_abs}</summary><p class="lit-abs">${esc(cleanAbs(r.ab))}</p></details>` : ""}
      <div class="lit-actions">
        ${r.doi ? `<button class="act-btn" type="button" data-fxdoi="${esc(r.doi)}">${t.copy_doi}</button>` : ""}
        <button class="act-btn" type="button" data-fxris="${gidx}">${t.zotero_ris}</button>
        <a class="act-link" href="${esc(r.u)}" target="_blank" rel="noopener">${t.publisher}</a>
        ${r.oa ? `<a class="act-link oa" href="${esc(r.oa)}" target="_blank" rel="noopener">${t.free_pdf}</a>` : ""}
        <a class="act-link muted" href="https://scholar.google.com/scholar?q=${encodeURIComponent(r.t)}" target="_blank" rel="noopener">${t.gscholar}</a>
      </div>
    </article>`;
  }).join("");
}

for (const id of ["fx-q", "fx-topic", "fx-journal", "fx-year", "fx-sort"]) {
  $(id)?.addEventListener(id === "fx-q" ? "input" : "change", () => { fxPage = 0; renderFx(); });
}
$("fx-prev")?.addEventListener("click", () => { if (fxPage > 0) { fxPage--; renderFx(); window.scrollTo(0, 0); } });
$("fx-next")?.addEventListener("click", () => { if ((fxPage + 1) * PAGE_SIZE < fxFiltered.length) { fxPage++; renderFx(); window.scrollTo(0, 0); } });
$("fx-copy-dois")?.addEventListener("click", () => {
  const dois = fxFiltered.slice(0, 100).map(r => r.doi).filter(Boolean).join("\n");
  if (!dois) return;
  navigator.clipboard?.writeText(dois).then(() => {
    const btn = $("fx-copy-dois");
    btn.textContent = UI[lang].copied_dois(dois.split("\n").length);
    setTimeout(() => { btn.textContent = UI[lang].copy_dois; }, 1800);
  });
});
$("fx-export-ris")?.addEventListener("click", () => {
  downloadRis(fxFiltered.slice(0, 500), `fx_comovement_${new Date().toISOString().slice(0, 10)}.ris`);
});
$("fx-list")?.addEventListener("click", e => {
  const kw = e.target.closest("button[data-fxkw]");
  if (kw) { $("fx-topic").value = kw.dataset.fxkw; fxPage = 0; renderFx(); return; }
  const db = e.target.closest("button[data-fxdoi]");
  if (db) {
    navigator.clipboard?.writeText(db.dataset.fxdoi).then(() => {
      db.textContent = UI[lang].copied;
      setTimeout(() => { db.textContent = UI[lang].copy_doi; }, 1200);
    });
    return;
  }
  const rb = e.target.closest("button[data-fxris]");
  if (rb) {
    const item = fxFiltered[Number(rb.dataset.fxris)];
    if (item) downloadRis([item], `fx_paper_${Number(rb.dataset.fxris)}.ris`);
  }
});

function regionName(code) {
  if (!code || code === "XX") return lang === "zh" ? "未知地区" : "Other / Unknown";
  try {
    return new Intl.DisplayNames([lang === "zh" ? "zh-CN" : "en"], { type: "region" }).of(code) || code;
  } catch {
    return code;
  }
}

function renderVisitors() {
  if (!VISITOR_DATA) return;
  const t = UI[lang];
  $("visitor-section").style.display = "";
  $("v-eyebrow").textContent = t.v_eyebrow;
  $("v-heading").textContent = t.v_heading;
  $("v-all").textContent = t.v_all;
  $("v-30d").textContent = t.v_30d;
  $("v-lbl-visitors").textContent = t.v_visitors;
  $("v-lbl-visits").textContent = t.v_visits;
  $("v-lbl-countries").textContent = t.v_countries;
  $("v-th-region").textContent = t.v_th_region;
  $("v-th-visitors").textContent = t.v_th_visitors;
  $("v-th-visits").textContent = t.v_th_visits;
  $("v-since").textContent = VISITOR_DATA.since ? t.v_since(VISITOR_DATA.since) : "";

  const bucket = VISITOR_DATA[visitorRange] || { visitors: 0, visits: 0, country_count: 0, countries: [] };
  $("v-visitors").textContent = (bucket.visitors || 0).toLocaleString();
  $("v-visits").textContent = (bucket.visits || 0).toLocaleString();
  $("v-countries").textContent = (bucket.country_count || 0).toLocaleString();

  const rows = bucket.countries || [];
  const limit = visitorExpanded ? rows.length : 6;
  $("v-tbody").innerHTML = rows.slice(0, limit).map(r => `
    <tr>
      <td><strong>${esc(regionName(r.code))}</strong></td>
      <td class="num">${(r.visitors || 0).toLocaleString()}</td>
      <td class="num">${(r.visits || 0).toLocaleString()}</td>
    </tr>
  `).join("");

  const moreBtn = $("v-more");
  if (rows.length > 6) {
    moreBtn.style.display = "";
    moreBtn.textContent = visitorExpanded ? t.v_less : t.v_more(rows.length - 6);
  } else {
    moreBtn.style.display = "none";
  }
}

document.querySelectorAll(".v-tab").forEach(btn => {
  btn.addEventListener("click", () => {
    visitorRange = btn.dataset.vrange;
    visitorExpanded = false;
    document.querySelectorAll(".v-tab").forEach(b => b.classList.toggle("active", b === btn));
    renderVisitors();
  });
});

$("v-more")?.addEventListener("click", () => {
  visitorExpanded = !visitorExpanded;
  renderVisitors();
});

function initVisitors() {
  const api = (PROFILE && PROFILE.visitor_api || "").replace(/\/+$/, "");
  if (!api) return;
  fetch(`${api}/hit`, { method: "POST" })
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (d && d.all_time) {
        VISITOR_DATA = d;
        renderVisitors();
      }
    })
    .catch(() => {});
}

function populateCodeFilters() {
  if (!CODE_DATA) return;
  const rows = CODE_DATA.rows || [];
  const sel = $("cd-lang");
  while (sel.options.length > 1) sel.remove(1);
  for (const v of [...new Set(rows.map(r => r.lang).filter(Boolean))].sort()) sel.add(new Option(v, v));
}

function renderCodeData() {
  if (!CODE_DATA) return;
  const t = UI[lang];
  const q = ($("cd-q").value || "").trim().toLowerCase();
  const lg = $("cd-lang").value;
  const sort = $("cd-sort").value;

  const list = (CODE_DATA.rows || []).filter(r =>
    r.category === codeCategory &&
    (!lg || r.lang === lg) &&
    (!q || [r.title, r.desc, r.author, r.lang, r.source, (r.topics || []).join(" ")].join(" ").toLowerCase().includes(q))
  );

  list.sort((a, b) => {
    if (sort === "stars") return (b.stars || 0) - (a.stars || 0) || (b.updated || "").localeCompare(a.updated || "");
    return (b.updated || "").localeCompare(a.updated || "") || (b.stars || 0) - (a.stars || 0);
  });

  $("cd-count").textContent = t.cd_matched(list.length);
  $("cd-updated").textContent = CODE_DATA.updated_at ? t.updated(CODE_DATA.updated_at) : "";
  $("cd-list").innerHTML = list.map(r => `
    <article class="lit-card">
      <a class="lit-title" href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.title)}</a>
      <div class="lit-meta">
        ${r.lang ? `<strong>${esc(r.lang)}</strong>` : ""}
        ${r.stars != null ? ` · ★ ${r.stars.toLocaleString()}` : ""}
        ${r.updated ? ` · ${esc(r.updated)}` : ""}
        ${r.source ? ` · ${esc(r.source)}` : ""}
      </div>
      ${r.desc ? `<p style="margin:7px 0 0;font-size:14px;color:#2f3e4b;line-height:1.6">${esc(r.desc)}</p>` : ""}
      ${(r.topics && r.topics.length) ? `
      <div class="kw-row">
        ${r.topics.map(tp => `<button type="button" class="kw-chip" onclick="document.getElementById('cd-q').value='${esc(tp).replace(/'/g, "\\'")}';renderCodeData()">${esc(tp)}</button>`).join("")}
      </div>` : ""}
      <div class="lit-actions">
        <a class="act-link" href="${esc(r.url)}" target="_blank" rel="noopener">${t.cd_open}</a>
        ${r.paper_url && r.paper_url !== r.url ? `<a class="act-link muted" href="${esc(r.paper_url)}" target="_blank" rel="noopener">${t.cd_paper}</a>` : ""}
      </div>
    </article>
  `).join("");
}

document.querySelectorAll("#cd-switch .v-tab").forEach(btn => {
  btn.addEventListener("click", () => {
    codeCategory = btn.dataset.cdcat;
    document.querySelectorAll("#cd-switch .v-tab").forEach(b => b.classList.toggle("active", b === btn));
    renderCodeData();
  });
});

for (const id of ["cd-q", "cd-lang", "cd-sort"]) {
  $(id)?.addEventListener(id === "cd-q" ? "input" : "change", () => renderCodeData());
}

function renderDaily() {
  const box = $("daily-container");
  const t = UI[lang];
  if (!DAILY_INDEX.length) {
    box.innerHTML = `<div class="paper"><p style="margin:0;color:var(--muted)">${esc(t.daily_empty)}</p></div>`;
    return;
  }
  box.innerHTML = DAILY_INDEX.map((d, dIdx) => {
    const scans = d.quick_scan || [];
    return `
    <section class="daily-entry">
      <div class="daily-head">
        <div class="daily-date-group">
          <span class="daily-date">${esc(d.date)}</span>
          <span class="daily-counts">
            <strong>${d.tier1_count}</strong> ${lang === "zh" ? "篇精读" : "Must-Read"}
            &middot;
            <strong>${d.tier2_count}</strong> ${lang === "zh" ? "篇速览" : "Quick Scan"}
          </span>
        </div>
        <div class="daily-tools">
          <a class="small-btn" href="./data/daily/${esc(d.date)}.ris" download style="text-decoration:none">${lang === "zh" ? "导出整期 RIS" : "Export RIS"}</a>
          <a class="small-btn" href="./data/daily/${esc(d.date)}.md" target="_blank" rel="noopener" style="text-decoration:none">Markdown ↗</a>
        </div>
      </div>
      ${(d.highlights || []).map((h, hIdx) => {
        const topics = (h.topics || []).filter(x => x !== "关注学者").map(mapTopic);
        return `
        <article class="daily-item">
          <a class="daily-item-title" href="${esc(h.url)}" target="_blank" rel="noopener">${esc(fmtTitle(h.title))}</a>
          <div class="daily-item-meta">
            ${esc(h.authors)} &middot; <strong>${esc(h.journal)}</strong>
          </div>
          ${topics.length ? `<div class="kw-row" style="margin-top:6px">${topics.map(tp => `<span class="kw-chip" style="cursor:default">${esc(tp)}</span>`).join("")}</div>` : ""}
          <div class="lit-actions" style="margin-top:8px">
            <button class="act-btn" type="button" data-dailyris="${dIdx}:${hIdx}">${t.zotero_ris}</button>
            <a class="act-link" href="${esc(h.url)}" target="_blank" rel="noopener">${t.publisher}</a>
            ${h.oa ? `<a class="act-link oa" href="${esc(h.oa)}" target="_blank" rel="noopener">${t.free_pdf}</a>` : ""}
          </div>
        </article>`;
      }).join("")}
      ${scans.length ? `
      <details class="daily-scan">
        <summary>${lang === "zh" ? `展开其余 ${scans.length} 篇速览` : `Show ${scans.length} Quick Scan papers`}</summary>
        <ul class="daily-scan-list">
          ${scans.map(s => `
            <li>
              <span class="daily-scan-j">${esc(s.jc || s.journal || "")}</span>
              <div>
                <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(fmtTitle(s.title))}</a>
                ${(s.topics && s.topics.length) ? `<span style="margin-left:8px;font-size:12px;color:var(--muted)">${esc(s.topics.filter(x => x !== "关注学者").map(mapTopic).join(" · "))}</span>` : ""}
              </div>
            </li>
          `).join("")}
        </ul>
      </details>` : ""}
    </section>`;
  }).join("");
}

$("daily-container")?.addEventListener("click", e => {
  const rb = e.target.closest("button[data-dailyris]");
  if (!rb) return;
  const [di, hi] = rb.dataset.dailyris.split(":").map(Number);
  const d = DAILY_INDEX[di];
  const h = d && d.highlights && d.highlights[hi];
  if (!h) return;
  const fakeRow = {
    t: h.title, a: h.authors, j: h.journal, y: (d.date || "").slice(0, 4),
    doi: h.doi || (h.url || "").replace(/^https?:\/\/doi\.org\//i, ""),
    u: h.url, oa: h.oa || "", ab: "", tp: h.topics || [], kw: []
  };
  downloadRis([fakeRow], `daily_${d.date}_${hi + 1}.ris`);
});

$("lang-btn").addEventListener("click", () => {
  lang = lang === "en" ? "zh" : "en";
  localStorage.setItem("pluo_lang", lang);
  applyLang();
  initVisitors();
});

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
      doiBtn.textContent = UI[lang].copied;
      setTimeout(() => { doiBtn.textContent = UI[lang].copy_doi; }, 1200);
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
    btn.textContent = UI[lang].copied_dois(dois.split("\n").length);
    setTimeout(() => { btn.textContent = UI[lang].copy_dois; }, 1800);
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
    const tab = btn.dataset.tab;
    $(`panel-${tab}`).classList.add("active");
    ensureTabData(tab);
  });
});

for (const id of ["q", "f-scholar", "f-journal", "f-topic", "f-year", "f-priority", "f-sort", "f-rec"]) {
  $(id).addEventListener(id === "q" ? "input" : "change", () => {
    page = 0;
    if (!FULL_ARCHIVE_LOADED) loadFullArchive();
    renderList();
  });
}
$("prev").addEventListener("click", () => { if (page > 0) { page--; renderList(); window.scrollTo(0, 0); } });
$("next").addEventListener("click", () => {
  if (!FULL_ARCHIVE_LOADED) loadFullArchive();
  if ((page + 1) * PAGE_SIZE < filtered.length) { page++; renderList(); window.scrollTo(0, 0); }
});

let FULL_ARCHIVE_PROMISE = null;
function loadFullArchive() {
  if (FULL_ARCHIVE_LOADED || FULL_ARCHIVE_PROMISE) return FULL_ARCHIVE_PROMISE;
  FULL_ARCHIVE_PROMISE = fetch("./data/radar.json")
    .then(r => r.ok ? r.json() : null)
    .then(full => {
      if (!full || !Array.isArray(full.rows)) return;
      const prevTopic = $("f-topic").value;
      const prevYear = $("f-year").value;
      const prevPrio = $("f-priority").value;
      const prevSch = $("f-scholar") ? $("f-scholar").value : "";
      const prevJ = $("f-journal") ? $("f-journal").value : "";
      DATA = full;
      FULL_ARCHIVE_LOADED = true;
      populateFilters();
      if (prevTopic) $("f-topic").value = prevTopic;
      if (prevYear) $("f-year").value = prevYear;
      if (prevPrio) $("f-priority").value = prevPrio;
      if (prevSch && $("f-scholar")) $("f-scholar").value = prevSch;
      if (prevJ && $("f-journal")) $("f-journal").value = prevJ;
      renderJournals();
      renderList();
    })
    .catch(() => { FULL_ARCHIVE_PROMISE = null; });
  return FULL_ARCHIVE_PROMISE;
}

const TAB_LOADED = {};
function ensureTabData(tab) {
  if (TAB_LOADED[tab]) return;
  TAB_LOADED[tab] = true;
  if (tab === "fx") {
    fetch("./data/fx_comovement.json", { cache: "no-cache" }).then(r => r.json()).then(d => { FX_DATA = d || { updated_at: "", rows: [] }; populateFxFilters(); renderFx(); }).catch(() => {});
  } else if (tab === "daily") {
    fetch("./data/daily/index.json", { cache: "no-cache" }).then(r => r.json()).then(d => { DAILY_INDEX = d || []; renderDaily(); }).catch(() => {});
  } else if (tab === "codedata") {
    fetch("./data/code_data.json", { cache: "no-cache" }).then(r => r.json()).then(d => { CODE_DATA = d || { updated_at: "", rows: [] }; populateCodeFilters(); applyLang(); }).catch(() => {});
  } else if (tab === "scholars" && WATCHLIST_MODE) {
    fetch("./config/scholars.json", { cache: "no-cache" }).then(r => r.json()).then(d => { SCHOLARS = (d && d.scholars) || []; renderScholars(); }).catch(() => {});
  } else if (tab === "journals" && WATCHLIST_MODE) {
    fetch("./config/journals.json", { cache: "no-cache" }).then(r => r.json()).then(d => { JOURNALS = (d && d.journals) || []; populateFilters(); renderJournals(); }).catch(() => {});
  } else if (tab === "zh" && WATCHLIST_MODE) {
    fetch("./data/zh_radar.json", { cache: "no-cache" }).then(r => r.json()).then(d => { ZH_DATA = d || { updated_at: "", rows: [] }; populateZhFilters(); renderZh(); }).catch(() => {});
  }
}

function hydrateBoot(profileData, radarData, fromCache) {
  PROFILE = profileData;
  if (!FULL_ARCHIVE_LOADED) {
    DATA = radarData;
    FULL_ARCHIVE_LOADED = !radarData.is_recent_slice;
  }
  if (WATCHLIST_MODE) {
    $("f-scholar").style.display = "";
    if ($("f-journal")) $("f-journal").style.display = "";
    $("tab-scholars").style.display = "";
    $("tab-journals").style.display = "";
    if ($("tab-zh")) $("tab-zh").style.display = "";
  }
  const st = DATA.stats || {};
  $("st-total").textContent = (st.retrieved_unique || 0).toLocaleString();
  $("st-sel").textContent = (st.selected || DATA.rows.length).toLocaleString();
  $("st-core").textContent = (st.core_count != null ? st.core_count : DATA.rows.filter(r => (r.p || "").startsWith("A")).length).toLocaleString();
  $("st-gas").textContent = (st.gas_count != null ? st.gas_count : DATA.rows.filter(r => (r.tp || []).some(t => t.startsWith("GAS /") || t.startsWith("ISD"))).length).toLocaleString();
  applyLang();
  if (!fromCache) initVisitors();
}

// Instant Stale-While-Revalidate paint from localStorage (< 50ms on repeat visits)
try {
  const cProf = JSON.parse(localStorage.getItem("pluo_cache_profile_v1") || "null");
  const cRec  = JSON.parse(localStorage.getItem("pluo_cache_recent_v1") || "null");
  if (cProf && cRec && Array.isArray(cRec.rows)) hydrateBoot(cProf, cRec, true);
} catch {}

// Fresh network boot: ONLY 2 tiny files (~20 KB gzipped total)
Promise.all([
  fetch("./data/profile.json?v=11", { cache: "no-cache" }).then(r => r.json()),
  fetch("./data/radar_recent.json", { cache: "no-cache" }).then(r => r.ok ? r.json() : fetch("./data/radar.json").then(x => x.json()))
]).then(([profileData, radarData]) => {
  try {
    localStorage.setItem("pluo_cache_profile_v1", JSON.stringify(profileData));
    localStorage.setItem("pluo_cache_recent_v1", JSON.stringify(radarData));
  } catch {}
  hydrateBoot(profileData, radarData, false);
});
