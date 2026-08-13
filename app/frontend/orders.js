import {
  getOrders,
  createOrder,
  updateOrder,
  executeOrder,
  cancelOrder,
  deleteOrder,
  getOrderAccountCatalog,
} from "./api.js";

const esc = (value) => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#39;");

const money = (value) => {
  const number = Number(value);
  return Number.isFinite(number)
    ? number.toLocaleString("pl-PL", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
    : "—";
};

const numberText = (value) => {
  const number = Number(value);
  if (!Number.isFinite(number)) return "—";
  return number.toLocaleString("pl-PL", { maximumFractionDigits: 6 });
};

const dateText = (value) => {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString("pl-PL");
};

const statusLabel = (status) => ({
  ACTIVE: "Aktywne",
  EXECUTED: "Zrealizowane",
  CANCELLED: "Anulowane",
}[String(status || "").toUpperCase()] || String(status || "—"));

class OrdersView {
  constructor(documentRef) {
    this.document = documentRef;
    this.items = [];
    this.filteredItems = [];
    this.sortKey = "created_at";
    this.sortDirection = "desc";
    this.search = this.document.querySelector("#orders-search");
    this.statusFilter = this.document.querySelector("#orders-status-filter");
    this.accountFilter = this.document.querySelector("#orders-account-filter");
    this.sideFilter = this.document.querySelector("#orders-side-filter");
    this.clearButton = this.document.querySelector("#orders-clear-filters");
    this.body = this.document.querySelector("#orders-items-body");
    this.summary = this.document.querySelector("#orders-table-summary");
    this.addButton = this.document.querySelector("#orders-add-button");
    this.modal = this.document.querySelector("#orders-editor");
    this.form = this.document.querySelector("#orders-editor-form");
    this.message = this.document.querySelector("#orders-editor-message");
    this.editingId = null;
    this.accountCatalog = [];
    this.bind();
  }

  el(id) { return this.document.getElementById(id); }

  bind() {
    [this.search, this.statusFilter, this.accountFilter, this.sideFilter]
      .filter(Boolean)
      .forEach((input) => input.addEventListener("input", () => this.applyFilters()));

    this.clearButton?.addEventListener("click", () => {
      if (this.search) this.search.value = "";
      if (this.statusFilter) this.statusFilter.value = "";
      if (this.accountFilter) this.accountFilter.value = "";
      if (this.sideFilter) this.sideFilter.value = "";
      this.applyFilters();
    });

    this.document.querySelectorAll("[data-orders-sort]").forEach((button) => {
      button.addEventListener("click", () => {
        const key = button.dataset.ordersSort;
        if (this.sortKey === key) this.sortDirection = this.sortDirection === "asc" ? "desc" : "asc";
        else {
          this.sortKey = key;
          this.sortDirection = key === "created_at" || key === "id" ? "desc" : "asc";
        }
        this.applyFilters();
      });
    });

    this.addButton?.addEventListener("click", () => this.openCreate());
    this.el("orders-edit-account")?.addEventListener("change", () => this.syncAccountType());
    this.el("orders-editor-cancel")?.addEventListener("click", () => this.closeEditor());
    this.el("orders-editor-close")?.addEventListener("click", () => this.closeEditor());
    this.modal?.addEventListener("click", (event) => {
      if (event.target === this.modal) this.closeEditor();
    });
    this.form?.addEventListener("submit", (event) => {
      event.preventDefault();
      this.saveEditor();
    });

    this.body?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-order-action]");
      if (!button) return;
      const id = Number(button.dataset.orderId);
      const item = this.items.find((row) => Number(row.id) === id);
      if (!item) return;
      const action = button.dataset.orderAction;
      if (action === "edit") this.openEdit(item);
      if (action === "execute") this.execute(item);
      if (action === "cancel") this.cancel(item);
      if (action === "delete") this.remove(item);
    });
  }

  setData(data) {
    this.items = Array.isArray(data?.items) ? data.items : [];
    this.refreshAccountFilter();
    this.applyFilters();
  }

  async reload() { this.setData(await getOrders()); }

  refreshAccountFilter() {
    if (!this.accountFilter) return;
    const current = this.accountFilter.value;
    const accounts = [...new Set(this.items.map((item) => item.account_number).filter(Boolean))].sort();
    this.accountFilter.innerHTML = '<option value="">Wszystkie</option>' +
      accounts.map((account) => `<option value="${esc(account)}">${esc(account)}</option>`).join("");
    if (accounts.includes(current)) this.accountFilter.value = current;
  }

  applyFilters() {
    const search = String(this.search?.value || "").trim().toLowerCase();
    const status = String(this.statusFilter?.value || "").toUpperCase();
    const account = String(this.accountFilter?.value || "");
    const side = String(this.sideFilter?.value || "").toUpperCase();

    this.filteredItems = this.items.filter((item) => {
      if (status && String(item.status || "").toUpperCase() !== status) return false;
      if (account && String(item.account_number || "") !== account) return false;
      if (side && String(item.side || "").toUpperCase() !== side) return false;
      if (search) {
        const haystack = [
          item.ticker, item.account_number, item.account_type, item.note,
          item.source, item.currency, item.status, item.side,
        ].join(" ").toLowerCase();
        if (!haystack.includes(search)) return false;
      }
      return true;
    });

    const direction = this.sortDirection === "asc" ? 1 : -1;
    this.filteredItems.sort((a, b) => {
      const av = a?.[this.sortKey], bv = b?.[this.sortKey];
      const an = Number(av), bn = Number(bv);
      if (Number.isFinite(an) && Number.isFinite(bn)) return (an - bn) * direction;
      return String(av ?? "").localeCompare(String(bv ?? ""), "pl") * direction;
    });
    this.render();
  }

  render() {
    this.renderSort();
    this.renderSummary();
    if (!this.body) return;

    if (!this.filteredItems.length) {
      this.body.innerHTML = '<tr><td colspan="13" class="empty-state">Brak zleceń spełniających kryteria.</td></tr>';
      return;
    }

    this.body.innerHTML = this.filteredItems.map((item) => {
      const status = String(item.status || "").toUpperCase();
      const isActive = status === "ACTIVE";
      const isCancelled = status === "CANCELLED";
      const actions = isActive
        ? `<div class="orders-row-actions">
             <button class="button button-secondary button-small" type="button" data-order-action="edit" data-order-id="${item.id}">Edytuj</button>
             <button class="button button-small" type="button" data-order-action="execute" data-order-id="${item.id}">Zrealizowano</button>
             <button class="button button-secondary button-small" type="button" data-order-action="cancel" data-order-id="${item.id}">Anuluj</button>
           </div>`
        : isCancelled
          ? `<button class="link-button negative" type="button" data-order-action="delete" data-order-id="${item.id}">Usuń</button>`
          : '<span class="muted">—</span>';

      return `<tr data-order-row="${item.id}">
        <td class="numeric">${esc(item.id)}</td>
        <td>${esc(dateText(item.created_at))}</td>
        <td><strong>${esc(item.ticker)}</strong></td>
        <td>${esc(item.account_number || "—")}<small>${esc(item.account_type || "")}</small></td>
        <td><span class="status-badge">${esc(String(item.side || "BUY").toUpperCase())}</span></td>
        <td class="numeric">${esc(numberText(item.quantity))}</td>
        <td class="numeric">${esc(money(item.limit_price))}</td>
        <td class="numeric">${esc(money(item.reserved_amount))}</td>
        <td>${esc(item.currency || "—")}</td>
        <td><span class="status-badge status-${esc(status.toLowerCase())} order-status-${status.toLowerCase()}">${esc(statusLabel(status))}</span></td>
        <td>${esc(item.source || "—")}</td>
        <td>${esc(item.note || "—")}</td>
        <td class="orders-actions-cell">${actions}</td>
      </tr>`;
    }).join("");
  }

  renderSort() {
    this.document.querySelectorAll("[data-orders-sort]").forEach((button) => {
      button.dataset.direction = button.dataset.ordersSort === this.sortKey ? this.sortDirection : "";
    });
  }

  renderSummary() {
    const active = this.items.filter((item) => String(item.status).toUpperCase() === "ACTIVE");
    const values = {
      "orders-total-count": this.items.length,
      "orders-active-count": active.length,
      "orders-executed-count": this.items.filter((x) => String(x.status).toUpperCase() === "EXECUTED").length,
      "orders-cancelled-count": this.items.filter((x) => String(x.status).toUpperCase() === "CANCELLED").length,
      "orders-reserved-total": money(active.reduce((sum, x) => sum + Number(x.reserved_amount || 0), 0)),
      "orders-visible-count": this.filteredItems.length,
    };
    Object.entries(values).forEach(([id, value]) => {
      const node = this.el(id);
      if (node) node.textContent = value;
    });
    if (this.summary) this.summary.textContent = `${this.filteredItems.length} z ${this.items.length} zleceń`;
  }

  setValue(id, value) {
    const node = this.el(id);
    if (node) node.value = value ?? "";
  }

  async openCreate() {
    this.editingId = null;
    if (this.form) this.form.reset();
    this.el("orders-editor-title").textContent = "Dodaj zlecenie";
    this.setValue("orders-edit-side", "BUY");
    this.setValue("orders-edit-currency", "PLN");

    await this.loadAccountCatalog();

    const last = this.items.find((item) => item.account_number);
    const preferred = last?.account_number || this.accountCatalog[0]?.account_number || "";
    this.setValue("orders-edit-account", preferred);
    this.syncAccountType();

    if (last?.currency) this.setValue("orders-edit-currency", last.currency);
    this.showEditor();
  }

  async openEdit(item) {
    if (String(item.status || "").toUpperCase() !== "ACTIVE") return;
    this.editingId = Number(item.id);
    this.el("orders-editor-title").textContent = `Edytuj zlecenie #${item.id}`;

    await this.loadAccountCatalog(item);

    this.setValue("orders-edit-account", item.account_number);
    this.syncAccountType(item.account_type);
    this.setValue("orders-edit-ticker", item.ticker);
    this.setValue("orders-edit-side", String(item.side || "BUY").toUpperCase());
    this.setValue("orders-edit-quantity", item.quantity);
    this.setValue("orders-edit-limit", item.limit_price);
    this.setValue("orders-edit-currency", item.currency);
    this.setValue("orders-edit-note", item.note);
    this.showEditor();
  }

  async loadAccountCatalog(extraItem = null) {
    const payload = { items: extraItem ? [...this.items, extraItem] : this.items };
    this.accountCatalog = await getOrderAccountCatalog(payload);

    const select = this.el("orders-edit-account");
    if (!select) return;

    const current = String(select.value || "");
    select.innerHTML =
      '<option value="">Wybierz rachunek</option>' +
      this.accountCatalog
        .map((item) => `<option value="${esc(item.account_number)}">${esc(item.account_number)}</option>`)
        .join("");

    if (current && this.accountCatalog.some((item) => item.account_number === current)) {
      select.value = current;
    }
  }

  syncAccountType(fallbackType = "") {
    const number = String(this.el("orders-edit-account")?.value || "").trim();
    const item = this.accountCatalog.find((entry) => entry.account_number === number);
    const type = String(item?.account_type || fallbackType || "").trim().toUpperCase();
    this.setValue("orders-edit-account-type", type);
  }

  showEditor() {
    if (this.message) this.message.textContent = "";
    if (this.modal) {
      this.modal.hidden = false;
      this.modal.setAttribute("aria-hidden", "false");
    }
    this.el("orders-edit-ticker")?.focus();
  }

  closeEditor() {
    if (this.modal) {
      this.modal.hidden = true;
      this.modal.setAttribute("aria-hidden", "true");
    }
    this.editingId = null;
  }

  payload() {
    const account_number = String(this.el("orders-edit-account")?.value || "").trim();
    const account_type = String(this.el("orders-edit-account-type")?.value || "").trim();
    const ticker = String(this.el("orders-edit-ticker")?.value || "").trim().toUpperCase();
    const side = String(this.el("orders-edit-side")?.value || "BUY").toUpperCase();
    const quantity = Number(this.el("orders-edit-quantity")?.value);
    const limit_price = Number(this.el("orders-edit-limit")?.value);
    const currency = String(this.el("orders-edit-currency")?.value || "PLN").trim().toUpperCase();
    const note = String(this.el("orders-edit-note")?.value || "").trim();
    if (!account_number) throw new Error("Wybierz numer rachunku.");
    if (!account_type) throw new Error("Nie udało się ustalić typu rachunku.");
    if (!ticker) throw new Error("Podaj ticker.");
    if (!(quantity > 0)) throw new Error("Ilość musi być większa od zera.");
    if (!(limit_price > 0)) throw new Error("Limit musi być większy od zera.");
    return { account_number, account_type, ticker, side, quantity, limit_price, currency, note };
  }

  async saveEditor() {
    const save = this.el("orders-editor-save");
    try {
      const payload = this.payload();
      if (save) { save.disabled = true; save.textContent = "Zapisywanie…"; }
      if (this.editingId == null) await createOrder(payload);
      else await updateOrder(this.editingId, payload);
      this.closeEditor();
      await this.reload();
    } catch (error) {
      if (this.message) {
        this.message.textContent = error?.message || "Nie udało się zapisać zlecenia.";
        this.message.className = "form-message negative";
      }
    } finally {
      if (save) { save.disabled = false; save.textContent = "Zapisz"; }
    }
  }

  async execute(item) {
    if (!confirm(`Oznaczyć zlecenie #${item.id} ${item.ticker} jako zrealizowane?`)) return;
    await this.runAction(() => executeOrder(item.id));
  }

  async cancel(item) {
    if (!confirm(`Anulować zlecenie #${item.id} ${item.ticker}? Rezerwacja zostanie zwolniona.`)) return;
    await this.runAction(() => cancelOrder(item.id));
  }

  async remove(item) {
    if (String(item.status || "").toUpperCase() !== "CANCELLED") return;
    if (!confirm(`Trwale usunąć anulowane zlecenie #${item.id} ${item.ticker}?`)) return;
    await this.runAction(() => deleteOrder(item.id));
  }

  async runAction(action) {
    try {
      await action();
      await this.reload();
    } catch (error) {
      alert(error?.message || "Operacja na zleceniu nie powiodła się.");
    }
  }
}

export { OrdersView };
