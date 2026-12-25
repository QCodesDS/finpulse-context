/* ============================================================================
   FinPulse Context — Investor App, Grounded Copilot & Engineering Inspector
   Consumes contract-validated `./data/finpulse_payload.json`
   ============================================================================ */

const GRADE_VI = {
  STRONG: "Khỏe mạnh",
  SOLID: "Ổn định",
  WATCH: "Cần theo dõi",
  WEAK: "Thận trọng",
};

const GRADE_EN = {
  STRONG: "Strong",
  SOLID: "Solid",
  WATCH: "Watch",
  WEAK: "Cautious",
};

const METRIC_VI = {
  revenue: "Doanh thu",
  net_income: "Lợi nhuận ròng",
  total_assets: "Tổng tài sản",
  stockholders_equity: "Vốn chủ sở hữu",
  operating_cash_flow: "Dòng tiền HĐKD",
};

const METRIC_EN = {
  revenue: "Revenue",
  net_income: "Net Income",
  total_assets: "Total Assets",
  stockholders_equity: "Stockholders' Equity",
  operating_cash_flow: "Operating Cash Flow",
};

const SEV_VI = {
  MATERIAL: "Đáng kể",
  MODERATE: "Trung bình",
  MINOR: "Nhỏ",
};

const I18N = {
  vi: {
    brandName: "FinPulse",
    brandTag: "Tài Chính VN30 & Mỹ",
    tabInvestor: "Giao diện Nhà đầu tư",
    tabDq: "Accounting Contracts & Lakehouse",
    tabMcp: "MCP Server & AI Guardrail",
    closeTech: "Đóng góc kỹ sư",
    pinnedLabel: "Đang theo dõi",
    pinBtn: "Theo dõi",
    pinnedBtn: "Đang theo dõi",
    compareBtn: "So sánh",
    shareBtn: "Chia sẻ",
    briefTitle: "Tóm tắt tài chính đã kiểm chứng",
    strengthsLabel: "Điểm sáng",
    risksLabel: "Cần lưu ý",
    kpiRevenue: "Doanh thu năm",
    kpiNetIncome: "Lợi nhuận sau thuế",
    kpiRoe: "Hiệu quả vốn (ROE)",
    kpiFcfAudit: "Dòng tiền & Kiểm toán",
    chartSub: "Số liệu chính thức sau điều chỉnh hồi tố · Đã kiểm toán đẳng thức kế toán",
    periodAnnual: "Năm",
    periodQuarterly: "Quý",
    metricRevNi: "DT & LN",
    metricMargins: "Biên %",
    metricFcf: "FCF",
    copilotTitle: "Trợ lý hỏi đáp số liệu",
    copilotSub: "Tra cứu trực tiếp kho dữ liệu đã kiểm toán — kèm mã tờ khai gốc, 0% bịa số",
    byokBtn: "Gemini Key",
    byokSave: "Bật AI nâng cao",
    byokClear: "Xóa key",
    byokHint: "Không có key vẫn dùng bình thường 100% miễn phí bằng bộ truy vấn trực tiếp Gold Marts.",
    qChip1: "So sánh FPT và MSFT",
    qChip2: "VN30 ROE > 15%",
    qChip3: "Điều chỉnh hồi tố lớn",
    qChip4: "Đánh giá NVDA",
    askBtn: "Hỏi",
    copilotPlaceholder: "Hỏi ví dụ: So sánh VCB và JPM, hoặc kiểm toán AAPL...",
    compareTitle: "So sánh 2 doanh nghiệp ngang hàng (VN30 & Mỹ)",
    compareSub: "Tự động quy đổi quy mô về chung đơn vị tỷ USD theo tỷ giá thực tế và đặt ngang hàng các tỷ số sinh lời",
    restatementTitle: "Radar Điều chỉnh hồi tố sau công bố (Restatements)",
    sevAll: "Tất cả",
    sevMat: "Đáng kể (≥5%)",
    sevMod: "Trung bình",
    restScopeAll: "Đang xem: 20 mã",
    restScopeOne: "Chỉ xem mã đang chọn",
    thTicker: "Mã",
    thPeriod: "Kỳ báo cáo",
    thMetric: "Chỉ tiêu",
    thReported: "Lần đầu công bố",
    thRestated: "Sau điều chỉnh",
    thDelta: "Chênh lệch",
    thFiledDiff: "Mức độ",
    screenerTitle: "Bảng xếp hạng 20 doanh nghiệp VN30 & Mỹ",
    searchPlaceholder: "Tìm mã hoặc tên (vd: FPT, NVDA, VCB)...",
    sortScore: "Sức khỏe cao nhất",
    sortRoe: "ROE cao nhất",
    sortGrowth: "Tăng trưởng DT cao nhất",
    sortRev: "Quy mô doanh thu (USD)",
    mktAll: "Tất cả (20)",
    mktVn: "Việt Nam · VN30 (10)",
    mktUs: "Mỹ · US GAAP (10)",
    thCompany: "Doanh nghiệp",
    thMarket: "Thị trường",
    thRevUsd: "Doanh thu (USD)",
    thGrowth: "Tăng trưởng",
    thRoe: "ROE",
    thRestCount: "Hồi tố",
    thHealth: "Sức khỏe",
    installAppBtn: "Cài lên màn hình chính",
    footerTechBtn: "Góc Kỹ sư / Tuyển dụng",
    footerCredit:
      "FinPulse · Nguồn chính thức US SEC EDGAR (XBRL) & VN30 (Vietcap) · Kiểm toán đẳng thức kế toán tự động · Chỉ phục vụ tham khảo dữ liệu",
  },
  en: {
    brandName: "FinPulse",
    brandTag: "US & VN30 Financials",
    tabInvestor: "Investor View",
    tabDq: "Accounting Contracts & Lakehouse",
    tabMcp: "MCP Server & AI Guardrail",
    closeTech: "Exit Engineering View",
    pinnedLabel: "Watchlist",
    pinBtn: "Watch",
    pinnedBtn: "Watching",
    compareBtn: "Compare",
    shareBtn: "Share",
    briefTitle: "Audited Financial Brief",
    strengthsLabel: "Strengths",
    risksLabel: "Watchpoints",
    kpiRevenue: "Annual Revenue",
    kpiNetIncome: "Net Income",
    kpiRoe: "Return on Equity (ROE)",
    kpiFcfAudit: "Cash Flow & Audit",
    chartSub: "Authoritative as-restated figures · Validated by accounting equation contracts",
    periodAnnual: "Annual",
    periodQuarterly: "Quarterly",
    metricRevNi: "Rev & NI",
    metricMargins: "Margins %",
    metricFcf: "FCF",
    copilotTitle: "Grounded Financial Copilot",
    copilotSub: "Queries audited Gold Marts directly with filing citations — 0% hallucination",
    byokBtn: "Gemini Key",
    byokSave: "Enable Gemini",
    byokClear: "Clear Key",
    byokHint: "Works 100% free without a key using deterministic Gold Mart queries.",
    qChip1: "Compare FPT and MSFT",
    qChip2: "VN30 ROE > 15%",
    qChip3: "Material Restatements",
    qChip4: "Analyze NVDA",
    askBtn: "Ask",
    copilotPlaceholder: "Ask e.g. Compare VCB and JPM, or audit AAPL restatements...",
    compareTitle: "Cross-Market Peer Comparison (US & VN30)",
    compareSub: "Normalizes scale into USD Billions at live FX alongside comparable margins, ROE & health scores",
    restatementTitle: "Bitemporal Restatement Radar (As-Reported vs As-Restated)",
    sevAll: "All",
    sevMat: "Material (≥5%)",
    sevMod: "Moderate",
    restScopeAll: "Showing: All 20",
    restScopeOne: "Selected ticker only",
    thTicker: "Ticker",
    thPeriod: "Period",
    thMetric: "Metric",
    thReported: "As-Reported",
    thRestated: "As-Restated",
    thDelta: "Delta %",
    thFiledDiff: "Severity",
    screenerTitle: "All 20 US & VN30 Companies Screener",
    searchPlaceholder: "Search ticker or company (e.g. FPT, NVDA, VCB)...",
    sortScore: "Highest Health Score",
    sortRoe: "Highest ROE",
    sortGrowth: "Highest Revenue Growth",
    sortRev: "Largest Revenue (USD)",
    mktAll: "All (20)",
    mktVn: "Vietnam · VN30 (10)",
    mktUs: "US · US GAAP (10)",
    thCompany: "Company",
    thMarket: "Market",
    thRevUsd: "Revenue (USD)",
    thGrowth: "YoY Growth",
    thRoe: "ROE",
    thRestCount: "Restated",
    thHealth: "Health",
    installAppBtn: "Install App",
    footerTechBtn: "Engineering / Recruiter View",
    footerCredit:
      "FinPulse · Official US SEC EDGAR (XBRL) & VN30 (Vietcap) · Automated Accounting Contracts · Informational use only",
  },
};

const STORAGE_KEYS = {
  ticker: "finpulse_selected_ticker",
  theme: "finpulse_theme",
  lang: "finpulse_lang",
  pinned: "finpulse_pinned_tickers",
};
const SESSION_GEMINI_KEY = "finpulse_byok_gemini_key";

const urlParams = new URLSearchParams(window.location.search);
const initialTechMode = urlParams.get("view") === "tech";
const initialTickerParam = (urlParams.get("ticker") || "").trim().toUpperCase();

function loadPinned() {
  try {
    const raw = JSON.parse(localStorage.getItem(STORAGE_KEYS.pinned) || "[]");
    return Array.isArray(raw) ? raw.filter((x) => typeof x === "string").slice(0, 6) : [];
  } catch {
    return [];
  }
}

const state = {
  payload: null,
  peerByTicker: {},
  lang: initialTechMode ? "en" : localStorage.getItem(STORAGE_KEYS.lang) || "vi",
  theme: localStorage.getItem(STORAGE_KEYS.theme) || "light",
  techMode: initialTechMode,
  activeTab: initialTechMode ? "dq" : "investor",
  selectedTicker: initialTickerParam || localStorage.getItem(STORAGE_KEYS.ticker) || "FPT",
  pinnedTickers: loadPinned(),
  compareLeft: "FPT",
  compareRight: "MSFT",
  chartPeriod: "ANNUAL",
  chartMetric: "rev_ni",
  chartInstance: null,
  restSeverity: "ALL",
  restOnlySelected: false,
  screenerMarket: "ALL",
  screenerSearch: "",
  screenerSort: "score",
  toastTimer: null,
  deferredInstallPrompt: null,
};

function t(key) {
  return I18N[state.lang][key] || key;
}

function companyName(p) {
  return state.lang === "vi" ? p.company_name_vi || p.company_name : p.company_name;
}

function sectorName(p) {
  return state.lang === "vi" ? p.sector_vi || p.sector : p.sector;
}

function gradeLabel(grade) {
  return state.lang === "vi" ? GRADE_VI[grade] || grade : GRADE_EN[grade] || grade;
}

function scoreColor(score) {
  if (score >= 80) return "#10b981";
  if (score >= 65) return "#0284c7";
  if (score >= 45) return "#f59e0b";
  return "#ef4444";
}

function scoreTint(score) {
  if (score >= 80) return "rgba(16, 185, 129, 0.065)";
  if (score >= 65) return "rgba(2, 132, 199, 0.065)";
  if (score >= 45) return "rgba(217, 119, 6, 0.075)";
  return "rgba(220, 38, 38, 0.075)";
}

function fmtPct(v, signed = false) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "—";
  const n = Number(v);
  const sign = signed && n > 0 ? "+" : "";
  return `${sign}${n.toFixed(1)}%`;
}

function fmtUsdM(v) {
  if (v === null || v === undefined) return "—";
  const n = Number(v);
  if (Math.abs(n) >= 1000) return `$${(n / 1000).toFixed(2)}B`;
  return `$${n.toFixed(0)}M`;
}

function fmtNativeMoney(peer, usdM, vndBn) {
  if (peer.market === "VN" && vndBn != null) {
    const n = Number(vndBn);
    if (Math.abs(n) >= 1000) {
      return state.lang === "vi"
        ? `${(n / 1000).toFixed(1)} nghìn tỷ`
        : `VND ${(n / 1000).toFixed(1)}T`;
    }
    return state.lang === "vi" ? `${n.toFixed(0)} tỷ` : `VND ${n.toFixed(0)}B`;
  }
  return fmtUsdM(usdM);
}

function fmtRawAmount(val, currency) {
  if (val === null || val === undefined) return "—";
  const n = Number(val);
  if (currency === "VND") {
    return `${(n / 1e12).toFixed(2)}T VND`;
  }
  return `$${(n / 1e9).toFixed(2)}B`;
}

function showToast(msg) {
  const el = document.getElementById("ux-toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.remove("hidden");
  if (state.toastTimer) clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
}

function applyTheme() {
  document.documentElement.setAttribute("data-theme", state.theme);
  document.getElementById("theme-icon-moon").classList.toggle("hidden", state.theme === "dark");
  document.getElementById("theme-icon-sun").classList.toggle("hidden", state.theme === "light");
  localStorage.setItem(STORAGE_KEYS.theme, state.theme);
  if (state.payload) renderChart();
}

function updateBrandHeader() {
  const nameEl = document.getElementById("brand-name");
  const tagEl = document.getElementById("brand-tag");
  if (state.techMode && state.activeTab !== "investor") {
    nameEl.textContent = "FinPulse Context";
    tagEl.textContent = "Engineering Inspector";
  } else {
    nameEl.textContent = t("brandName");
    tagEl.textContent = t("brandTag");
  }
}

function applyTechMode() {
  const tabBar = document.getElementById("tech-tab-bar");
  const panels = {
    investor: document.getElementById("panel-investor"),
    dq: document.getElementById("panel-dq"),
    mcp: document.getElementById("panel-mcp"),
  };
  const btns = {
    investor: document.getElementById("tab-investor"),
    dq: document.getElementById("tab-dq"),
    mcp: document.getElementById("tab-mcp"),
  };

  if (!state.techMode) {
    tabBar.classList.add("hidden");
    panels.investor.classList.remove("hidden");
    panels.dq.classList.add("hidden");
    panels.mcp.classList.add("hidden");
    state.activeTab = "investor";
  } else {
    tabBar.classList.remove("hidden");
    Object.keys(panels).forEach((k) => {
      panels[k].classList.toggle("hidden", k !== state.activeTab);
      btns[k].classList.toggle("active", k === state.activeTab);
    });
  }
  updateBrandHeader();
}

function applyTranslations() {
  document.documentElement.lang = state.lang;
  localStorage.setItem(STORAGE_KEYS.lang, state.lang);
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (I18N[state.lang][key]) el.textContent = I18N[state.lang][key];
  });
  document.getElementById("lang-vi").classList.toggle("active", state.lang === "vi");
  document.getElementById("lang-en").classList.toggle("active", state.lang === "en");
  document.getElementById("copilot-input").placeholder = t("copilotPlaceholder");
  document.getElementById("company-search").placeholder = t("searchPlaceholder");
  updateBrandHeader();
  if (state.payload) renderAll();
}

/* ============================================================================
   Core Renderers
   ============================================================================ */
function selectTicker(ticker, opts = { scrollTop: false }) {
  const tkr = ticker.toUpperCase();
  if (!state.peerByTicker[tkr]) return;
  state.selectedTicker = tkr;
  localStorage.setItem(STORAGE_KEYS.ticker, tkr);
  const sel = document.getElementById("quick-ticker-select");
  if (sel) sel.value = tkr;
  renderPinnedBar();
  renderHero();
  renderChart();
  renderRestatements();
  renderScreener();
  if (opts.scrollTop) window.scrollTo({ top: 0, behavior: "smooth" });
}

function populateSelects() {
  const peers = state.payload.peer_comparison || [];
  if (!state.peerByTicker[state.selectedTicker] && peers.length > 0) {
    state.selectedTicker = peers[0].ticker;
  }

  const vn = peers.filter((p) => p.market === "VN");
  const us = peers.filter((p) => p.market === "US");
  const buildOptions = (selectedVal) => `
    <optgroup label="${state.lang === "vi" ? "Việt Nam · VN30" : "Vietnam · VN30"}">
      ${vn
        .map(
          (p) =>
            `<option value="${p.ticker}" ${p.ticker === selectedVal ? "selected" : ""}>${
              p.ticker
            } — ${companyName(p)}</option>`
        )
        .join("")}
    </optgroup>
    <optgroup label="${state.lang === "vi" ? "Mỹ · US GAAP" : "US · US GAAP"}">
      ${us
        .map(
          (p) =>
            `<option value="${p.ticker}" ${p.ticker === selectedVal ? "selected" : ""}>${
              p.ticker
            } — ${companyName(p)}</option>`
        )
        .join("")}
    </optgroup>
  `;

  document.getElementById("quick-ticker-select").innerHTML = buildOptions(state.selectedTicker);
  document.getElementById("compare-left").innerHTML = buildOptions(state.compareLeft);
  document.getElementById("compare-right").innerHTML = buildOptions(state.compareRight);
}

function renderPinnedBar() {
  const bar = document.getElementById("pinned-bar");
  const chips = document.getElementById("pinned-chips");
  const valid = state.pinnedTickers.filter((id) => state.peerByTicker[id]);
  if (valid.length === 0) {
    bar.classList.add("hidden");
    chips.innerHTML = "";
    return;
  }
  bar.classList.remove("hidden");
  chips.innerHTML = valid
    .map((id) => {
      const p = state.peerByTicker[id];
      const col = scoreColor(p.financial_health_score);
      return `
        <button class="pinned-chip ${id === state.selectedTicker ? "active" : ""}" data-tkr="${id}" type="button">
          <span class="dot" style="background:${col}"></span>
          <span class="mono">${p.ticker}</span>
          <span class="tabular-nums" style="color:${col}; font-size:0.75rem;">${p.financial_health_score}</span>
        </button>
      `;
    })
    .join("");
  chips.querySelectorAll(".pinned-chip").forEach((b) => {
    b.addEventListener("click", () => selectTicker(b.getAttribute("data-tkr")));
  });
}

function updatePinButton() {
  const btn = document.getElementById("pin-ticker-btn");
  const lbl = document.getElementById("pin-btn-label");
  const isPinned = state.pinnedTickers.includes(state.selectedTicker);
  btn.classList.toggle("is-pinned", isPinned);
  lbl.textContent = isPinned ? t("pinnedBtn") : t("pinBtn");
}

function renderHero() {
  const p = state.peerByTicker[state.selectedTicker];
  if (!p) return;

  const col = scoreColor(p.financial_health_score);
  document.getElementById("brand-status-dot").style.backgroundColor = col;
  document.getElementById("hero-tint").style.backgroundColor = scoreTint(p.financial_health_score);

  document.getElementById("spot-market-badge").textContent =
    p.market === "VN"
      ? `${state.lang === "vi" ? "Việt Nam" : "Vietnam"} · ${p.exchange}`
      : `US · ${p.exchange}`;
  document.getElementById("spot-sector").textContent = sectorName(p);
  document.getElementById("spot-standard").textContent =
    p.accounting_standard === "US_GAAP" ? "US GAAP · USD" : "VAS · VND";
  document.getElementById("spot-fy").textContent = `FY${p.latest_fiscal_year}`;

  document.getElementById("spot-title").textContent = companyName(p);
  document.getElementById("spot-ticker-tag").textContent = p.ticker;
  const citeTxt = `${p.accounting_standard} · ${p.latest_accession_number} (${p.latest_filed_date})`;
  const citeEl = document.getElementById("spot-citation-text");
  citeEl.textContent = citeTxt;
  document.getElementById("spot-citation-pill").title = citeTxt;

  const scoreEl = document.getElementById("spot-score-num");
  scoreEl.textContent = p.financial_health_score;
  scoreEl.style.color = col;
  document.getElementById("spot-grade-label").textContent = gradeLabel(p.health_grade);
  document.getElementById("spot-rank-line").textContent =
    state.lang === "vi"
      ? `Hạng #${p.market_health_rank} nhóm ${p.market === "VN" ? "VN30" : "US"} · ${
          p.entity_type === "BANK" ? "Khối Ngân hàng" : "Khối Doanh nghiệp"
        }`
      : `Rank #${p.market_health_rank} in ${p.market} · ${
          p.entity_type === "BANK" ? "Banking" : "Corporate"
        }`;

  const ptr = document.getElementById("health-pointer");
  ptr.style.left = `${Math.max(1, Math.min(99, p.financial_health_score))}%`;
  ptr.style.borderColor = col;

  // Grounded AI Brief
  const brief = (state.payload.briefs_by_ticker || {})[p.ticker];
  if (brief) {
    document.getElementById("spot-brief-summary").textContent =
      state.lang === "vi" ? brief.summary_vi : brief.summary_en;
    document.getElementById("brief-verified-tag").textContent =
      brief.generation_mode === "gemini_verified"
        ? state.lang === "vi"
          ? "Gemini · Đã kiểm chứng 0% bịa số"
          : "Gemini · Guardrail Verified"
        : state.lang === "vi"
        ? "Đã kiểm chứng số liệu gốc"
        : "Audited Gold Truth";

    const strengths = state.lang === "vi" ? brief.strengths_vi : brief.strengths_en;
    const risks = state.lang === "vi" ? brief.risks_vi : brief.risks_en;
    document.getElementById("spot-strengths").innerHTML = strengths
      .map((s) => `<li>${s}</li>`)
      .join("");
    document.getElementById("spot-risks").innerHTML = risks.map((r) => `<li>${r}</li>`).join("");
  }

  // 4-Column Executive KPI Strip
  document.getElementById("strip-rev-val").textContent = fmtNativeMoney(
    p,
    p.revenue_usd_m,
    p.revenue_vnd_bn
  );
  document.getElementById("strip-rev-sub").textContent =
    state.lang === "vi"
      ? `Tăng trưởng YoY: ${fmtPct(p.revenue_yoy_growth_pct, true)} (${fmtUsdM(p.revenue_usd_m)})`
      : `YoY Growth: ${fmtPct(p.revenue_yoy_growth_pct, true)} (${fmtUsdM(p.revenue_usd_m)})`;

  document.getElementById("strip-ni-val").textContent = fmtNativeMoney(
    p,
    p.net_income_usd_m,
    p.net_income_vnd_bn
  );
  document.getElementById("strip-ni-sub").textContent =
    state.lang === "vi"
      ? `Biên ròng: ${fmtPct(p.net_margin_pct)}${
          p.gross_margin_pct != null ? ` · Biên gộp: ${fmtPct(p.gross_margin_pct)}` : ""
        }`
      : `Net margin: ${fmtPct(p.net_margin_pct)}${
          p.gross_margin_pct != null ? ` · Gross: ${fmtPct(p.gross_margin_pct)}` : ""
        }`;

  document.getElementById("strip-roe-val").textContent = fmtPct(p.roe_pct);
  document.getElementById("strip-roe-sub").textContent =
    p.entity_type === "BANK"
      ? `ROA: ${fmtPct(p.roa_pct)}`
      : state.lang === "vi"
      ? `Nợ phải trả / Vốn chủ: ${p.debt_to_equity != null ? `${p.debt_to_equity}x` : "—"}`
      : `Liab / Equity: ${p.debt_to_equity != null ? `${p.debt_to_equity}x` : "—"}`;

  if (p.entity_type === "CORPORATE" && p.free_cash_flow_usd_m != null) {
    document.getElementById("strip-fcf-val").textContent = fmtUsdM(p.free_cash_flow_usd_m);
    document.getElementById("strip-fcf-sub").textContent =
      state.lang === "vi"
        ? `Biên FCF: ${fmtPct(p.fcf_margin_pct)} · ${p.total_restatements} lần hồi tố`
        : `FCF margin: ${fmtPct(p.fcf_margin_pct)} · ${p.total_restatements} restatements`;
  } else {
    document.getElementById("strip-fcf-val").textContent =
      state.lang === "vi"
        ? `${p.total_restatements} lần hồi tố`
        : `${p.total_restatements} restatements`;
    document.getElementById("strip-fcf-sub").textContent =
      state.lang === "vi"
        ? `Tổng tài sản: ${fmtUsdM(p.total_assets_usd_m)}`
        : `Total assets: ${fmtUsdM(p.total_assets_usd_m)}`;
  }

  updatePinButton();
}

function renderChart() {
  const p = state.peerByTicker[state.selectedTicker];
  if (!p) return;
  const series =
    state.chartPeriod === "ANNUAL"
      ? (state.payload.annual_series_by_ticker || {})[p.ticker] || []
      : (state.payload.quarterly_series_by_ticker || {})[p.ticker] || [];

  const isVn = p.market === "VN";
  const unitMoney = isVn
    ? state.lang === "vi"
      ? "nghìn tỷ VND"
      : "VND Trillions"
    : state.lang === "vi"
    ? "tỷ USD"
    : "USD Billions";

  const labels = series.map((r) =>
    state.chartPeriod === "ANNUAL" ? `FY${r.fiscal_year}` : `${r.fiscal_period} ${String(r.fiscal_year).slice(2)}`
  );

  const cs = getComputedStyle(document.documentElement);
  const gridColor = cs.getPropertyValue("--chart-grid").trim() || "rgba(148,163,184,0.22)";
  const tickColor = cs.getPropertyValue("--chart-tick").trim() || "#526071";
  const accentColor = cs.getPropertyValue("--accent").trim() || "#0284c7";
  const greenColor = cs.getPropertyValue("--green").trim() || "#10b981";

  let datasets = [];
  let chartType = "bar";

  if (state.chartMetric === "rev_ni") {
    document.getElementById("chart-title").textContent = `${p.ticker} — ${
      state.lang === "vi" ? "Doanh thu & Lợi nhuận ròng" : "Revenue & Net Income"
    } (${unitMoney})`;
    datasets = [
      {
        label: state.lang === "vi" ? `Doanh thu (${unitMoney})` : `Revenue (${unitMoney})`,
        data: series.map((r) =>
          isVn
            ? r.revenue_vnd_bn != null
              ? Number((r.revenue_vnd_bn / 1000).toFixed(2))
              : null
            : r.revenue_usd_m != null
            ? Number((r.revenue_usd_m / 1000).toFixed(2))
            : null
        ),
        backgroundColor: "rgba(2, 132, 199, 0.78)",
        borderRadius: 6,
      },
      {
        label: state.lang === "vi" ? `Lợi nhuận ròng (${unitMoney})` : `Net Income (${unitMoney})`,
        data: series.map((r) =>
          isVn
            ? r.net_income_vnd_bn != null
              ? Number((r.net_income_vnd_bn / 1000).toFixed(2))
              : null
            : r.net_income_usd_m != null
            ? Number((r.net_income_usd_m / 1000).toFixed(2))
            : null
        ),
        backgroundColor: "rgba(16, 185, 129, 0.85)",
        borderRadius: 6,
      },
    ];
  } else if (state.chartMetric === "margins") {
    chartType = "line";
    document.getElementById("chart-title").textContent = `${p.ticker} — ${
      state.lang === "vi" ? "Biên lợi nhuận & ROE (%)" : "Profit Margins & ROE (%)"
    }`;
    datasets = [
      {
        label: state.lang === "vi" ? "Biên ròng (%)" : "Net Margin (%)",
        data: series.map((r) => r.net_margin_pct),
        borderColor: accentColor,
        backgroundColor: "rgba(2, 132, 199, 0.1)",
        fill: true,
        tension: 0.35,
        borderWidth: 2.4,
      },
      {
        label: "ROE (%)",
        data: series.map((r) => r.roe_pct),
        borderColor: greenColor,
        fill: false,
        tension: 0.35,
        borderWidth: 2.4,
      },
    ];
    if (p.entity_type === "CORPORATE") {
      datasets.push({
        label: state.lang === "vi" ? "Biên gộp (%)" : "Gross Margin (%)",
        data: series.map((r) => r.gross_margin_pct),
        borderColor: "#d97706",
        borderDash: [4, 4],
        fill: false,
        tension: 0.35,
        borderWidth: 1.8,
      });
    }
  } else {
    document.getElementById("chart-title").textContent = `${p.ticker} — ${
      state.lang === "vi" ? "Dòng tiền tự do — Free Cash Flow (tỷ USD)" : "Free Cash Flow (USD Billions)"
    }`;
    datasets = [
      {
        label: "FCF ($B)",
        data: series.map((r) =>
          r.free_cash_flow_usd_m != null ? Number((r.free_cash_flow_usd_m / 1000).toFixed(2)) : null
        ),
        backgroundColor: series.map((r) =>
          (r.free_cash_flow_usd_m || 0) >= 0 ? "rgba(16, 185, 129, 0.82)" : "rgba(239, 68, 68, 0.78)"
        ),
        borderRadius: 6,
      },
    ];
  }

  const ctx = document.getElementById("financial-chart").getContext("2d");
  if (state.chartInstance) state.chartInstance.destroy();
  state.chartInstance = new Chart(ctx, {
    type: chartType,
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: {
          align: "end",
          labels: {
            color: tickColor,
            boxWidth: 11,
            usePointStyle: true,
            font: { family: "Be Vietnam Pro", size: 12, weight: 500 },
          },
        },
      },
      scales: {
        x: {
          ticks: { color: tickColor, font: { family: "Be Vietnam Pro", size: 11 } },
          grid: { display: false },
        },
        y: {
          ticks: { color: tickColor, font: { family: "JetBrains Mono", size: 11 } },
          grid: { color: gridColor },
          border: { display: false },
        },
      },
    },
  });
}

/* ============================================================================
   Grounded Financial Copilot (0-USD Deterministic Engine + Optional BYOK Gemini)
   ============================================================================ */
function extractMentionedTickers(query) {
  const upper = query.toUpperCase();
  const matches = [];
  (state.payload.peer_comparison || []).forEach((p) => {
    const re = new RegExp(`(^|[^A-Z0-9])${p.ticker}([^A-Z0-9]|$)`);
    if (re.test(upper)) matches.push(p.ticker);
  });
  return matches;
}

function answerDeterministic(query) {
  const q = query.trim().toLowerCase();
  const tickers = extractMentionedTickers(query);
  const peers = state.payload.peer_comparison || [];

  // 1. Compare 2 tickers
  if (tickers.length >= 2) {
    const a = state.peerByTicker[tickers[0]];
    const b = state.peerByTicker[tickers[1]];
    state.compareLeft = a.ticker;
    state.compareRight = b.ticker;
    document.getElementById("compare-left").value = a.ticker;
    document.getElementById("compare-right").value = b.ticker;
    renderPeerComparator();
    const html = `
      <div><strong>${a.ticker} vs ${b.ticker}</strong> (${state.lang === "vi" ? "quy đổi theo" : "at FX"} 1 USD = ${state.payload.meta.fx_usd_vnd.toLocaleString()} VND)</div>
      <table class="copilot-mini-table tabular-nums">
        <thead><tr><th>${state.lang === "vi" ? "Chỉ tiêu" : "Metric"}</th><th>${a.ticker}</th><th>${b.ticker}</th></tr></thead>
        <tbody>
          <tr><td>${state.lang === "vi" ? "Doanh thu (USD)" : "Revenue (USD)"}</td><td>${fmtUsdM(a.revenue_usd_m)}</td><td>${fmtUsdM(b.revenue_usd_m)}</td></tr>
          <tr><td>${state.lang === "vi" ? "Tăng trưởng YoY" : "YoY Growth"}</td><td>${fmtPct(a.revenue_yoy_growth_pct, true)}</td><td>${fmtPct(b.revenue_yoy_growth_pct, true)}</td></tr>
          <tr><td>${state.lang === "vi" ? "Biên ròng" : "Net Margin"}</td><td>${fmtPct(a.net_margin_pct)}</td><td>${fmtPct(b.net_margin_pct)}</td></tr>
          <tr><td>ROE</td><td>${fmtPct(a.roe_pct)}</td><td>${fmtPct(b.roe_pct)}</td></tr>
          <tr><td>${state.lang === "vi" ? "Điểm sức khỏe" : "Health Score"}</td><td><strong>${a.financial_health_score}/100</strong></td><td><strong>${b.financial_health_score}/100</strong></td></tr>
        </tbody>
      </table>
      <div class="copilot-cite">Sources: ${a.latest_accession_number} (${a.latest_filed_date}) · ${b.latest_accession_number} (${b.latest_filed_date})</div>
    `;
    return html;
  }

  // 2. Restatement audit query
  if (q.includes("hồi tố") || q.includes("sửa") || q.includes("restat")) {
    const tkrFilter = tickers[0] || "";
    const hits = (state.payload.restatements || [])
      .filter((r) => !tkrFilter || r.ticker === tkrFilter)
      .slice(0, 5);
    if (hits.length === 0) {
      return `<div>${
        state.lang === "vi"
          ? `Không ghi nhận điều chỉnh hồi tố đáng kể nào${tkrFilter ? ` cho ${tkrFilter}` : ""}.`
          : `No material restatements detected${tkrFilter ? ` for ${tkrFilter}` : ""}.`
      }</div>`;
    }
    const rows = hits
      .map(
        (r) =>
          `<tr><td><strong>${r.ticker}</strong></td><td>FY${r.fiscal_year}</td><td>${
            state.lang === "vi" ? METRIC_VI[r.metric_name] || r.metric_name : r.metric_name
          }</td><td class="mono">${r.delta_pct > 0 ? "+" : ""}${r.delta_pct}%</td></tr>`
      )
      .join("");
    return `
      <div><strong>${
        state.lang === "vi" ? "Các lần điều chỉnh hồi tố nổi bật" : "Top Bitemporal Restatements"
      }${tkrFilter ? ` (${tkrFilter})` : ""}</strong></div>
      <table class="copilot-mini-table tabular-nums">
        <thead><tr><th>${state.lang === "vi" ? "Mã" : "Ticker"}</th><th>${state.lang === "vi" ? "Kỳ" : "Period"}</th><th>${state.lang === "vi" ? "Chỉ tiêu" : "Metric"}</th><th>${state.lang === "vi" ? "Lệch" : "Delta"}</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <div class="copilot-cite">Audited via mart_restatement_audit · ${hits[0].restated_accession_number}</div>
    `;
  }

  // 3. Screener query (ROE / VN30 / US / khỏe nhất)
  if (q.includes("lọc") || q.includes("screen") || q.includes("roe") || q.includes("vn30") || q.includes("top")) {
    const mkt = q.includes("vn30") || q.includes("việt") ? "VN" : q.includes("mỹ") || q.includes("us") ? "US" : "ALL";
    const numMatch = q.match(/(\d+(?:\.\d+)?)\s*%/);
    const minRoe = numMatch ? Number(numMatch[1]) : 15;
    const matches = peers
      .filter((p) => (mkt === "ALL" || p.market === mkt) && (p.roe_pct || 0) >= minRoe)
      .sort((a, b) => (b.roe_pct || 0) - (a.roe_pct || 0))
      .slice(0, 6);
    const rows = matches
      .map(
        (p) =>
          `<tr><td><strong>${p.ticker}</strong></td><td>${fmtPct(p.roe_pct)}</td><td>${fmtPct(
            p.revenue_yoy_growth_pct,
            true
          )}</td><td><strong>${p.financial_health_score}</strong></td></tr>`
      )
      .join("");
    return `
      <div><strong>${
        state.lang === "vi"
          ? `Lọc ${mkt === "ALL" ? "toàn bộ 20 mã" : mkt} có ROE ≥ ${minRoe}% (${matches.length} mã)`
          : `Screened ${mkt} companies with ROE ≥ ${minRoe}% (${matches.length} matches)`
      }</strong></div>
      <table class="copilot-mini-table tabular-nums">
        <thead><tr><th>${state.lang === "vi" ? "Mã" : "Ticker"}</th><th>ROE</th><th>YoY</th><th>${state.lang === "vi" ? "Điểm" : "Score"}</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
      <div class="copilot-cite">Verified via mart_peer_comparison · FX ${state.payload.meta.fx_usd_vnd} VND/USD</div>
    `;
  }

  // 4. Single company analysis (mentioned ticker OR currently selected ticker)
  const target = state.peerByTicker[tickers[0] || state.selectedTicker];
  if (!target) return "";
  if (tickers[0]) selectTicker(tickers[0]);
  const brief = (state.payload.briefs_by_ticker || {})[target.ticker];
  const summary = brief
    ? state.lang === "vi"
      ? brief.summary_vi
      : brief.summary_en
    : `${target.ticker}: ${target.financial_health_score}/100`;
  return `
    <div><strong>${companyName(target)} (${target.ticker})</strong> — ${target.financial_health_score}/100 (${gradeLabel(target.health_grade)})</div>
    <div>${summary}</div>
    <div class="copilot-cite">Citation: ${target.accounting_standard} · ${target.latest_accession_number} (filed ${target.latest_filed_date})</div>
  `;
}

async function runCopilotQuery(query) {
  const box = document.getElementById("copilot-answer");
  const cleanQ = (query || "").trim();
  if (!cleanQ) return;

  const byokKey = (sessionStorage.getItem(SESSION_GEMINI_KEY) || "").trim();
  if (!byokKey) {
    box.innerHTML = answerDeterministic(cleanQ);
    return;
  }

  box.innerHTML = `<div style="color:var(--text-muted)">${
    state.lang === "vi" ? "Đang gọi Gemini với ngữ cảnh số liệu đã kiểm toán..." : "Querying Gemini with audited Gold context..."
  }</div>`;
  try {
    const tickers = extractMentionedTickers(cleanQ);
    const focusTickers = tickers.length > 0 ? tickers : [state.selectedTicker];
    const ctxPeers = focusTickers.map((k) => state.peerByTicker[k]).filter(Boolean);
    const resp = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=${encodeURIComponent(
        byokKey
      )}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          contents: [
            {
              parts: [
                {
                  text: `Answer strictly using ONLY the audited JSON data below. Never invent any figure. Respond concisely in ${
                    state.lang === "vi" ? "Vietnamese" : "English"
                  } (3-4 sentences) and cite accession_number.\n\nQUESTION: ${cleanQ}\n\nAUDITED_DATA: ${JSON.stringify(
                    ctxPeers
                  )}`,
                },
              ],
            },
          ],
          generationConfig: { temperature: 0.1 },
        }),
      }
    );
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    const data = await resp.json();
    const txt = data?.candidates?.[0]?.content?.parts?.[0]?.text || "";
    if (!txt) throw new Error("Empty Gemini response");
    const safeTxt = txt.replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\n/g, "<br/>");
    box.innerHTML = `
      <div>${safeTxt}</div>
      <div class="copilot-cite">Gemini 2.0 Flash (BYOK session) · Grounded in ${ctxPeers
        .map((p) => `${p.ticker}:${p.latest_accession_number}`)
        .join(", ")}</div>
    `;
  } catch {
    box.innerHTML = answerDeterministic(cleanQ);
    showToast(
      state.lang === "vi"
        ? "Gemini key không khả dụng — đã tự chuyển về bộ truy vấn kiểm toán 0 đồng."
        : "Gemini unavailable — fell back to deterministic Gold query."
    );
  }
}

/* ============================================================================
   Cross-Market Peer Comparator, Restatement Radar & 20-Company Screener
   ============================================================================ */
function renderPeerComparator() {
  const a = state.peerByTicker[state.compareLeft];
  const b = state.peerByTicker[state.compareRight];
  if (!a || !b) return;

  const metrics = [
    {
      label: state.lang === "vi" ? "Doanh thu (quy đổi USD)" : "Revenue (USD)",
      av: a.revenue_usd_m,
      bv: b.revenue_usd_m,
      fmt: fmtUsdM,
    },
    {
      label: state.lang === "vi" ? "Lợi nhuận ròng (USD)" : "Net Income (USD)",
      av: a.net_income_usd_m,
      bv: b.net_income_usd_m,
      fmt: fmtUsdM,
    },
    {
      label: state.lang === "vi" ? "Tăng trưởng doanh thu YoY" : "Revenue Growth YoY",
      av: a.revenue_yoy_growth_pct,
      bv: b.revenue_yoy_growth_pct,
      fmt: (v) => fmtPct(v, true),
    },
    {
      label: state.lang === "vi" ? "Biên lợi nhuận ròng" : "Net Profit Margin",
      av: a.net_margin_pct,
      bv: b.net_margin_pct,
      fmt: fmtPct,
    },
    {
      label: "ROE (%)",
      av: a.roe_pct,
      bv: b.roe_pct,
      fmt: fmtPct,
    },
    {
      label: state.lang === "vi" ? "Biên dòng tiền FCF" : "Free Cash Flow Margin",
      av: a.fcf_margin_pct,
      bv: b.fcf_margin_pct,
      fmt: fmtPct,
    },
    {
      label: state.lang === "vi" ? "Nợ phải trả / Vốn chủ" : "Liabilities / Equity",
      av: a.debt_to_equity,
      bv: b.debt_to_equity,
      fmt: (v) => (v != null ? `${Number(v).toFixed(2)}x` : "—"),
    },
    {
      label: state.lang === "vi" ? "Điểm Sức khỏe Tài chính" : "Financial Health Score",
      av: a.financial_health_score,
      bv: b.financial_health_score,
      fmt: (v) => `${v}/100`,
    },
  ];

  document.getElementById("compare-grid").innerHTML = metrics
    .map((m) => {
      const maxVal = Math.max(1, Math.abs(Number(m.av || 0)), Math.abs(Number(m.bv || 0)));
      const aw = Math.max(4, Math.min(100, (Math.abs(Number(m.av || 0)) / maxVal) * 100));
      const bw = Math.max(4, Math.min(100, (Math.abs(Number(m.bv || 0)) / maxVal) * 100));
      return `
        <div class="cmp-cell">
          <span class="cmp-label">${m.label}</span>
          <div class="cmp-row tabular-nums">
            <span class="mono" style="font-weight:700; color:var(--accent);">${a.ticker}</span>
            <strong>${m.fmt(m.av)}</strong>
          </div>
          <div class="cmp-bar-track"><div class="cmp-bar-fill" style="width:${aw}%; background:var(--accent);"></div></div>
          <div class="cmp-row tabular-nums">
            <span class="mono" style="font-weight:700; color:var(--green);">${b.ticker}</span>
            <strong>${m.fmt(m.bv)}</strong>
          </div>
          <div class="cmp-bar-track"><div class="cmp-bar-fill" style="width:${bw}%; background:var(--green);"></div></div>
        </div>
      `;
    })
    .join("");
}

function renderRestatements() {
  const all = state.payload.restatements || [];
  const filtered = all.filter((r) => {
    if (state.restOnlySelected && r.ticker !== state.selectedTicker) return false;
    if (state.restSeverity !== "ALL" && r.severity !== state.restSeverity) return false;
    return true;
  });

  const { total_restatements_detected, material_restatements_detected } = state.payload.meta;
  document.getElementById("restatement-summary").textContent =
    state.lang === "vi"
      ? `Phát hiện ${total_restatements_detected} lần doanh nghiệp điều chỉnh số liệu quá khứ sau công bố (${material_restatements_detected} lần chênh ≥ 5%)`
      : `Detected ${total_restatements_detected} bitemporal accounting restatements (${material_restatements_detected} material ≥ 5%)`;

  document.getElementById("rest-scope-btn").textContent = state.restOnlySelected
    ? `${t("restScopeOne")} (${state.selectedTicker})`
    : t("restScopeAll");

  const tbody = document.getElementById("restatement-tbody");
  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="color:var(--text-muted); text-align:center; padding:22px;">${
      state.lang === "vi"
        ? "Chưa ghi nhận điều chỉnh hồi tố nào trong bộ lọc này."
        : "No restatements matching this filter."
    }</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered
    .slice(0, 15)
    .map((r) => {
      const mName = state.lang === "vi" ? METRIC_VI[r.metric_name] || r.metric_name : METRIC_EN[r.metric_name] || r.metric_name;
      const sevCls = r.severity === "MATERIAL" ? "tag-bad" : r.severity === "MODERATE" ? "tag-warn" : "tag-ok";
      const sevLbl = state.lang === "vi" ? SEV_VI[r.severity] || r.severity : r.severity;
      const dCol = r.delta_pct > 0 ? "green" : "red";
      return `
        <tr class="clickable" data-tkr="${r.ticker}">
          <td class="mono"><strong>${r.ticker}</strong></td>
          <td class="tabular-nums">FY${r.fiscal_year} <span style="color:var(--text-faint); font-size:0.76rem;">(${r.fiscal_period})</span></td>
          <td>${mName}</td>
          <td class="text-right mono tabular-nums">${fmtRawAmount(r.as_reported_value, r.currency)}<div style="font-size:0.7rem; color:var(--text-faint);">${r.initial_filed_date}</div></td>
          <td class="text-right mono tabular-nums"><strong>${fmtRawAmount(r.as_restated_value, r.currency)}</strong><div style="font-size:0.7rem; color:var(--text-faint);">${r.restated_filed_date}</div></td>
          <td class="text-right mono tabular-nums ${dCol}"><strong>${r.delta_pct > 0 ? "+" : ""}${r.delta_pct}%</strong></td>
          <td class="hide-sm text-right"><span class="status-tag ${sevCls}">${sevLbl}</span></td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("tr.clickable").forEach((tr) => {
    tr.addEventListener("click", () =>
      selectTicker(tr.getAttribute("data-tkr"), { scrollTop: true })
    );
  });
}

function renderScreener() {
  const all = state.payload.peer_comparison || [];
  const q = state.screenerSearch.trim().toLowerCase();
  const rows = all.filter((p) => {
    if (state.screenerMarket !== "ALL" && p.market !== state.screenerMarket) return false;
    if (!q) return true;
    return `${p.ticker} ${p.company_name} ${p.company_name_vi} ${p.sector} ${p.sector_vi}`
      .toLowerCase()
      .includes(q);
  });

  rows.sort((a, b) => {
    if (state.screenerSort === "roe") return (b.roe_pct || -999) - (a.roe_pct || -999);
    if (state.screenerSort === "growth")
      return (b.revenue_yoy_growth_pct || -999) - (a.revenue_yoy_growth_pct || -999);
    if (state.screenerSort === "revenue") return (b.revenue_usd_m || 0) - (a.revenue_usd_m || 0);
    return b.financial_health_score - a.financial_health_score || (b.roe_pct || 0) - (a.roe_pct || 0);
  });

  document.getElementById("screener-summary").textContent =
    state.lang === "vi"
      ? `Đang hiển thị ${rows.length} / ${all.length} doanh nghiệp (quy đổi chung theo 1 USD = ${state.payload.meta.fx_usd_vnd.toLocaleString()} VND)`
      : `Showing ${rows.length} of ${all.length} companies (normalized at 1 USD = ${state.payload.meta.fx_usd_vnd.toLocaleString()} VND)`;

  const tbody = document.getElementById("screener-tbody");
  tbody.innerHTML = rows
    .map((p) => {
      const col = scoreColor(p.financial_health_score);
      const sel = p.ticker === state.selectedTicker;
      return `
        <tr class="clickable ${sel ? "row-selected" : ""}" data-tkr="${p.ticker}">
          <td>
            <strong class="mono">${p.ticker}</strong>
            <div style="font-size:0.78rem; color:var(--text-muted);">${companyName(p)}</div>
          </td>
          <td class="hide-sm" style="color:var(--text-muted); font-size:0.8rem;">${
            p.market === "VN" ? "VN30 · VAS" : "US · GAAP"
          }</td>
          <td class="text-right mono tabular-nums">${fmtUsdM(p.revenue_usd_m)}</td>
          <td class="text-right mono tabular-nums ${(p.revenue_yoy_growth_pct || 0) >= 0 ? "green" : "red"}">${fmtPct(
        p.revenue_yoy_growth_pct,
        true
      )}</td>
          <td class="text-right mono tabular-nums">${fmtPct(p.roe_pct)}</td>
          <td class="hide-sm text-right mono tabular-nums" style="color:var(--text-muted);">${p.total_restatements}</td>
          <td class="text-right">
            <span class="mono tabular-nums" style="font-weight:700; color:${col};">
              <span class="dot" style="background:${col}; margin-right:5px;"></span>${p.financial_health_score}
            </span>
          </td>
        </tr>
      `;
    })
    .join("");

  tbody.querySelectorAll("tr.clickable").forEach((tr) => {
    tr.addEventListener("click", () =>
      selectTicker(tr.getAttribute("data-tkr"), { scrollTop: true })
    );
  });
}

/* ============================================================================
   Engineering Inspector Panels (?view=tech)
   ============================================================================ */
function renderDqPanel() {
  const { meta, dq_sla, quarantine_samples } = state.payload;
  document.getElementById("kpi-dq-pass").textContent = `${meta.overall_contract_pass_rate_pct}%`;
  document.getElementById("kpi-dq-silver").textContent = meta.total_silver_filings.toLocaleString();
  document.getElementById("kpi-dq-quar").textContent = meta.total_quarantined_filings.toLocaleString();
  document.getElementById("kpi-dq-rest").textContent = `${meta.total_restatements_detected} (${meta.material_restatements_detected} mat.)`;
  document.getElementById("kpi-dq-scd").textContent = `${meta.scd_type2_versions} SCD Type 2 versions tracked`;

  document.getElementById("dq-sla-tbody").innerHTML = (dq_sla || [])
    .map((r) => {
      const cls = r.sla_status === "HEALTHY" ? "tag-ok" : "tag-warn";
      return `
        <tr>
          <td class="mono"><strong>${r.ticker}</strong></td>
          <td class="mono" style="font-size:0.78rem; color:var(--text-muted);">${r.accounting_standard}</td>
          <td class="text-right mono tabular-nums">${r.clean_filings}</td>
          <td class="text-right mono tabular-nums">${r.quarantined_filings}</td>
          <td class="text-right mono tabular-nums">${r.avg_bs_diff_pct}%</td>
          <td class="text-right"><span class="status-tag ${cls}">${r.sla_status}</span></td>
        </tr>
      `;
    })
    .join("");

  document.getElementById("quarantine-list").innerHTML = (quarantine_samples || [])
    .slice(0, 8)
    .map(
      (q) => `
      <div class="info-row">
        <div>
          <strong class="mono">${q.ticker}</strong> <span class="mono" style="color:var(--text-faint);">${q.fiscal_period_end}</span>
          <div style="color:var(--text-muted); font-size:0.75rem; margin-top:2px;">${q.failure_reason}</div>
        </div>
        <span class="status-tag tag-warn mono">DLQ</span>
      </div>
    `
    )
    .join("");

  document.getElementById("snapshots-list").innerHTML = (meta.iceberg_snapshots || [])
    .map(
      (s) => `
      <div class="info-row">
        <span class="mono">${s.table_name}</span>
        <span class="mono" style="color:var(--text-muted);">snap ${String(s.snapshot_id).slice(0, 10)}… · ${s.row_count}</span>
      </div>
    `
    )
    .join("");
}

function runMcpSimulator() {
  const tool = document.getElementById("mcp-tool-select").value;
  let result = {};
  if (tool === "get_company_financials") {
    const p = state.peerByTicker[state.selectedTicker];
    result = {
      ticker: p.ticker,
      accounting_standard: p.accounting_standard,
      latest_snapshot: {
        fiscal_year: p.latest_fiscal_year,
        revenue_usd_m: p.revenue_usd_m,
        net_income_usd_m: p.net_income_usd_m,
        roe_pct: p.roe_pct,
        financial_health_score: p.financial_health_score,
      },
      citation: {
        accession_number: p.latest_accession_number,
        filed_date: p.latest_filed_date,
        data_contract_verified: true,
      },
    };
  } else if (tool === "compare_peers") {
    const a = state.peerByTicker[state.compareLeft];
    const b = state.peerByTicker[state.compareRight];
    result = {
      fx_usd_vnd: state.payload.meta.fx_usd_vnd,
      peers: [a, b].map((p) => ({
        ticker: p.ticker,
        market: p.market,
        revenue_usd_m: p.revenue_usd_m,
        roe_pct: p.roe_pct,
        financial_health_score: p.financial_health_score,
        citation: `${p.latest_accession_number} (${p.latest_filed_date})`,
      })),
    };
  } else if (tool === "audit_restatements") {
    const mats = (state.payload.restatements || []).filter((r) => r.severity === "MATERIAL").slice(0, 5);
    result = { total_material: state.payload.meta.material_restatements_detected, sample: mats };
  } else {
    const hits = (state.payload.peer_comparison || [])
      .filter((p) => p.market === "VN" && p.financial_health_score >= 75)
      .map((p) => ({
        ticker: p.ticker,
        health_score: p.financial_health_score,
        roe_pct: p.roe_pct,
        citation: p.latest_accession_number,
      }));
    result = { market: "VN", min_health_score: 75, matched: hits };
  }

  const envelope = {
    jsonrpc: "2.0",
    id: 1,
    result: { tool, isError: false, data: result },
  };
  document.getElementById("mcp-output").textContent = JSON.stringify(envelope, null, 2);
}

function renderMcpPanel() {
  const briefs = Object.values(state.payload.briefs_by_ticker || {});
  document.getElementById("guardrail-audit-list").innerHTML = briefs
    .map(
      (b) => `
      <div class="info-row">
        <div>
          <strong class="mono">${b.ticker}</strong> · <span class="mono" style="color:var(--text-muted);">${b.generation_mode}</span>
          <div style="color:var(--text-faint); font-size:0.73rem;">${b.citation}</div>
        </div>
        <span class="status-tag ${b.guardrail_passed ? "tag-ok" : "tag-warn"} mono">${
          b.guardrail_passed ? "VERIFIED 0%" : "FALLBACK"
        }</span>
      </div>
    `
    )
    .join("");
  runMcpSimulator();
}

function renderAll() {
  document.getElementById("fx-pill").textContent = `USD/VND ${Math.round(
    state.payload.meta.fx_usd_vnd
  ).toLocaleString()}`;
  populateSelects();
  renderPinnedBar();
  renderHero();
  renderChart();
  renderPeerComparator();
  renderRestatements();
  renderScreener();
  renderDqPanel();
  renderMcpPanel();
  // Seed Copilot with instant grounded summary of selected ticker
  document.getElementById("copilot-answer").innerHTML = answerDeterministic(state.selectedTicker);
}

/* ============================================================================
   Event Wiring & PWA Registration
   ============================================================================ */
function wireEvents() {
  document.getElementById("lang-vi").addEventListener("click", () => {
    state.lang = "vi";
    applyTranslations();
  });
  document.getElementById("lang-en").addEventListener("click", () => {
    state.lang = "en";
    applyTranslations();
  });
  document.getElementById("theme-toggle").addEventListener("click", () => {
    state.theme = state.theme === "light" ? "dark" : "light";
    applyTheme();
  });

  document.getElementById("quick-ticker-select").addEventListener("change", (e) => {
    selectTicker(e.target.value);
  });

  document.getElementById("pin-ticker-btn").addEventListener("click", () => {
    const id = state.selectedTicker;
    const idx = state.pinnedTickers.indexOf(id);
    if (idx >= 0) {
      state.pinnedTickers.splice(idx, 1);
      showToast(state.lang === "vi" ? `Đã bỏ theo dõi ${id}` : `Removed ${id} from watchlist`);
    } else {
      if (state.pinnedTickers.length >= 6) state.pinnedTickers.shift();
      state.pinnedTickers.push(id);
      showToast(state.lang === "vi" ? `Đã ghim ${id} lên thanh theo dõi` : `Pinned ${id} to watchlist`);
    }
    localStorage.setItem(STORAGE_KEYS.pinned, JSON.stringify(state.pinnedTickers));
    updatePinButton();
    renderPinnedBar();
  });

  document.getElementById("jump-compare-btn").addEventListener("click", () => {
    state.compareLeft = state.selectedTicker;
    if (state.compareRight === state.compareLeft) {
      state.compareRight = state.compareLeft === "MSFT" ? "FPT" : "MSFT";
    }
    document.getElementById("compare-left").value = state.compareLeft;
    document.getElementById("compare-right").value = state.compareRight;
    renderPeerComparator();
    document.getElementById("compare-section").scrollIntoView({ behavior: "smooth" });
  });

  document.getElementById("share-btn").addEventListener("click", async () => {
    const p = state.peerByTicker[state.selectedTicker];
    if (!p) return;
    const url = `${window.location.origin}${window.location.pathname}?ticker=${encodeURIComponent(
      p.ticker
    )}`;
    const txt = `${companyName(p)} (${p.ticker}) FY${p.latest_fiscal_year}: ${
      p.financial_health_score
    }/100 · Doanh thu ${fmtNativeMoney(p, p.revenue_usd_m, p.revenue_vnd_bn)} (${fmtPct(
      p.revenue_yoy_growth_pct,
      true
    )}) · ROE ${fmtPct(p.roe_pct)}.`;
    if (navigator.share) {
      try {
        await navigator.share({ title: `${p.ticker} — FinPulse`, text: txt, url });
        return;
      } catch {
        // Fallback to clipboard
      }
    }
    try {
      await navigator.clipboard.writeText(`${txt}\n${url}`);
      showToast(
        state.lang === "vi"
          ? "Đã chép bản tóm tắt & link mở thẳng mã — dán vào Zalo / Messenger!"
          : "Copied summary & deep-link to clipboard!"
      );
    } catch {
      showToast(url);
    }
  });

  document.querySelectorAll(".period-btn").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll(".period-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.chartPeriod = b.getAttribute("data-period");
      renderChart();
    });
  });

  document.querySelectorAll(".chart-metric-btn").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll(".chart-metric-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.chartMetric = b.getAttribute("data-metric");
      renderChart();
    });
  });

  document.getElementById("byok-toggle-btn").addEventListener("click", () => {
    document.getElementById("byok-drawer").classList.toggle("hidden");
  });
  document.getElementById("byok-save-btn").addEventListener("click", () => {
    const val = document.getElementById("byok-key-input").value.trim();
    if (val) {
      sessionStorage.setItem(SESSION_GEMINI_KEY, val);
      document.getElementById("byok-drawer").classList.add("hidden");
      showToast(
        state.lang === "vi"
          ? "Đã bật Gemini BYOK (chỉ lưu tạm trong tab này)."
          : "Gemini BYOK enabled for this session."
      );
    }
  });
  document.getElementById("byok-clear-btn").addEventListener("click", () => {
    sessionStorage.removeItem(SESSION_GEMINI_KEY);
    document.getElementById("byok-key-input").value = "";
    showToast(state.lang === "vi" ? "Đã xóa Gemini Key." : "Cleared Gemini Key.");
  });

  document.querySelectorAll(".prompt-chip").forEach((b) => {
    b.addEventListener("click", () => {
      const q = b.textContent || b.getAttribute("data-q") || "";
      document.getElementById("copilot-input").value = q;
      runCopilotQuery(q);
    });
  });

  document.getElementById("copilot-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runCopilotQuery(document.getElementById("copilot-input").value);
  });

  document.getElementById("compare-left").addEventListener("change", (e) => {
    state.compareLeft = e.target.value;
    renderPeerComparator();
  });
  document.getElementById("compare-right").addEventListener("change", (e) => {
    state.compareRight = e.target.value;
    renderPeerComparator();
  });

  document.querySelectorAll(".rest-filter-btn").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll(".rest-filter-btn").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.restSeverity = b.getAttribute("data-sev");
      renderRestatements();
    });
  });

  document.getElementById("rest-scope-btn").addEventListener("click", () => {
    state.restOnlySelected = !state.restOnlySelected;
    renderRestatements();
  });

  document.getElementById("company-search").addEventListener("input", (e) => {
    state.screenerSearch = e.target.value || "";
    renderScreener();
  });
  document.getElementById("screener-sort").addEventListener("change", (e) => {
    state.screenerSort = e.target.value;
    renderScreener();
  });
  document.querySelectorAll(".pill-filter").forEach((b) => {
    b.addEventListener("click", () => {
      document.querySelectorAll(".pill-filter").forEach((x) => x.classList.remove("active"));
      b.classList.add("active");
      state.screenerMarket = b.getAttribute("data-market");
      renderScreener();
    });
  });

  document.getElementById("open-tech-btn").addEventListener("click", () => {
    state.techMode = true;
    state.activeTab = "dq";
    applyTechMode();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  document.getElementById("close-tech-btn").addEventListener("click", () => {
    state.techMode = false;
    state.activeTab = "investor";
    applyTechMode();
  });
  ["investor", "dq", "mcp"].forEach((k) => {
    document.getElementById(`tab-${k}`).addEventListener("click", () => {
      state.activeTab = k;
      applyTechMode();
    });
  });
  document.getElementById("mcp-run-btn").addEventListener("click", runMcpSimulator);

  const installBtn = document.getElementById("install-pwa-btn");
  if (installBtn) {
    installBtn.addEventListener("click", async () => {
      if (!state.deferredInstallPrompt) return;
      state.deferredInstallPrompt.prompt();
      await state.deferredInstallPrompt.userChoice;
      state.deferredInstallPrompt = null;
      installBtn.classList.add("hidden");
    });
  }
}

function registerPwa() {
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    state.deferredInstallPrompt = e;
    const btn = document.getElementById("install-pwa-btn");
    if (btn) btn.classList.remove("hidden");
  });
}

async function init() {
  wireEvents();
  registerPwa();
  applyTheme();
  applyTechMode();
  try {
    const resp = await fetch("./data/finpulse_payload.json", { cache: "no-store" });
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    state.payload = await resp.json();
    state.peerByTicker = {};
    (state.payload.peer_comparison || []).forEach((p) => {
      state.peerByTicker[p.ticker.toUpperCase()] = p;
    });
    applyTranslations();
  } catch (err) {
    const banner = document.getElementById("error-banner");
    banner.classList.remove("hidden");
    banner.textContent =
      state.lang === "vi"
        ? `Không tải được dữ liệu tài chính (${err.message}). Vui lòng tải lại trang.`
        : `Could not load financial data (${err.message}). Please refresh.`;
  }
}

init();
