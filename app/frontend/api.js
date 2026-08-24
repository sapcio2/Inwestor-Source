async function readResponseBody(response) {
  const raw = await response.text();

  if (!raw) {
    return null;
  }

  try {
    return JSON.parse(raw);
  } catch {
    if (response.ok) {
      const error = new Error("Backend zwrócił odpowiedź w nieprawidłowym formacie.");
      error.status = response.status;
      throw error;
    }

    return raw;
  }
}

function errorDetail(body) {
  if (typeof body === "string") {
    return body.trim();
  }

  if (!body || typeof body !== "object") {
    return "";
  }

  if (typeof body.detail === "string") {
    return body.detail;
  }

  if (body.detail !== undefined) {
    return JSON.stringify(body.detail);
  }

  return JSON.stringify(body);
}

async function requestJson(path, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const body = await readResponseBody(response);

  if (!response.ok) {
    const detail = errorDetail(body);
    const error = new Error(
      detail || `Żądanie zakończone kodem ${response.status}.`,
    );
    error.status = response.status;
    error.path = path;
    throw error;
  }

  return body;
}

function getUsers() {
  return requestJson("/api/v1/users");
}

function createUser(user) {
  return requestJson("/api/v1/users", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(user),
  });
}

function updateUser(userId, changes) {
  return requestJson(`/api/v1/users/${userId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(changes),
  });
}

function setUserEnabled(userId, enabled) {
  const action = enabled ? "enable" : "disable";
  return requestJson(`/api/v1/users/${userId}/${action}`, { method: "POST" });
}

function resetUserPassword(userId, newPassword) {
  return requestJson(`/api/v1/users/${userId}/reset-password`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ new_password: newPassword }),
  });
}

export function deleteUser(userId) {
  return requestJson(`/api/v1/users/${userId}`, { method: "DELETE" });
}

function getOrderBookList() { return requestJson("/api/v1/order-book"); }
function addOrderBookTicker(ticker) { return requestJson("/api/v1/order-book", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ticker})}); }
function deleteOrderBookTicker(ticker) { return requestJson(`/api/v1/order-book/${encodeURIComponent(ticker)}`, {method:"DELETE"}); }
function getOrderBookSnapshot(ticker) { return requestJson(`/api/v1/order-book/${encodeURIComponent(ticker)}/snapshot`); }
function refreshOrderBooks() { return requestJson("/api/v1/order-book/refresh", {method:"POST"}); }

function getCurrentUser() {
  return requestJson("/api/v1/auth/me");
}

function login({ username, password, remember_me = false, client_name = "Inwestor Web" }) {
  return requestJson("/api/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, remember_me, client_name }),
  });
}

function logout() {
  return requestJson("/api/v1/auth/logout", { method: "POST" });
}

function getWebDashboardSummary() {
  return requestJson("/api/v1/dashboard/summary");
}

function getDashboardEvents() {
  return requestJson("/api/v1/dashboard/events");
}

function getOrders() {
  return requestJson("/api/v1/orders");
}

function createOrder(values) {
  return requestJson("/api/v1/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });
}

function updateOrder(orderId, values) {
  return requestJson(`/api/v1/orders/${encodeURIComponent(orderId)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });
}

function executeOrder(orderId) {
  return requestJson(`/api/v1/orders/${encodeURIComponent(orderId)}/execute`, {
    method: "POST",
  });
}

function cancelOrder(orderId) {
  return requestJson(`/api/v1/orders/${encodeURIComponent(orderId)}/cancel`, {
    method: "POST",
  });
}

function deleteOrder(orderId) {
  return requestJson(`/api/v1/orders/${encodeURIComponent(orderId)}`, {
    method: "DELETE",
  });
}

async function getOrderAccountCatalog(ordersPayload = null) {
  const sources = [];
  if (ordersPayload) sources.push(ordersPayload);

  const optionalResults = await Promise.allSettled([
    requestJson("/api/v1/transactions"),
    requestJson("/api/v1/portfolio"),
  ]);

  optionalResults.forEach((result) => {
    if (result.status === "fulfilled" && result.value) sources.push(result.value);
  });

  const byNumber = new Map();
  const visited = new Set();

  const collect = (value) => {
    if (!value || typeof value !== "object") return;
    if (visited.has(value)) return;
    visited.add(value);

    if (Array.isArray(value)) {
      value.forEach(collect);
      return;
    }

    const number = String(value.account_number ?? "").trim();
    const type = String(value.account_type ?? "").trim().toUpperCase();

    if (number) {
      const current = byNumber.get(number) || { account_number: number, account_type: "" };
      if (!current.account_type && type) current.account_type = type;
      byNumber.set(number, current);
    }

    Object.values(value).forEach(collect);
  };

  sources.forEach(collect);

  return [...byNumber.values()]
    .filter((item) => item.account_number)
    .sort((a, b) => a.account_number.localeCompare(b.account_number, "pl"));
}

function getTransactions() {
  return Promise.all([
    requestJson("/api/v1/transactions?limit=500"),
    requestJson("/api/v1/transactions/dividends?limit=500"),
  ]).then(([transactions, dividends]) => ({
    ...transactions,
    dividends,
  }));
}

function getPortfolio() {
  return requestJson("/api/v1/portfolio");
}

function getCashReserveSetting() {
  return requestJson("/api/v1/portfolio/cash-reserve");
}

function saveCashReserveSetting(minCashReservePct) {
  return requestJson("/api/v1/portfolio/cash-reserve", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ min_cash_reserve_pct: Number(minCashReservePct) }),
  });
}


function getPortfolioFinancialHealth() {
  return requestJson("/api/v1/portfolio/financial-health");
}


function getWatchlist() {
  return requestJson("/api/v1/watchlist?status=enabled");
}

function getWatchlistFilters() {
  return requestJson("/api/v1/watchlist/filters");
}

function getDecisionCenter(forceRefresh = false) {
  const query = forceRefresh ? "?force_refresh=true" : "";
  return requestJson(`/api/v1/decision-center${query}`);
}

function getAIAdvisor(forceRefresh = false) {
  const query = forceRefresh ? "?force_refresh=true" : "";
  return requestJson(`/api/v1/ai-advisor${query}`);
}

async function xtbRequest(path, file) {
  const response = await fetch(`/api/v1/imports/xtb${path}?filename=${encodeURIComponent(file.name)}`, {
    method: "POST",
    headers: { "Content-Type": "text/csv" },
    body: await file.arrayBuffer(),
  });
  const body = await readResponseBody(response);
  if (!response.ok) {
    const error = new Error(errorDetail(body, `Błąd importu XTB (${response.status}).`));
    error.status = response.status;
    throw error;
  }
  return body;
}



function getScannerProfiles() { return requestJson("/api/v1/scanner/profiles"); }
function getScannerResults(params = {}) {
  const query = new URLSearchParams(params);
  return requestJson(`/api/v1/scanner/results${query.toString() ? `?${query}` : ""}`);
}
function runScanner(payload) {
  return requestJson("/api/v1/scanner/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
}

function getMarketIntelligenceStatus() { return requestJson("/api/v1/market-intelligence/status"); }

function getFinancialHealth(market, ticker) {
  return requestJson(`/api/v1/market-intelligence/financial-health/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}`);
}



function getFinancialGrowthSummary(market, ticker, periodType = "ANNUAL") {
  return requestJson(`/api/v1/market-intelligence/financial-growth/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/summary?period_type=${encodeURIComponent(periodType)}`);
}
function getFinancialGrowthHistory(market, ticker, metric = "revenue", periodType = "ANNUAL", limit = 20) {
  const query = new URLSearchParams({ metric, period_type: periodType, limit: String(limit) });
  return requestJson(`/api/v1/market-intelligence/financial-growth/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/history?${query}`);
}
function getFinancialGrowthUniverse(periodType = "ANNUAL") {
  return requestJson(`/api/v1/market-intelligence/financial-growth/universe?period_type=${encodeURIComponent(periodType)}`);
}

function getFinancialRatiosLatest(market, ticker, periodType = "ANNUAL") {
  return requestJson(`/api/v1/market-intelligence/financial-ratios/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/latest?period_type=${encodeURIComponent(periodType)}`);
}
function getFinancialRatiosHistory(market, ticker, periodType = "", limit = 40) {
  const query = new URLSearchParams();
  if (periodType) query.set("period_type", periodType);
  query.set("limit", limit);
  return requestJson(`/api/v1/market-intelligence/financial-ratios/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/history?${query}`);
}
function getFinancialRatiosUniverse(periodType = "ANNUAL") {
  return requestJson(`/api/v1/market-intelligence/financial-ratios/universe?period_type=${encodeURIComponent(periodType)}`);
}

function getFinancialStatementsStatus() { return requestJson("/api/v1/market-intelligence/financial-statements/status"); }
function getFinancialStatements(params = {}) { const query = new URLSearchParams(params); return requestJson(`/api/v1/market-intelligence/financial-statements${query.toString() ? `?${query}` : ""}`); }
function getFinancialStatementImportStatus() { return requestJson("/api/v1/market-intelligence/financial-statements/import/status"); }
function getFinancialStatementImportHistory(limit = 20) { return requestJson(`/api/v1/market-intelligence/financial-statements/import/history?limit=${encodeURIComponent(limit)}`); }
function importFinancialStatementsOne(market, ticker) { return requestJson(`/api/v1/market-intelligence/financial-statements/import/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}`, { method: "POST" }); }
function importFinancialStatementsUniverse() {
  return requestJson(
    "/api/v1/market-intelligence/financial-statements/import-universe",
    { method: "POST" },
  );
}

function importFinancialStatementsCoverageBatch({
  market = "",
  limit = 5,
  minAnnualReports = 2,
  skipRecentHours = 24,
} = {}) {
  const params = new URLSearchParams({
    market: String(market || ""),
    limit: String(limit),
    min_annual_reports: String(minAnnualReports),
    skip_recent_hours: String(skipRecentHours),
  });

  return requestJson(
    `/api/v1/market-intelligence/financial-statements/import-coverage?${params.toString()}`,
    { method: "POST" },
  );
}
function getFundamentals() { return requestJson("/api/v1/market-intelligence/fundamentals"); }
function refreshFundamental(market, ticker) { return requestJson(`/api/v1/market-intelligence/fundamentals/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/refresh`, { method: "POST" }); }
function refreshAllFundamentals() { return requestJson("/api/v1/market-intelligence/fundamentals/refresh", { method: "POST" }); }

function getMarketDataStatus() {
  return requestJson("/api/v1/market-data/status");
}

function getMarketDataQuotes() {
  return requestJson("/api/v1/market-data/quotes");
}

function refreshMarketData(scope = "ALL") {
  return requestJson("/api/v1/market-data/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scope }),
  });
}

function previewXTBImport(file) { return xtbRequest("/preview", file); }
function importXTBFile(file) { return xtbRequest("", file); }

// RC1.13.0b — Web-aware full update.
function getAutomationStatus() {
  return requestJson("/api/v1/automation/status");
}
function runAutomationFullUpdate() {
  return requestJson("/api/v1/automation/full-update", { method: "POST" });
}


function getMarketIntelligenceUniverse() { return requestJson("/api/v1/market-intelligence/universe"); }
function addMarketIntelligenceUniverse(item) { return requestJson("/api/v1/market-intelligence/universe", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(item)}); }
function updateMarketIntelligenceUniverse(id, changes) { return requestJson(`/api/v1/market-intelligence/universe/${id}`, {method:"PATCH",headers:{"Content-Type":"application/json"},body:JSON.stringify(changes)}); }
function deleteMarketIntelligenceUniverse(id) { return requestJson(`/api/v1/market-intelligence/universe/${id}`, {method:"DELETE"}); }
function importMarketIntelligenceUniverse(payload) { return requestJson("/api/v1/market-intelligence/universe/import", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)}); }
function getMarketIntelligenceGroups() { return requestJson("/api/v1/market-intelligence/universe/groups"); }
export { getCompositeRating, getFinancialHealth, getFinancialGrowthSummary, getFinancialGrowthHistory, getFinancialGrowthUniverse, getFinancialRatiosLatest, getFinancialRatiosHistory, getFinancialRatiosUniverse, getFinancialStatementsStatus, getFinancialStatements, getFinancialStatementImportStatus, getFinancialStatementImportHistory, importFinancialStatementsOne, importFinancialStatementsUniverse, importFinancialStatementsCoverageBatch, getMarketIntelligenceUniverse, addMarketIntelligenceUniverse, updateMarketIntelligenceUniverse, deleteMarketIntelligenceUniverse, importMarketIntelligenceUniverse, getMarketIntelligenceGroups,
  getMarketIntelligenceStatus, getFundamentals, refreshFundamental, refreshAllFundamentals,
  getScannerProfiles,
  getScannerResults,
  runScanner,
  getMarketDataStatus,
  getMarketDataQuotes,
  refreshMarketData,
  previewXTBImport,
  importXTBFile,
  getAutomationStatus,
  runAutomationFullUpdate,
  updateUser,
  setUserEnabled,
  resetUserPassword,
  getUsers,
  createUser,
  errorDetail,
  getOrderBookList,
  addOrderBookTicker,
  deleteOrderBookTicker,
  getOrderBookSnapshot,
  refreshOrderBooks,
  getCurrentUser,
  getOrders,
  createOrder,
  updateOrder,
  executeOrder,
  cancelOrder,
  deleteOrder,
  getOrderAccountCatalog,
  getTransactions,
  getPortfolio,
  getCashReserveSetting,
  saveCashReserveSetting,
  getPortfolioFinancialHealth,
  getWatchlist,
  getWatchlistFilters,
  getDecisionCenter,
  getCompositeActionQueue,
  getCompositeDecisionDetails,
  getCompositeDecisionHistory,
  recordCompositeDecisionRecheck,
  getAIAdvisor,
  getWebDashboardSummary,
  getDashboardEvents,
  readResponseBody,
  login,
  logout,
  requestJson,
};
export async function updateWatchlistLevels(market, ticker, values) {
  return requestJson(`/api/v1/watchlist/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/levels`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(values),
  });
}


function getCompositeRating(market, ticker) {
  const safeMarket = encodeURIComponent(String(market || "").trim());
  const safeTicker = encodeURIComponent(String(ticker || "").trim());
  return requestJson(
    `/api/v1/market-intelligence/composite-rating/${safeMarket}/${safeTicker}`
  );
}

export function getCompositeRatingRanking({market="", limit=50, minCoveragePct=75} = {}) {
  const params = new URLSearchParams();
  if (market) params.set("market", market);
  params.set("limit", String(limit));
  params.set("min_coverage_pct", String(minCoveragePct));
  return requestJson(`/api/v1/market-intelligence/composite-rating/ranking?${params.toString()}`);
}



export const getFairValueProposals=(status="")=>requestJson(`/api/v1/fair-value/proposals${status?`?status=${encodeURIComponent(status)}`:""}`);
export const createFairValueProposal=(market,ticker)=>requestJson(`/api/v1/fair-value/proposals/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}`,{method:"POST"});
export const createFairValueBatch=(mode="MISSING")=>requestJson(`/api/v1/fair-value/proposals/batch`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({mode})});
export const reviewFairValueProposal=(id,action,note="")=>requestJson(`/api/v1/fair-value/proposals/${id}/review`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,note})});
export const getFairValueHistory=()=>requestJson('/api/v1/fair-value/history');


export const calculateDCF = (market, ticker, assumptions = {}) =>
  requestJson(`/api/v1/fair-value/dcf/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(assumptions),
  });


export const calculateComparableValuation = (market, ticker) =>
  requestJson(`/api/v1/fair-value/comparables/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}`);

export async function getCompositeRatingPriorities({ market = "", limit = 100, minCoveragePct = 0 } = {}) {
  const params = new URLSearchParams();
  if (market) params.set("market", market);
  params.set("limit", String(limit));
  params.set("min_coverage_pct", String(minCoveragePct));
  return requestJson(`/api/v1/market-intelligence/composite-rating/priorities?${params.toString()}`);
}


function getCompositeActionQueue({
  market = "",
  limit = 15,
  minCoveragePct = 75,
  includeAvoid = false,
} = {}) {
  const params = new URLSearchParams();
  if (market) params.set("market", market);
  params.set("limit", String(limit));
  params.set("min_coverage_pct", String(minCoveragePct));
  params.set("include_avoid", includeAvoid ? "true" : "false");
  return requestJson(`/api/v1/decision-center/composite-actions?${params.toString()}`);
}


function getCompositeDecisionDetails(market, ticker) {
  const safeMarket = encodeURIComponent(String(market || "").trim());
  const safeTicker = encodeURIComponent(String(ticker || "").trim());
  return requestJson(
    `/api/v1/decision-center/composite-actions/${safeMarket}/${safeTicker}`
  );
}

function getCompositeDecisionHistory(market, ticker, limit = 20) {
  const safeMarket = encodeURIComponent(String(market || "").trim());
  const safeTicker = encodeURIComponent(String(ticker || "").trim());
  const params = new URLSearchParams({limit: String(limit)});
  return requestJson(
    `/api/v1/decision-center/composite-actions/${safeMarket}/${safeTicker}/history?${params.toString()}`
  );
}

function recordCompositeDecisionRecheck(market, ticker, payload) {
  const safeMarket = encodeURIComponent(String(market || "").trim());
  const safeTicker = encodeURIComponent(String(ticker || "").trim());
  return requestJson(
    `/api/v1/decision-center/composite-actions/${safeMarket}/${safeTicker}/rechecks`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {}),
    },
  );
}



export function importCompositeFinancialCoverage({
  market = "",
  limit = 25,
  minAnnualReports = 2,
  skipRecentHours = 24,
} = {}) {
  const params = new URLSearchParams();
  if (market) params.set("market", market);
  params.set("limit", String(limit));
  params.set("min_annual_reports", String(minAnnualReports));
  params.set("skip_recent_hours", String(skipRecentHours));
  return requestJson(
    `/api/v1/market-intelligence/financial-statements/import-coverage?${params.toString()}`,
    { method: "POST" }
  );
}
