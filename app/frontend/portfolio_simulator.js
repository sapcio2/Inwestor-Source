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

  renderResult(result) {
    const values = {
      "simulator-total": simMoney(result?.projected_total_pln),
      "simulator-cash-after": simMoney(result?.cash_after_pln),
      "simulator-realized": simMoney(result?.realized_pln),
      "simulator-top3": Number.isFinite(Number(result?.top3_pct))
        ? `${simNumber(result.top3_pct, 1)}%`
        : "—",
      "simulator-top5": Number.isFinite(Number(result?.top5_pct))
        ? `${simNumber(result.top5_pct, 1)}%`
        : "—",
    };
    Object.entries(values).forEach(([id, value]) => {
      const node = this.el(id);
      if (node) node.textContent = value;
    });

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
