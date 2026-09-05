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
    this.updateLevels = null;
    this.editingItem = null;
    this.userGroups = [];
    this.bind();
    this.setupHorizontalScroll();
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
    this.el("watchlist-add-form")?.addEventListener("submit", (event) => this.addItem(event));
    this.el("watchlist-add-button")?.addEventListener("click", (event) => this.addItem(event));
    this.el("watchlist-import-group-button")?.addEventListener("click", () => this.importGroup());
    this.el("watchlist-user-group-create")?.addEventListener("click", () => this.createUserGroup());
    this.el("watchlist-user-group-rename-button")?.addEventListener("click", () => this.renameUserGroup());
    this.el("watchlist-user-group-delete")?.addEventListener("click", () => this.deleteUserGroup());
    this.el("watchlist-user-group-assign")?.addEventListener("click", () => this.assignUserGroup(false));
    this.el("watchlist-user-group-unassign")?.addEventListener("click", () => this.assignUserGroup(true));
    this.loadImportGroups();
    this.loadUserGroups();
    this.el("watchlist-group-chips")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-watchlist-group]");
      if (!button) return;
      this.group = button.dataset.watchlistGroup || "";
      const select = this.el("watchlist-group-filter");
      if (select) select.value = this.group;
      this.render();
    });
    this.document.querySelectorAll("[data-watchlist-sort]").forEach((button) => button.addEventListener("click", () => this.changeSort(button.dataset.watchlistSort)));
    this.el("watchlist-items-body")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-watchlist-edit]");
      if (!button) return;
      const item = this.items.find((row) => `${row.market}:${row.ticker}` === button.dataset.watchlistEdit);
      if (item) this.openEditor(item);
    });
    this.el("watchlist-editor-close")?.addEventListener("click", () => this.closeEditor());
    this.el("watchlist-editor-cancel")?.addEventListener("click", () => this.closeEditor());
    this.el("watchlist-editor")?.addEventListener("click", (event) => { if (event.target === this.el("watchlist-editor")) this.closeEditor(); });
    this.el("watchlist-editor-form")?.addEventListener("submit", (event) => this.saveEditor(event));
  }

  async loadImportGroups() {
    const select = this.el("watchlist-import-group");
    if (!select) return;
    try {
      const response = await fetch("/api/v1/watchlist/groups", { credentials: "same-origin" });
      if (!response.ok) return;
      const body = await response.json();
      const groups = Array.isArray(body?.groups) ? body.groups : [];
      select.innerHTML = '<option value="">Wybierz grupę...</option>' +
        groups.map((group) => `<option value="${esc(group)}">${esc(group)}</option>`).join("");
    } catch (_) {}
  }

  // HA7m BEGIN user groups
  userGroupMessage(message, isError = false) {
    const target = this.el("watchlist-user-group-message");
    if (!target) return;
    target.hidden = false;
    target.textContent = message;
    target.classList.toggle("negative", Boolean(isError));
  }

  renderUserGroups() {
    const groups = Array.isArray(this.userGroups) ? this.userGroups : [];
    const manage = this.el("watchlist-user-group-select");
    const assign = this.el("watchlist-user-group-assign-select");
    const currentManage = manage?.value || "";
    const currentAssign = assign?.value || "";
    const options = groups.map((group) => `<option value="${esc(group.name)}">${esc(group.name)} (${Number(group.instruments || 0)})</option>`).join("");
    if (manage) {
      manage.innerHTML = '<option value="">Wybierz grupę...</option>' + options;
      if ([...manage.options].some((option) => option.value === currentManage)) manage.value = currentManage;
    }
    if (assign) {
      assign.innerHTML = '<option value="">Bez grupy</option>' + groups.map((group) => `<option value="${esc(group.name)}">${esc(group.name)}</option>`).join("");
      if ([...assign.options].some((option) => option.value === currentAssign)) assign.value = currentAssign;
    }
  }

  async loadUserGroups() {
    try {
      const response = await fetch("/api/v1/watchlist/user-groups", { credentials: "same-origin" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const body = await response.json();
      this.userGroups = Array.isArray(body?.groups) ? body.groups : [];
      this.renderUserGroups();
    } catch (error) {
      this.userGroupMessage(`Nie udało się pobrać własnych grup: ${error.message || error}`, true);
    }
  }

  async createUserGroup() {
    const input = this.el("watchlist-user-group-new");
    const name = String(input?.value || "").trim();
    if (!name) return this.userGroupMessage("Podaj nazwę nowej grupy.", true);
    try {
      const response = await fetch("/api/v1/watchlist/user-groups", {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body?.detail || `HTTP ${response.status}`);
      if (input) input.value = "";
      this.userGroupMessage(`Utworzono grupę ${body.name}.`);
      await this.loadUserGroups();
    } catch (error) { this.userGroupMessage(error.message || String(error), true); }
  }

  async renameUserGroup() {
    const selected = String(this.el("watchlist-user-group-select")?.value || "").trim();
    const name = String(this.el("watchlist-user-group-rename")?.value || "").trim();
    if (!selected || !name) return this.userGroupMessage("Wybierz grupę i podaj nową nazwę.", true);
    try {
      const response = await fetch(`/api/v1/watchlist/user-groups/${encodeURIComponent(selected)}`, {
        method: "PATCH", credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body?.detail || `HTTP ${response.status}`);
      this.userGroupMessage(`Zmieniono nazwę ${selected} → ${body.name}.`);
      window.location.reload();
    } catch (error) { this.userGroupMessage(error.message || String(error), true); }
  }

  async deleteUserGroup() {
    const selected = String(this.el("watchlist-user-group-select")?.value || "").trim();
    if (!selected) return this.userGroupMessage("Wybierz grupę do usunięcia.", true);
    try {
      const response = await fetch(`/api/v1/watchlist/user-groups/${encodeURIComponent(selected)}`, {
        method: "DELETE", credentials: "same-origin",
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body?.detail || `HTTP ${response.status}`);
      this.userGroupMessage(`Usunięto grupę ${selected}.`);
      await this.loadUserGroups();
    } catch (error) { this.userGroupMessage(error.message || String(error), true); }
  }

  async assignUserGroup(clearGroup = false) {
    const market = String(this.el("watchlist-user-group-market")?.value || "GPW").trim().toUpperCase();
    const tickerInput = this.el("watchlist-user-group-ticker");
    const ticker = String(tickerInput?.value || "").trim().toUpperCase();
    const groupName = clearGroup ? "" : String(this.el("watchlist-user-group-assign-select")?.value || "").trim();
    if (!ticker) return this.userGroupMessage("Podaj ticker instrumentu.", true);
    if (!clearGroup && !groupName) return this.userGroupMessage("Wybierz grupę docelową.", true);
    try {
      const response = await fetch(`/api/v1/watchlist/${encodeURIComponent(market)}/${encodeURIComponent(ticker)}/group`, {
        method: "PUT", credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ group_name: groupName }),
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body?.detail || `HTTP ${response.status}`);
      this.userGroupMessage(clearGroup ? `Usunięto ${market}:${ticker} z grupy.` : `Przypisano ${market}:${ticker} do ${groupName}.`);
      window.location.reload();
    } catch (error) { this.userGroupMessage(error.message || String(error), true); }
  }
  // HA7m END user groups

  async addItem(event) {
    event.preventDefault();
    const tickerInput = this.el("watchlist-add-ticker");
    const marketInput = this.el("watchlist-add-market");
    const nameInput = this.el("watchlist-add-name");
    const message = this.el("watchlist-import-message");
    const ticker = String(tickerInput?.value || "").trim().toUpperCase();
    const market = String(marketInput?.value || "GPW").trim().toUpperCase();
    const name = String(nameInput?.value || "").trim();
    if (!ticker) return;

    if (message) {
      message.hidden = false;
      message.textContent = `Dodawanie ${market}:${ticker}…`;
    }

    try {
      const response = await fetch("/api/v1/watchlist", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker, market, name, currency: "" }),
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(payload?.detail || `HTTP ${response.status}`);
      }
      if (tickerInput) tickerInput.value = "";
      if (nameInput) nameInput.value = "";
      const index = this.items.findIndex(
        (item) => String(item.market || "").toUpperCase() === market
          && String(item.ticker || "").toUpperCase() === ticker
      );
      if (index >= 0) this.items[index] = payload;
      else this.items.push(payload);
      this.render();
      if (message) message.textContent = `Dodano ${market}:${ticker}.`;
    } catch (error) {
      if (message) {
        message.hidden = false;
        message.textContent = `Nie udało się dodać ${market}:${ticker}: ${error.message || error}`;
      }
    }
  }

  async importGroup() {
    const select = this.el("watchlist-import-group");
    const button = this.el("watchlist-import-group-button");
    const message = this.el("watchlist-import-message");
    const groupName = select?.value?.trim();
    if (!groupName) {
      if (message) { message.textContent = "Wybierz grupę do importu."; message.hidden = false; }
      return;
    }
    if (button) button.disabled = true;
    if (message) { message.textContent = `Importowanie grupy ${groupName}...`; message.hidden = false; }
    try {
      const response = await fetch(
        `/api/v1/watchlist/groups/${encodeURIComponent(groupName)}/import`,
        { method: "POST", credentials: "same-origin" },
      );
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body?.detail || `Błąd importu (${response.status}).`);
      if (message) message.textContent = `Zaimportowano ${body.added ?? 0} nowych instrumentów z grupy ${groupName}. Łącznie: ${body.total ?? "—"}.`;
      window.location.reload();
    } catch (problem) {
      if (message) { message.textContent = problem?.message || "Nie udało się zaimportować grupy."; message.hidden = false; }
    } finally {
      if (button) button.disabled = false;
    }
  }

  setupHorizontalScroll() {
    const top = this.el("watchlist-scroll-top");
    const wrap = this.el("watchlist-table-wrap");
    if (!top || !wrap) return;

    let syncing = false;
    top.addEventListener("scroll", () => {
      if (syncing) return;
      syncing = true;
      wrap.scrollLeft = top.scrollLeft;
      syncing = false;
    });
    wrap.addEventListener("scroll", () => {
      if (syncing) return;
      syncing = true;
      top.scrollLeft = wrap.scrollLeft;
      syncing = false;
    });

    if (typeof ResizeObserver !== "undefined") {
      this.horizontalScrollObserver = new ResizeObserver(() => this.syncHorizontalScrollWidth());
      this.horizontalScrollObserver.observe(wrap);
      const table = wrap.querySelector(".watchlist-table");
      if (table) this.horizontalScrollObserver.observe(table);
    }
    this.syncHorizontalScrollWidth();
  }

  syncHorizontalScrollWidth() {
    const top = this.el("watchlist-scroll-top");
    const spacer = this.el("watchlist-scroll-top-spacer");
    const wrap = this.el("watchlist-table-wrap");
    const table = wrap?.querySelector(".watchlist-table");
    if (!top || !spacer || !wrap || !table) return;

    spacer.style.width = `${Math.max(table.scrollWidth, wrap.scrollWidth, wrap.clientWidth)}px`;
    top.scrollLeft = wrap.scrollLeft;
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

  configure({ updateLevels } = {}) { this.updateLevels = updateLevels || null; }

  inputNumber(id) { const value = this.el(id)?.value?.trim(); return value === "" ? null : Number(value); }
  setInput(id, value) { const input = this.el(id); if (input) input.value = number(value) === null ? "" : value; }

  openEditor(item) {
    this.editingItem = item;
    if (this.el("watchlist-editor-title")) this.el("watchlist-editor-title").textContent = `Edytuj ${item.ticker}`;
    if (this.el("watchlist-editor-identity")) this.el("watchlist-editor-identity").textContent = `${item.market} · ${item.name || item.ticker}`;
    [["watchlist-edit-buy1", item.buy1], ["watchlist-edit-buy2", item.buy2], ["watchlist-edit-buy3", item.buy3], ["watchlist-edit-stop-loss", item.stop_loss], ["watchlist-edit-take-profit", item.take_profit], ["watchlist-edit-fair-value", item.fair_value], ["watchlist-edit-target-weight", item.target_weight]].forEach(([id, value]) => this.setInput(id, value));
    if (this.el("watchlist-edit-notes")) this.el("watchlist-edit-notes").value = item.notes || "";
    const error = this.el("watchlist-editor-error"); if (error) { error.hidden = true; error.textContent = ""; }
    if (this.el("watchlist-editor")) this.el("watchlist-editor").hidden = false;
  }

  closeEditor() { if (this.el("watchlist-editor")) this.el("watchlist-editor").hidden = true; this.editingItem = null; }

  async saveEditor(event) {
    event.preventDefault();
    if (!this.editingItem || !this.updateLevels) return;
    const values = { buy1: this.inputNumber("watchlist-edit-buy1"), buy2: this.inputNumber("watchlist-edit-buy2"), buy3: this.inputNumber("watchlist-edit-buy3"), stop_loss: this.inputNumber("watchlist-edit-stop-loss"), take_profit: this.inputNumber("watchlist-edit-take-profit"), fair_value: this.inputNumber("watchlist-edit-fair-value"), target_weight: this.inputNumber("watchlist-edit-target-weight"), notes: this.el("watchlist-edit-notes")?.value || "" };
    const levels = [values.buy1, values.buy2, values.buy3].filter((value) => value !== null);
    const error = this.el("watchlist-editor-error");
    if (levels.some((value, index) => index > 0 && levels[index - 1] < value)) { if (error) { error.textContent = "Poziomy muszą spełniać Kup 1 ≥ Kup 2 ≥ Kup 3."; error.hidden = false; } return; }
    const save = this.el("watchlist-editor-save"); if (save) save.disabled = true;
    try {
      const updated = await this.updateLevels(this.editingItem.market, this.editingItem.ticker, values);
      this.items = this.items.map((item) => item.market === updated.market && item.ticker === updated.ticker ? this.normalize(updated) : item);
      this.closeEditor(); this.render();
    } catch (problem) { if (error) { error.textContent = problem?.message || "Nie udało się zapisać poziomów."; error.hidden = false; } }
    finally { if (save) save.disabled = false; }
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
        <td class="numeric">${money(item.buy2, item.currency || "PLN")}</td>
        <td class="numeric">${money(item.buy3, item.currency || "PLN")}</td>
        <td class="numeric negative">${money(item.stop_loss, item.currency || "PLN")}</td>
        <td class="numeric positive">${money(item.take_profit, item.currency || "PLN")}</td>
        <td class="numeric">${money(item.fair_value, item.currency || "PLN")}</td>
        <td class="numeric ${number(item.margin_of_safety_pct) >= 0 ? "positive" : "negative"}">${percent(item.margin_of_safety_pct)}</td>
        <td class="numeric">${percent(item.dividend_yield)}</td>
        <td><span class="signal-badge ${this.signalClass(item.signal)}">${esc(item.signal || "CZEKAJ")}</span></td>
        <td><span class="watchlist-status ${this.statusClass(item.quote_status)}">${esc(item.quote_status)}</span><small>${esc(item.monitoring_status)}</small></td>
        <td><button class="button button-secondary watchlist-edit-button" type="button" data-watchlist-edit="${esc(`${item.market}:${item.ticker}`)}">Edytuj</button></td>
      </tr>`).join("") : '<tr><td colspan="19" class="empty-state">Brak instrumentów spełniających kryteria.</td></tr>';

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
    this.syncHorizontalScrollWidth();
  }
}

export { WatchlistView };
