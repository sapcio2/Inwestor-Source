const text = (value) => String(value ?? "");
const number = (value) => value === null || value === "" || Number.isNaN(Number(value)) ? null : Number(value);
const money = (value, currency = "PLN") => number(value) === null ? "—" : new Intl.NumberFormat("pl-PL", { style: "currency", currency, maximumFractionDigits: 2 }).format(Number(value));
const percent = (value) => number(value) === null ? "—" : `${Number(value).toLocaleString("pl-PL", { maximumFractionDigits: 2 })}%`;
const esc = (value) => text(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

class WatchlistView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.items = [];
    this.filters = { markets: [], groups: [], sectors: [], indexes: [] };
    this.query = "";
    this.market = "";
    this.group = "";
    this.sector = "";
    this.index = "";
    this.signal = "";
    this.status = "";
    this.sortKey = "margin_of_safety_pct";
    this.sortDirection = "desc";
    this.bind();
  }

  el(id) { return this.document.querySelector(`#${id}`); }

  bind() {
    const mappings = [
      ["watchlist-search", "query"], ["watchlist-market-filter", "market"],
      ["watchlist-group-filter", "group"], ["watchlist-sector-filter", "sector"],
      ["watchlist-index-filter", "index"], ["watchlist-signal-filter", "signal"],
      ["watchlist-status-filter", "status"],
    ];
    mappings.forEach(([id, key]) => this.el(id)?.addEventListener(id.endsWith("search") ? "input" : "change", (event) => {
      this[key] = event.target.value;
      this.render();
    }));
    this.el("watchlist-clear-filters")?.addEventListener("click", () => this.clearFilters());
    this.el("watchlist-group-chips")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-watchlist-group]");
      if (!button) return;
      this.group = button.dataset.watchlistGroup || "";
      const select = this.el("watchlist-group-filter");
      if (select) select.value = this.group;
      this.render();
    });
    this.document.querySelectorAll("[data-watchlist-sort]").forEach((button) => button.addEventListener("click", () => this.changeSort(button.dataset.watchlistSort)));
  }

  normalize(item) {
    const enabled = item.enabled !== false;
    const quoteStatus = item.quote_status || ((item.quote_time && number(item.current_price) !== null) ? "AKTUALNE" : "BRAK NOTOWANIA");
    return {
      ...item,
      monitoring_status: item.monitoring_status || (enabled ? "AKTYWNY" : "WYŁĄCZONY"),
      quote_status: quoteStatus,
    };
  }

  setData(report, filters = null) {
    this.items = (Array.isArray(report?.items) ? report.items : []).map((item) => this.normalize(item));
    if (filters) this.filters = filters;
    this.populateFilters();
    this.renderGroupChips();
    this.render();
  }

  populateSelect(id, values) {
    const select = this.el(id);
    if (!select) return;
    const current = select.value;
    select.innerHTML = '<option value="">Wszystkie</option>' + [...new Set(values.filter(Boolean))].sort((a,b) => text(a).localeCompare(text(b), "pl")).map((value) => `<option value="${esc(value)}">${esc(value)}</option>`).join("");
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  }

  populateFilters() {
    this.populateSelect("watchlist-market-filter", this.filters.markets?.length ? this.filters.markets : this.items.map((item) => item.market));
    this.populateSelect("watchlist-group-filter", this.filters.groups?.length ? this.filters.groups : this.items.map((item) => item.group_name));
    this.populateSelect("watchlist-sector-filter", this.filters.sectors?.length ? this.filters.sectors : this.items.map((item) => item.sector));
    this.populateSelect("watchlist-index-filter", this.filters.indexes?.length ? this.filters.indexes : this.items.map((item) => item.index_name));
    this.populateSelect("watchlist-signal-filter", this.items.map((item) => item.signal));
    this.populateSelect("watchlist-status-filter", this.items.map((item) => item.quote_status));
  }

  renderGroupChips() {
    const target = this.el("watchlist-group-chips");
    if (!target) return;
    const counts = new Map();
    this.items.forEach((item) => { if (item.group_name) counts.set(item.group_name, (counts.get(item.group_name) || 0) + 1); });
    const groups = [...counts.keys()].sort((a, b) => text(a).localeCompare(text(b), "pl"));
    target.innerHTML = `<button type="button" data-watchlist-group="" class="watchlist-group-chip">Wszystkie <strong>${this.items.length}</strong></button>` + groups.map((group) => `<button type="button" data-watchlist-group="${esc(group)}" class="watchlist-group-chip">${esc(group)} <strong>${counts.get(group)}</strong></button>`).join("");
  }

  filteredItems() {
    const needle = this.query.trim().toLocaleLowerCase("pl");
    return this.items.filter((item) => {
      if (this.market && item.market !== this.market) return false;
      if (this.group && item.group_name !== this.group) return false;
      if (this.sector && item.sector !== this.sector) return false;
      if (this.index && item.index_name !== this.index) return false;
      if (this.signal && item.signal !== this.signal) return false;
      if (this.status && item.quote_status !== this.status) return false;
      if (needle) {
        const haystack = [item.ticker, item.name, item.notes, item.group_name, item.sector, item.index_name].join(" ").toLocaleLowerCase("pl");
        if (!haystack.includes(needle)) return false;
      }
      return true;
    }).sort((left, right) => {
      const a = left[this.sortKey]; const b = right[this.sortKey];
      const av = number(a); const bv = number(b);
      const result = av !== null && bv !== null ? av - bv : text(a).localeCompare(text(b), "pl", { numeric: true, sensitivity: "base" });
      return this.sortDirection === "asc" ? result : -result;
    });
  }

  changeSort(key) {
    if (this.sortKey === key) this.sortDirection = this.sortDirection === "asc" ? "desc" : "asc";
    else { this.sortKey = key; this.sortDirection = ["ticker", "name", "market", "group_name", "sector", "index_name", "signal", "monitoring_status", "quote_status"].includes(key) ? "asc" : "desc"; }
    this.render();
  }

  clearFilters() {
    this.query = this.market = this.group = this.sector = this.index = this.signal = this.status = "";
    ["watchlist-search", "watchlist-market-filter", "watchlist-group-filter", "watchlist-sector-filter", "watchlist-index-filter", "watchlist-signal-filter", "watchlist-status-filter"].forEach((id) => { const control = this.el(id); if (control) control.value = ""; });
    this.render();
  }

  signalClass(signal) {
    const value = text(signal).toUpperCase();
    if (value.startsWith("KUP")) return "signal-buy";
    if (value.includes("SPRZED")) return "signal-sell";
    return "signal-wait";
  }

  statusClass(status) {
    const value = text(status).toUpperCase();
    if (value === "AKTUALNE" || value === "AKTYWNY") return "watchlist-status-ok";
    if (value.includes("BRAK")) return "watchlist-status-missing";
    return "watchlist-status-muted";
  }

  render() {
    const items = this.filteredItems();
    const body = this.el("watchlist-items-body");
    if (body) body.innerHTML = items.length ? items.map((item) => `
      <tr>
        <td><strong>${esc(item.ticker)}</strong><small>${esc(item.currency)}</small></td>
        <td>${esc(item.name || item.ticker)}</td>
        <td><span class="tag">${esc(item.market)}</span></td>
        <td>${esc(item.group_name || "—")}</td>
        <td>${esc(item.sector || "—")}</td>
        <td>${esc(item.index_name || "—")}</td>
        <td class="numeric">${money(item.current_price, item.currency || "PLN")}<small>${esc(item.quote_time || "brak notowania")}</small></td>
        <td class="numeric ${number(item.change_pct) >= 0 ? "positive" : "negative"}">${percent(item.change_pct)}</td>
        <td class="numeric">${money(item.buy1, item.currency || "PLN")}</td>
        <td class="numeric">${money(item.fair_value, item.currency || "PLN")}</td>
        <td class="numeric ${number(item.margin_of_safety_pct) >= 0 ? "positive" : "negative"}">${percent(item.margin_of_safety_pct)}</td>
        <td class="numeric">${percent(item.dividend_yield)}</td>
        <td><span class="signal-badge ${this.signalClass(item.signal)}">${esc(item.signal || "CZEKAJ")}</span></td>
        <td><span class="watchlist-status ${this.statusClass(item.quote_status)}">${esc(item.quote_status)}</span><small>${esc(item.monitoring_status)}</small></td>
      </tr>`).join("") : '<tr><td colspan="14" class="empty-state">Brak instrumentów spełniających kryteria.</td></tr>';

    const buySignals = this.items.filter((item) => text(item.signal).toUpperCase().startsWith("KUP")).length;
    const attractive = this.items.filter((item) => (number(item.margin_of_safety_pct) ?? -1) > 0).length;
    const missingQuotes = this.items.filter((item) => item.quote_status !== "AKTUALNE").length;
    if (this.el("watchlist-total")) this.el("watchlist-total").textContent = this.items.length;
    if (this.el("watchlist-visible")) this.el("watchlist-visible").textContent = `${items.length} widocznych po filtrach`;
    if (this.el("watchlist-buy-signals")) this.el("watchlist-buy-signals").textContent = buySignals;
    if (this.el("watchlist-attractive")) this.el("watchlist-attractive").textContent = attractive;
    if (this.el("watchlist-markets")) this.el("watchlist-markets").textContent = new Set(this.items.map((item) => item.market).filter(Boolean)).size;
    if (this.el("watchlist-quote-gaps")) this.el("watchlist-quote-gaps").textContent = missingQuotes;
    if (this.el("watchlist-count")) this.el("watchlist-count").textContent = `${this.items.length} instrumentów`;
    if (this.el("watchlist-table-summary")) this.el("watchlist-table-summary").textContent = `${items.length} z ${this.items.length} instrumentów`;

    this.document.querySelectorAll("[data-watchlist-sort]").forEach((button) => {
      button.dataset.direction = button.dataset.watchlistSort === this.sortKey ? this.sortDirection : "";
    });
    this.document.querySelectorAll("[data-watchlist-group]").forEach((button) => button.classList.toggle("is-active", (button.dataset.watchlistGroup || "") === this.group));
  }
}

export { WatchlistView };
