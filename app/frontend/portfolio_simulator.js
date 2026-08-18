function simEscape(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function simNumber(value, digits = 2) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return new Intl.NumberFormat("pl-PL", {
    maximumFractionDigits: digits,
  }).format(n);
}

function simMoney(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: "PLN",
    maximumFractionDigits: 2,
  }).format(n);
}

function simSignedMoney(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  if (Math.abs(n) < 0.005) return simMoney(0);
  return `${n > 0 ? "+" : "−"}${simMoney(Math.abs(n))}`;
}

function simSignedPp(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  if (Math.abs(n) < 0.005) return "0,00 pp";
  return `${n > 0 ? "+" : "−"}${simNumber(Math.abs(n), 2)} pp`;
}

function simSignedNumber(value, digits = 2) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  if (Math.abs(n) < 1e-9) return simNumber(0, digits);
  return `${n > 0 ? "+" : "−"}${simNumber(Math.abs(n), digits)}`;
}

async function simRequest(url, options = {}) {
  const response = await fetch(url, {
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const body = await response.json();
      detail = body?.detail || detail;
    } catch (_error) {}
    throw new Error(detail);
  }
  return response.json();
}

class PortfolioSimulatorView {
  constructor(root = document) {
    this.root = root;
    this.actions = [];
    this.instruments = [];
    this.bound = false;
    this.loaded = false;
    this.context = {};
  }

  el(id) {
    return this.root.querySelector(`#${id}`);
  }

  setMessage(text = "", kind = "neutral") {
    const node = this.el("portfolio-simulator-message");
    if (!node) return;
    node.hidden = !text;
    node.textContent = text;
    node.className = `operation-message simulator-message-${kind}`;
  }

  bind() {
    if (this.bound) return;
    this.bound = true;

    this.el("portfolio-simulator-refresh")?.addEventListener(
      "click",
      () => this.loadInstruments(true),
    );
    this.el("simulator-add-action")?.addEventListener(
      "click",
      () => this.addAction(),
    );
    this.el("simulator-clear-actions")?.addEventListener("click", () => {
      this.actions = [];
      this.renderActions();
      this.setMessage("Wyczyszczono scenariusz.");
    });
    this.el("simulator-run")?.addEventListener("click", () => this.run());
    this.el("simulator-historical-run")?.addEventListener(
      "click",
      () => this.runHistoricalScenario(),
    );

    this.el("simulator-actions-body")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-remove-simulator-action]");
      if (!button) return;
      const index = Number(button.dataset.removeSimulatorAction);
      if (!Number.isInteger(index)) return;
      this.actions.splice(index, 1);
      this.renderActions();
    });
  }

  async activate() {
    this.bind();
    await this.loadInstruments();
  }

  async loadInstruments(force = false) {
    if (this.loaded && !force) return;
    this.setMessage("Pobieranie instrumentów…", "pending");
    try {
      const data = await simRequest(
        "/api/v1/portfolio/simulator/instruments",
      );
      this.instruments = Array.isArray(data?.items) ? data.items : [];
      this.loaded = true;

      const context = data?.context || {};
      this.context = context;
      const availableCash = Number(context.available_cash_pln);
      const cashInput = this.el("simulator-starting-cash");
      if (cashInput && Number.isFinite(availableCash)) {
        cashInput.value = String(Math.max(0, availableCash).toFixed(2));
      }
      const cashHint = this.el("simulator-cash-hint");
      if (cashHint && Number.isFinite(availableCash)) {
        cashHint.textContent = (
          `Rzeczywista dostępna gotówka: ${simMoney(availableCash)}. `
          + "Możesz ją zmienić tylko dla tego hipotetycznego scenariusza."
        );
      }

      const select = this.el("simulator-ticker");
      if (select) {
        select.innerHTML = this.instruments.length
          ? this.instruments.map((item) => (
              `<option value="${simEscape(item.ticker)}">`
              + `${simEscape(item.ticker)} — ${simEscape(item.name || item.ticker)}`
              + `${item.market ? ` (${simEscape(item.market)})` : ""}`
              + "</option>"
            )).join("")
          : '<option value="">Brak instrumentów</option>';
      }

      this.setMessage(
        this.instruments.length
          ? `Dostępne instrumenty: ${this.instruments.length}.`
          : "Brak instrumentów do symulacji.",
        this.instruments.length ? "success" : "neutral",
      );
    } catch (error) {
      this.setMessage(
        `Nie udało się pobrać instrumentów: ${error?.message || error}`,
        "error",
      );
    }
  }

  addAction() {
    const ticker = String(
      this.el("simulator-ticker")?.value || "",
    ).trim().toUpperCase();
    const side = String(
      this.el("simulator-side")?.value || "BUY",
    ).trim().toUpperCase();
    const quantity = Number(this.el("simulator-quantity")?.value || 0);
    const price = Number(this.el("simulator-price")?.value || 0);

    if (!ticker) {
      this.setMessage("Wybierz instrument.", "error");
      return;
    }
    if (!(quantity > 0)) {
      this.setMessage("Liczba akcji musi być dodatnia.", "error");
      return;
    }
    if (price < 0) {
      this.setMessage("Cena nie może być ujemna.", "error");
      return;
    }

    this.actions.push({ ticker, side, quantity, price });
    this.renderActions();
    this.setMessage(
      `Dodano ${side} ${simNumber(quantity, 4)} × ${ticker}.`,
      "success",
    );
  }

  renderActions() {
    const body = this.el("simulator-actions-body");
    if (!body) return;

    if (!this.actions.length) {
      body.innerHTML = (
        '<tr><td colspan="6" class="empty-state">'
        + "Dodaj pierwszą operację do scenariusza.</td></tr>"
      );
      return;
    }

    body.innerHTML = this.actions.map((action, index) => `
      <tr>
        <td>${index + 1}</td>
        <td><strong>${simEscape(action.ticker)}</strong></td>
        <td>${simEscape(action.side)}</td>
        <td class="numeric">${simNumber(action.quantity, 4)}</td>
        <td class="numeric">${
          action.price > 0 ? simNumber(action.price, 4) : "bieżąca"
        }</td>
        <td>
          <button
            class="button button-secondary"
            type="button"
            data-remove-simulator-action="${index}"
          >Usuń</button>
        </td>
      </tr>
    `).join("");
  }

  async run() {
    if (!this.actions.length) {
      this.setMessage("Dodaj co najmniej jedną operację.", "error");
      return;
    }

    const startingCash = Number(
      this.el("simulator-starting-cash")?.value || 0,
    );
    const maxWeight = Number(
      this.el("simulator-max-weight")?.value || 0,
    );

    if (startingCash < 0) {
      this.setMessage(
        "Gotówka początkowa nie może być ujemna.",
        "error",
      );
      return;
    }
    if (!(maxWeight > 0 && maxWeight <= 100)) {
      this.setMessage(
        "Maksymalna waga musi mieścić się w zakresie 0–100%.",
        "error",
      );
      return;
    }

    this.setMessage("Liczenie symulacji…", "pending");

    try {
      const result = await simRequest(
        "/api/v1/portfolio/simulator/run",
        {
          method: "POST",
          body: JSON.stringify({
            actions: this.actions,
            starting_cash_pln: startingCash,
            max_position_pct: maxWeight,
          }),
        },
      );
      this.renderResult(result);
      this.setMessage(
        "Symulacja zakończona. Nie zapisano żadnych zleceń ani transakcji.",
        "success",
      );
    } catch (error) {
      this.setMessage(
        `Symulacja nie powiodła się: ${error?.message || error}`,
        "error",
      );
    }
  }

  renderFeasibility(result) {
    const node = this.el("simulator-feasibility");
    if (!node) return;

    const feasibility = result?.feasibility || {};
    const status = String(feasibility.status || "").toUpperCase();
    if (!status) {
      node.hidden = true;
      return;
    }

    node.hidden = false;
    node.classList.remove(
      "simulator-feasibility-ok",
      "simulator-feasibility-warning",
      "simulator-feasibility-danger",
    );

    const title = this.el("simulator-feasibility-title");
    const message = this.el("simulator-feasibility-message");
    const badge = this.el("simulator-feasibility-badge");

    if (status === "OK") {
      node.classList.add("simulator-feasibility-ok");
      if (title) title.textContent = "Scenariusz zachowuje zapas gotówki";
      if (message) {
        message.textContent = (
          "Po wykonaniu scenariusza pozostaje co najmniej ustawiony "
          + "minimalny zapas gotówki."
        );
      }
      if (badge) badge.textContent = "WYKONALNY";
    } else if (status === "NEGATIVE_CASH") {
      node.classList.add("simulator-feasibility-danger");
      if (title) title.textContent = "Scenariusz jest niewykonalny gotówkowo";
      if (message) {
        message.textContent = (
          `Po operacjach gotówka spada poniżej zera o `
          + `${simMoney(feasibility.negative_cash_shortfall_pln)}.`
        );
      }
      if (badge) badge.textContent = "BRAK GOTÓWKI";
    } else if (status === "RESERVE_BREACH") {
      node.classList.add("simulator-feasibility-warning");
      if (title) title.textContent = "Scenariusz narusza ustawiony zapas gotówki";
      if (message) {
        message.textContent = (
          `Do zachowania zapasu ${simNumber(feasibility.reserve_pct, 2)}% `
          + `brakuje ${simMoney(feasibility.reserve_shortfall_pln)}.`
        );
      }
      if (badge) badge.textContent = "PONIŻEJ ZAPASU";
    } else {
      node.classList.add("simulator-feasibility-warning");
      if (title) title.textContent = "Nieznany status wykonalności scenariusza";
      if (message) {
        message.textContent = (
          "Backend zwrócił nierozpoznany status wykonalności. "
          + "Sprawdź szczegóły scenariusza."
        );
      }
      if (badge) badge.textContent = "SPRAWDŹ";
    }

    const fields = {
      "simulator-feasibility-cash": simMoney(feasibility.starting_cash_pln),
      "simulator-feasibility-reserve": (
        `${simMoney(feasibility.required_reserve_pln)} `
        + `(${simNumber(feasibility.reserve_pct, 2)}%)`
      ),
      "simulator-feasibility-budget": simMoney(feasibility.safe_buy_budget_pln),
      "simulator-feasibility-buys": simMoney(feasibility.buy_total_pln),
      "simulator-feasibility-after": simMoney(feasibility.cash_after_pln),
      "simulator-feasibility-shortfall": simMoney(
        feasibility.reserve_shortfall_pln,
      ),
    };
    Object.entries(fields).forEach(([id, value]) => {
      const element = this.el(id);
      if (element) element.textContent = value;
    });

    const suggestion = this.el("simulator-feasibility-suggestion");
    if (suggestion) {
      const quantity = Number(feasibility.suggested_max_quantity);
      const ticker = String(feasibility.suggested_ticker || "");
      if (
        status !== "OK"
        && ticker
        && Number.isFinite(quantity)
        && quantity >= 0
      ) {
        suggestion.hidden = false;
        suggestion.textContent = (
          quantity > 0
            ? `Przy tym zapasie gotówki orientacyjny maksymalny bezpieczny `
              + `zakup ${ticker} to ${simNumber(quantity, 0)} szt.`
            : `Przy tym zapasie gotówki nie ma obecnie bezpiecznego budżetu `
              + `na zakup ${ticker}.`
        );
      } else {
        suggestion.hidden = true;
        suggestion.textContent = "";
      }
    }
  }

  renderComparison(result) {
    const body = this.el("simulator-comparison-body");
    if (!body) return;

    const comparison = result?.comparison || {};
    const before = comparison.before || {};
    const after = comparison.after || {};
    const delta = comparison.delta || {};

    // RC1.17.0b FIX1 — backward-compatible result fallback.
    // RC1.17.0a exposed these root fields directly. Keeping them readable
    // makes the enhanced Before/After view compatible with the foundation
    // contract and with older backend-shaped results.
    const legacyProjectedTotal = Number(result?.projected_total_pln);
    const legacyCashAfter = Number(result?.cash_after_pln);
    const legacyRealized = Number(result?.realized_pln);
    const legacyTop3 = Number(result?.top3_pct);
    const legacyTop5 = Number(result?.top5_pct);

    const beforePositions = Number(before.positions_value_pln);
    const beforeCash = Number(before.cash_pln);
    const beforeTotal = Number(before.total_pln);
    const afterPositions = Number(after.positions_value_pln);
    const afterCash = Number(after.cash_pln);
    const afterTotal = Number(after.total_pln);

    const resolvedBeforePositions = Number.isFinite(beforePositions)
      ? beforePositions
      : Number(result?.initial_positions_value_pln);
    const resolvedBeforeCash = Number.isFinite(beforeCash)
      ? beforeCash
      : Number(result?.starting_cash_pln);
    const resolvedBeforeTotal = Number.isFinite(beforeTotal)
      ? beforeTotal
      : resolvedBeforePositions + resolvedBeforeCash;

    const resolvedAfterCash = Number.isFinite(afterCash)
      ? afterCash
      : legacyCashAfter;
    const resolvedAfterTotal = Number.isFinite(afterTotal)
      ? afterTotal
      : legacyProjectedTotal;
    const resolvedAfterPositions = Number.isFinite(afterPositions)
      ? afterPositions
      : Number(result?.projected_positions_value_pln);

    const resolvedBeforeTop3 = Number(before.top3_pct);
    const resolvedAfterTop3 = Number.isFinite(Number(after.top3_pct))
      ? Number(after.top3_pct)
      : legacyTop3;
    const resolvedBeforeTop5 = Number(before.top5_pct);
    const resolvedAfterTop5 = Number.isFinite(Number(after.top5_pct))
      ? Number(after.top5_pct)
      : legacyTop5;

    const rows = [
      [
        "Wartość pozycji",
        simMoney(resolvedBeforePositions),
        simMoney(resolvedAfterPositions),
        simSignedMoney(
          Number.isFinite(Number(delta.positions_value_pln))
            ? delta.positions_value_pln
            : resolvedAfterPositions - resolvedBeforePositions
        ),
      ],
      [
        "Gotówka scenariusza",
        simMoney(resolvedBeforeCash),
        simMoney(resolvedAfterCash),
        simSignedMoney(
          Number.isFinite(Number(delta.cash_pln))
            ? delta.cash_pln
            : resolvedAfterCash - resolvedBeforeCash
        ),
      ],
      [
        "Wartość łącznie",
        simMoney(resolvedBeforeTotal),
        simMoney(resolvedAfterTotal),
        simSignedMoney(
          Number.isFinite(Number(delta.total_pln))
            ? delta.total_pln
            : resolvedAfterTotal - resolvedBeforeTotal
        ),
      ],
      [
        "TOP 3 koncentracja",
        `${simNumber(resolvedBeforeTop3, 2)}%`,
        `${simNumber(resolvedAfterTop3, 2)}%`,
        simSignedPp(
          Number.isFinite(Number(delta.top3_pp))
            ? delta.top3_pp
            : resolvedAfterTop3 - resolvedBeforeTop3
        ),
      ],
      [
        "TOP 5 koncentracja",
        `${simNumber(resolvedBeforeTop5, 2)}%`,
        `${simNumber(resolvedAfterTop5, 2)}%`,
        simSignedPp(
          Number.isFinite(Number(delta.top5_pp))
            ? delta.top5_pp
            : resolvedAfterTop5 - resolvedBeforeTop5
        ),
      ],
      [
        "Największa pozycja",
        `${simEscape(before.largest_position_ticker || "—")} · ${simNumber(before.largest_position_pct, 2)}%`,
        `${simEscape(after.largest_position_ticker || "—")} · ${simNumber(after.largest_position_pct, 2)}%`,
        simSignedPp(delta.largest_position_pp),
      ],
      [
        "Liczba pozycji",
        simNumber(before.position_count, 0),
        simNumber(after.position_count, 0),
        simSignedNumber(delta.position_count, 0),
      ],
    ];

    body.innerHTML = rows.map(([label, beforeValue, afterValue, change]) => `
      <tr>
        <td><strong>${label}</strong></td>
        <td class="numeric">${beforeValue}</td>
        <td class="numeric">${afterValue}</td>
        <td class="numeric simulator-delta">${change}</td>
      </tr>
    `).join("");
  }

  renderChanges(result) {
    const body = this.el("simulator-changes-body");
    if (!body) return;

    const changes = Array.isArray(result?.changes) ? result.changes : [];
    if (!changes.length) {
      body.innerHTML = (
        '<tr><td colspan="6" class="empty-state">'
        + "Scenariusz nie zmienił żadnej pozycji.</td></tr>"
      );
      return;
    }

    body.innerHTML = changes.map((row) => `
      <tr>
        <td>
          <strong>${simEscape(row.ticker)}</strong>
          <br><span class="muted">${simEscape(row.name || "")}</span>
        </td>
        <td class="numeric">${simNumber(row.before_shares, 4)}</td>
        <td class="numeric">${simNumber(row.after_shares, 4)}</td>
        <td class="numeric">${simNumber(row.before_weight_pct, 2)}%</td>
        <td class="numeric">${simNumber(row.after_weight_pct, 2)}%</td>
        <td class="numeric simulator-delta">${simSignedPp(row.weight_delta_pp)}</td>
      </tr>
    `).join("");
  }

  renderResult(result) {
    this.renderFeasibility(result);
    this.renderComparison(result);
    this.renderChanges(result);

    const realizedNote = this.el("simulator-realized-note");
    if (realizedNote) {
      const realized = Number.isFinite(Number(result?.realized_pln))
        ? Number(result.realized_pln)
        : 0;
      realizedNote.textContent = (
        `Wynik zrealizowany: ${simMoney(realized)}`
      );
    }

    const positions = Array.isArray(result?.positions)
      ? result.positions
      : [];
    const positionsBody = this.el("simulator-positions-body");
    if (positionsBody) {
      positionsBody.innerHTML = positions.length
        ? positions.map((row) => `
          <tr>
            <td>
              <strong>${simEscape(row.ticker)}</strong>
              <br><span class="muted">${simEscape(row.name || "")}</span>
            </td>
            <td class="numeric">${simNumber(row.shares, 4)}</td>
            <td class="numeric">${simNumber(row.avg_price, 4)}</td>
            <td class="numeric">${simNumber(row.price, 4)}</td>
            <td class="numeric">${simMoney(row.value_pln)}</td>
            <td class="numeric">${simMoney(row.gain_pln)}</td>
            <td class="numeric">${simNumber(row.return_pct, 2)}%</td>
            <td class="numeric">${simNumber(row.weight_pct, 2)}%</td>
          </tr>
        `).join("")
        : '<tr><td colspan="8" class="empty-state">Brak pozycji po symulacji.</td></tr>';
    }

    const stress = Array.isArray(result?.stress) ? result.stress : [];
    const stressBody = this.el("simulator-stress-body");
    if (stressBody) {
      stressBody.innerHTML = stress.length
        ? stress.map((row) => `
          <tr>
            <td>${
              Number(row.change_pct) > 0 ? "+" : ""
            }${simNumber(row.change_pct, 0)}%</td>
            <td class="numeric">${simMoney(row.portfolio_value)}</td>
            <td class="numeric">${simMoney(row.difference)}</td>
          </tr>
        `).join("")
        : '<tr><td colspan="3" class="empty-state">Brak danych stress testu.</td></tr>';
    }

    const warnings = Array.isArray(result?.warnings)
      ? result.warnings
      : [];
    const warningsNode = this.el("simulator-warnings");
    if (warningsNode) {
      warningsNode.innerHTML = warnings.length
        ? `<ul>${warnings.map(
            (item) => `<li>${simEscape(item)}</li>`,
          ).join("")}</ul>`
        : '<p class="positive">Brak ostrzeżeń mechanicznych.</p>';
    }
  }
}

export { PortfolioSimulatorView };

PortfolioSimulatorView.prototype.runHistoricalScenario = async function() {
  const ticker = String(this.el("simulator-ticker")?.value || "").trim().toUpperCase();
  const quantity = Number(this.el("simulator-quantity")?.value || 1);
  const horizon = Number(this.el("simulator-historical-horizon")?.value || 12);
  const target = this.el("simulator-historical-results");

  if (!target) return;
  if (!ticker) {
    target.innerHTML = '<p class="empty-state">Najpierw wybierz instrument.</p>';
    return;
  }
  if (!(quantity > 0)) {
    target.innerHTML = '<p class="empty-state">Liczba akcji musi być dodatnia.</p>';
    return;
  }

  const instrument = this.instruments.find(
    (item) => String(item?.ticker || "").toUpperCase() === ticker,
  ) || {};
  const market = String(instrument.market || "");
  target.innerHTML = '<p class="empty-state">Liczenie historycznych okien…</p>';

  try {
    const params = new URLSearchParams({
      market,
      horizon_months: String(horizon),
      quantity: String(quantity),
    });
    const result = await simRequest(
      `/api/v1/portfolio/simulator/scenario-analysis/${encodeURIComponent(ticker)}?${params}`,
    );

    const stats = result?.return_stats || {};
    const drawdown = result?.drawdown_stats || {};
    const reference = result?.reference || {};
    const scenarios = reference?.scenario_values_native || {};
    const currency = simEscape(result?.currency || instrument.currency || "");
    const ok = result?.status === "OK";

    const pct = (value) => {
      const n = Number(value);
      if (!Number.isFinite(n)) return "—";
      return `${n > 0 ? "+" : ""}${simNumber(n, 2)}%`;
    };
    const nativeValue = (value) => {
      const n = Number(value);
      if (!Number.isFinite(n)) return "—";
      return `${simNumber(n, 2)} ${currency}`;
    };

    const best = result?.best_period || {};
    const worst = result?.worst_period || {};
    const interpretation = result?.interpretation || {};
    const interpretationOk = interpretation?.status === "OK";
    const interpretationHtml = interpretationOk ? `
      <section class="simulator-historical-interpretation">
        <div class="simulator-historical-interpretation-heading">
          <div>
            <span class="section-label">Interpretacja historii</span>
            <strong>${simEscape(interpretation.headline || "Profil historyczny")}</strong>
          </div>
          <span class="simulator-history-profile">${simEscape(interpretation.profile || "")}</span>
        </div>
        <div class="simulator-history-classification">
          <div data-history-potential="${simEscape(interpretation.potential_level || "")}">
            <span>Potencjał historyczny</span>
            <strong>${simEscape(interpretation.potential_label || "—")}</strong>
          </div>
          <div data-history-risk="${simEscape(interpretation.risk_level || "")}">
            <span>Ryzyko historyczne</span>
            <strong>${simEscape(interpretation.risk_label || "—")}</strong>
          </div>
          <div data-history-repeatability="${simEscape(interpretation.repeatability_level || "")}">
            <span>Powtarzalność dodatnich okresów</span>
            <strong>${simEscape(interpretation.repeatability_label || "—")}</strong>
          </div>
        </div>
        <p class="simulator-history-summary">${simEscape(interpretation.summary || "")}</p>
        ${
          Array.isArray(interpretation.cautions) && interpretation.cautions.length
            ? `<ul class="simulator-history-cautions">${
                interpretation.cautions.map((item) => `<li>${simEscape(item)}</li>`).join("")
              }</ul>`
            : ""
        }
        <p class="muted simulator-history-disclaimer">${simEscape(
          interpretation.disclaimer || "To interpretacja historii, nie prognoza.",
        )}</p>
      </section>
    ` : "";

    target.innerHTML = `
      <div class="simulator-historical-status ${ok ? "is-ok" : "is-warning"}">
        <strong>${ok ? "Dane wystarczające" : "Ograniczona historia"}</strong>
        <span>${simNumber(result?.window_count || 0, 0)} pełnych okien · ${simEscape(result?.history_from || "—")} → ${simEscape(result?.history_to || "—")}</span>
      </div>
      ${result?.reason ? `<p class="simulator-historical-reason">${simEscape(result.reason)}</p>` : ""}
      ${interpretationHtml}
      <div class="simulator-historical-metrics">
        <div><span>Mediana wyniku</span><strong>${pct(stats.median_pct)}</strong></div>
        <div><span>Słaby scenariusz P10</span><strong>${pct(stats.p10_pct)}</strong></div>
        <div><span>Dobry scenariusz P90</span><strong>${pct(stats.p90_pct)}</strong></div>
        <div><span>Dodatnie okresy</span><strong>${simNumber(stats.positive_windows_pct, 1)}%</strong></div>
        <div><span>Najgorszy okres</span><strong>${pct(stats.worst_pct)}</strong></div>
        <div><span>Najgorsze obsunięcie</span><strong>${pct(drawdown.worst_max_drawdown_pct)}</strong></div>
      </div>
      <div class="simulator-historical-scenarios">
        <div><span>Dziś (${simNumber(reference.quantity || quantity, 2)} akcji)</span><strong>${nativeValue(reference.current_value_native)}</strong></div>
        <div class="scenario-poor"><span>Historyczne P10 po ${simNumber(result?.horizon_months || horizon, 0)} mies.</span><strong>${nativeValue(scenarios.p10)}</strong></div>
        <div class="scenario-typical"><span>Historyczna mediana</span><strong>${nativeValue(scenarios.median)}</strong></div>
        <div class="scenario-good"><span>Historyczne P90</span><strong>${nativeValue(scenarios.p90)}</strong></div>
      </div>
      <div class="simulator-historical-periods">
        <p><strong>Najlepszy okres:</strong> ${simEscape(best.start_date || "—")} → ${simEscape(best.end_date || "—")} (${pct(best.return_pct)})</p>
        <p><strong>Najgorszy okres:</strong> ${simEscape(worst.start_date || "—")} → ${simEscape(worst.end_date || "—")} (${pct(worst.return_pct)}; max drawdown ${pct(worst.max_drawdown_pct)})</p>
      </div>
      <p class="muted simulator-historical-disclaimer">${simEscape(result?.disclaimer || "Statystyka historyczna, nie prognoza.")}</p>
    `;
  } catch (error) {
    target.innerHTML = `<p class="empty-state">Nie udało się policzyć analizy: ${simEscape(error?.message || error)}</p>`;
  }
};
