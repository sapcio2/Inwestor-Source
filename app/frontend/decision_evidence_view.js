function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function fmt(value) {
  if (value === null || value === undefined || value === "") return "—";
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(1) : esc(value);
}

function evidenceList(items, emptyText) {
  const rows = Array.isArray(items) ? items : [];
  if (!rows.length) {
    return `<p class="decision-evidence__empty">${esc(emptyText)}</p>`;
  }

  return `
    <div class="decision-evidence__list">
      ${rows.map((item) => `
        <article class="decision-evidence__item decision-evidence__item--${esc(
          String(item?.direction || "unknown").toLowerCase()
        )}">
          <div class="decision-evidence__item-head">
            <strong>${esc(item?.label || item?.code || "Dowód")}</strong>
            <span>${fmt(item?.value)}</span>
          </div>
          <div class="decision-evidence__meta">
            <span>${esc(item?.category || "")}</span>
            <span>Confidence: ${fmt(item?.confidence_pct)}%</span>
          </div>
          ${item?.reason ? `<p>${esc(item.reason)}</p>` : ""}
        </article>
      `).join("")}
    </div>
  `;
}

export function renderDecisionEvidence(root, data) {
  if (!root) return;

  root.querySelector("#decision-evidence-context")?.remove();

  const hasEvidence = (
    Array.isArray(data?.positive_evidence) ||
    Array.isArray(data?.negative_evidence) ||
    Array.isArray(data?.neutral_evidence) ||
    Array.isArray(data?.missing_evidence)
  );

  if (!hasEvidence) return;

  const section = document.createElement("section");
  section.id = "decision-evidence-context";
  section.className = "decision-evidence";

  section.innerHTML = `
    <div class="decision-evidence__header">
      <div>
        <div class="eyebrow">RC1.8.1c</div>
        <h3>Decision Evidence</h3>
        <p>
          Jawne przesłanki stojące za analizą. Evidence nie nadpisuje
          rekomendacji — pokazuje, na czym jest ona oparta.
        </p>
      </div>
      <div class="decision-evidence__quality">
        <span>Jakość dowodów</span>
        <strong>${esc(data?.evidence_quality || "INSUFFICIENT")}</strong>
      </div>
    </div>

    <div class="decision-evidence__context">
      <article>
        <span>Kontekst rynku</span>
        <strong>${esc(data?.market_state || "UNKNOWN")}</strong>
        <small>Szerokość: ${esc(data?.market_breadth_state || "UNKNOWN")}</small>
      </article>
      <article>
        <span>Ograniczenie portfela</span>
        <strong>${esc(data?.portfolio_constraint || "UNKNOWN")}</strong>
        <small>${esc(data?.portfolio_constraint_reason || "Brak dodatkowego opisu.")}</small>
      </article>
    </div>

    <div class="decision-evidence__grid">
      <section>
        <h4>Za decyzją</h4>
        ${evidenceList(data?.positive_evidence, "Brak wyraźnych pozytywnych przesłanek.")}
      </section>
      <section>
        <h4>Przeciw / ryzyka</h4>
        ${evidenceList(data?.negative_evidence, "Brak wyraźnych negatywnych przesłanek.")}
      </section>
      <section>
        <h4>Neutralne</h4>
        ${evidenceList(data?.neutral_evidence, "Brak neutralnych przesłanek.")}
      </section>
      <section>
        <h4>Brakujące dane</h4>
        ${evidenceList(data?.missing_evidence, "Brakujące dane nie zostały wykryte.")}
      </section>
    </div>
  `;

  root.appendChild(section);
}
