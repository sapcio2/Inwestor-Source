const LABELS = {
  ANALYZE_NOW: "ANALIZUJ TERAZ",
  REVIEW: "PRZEJRZYJ",
  MONITOR: "MONITORUJ",
  SKIP: "POMIŃ",
};

function fmt(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n.toFixed(1) : "—";
}

function pct(value) {
  const n = Number(value);
  return Number.isFinite(n) ? `${n.toFixed(0)}%` : "—";
}

export function renderCompositeActionQueue(root, data) {
  if (!root) return;
  const items = Array.isArray(data?.items) ? data.items : [];
  const counts = data?.counts || {};

  root.innerHTML = `
    <div class="action-queue__summary">
      <span>Analizuj teraz <strong>${counts.ANALYZE_NOW || 0}</strong></span>
      <span>Przejrzyj <strong>${counts.REVIEW || 0}</strong></span>
      <span>Monitoruj <strong>${counts.MONITOR || 0}</strong></span>
      <span>Auto trading <strong>${data?.automatic_trading ? "ON" : "OFF"}</strong></span>
    </div>

    ${items.length ? `
      <div class="action-queue__table-wrap">
        <table class="action-queue__table">
          <thead><tr>
            <th>#</th><th>Instrument</th><th>Działanie</th><th>Priorytet</th>
            <th>Score</th><th>Coverage</th><th>Confidence</th><th>Jakość danych</th><th>Uzasadnienie</th>
          </tr></thead>
          <tbody>
            ${items.map((item, index) => `
              <tr class="action-queue__row" data-queue-action="${item.queue_action}" data-market="${item.market}" data-ticker="${item.ticker}" tabindex="0">
                <td>${index + 1}</td>
                <td><strong>${item.market}:${item.ticker}</strong><small>${item.name || ""}</small></td>
                <td><strong>${LABELS[item.queue_action] || item.queue_action}</strong></td>
                <td>${item.priority_action}</td>
                <td>${fmt(item.score)}</td>
                <td>${pct(item.coverage_pct)}</td>
                <td>${pct(item.confidence_pct)}</td>
                <td><strong>${item.data_quality_label || "—"}</strong><small>${item.decision_ready ? "gotowe do decyzji" : "wynik wstępny"}</small></td>
                <td class="action-queue__reason">${item.reason}${item.data_quality_reason ? `<small>${item.data_quality_reason}</small>` : ""}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    ` : `<div class="action-queue__empty">Brak kandydatów dla aktualnych filtrów.</div>`}
  `;
}

export function renderCompositeActionQueueError(root, message) {
  if (!root) return;
  root.innerHTML = `<div class="action-queue__empty">${message || "Nie udało się pobrać Action Queue."}</div>`;
}
