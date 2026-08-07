function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatNumber(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "—";
  return new Intl.NumberFormat("pl-PL", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value));
}

const RATING_LABELS = {
  EXCELLENT: "Excellent",
  GOOD: "Good",
  WATCH: "Watch",
  RISK: "Risk",
  DISTRESS: "Distress",
  INCOMPLETE: "Incomplete",
};

export class FinancialHealthView {
  constructor(documentRef, api) {
    this.document = documentRef;
    this.api = api;
    this.loading = false;
    this.bind();
  }

  el(id) {
    return this.document.querySelector(`#${id}`);
  }

  bind() {
    this.el("financial-health-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      this.load();
    });
  }

  setMessage(text, error = false) {
    const node = this.el("financial-health-message");
    if (!node) return;
    node.textContent = text || "";
    node.hidden = !text;
    node.className = error ? "operation-message negative" : "operation-message";
  }

  setValue(id, value) {
    const node = this.el(id);
    if (node) node.textContent = value;
  }

  async load() {
    if (this.loading) return;
    const market = String(this.el("financial-health-market")?.value || "").trim().toUpperCase();
    const ticker = String(this.el("financial-health-ticker")?.value || "").trim().toUpperCase();
    if (!market || !ticker) return;

    this.loading = true;
    const button = this.el("financial-health-form")?.querySelector('button[type="submit"]');
    if (button) button.disabled = true;
    this.setMessage(`Analiza Financial Health ${market}:${ticker}…`);

    try {
      const result = await this.api.getFinancialHealth(market, ticker);
      this.render(result);
      this.setMessage("");
    } catch (error) {
      this.el("financial-health-result")?.setAttribute("hidden", "");
      this.setMessage(error?.message || "Nie udało się pobrać Financial Health.", true);
    } finally {
      if (button) button.disabled = false;
      this.loading = false;
    }
  }

  render(result) {
    const score = result.score === null || result.score === undefined
      ? "—"
      : `${formatNumber(result.score, 1)} / 100`;
    this.setValue("financial-health-score", score);
    this.setValue(
      "financial-health-rating",
      RATING_LABELS[result.rating] || result.rating || "Incomplete",
    );
    this.setValue(
      "financial-health-confidence",
      `${formatNumber(result.confidence_pct, 1)}%`,
    );
    this.setValue(
      "financial-health-severity",
      result.highest_severity || "INFO",
    );
    this.setValue(
      "financial-health-summary",
      result.summary || "Brak podsumowania.",
    );

    const resultNode = this.el("financial-health-result");
    if (resultNode) {
      resultNode.dataset.rating = result.rating || "INCOMPLETE";
      resultNode.dataset.severity = result.highest_severity || "INFO";
    }

    const flags = this.el("financial-health-flags");
    if (flags) {
      const items = result.risk_flags || [];
      flags.innerHTML = items.length
        ? items.map((item) => `
          <li class="financial-health-flag" data-severity="${escapeHtml(item.severity)}">
            <strong>${escapeHtml(item.title)}</strong>
            <span>${escapeHtml(item.explanation)}</span>
            <small>${escapeHtml(item.source)} · ${escapeHtml(item.code)}</small>
          </li>
        `).join("")
        : '<li class="financial-health-empty">Brak aktywnych flag ryzyka.</li>';
    }

    const drivers = this.el("financial-health-drivers-body");
    if (drivers) {
      const items = result.drivers || [];
      drivers.innerHTML = items.length
        ? items.map((item) => `
          <tr>
            <td><strong>${escapeHtml(item.model)}</strong></td>
            <td class="numeric">${formatNumber(item.normalized_score, 1)}</td>
            <td class="numeric">${formatNumber(Number(item.weight) * 100, 0)}%</td>
            <td class="numeric">${formatNumber(item.weighted_contribution, 1)}</td>
          </tr>
        `).join("")
        : '<tr><td colspan="4" class="empty-state">Brak dostępnych driverów.</td></tr>';
    }

    this.el("financial-health-result")?.removeAttribute("hidden");
  }
}
