function normalizeText(value) {
  return String(value ?? "").trim();
}

function normalizeUpper(value) {
  return normalizeText(value).toUpperCase();
}

function numberValue(value) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function money(value, currency = "PLN") {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: normalizeUpper(currency) || "PLN",
    maximumFractionDigits: 2,
  }).format(numberValue(value));
}

function quantity(value) {
  return new Intl.NumberFormat("pl-PL", {
    maximumFractionDigits: 6,
  }).format(numberValue(value));
}

function dateTime(value) {
  const raw = normalizeText(value);
  if (!raw) return "—";
  const parsed = new Date(raw);
  if (Number.isNaN(parsed.getTime())) return raw;
  return new Intl.DateTimeFormat("pl-PL", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(parsed);
}

function statusLabel(value) {
  const status = normalizeUpper(value);
  return {
    ACTIVE: "Aktywne",
    EXECUTED: "Wykonane",
    CANCELLED: "Anulowane",
  }[status] || status || "—";
}

function sideLabel(value) {
  return normalizeUpper(value) === "SELL" ? "SPRZEDAŻ" : "KUPNO";
}

function compareValues(left, right, direction) {
  const multiplier = direction === "desc" ? -1 : 1;
  if (typeof left === "number" || typeof right === "number") {
    return (numberValue(left) - numberValue(right)) * multiplier;
  }
  return String(left ?? "").localeCompare(
    String(right ?? ""),
    "pl",
    { sensitivity: "base", numeric: true },
  ) * multiplier;
}

class OrdersView {
  constructor(documentRef = document) {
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

    this.bind();
  }

  bind() {
    [this.search, this.statusFilter, this.accountFilter, this.sideFilter]
      .filter(Boolean)
      .forEach((control) => {
        control.addEventListener("input", () => this.render());
        control.addEventListener("change", () => this.render());
      });

    this.clearButton?.addEventListener("click", () => {
      if (this.search) this.search.value = "";
      if (this.statusFilter) this.statusFilter.value = "";
      if (this.accountFilter) this.accountFilter.value = "";
      if (this.sideFilter) this.sideFilter.value = "";
      this.render();
    });

    this.document.querySelectorAll("[data-orders-sort]").forEach((button) => {
      button.addEventListener("click", () => {
        const key = button.dataset.ordersSort;
        if (this.sortKey === key) {
          this.sortDirection = this.sortDirection === "asc" ? "desc" : "asc";
        } else {
          this.sortKey = key;
          this.sortDirection = key === "created_at" ? "desc" : "asc";
        }
        this.render();
      });
    });
  }

  setData(report) {
    this.items = Array.isArray(report?.items) ? report.items : [];
    this.populateAccounts();
    this.render();
  }

  populateAccounts() {
    if (!this.accountFilter) return;
    const selected = this.accountFilter.value;
    const accounts = [...new Set(
      this.items.map((item) => normalizeText(item.account_number)).filter(Boolean),
    )].sort((a, b) => a.localeCompare(b, "pl"));

    this.accountFilter.innerHTML = [
      '<option value="">Wszystkie</option>',
      ...accounts.map(
        (account) => `<option value="${this.escape(account)}">${this.escape(account)}</option>`,
      ),
    ].join("");

    if (accounts.includes(selected)) this.accountFilter.value = selected;
  }

  filtered() {
    const query = normalizeUpper(this.search?.value);
    const status = normalizeUpper(this.statusFilter?.value);
    const account = normalizeText(this.accountFilter?.value);
    const side = normalizeUpper(this.sideFilter?.value);

    return this.items.filter((item) => {
      const searchable = [
        item.ticker,
        item.account_number,
        item.account_type,
        item.note,
        item.source,
      ].map(normalizeUpper).join(" ");

      return (
        (!query || searchable.includes(query)) &&
        (!status || normalizeUpper(item.status) === status) &&
        (!account || normalizeText(item.account_number) === account) &&
        (!side || normalizeUpper(item.side) === side)
      );
    });
  }

  sorted(items) {
    const numeric = new Set(["id", "quantity", "limit_price", "reserved_amount"]);
    return [...items].sort((left, right) => {
      const leftValue = numeric.has(this.sortKey)
        ? numberValue(left[this.sortKey])
        : left[this.sortKey];
      const rightValue = numeric.has(this.sortKey)
        ? numberValue(right[this.sortKey])
        : right[this.sortKey];
      return compareValues(leftValue, rightValue, this.sortDirection);
    });
  }

  updateSortIndicators() {
    this.document.querySelectorAll("[data-orders-sort]").forEach((button) => {
      const active = button.dataset.ordersSort === this.sortKey;
      button.dataset.direction = active ? this.sortDirection : "";
      button.setAttribute(
        "aria-sort",
        active
          ? (this.sortDirection === "asc" ? "ascending" : "descending")
          : "none",
      );
    });
  }

  renderSummary() {
    const total = this.items.length;
    const active = this.items.filter(
      (item) => normalizeUpper(item.status) === "ACTIVE",
    );
    const executed = this.items.filter(
      (item) => normalizeUpper(item.status) === "EXECUTED",
    ).length;
    const cancelled = this.items.filter(
      (item) => normalizeUpper(item.status) === "CANCELLED",
    ).length;
    const reserved = active.reduce(
      (sum, item) => sum + numberValue(item.reserved_amount),
      0,
    );

    const values = {
      "orders-total-count": total,
      "orders-active-count": active.length,
      "orders-executed-count": executed,
      "orders-cancelled-count": cancelled,
      "orders-reserved-total": money(reserved),
      "orders-visible-count": this.filteredItems.length,
    };

    Object.entries(values).forEach(([id, value]) => {
      const element = this.document.querySelector(`#${id}`);
      if (element) element.textContent = value;
    });

    if (this.summary) {
      this.summary.textContent = `${this.filteredItems.length} z ${total} zleceń`;
    }
  }

  render() {
    this.filteredItems = this.sorted(this.filtered());
    this.updateSortIndicators();
    this.renderSummary();

    if (!this.body) return;

    if (this.filteredItems.length === 0) {
      this.body.innerHTML = `
        <tr>
          <td colspan="12" class="empty-state">
            Brak zleceń spełniających wybrane kryteria.
          </td>
        </tr>
      `;
      return;
    }

    this.body.innerHTML = this.filteredItems.map((item) => {
      const status = normalizeUpper(item.status);
      const side = normalizeUpper(item.side);
      const reserved = numberValue(item.reserved_amount);

      return `
        <tr>
          <td class="numeric">${numberValue(item.id)}</td>
          <td>${dateTime(item.created_at)}</td>
          <td>
            <strong>${this.escape(item.ticker)}</strong>
            <small>${this.escape(item.note || "bez notatki")}</small>
          </td>
          <td>
            ${this.escape(item.account_number)}
            <small>${this.escape(item.account_type)}</small>
          </td>
          <td>
            <span class="order-side order-side-${side.toLowerCase()}">
              ${sideLabel(side)}
            </span>
          </td>
          <td class="numeric">${quantity(item.quantity)}</td>
          <td class="numeric">${money(item.limit_price, item.currency)}</td>
          <td class="numeric">
            ${reserved > 0 ? money(reserved, item.currency) : "—"}
          </td>
          <td>${this.escape(item.currency)}</td>
          <td>
            <span class="order-status order-status-${status.toLowerCase()}">
              ${statusLabel(status)}
            </span>
          </td>
          <td>${this.escape(item.source || "—")}</td>
          <td>${this.escape(item.note || "—")}</td>
        </tr>
      `;
    }).join("");
  }

  escape(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }
}

export {
  OrdersView,
  compareValues,
  dateTime,
  money,
  normalizeText,
  normalizeUpper,
  numberValue,
  sideLabel,
  statusLabel,
};
