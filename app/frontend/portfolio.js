const TEXT_FIELDS = new Set(["ticker", "name", "market", "account_type", "sector"]);

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function money(value) {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: "PLN",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

function number(value, digits = 2) {
  return new Intl.NumberFormat("pl-PL", {
    maximumFractionDigits: digits,
  }).format(Number(value || 0));
}

function percent(value) {
  const n = Number(value || 0);
  return `${n > 0 ? "+" : ""}${number(n, 2)}%`;
}

function uniqueValues(items, key) {
  return [...new Set(items.map((item) => String(item[key] || "").trim()).filter(Boolean))]
    .sort((a, b) => a.localeCompare(b, "pl"));
}

class PortfolioView {
  constructor(root = document) {
    this.root = root;
    this.report = null;
    this.positions = [];
    this.filters = { search: "", market: "", account: "", sector: "" };
    this.sort = { key: "value_pln", direction: "desc" };
    this.bind();
  }

  element(id) {
    return this.root.querySelector(`#${id}`);
  }

  bind() {
    this.element("portfolio-search")?.addEventListener("input", (event) => {
      this.filters.search = event.target.value.trim().toLocaleLowerCase("pl");
      this.renderTable();
    });
    this.element("portfolio-market-filter")?.addEventListener("change", (event) => {
      this.filters.market = event.target.value;
      this.renderTable();
    });
    this.element("portfolio-account-filter")?.addEventListener("change", (event) => {
      this.filters.account = event.target.value;
      this.renderTable();
    });
    this.element("portfolio-sector-filter")?.addEventListener("change", (event) => {
      this.filters.sector = event.target.value;
      this.renderTable();
    });
    this.element("portfolio-clear-filters")?.addEventListener("click", () => this.clearFilters());
    this.root.querySelectorAll("[data-sort]").forEach((button) => {
      button.addEventListener("click", () => this.changeSort(button.dataset.sort));
    });
  }

  setData(report) {
    this.report = report;
    this.positions = Array.isArray(report?.positions) ? report.positions : [];
    this.renderSummary();
    this.renderFilterOptions();
    this.renderTable();
    this.renderInsights();
    this.renderAllocations();
    this.renderCashAccounts();
  }

  clearFilters() {
    this.filters = { search: "", market: "", account: "", sector: "" };
    for (const id of ["portfolio-search", "portfolio-market-filter", "portfolio-account-filter", "portfolio-sector-filter"]) {
      const node = this.element(id);
      if (node) node.value = "";
    }
    this.renderTable();
  }

  changeSort(key) {
    if (!key) return;
    if (this.sort.key === key) {
      this.sort.direction = this.sort.direction === "asc" ? "desc" : "asc";
    } else {
      this.sort.key = key;
      this.sort.direction = TEXT_FIELDS.has(key) ? "asc" : "desc";
    }
    this.renderTable();
  }

  filteredPositions() {
    const filtered = this.positions.filter((position) => {
      const searchText = `${position.ticker || ""} ${position.name || ""}`.toLocaleLowerCase("pl");
      return (!this.filters.search || searchText.includes(this.filters.search))
        && (!this.filters.market || position.market === this.filters.market)
        && (!this.filters.account || position.account_type === this.filters.account)
        && (!this.filters.sector || position.sector === this.filters.sector);
    });

    const factor = this.sort.direction === "asc" ? 1 : -1;
    return filtered.sort((a, b) => {
      const left = a[this.sort.key];
      const right = b[this.sort.key];
      if (TEXT_FIELDS.has(this.sort.key)) {
        return String(left || "").localeCompare(String(right || ""), "pl") * factor;
      }
      return (Number(left || 0) - Number(right || 0)) * factor;
    });
  }

  renderSummary() {
    if (!this.report) return;
    const summary = this.report.summary || {};
    this.element("portfolio-value").textContent = money(summary.value_pln);
    this.element("portfolio-position-count").textContent = `${summary.position_count || 0} pozycji`;
    this.element("portfolio-gain").textContent = money(summary.gain_pln);
    this.element("portfolio-gain").className = `summary-value ${Number(summary.gain_pln) >= 0 ? "positive" : "negative"}`;
    this.element("portfolio-gain-pct").textContent = percent(summary.gain_pct);
    this.element("portfolio-cash").textContent = money(summary.available_cash_pln);
    this.element("portfolio-reserved").textContent = `${money(summary.reserved_cash_pln)} zarezerwowane`;
    this.element("portfolio-net-worth").textContent = money(summary.net_worth_pln);
    this.element("portfolio-total-cash").textContent = `${money(summary.total_cash_pln)} gotówki łącznie`;
    this.element("portfolio-count").textContent = `${summary.position_count || 0} pozycji`;
  }

  setSelectOptions(id, values) {
    const select = this.element(id);
    if (!select) return;
    const selected = select.value;
    select.innerHTML = '<option value="">Wszystkie</option>'
      + values.map((value) => `<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`).join("");
    select.value = values.includes(selected) ? selected : "";
  }

  renderFilterOptions() {
    this.setSelectOptions("portfolio-market-filter", uniqueValues(this.positions, "market"));
    this.setSelectOptions("portfolio-account-filter", uniqueValues(this.positions, "account_type"));
    this.setSelectOptions("portfolio-sector-filter", uniqueValues(this.positions, "sector"));
  }

  renderTable() {
    const body = this.element("portfolio-positions-body");
    if (!body) return;
    const positions = this.filteredPositions();

    this.root.querySelectorAll("[data-sort]").forEach((button) => {
      const active = button.dataset.sort === this.sort.key;
      button.dataset.direction = active ? this.sort.direction : "";
      button.setAttribute("aria-sort", active ? (this.sort.direction === "asc" ? "ascending" : "descending") : "none");
    });

    if (positions.length === 0) {
      body.innerHTML = '<tr><td colspan="12" class="empty-state">Brak pozycji spełniających filtry.</td></tr>';
    } else {
      body.innerHTML = positions.map((position) => {
        const gainClass = Number(position.unrealized_pln) >= 0 ? "positive" : "negative";
        return `<tr>
          <td><strong>${escapeHtml(position.ticker)}</strong><small>${escapeHtml(position.currency)}</small></td>
          <td>${escapeHtml(position.name)}</td>
          <td><span class="tag">${escapeHtml(position.market)}</span></td>
          <td>${escapeHtml(position.account_type)}</td>
          <td>${escapeHtml(position.sector || "Nieprzypisany")}</td>
          <td class="numeric">${number(position.shares, 4)}</td>
          <td class="numeric">${number(position.average_price, 4)}</td>
          <td class="numeric">${number(position.current_price, 4)}</td>
          <td class="numeric"><strong>${money(position.value_pln)}</strong></td>
          <td class="numeric ${gainClass}">${money(position.unrealized_pln)}</td>
          <td class="numeric ${gainClass}">${percent(position.return_pct)}</td>
          <td class="numeric">${number(position.position_weight_pct, 2)}%</td>
        </tr>`;
      }).join("");
    }

    const total = positions.reduce((sum, item) => sum + Number(item.value_pln || 0), 0);
    this.element("portfolio-table-summary").textContent = `${positions.length} z ${this.positions.length} pozycji · ${money(total)}`;
  }

  renderInsights() {
    const positions = [...this.positions].sort(
      (left, right) => Number(right.value_pln || 0) - Number(left.value_pln || 0),
    );
    const largest = positions[0];
    const best = [...this.positions].sort(
      (left, right) => Number(right.return_pct || 0) - Number(left.return_pct || 0),
    )[0];
    const top3Weight = positions
      .slice(0, 3)
      .reduce((sum, item) => sum + Number(item.position_weight_pct || 0), 0);

    this.element("portfolio-largest-position").textContent = largest
      ? `${largest.ticker} · ${money(largest.value_pln)}`
      : "Brak pozycji";
    this.element("portfolio-largest-weight").textContent = largest
      ? `${number(largest.position_weight_pct, 1)}% wartości pozycji`
      : "—";
    this.element("portfolio-top3-weight").textContent = `${number(top3Weight, 1)}%`;
    this.element("portfolio-concentration-label").textContent = top3Weight >= 60
      ? "Wysoka koncentracja"
      : top3Weight >= 40
        ? "Umiarkowana koncentracja"
        : "Rozproszony portfel";
    this.element("portfolio-best-position").textContent = best
      ? `${best.ticker} · ${percent(best.return_pct)}`
      : "Brak pozycji";
    this.element("portfolio-best-return").textContent = best
      ? `${money(best.unrealized_pln)} wyniku niezrealizowanego`
      : "—";

    const quoteTimes = this.positions
      .map((position) => ({
        ticker: position.ticker,
        raw: String(position.quote_time || "").trim(),
        date: new Date(position.quote_time),
      }))
      .filter((item) => item.raw && !Number.isNaN(item.date.getTime()))
      .sort((left, right) => left.date - right.date);
    const coverage = this.positions.length
      ? (quoteTimes.length / this.positions.length) * 100
      : 0;
    this.element("portfolio-quotes-freshness").textContent = this.positions.length
      ? `${quoteTimes.length}/${this.positions.length}`
      : "Brak pozycji";
    this.element("portfolio-oldest-quote").textContent = quoteTimes.length
      ? `Najstarsze: ${quoteTimes[0].ticker} · ${quoteTimes[0].date.toLocaleString("pl-PL")}`
      : "Brak znaczników czasu notowań";
    this.element("portfolio-quotes-freshness").className =
      `insight-value ${coverage === 100 ? "positive" : coverage < 70 ? "negative" : ""}`.trim();
  }

  renderAllocation(containerId, items) {
    const container = this.element(containerId);
    if (!container) return;
    if (!items?.length) {
      container.innerHTML = '<p class="muted">Brak danych.</p>';
      return;
    }
    container.innerHTML = items.slice(0, 8).map((item) => `<div class="allocation-row">
      <div><strong>${escapeHtml(item.name)}</strong><span>${money(item.value_pln)}</span></div>
      <div class="allocation-track"><span style="width:${Math.min(100, Math.max(0, Number(item.weight_pct || 0)))}%"></span></div>
      <b>${number(item.weight_pct, 1)}%</b>
    </div>`).join("");
  }

  renderAllocations() {
    this.renderAllocation("portfolio-market-allocation", this.report?.allocation?.markets || []);
    this.renderAllocation("portfolio-sector-allocation", this.report?.allocation?.sectors || []);
    this.renderAllocation("portfolio-account-allocation", this.report?.allocation?.account_types || []);
    this.renderAllocation("portfolio-currency-allocation", this.report?.allocation?.currencies || []);
  }

  renderCashAccounts() {
    const container = this.element("portfolio-cash-accounts");
    const accounts = this.report?.cash?.accounts || [];
    if (!container) return;
    if (!accounts.length) {
      container.innerHTML = '<p class="muted">Brak danych.</p>';
      return;
    }
    container.innerHTML = accounts.map((account) => `<div class="cash-row">
      <div><strong>${escapeHtml(account.account_number)}</strong><span>Dostępne ${money(account.available)}</span></div>
      <div class="numeric"><strong>${money(account.total)}</strong><span>Rezerwa ${money(account.reserved)}</span></div>
    </div>`).join("");
  }
}

export { PortfolioView, escapeHtml, money, number, percent };
