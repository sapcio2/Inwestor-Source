const COMPOSITE_LABELS = {
  STRONG_BUY: "MOCNE KUP",
  BUY: "KUP",
  HOLD: "TRZYMAJ",
  REDUCE: "REDUKUJ",
  SELL: "SPRZEDAJ",
  INCOMPLETE: "NIEPEŁNY",
};

const COMPONENT_LABELS = {
  VALUATION: "Wycena",
  FINANCIAL_HEALTH: "Kondycja finansowa",
  GROWTH: "Wzrost",
  QUALITY: "Jakość",
};

const RECOMMENDATION_COVERAGE_THRESHOLD = 75;

function compositeText(value, fallback = "—") {
  return value === null || value === undefined || value === "" ? fallback : String(value);
}

function compositeNumber(value, digits = 1) {
  const number = Number(value);
  return Number.isFinite(number) ? number.toFixed(digits) : "—";
}

function percentWeight(value) {
  const number = Number(value);
  return Number.isFinite(number) ? `${(number * 100).toFixed(0)}%` : "—";
}

function scoreStatus(score) {
  const value = Number(score);
  if (!Number.isFinite(value)) return "Brak danych";
  if (value >= 85) return "bardzo mocny";
  if (value >= 70) return "mocny";
  if (value >= 50) return "neutralny";
  if (value >= 30) return "słaby";
  return "bardzo słaby";
}

function coverageGuard(data) {
  const coverage = Number(data?.coverage_pct);
  const rating = compositeText(data?.rating, "INCOMPLETE");
  const enoughCoverage = Number.isFinite(coverage) && coverage >= RECOMMENDATION_COVERAGE_THRESHOLD;

  if (!enoughCoverage) {
    return {
      allowed: false,
      label: "WYNIK WSTĘPNY",
      cssRating: "incomplete",
      explanation:
        `Pokrycie danych ${compositeNumber(coverage, 0)}% jest niższe niż wymagane ` +
        `${RECOMMENDATION_COVERAGE_THRESHOLD}%. Pełna rekomendacja zostanie pokazana po zebraniu większej liczby komponentów.`,
    };
  }

  return {
    allowed: true,
    label: COMPOSITE_LABELS[rating] || rating,
    cssRating: rating.toLowerCase(),
    explanation: "Pokrycie danych jest wystarczające do prezentacji pełnej rekomendacji Composite Rating.",
  };
}

function componentDetails(item) {
  if (!item?.available) {
    return `
      <div class="composite-rating__component-meta">
        <span>Waga modelu <strong>${percentWeight(item?.configured_weight)}</strong></span>
        <span>Waga efektywna <strong>—</strong></span>
        <span>Źródło <strong>brak</strong></span>
      </div>
      <small>Brak wystarczających danych dla tego komponentu.</small>
    `;
  }

  return `
    <div class="composite-rating__component-meta">
      <span>Waga modelu <strong>${percentWeight(item.configured_weight)}</strong></span>
      <span>Waga efektywna <strong>${percentWeight(item.effective_weight)}</strong></span>
      <span>Wkład <strong>${compositeNumber(item.weighted_contribution, 1)}</strong></span>
      <span>Pewność <strong>${compositeNumber(item.confidence_pct, 0)}%</strong></span>
    </div>
    <small>
      ${compositeText(item.explanation, "Brak dodatkowego komentarza.")}
      ${item.source ? `<br>Źródło: ${compositeText(item.source)}` : ""}
    </small>
  `;
}

export function renderCompositeRating(root, data) {
  if (!root) return;

  const components = Array.isArray(data?.components) ? data.components : [];
  const guard = coverageGuard(data);
  const score = compositeNumber(data?.score, 1);
  const coverage = compositeNumber(data?.coverage_pct, 0);
  const confidence = compositeNumber(data?.confidence_pct, 0);
  const available = compositeText(data?.available_components, "0");
  const total = compositeText(data?.total_components, "4");

  root.innerHTML = `
    <div class="composite-rating__hero">
      <div>
        <div class="composite-rating__eyebrow">
          ${guard.allowed ? "Composite Investment Score" : "Composite Investment Score · wynik niepełny"}
        </div>
        <div class="composite-rating__score">${score}<span>/100</span></div>
        <div class="composite-rating__score-caption">
          Aktualny wynik jest ${scoreStatus(data?.score)}.
        </div>
      </div>

      <div class="composite-rating__decision-wrap">
        <div class="composite-rating__decision composite-rating__decision--${guard.cssRating}">
          ${guard.label}
        </div>
        <small>${guard.allowed ? "Pełna rekomendacja" : "Rekomendacja wstrzymana"}</small>
      </div>
    </div>

    <div class="composite-rating__coverage ${guard.allowed ? "is-complete" : "is-partial"}">
      <strong>${guard.allowed ? "Dane wystarczające" : "Za mało danych do pełnej rekomendacji"}</strong>
      <span>${guard.explanation}</span>
    </div>

    ${!guard.allowed ? `
      <div class="composite-rating__data-actions">
        <div>
          <strong>Uzupełnij dane finansowe</strong>
          <span>
            Inwestor może pobrać roczne i kwartalne sprawozdania dla analizowanej spółki,
            a następnie ponownie policzyć Financial Health, Growth i Quality.
          </span>
        </div>
        <button id="composite-rating-import-financials" class="button" type="button">
          Pobierz dane finansowe
        </button>
      </div>
      <p id="composite-rating-import-message" class="composite-rating__import-message" hidden></p>
    ` : ""}

    <div class="composite-rating__meta">
      <span>Pokrycie <strong>${coverage}%</strong></span>
      <span>Pewność <strong>${confidence}%</strong></span>
      <span>Składniki <strong>${available}/${total}</strong></span>
      <span>Próg rekomendacji <strong>${RECOMMENDATION_COVERAGE_THRESHOLD}%</strong></span>
    </div>

    <div class="composite-rating__components">
      ${components.map((item) => `
        <article class="composite-rating__component" data-available="${item.available ? "true" : "false"}">
          <div class="composite-rating__component-head">
            <div>
              <span>${COMPONENT_LABELS[item.name] || compositeText(item.name).replaceAll("_", " ")}</span>
              <small>${compositeText(item.name)}</small>
            </div>
            <strong>${item.available ? compositeNumber(item.normalized_score, 1) : "brak"}</strong>
          </div>
          <div class="composite-rating__bar" aria-hidden="true">
            <span style="width:${item.available ? Math.max(0, Math.min(100, Number(item.normalized_score) || 0)) : 0}%"></span>
          </div>
          ${componentDetails(item)}
        </article>
      `).join("")}
    </div>

    ${Array.isArray(data?.diagnostics) && data.diagnostics.length ? `
      <details class="composite-rating__diagnostics" ${guard.allowed ? "" : "open"}>
        <summary>Dlaczego brakuje danych? (${data.diagnostics.filter((item) => !item.available).length})</summary>
        <div class="composite-rating__diagnostic-grid">
          ${data.diagnostics.map((item) => `
            <article class="composite-rating__diagnostic" data-status="${compositeText(item.status)}">
              <div>
                <strong>${COMPONENT_LABELS[item.component] || compositeText(item.component)}</strong>
                <span>${compositeText(item.status)}</span>
              </div>
              <p>${compositeText(item.message)}</p>
              ${item.action ? `<small><b>Co zrobić:</b> ${compositeText(item.action)}</small>` : ""}
              ${item.source ? `<small>Źródło: ${compositeText(item.source)}</small>` : ""}
            </article>
          `).join("")}
        </div>
      </details>
    ` : ""}

    ${Array.isArray(data?.errors) && data.errors.length ? `
      <details class="composite-rating__diagnostics composite-rating__diagnostics--technical">
        <summary>Błędy techniczne źródeł (${data.errors.length})</summary>
        <ul>
          ${data.errors.map((item) => `
            <li><strong>${compositeText(item.component)}</strong>: ${compositeText(item.error)}</li>
          `).join("")}
        </ul>
      </details>
    ` : ""}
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
