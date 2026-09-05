import {
  renderChart,
  loadCompanyCardData,
  getCompanyCardPeriods,
} from "./company_card.js";

const esc = (value) => String(value ?? "").replace(
  /[&<>"']/g,
  (char) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[char]),
);

const num = (value) => {
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
};

const money = (value, currency = "PLN") => {
  const n = num(value);
  if (n === null) return "—";
  try {
    return new Intl.NumberFormat("pl-PL", {
      style: "currency",
      currency: String(currency || "PLN").toUpperCase(),
      maximumFractionDigits: 2,
    }).format(n);
  } catch (_) {
    return `${n.toLocaleString("pl-PL", { maximumFractionDigits: 2 })} ${currency || ""}`.trim();
  }
};

const percent = (value) => {
  const n = num(value);
  return n === null ? "—" : `${n.toLocaleString("pl-PL", { maximumFractionDigits: 2 })}%`;
};

let activeInstrument = null;
let watchlistCache = null;


async function loadWatchlistLocalHistory(market, ticker, period) {
  const url = `/api/v1/watchlist/price-history/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}?period=${encodeURIComponent(period)}`;
  const response = await fetch(url, { credentials: "same-origin" });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body?.detail || `Historia Watchlisty HTTP ${response.status}`);
  }
  return body;
}

// WEB_WATCHLIST_CHART_POPUP_FIX2_LOCAL_HISTORY
async function getWatchlistItems() {
  if (Array.isArray(watchlistCache)) return watchlistCache;
  const response = await fetch("/api/v1/watchlist?status=enabled", { credentials: "same-origin" });
  if (!response.ok) throw new Error(`Watchlista HTTP ${response.status}`);
  const body = await response.json();
  watchlistCache = Array.isArray(body?.items) ? body.items : [];
  return watchlistCache;
}

function ensureModal() {
  let modal = document.getElementById("watchlist-chart-popup");
  if (modal) return modal;

  modal = document.createElement("div");
  modal.id = "watchlist-chart-popup";
  modal.className = "modal-backdrop watchlist-chart-popup";
  modal.hidden = true;
  modal.innerHTML = `
    <section class="modal-card watchlist-chart-popup-card" role="dialog" aria-modal="true"
             aria-labelledby="watchlist-chart-popup-title">
      <div class="modal-heading watchlist-chart-popup-heading">
        <div>
          <p class="section-label">WATCHLISTA · WYKRES KURSU</p>
          <h3 id="watchlist-chart-popup-title">Historia kursu</h3>
          <p id="watchlist-chart-popup-identity" class="muted">—</p>
        </div>
        <button id="watchlist-chart-popup-close" class="icon-button" type="button" aria-label="Zamknij">×</button>
      </div>

      <div id="watchlist-chart-popup-watchlist" class="watchlist-chart-popup-summary"></div>

      <div class="watchlist-chart-popup-period-row">
        <span class="muted">Zakres</span>
        <div id="watchlist-chart-popup-periods" class="company-periods"></div>
      </div>

      <p id="watchlist-chart-popup-message"
         class="automation-message automation-message-neutral">Wybierz zakres.</p>

      <div id="watchlist-chart-popup-stats" class="company-summary-grid"></div>

      <section class="watchlist-chart-popup-chart">
        <div class="company-chart-heading">
          <div><p class="section-label">KURS</p><h3>Historia ceny i średnie EMA</h3></div>
        </div>
        <div id="watchlist-chart-popup-chart" class="company-price-chart">
          <p class="empty-state">Oczekiwanie na dane…</p>
        </div>
      </section>

      <section class="watchlist-chart-popup-technical">
        <div class="company-chart-heading">
          <div><p class="section-label">ANALIZA TECHNICZNA</p><h3>Wskaźniki</h3></div>
        </div>
        <div id="watchlist-chart-popup-technical" class="company-technical-grid"></div>
      </section>
    </section>
  `;
  document.body.appendChild(modal);

  modal.querySelector("#watchlist-chart-popup-close")?.addEventListener("click", closePopup);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) closePopup();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !modal.hidden) closePopup();
  });
  return modal;
}

function closePopup() {
  const modal = document.getElementById("watchlist-chart-popup");
  if (modal) modal.hidden = true;
  activeInstrument = null;
}

function renderWatchlistSummary(item) {
  const root = document.getElementById("watchlist-chart-popup-watchlist");
  if (!root) return;
  const currency = item?.currency || "PLN";
  const fields = [
    ["Kurs", money(item?.current_price, currency)],
    ["Zmiana", percent(item?.change_pct)],
    ["Kup 1", money(item?.buy1, currency)],
    ["Kup 2", money(item?.buy2, currency)],
    ["Kup 3", money(item?.buy3, currency)],
    ["Stop", money(item?.stop_loss, currency)],
    ["Target", money(item?.take_profit, currency)],
    ["Fair Value", money(item?.fair_value, currency)],
    ["Margines", percent(item?.margin_of_safety_pct)],
    ["Dywidenda", percent(item?.dividend_yield)],
    ["Sygnał", String(item?.signal || "—")],
    ["Grupa", String(item?.group_name || "—")],
  ];
  root.innerHTML = fields.map(([label, value]) =>
    `<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`
  ).join("");
}

function renderCompanyData(data) {
  const stats = data?.statistics || {};
  const tech = data?.technical || {};
  const currency = data?.currency || activeInstrument?.currency || "PLN";

  const statsRoot = document.getElementById("watchlist-chart-popup-stats");
  if (statsRoot) {
    statsRoot.innerHTML = [
      ["Kurs początkowy", money(stats.start_price, currency)],
      ["Kurs aktualny", money(stats.current_price, currency)],
      ["Zmiana w okresie", percent(stats.change_pct)],
      ["Minimum", money(stats.minimum, currency)],
      ["Maksimum", money(stats.maximum, currency)],
      ["Sesje", stats.observations ?? "—"],
    ].map(([label, value]) =>
      `<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`
    ).join("");
  }

  const technicalRoot = document.getElementById("watchlist-chart-popup-technical");
  if (technicalRoot) {
    const supports = Array.isArray(tech.supports) ? tech.supports.map((v) => num(v)?.toFixed(2)).filter(Boolean).join(", ") : "";
    const resistances = Array.isArray(tech.resistances) ? tech.resistances.map((v) => num(v)?.toFixed(2)).filter(Boolean).join(", ") : "";
    technicalRoot.innerHTML = [
      ["Trend", tech.trend || "—"],
      ["EMA20", money(tech.ema20, currency)],
      ["EMA50", money(tech.ema50, currency)],
      ["EMA200", money(tech.ema200, currency)],
      ["RSI14", num(tech.rsi)?.toFixed(1) ?? "—"],
      ["MACD", num(tech.macd)?.toFixed(3) ?? "—"],
      ["ATR14", num(tech.atr)?.toFixed(2) ?? "—"],
      ["Wsparcia", supports || "—"],
      ["Opory", resistances || "—"],
    ].map(([label, value]) =>
      `<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`
    ).join("");
  }

  const chartRoot = document.getElementById("watchlist-chart-popup-chart");
  if (chartRoot) renderChart(chartRoot, data);
}

async function loadPeriod(period) {
  if (!activeInstrument) return;
  const periods = document.getElementById("watchlist-chart-popup-periods");
  periods?.querySelectorAll("[data-watchlist-chart-period]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.watchlistChartPeriod === period);
  });

  const message = document.getElementById("watchlist-chart-popup-message");
  if (message) {
    message.textContent = "Pobieranie historii kursu…";
    message.className = "automation-message automation-message-pending";
  }

  try {
    const data = await loadWatchlistLocalHistory(
      activeInstrument.market,
      activeInstrument.ticker,
      period,
    );
    renderCompanyData(data);
    if (message) {
      message.textContent = `${data.market}:${data.ticker} · ${String(data.period || period).toUpperCase()} · ${data.source || "historia kursu"}`;
      message.className = "automation-message automation-message-success";
    }
  } catch (error) {
    const chart = document.getElementById("watchlist-chart-popup-chart");
    if (chart) chart.innerHTML = `<p class="empty-state">${esc(error?.message || "Nie udało się pobrać historii kursu.")}</p>`;
    if (message) {
      message.textContent = error?.message || "Nie udało się pobrać historii kursu.";
      message.className = "automation-message automation-message-error";
    }
  }
}

async function openPopup(market, ticker) {
  const modal = ensureModal();
  modal.hidden = false;

  const title = document.getElementById("watchlist-chart-popup-title");
  const identity = document.getElementById("watchlist-chart-popup-identity");
  const chart = document.getElementById("watchlist-chart-popup-chart");
  const stats = document.getElementById("watchlist-chart-popup-stats");
  const technical = document.getElementById("watchlist-chart-popup-technical");

  if (chart) chart.innerHTML = '<p class="empty-state">Pobieranie historii kursu…</p>';
  if (stats) stats.innerHTML = "";
  if (technical) technical.innerHTML = "";

  try {
    const items = await getWatchlistItems();
    const item = items.find((row) =>
      String(row.market || "").toUpperCase() === String(market).toUpperCase()
      && String(row.ticker || "").toUpperCase() === String(ticker).toUpperCase()
    ) || { market, ticker };

    activeInstrument = item;
    if (title) title.textContent = `${item.ticker} · ${item.name || item.ticker}`;
    if (identity) {
      identity.textContent = [
        item.market,
        item.sector,
        item.index_name,
        item.quote_time ? `notowanie ${item.quote_time}` : "",
      ].filter(Boolean).join(" · ");
    }
    renderWatchlistSummary(item);

    const periods = getCompanyCardPeriods();
    const periodRoot = document.getElementById("watchlist-chart-popup-periods");
    const defaultPeriod = periods.some(([key]) => key === "6m")
      ? "6m"
      : (periods[0]?.[0] || "6m");

    if (periodRoot) {
      periodRoot.innerHTML = periods.map(([key, label]) =>
        `<button type="button" class="button button-secondary company-period"
                 data-watchlist-chart-period="${esc(key)}">${esc(label)}</button>`
      ).join("");
      periodRoot.querySelectorAll("[data-watchlist-chart-period]").forEach((button) => {
        button.addEventListener("click", () => loadPeriod(button.dataset.watchlistChartPeriod));
      });
    }
    await loadPeriod(defaultPeriod);
  } catch (error) {
    const message = document.getElementById("watchlist-chart-popup-message");
    if (message) {
      message.textContent = error?.message || "Nie udało się otworzyć wykresu.";
      message.className = "automation-message automation-message-error";
    }
  }
}

function bindWatchlist() {
  const body = document.getElementById("watchlist-items-body");
  if (!body || body.dataset.chartPopupBound === "1") return;
  body.dataset.chartPopupBound = "1";

  body.addEventListener("click", (event) => {
    if (event.target.closest("[data-watchlist-edit]")) return;
    const cell = event.target.closest("td");
    const row = event.target.closest("tr");
    if (!cell || !row || cell.cellIndex > 1) return;

    const edit = row.querySelector("[data-watchlist-edit]");
    const key = String(edit?.dataset?.watchlistEdit || "");
    const sep = key.indexOf(":");
    if (sep < 1) return;
    const market = key.slice(0, sep);
    const ticker = key.slice(sep + 1);
    if (!market || !ticker) return;
    openPopup(market, ticker);
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bindWatchlist, { once: true });
} else {
  bindWatchlist();
}

// WEB_WATCHLIST_CHART_POPUP_FOUNDATION
