const COMPOSITE_LABELS = {
  STRONG_BUY: "MOCNE KUP",
  BUY: "KUP",
  HOLD: "TRZYMAJ",
  REDUCE: "REDUKUJ",
  SELL: "SPRZEDAJ",
  INCOMPLETE: "NIEPEŁNY",
};

function compositeText(value, fallback = "—") {
  return value === null || value === undefined || value === "" ? fallback : String(value);
}

function compositeNumber(value, digits = 1) {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : "—";
}

export function renderCompositeRating(root, data) {
  if (!root) return;
  const components = Array.isArray(data?.components) ? data.components : [];
  const rating = compositeText(data?.rating, "INCOMPLETE");
  const ratingLabel = COMPOSITE_LABELS[rating] || rating;

  root.innerHTML = `
    <div class="composite-rating__hero">
      <div>
        <div class="composite-rating__eyebrow">Composite Investment Score</div>
        <div class="composite-rating__score">${compositeNumber(data?.score, 1)}<span>/100</span></div>
      </div>
      <div class="composite-rating__decision composite-rating__decision--${rating.toLowerCase()}">
        ${ratingLabel}
      </div>
    </div>

    <div class="composite-rating__meta">
      <span>Pokrycie <strong>${compositeNumber(data?.coverage_pct, 0)}%</strong></span>
      <span>Pewność <strong>${compositeNumber(data?.confidence_pct, 0)}%</strong></span>
      <span>Składniki <strong>${compositeText(data?.available_components, "0")}/${compositeText(data?.total_components, "4")}</strong></span>
    </div>

    <div class="composite-rating__components">
      ${components.map((item) => `
        <div class="composite-rating__component">
          <div class="composite-rating__component-head">
            <span>${compositeText(item.name).replaceAll("_", " ")}</span>
            <strong>${item.available ? compositeNumber(item.normalized_score, 1) : "brak"}</strong>
          </div>
          <div class="composite-rating__bar" aria-hidden="true">
            <span style="width:${item.available ? Math.max(0, Math.min(100, Number(item.normalized_score) || 0)) : 0}%"></span>
          </div>
          <small>${item.available ? compositeText(item.explanation, compositeText(item.source)) : "Brak wystarczających danych"}</small>
        </div>
      `).join("")}
    </div>

    ${Array.isArray(data?.errors) && data.errors.length ? `
      <div class="composite-rating__warning">
        Część źródeł jest niedostępna — wynik został policzony z dostępnych danych.
      </div>` : ""}
  `;
}

export function renderCompositeRatingError(root, message) {
  if (!root) return;
  root.innerHTML = `
    <div class="composite-rating__empty">
      Nie udało się pobrać Composite Rating.
      <small>${compositeText(message, "Brak danych.")}</small>
    </div>
  `;
}
