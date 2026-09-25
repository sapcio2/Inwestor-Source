const esc = (value) => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#39;");

const fmtDate = (value) => {
  const text = String(value || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return "Brak terminu";
  const [year, month, day] = text.split("-");
  return `${day}.${month}.${year}`;
};

const daysUntil = (value) => {
  const text = String(value || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return null;

  const target = new Date(`${text}T12:00:00`);
  const today = new Date();
  today.setHours(12, 0, 0, 0);

  return Math.round(
    (target.getTime() - today.getTime()) / 86400000,
  );
};

const reportKind = (item) => {
  const notes = String(item?.notes || "");
  const match = notes.match(/\(([^()]+)\)/);

  if (match?.[1]) return match[1];

  const raw = String(
    item?.report_type ||
    item?.event_type ||
    "Raport wynikowy",
  );

  return raw.replace(
    /^RAPORT\s*[—-]\s*WYNIKI$/i,
    "Raport wynikowy",
  );
};

const sourceLabel = (source) => {
  const key = String(source || "").trim().toUpperCase();

  if (key === "STREFA_INWESTOROW") {
    return "Strefa Inwestorów";
  }

  if (key === "YFINANCE") {
    return "Yahoo Finance";
  }

  return source || "—";
};

const contextLabel = (item) => {
  if (item.in_portfolio && item.in_watchlist) {
    return "Portfel + Watchlista";
  }

  if (item.in_portfolio) {
    return "Portfel";
  }

  if (item.in_watchlist) {
    return "Watchlista";
  }

  return "Kalendarz";
};


const urgencyLabel = (days) => {
  if (days == null) {
    return { label: "—", cls: "" };
  }
  if (days < 0) {
    return { label: "Po terminie", cls: "report-center-urgency-past" };
  }
  if (days === 0) {
    return { label: "Dzisiaj", cls: "report-center-urgency-now" };
  }
  if (days <= 3) {
    return { label: "Pilne", cls: "report-center-urgency-now" };
  }
  if (days <= 7) {
    return { label: "Ten tydzień", cls: "report-center-urgency-week" };
  }
  if (days <= 30) {
    return { label: "Do 30 dni", cls: "report-center-urgency-month" };
  }
  return { label: "Później", cls: "" };
};

class ReportCenterView {
  constructor(root = document) {
    this.root = root;
    this.loaded = false;
    this.loading = false;
    this.items = [];
    this.filter = "upcoming";
    this.scope = "all";
    this.horizon = "all";
    this.expandedReportKey = null;

    this.bind();
  }

  el(id) {
    return this.root.getElementById(id);
  }

  bind() {
    this.el("report-center-refresh")?.addEventListener(
      "click",
      () => this.activate(true),
    );

    this.root
      .querySelectorAll("[data-report-center-filter]")
      .forEach((button) => {
        button.addEventListener("click", () => {
          this.filter =
            button.dataset.reportCenterFilter ||
            "upcoming";
          this.render();
        });
      });

    this.root
      .querySelectorAll("[data-report-center-scope]")
      .forEach((button) => {
        button.addEventListener("click", () => {
          this.scope = button.dataset.reportCenterScope || "all";
          this.render();
        });
      });

    this.el("report-center-horizon")?.addEventListener("change", (event) => {
      this.horizon = String(event.target.value || "all");
      this.render();
    });

    this.el("report-center-body")?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-report-center-details]");
      if (!button) return;

      this.toggleDetails(button.dataset.reportCenterDetails || "");
    });
  }

  reportKey(item) {
    if (item?.id !== null && item?.id !== undefined && String(item.id) !== "") {
      return String(item.id);
    }

    return [
      String(item?.ticker || ""),
      String(item?.event_date || ""),
      String(item?.source || ""),
      String(item?.event_type || ""),
    ].join("::");
  }

  toggleDetails(key) {
    const normalized = String(key || "");
    this.expandedReportKey =
      this.expandedReportKey === normalized
        ? null
        : normalized;

    this.renderTable();
  }

  renderDetailsRow(item, urgency) {
    const key = this.reportKey(item);
    const source = sourceLabel(item.source);
    const notes = item.notes || "Brak dodatkowej informacji.";
    const status =
      item.status ||
      (item.missing_date ? "BRAK TERMINU" : "PLANOWANE");
    const statement = item.financial_statement || null;

    return `
      <tr
        class="report-center-details-row"
        data-report-center-details-row="${esc(key)}"
      >
        <td colspan="8">
          <article class="report-center-details-card" aria-label="Szczegóły raportu ${esc(item.ticker)}">
            <div class="report-center-details-head">
              <div>
                <p class="section-label">Szczegóły raportu</p>
                <h4>${esc(item.ticker)} · ${esc(item.company_name || item.ticker)}</h4>
              </div>
              <span class="report-center-urgency ${urgency.cls}">
                ${esc(urgency.label)}
              </span>
            </div>

            <dl class="report-center-details-grid">
              <div>
                <dt>Termin</dt>
                <dd>${esc(fmtDate(item.event_date))}</dd>
              </div>
              <div>
                <dt>Typ raportu</dt>
                <dd>${esc(reportKind(item))}</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>${esc(status)}</dd>
              </div>
              <div>
                <dt>Kontekst</dt>
                <dd>${esc(contextLabel(item))}</dd>
              </div>
              <div>
                <dt>Źródło terminu</dt>
                <dd>${esc(source)}</dd>
              </div>
              <div>
                <dt>Ticker</dt>
                <dd>${esc(item.ticker)}</dd>
              </div>
            </dl>

            <div class="report-center-details-note">
              <strong>Informacja źródłowa</strong>
              <p>${esc(notes)}</p>
            </div>

            ${this.renderPublication(item)}

            ${statement ? this.renderFinancialStatement(statement) : (!item.missing_date && daysUntil(item.event_date) < 0 ? `<div class="report-center-result-empty"><strong>Wyniki finansowe</strong><p>Brak powiązanego sprawozdania finansowego w bazie Inwestora.</p></div>` : "")}

            ${
              item.missing_date
                ? `
                  <p class="report-center-details-caveat">
                    Inwestor nie posiada potwierdzonego terminu kolejnego raportu tej spółki.
                  </p>
                `
                : ""
            }
          </article>
        </td>
      </tr>
    `;
  }

  message(text = "", kind = "neutral") {
    const node = this.el("report-center-message");
    if (!node) return;

    node.hidden = !text;
    node.textContent = text;
    node.className =
      `operation-message report-center-message-${kind}`;
  }

  normalize(response) {
    const rows = Array.isArray(response?.items)
      ? response.items
      : Array.isArray(response)
        ? response
        : [];

    return rows
      .filter((item) =>
        String(item?.event_type || "")
          .toUpperCase()
          .includes("RAPORT"),
      )
      .map((item) => ({
        id: item.id ?? null,
        ticker: String(
          item.ticker || "",
        ).trim().toUpperCase(),
        company_name: String(
          item.company_name ||
          item.company ||
          item.name ||
          item.ticker ||
          "",
        ).trim(),
        event_type: String(item.event_type || ""),
        event_date: String(
          item.event_date ||
          item.date ||
          "",
        ).slice(0, 10),
        status: String(item.status || ""),
        source: String(item.source || ""),
        notes: String(item.notes || ""),
        report_type: String(item.report_type || ""),
        in_portfolio: Boolean(item.in_portfolio),
        in_watchlist: Boolean(item.in_watchlist),
        mine: Boolean(item.mine),
        missing_date: Boolean(item.missing_date),
        financial_statement:
          item.financial_statement &&
          typeof item.financial_statement === "object"
            ? item.financial_statement
            : null,
        has_financial_statement: Boolean(
          item.has_financial_statement ||
          item.financial_statement,
        ),
        publication:
          item.publication &&
          typeof item.publication === "object"
            ? item.publication
            : null,
        publication_source: String(item.publication_source || ""),
        publication_url: String(item.publication_url || ""),
        published_at: String(item.published_at || ""),
      }))
      .filter(
        (item) =>
          item.ticker &&
          (
            item.event_date ||
            item.missing_date
          ),
      )
      .sort(
        (a, b) =>
          Number(a.missing_date) - Number(b.missing_date) ||
          a.event_date.localeCompare(b.event_date) ||
          a.ticker.localeCompare(b.ticker, "pl"),
      );
  }

  async activate(force = false) {
    if (this.loading) return;

    if (this.loaded && !force) {
      this.render();
      return;
    }

    this.loading = true;
    this.message(
      "Ładowanie terminów raportów…",
      "pending",
    );

    try {
      const response = await fetch(
        "/api/v1/portfolio/reports/calendar",
        {
          credentials: "same-origin",
          headers: {
            Accept: "application/json",
          },
        },
      );

      const body = await response
        .json()
        .catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          body?.detail ||
          `HTTP ${response.status}`,
        );
      }

      this.items = this.normalize(body);
      this.loaded = true;

      this.message(
        this.items.length
          ? `Załadowano ${this.items.length} terminów raportów.`
          : "Brak terminów raportów w bieżącym zakresie danych.",
        this.items.length
          ? "success"
          : "neutral",
      );

      this.render();
    } catch (error) {
      this.message(
        `Nie udało się pobrać terminów raportów: ${error?.message || error}`,
        "error",
      );
    } finally {
      this.loading = false;
    }
  }

  filteredItems() {
    const today = new Date()
      .toISOString()
      .slice(0, 10);

    let rows;

    if (this.filter === "past") {
      rows = this.items
        .filter(
          (item) =>
            !item.missing_date &&
            item.event_date < today,
        )
        .reverse();
    } else if (this.filter === "all") {
      rows = [...this.items];
    } else {
      rows = this.items.filter(
        (item) =>
          item.missing_date ||
          item.event_date >= today,
      );
    }

    if (this.scope === "mine") {
      rows = rows.filter((item) => item.mine);
    } else if (this.scope === "portfolio") {
      rows = rows.filter((item) => item.in_portfolio);
    } else if (this.scope === "watchlist") {
      rows = rows.filter((item) => item.in_watchlist);
    }

    if (this.horizon !== "all" && this.filter !== "past") {
      const limit = Number(this.horizon);
      rows = rows.filter((item) => {
        const d = daysUntil(item.event_date);
        return d != null && d >= 0 && d <= limit;
      });
    }

    return rows;
  }

  renderSummary() {
    const today = new Date()
      .toISOString()
      .slice(0, 10);

    const future = this.items.filter(
      (item) =>
        item.event_date >= today,
    );

    const mine = future.filter((item) => item.mine);

    const next = mine[0] || future[0];

    const week = mine.filter((item) => {
      const d = daysUntil(item.event_date);
      return d != null && d >= 0 && d <= 7;
    });

    const month = mine.filter((item) => {
      const d = daysUntil(item.event_date);
      return d != null && d >= 0 && d <= 30;
    });

    const gpw = future.filter(
      (item) =>
        String(item.source).toUpperCase() ===
        "STREFA_INWESTOROW",
    );

    const yf = future.filter(
      (item) =>
        String(item.source).toUpperCase() ===
        "YFINANCE",
    );

    const values = {
      "report-center-upcoming-count":
        String(future.length),
      "report-center-my-count":
        String(mine.length),
      "report-center-week-count":
        String(week.length),
      "report-center-month-count":
        String(month.length),
      "report-center-next-date":
        next
          ? fmtDate(next.event_date)
          : "—",
      "report-center-next-ticker":
        next?.ticker || "—",
      "report-center-gpw-count":
        String(gpw.length),
      "report-center-yf-count":
        String(yf.length),
    };

    for (const [id, value] of Object.entries(values)) {
      const node = this.el(id);
      if (node) {
        node.textContent = value;
      }
    }
  }

  comparisonPeriodLabel(periodEnd) {
    const raw = String(periodEnd || "").trim();
    const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (!match) return raw || "—";
    const [, year, month, day] = match;
    const quarterByMonth = {
      "03": "Q1",
      "06": "Q2",
      "09": "Q3",
      "12": "Q4",
    };
    const quarter = quarterByMonth[month];
    if (quarter && ["30", "31"].includes(day)) {
      return `${quarter} ${year}`;
    }
    return `${day}.${month}.${year}`;
  }

  publicationDateTime(value) {
    const raw = String(value || "").trim();
    if (!raw) return "—";
    const match = raw.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/);
    if (!match) return raw;
    const [, year, month, day, hour, minute] = match;
    if (hour === "00" && minute === "00") {
      return `${day}.${month}.${year}`;
    }
    return `${day}.${month}.${year} ${hour}:${minute}`;
  }

  renderPublication(item) {
    const publication = item?.publication || null;
    const source = String(item?.publication_source || publication?.source || "").trim();
    const url = String(item?.publication_url || publication?.url || "").trim();
    const publishedAt = String(item?.published_at || publication?.published_at || "").trim();
    const title = String(publication?.title || "").trim();

    if (!publication && !source && !url && !publishedAt) return "";

    const sourceText =
      source === "BANKIER_ESPI"
        ? "Bankier / ESPI"
        : (source || "Potwierdzone źródło publikacji");

    const link = url
      ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">Otwórz komunikat</a>`
      : "";

    return `<section class="report-center-result-card report-center-publication-card">
      <p class="section-label">Publikacja raportu</p>
      <h5>${esc(title || `${item.ticker || ""} — raport opublikowany`)}</h5>
      <p>Źródło publikacji: <strong>${esc(sourceText)}</strong>
        ${publishedAt ? ` · Opublikowano: <strong>${esc(this.publicationDateTime(publishedAt))}</strong>` : ""}
      </p>
      ${link ? `<p>${link}</p>` : ""}
    </section>`;
  }

  financialValue(value, currency = "") {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";
    return new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(n) + (currency ? ` ${currency}` : "");
  }

  comparisonValue(value, label) {
    if (value === null || value === undefined || value === "") {
      return `<span class="report-center-change is-missing">${esc(label)} —</span>`;
    }

    const n = Number(value);
    if (!Number.isFinite(n)) {
      return `<span class="report-center-change is-missing">${esc(label)} —</span>`;
    }

    const cls = n > 0 ? "is-positive" : n < 0 ? "is-negative" : "is-neutral";
    const formatted = new Intl.NumberFormat("pl-PL", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    }).format(n);

    return `<span class="report-center-change ${cls}">${esc(label)} ${esc(`${n > 0 ? "+" : ""}${formatted}%`)}</span>`;
  }

  marginValue(value) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";
    return `${new Intl.NumberFormat("pl-PL", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    }).format(n)}%`;
  }

  renderFinancialMetric(label, field, statement) {
    const c = statement.currency || "";
    const metric = statement.comparison?.metrics?.[field] || {};
    return `<div class="report-center-result-metric">
      <dt>${esc(label)}</dt>
      <dd>${esc(this.financialValue(statement[field], c))}</dd>
      <div class="report-center-result-changes">
        ${this.comparisonValue(metric.yoy_pct, "r/r")}
        ${this.comparisonValue(metric.qoq_pct, "k/k")}
      </div>
    </div>`;
  }

  assessmentScoreValue(value) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";

    return new Intl.NumberFormat("pl-PL", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 1,
    }).format(n);
  }

  assessmentCoverageValue(value) {
    if (value === null || value === undefined || value === "") return "—";
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";

    return `${new Intl.NumberFormat("pl-PL", {
      maximumFractionDigits: 1,
    }).format(n)}%`;
  }

  assessmentClass(rating) {
    const key = String(rating || "").trim().toUpperCase();

    if (key === "BARDZO DOBRY" || key === "DOBRY") return "is-positive";
    if (key === "SŁABY" || key === "BARDZO SŁABY") return "is-negative";
    if (key === "MIESZANY") return "is-mixed";
    return "is-missing";
  }

  renderAssessmentList(title, items, kind) {
    const rows = Array.isArray(items)
      ? items.filter((item) => String(item || "").trim())
      : [];

    if (!rows.length) {
      return `<div class="report-center-assessment-column ${esc(kind)}">
        <h6>${esc(title)}</h6>
        <p class="muted">Brak jednoznacznych sygnałów.</p>
      </div>`;
    }

    return `<div class="report-center-assessment-column ${esc(kind)}">
      <h6>${esc(title)}</h6>
      <ul>
        ${rows.map((item) => `<li>${esc(item)}</li>`).join("")}
      </ul>
    </div>`;
  }

  renderFinancialAssessment(assessment) {
    if (!assessment || typeof assessment !== "object") return "";

    const score = this.assessmentScoreValue(assessment.score);
    const rating = String(assessment.rating || "BRAK DANYCH");
    const coverage = this.assessmentCoverageValue(assessment.coverage_pct);
    const ratingClass = this.assessmentClass(rating);
    const disclaimer = String(
      assessment.disclaimer ||
      "Ocena automatyczna oparta na dostępnych rzeczywistych wynikach finansowych.",
    );

    return `<section class="report-center-assessment-card">
      <div class="report-center-assessment-head">
        <div>
          <p class="section-label">Automatyczna ocena raportu</p>
          <div class="report-center-assessment-score">
            <strong>${esc(score)}</strong>
            <span>/ 10</span>
          </div>
        </div>
        <div class="report-center-assessment-status">
          <span class="report-center-assessment-rating ${ratingClass}">${esc(rating)}</span>
          <small>Kompletność danych: <strong>${esc(coverage)}</strong></small>
        </div>
      </div>

      <div class="report-center-assessment-lists">
        ${this.renderAssessmentList("Mocne strony", assessment.strengths, "is-positive")}
        ${this.renderAssessmentList("Słabe strony", assessment.weaknesses, "is-negative")}
      </div>

      <p class="report-center-assessment-note">${esc(disclaimer)}</p>
    </section>`;
  }

  renderFinancialStatement(statement) {
    // OPM_EAH FIX4: HALF_YEAR can be genuine cumulative H1/H1 or a
    // legacy/fallback quarterly column from a half-year publication.
    const halfYearSemantics =
      String(statement.report_period_semantics || statement.period_type || "")
        .trim()
        .toUpperCase() === "HALF_YEAR";
    const comparableHalfYear =
      halfYearSemantics && statement.half_year_comparable === true;
    const period = comparableHalfYear
      ? "Skumulowane dane H1"
      : halfYearSemantics
        ? "Dane kwartalne w raporcie półrocznym"
        : statement.period_type === "ANNUAL"
          ? `Roczny ${statement.fiscal_year || ""}`
          : `${statement.fiscal_quarter ? `Q${statement.fiscal_quarter}` : "Kwartalny"} ${statement.fiscal_year || ""}`;
    const halfYearNotice = comparableHalfYear
      ? `<p class="report-center-comparison-note">Dane skumulowane H1 porównane r/r z H1 poprzedniego roku.</p>`
      : halfYearSemantics
        ? `<p class="report-center-comparison-note"><strong>Uwaga:</strong> poniższe wartości pochodzą z kolumny kwartalnej raportu półrocznego i nie są skumulowanymi wynikami H1.</p>`
        : "";
    const comparison = statement.comparison || {};
    const margins = comparison.margins || {};
    const assessment = statement.assessment || null;
    const officialOverrides = Array.isArray(statement.official_metric_overrides)
      ? statement.official_metric_overrides
      : [];
    const overrideSources = new Set(
      officialOverrides.map((item) => String(item.source || "").toUpperCase())
    );
    const overrideSourceLabel = overrideSources.size === 0
      ? "Oficjalny raport"
      : Array.from(overrideSources).every((source) => source.startsWith("BANKIER_PAP"))
        ? "Bankier / PAP"
        : Array.from(overrideSources).every((source) => source.startsWith("BANKIER_NOTORIA"))
          ? "Bankier / Notoria"
          : Array.from(overrideSources).every((source) => source.startsWith("BANKIER"))
            ? "Bankier (PAP / Notoria)"
            : "Oficjalny raport";
    const financialSource = officialOverrides.length
      ? `${overrideSourceLabel} (${officialOverrides.length} metryk) + ${sourceLabel(statement.base_source || statement.source)} jako uzupełnienie`
      : sourceLabel(statement.source);

    return `${this.renderFinancialAssessment(assessment)}<section class="report-center-result-card">
      <p class="section-label">Wyniki finansowe w bazie</p>
      <h5>${esc(period.trim())}</h5>
      ${halfYearNotice}
      <p>Okres: <strong>${esc(fmtDate(statement.period_end))}</strong> · Źródło danych finansowych: <strong>${esc(financialSource)}</strong></p>
      ${officialOverrides.length ? `<p class="report-center-comparison-note">Oficjalnie nadpisane metryki: ${esc(officialOverrides.map((item) => String(item.metric || "").toUpperCase()).join(", "))}</p>` : ""}
      <dl class="report-center-result-grid">
        ${this.renderFinancialMetric("Przychody", "revenue", statement)}
        ${this.renderFinancialMetric("EBITDA", "ebitda", statement)}
        ${this.renderFinancialMetric("EBIT", "ebit", statement)}
        ${this.renderFinancialMetric("Zysk netto", "net_income", statement)}
        ${this.renderFinancialMetric("EPS", "eps", statement)}
        ${this.renderFinancialMetric("FCF", "free_cash_flow", statement)}
      </dl>
      <div class="report-center-margin-strip">
        <span><small>Marża EBITDA</small><strong>${esc(this.marginValue(margins.ebitda_pct))}</strong></span>
        <span><small>Marża EBIT</small><strong>${esc(this.marginValue(margins.ebit_pct))}</strong></span>
        <span><small>Marża netto</small><strong>${esc(this.marginValue(margins.net_income_pct))}</strong></span>
      </div>
      <p class="report-center-comparison-note">Porównanie: r/r z ${esc(comparableHalfYear && comparison.yoy_period_end ? `H1 ${String(comparison.yoy_period_end).slice(0, 4)}` : this.comparisonPeriodLabel(comparison.yoy_period_end))} · k/k ${comparableHalfYear ? "—" : `z ${esc(this.comparisonPeriodLabel(comparison.previous_period_end))}`}</p>
        r/r: ${esc(comparableHalfYear && comparison.yoy_period_end ? `H1 ${String(comparison.yoy_period_end).slice(0, 4)}` : (comparison.yoy_period_end ? fmtDate(comparison.yoy_period_end) : "brak okresu porównawczego"))}
        · k/k: ${comparableHalfYear ? "nie dotyczy" : esc(comparison.previous_period_end ? fmtDate(comparison.previous_period_end) : "brak okresu porównawczego")}
      </p>
    </section>`;
  }

  renderTable() {
    const body = this.el(
      "report-center-body",
    );

    if (!body) return;

    const rows = this.filteredItems();

    const visible = this.el("report-center-visible-count");
    if (visible) {
      visible.textContent = `${rows.length} / ${this.items.length}`;
    }

    if (!rows.length) {
      body.innerHTML =
        '<tr><td colspan="8" class="empty-state">Brak raportów dla wybranego filtra.</td></tr>';
      return;
    }

    body.innerHTML = rows
      .map((item) => {
        const d = daysUntil(
          item.event_date,
        );

        let distance = "—";

        if (d === 0) {
          distance = "dzisiaj";
        } else if (d === 1) {
          distance = "jutro";
        } else if (d > 1) {
          distance = `za ${d} dni`;
        } else if (d === -1) {
          distance = "wczoraj";
        } else if (d < -1) {
          distance =
            `${Math.abs(d)} dni temu`;
        }

        const badgeClass =
          d != null &&
          d >= 0 &&
          d <= 7
            ? "report-center-badge report-center-badge-soon"
            : "report-center-badge";

        if (item.missing_date) {
          distance = "termin nieznany";
        }

        const urgency = item.missing_date
          ? {
              label: "Brak terminu",
              cls: "report-center-urgency-missing",
            }
          : urgencyLabel(d);

        const key = this.reportKey(item);
        const expanded = this.expandedReportKey === key;

        const row = `
          <tr class="report-center-report-row" data-report-center-row="${esc(key)}">
            <td>
              ${fmtDate(item.event_date)}
              <small>${esc(distance)}</small>
            </td>
            <td>
              <strong>${esc(item.ticker)}</strong>
              <small>${esc(
                item.company_name ||
                item.ticker,
              )}</small>
            </td>
            <td>${esc(reportKind(item))}</td>
            <td>${esc(contextLabel(item))}</td>
            <td><span class="report-center-urgency ${urgency.cls}">${esc(urgency.label)}</span></td>
            <td>
              <span class="${badgeClass}">
                ${esc(
                  item.status ||
                  (
                    d != null &&
                    d >= 0
                      ? "PLANOWANE"
                      : "PO TERMINIE"
                  ),
                )}
              </span>
            </td>
            <td>${esc(
              sourceLabel(item.source),
            )}</td>
            <td>
              <div class="report-center-info-cell">
                <span>${esc(item.notes || "—")}</span>
                <button
                  class="link-button report-center-details-toggle"
                  type="button"
                  data-report-center-details="${esc(key)}"
                  aria-expanded="${expanded ? "true" : "false"}"
                >
                  ${expanded ? "Ukryj szczegóły" : "Szczegóły"}
                </button>
              </div>
            </td>
          </tr>
        `;

        return expanded
          ? row + this.renderDetailsRow(item, urgency)
          : row;
      })
      .join("");
  }

  render() {
    this.root
      .querySelectorAll(
        "[data-report-center-filter]",
      )
      .forEach((button) => {
        button.classList.toggle(
          "is-active",
          button.dataset.reportCenterFilter ===
            this.filter,
        );
        button.setAttribute(
          "aria-pressed",
          button.dataset.reportCenterFilter === this.filter
            ? "true"
            : "false",
        );
      });

    this.root
      .querySelectorAll("[data-report-center-scope]")
      .forEach((button) => {
        button.classList.toggle(
          "is-active",
          button.dataset.reportCenterScope ===
            this.scope,
        );
        button.setAttribute(
          "aria-pressed",
          button.dataset.reportCenterScope === this.scope
            ? "true"
            : "false",
        );
      });

    this.renderSummary();
    this.renderTable();
  }
}

export {
  ReportCenterView,
};
