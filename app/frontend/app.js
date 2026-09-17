import { renderCompositeRating, renderCompositeRatingError } from "./composite_rating.js";
import { renderCompositeRatingRanking, renderCompositeRatingRankingError } from "./composite_rating_ranking.js";
import { getCompositeRatingPriorities } from "./api.js";
import { renderCompositeRatingPriorities, renderCompositeRatingPrioritiesError } from "./composite_rating_priorities.js";
import { UserManagementView } from "./users.js";
import { AuthView } from "./auth.js";
import { ensureWebFirstAdmin } from "./first_admin_web.js";
import { getCompositeRating, getCashReserveSetting, saveCashReserveSetting, getCompositeRatingRanking, getPortfolioFinancialHealth, getFinancialHealth, getAIAdvisor, getCurrentUser, getFinancialGrowthSummary, getFinancialGrowthHistory, getFinancialGrowthUniverse, getFinancialRatiosLatest, getFinancialRatiosHistory, getFinancialRatiosUniverse, getFinancialStatementsStatus, getFinancialStatements, getFinancialStatementImportStatus, getFinancialStatementImportHistory, importFinancialStatementsOne, importFinancialStatementsUniverse, importFinancialStatementsCoverageBatch, getMarketIntelligenceStatus, getFundamentals, refreshFundamental, refreshAllFundamentals, getMarketIntelligenceUniverse, addMarketIntelligenceUniverse, updateMarketIntelligenceUniverse, deleteMarketIntelligenceUniverse, importMarketIntelligenceUniverse, getMarketIntelligenceGroups, calculateComparableValuation, calculateDCF, getFairValueProposals, createFairValueProposal, createFairValueBatch, reviewFairValueProposal, getFairValueHistory, getMarketDataStatus, getMarketDataQuotes, refreshMarketData, getScannerProfiles, getScannerResults, runScanner, getDecisionCenter, getOrders, getPortfolio, getTransactions, getWatchlist, getWatchlistFilters,
  updateWatchlistLevels, getWebDashboardSummary, getDashboardEvents, importXTBFile, previewXTBImport,
  getAutomationStatus, runAutomationFullUpdate, login, logout } from "./api.js";
import { OrdersView } from "./orders.js";
import { TransactionsView } from "./transactions.js";
import { PortfolioView } from "./portfolio.js";
import { RealtimeClient } from "./websocket.js";
import { WatchlistView } from "./watchlist.js";
import { DecisionCenterView } from "./decision_center.js";
import { getCompositeActionQueue } from "./api.js";
import { importCompositeFinancialCoverage } from "./api.js";
import { renderCompositeActionQueue, renderCompositeActionQueueError } from "./composite_action_queue.js";
import { getCompositeDecisionDetails, getCompositeDecisionHistory, recordCompositeDecisionRecheck } from "./api.js";
import { renderCompositeDecisionDetails, renderCompositeDecisionDetailsError } from "./composite_decision_details.js";
import { renderDecisionEvidence } from "./decision_evidence_view.js";
import { AIAdvisorView } from "./ai_advisor.js";
import { XTBImportView } from "./xtb_import.js";
import { AutomationView } from "./automation.js";
import { MarketDataView } from "./market_data.js";
import { ScannerView } from "./scanner.js";
import { MarketIntelligenceView } from "./market_intelligence.js";
import { FinancialStatementsView } from "./financial_statements.js";
import { FinancialHealthView } from "./financial_health.js";
import { PortfolioFinancialHealthView } from "./portfolio_financial_health.js";
import { CashReserveSettingsView } from "./cash_reserve_settings.js";

const REFRESHABLE_EVENTS = new Set([
  "task.queued", "task.started", "task.finished",
  "orders.created", "orders.updated", "orders.executed", "orders.cancelled", "orders.deleted",
  "portfolio.updated", "portfolio.imported", "quotes.updated", "scanner.finished", "fundamentals.updated", "fair_value.proposed", "fair_value.reviewed", "fair_value.batch_finished",
]);

// Compatibility marker retained for regression tests and cached clients from RC1.6.0d.1.
const LEGACY_FRONTEND_VERSIONS = Object.freeze(["RC1.6.0d.1"]);

const state = {
  version: "5.0 RC1",
  loading: false,
  refreshInFlight: false,
  user: null,
  dashboard: null,
  ordersData: null,
  transactionsData: null,
  portfolio: null,
  watchlist: null,
  watchlistFilters: null,
  decisionCenter: null,
  aiAdvisor: null,
  error: null,
  realtimeConnected: false,
  dashboardEvents: [],
  dashboardReports: null,
  recentEvents: [],
  refreshTimer: null,
};

const el = (id) => document.querySelector(`#${id}`);
const status = el("connection-status");
const usersView = new UserManagementView(document);
const authView = new AuthView({
  documentRef: document,
  onLogin: async (credentials) => {
    const result = await login(credentials);
    state.user = result.user;
    authView.setUser(result.user);
    await usersView.setCurrentUser(result.user);
    authView.hideLogin();
    state.error = null;
    realtime.connect();
    await loadDashboard();
  },
  onLogout: async () => {
    await logout();
    realtime.disconnect();
    state.user = null;
    state.dashboard = null;
    state.ordersData = null;
    state.transactionsData = null;
    state.portfolio = null;
    state.watchlist = null;
    state.watchlistFilters = null;
    state.decisionCenter = null;
    state.aiAdvisor = null;
    authView.setUser(null);
    await usersView.setCurrentUser(null);
    authView.showLogin("Sesja została zakończona.");
    setStatus("Wymagane logowanie", "warning");
    render();
  },
});
const ordersView = new OrdersView(document);
const transactionsView = new TransactionsView(document);
const portfolioView = new PortfolioView(document);
const portfolioFinancialHealthView = new PortfolioFinancialHealthView(document, { getPortfolioFinancialHealth });
const cashReserveSettingsView = new CashReserveSettingsView(document, { getCashReserveSetting, saveCashReserveSetting });
const watchlistView = new WatchlistView(document);
watchlistView.configure({
  updateLevels: updateWatchlistLevels,
});
const decisionCenterView = new DecisionCenterView(document);
const aiAdvisorView = new AIAdvisorView(document);
const xtbImportView = new XTBImportView(document, {
  preview: previewXTBImport,
  importFile: importXTBFile,
  onImported: async () => {
    state.portfolio = null;
    state.transactionsData = null;
    await loadDashboard();
  },
});
const scannerView = new ScannerView(document, { getProfiles: getScannerProfiles, getResults: getScannerResults, run: runScanner });
const automationView = new AutomationView(document, {
  getStatus: getAutomationStatus,
  runFullUpdate: runAutomationFullUpdate,
  onUpdated: async () => {
    await loadDashboard();
    await marketDataView.loadStatus();
  },
});

const marketIntelligenceView = new MarketIntelligenceView(document, { getStatus: getMarketIntelligenceStatus, getFundamentals, refreshOne: refreshFundamental, refreshAll: refreshAllFundamentals, listFairValue: getFairValueProposals, createFairValue: createFairValueProposal, createBatch: createFairValueBatch, review: reviewFairValueProposal, history: getFairValueHistory, getUniverse:getMarketIntelligenceUniverse, addUniverse:addMarketIntelligenceUniverse, updateUniverse:updateMarketIntelligenceUniverse, deleteUniverse:deleteMarketIntelligenceUniverse, importUniverse:importMarketIntelligenceUniverse, getGroups:getMarketIntelligenceGroups });
const financialStatementsView = new FinancialStatementsView(document, { getStatus: getFinancialStatementsStatus, getStatements: getFinancialStatements, getImportStatus: getFinancialStatementImportStatus, getImportHistory: getFinancialStatementImportHistory, importOne: importFinancialStatementsOne, importUniverse: importFinancialStatementsUniverse, importCoverage: importFinancialStatementsCoverageBatch, getRatiosLatest: getFinancialRatiosLatest, getRatiosHistory: getFinancialRatiosHistory, getRatiosUniverse: getFinancialRatiosUniverse, getGrowthSummary: getFinancialGrowthSummary, getGrowthHistory: getFinancialGrowthHistory, getGrowthUniverse: getFinancialGrowthUniverse , calculateDCF , calculateComparableValuation });
const financialHealthView = new FinancialHealthView(document, { getFinancialHealth });

const marketDataView = new MarketDataView(document, {
  getStatus: getMarketDataStatus,
  getQuotes: getMarketDataQuotes,
  refresh: refreshMarketData,
});
document.querySelector(`[data-view-target="market-intelligence-view"]`)?.addEventListener("click", () => marketIntelligenceView.load());
document.querySelector(`[data-view-target="financial-statements-view"]`)?.addEventListener("click", () => financialStatementsView.load());
document.addEventListener("inwestor:market-data-updated", async () => {
  state.portfolio = null;
  state.watchlist = null;
  state.decisionCenter = null;
  state.aiAdvisor = null;
  await loadDashboard();
});



const DECISION_TREND_ACK_STORAGE_KEY = "inwestor.decisionTrendAcknowledgements.v1";
const DECISION_TREND_ACK_TTL_MS = 1000 * 60 * 60 * 24 * 90;
const DECISION_TREND_ACK_MAX_ITEMS = 200;


function normalizeDecisionTrendAcknowledgement(value) {
  if (typeof value === "string" && value) {
    return {
      fingerprint: value,
      acknowledged_at: 0,
      last_seen_at: Date.now(),
    };
  }
  if (!value || typeof value !== "object") return null;
  const fingerprint = String(value.fingerprint || "");
  if (!fingerprint) return null;
  const acknowledgedAt = Number(value.acknowledged_at || 0);
  const lastSeenAt = Number(value.last_seen_at || acknowledgedAt || Date.now());
  return {
    fingerprint,
    acknowledged_at: Number.isFinite(acknowledgedAt) ? acknowledgedAt : 0,
    last_seen_at: Number.isFinite(lastSeenAt) ? lastSeenAt : Date.now(),
  };
}

function cleanupDecisionTrendAcknowledgements(entries, now = Date.now()) {
  const normalized = [];
  for (const [key, rawValue] of entries) {
    const value = normalizeDecisionTrendAcknowledgement(rawValue);
    if (!key || !value) continue;
    const age = Math.max(0, now - Number(value.last_seen_at || 0));
    if (age > DECISION_TREND_ACK_TTL_MS) continue;
    normalized.push([key, value]);
  }
  normalized.sort((a, b) => Number(b[1].last_seen_at || 0) - Number(a[1].last_seen_at || 0));
  return new Map(normalized.slice(0, DECISION_TREND_ACK_MAX_ITEMS));
}

function loadDecisionTrendAcknowledgements() {
  try {
    const raw = window.localStorage?.getItem(DECISION_TREND_ACK_STORAGE_KEY);
    if (!raw) return new Map();
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return new Map();
    return cleanupDecisionTrendAcknowledgements(Object.entries(parsed));
  } catch (_error) {
    return new Map();
  }
}

function persistDecisionTrendAcknowledgements() {
  try {
    const cleaned = cleanupDecisionTrendAcknowledgements(decisionTrendAcknowledgements.entries());
    decisionTrendAcknowledgements.clear();
    for (const [key, value] of cleaned.entries()) decisionTrendAcknowledgements.set(key, value);
    const payload = Object.fromEntries(decisionTrendAcknowledgements.entries());
    window.localStorage?.setItem(DECISION_TREND_ACK_STORAGE_KEY, JSON.stringify(payload));
  } catch (_error) {
    // Persistence jest pomocnicza; brak localStorage nie może blokować Decision Center.
  }
}

const decisionTrendAcknowledgements = loadDecisionTrendAcknowledgements();

function decisionTrendAcknowledgementKey(root) {
  return String(root?.dataset?.decisionInstrument || root?.id || "decision-center");
}

function syncDecisionTrendAttentionState(root) {
  if (!root) return;
  const attention = root.querySelector("[data-decision-timeline-attention]");
  if (!attention) return;
  const fingerprint = String(attention.dataset.attentionFingerprint || "");
  const key = decisionTrendAcknowledgementKey(root);
  const stored = normalizeDecisionTrendAcknowledgement(decisionTrendAcknowledgements.get(key));
  const acknowledgedFingerprint = stored?.fingerprint || "";
  const acknowledged = Boolean(fingerprint) && acknowledgedFingerprint === fingerprint;
  if (acknowledged && stored) {
    stored.last_seen_at = Date.now();
    decisionTrendAcknowledgements.set(key, stored);
  }
  attention.dataset.attentionState = acknowledged ? "ACKNOWLEDGED" : "NEW";
  const status = attention.querySelector(".decision-timeline-attention__status");
  const button = attention.querySelector("[data-acknowledge-decision-trend]");
  if (status) status.textContent = acknowledged ? "ALERT PRZEJRZANY" : "WYMAGA UWAGI";
  if (button) {
    button.disabled = acknowledged;
    button.textContent = acknowledged ? "Przejrzany" : "Oznacz jako przejrzany";
  }
}

function acknowledgeDecisionTrendAlert(root, button) {
  const attention = button?.closest?.("[data-decision-timeline-attention]");
  if (!root || !attention) return;
  const fingerprint = String(attention.dataset.attentionFingerprint || "");
  if (!fingerprint) return;
  const now = Date.now();
  decisionTrendAcknowledgements.set(decisionTrendAcknowledgementKey(root), {
    fingerprint,
    acknowledged_at: now,
    last_seen_at: now,
  });
  persistDecisionTrendAcknowledgements();
  syncDecisionTrendAttentionState(root);
}

function money(value) {
  return new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN", maximumFractionDigits: 2 }).format(Number(value || 0));
}

function setStatus(text, kind) {
  if (!status) return;
  status.textContent = text;
  status.className = `status-pill status-${kind}`;
}

function eventDaysLabel(days) {
  const value = Number(days);
  if (!Number.isFinite(value)) return "";
  if (value === 0) return "DZISIAJ";
  if (value === 1) return "JUTRO";
  if (value > 1) return `za ${value} dni`;
  return `${Math.abs(value)} dni temu`;
}

function eventUrgencyLabel(urgency) {
  const value = String(urgency || "").trim().toUpperCase();
  if (!value) return "";
  const labels = { CRITICAL: "PILNE", HIGH: "WAŻNE", MEDIUM: "ŚREDNIE", LOW: "NISKIE" };
  return labels[value] || value;
}

function dashboardReportEsc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function dashboardReportDays(eventDate) {
  const text = String(eventDate || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return null;
  const target = new Date(`${text}T12:00:00`);
  const today = new Date();
  today.setHours(12, 0, 0, 0);
  return Math.round((target.getTime() - today.getTime()) / 86400000);
}

function dashboardReportDistance(days) {
  if (days === 0) return "dzisiaj";
  if (days === 1) return "jutro";
  if (days > 1) return `za ${days} dni`;
  return "";
}

function renderDashboardReportNotifications(mine) {
  const container = el("dashboard-report-notifications");
  if (!container) return;

  const notifications = [];
  const rows = Array.isArray(mine) ? mine : [];

  const upcoming = rows
    .filter((item) => {
      if (item?.missing_date || item?.has_publication) return false;
      const days = dashboardReportDays(item?.event_date);
      return days !== null && days >= 0 && days <= 3;
    })
    .sort((a, b) => String(a.event_date || "").localeCompare(String(b.event_date || "")));

  const freshResults = rows
    .filter((item) => {
      if ((!item?.has_publication && !item?.has_financial_statement) || item?.missing_date) return false;
      const days = dashboardReportDays(item?.event_date);
      return days !== null && days <= 0 && days >= -30;
    })
    .sort((a, b) => String(b.event_date || "").localeCompare(String(a.event_date || "")));

  for (const item of upcoming.slice(0, 3)) {
    const days = dashboardReportDays(item.event_date);
    const when = dashboardReportDistance(days) || item.event_date || "Brak terminu";
    notifications.push(`<article class="dashboard-report-notification dashboard-report-notification-upcoming">
      <span>RAPORT</span>
      <strong>${dashboardReportEsc(item.ticker || "—")} — ${dashboardReportEsc(when)}</strong>
      <small>Potwierdzony termin publikacji.</small>
    </article>`);
  }

  for (const item of freshResults.slice(0, 3)) {
    const period = item?.financial_statement?.period_end || "";
    notifications.push(`<article class="dashboard-report-notification dashboard-report-notification-results">
      <span>NOWE WYNIKI</span>
      <strong>${dashboardReportEsc(item.ticker || "—")} — ${item?.has_financial_statement ? "wyniki dostępne" : "raport opublikowany"}</strong>
      <small>${dashboardReportEsc(period ? `Okres ${period}` : (item?.published_at ? `Publikacja ${String(item.published_at).replace("T", " ").slice(0, 16)}` : "Sprawdź Centrum Raportów"))}</small>
    </article>`);
  }

  container.innerHTML = notifications.join("");
  container.hidden = notifications.length === 0;
}

function renderDashboardReports() {
  const container = el("dashboard-report-widget-body");
  if (!container) return;

  const payload = state.dashboardReports;
  if (!payload || !Array.isArray(payload.items)) {
    const notifications = el("dashboard-report-notifications");
    if (notifications) {
      notifications.innerHTML = "";
      notifications.hidden = true;
    }
    container.innerHTML = '<p class="muted">Ładowanie raportów…</p>';
    return;
  }

  const today = new Date().toISOString().slice(0, 10);
  const mine = payload.items.filter((item) => Boolean(item?.mine));
  renderDashboardReportNotifications(mine);

  const upcoming = mine
    .filter((item) => !item?.missing_date && !item?.has_publication && String(item?.event_date || "") >= today)
    .sort((a, b) => String(a.event_date || "").localeCompare(String(b.event_date || "")))
    .slice(0, 3);

  const recentResults = mine
    .filter((item) => {
      if ((!item?.has_publication && !item?.has_financial_statement) || item?.missing_date) return false;
      const days = dashboardReportDays(item?.event_date);
      return days !== null && days <= 0 && days >= -30;
    })
    .sort((a, b) => String(b.event_date || "").localeCompare(String(a.event_date || "")))
    .slice(0, 2);

  const rows = [];

  for (const item of upcoming) {
    const days = dashboardReportDays(item.event_date);
    const distance = dashboardReportDistance(days);
    rows.push(`<article class="dashboard-report-row dashboard-report-upcoming">
      <div><strong>${dashboardReportEsc(item.ticker || "—")}</strong><span>${dashboardReportEsc(item.company_name || item.ticker || "")}</span></div>
      <p><strong>${dashboardReportEsc(distance || item.event_date || "Brak terminu")}</strong><span>potwierdzony termin raportu</span></p>
    </article>`);
  }

  for (const item of recentResults) {
    const period = item?.financial_statement?.period_end || "";
    rows.push(`<article class="dashboard-report-row dashboard-report-result">
      <div><strong>${dashboardReportEsc(item.ticker || "—")}</strong><span>${dashboardReportEsc(item.company_name || item.ticker || "")}</span></div>
      <p><strong>${item?.has_financial_statement ? "Wyniki dostępne" : "Raport opublikowany"}</strong><span>${dashboardReportEsc(period ? `okres ${period}` : (item?.published_at ? `publikacja ${String(item.published_at).replace("T", " ").slice(0, 16)}` : "w Centrum Raportów"))}</span></p>
    </article>`);
  }

  if (!rows.length) {
    container.innerHTML = '<p class="muted">Brak najbliższych raportów lub świeżo dostępnych wyników dla spółek z Portfela i Watchlisty.</p>';
    return;
  }

  container.innerHTML = rows.join("");
}

function openDashboardReportCenter() {
  document.querySelector('[data-view-target="portfolio-view"]')?.click();
  window.setTimeout(() => {
    document.querySelector('[data-portfolio-subview="reports"]')?.click();
  }, 0);
}

function renderEvents() {
  const container = el("upcoming-investment-events");
  if (!container) return;
  const events = Array.isArray(state.dashboardEvents) ? state.dashboardEvents : [];
  if (events.length === 0) {
    container.innerHTML = '<p class="muted">Brak wydarzeń w najbliższym okresie.</p>';
    return;
  }
  container.innerHTML = events.map((event) => {
    const ticker = String(event.ticker || "—");
    const company = String(event.company_name || "").trim();
    const type = String(event.event_type || "Wydarzenie");
    const date = String(event.event_date || "");
    const days = eventDaysLabel(event.days);
    const marker = event.in_portfolio ? "💼" : "○";
    const urgency = eventUrgencyLabel(event.urgency);
    const subtitle = company && company !== ticker ? `${company} • ${type}` : type;
    return `<article class="event-row investment-event-row" data-event-urgency="${String(event.urgency || "").toUpperCase()}">
      <div class="investment-event-main"><strong>${marker} ${ticker} — ${days}</strong><span>${subtitle}</span></div>
      <div class="investment-event-meta"><span>${date}</span>${urgency ? `<span class="event-urgency">${urgency}</span>` : ""}</div>
    </article>`;
  }).join("");
}

function renderSessionEvents() {
  const container = el("recent-events");
  if (!container) return;
  if (state.recentEvents.length === 0) {
    container.innerHTML = '<p class="muted">Brak zdarzeń technicznych w tej sesji.</p>';
    return;
  }
  container.innerHTML = state.recentEvents.map((event) => {
    const name = event.payload?.event || event.type || "event";
    const createdAt = event.payload?.created_at || event.timestamp || "";
    return `<article class="event-row"><strong>${name}</strong><span>${createdAt}</span></article>`;
  }).join("");
}

function render() {
  const button = el("refresh-dashboard");
  if (button) {
    button.disabled = state.loading;
    button.textContent = state.loading ? "Odświeżanie…" : "Odśwież";
  }
  const errorBox = el("dashboard-error");
  if (errorBox) {
    errorBox.hidden = !state.error;
    errorBox.textContent = state.error || "";
  }
  el("realtime-state").textContent = state.realtimeConnected ? "Połączony" : "Rozłączony";
  el("frontend-version").textContent = state.version;

  if (state.dashboard) {
    const { backend, websocket, tasks, orders } = state.dashboard;
    el("backend-status").textContent = backend.status;
    el("backend-database").textContent = `${backend.database} · schema ${backend.schema_version}`;
    el("websocket-connections").textContent = `${websocket.connections} / ${websocket.limit}`;
    el("tasks-running").textContent = tasks.running;
    el("tasks-total").textContent = `${tasks.total} zapisanych`;
    el("orders-active").textContent = orders.active;
    el("orders-reserved").textContent = `${money(orders.reserved_total)} rezerwacji`;
  }

  if (state.ordersData) ordersView.setData(state.ordersData);
  if (state.transactionsData) transactionsView.setData(state.transactionsData);
  if (state.portfolio) portfolioView.setData(state.portfolio);
  if (state.watchlist) watchlistView.setData(state.watchlist, state.watchlistFilters);
  if (state.decisionCenter) decisionCenterView.setData(state.decisionCenter);
  aiAdvisorView.setData(state.aiAdvisor);
  renderEvents();
  renderDashboardReports();
  renderSessionEvents();
}

async function loadDashboard() {
  if (state.refreshInFlight) return;
  state.refreshInFlight = true;
  state.loading = true;
  state.error = null;
  render();

  const requests = [
    ["dashboard", getWebDashboardSummary()],
    ["dashboardEvents", getDashboardEvents().then((response) => Array.isArray(response?.items) ? response.items : [])],
    ["dashboardReports", fetch("/api/v1/portfolio/reports/calendar", { credentials: "same-origin", headers: { Accept: "application/json" } }).then(async (response) => {
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body?.detail || `HTTP ${response.status}`);
      return body;
    })],
    ["ordersData", getOrders()],
    ["transactionsData", getTransactions()],
    ["portfolio", getPortfolio()],
    ["watchlist", getWatchlist()],
    ["watchlistFilters", getWatchlistFilters()],
    ["decisionCenter", getDecisionCenter()],
    ["aiAdvisor", getAIAdvisor()],
  ];

  // RC1.17.0c FIX3 — progressive dashboard loading.
  // Każdy moduł aktualizuje ekran natychmiast po swojej odpowiedzi.
  // Wolny Dashboard / Decision Center / AI Advisor nie może blokować
  // szybkiego Portfela, Watchlisty, Zleceń ani Transakcji.
  // RC1.17.0c FIX4 — core-ready loading.
  // "Odświeżanie…" dotyczy tylko podstawowych danych potrzebnych do
  // natychmiastowej pracy użytkownika. Wolniejszy Dashboard/AI może
  // doładować się później, ale cały refresh pozostaje chroniony przed
  // uruchomieniem drugiej nakładającej się serii requestów.
  const coreRequestNames = new Set([
    "ordersData",
    "transactionsData",
    "portfolio",
  ]);
  const completedCore = new Set();

  const settledPromises = requests.map(([name, promise]) =>
    Promise.resolve(promise)
      .then((value) => {
        state[name] = value;

        if (coreRequestNames.has(name)) {
          completedCore.add(name);
          if (completedCore.size === coreRequestNames.size && state.loading) {
            state.loading = false;
          }
        }

        render();
        return { name, status: "fulfilled", value };
      })
      .catch((reason) => {
        if (coreRequestNames.has(name)) {
          completedCore.add(name);
          if (completedCore.size === coreRequestNames.size && state.loading) {
            state.loading = false;
          }
          render();
        }

        return {
          name,
          status: "rejected",
          reason,
        };
      }),
  );

  const progressiveResults = await Promise.all(settledPromises);

  const failures = progressiveResults
    .filter((result) => result.status === "rejected")
    .map((result) => ({
      result: {
        status: "rejected",
        reason: result.reason,
      },
      name: result.name,
    }));

  const successes = progressiveResults.filter(
    (result) => result.status === "fulfilled",
  ).length;

  if (failures.length === 0) {
    state.error = null;
    if (!state.realtimeConnected) {
      setStatus("REST online · WebSocket rozłączony", "warning");
    }
  } else {
    const unauthorized = failures.find(
      ({ result }) => result.reason?.status === 401,
    );

    if (unauthorized) {
      state.error = null;
      realtime.disconnect();
      authView.setUser(null);
      authView.showLogin("Sesja wygasła. Zaloguj się ponownie.");
      setStatus("Wymagane logowanie", "warning");
    } else {
      const messages = [
        ...new Set(
          failures.map(
            ({ result }) =>
              result.reason?.message ||
              "Nie udało się pobrać części danych.",
          ),
        ),
      ];
      state.error = messages.join(" ");
      setStatus(
        successes > 0
          ? "Część danych niedostępna"
          : "Backend niedostępny",
        successes > 0 ? "warning" : "offline",
      );
    }
  }

  state.loading = false;
  state.refreshInFlight = false;
  render();
  portfolioFinancialHealthView.load();
  cashReserveSettingsView.load();
}

function scheduleDashboardRefresh() {
  if (state.refreshTimer !== null) window.clearTimeout(state.refreshTimer);
  state.refreshTimer = window.setTimeout(() => {
    state.refreshTimer = null;
    loadDashboard();
  }, 120);
}

function rememberEvent(message) {
  state.recentEvents = [message, ...state.recentEvents].slice(0, 8);
}

function handleRealtimeMessage(message) {
  if (message.type === "system.connected") {
    state.realtimeConnected = true;
    setStatus("Realtime online", "online");
    scheduleDashboardRefresh();
    render();
    return;
  }
  if (message.type === "system.pong") return;
  if (message.type === "event") {
    rememberEvent(message);
    if (REFRESHABLE_EVENTS.has(message.payload?.event || "")) scheduleDashboardRefresh();
    render();
  }
}

const realtime = new RealtimeClient({
  onOpen: () => setStatus("WebSocket połączony", "online"),
  onClose: () => {
    state.realtimeConnected = false;
    setStatus("Ponowne łączenie…", "pending");
    render();
  },
  onMessage: handleRealtimeMessage,
  onError: () => {
    if (!state.realtimeConnected) setStatus("Błąd WebSocket", "warning");
  },
});


async function loadCompositeActionQueue() {
  const root = document.getElementById("composite-action-queue-result");
  if (!root) return;

  const market = document.getElementById("composite-action-queue-market")?.value || "";
  const minCoveragePct = Number(
    document.getElementById("composite-action-queue-coverage")?.value || 75
  );
  const limit = Number(
    document.getElementById("composite-action-queue-limit")?.value || 25
  );

  root.textContent = "Budowanie Composite Action Queue…";

  try {
    const data = await getCompositeActionQueue({
      market,
      limit,
      minCoveragePct,
      includeAvoid: false,
    });
    renderCompositeActionQueue(root, data);
  } catch (error) {
    renderCompositeActionQueueError(root, error?.message);
  }
}

function initCompositeActionQueue() {
  const button = document.getElementById("composite-action-queue-refresh");
  if (!button || button.dataset.bound === "true") return;
  button.dataset.bound = "true";
  button.addEventListener("click", loadCompositeActionQueue);

  document.querySelector(
    '[data-view-target="decision-center-view"]'
  )?.addEventListener("click", loadCompositeActionQueue);
}


function normalizeCompositeTicker(value) {
  return String(value || "").trim().toUpperCase().replace(/\s+/g, "");
}

async function loadCompositeDecisionDetailsFromSearch() {
  const marketInput = document.getElementById("composite-action-queue-search-market");
  const tickerInput = document.getElementById("composite-action-queue-search-ticker");
  const status = document.getElementById("composite-action-queue-search-status");
  const market = String(marketInput?.value || "GPW").trim().toUpperCase();
  const ticker = normalizeCompositeTicker(tickerInput?.value);
  if (!ticker) {
    if (status) status.textContent = "Wpisz ticker.";
    tickerInput?.focus();
    return;
  }
  if (tickerInput) tickerInput.value = ticker;
  if (status) status.textContent = `Ładowanie ${market}:${ticker}…`;
  await loadCompositeDecisionDetails(market, ticker);
  if (status) status.textContent = `Otwarto ${market}:${ticker}.`;
  document.getElementById("composite-decision-details-result")?.scrollIntoView?.({behavior:"smooth", block:"start"});
}

function initCompositeActionQueueTickerSearch() {
  const button = document.getElementById("composite-action-queue-search-submit");
  const tickerInput = document.getElementById("composite-action-queue-search-ticker");
  if (!button || !tickerInput || button.dataset.bound === "true") return;
  button.dataset.bound = "true";
  button.addEventListener("click", loadCompositeDecisionDetailsFromSearch);
  tickerInput.addEventListener("input", () => {
    const normalized = normalizeCompositeTicker(tickerInput.value);
    if (tickerInput.value !== normalized) tickerInput.value = normalized;
  });
  tickerInput.addEventListener("keydown", (event) => {
    if (event.key !== "Enter") return;
    event.preventDefault();
    loadCompositeDecisionDetailsFromSearch();
  });
}

function decisionRecheckOutcome(before, after) {
  const beforeAction = String(before?.priority_action || "WAIT").toUpperCase();
  const afterAction = String(after?.priority_action || "WAIT").toUpperCase();
  const beforeScore = Number(before?.score);
  const afterScore = Number(after?.score);
  const beforeConfidence = Number(before?.decision_confidence_score);
  const afterConfidence = Number(after?.decision_confidence_score);
  const beforeAlignment = String(before?.decision_confidence_valuation_alignment || "NEUTRAL").toUpperCase();
  const afterAlignment = String(after?.decision_confidence_valuation_alignment || "NEUTRAL").toUpperCase();
  const beforeFairValue = Number(before?.fair_value);
  const afterFairValue = Number(after?.fair_value);

  const changes = [];
  if (beforeAction !== afterAction) changes.push(`Decyzja: ${beforeAction} → ${afterAction}`);
  if (Number.isFinite(beforeScore) && Number.isFinite(afterScore) && Math.abs(afterScore - beforeScore) >= 0.1) {
    changes.push(`Score: ${beforeScore.toFixed(1)} → ${afterScore.toFixed(1)}`);
  }
  if (Number.isFinite(beforeConfidence) && Number.isFinite(afterConfidence) && Math.abs(afterConfidence - beforeConfidence) >= 0.1) {
    changes.push(`Confidence: ${beforeConfidence.toFixed(1)} → ${afterConfidence.toFixed(1)}`);
  }
  if (beforeAlignment !== afterAlignment) changes.push(`Fair Value Alignment: ${beforeAlignment} → ${afterAlignment}`);
  if (Number.isFinite(beforeFairValue) && Number.isFinite(afterFairValue) && Math.abs(afterFairValue - beforeFairValue) >= 0.01) {
    changes.push(`Fair Value: ${beforeFairValue.toFixed(2)} → ${afterFairValue.toFixed(2)}`);
  }

  return {
    changed: changes.length > 0,
    label: changes.length > 0 ? "DECYZJA ZMIENIONA PO ODŚWIEŻENIU" : "DECYZJA BEZ ZMIAN PO ODŚWIEŻENIU",
    changes,
  };
}

function decisionRefreshResultMessage(actionLabel, before, after) {
  const beforeFreshness = String(before?.decision_freshness_status || "PARTIAL").toUpperCase();
  const afterFreshness = String(after?.decision_freshness_status || "PARTIAL").toUpperCase();
  const beforeTrust = String(before?.decision_trust_status || "LIMITED").toUpperCase();
  const afterTrust = String(after?.decision_trust_status || "LIMITED").toUpperCase();
  const trusted = Boolean(after?.decision_trusted_for_action);
  const outcome = decisionRecheckOutcome(before, after);

  const changes = [];
  if (beforeFreshness !== afterFreshness) {
    changes.push(`Freshness: ${beforeFreshness} → ${afterFreshness}`);
  } else {
    changes.push(`Freshness: ${afterFreshness}`);
  }
  if (beforeTrust !== afterTrust) {
    changes.push(`Trust: ${beforeTrust} → ${afterTrust}`);
  } else {
    changes.push(`Trust: ${afterTrust}`);
  }
  changes.push(trusted ? "decyzja oparta na aktualnych danych" : "decyzja nadal wymaga weryfikacji świeżości");
  const outcomeDetails = outcome.changes.length ? ` · ${outcome.changes.join(" · ")}` : "";
  return `${actionLabel}: zakończono. ${changes.join(" · ")}. ${outcome.label}${outcomeDetails}.`;
}

function decisionRecheckPersistenceSnapshot(data) {
  return {
    priority_action: String(data?.priority_action || "WAIT"),
    score: Number.isFinite(Number(data?.score)) ? Number(data.score) : null,
    decision_confidence_score: Number.isFinite(Number(data?.decision_confidence_score)) ? Number(data.decision_confidence_score) : null,
    valuation_alignment: String(data?.decision_confidence_valuation_alignment || "NEUTRAL"),
    fair_value: Number.isFinite(Number(data?.fair_value)) ? Number(data.fair_value) : null,
    freshness_status: String(data?.decision_freshness_status || "PARTIAL"),
    trust_status: String(data?.decision_trust_status || "LIMITED"),
  };
}

async function reloadCompositeDecisionDetailsAfterRefresh(root, market, ticker, before, actionLabel, actionCode) {
  const data = await getCompositeDecisionDetails(market, ticker);
  const outcome = decisionRecheckOutcome(before, data);
  await recordCompositeDecisionRecheck(market, ticker, {
    action_code: actionCode || "REFRESH",
    action_label: actionLabel,
    changed: outcome.changed,
    before: decisionRecheckPersistenceSnapshot(before),
    after: decisionRecheckPersistenceSnapshot(data),
    changes: outcome.changes,
  });
  const history = await getCompositeDecisionHistory(market, ticker, 20);
  renderCompositeDecisionDetails(root, data, history);
  renderDecisionEvidence(root, data);
  const nextStatus = root.querySelector("[data-refresh-action-status]");
  if (nextStatus) {
    nextStatus.textContent = decisionRefreshResultMessage(actionLabel, before, data);
    nextStatus.dataset.state = "success";
  }
  root.dataset.refreshState = "success";
  root.setAttribute("aria-busy", "false");
  bindDecisionRefreshActions(root, data);
  return data;
}

function bindDecisionRefreshActions(root, data) {
  if (!root) return;
  const market = String(data?.market || "").trim().toUpperCase();
  const ticker = String(data?.ticker || "").trim().toUpperCase();
  const buttons = root.querySelectorAll("[data-refresh-action]");
  const status = root.querySelector("[data-refresh-action-status]");

  buttons.forEach((button) => {
    if (button.dataset.bound === "true") return;
    button.dataset.bound = "true";
    button.addEventListener("click", async () => {
      const action = String(button.dataset.refreshAction || "").trim().toUpperCase();
      const actionLabel = String(button.textContent || "Odśwież dane").trim();
      if (root.dataset.refreshState === "running") return;
      root.dataset.refreshState = "running";
      root.setAttribute("aria-busy", "true");
      buttons.forEach((item) => { item.disabled = true; });
      if (status) {
        status.textContent = `${actionLabel}…`;
        status.dataset.state = "running";
      }
      try {
        if (action === "REFRESH_MARKET_DATA") {
          const scope = market === "GPW" || market === "USA" ? market : "ALL";
          await refreshMarketData(scope);
        } else if (action === "REFRESH_FUNDAMENTALS") {
          await refreshFundamental(market, ticker);
        } else if (action === "RECALCULATE_FAIR_VALUE") {
          await createFairValueProposal(market, ticker);
        } else {
          throw new Error("Nieobsługiwana akcja odświeżania decyzji.");
        }
        if (status) {
          status.textContent = "Dane odświeżone. Ponowna ocena decyzji…";
          status.dataset.state = "running";
        }
        await reloadCompositeDecisionDetailsAfterRefresh(root, market, ticker, data, actionLabel, action);
      } catch (error) {
        root.dataset.refreshState = "error";
        root.setAttribute("aria-busy", "false");
        if (status) {
          status.textContent = error?.message || "Nie udało się odświeżyć danych.";
          status.dataset.state = "error";
        }
        buttons.forEach((item) => { item.disabled = false; });
      }
    });
  });
}

async function loadCompositeDecisionDetails(market, ticker) {
  const root = document.getElementById("composite-decision-details-result");
  if (!root) return;

  root.textContent = `Ładowanie szczegółów ${market}:${ticker}…`;

  try {
    const [data, history] = await Promise.all([
      getCompositeDecisionDetails(market, ticker),
      getCompositeDecisionHistory(market, ticker, 20),
    ]);
    renderCompositeDecisionDetails(root, data, history);
    renderDecisionEvidence(root, data);
    bindDecisionRefreshActions(root, data);
  } catch (error) {
    renderCompositeDecisionDetailsError(root, error?.message);
  }
}

function initCompositeDecisionDetails() {
  const queueRoot = document.getElementById("composite-action-queue-result");
  if (!queueRoot || queueRoot.dataset.detailsBound === "true") return;
  queueRoot.dataset.detailsBound = "true";

  const openRow = (target) => {
    const row = target.closest?.(".action-queue__row");
    if (!row) return;
    const market = row.dataset.market;
    const ticker = row.dataset.ticker;
    if (market && ticker) loadCompositeDecisionDetails(market, ticker);
  };

  queueRoot.addEventListener("click", (event) => openRow(event.target));
  queueRoot.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      openRow(event.target);
    }
  });
}

async function bootstrap() {
  setStatus("Sprawdzanie sesji…", "pending");
  try {
    await ensureWebFirstAdmin();
    const user = await getCurrentUser();
    state.user = user;
    authView.setUser(user);
    await usersView.setCurrentUser(user);
    authView.hideLogin();
    realtime.connect();
    await loadDashboard();
  } catch (error) {
    if (error?.status === 401) {
      authView.setUser(null);
      authView.showLogin();
      setStatus("Wymagane logowanie", "warning");
      render();
      return;
    }
    state.error = error?.message || "Nie udało się sprawdzić sesji.";
    setStatus("Backend niedostępny", "offline");
    render();
  }
}

function activateView(targetId) {
  document.querySelectorAll(".app-view").forEach((view) => { view.hidden = view.id !== targetId; });
  document.querySelectorAll("[data-view-target]").forEach((button) => button.classList.toggle("is-active", button.dataset.viewTarget === targetId));
}

document.querySelectorAll("[data-view-target]").forEach((button) => button.addEventListener("click", () => { activateView(button.dataset.viewTarget); if (button.dataset.viewTarget === "market-data-view") marketDataView.load(); if (button.dataset.viewTarget === "automation-view") automationView.loadStatus(); if (button.dataset.viewTarget === "scanner-view") scannerView.load(); }));
el("dashboard-report-open")?.addEventListener("click", openDashboardReportCenter);
el("refresh-dashboard")?.addEventListener("click", loadDashboard);
window.addEventListener("beforeunload", () => realtime.disconnect());
document.documentElement.dataset.inwestorFrontend = "ready";
bootstrap();

export { REFRESHABLE_EVENTS, portfolioFinancialHealthView, scannerView, marketDataView, aiAdvisorView, authView, bootstrap, decisionCenterView, ordersView, transactionsView, activateView, handleRealtimeMessage, loadDashboard, portfolioView, realtime, scheduleDashboardRefresh, state, watchlistView };



function setCompositeRatingImportMessage(root, text, error = false) {
  const node = root?.querySelector("#composite-rating-import-message");
  if (!node) return;
  node.textContent = text || "";
  node.hidden = !text;
  node.className = error
    ? "composite-rating__import-message is-error"
    : "composite-rating__import-message";
}

function bindCompositeRatingFinancialRefresh(root, market, ticker) {
  const button = root?.querySelector("#composite-rating-import-financials");
  if (!button) return;

  button.addEventListener("click", async () => {
    button.disabled = true;
    setCompositeRatingImportMessage(
      root,
      `Pobieranie sprawozdań finansowych dla ${market}:${ticker}…`
    );

    try {
      const imported = await importFinancialStatementsOne(market, ticker);

      if (imported?.status === "ERROR") {
        setCompositeRatingImportMessage(
          root,
          `Import nie powiódł się: ${imported.error || "błąd dostawcy danych"}.`,
          true
        );
        return;
      }

      const saved = Number(imported?.saved_count || 0);
      const skipped = Number(imported?.skipped_count || 0);

      setCompositeRatingImportMessage(
        root,
        saved > 0
          ? `Zapisano ${saved} raportów, pominięto ${skipped}. Ponowne liczenie Composite Rating…`
          : `Dostawca nie zapisał nowych raportów (pominięto ${skipped}). Ponawiam diagnostykę…`
      );

      const refreshed = await getCompositeRating(market, ticker);
      renderCompositeRating(root, refreshed);
      bindCompositeRatingFinancialRefresh(root, market, ticker);

      const currentMessage = root.querySelector("#composite-rating-import-message");
      if (currentMessage) {
        currentMessage.hidden = false;
        currentMessage.textContent = saved > 0
          ? `Dane finansowe zaktualizowane: zapisano ${saved} raportów.`
          : "Nie zapisano nowych raportów. Sprawdź sekcję „Dlaczego brakuje danych?” oraz historię importu Financial Statements.";
      }
    } catch (error) {
      setCompositeRatingImportMessage(
        root,
        error?.message || `Nie udało się pobrać danych dla ${market}:${ticker}.`,
        true
      );
    } finally {
      const currentButton = root?.querySelector("#composite-rating-import-financials");
      if (currentButton) currentButton.disabled = false;
    }
  });
}

async function loadCompositeRating() {
  const marketInput = document.getElementById("composite-rating-market");
  const tickerInput = document.getElementById("composite-rating-ticker");
  const resultRoot = document.getElementById("composite-rating-result");
  if (!marketInput || !tickerInput || !resultRoot) return;

  const market = marketInput.value.trim().toUpperCase();
  const ticker = tickerInput.value.trim().toUpperCase();
  if (!market || !ticker) {
    renderCompositeRatingError(resultRoot, "Podaj rynek i ticker.");
    return;
  }

  resultRoot.innerHTML = '<div class="composite-rating__empty">Liczenie Composite Rating…</div>';
  try {
    const data = await getCompositeRating(market, ticker);
    renderCompositeRating(resultRoot, data);
    bindCompositeRatingFinancialRefresh(resultRoot, market, ticker);
  } catch (error) {
    renderCompositeRatingError(resultRoot, error?.message);
  }
}



// RC1.8.0k compatibility marker: maxBatches = 4
// RC1.8.0l intentionally has NO four-batch execution cap; the automation
// continues until the selected market pass is complete or only deferred
// retries remain.
async function fillCompositeFinancialCoverage() {
  const button = document.getElementById("composite-coverage-fill");
  const statusRoot = document.getElementById("composite-coverage-status");
  const market = document.getElementById("composite-ranking-market")?.value || "";
  const batchSize = Number(document.getElementById("composite-coverage-batch-size")?.value || 25);

  if (!market) {
    if (statusRoot) {
      statusRoot.hidden = false;
      statusRoot.textContent = "Wybierz konkretny rynek (GPW, USA lub XETRA).";
    }
    return;
  }

  if (button) {
    button.disabled = true;
    button.dataset.running = "true";
    button.textContent = "Uzupełnianie coverage…";
  }
  if (statusRoot) statusRoot.hidden = false;

  let processedTotal = 0;
  let savedTotal = 0;
  let failedTotal = 0;
  let batchNumber = 0;
  let lastRemaining = null;
  let stagnantBatches = 0;
  const maxBatches = 1000;

  try {
    while (batchNumber < maxBatches) {
      batchNumber += 1;
      const result = await importCompositeFinancialCoverage({
        market,
        limit: batchSize,
        minAnnualReports: 2,
        skipRecentHours: 24,
      });

      const processed = Number(result.processed || 0);
      const saved = Number(result.saved_count || 0);
      const failed = Number(result.failed || 0);
      const remaining = Number(result.remaining || 0);
      const covered = Number(result.covered_targets || 0);
      const eligible = Number(result.eligible_targets || 0);
      const recent = Number(result.recently_checked || 0);
      const deferred = Number(result.retry_deferred || 0);
      const coveragePct = Number(result.coverage_pct || 0);

      processedTotal += processed;
      savedTotal += saved;
      failedTotal += failed;

      if (statusRoot) {
        statusRoot.textContent =
          `${market} ${covered}/${eligible} (${coveragePct.toFixed(1)}%) · ` +
          `batch ${batchNumber} · sprawdzono ${processedTotal} · ` +
          `zapisano ${savedTotal} raportów · błędy ${failedTotal} · ` +
          `cooldown OK ${recent} · retry ${deferred} · pozostało ${remaining}`;
      }

      if (remaining <= 0 || processed <= 0) break;

      if (lastRemaining !== null && remaining >= lastRemaining && saved <= 0) {
        stagnantBatches += 1;
      } else {
        stagnantBatches = 0;
      }
      lastRemaining = remaining;

      // Provider errors must not create an endless browser loop.
      if (stagnantBatches >= 2) {
        if (statusRoot) {
          statusRoot.textContent += " · Automatyzacja zatrzymana: brak postępu w kolejnych batchach.";
        }
        break;
      }
    }

    await loadCompositeRatingRanking();
    await loadCompositeRatingPriorities();

    if (statusRoot && batchNumber >= maxBatches) {
      statusRoot.textContent += " · Osiągnięto limit bezpieczeństwa batchy.";
    } else if (statusRoot) {
      statusRoot.textContent += " · Ranking i Priorytety odświeżone automatycznie.";
    }
  } catch (error) {
    if (statusRoot) {
      statusRoot.textContent = error?.message || "Nie udało się automatycznie uzupełnić coverage.";
    }
  } finally {
    if (button) {
      button.disabled = false;
      button.dataset.running = "false";
      button.textContent = "Automatycznie uzupełnij coverage";
    }
  }
}

function initCompositeFinancialCoverage() {
  const button = document.getElementById("composite-coverage-fill");
  if (!button || button.dataset.bound === "true") return;
  button.dataset.bound = "true";
  button.addEventListener("click", fillCompositeFinancialCoverage);
}


async function loadCompositeRatingRanking() {
  const root=document.getElementById("composite-rating-ranking-result"); if(!root)return;
  const market=document.getElementById("composite-ranking-market")?.value||"";
  const minCoveragePct=Number(document.getElementById("composite-ranking-coverage")?.value||75);
  const limit=Number(document.getElementById("composite-ranking-limit")?.value||50);
  root.textContent="Liczenie rankingu Composite Rating…";
  try { renderCompositeRatingRanking(root, await getCompositeRatingRanking({market,limit,minCoveragePct})); }
  catch(error){ renderCompositeRatingRankingError(root,error?.message); }
}
function initCompositeRatingRanking(){
  const button=document.getElementById("composite-ranking-refresh");
  if(button && button.dataset.bound!=="true"){button.dataset.bound="true";button.addEventListener("click",loadCompositeRatingRanking);}
}

async function loadCompositeRatingPriorities() {
  const root=document.getElementById("composite-rating-priority-result"); if(!root)return;
  const market=document.getElementById("composite-priority-market")?.value||"";
  const minCoveragePct=Number(document.getElementById("composite-priority-coverage")?.value||75);
  const limit=Number(document.getElementById("composite-priority-limit")?.value||50);
  root.textContent="Liczenie priorytetów Composite Rating…";
  try { renderCompositeRatingPriorities(root,await getCompositeRatingPriorities({market,limit,minCoveragePct})); }
  catch(error){ renderCompositeRatingPrioritiesError(root,error?.message); }
}
function initCompositeRatingPriorities() {
  const button=document.getElementById("composite-priority-refresh");
  if(!button||button.dataset.bound==="true")return;
  button.dataset.bound="true"; button.addEventListener("click",loadCompositeRatingPriorities);
}

function initCompositeRating() {
  const load = document.getElementById("composite-rating-load");
  const refresh = document.getElementById("composite-rating-refresh");
  const ticker = document.getElementById("composite-rating-ticker");
  if (!load) return;

  load.addEventListener("click", loadCompositeRating);
  refresh?.addEventListener("click", loadCompositeRating);
  ticker?.addEventListener("keydown", (event) => {
    if (event.key === "Enter") loadCompositeRating();
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initCompositeRating);
} else {
  initCompositeRating();
  initCompositeRatingRanking();
  initCompositeFinancialCoverage();
}

if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", initCompositeRatingPriorities); } else { initCompositeRatingPriorities(); }


if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initCompositeActionQueue);
  document.addEventListener("DOMContentLoaded", initCompositeActionQueueTickerSearch);
} else {
  initCompositeActionQueue();
  initCompositeActionQueueTickerSearch();
}


if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initCompositeDecisionDetails);
} else {
  initCompositeDecisionDetails();
}



function focusDecisionAttentionDetails(button) {
  const root =
    button?.closest?.("[data-decision-details]") ||
    button?.closest?.(".decision-details") ||
    button?.closest?.("#decision-details") ||
    document;

  const diagnostics = root.querySelector?.(".decision-details__diagnostics");
  if (diagnostics && "open" in diagnostics) diagnostics.open = true;

  const monitoringGroup =
    root.querySelector?.('[data-diagnostic-group="monitoring"]') ||
    root.querySelector?.(".decision-details__timeline")?.closest?.("details");
  if (monitoringGroup && "open" in monitoringGroup) monitoringGroup.open = true;

  const target =
    root.querySelector?.("[data-decision-timeline-alert]") ||
    root.querySelector?.("[data-unified-decision-history]");
  if (!target) return;

  target.classList.add("decision-attention-focus");
  target.scrollIntoView?.({ behavior: "smooth", block: "center" });
  window.setTimeout(() => target.classList.remove("decision-attention-focus"), 1800);
}


function openDailyActionInstrument(symbol, sourceElement = null) {
  const normalizedSymbol = String(symbol || "").trim().toUpperCase();
  if (!normalizedSymbol) return false;

  const event = new CustomEvent("inwestor:open-instrument", {
    bubbles: true,
    detail: {
      symbol: normalizedSymbol,
      source: "daily-action-ranking",
    },
  });

  (sourceElement || document).dispatchEvent(event);

  const escaped = typeof CSS !== "undefined" && CSS.escape
    ? CSS.escape(normalizedSymbol)
    : normalizedSymbol.replace(/["\\]/g, "\\$&");

  const selectors = [
    `[data-symbol="${escaped}"]`,
    `[data-ticker="${escaped}"]`,
    `[data-instrument="${escaped}"]`,
  ];

  for (const selector of selectors) {
    const target = document.querySelector(selector);
    if (!target || target === sourceElement) continue;

    target.scrollIntoView?.({ behavior: "smooth", block: "center" });
    target.classList?.add("daily-action-open-focus");
    window.setTimeout(() => target.classList?.remove("daily-action-open-focus"), 1600);
    target.click?.();
    return true;
  }

  return true;
}


const DAILY_ACTION_SOURCE_SELECTORS = {
  watchlist: [
    "#watchlist",
    "[data-view='watchlist']",
    "[data-section='watchlist']",
    ".watchlist",
  ],
  portfolio: [
    "#portfolio",
    "[data-view='portfolio']",
    "[data-section='portfolio']",
    ".portfolio",
  ],
  scanner: [
    "#scanner",
    "[data-view='scanner']",
    "[data-section='scanner']",
    ".scanner",
  ],
};

function collectDailyActionSourceRecordsFromDom(root) {
  if (!root?.querySelectorAll) return [];

  const records = [];
  const seen = new Set();

  for (const node of root.querySelectorAll(
    "[data-symbol], [data-ticker], [data-instrument]"
  )) {
    const symbol = String(
      node.dataset?.symbol ||
      node.dataset?.ticker ||
      node.dataset?.instrument ||
      ""
    ).trim().toUpperCase();

    if (!symbol || seen.has(symbol)) continue;

    const name = String(
      node.dataset?.name ||
      node.dataset?.instrumentName ||
      node.getAttribute?.("aria-label") ||
      ""
    ).trim();

    records.push({ symbol, name, history: [] });
    seen.add(symbol);
  }

  return records;
}

function emitDailyActionSourceRecords(source, records) {
  document.dispatchEvent(new CustomEvent(
    "inwestor:daily-action-source-records",
    {
      detail: {
        source,
        records: Array.isArray(records) ? records : [],
      },
    }
  ));
}

function refreshDailyActionSourceFeeds() {
  for (const [source, selectors] of Object.entries(DAILY_ACTION_SOURCE_SELECTORS)) {
    let root = null;

    for (const selector of selectors) {
      root = document.querySelector(selector);
      if (root) break;
    }

    if (!root) {
      emitDailyActionSourceRecords(source, []);
      continue;
    }

    emitDailyActionSourceRecords(
      source,
      collectDailyActionSourceRecordsFromDom(root)
    );
  }
}

let dailyActionSourceFeedScheduled = false;

function scheduleDailyActionSourceFeedRefresh() {
  if (dailyActionSourceFeedScheduled) return;
  dailyActionSourceFeedScheduled = true;

  window.requestAnimationFrame?.(() => {
    dailyActionSourceFeedScheduled = false;
    refreshDailyActionSourceFeeds();
  });
}

const dailyActionSourceFeedObserver = new MutationObserver(() => {
  scheduleDailyActionSourceFeedRefresh();
});

if (document?.body) {
  dailyActionSourceFeedObserver.observe(document.body, {
    childList: true,
    subtree: true,
  });

  scheduleDailyActionSourceFeedRefresh();
}


function resolveDailyActionReadinessFocusTarget() {
  return (
    document.querySelector('[data-gap-level="NONE"]') ||
    document.querySelector('[data-gap-level="PARTIAL"]') ||
    document.querySelector('[data-coverage-trust="LOW"]') ||
    document.querySelector("[data-daily-action-readiness]")
  );
}

function readinessFocusGuidanceForTarget(target) {
  const gapLevel = String(target?.dataset?.gapLevel || "").toUpperCase();
  const trustLevel = String(target?.dataset?.coverageTrust || "").toUpperCase();

  if (gapLevel === "NONE") {
    return {
      level: "NONE",
      label: "BRAK HISTORII",
      message: "Otwórz instrument i sprawdź szczegóły decyzji oraz historię przed interpretacją rankingu.",
    };
  }

  if (gapLevel === "PARTIAL") {
    return {
      level: "PARTIAL",
      label: "CZĘŚCIOWA HISTORIA",
      message: "Zweryfikuj starsze wpisy i świeżość danych, zanim uznasz ranking za kompletny.",
    };
  }

  if (trustLevel === "LOW") {
    return {
      level: "LOW_TRUST",
      label: "NISKI TRUST",
      message: "Potraktuj ranking ostrożnie i sprawdź pokrycie danych oraz braki historii.",
    };
  }

  return {
    level: "GENERAL",
    label: "GOTOWOŚĆ DANYCH",
    message: "Sprawdź podsumowanie gotowości i wyjaśnienie jakości danych.",
  };
}

function attachReadinessFocusGuidance(target) {
  if (!target) return null;

  const guidance = readinessFocusGuidanceForTarget(target);
  const existing = target.querySelector?.("[data-readiness-focus-guidance]");
  if (existing) existing.remove();

  const node = document.createElement("div");
  node.className = "daily-action-readiness-focus-guidance";
  node.dataset.readinessFocusGuidance = guidance.level;
  node.innerHTML = `<strong>${guidance.label}</strong><span>${guidance.message}</span>`;
  target.append?.(node);

  window.setTimeout(() => node.remove?.(), 3200);
  return guidance;
}

function focusDailyActionReadiness(sourceElement = null) {
  const target = resolveDailyActionReadinessFocusTarget();
  if (!target) return false;

  target.scrollIntoView?.({ behavior: "smooth", block: "center" });
  target.classList?.add("daily-action-readiness-focus");
  window.setTimeout(() => target.classList?.remove("daily-action-readiness-focus"), 1600);
  target.setAttribute?.("tabindex", "-1");
  target.focus?.({ preventScroll: true });
  attachReadinessFocusGuidance(target);
  return true;
}


function persistDailyActionWorkflowState(value, symbol = "") {
  const state = String(value || "").trim().toUpperCase();
  const normalized = ["WATCHING", "WAIT_PRICE", "PLANNING", "SKIP"].includes(state) ? state : "WATCHING";
  try {
    const key = String(symbol || "").trim().toUpperCase();
    if (key) {
      const storageKey = "inwestor.dailyActionWorkflowStateBySymbol.v2";
      let map = {};
      try {
        const parsed = JSON.parse(window.localStorage?.getItem(storageKey) || "{}");
        if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) map = parsed;
      } catch (_error) {
        map = {};
      }
      map[key] = normalized;
      window.localStorage?.setItem(storageKey, JSON.stringify(map));
    } else {
      window.localStorage?.setItem("inwestor.dailyActionWorkflowState.v1", normalized);
    }
  } catch (_error) {
  }
  return normalized;
}

function persistDailyActionWorkflowContext(symbol, reason, targetPrice) {
  const key = String(symbol || "").trim().toUpperCase();
  if (!key) return false;
  const normalizedReason = String(reason || "").trim().slice(0, 240);
  const rawTarget = String(targetPrice || "").trim();
  const numericTarget = rawTarget === "" ? null : Number(rawTarget);
  const normalizedTarget = Number.isFinite(numericTarget) && numericTarget >= 0 ? rawTarget : "";
  try {
    const storageKey = "inwestor.dailyActionWorkflowContextBySymbol.v1";
    let map = {};
    try {
      const parsed = JSON.parse(window.localStorage?.getItem(storageKey) || "{}");
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) map = parsed;
    } catch (_error) {
      map = {};
    }
    map[key] = { reason: normalizedReason, targetPrice: normalizedTarget };
    window.localStorage?.setItem(storageKey, JSON.stringify(map));
    return true;
  } catch (_error) {
    return false;
  }
}

function refreshDailyActionWorkflowPlanIndicators(panel) {
  if (!panel) return false;

  const targetInput = panel.querySelector("[data-workflow-target-price]");
  const targetPrice = Number(String(targetInput?.value || "").trim());
  const marketPrice = Number(panel.dataset.workflowCurrentPrice);

  let status = "NO_TARGET";
  let label = "BRAK POZIOMU PLANU";
  let distance = null;
  let distancePct = null;

  if (Number.isFinite(targetPrice) && targetPrice > 0) {
    if (Number.isFinite(marketPrice) && marketPrice > 0) {
      distance = marketPrice - targetPrice;
      distancePct = (distance / targetPrice) * 100;
      if (Math.abs(distance) <= 0.000001) {
        status = "AT_TARGET";
        label = "NA POZIOMIE PLANU";
        distance = 0;
        distancePct = 0;
      } else {
        status = distance > 0 ? "ABOVE" : "BELOW";
        label = distance > 0 ? "POWYŻEJ PLANU" : "PONIŻEJ PLANU";
      }
    } else {
      status = "NO_MARKET_PRICE";
      label = "BRAK BIEŻĄCEGO KURSU";
    }
  }

  const distanceBox = panel.querySelector("[data-workflow-target-distance]");
  if (distanceBox) {
    distanceBox.dataset.targetDistanceStatus = status;
    const strong = distanceBox.querySelector("strong");
    const small = distanceBox.querySelector("small");
    if (strong) strong.textContent = label;
    if (small) {
      if (status === "NO_TARGET") {
        small.textContent = "Ustaw poziom ceny, aby zobaczyć odległość od planu.";
      } else if (status === "NO_MARKET_PRICE") {
        small.textContent = "Brak bieżącego kursu w danych tego instrumentu.";
      } else {
        const absDistance = Math.abs(Number(distance || 0));
        const absPct = Math.abs(Number(distancePct || 0));
        small.textContent = `Kurs ${marketPrice.toFixed(2)} · plan ${targetPrice.toFixed(2)} · różnica ${absDistance.toFixed(2)} (${absPct.toFixed(1)}%)`;
      }
    }
  }

  const proximityBox = panel.querySelector("[data-workflow-target-proximity]");
  let level = "NONE";
  let proximityLabel = "BRAK POZIOMU";
  let message = "Ustaw poziom ceny, aby ocenić bliskość planu.";

  if (status === "NO_MARKET_PRICE") {
    level = "UNKNOWN";
    proximityLabel = "BRAK KURSU";
    message = "Brak bieżącego kursu do oceny bliskości planu.";
  } else if (status !== "NO_TARGET") {
    const pct = Math.abs(Number(distancePct || 0));
    if (status === "AT_TARGET" || pct <= 0.000001) {
      level = "AT_TARGET"; proximityLabel = "NA POZIOMIE";
      message = "Bieżący kurs znajduje się na zapisanym poziomie planu.";
    } else if (pct <= 1) {
      level = "VERY_CLOSE"; proximityLabel = "BARDZO BLISKO";
      message = "Kurs jest w odległości do 1% od poziomu planu.";
    } else if (pct <= 2) {
      level = "CLOSE"; proximityLabel = "BLISKO";
      message = "Kurs jest w odległości do 2% od poziomu planu.";
    } else if (pct <= 5) {
      level = "NEAR"; proximityLabel = "ZBLIŻA SIĘ";
      message = "Kurs jest w odległości do 5% od poziomu planu.";
    } else {
      level = "FAR"; proximityLabel = "DALEKO OD PLANU";
      message = "Kurs jest dalej niż 5% od zapisanego poziomu planu.";
    }
  }

  if (proximityBox) {
    proximityBox.dataset.proximityLevel = level;
    const strong = proximityBox.querySelector("strong");
    const small = proximityBox.querySelector("small");
    if (strong) strong.textContent = proximityLabel;
    if (small) small.textContent = message;
  }

  const ranking = panel.closest("[data-daily-action-ranking]");
  const summary = ranking?.querySelector?.("[data-daily-action-workflow-attention-summary]");
  if (summary) {
    const planned = summary.querySelector('[data-attention-stat="PLANNED"] b');
    const near = summary.querySelector('[data-attention-stat="NEAR"] b');
    const close = summary.querySelector('[data-attention-stat="CLOSE"] b');
    const veryClose = summary.querySelector('[data-attention-stat="VERY_CLOSE"] b');
    const atTarget = summary.querySelector('[data-attention-stat="AT_TARGET"] b');
    const noPrice = summary.querySelector('[data-attention-stat="NO_MARKET_PRICE"] b');
    const hasTarget = Number.isFinite(targetPrice) && targetPrice > 0;
    const pct = Math.abs(Number(distancePct || 0));

    if (planned) planned.textContent = hasTarget ? "1" : "0";
    if (near) near.textContent = hasTarget && status !== "NO_MARKET_PRICE" && status !== "AT_TARGET" && pct <= 5 && pct > 2 ? "1" : "0";
    if (close) close.textContent = hasTarget && status !== "NO_MARKET_PRICE" && status !== "AT_TARGET" && pct <= 2 && pct > 1 ? "1" : "0";
    if (veryClose) veryClose.textContent = hasTarget && status !== "NO_MARKET_PRICE" && status !== "AT_TARGET" && pct <= 1 && pct > 0.000001 ? "1" : "0";
    if (atTarget) atTarget.textContent = status === "AT_TARGET" ? "1" : "0";
    if (noPrice) noPrice.textContent = hasTarget && status === "NO_MARKET_PRICE" ? "1" : "0";

    const headline = summary.querySelector(".daily-action-workflow-attention-summary__headline strong");
    const headlineText = summary.querySelector(".daily-action-workflow-attention-summary__headline small");
    if (headline) headline.textContent = !hasTarget ? "BRAK AKTYWNYCH POZIOMÓW" :
      level === "AT_TARGET" || level === "VERY_CLOSE" ? "WYMAGA UWAGI" :
      level === "CLOSE" ? "BLISKO PLANU" :
      level === "NEAR" ? "ZBLIŻA SIĘ" : "BRAK BLISKICH POZIOMÓW";
    if (headlineText) headlineText.textContent = !hasTarget
      ? "Dodaj poziom ceny w planie instrumentu, aby śledzić bliskość."
      : message;
  }

  return true;
}

function saveDailyActionWorkflowContext(sourceElement) {
  const panel = sourceElement?.closest?.("[data-daily-action-workflow]");
  if (!panel) return false;
  const symbol = String(panel.dataset.workflowSymbol || "").trim().toUpperCase();
  const reasonInput = panel.querySelector("[data-workflow-reason]");
  const targetInput = panel.querySelector("[data-workflow-target-price]");
  const status = panel.querySelector("[data-workflow-context-status]");
  const saved = persistDailyActionWorkflowContext(
    symbol,
    reasonInput?.value || "",
    targetInput?.value || ""
  );
  if (status) {
    status.textContent = saved ? "Plan zapisany lokalnie." : "Nie udało się zapisać planu.";
  }

  if (saved) refreshDailyActionWorkflowPlanIndicators(panel);

  return saved;
}

function setDailyActionWorkflowState(value, sourceElement = null) {
  const panel = sourceElement?.closest?.("[data-daily-action-workflow]")
    || document.querySelector("[data-daily-action-workflow]");
  if (!panel) return false;
  const state = String(value || "").trim().toUpperCase();
  const labels = {
    WATCHING: { label: "OBSERWUJĘ", message: "Instrument jest obserwowany bez automatycznego działania." },
    WAIT_PRICE: { label: "CZEKAM NA CENĘ", message: "Instrument pozostaje na radarze, ale decyzja czeka na lepszy poziom wejścia." },
    PLANNING: { label: "PLANUJĘ", message: "Instrument jest kandydatem do przygotowania planu działania." },
    SKIP: { label: "POMIJAM", message: "Instrument pozostaje poza aktywnym planem na dziś." },
  };
  const meta = labels[state] || labels.WATCHING;
  const normalized = labels[state] ? state : "WATCHING";
  persistDailyActionWorkflowState(normalized, panel.dataset.workflowSymbol || "");
  panel.dataset.workflowState = normalized;
  const header = panel.querySelector(".daily-action-workflow-foundation__header strong");
  const message = panel.querySelector(":scope > small");
  if (header) header.textContent = meta.label;
  if (message) message.textContent = meta.message;
  return true;
}

document.addEventListener("click", (event) => {
  const contextSaveButton = event.target?.closest?.("[data-save-daily-action-workflow-context]");
  if (contextSaveButton) {
    saveDailyActionWorkflowContext(contextSaveButton);
    return;
  }

  const workflowButton = event.target?.closest?.("[data-set-daily-action-workflow]");
  if (workflowButton) {
    setDailyActionWorkflowState(workflowButton.dataset.setDailyActionWorkflow, workflowButton);
    return;
  }

  const readinessButton = event.target?.closest?.("[data-open-daily-action-readiness]");
  if (readinessButton) {
    focusDailyActionReadiness(readinessButton);
    return;
  }

  const missingCoverageButton = event.target?.closest?.("[data-open-missing-coverage-instrument]");
  if (missingCoverageButton) {
    openDailyActionInstrument(missingCoverageButton.dataset.symbol, missingCoverageButton);
    return;
  }

  const instrumentButton = event.target?.closest?.("[data-open-daily-action-instrument]");
  if (instrumentButton) {
    openDailyActionInstrument(instrumentButton.dataset.symbol, instrumentButton);
    return;
  }

  const detailsButton = event.target?.closest?.("[data-show-decision-attention-details]");
  if (detailsButton) {
    focusDecisionAttentionDetails(detailsButton);
    return;
  }

  const button = event.target?.closest?.("[data-acknowledge-decision-trend]");
  if (!button) return;
  const root = button.closest("[data-decision-details]") || button.closest(".decision-details") || button.parentElement?.parentElement;
  acknowledgeDecisionTrendAlert(root, button);
});



const decisionTrendAttentionObserver = new MutationObserver((mutations) => {
  for (const mutation of mutations) {
    const target = mutation.target?.nodeType === 1 ? mutation.target : mutation.target?.parentElement;
    const root = target?.closest?.("[data-decision-details]") || target?.closest?.(".decision-details");
    if (root) syncDecisionTrendAttentionState(root);
  }
});

if (document?.body) {
  decisionTrendAttentionObserver.observe(document.body, { childList: true, subtree: true });
}

