function text(value) {
  return String(value ?? "").trim();
}

function upper(value) {
  return text(value).toUpperCase();
}

function number(value) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function money(value, currency = "PLN") {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: upper(currency) || "PLN",
    maximumFractionDigits: 2,
  }).format(number(value));
}

function quantity(value) {
  return new Intl.NumberFormat("pl-PL", {
    maximumFractionDigits: 6,
  }).format(number(value));
}

function dateTime(value) {
  const raw = text(value);
  if (!raw) return "—";

  const parsed = new Date(raw);
  if (Number.isNaN(parsed.getTime())) return raw;

  return new Intl.DateTimeFormat("pl-PL", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(parsed);
}

function sideLabel(value) {
  return upper(value) === "SELL" ? "SPRZEDAŻ" : "KUPNO";
}

function compare(left, right, direction) {
  const multiplier = direction === "desc" ? -1 : 1;

  if (typeof left === "number" || typeof right === "number") {
    return (number(left) - number(right)) * multiplier;
  }

  return String(left ?? "").localeCompare(
    String(right ?? ""),
    "pl",
    { sensitivity: "base", numeric: true },
  ) * multiplier;
}

class TransactionsView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.report = null;
    this.items = [];
    this.visibleItems = [];
    this.dividends = { total: 0, items: [], totals_by_currency: {} };
    this.mode = "trades";
    this.sortKey = "trade_time";
    this.sortDirection = "desc";

    this.search = this.document.querySelector("#transactions-search");
    this.accountFilter = this.document.querySelector(
      "#transactions-account-filter",
    );
    this.sideFilter = this.document.querySelector(
      "#transactions-side-filter",
    );
    this.dateFrom = this.document.querySelector("#transactions-date-from");
    this.dateTo = this.document.querySelector("#transactions-date-to");
    this.clearButton = this.document.querySelector(
      "#transactions-clear-filters",
    );
    this.body = this.document.querySelector("#transactions-items-body");
    this.tableSummary = this.document.querySelector(
      "#transactions-table-summary",
    );
    this.dividendsPanel = this.document.querySelector(
      "#transactions-dividends-panel",
    );
    this.dividendsBody = this.document.querySelector("#dividends-items-body");
    this.dividendsTableSummary = this.document.querySelector(
      "#dividends-table-summary",
    );

    this.bind();
  }

  bind() {
    this.document
      .querySelectorAll("[data-transactions-mode]")
      .forEach((button) => {
        button.addEventListener("click", () => {
          this.setMode(button.dataset.transactionsMode || "trades");
        });
      });

    [
      this.search,
      this.accountFilter,
      this.sideFilter,
      this.dateFrom,
      this.dateTo,
    ]
      .filter(Boolean)
      .forEach((control) => {
        control.addEventListener("input", () => this.render());
        control.addEventListener("change", () => this.render());
      });

    this.clearButton?.addEventListener("click", () => {
      if (this.search) this.search.value = "";
      if (this.accountFilter) this.accountFilter.value = "";
      if (this.sideFilter) this.sideFilter.value = "";
      if (this.dateFrom) this.dateFrom.value = "";
      if (this.dateTo) this.dateTo.value = "";
      this.render();
    });

    this.document
      .querySelectorAll("[data-transactions-sort]")
      .forEach((button) => {
        button.addEventListener("click", () => {
          const key = button.dataset.transactionsSort;

          if (this.sortKey === key) {
            this.sortDirection =
              this.sortDirection === "asc" ? "desc" : "asc";
          } else {
            this.sortKey = key;
            this.sortDirection =
              key === "trade_time" ? "desc" : "asc";
          }

          this.render();
        });
      });
  }

  setData(report) {
    this.report = report || null;
    this.items = Array.isArray(report?.items) ? report.items : [];
    this.dividends = report?.dividends || {
      total: 0,
      items: [],
      totals_by_currency: {},
    };
    this.populateAccounts();
    this.render();
    this.renderDividends();
    this.setMode(this.mode);
  }

  populateAccounts() {
    if (!this.accountFilter) return;

    const selected = this.accountFilter.value;
    const accounts = [...new Set(
      this.items
        .map((item) => text(item.account_number))
        .filter(Boolean),
    )].sort((left, right) => left.localeCompare(right, "pl"));

    this.accountFilter.innerHTML = [
      '<option value="">Wszystkie</option>',
      ...accounts.map(
        (account) =>
          `<option value="${this.escape(account)}">` +
          `${this.escape(account)}</option>`,
      ),
    ].join("");

    if (accounts.includes(selected)) {
      this.accountFilter.value = selected;
    }
  }

  filtered() {
    const query = upper(this.search?.value);
    const account = text(this.accountFilter?.value);
    const side = upper(this.sideFilter?.value);
    const from = text(this.dateFrom?.value);
    const to = text(this.dateTo?.value);

    return this.items.filter((item) => {
      const searchable = [
        item.ticker,
        item.ticker_full,
        item.name,
        item.account_number,
        item.account_type,
        item.comment,
        item.source_file,
      ].map(upper).join(" ");

      const tradeDate = text(item.trade_time).slice(0, 10);

      return (
        (!query || searchable.includes(query)) &&
        (!account || text(item.account_number) === account) &&
        (!side || upper(item.side) === side) &&
        (!from || tradeDate >= from) &&
        (!to || tradeDate <= to)
      );
    });
  }

  sorted(items) {
    const numericKeys = new Set([
      "id",
      "quantity",
      "price",
      "amount",
      "fee",
    ]);

    return [...items].sort((left, right) => {
      const leftValue = numericKeys.has(this.sortKey)
        ? number(left[this.sortKey])
        : left[this.sortKey];
      const rightValue = numericKeys.has(this.sortKey)
        ? number(right[this.sortKey])
        : right[this.sortKey];

      return compare(
        leftValue,
        rightValue,
        this.sortDirection,
      );
    });
  }

  updateSortIndicators() {
    this.document
      .querySelectorAll("[data-transactions-sort]")
      .forEach((button) => {
        const active =
          button.dataset.transactionsSort === this.sortKey;

        button.dataset.direction = active
          ? this.sortDirection
          : "";

        button.setAttribute(
          "aria-sort",
          active
            ? (
              this.sortDirection === "asc"
                ? "ascending"
                : "descending"
            )
            : "none",
        );
      });
  }

  renderSummary() {
    const buys = this.visibleItems.filter(
      (item) => upper(item.side) === "BUY",
    );
    const sells = this.visibleItems.filter(
      (item) => upper(item.side) === "SELL",
    );

    const turnover = this.visibleItems.reduce(
      (sum, item) => sum + Math.abs(number(item.amount)),
      0,
    );
    const fees = this.visibleItems.reduce(
      (sum, item) => sum + Math.abs(number(item.fee)),
      0,
    );

    const values = {
      "transactions-total-count": this.items.length,
      "transactions-visible-count": this.visibleItems.length,
      "transactions-buy-count": buys.length,
      "transactions-sell-count": sells.length,
      "transactions-turnover-total": money(turnover),
      "transactions-fees-total": money(fees),
    };

    Object.entries(values).forEach(([id, value]) => {
      const element = this.document.querySelector(`#${id}`);
      if (element) element.textContent = value;
    });

    if (this.tableSummary) {
      this.tableSummary.textContent =
        `${this.visibleItems.length} z ${this.items.length} transakcji`;
    }
  }

  render() {
    this.visibleItems = this.sorted(this.filtered());
    this.updateSortIndicators();
    this.renderSummary();

    if (!this.body) return;

    if (this.visibleItems.length === 0) {
      this.body.innerHTML = `
        <tr>
          <td colspan="13" class="empty-state">
            Brak transakcji spełniających wybrane kryteria.
          </td>
        </tr>
      `;
      return;
    }

    this.body.innerHTML = this.visibleItems
      .map((item) => {
        const side = upper(item.side);
        const currency = upper(item.currency) || "PLN";

        return `
          <tr>
            <td class="numeric">${number(item.id)}</td>
            <td>${dateTime(item.trade_time)}</td>
            <td>
              <strong>${this.escape(item.ticker)}</strong>
              <small>${this.escape(item.name || item.ticker_full)}</small>
            </td>
            <td>${this.escape(item.market || "—")}</td>
            <td>
              ${this.escape(item.account_number)}
              <small>${this.escape(item.account_type)}</small>
            </td>
            <td>
              <span class="transaction-side transaction-side-${side.toLowerCase()}">
                ${sideLabel(side)}
              </span>
            </td>
            <td class="numeric">${quantity(item.quantity)}</td>
            <td class="numeric">${money(item.price, currency)}</td>
            <td class="numeric">${money(Math.abs(number(item.amount)), "PLN")}</td>
            <td class="numeric">${money(Math.abs(number(item.fee)), currency)}</td>
            <td>${this.escape(currency)}</td>
            <td>${this.escape(item.source_file || "—")}</td>
            <td>${this.escape(item.comment || "—")}</td>
          </tr>
        `;
      })
      .join("");
  }

  setMode(mode) {
    this.mode = mode === "dividends" ? "dividends" : "trades";
    const dividendsMode = this.mode === "dividends";

    this.document
      .querySelectorAll("[data-transactions-mode]")
      .forEach((button) => {
        const active = button.dataset.transactionsMode === this.mode;
        button.classList.toggle("is-active", active);
        button.setAttribute("aria-selected", active ? "true" : "false");
      });

    this.document
      .querySelectorAll(".transactions-summary-grid:not(.dividends-summary-grid)")
      .forEach((element) => {
        element.hidden = dividendsMode;
      });

    const transactionsPanel = this.document.querySelector(
      "#transactions-view > .transactions-panel",
    );
    if (transactionsPanel) transactionsPanel.hidden = dividendsMode;
    if (this.dividendsPanel) this.dividendsPanel.hidden = !dividendsMode;

    const visibleCount = this.document.querySelector(
      "#transactions-visible-count",
    );
    if (visibleCount) {
      visibleCount.textContent = dividendsMode
        ? String(this.dividends?.items?.length || 0)
        : String(this.visibleItems.length);
    }
  }

  totalsText(field) {
    const totals = this.dividends?.totals_by_currency || {};
    const rows = Object.entries(totals)
      .sort(([left], [right]) => left.localeCompare(right, "pl"))
      .map(([currency, values]) => money(values?.[field] || 0, currency));
    return rows.length ? rows.join(" · ") : "—";
  }

  renderDividends() {
    const items = Array.isArray(this.dividends?.items)
      ? this.dividends.items
      : [];

    const values = {
      "dividends-payment-count": items.length,
      "dividends-gross-total": this.totalsText("gross"),
      "dividends-tax-total": this.totalsText("tax"),
      "dividends-net-total": this.totalsText("net"),
    };
    Object.entries(values).forEach(([id, value]) => {
      const element = this.document.querySelector(`#${id}`);
      if (element) element.textContent = value;
    });

    if (this.dividendsTableSummary) {
      this.dividendsTableSummary.textContent =
        `${items.length} ${items.length === 1 ? "wypłata" : "wypłat"}`;
    }
    if (!this.dividendsBody) return;

    if (!items.length) {
      this.dividendsBody.innerHTML = `
        <tr>
          <td colspan="8" class="empty-state">
            Brak otrzymanych dywidend.
          </td>
        </tr>
      `;
      return;
    }

    this.dividendsBody.innerHTML = items.map((item) => {
      const currency = upper(item.currency) || "PLN";
      return `
        <tr>
          <td>${dateTime(item.operation_time)}</td>
          <td>
            ${this.escape(item.account_number || "—")}
            <small>${this.escape(item.account_type || "")}</small>
          </td>
          <td class="dividend-ticker-cell">
            <strong>${this.escape(item.ticker || "—")}</strong>
          </td>
          <td class="dividend-company-cell">
            ${this.escape(item.instrument || "—")}
          </td>
          <td class="numeric">${money(item.gross, currency)}</td>
          <td class="numeric">${money(item.tax, currency)}</td>
          <td class="numeric"><strong>${money(item.net, currency)}</strong></td>
          <td>${this.escape(currency)}</td>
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
  TransactionsView,
  compare,
  dateTime,
  money,
  number,
  quantity,
  sideLabel,
  text,
  upper,
};
