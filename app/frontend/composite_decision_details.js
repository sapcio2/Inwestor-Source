function fmt(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n.toFixed(1) : "—";
}

function pct(value) {
  const n = Number(value);
  return Number.isFinite(n) ? `${n.toFixed(0)}%` : "—";
}

const COMPONENT_LABELS = {
  VALUATION: "Wycena",
  FINANCIAL_HEALTH: "Financial Health",
  GROWTH: "Wzrost",
  QUALITY: "Jakość",
};


function decisionTrustReadinessLabel(data) {
  const status = String(data?.decision_trust_status || "LIMITED").toUpperCase();
  if (status === "TRUSTED") return "DECYZJA AKTUALNA";
  if (status === "CAUTION") return "AKTUALNA Z OSTROŻNOŚCIĄ";
  if (status === "RECHECK_REQUIRED") return "ODŚWIEŻ DANE PRZED OCENĄ";
  return "WYMAGA WERYFIKACJI";
}

function decisionTimelineTimestamp(value) {
  const parsed = Date.parse(String(value || ""));
  return Number.isFinite(parsed) ? parsed : 0;
}

function unifiedDecisionTimeline(history) {
  const snapshots = Array.isArray(history?.items) ? history.items.map((item) => ({
    kind: "SNAPSHOT",
    created_at: item.created_at,
    item,
  })) : [];
  const rechecks = Array.isArray(history?.rechecks) ? history.rechecks.map((item) => ({
    kind: "RECHECK",
    created_at: item.created_at,
    item,
  })) : [];
  return [...snapshots, ...rechecks].sort((a, b) =>
    decisionTimelineTimestamp(b.created_at) - decisionTimelineTimestamp(a.created_at)
  );
}


function decisionTimelineTrendSummary(history) {
  const entries = unifiedDecisionTimeline(history);
  const snapshots = entries.filter((entry) => entry.kind === "SNAPSHOT");
  const significant = entries.filter((entry) => {
    const item = entry.item || {};
    if (entry.kind === "RECHECK") return Boolean(item.changed) || (Array.isArray(item.changes) && item.changes.length > 0);
    return item.change_status === "CHANGED" || (Array.isArray(item.changes) && item.changes.length > 0);
  });
  const decisions = snapshots.map((entry) => String(entry.item?.priority_action || "").toUpperCase()).filter(Boolean);
  const uniqueDecisions = [...new Set(decisions)];
  const stability = uniqueDecisions.length <= 1 ? "STABILNA" : uniqueDecisions.length === 2 ? "UMIARKOWANA" : "ZMIENNA";
  const series = (getter) => snapshots.map((entry) => Number(getter(entry.item || {}))).filter((v) => Number.isFinite(v));
  const trend = (values) => {
    if (values.length < 2) return "BRAK DANYCH";
    const newest = values[0];
    const oldest = values[values.length - 1];
    const delta = newest - oldest;
    if (delta > 0.0001) return "ROŚNIE";
    if (delta < -0.0001) return "SPADA";
    return "STABILNE";
  };
  return {
    stability,
    confidenceTrend: trend(series((item) => item.decision_confidence_score)),
    fairValueTrend: trend(series((item) => item.fair_value)),
    significantChanges: significant.length,
  };
}



function decisionTimelineTrendSeverity(summary) {
  let score = 0;
  const reasons = [];

  if (summary?.confidenceTrend === "SPADA") { score += 2; reasons.push("CONFIDENCE_DOWN"); }
  if (summary?.fairValueTrend === "SPADA") { score += 2; reasons.push("FAIR_VALUE_DOWN"); }
  if (summary?.stability === "ZMIENNA") { score += 2; reasons.push("DECISION_UNSTABLE"); }
  if (summary?.stability === "UMIARKOWANA") { score += 1; reasons.push("DECISION_MIXED"); }

  const significantChanges = Number(summary?.significantChanges || 0);
  if (significantChanges >= 4) {
    score += 2;
    reasons.push("MANY_SIGNIFICANT_CHANGES");
  } else if (significantChanges >= 2) {
    score += 1;
    reasons.push("SOME_SIGNIFICANT_CHANGES");
  }

  if (score >= 5) {
    return { level: "WARNING", priority: 3, score, label: "WYSOKI PRIORYTET", reasons };
  }
  if (score >= 2) {
    return { level: "WATCH", priority: 2, score, label: "OBSERWUJ", reasons };
  }
  return { level: "INFO", priority: 1, score, label: "INFORMACYJNY", reasons };
}

function renderDecisionTimelineTrendSeverity(summary) {
  const severity = decisionTimelineTrendSeverity(summary);
  return `<div class="decision-timeline-severity" data-decision-timeline-severity data-severity="${severity.level}" data-priority="${severity.priority}">
    <span>Severity</span>
    <strong>${severity.level}</strong>
    <em>${severity.label}</em>
  </div>`;
}

function decisionTimelineTrendAlert(summary) {
  const issues = [];
  if (summary?.confidenceTrend === "SPADA") issues.push("Decision Confidence pogarsza się.");
  if (summary?.fairValueTrend === "SPADA") issues.push("Fair Value pogarsza się.");
  if (summary?.stability === "ZMIENNA") issues.push("Decyzja jest niestabilna w historii.");
  if (Number(summary?.significantChanges || 0) >= 3) issues.push("W historii występuje wiele istotnych zmian.");
  if (!issues.length) {
    return { level: "STABLE", label: "BRAK ISTOTNEGO ALERTU", summary: "Historia nie pokazuje obecnie wyraźnego pogorszenia trendu decyzji.", issues: [] };
  }
  const highRisk = summary?.confidenceTrend === "SPADA" && (summary?.fairValueTrend === "SPADA" || summary?.stability === "ZMIENNA");
  return {
    level: highRisk ? "WARNING" : "WATCH",
    label: highRisk ? "TREND WYMAGA UWAGI" : "OBSERWUJ TREND",
    summary: issues.join(" "),
    issues,
  };
}


function decisionTimelineTrendAlertExplainability(summary) {
  const reasons = [];
  if (summary?.confidenceTrend === "SPADA") {
    reasons.push({
      code: "CONFIDENCE_DOWN",
      label: "Decision Confidence spada",
      detail: "Wiarygodność kolejnych ocen pogarsza się względem starszych zapisów.",
    });
  }
  if (summary?.fairValueTrend === "SPADA") {
    reasons.push({
      code: "FAIR_VALUE_DOWN",
      label: "Fair Value spada",
      detail: "Nowsze wyceny są mniej korzystne niż wcześniejsze zapisane wartości.",
    });
  }
  if (summary?.stability === "ZMIENNA") {
    reasons.push({
      code: "DECISION_UNSTABLE",
      label: "Decyzja jest niestabilna",
      detail: "Historia zawiera kilka różnych stanów decyzji zamiast jednego stabilnego kierunku.",
    });
  }
  if (Number(summary?.significantChanges || 0) >= 3) {
    reasons.push({
      code: "MANY_SIGNIFICANT_CHANGES",
      label: "Wiele istotnych zmian",
      detail: `W historii wykryto ${Number(summary.significantChanges)} istotne zmiany wymagające uwagi.`,
    });
  }
  return reasons;
}

function renderDecisionTimelineTrendAlertExplainability(summary) {
  const reasons = decisionTimelineTrendAlertExplainability(summary);
  if (!reasons.length) {
    return `<div class="decision-timeline-alert__explainability decision-timeline-alert__explainability--stable">
      <span>Dlaczego?</span>
      <strong>Brak aktywnych czynników ostrzegawczych.</strong>
    </div>`;
  }
  return `<div class="decision-timeline-alert__explainability">
    <span>Dlaczego pojawił się alert?</span>
    <ul>${reasons.map((reason) => `<li data-alert-reason="${reason.code}"><strong>${reason.label}</strong><small>${reason.detail}</small></li>`).join("")}</ul>
  </div>`;
}


function decisionTimelineAttentionFingerprint(summary) {
  const severity = decisionTimelineTrendSeverity(summary);
  const reasons = decisionTimelineTrendAlertExplainability(summary);
  return [
    severity.level,
    severity.priority,
    ...reasons.map((reason) => reason.code).sort(),
  ].join("|");
}

function decisionTimelineAttentionState(summary, acknowledgedFingerprint = "") {
  const fingerprint = decisionTimelineAttentionFingerprint(summary);
  const acknowledged = Boolean(acknowledgedFingerprint) && acknowledgedFingerprint === fingerprint;
  return {
    fingerprint,
    status: acknowledged ? "ACKNOWLEDGED" : "NEW",
    label: acknowledged ? "ALERT PRZEJRZANY" : "WYMAGA UWAGI",
    acknowledged,
  };
}

function renderDecisionTimelineAttentionState(summary) {
  const fingerprint = decisionTimelineAttentionFingerprint(summary);
  const severity = decisionTimelineTrendSeverity(summary);

  if (severity.level === "INFO") {
    return `<div class="decision-timeline-attention decision-timeline-attention--stable"
         data-decision-timeline-attention
         data-attention-fingerprint="${fingerprint}"
         data-attention-state="STABLE">
      <span class="decision-timeline-attention__status">TREND STABILNY</span>
      <small>Brak aktywnego alertu wymagającego potwierdzenia.</small>
    </div>`;
  }

  return `<div class="decision-timeline-attention"
       data-decision-timeline-attention
       data-attention-fingerprint="${fingerprint}"
       data-attention-state="NEW"
       data-attention-severity="${severity.level}">
    <span class="decision-timeline-attention__status">WYMAGA UWAGI</span>
    <button type="button" class="decision-timeline-attention__ack" data-acknowledge-decision-trend>Oznacz jako przejrzany</button>
  </div>`;
}

function renderDecisionTimelineTrendAlert(summary) {
  const alert = decisionTimelineTrendAlert(summary);
  return `<div class="decision-timeline-alert" data-decision-timeline-alert data-attention-role="detail" data-alert-level="${alert.level}">
    <div><span>Szczegóły trendu</span><strong>${alert.label}</strong></div>
    ${renderDecisionTimelineTrendSeverity(summary)}
    ${renderDecisionTimelineAttentionState(summary)}
    <p>${alert.summary}</p>
    ${renderDecisionTimelineTrendAlertExplainability(summary)}
  </div>`;
}


function decisionAttentionCompactSignal(history) {
  const summary = decisionTimelineTrendSummary(history);
  const severity = decisionTimelineTrendSeverity(summary);

  if (severity.level === "WARNING") {
    return {
      level: "WARNING",
      label: "WYMAGA UWAGI",
      detail: "Historia decyzji zawiera istotne sygnały ostrzegawcze.",
    };
  }

  if (severity.level === "WATCH") {
    return {
      level: "WATCH",
      label: "OBSERWUJ",
      detail: "Trend wymaga obserwacji, ale nie wskazuje krytycznego pogorszenia.",
    };
  }

  return {
    level: "INFO",
    label: "STABILNIE",
    detail: "Historia decyzji nie pokazuje obecnie istotnego pogorszenia.",
  };
}


function decisionAttentionCompactGuidance(signal) {
  if (signal?.level === "WARNING") {
    return {
      label: "CO TERAZ?",
      action: "Przejrzyj przyczyny alertu i świeżość danych przed kolejną oceną.",
    };
  }
  if (signal?.level === "WATCH") {
    return {
      label: "CO TERAZ?",
      action: "Obserwuj trend i sprawdź go ponownie przy kolejnym odświeżeniu lub rechecku.",
    };
  }
  return {
    label: "CO TERAZ?",
    action: "Brak pilnej akcji. Kontynuuj standardowy monitoring decyzji.",
  };
}


function decisionDailyActionSummary(history) {
  const signal = decisionAttentionCompactSignal(history);
  const guidance = decisionAttentionCompactGuidance(signal);

  if (signal.level === "WARNING") {
    return {
      level: "WARNING",
      priority: 3,
      label: "WYMAGA UWAGI",
      headline: "Sprawdź tę decyzję dzisiaj.",
      reason: signal.detail,
      nextAction: guidance.action,
    };
  }

  if (signal.level === "WATCH") {
    return {
      level: "WATCH",
      priority: 2,
      label: "OBSERWUJ",
      headline: "Zachowaj tę decyzję na radarze.",
      reason: signal.detail,
      nextAction: guidance.action,
    };
  }

  return {
    level: "INFO",
    priority: 1,
    label: "BRAK PILNEJ AKCJI",
    headline: "Ta decyzja nie wymaga dziś pilnej interwencji.",
    reason: signal.detail,
    nextAction: guidance.action,
  };
}





const dailyActionSourceRegistry = new Map();

function normalizeDailyActionSourceName(source) {
  return String(source || "unknown").trim().toLowerCase() || "unknown";
}

function registerDailyActionSourceRecords(source, records) {
  const sourceName = normalizeDailyActionSourceName(source);
  const normalized = normalizeDailyActionRankingRecords(records);

  dailyActionSourceRegistry.set(sourceName, normalized);
  return normalized.length;
}


function handleDailyActionSourceRecordsEvent(event) {
  const source = String(event?.detail?.source || "").trim();
  const records = Array.isArray(event?.detail?.records) ? event.detail.records : [];
  if (!source) return 0;
  return registerDailyActionSourceRecords(source, records);
}

if (typeof document !== "undefined") {
  document.addEventListener(
    "inwestor:daily-action-source-records",
    handleDailyActionSourceRecordsEvent
  );
}

function clearDailyActionSourceRecords(source) {
  return dailyActionSourceRegistry.delete(normalizeDailyActionSourceName(source));
}

function dailyActionSourceSnapshot() {
  return Array.from(dailyActionSourceRegistry.entries()).map(([source, records]) => ({
    source,
    count: records.length,
  }));
}

function dailyActionCombinedDecisionRecords() {
  const combined = [];
  const seen = new Set();

  const pushRecord = (record, source) => {
    const symbol = String(record?.symbol || record?.ticker || "").trim().toUpperCase();
    if (!symbol || seen.has(symbol)) return;

    combined.push({
      ...record,
      symbol,
      source,
    });
    seen.add(symbol);
  };

  for (const record of dailyActionLiveRegistry.values()) {
    pushRecord(record, "decision-center");
  }

  for (const [source, records] of dailyActionSourceRegistry.entries()) {
    for (const record of records) {
      pushRecord(record, source);
    }
  }

  return combined;
}

const dailyActionLiveRegistry = new Map();

function dailyActionRecordFromDecisionDetails(details) {
  const symbol = String(
    details?.symbol ||
    details?.ticker ||
    details?.instrument?.symbol ||
    details?.instrument?.ticker ||
    ""
  ).trim().toUpperCase();

  const market = String(
    details?.market ||
    details?.instrument?.market ||
    "GPW"
  ).trim().toUpperCase();

  const currentPriceCandidates = [
    details?.current_price,
    details?.currentPrice,
    details?.market_price,
    details?.marketPrice,
    details?.price,
    details?.last_price,
    details?.lastPrice,
  ];
  let currentPrice = null;
  for (const value of currentPriceCandidates) {
    const parsed = Number(value);
    if (Number.isFinite(parsed) && parsed > 0) {
      currentPrice = parsed;
      break;
    }
  }

  const history =
    Array.isArray(details?.history) ? details.history :
    Array.isArray(details?.decision_history) ? details.decision_history :
    Array.isArray(details?.decisionHistory) ? details.decisionHistory :
    Array.isArray(details?.timeline) ? details.timeline :
    Array.isArray(details?.decision_history_timeline) ? details.decision_history_timeline :
    [];

  return {
    symbol,
    market,
    current_price: currentPrice,
    name: String(
      details?.name ||
      details?.instrument_name ||
      details?.instrument?.name ||
      ""
    ),
    history,
  };
}

function registerDailyActionLiveDecision(details) {
  const record = dailyActionRecordFromDecisionDetails(details);
  if (!record.symbol) return false;
  dailyActionLiveRegistry.set(record.symbol, record);
  return true;
}

function dailyActionLiveDecisionRecords() {
  return Array.from(dailyActionLiveRegistry.values());
}

function renderDailyActionLiveRanking(limit = 5, activeSymbol = "") {
  return renderDailyActionRankingFromDecisionRecords(
    dailyActionCombinedDecisionRecords(),
    limit,
    activeSymbol
  );
}

function normalizeDailyActionRankingRecords(records) {
  const normalized = [];
  const seen = new Set();

  for (const record of Array.isArray(records) ? records : []) {
    const symbol = String(record?.symbol || record?.ticker || "").trim().toUpperCase();
    if (!symbol || seen.has(symbol)) continue;

    const history =
      Array.isArray(record?.history) ? record.history :
      Array.isArray(record?.decision_history) ? record.decision_history :
      Array.isArray(record?.timeline) ? record.timeline :
      [];

    const market = String(record?.market || "GPW").trim().toUpperCase();
    const currentPriceCandidates = [
      record?.current_price,
      record?.currentPrice,
      record?.market_price,
      record?.marketPrice,
      record?.price,
      record?.last_price,
      record?.lastPrice,
    ];
    let currentPrice = null;
    for (const value of currentPriceCandidates) {
      const parsed = Number(value);
      if (Number.isFinite(parsed) && parsed > 0) {
        currentPrice = parsed;
        break;
      }
    }

    normalized.push({
      symbol,
      market,
      current_price: currentPrice,
      name: String(record?.name || record?.instrument_name || ""),
      history,
    });
    seen.add(symbol);
  }

  return normalized;
}

function buildDailyActionRankingFromDecisionRecords(records) {
  return rankDailyActionItems(normalizeDailyActionRankingRecords(records));
}

function renderDailyActionRankingFromDecisionRecords(records, limit = 5, activeSymbol = "") {
  return renderDailyActionRanking(
    normalizeDailyActionRankingRecords(records),
    limit,
    activeSymbol
  );
}


function dailyActionHistoryCoverage(history) {
  const rows = Array.isArray(history) ? history : [];
  const count = rows.length;

  if (count >= 3) {
    return { level: "FULL", count, label: "PEŁNA HISTORIA" };
  }

  if (count > 0) {
    return { level: "PARTIAL", count, label: "CZĘŚCIOWA HISTORIA" };
  }

  return { level: "NONE", count: 0, label: "BRAK HISTORII" };
}

function dailyActionSourceQuality(item) {
  const coverage = dailyActionHistoryCoverage(item?.history);
  return {
    sourceQuality: coverage.level === "NONE" ? "SOURCE_ONLY" : "DECISION",
    coverage,
  };
}


function dailyActionCoverageSummary(items) {
  const ranked = rankDailyActionItems(items);
  const total = ranked.length;

  const counts = ranked.reduce(
    (acc, item) => {
      const level = item?.coverage?.level || "NONE";
      if (level === "FULL") acc.full += 1;
      else if (level === "PARTIAL") acc.partial += 1;
      else acc.none += 1;
      return acc;
    },
    { full: 0, partial: 0, none: 0 }
  );

  const covered = counts.full + counts.partial;
  const coverageRatio = total ? covered / total : 0;

  return {
    total,
    full: counts.full,
    partial: counts.partial,
    none: counts.none,
    covered,
    coverageRatio,
    coveragePct: Math.round(coverageRatio * 100),
  };
}


function dailyActionCoverageTrustLevel(summary) {
  const pct = Number(summary?.coveragePct || 0);
  if (pct >= 80) {
    return { level: "HIGH", label: "WYSOKIE", message: "Ranking opiera się głównie na instrumentach z historią decyzji." };
  }
  if (pct >= 50) {
    return { level: "MEDIUM", label: "ŚREDNIE", message: "Ranking ma częściowe pokrycie historią. Sprawdź pozycje bez pełnych danych." };
  }
  return { level: "LOW", label: "NISKIE", message: "Duża część instrumentów nie ma historii decyzji. Traktuj ranking ostrożnie." };
}

function renderDailyActionCoverageSummary(items) {
  const summary = dailyActionCoverageSummary(items);
  const trust = dailyActionCoverageTrustLevel(summary);
  return `
    <div class="daily-action-coverage-summary"
         data-daily-action-coverage-summary
         data-coverage-pct="${summary.coveragePct}"
         data-coverage-trust="${trust.level}">
      <div class="daily-action-coverage-summary__headline">
        <span>Pokrycie danych</span>
        <strong>${summary.coveragePct}%</strong>
      </div>
      <div class="daily-action-coverage-summary__trust">
        <span>Wiarygodność rankingu</span>
        <strong>${trust.label}</strong>
        <small>${trust.message}</small>
      </div>
      <div class="daily-action-coverage-summary__stats">
        <span data-coverage-level="FULL">Pełna historia: <b>${summary.full}</b></span>
        <span data-coverage-level="PARTIAL">Częściowa: <b>${summary.partial}</b></span>
        <span data-coverage-level="NONE">Brak historii: <b>${summary.none}</b></span>
      </div>
    </div>
  `;
}

function rankDailyActionItems(items) {
  return (Array.isArray(items) ? items : [])
    .map((item) => {
      const history = Array.isArray(item?.history) ? item.history : [];
      const daily = decisionDailyActionSummary(history);
      const quality = dailyActionSourceQuality({ ...item, history });

      return {
        symbol: String(item?.symbol || item?.ticker || "—"),
        name: String(item?.name || ""),
        source: String(item?.source || ""),
        ...daily,
        ...quality,
        label: quality.sourceQuality === "SOURCE_ONLY" ? "BRAK HISTORII" : daily.label,
        headline:
          quality.sourceQuality === "SOURCE_ONLY"
            ? "Instrument jest w zakresie rankingu, ale brak historii decyzji."
            : daily.headline,
      };
    })
    .sort((a, b) => {
      const qualityOrder = { DECISION: 1, SOURCE_ONLY: 0 };
      return (
        (qualityOrder[b.sourceQuality] - qualityOrder[a.sourceQuality]) ||
        (b.priority - a.priority) ||
        a.symbol.localeCompare(b.symbol)
      );
    });
}


function dailyActionRankingTrustGuard(items) {
  const summary = dailyActionCoverageSummary(items);
  const trust = dailyActionCoverageTrustLevel(summary);
  if (trust.level === "LOW") return { level:"LOW", label:"OSTROŻNIE", message:"Niskie pokrycie historią. Kolejność rankingu traktuj orientacyjnie." };
  if (trust.level === "MEDIUM") return { level:"MEDIUM", label:"UMIARKOWANE ZAUFANIE", message:"Ranking jest użyteczny, ale część instrumentów ma niepełne dane." };
  return { level:"HIGH", label:"DOBRE POKRYCIE", message:"Ranking opiera się głównie na instrumentach z historią decyzji." };
}

function dailyActionMissingCoverageDiagnostics(items) {
  const ranked = rankDailyActionItems(items);
  const none = ranked.filter((item) => item?.coverage?.level === "NONE");
  const partial = ranked.filter((item) => item?.coverage?.level === "PARTIAL");
  return {
    none,
    partial,
    affected: none.length + partial.length,
    hasGaps: none.length > 0 || partial.length > 0,
  };
}


function dailyActionCoverageGuidance(item) {
  const level = String(item?.coverage?.level || "NONE").toUpperCase();
  if (level === "PARTIAL") {
    return {
      level: "PARTIAL",
      label: "ZWERYFIKUJ HISTORIĘ",
      message: "Historia jest częściowa. Zweryfikuj starsze wpisy i świeżość danych.",
    };
  }
  if (level === "NONE") {
    return {
      level: "NONE",
      label: "SPRAWDŹ INSTRUMENT",
      message: "Otwórz instrument i sprawdź szczegóły decyzji przed interpretacją rankingu.",
    };
  }
  return {
    level: "FULL",
    label: "DANE KOMPLETNE",
    message: "Historia decyzji jest wystarczająca do standardowej interpretacji rankingu.",
  };
}

function renderDailyActionCoverageGuidance(item) {
  const guidance = dailyActionCoverageGuidance(item);
  return `<small class="daily-action-missing-coverage__guidance" data-guidance-level="${guidance.level}"><strong>${guidance.label}</strong> · ${guidance.message}</small>`;
}

function renderDailyActionMissingCoverageDiagnostics(items) {
  const gaps = dailyActionMissingCoverageDiagnostics(items);
  if (!gaps.hasGaps) return "";

  const symbols = (rows) => rows.map((item) => `
    <button type="button"
            class="daily-action-missing-coverage__instrument"
            data-open-missing-coverage-instrument
            data-symbol="${item.symbol}">${item.symbol}</button>`).join(", ");
  return `
    <div class="daily-action-missing-coverage" data-daily-action-missing-coverage>
      <div class="daily-action-missing-coverage__header">
        <span>Braki danych</span>
        <strong>${gaps.affected}</strong>
      </div>
      ${gaps.none.length ? `<div data-gap-level="NONE"><b>Brak historii:</b> ${symbols(gaps.none)}${renderDailyActionCoverageGuidance(gaps.none[0])}</div>` : ""}
      ${gaps.partial.length ? `<div data-gap-level="PARTIAL"><b>Częściowa historia:</b> ${symbols(gaps.partial)}${renderDailyActionCoverageGuidance(gaps.partial[0])}</div>` : ""}
    </div>
  `;
}

function renderDailyActionRankingTrustGuard(items) {
  const guard = dailyActionRankingTrustGuard(items);
  return `<div class="daily-action-ranking-guard" data-daily-action-ranking-guard data-ranking-trust="${guard.level}"><strong>${guard.label}</strong><span>${guard.message}</span></div>`;
}


function dailyActionDataReadiness(items) {
  const summary = dailyActionCoverageSummary(items);
  const trust = dailyActionCoverageTrustLevel(summary);

  if (trust.level === "HIGH" && summary.none === 0) {
    return {
      status: "READY",
      label: "GOTOWE",
      message: "Zakres danych jest wystarczający do standardowej interpretacji Priorytetów dnia.",
    };
  }

  if (trust.level === "LOW") {
    return {
      status: "LIMITED",
      label: "OGRANICZONE DANE",
      message: "Pokrycie historią jest zbyt słabe, aby traktować ranking jako mocny sygnał.",
    };
  }

  return {
    status: "VERIFY",
    label: "WYMAGA WERYFIKACJI",
    message: "Część instrumentów ma niepełną lub brakującą historię decyzji.",
  };
}


function dailyActionReadinessExplanation(items) {
  const summary = dailyActionCoverageSummary(items);
  const readiness = dailyActionDataReadiness(items);

  let limitingFactor = "Brak istotnych ograniczeń gotowości danych.";
  if (summary.none > 0) {
    limitingFactor = `${summary.none} instrumentów nie ma historii decyzji.`;
  } else if (summary.partial > 0) {
    limitingFactor = `${summary.partial} instrumentów ma tylko częściową historię.`;
  }

  return {
    status: readiness.status,
    full: summary.full,
    partial: summary.partial,
    none: summary.none,
    total: summary.total,
    limitingFactor,
  };
}

function renderDailyActionReadinessExplanation(items) {
  const explanation = dailyActionReadinessExplanation(items);
  return `
    <div class="daily-action-readiness-explanation"
         data-daily-action-readiness-explanation
         data-readiness-status="${explanation.status}">
      <span>Dlaczego?</span>
      <div class="daily-action-readiness-explanation__stats">
        <b>Pełna: ${explanation.full}</b>
        <b>Częściowa: ${explanation.partial}</b>
        <b>Brak: ${explanation.none}</b>
      </div>
      <small>${explanation.limitingFactor}</small>
    </div>
  `;
}

function renderDailyActionDataReadiness(items) {
  const readiness = dailyActionDataReadiness(items);
  return `
    <div class="daily-action-readiness"
         data-daily-action-readiness
         data-readiness-status="${readiness.status}">
      <span>Gotowość danych</span>
      <strong>${readiness.label}</strong>
      <small>${readiness.message}</small>
    </div>
  `;
}


function dailyActionReadinessAttentionSignal(items) {
  const readiness = dailyActionDataReadiness(items);
  if (readiness.status === "LIMITED") {
    return {
      status: "LIMITED",
      label: "OGRANICZONE",
      message: "Dane wymagają ostrożnej interpretacji.",
    };
  }
  if (readiness.status === "VERIFY") {
    return {
      status: "VERIFY",
      label: "SPRAWDŹ",
      message: "Część danych wymaga weryfikacji.",
    };
  }
  return {
    status: "READY",
    label: "OK",
    message: "Dane są gotowe do standardowej interpretacji.",
  };
}

function renderDailyActionReadinessAttentionSignal(items) {
  const signal = dailyActionReadinessAttentionSignal(items);
  if (signal.status === "READY") {
    return `<span class="daily-action-readiness-signal" data-readiness-signal="${signal.status}" title="${signal.message}">${signal.label}</span>`;
  }
  return `<button type="button" class="daily-action-readiness-signal daily-action-readiness-signal--action" data-readiness-signal="${signal.status}" data-open-daily-action-readiness title="${signal.message}">${signal.label}</button>`;
}


const DAILY_ACTION_WORKFLOW_STORAGE_KEY = "inwestor.dailyActionWorkflowState.v1";
const DAILY_ACTION_WORKFLOW_BY_SYMBOL_STORAGE_KEY = "inwestor.dailyActionWorkflowStateBySymbol.v2";
const DAILY_ACTION_WORKFLOW_CONTEXT_STORAGE_KEY = "inwestor.dailyActionWorkflowContextBySymbol.v1";

function dailyActionWorkflowContextMap() {
  try {
    const raw = window.localStorage?.getItem(DAILY_ACTION_WORKFLOW_CONTEXT_STORAGE_KEY) || "{}";
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
  } catch (_error) {
    return {};
  }
}

function dailyActionWorkflowContextForSymbol(symbol) {
  const key = dailyActionWorkflowSymbol(symbol);
  const row = dailyActionWorkflowContextMap()[key];
  if (!row || typeof row !== "object" || Array.isArray(row)) {
    return { reason: "", targetPrice: "" };
  }
  return {
    reason: String(row.reason || "").slice(0, 240),
    targetPrice: String(row.targetPrice || "").slice(0, 32),
  };
}

function dailyActionWorkflowMarketPrice(item) {
  const candidates = [
    item?.current_price,
    item?.currentPrice,
    item?.market_price,
    item?.marketPrice,
    item?.price,
    item?.last_price,
    item?.lastPrice,
  ];

  for (const value of candidates) {
    const number = Number(value);
    if (Number.isFinite(number) && number > 0) return number;
  }

  return null;
}

function dailyActionWorkflowTargetDistance(item, context) {
  const marketPrice = dailyActionWorkflowMarketPrice(item);
  const targetPrice = Number(context?.targetPrice);

  if (!Number.isFinite(targetPrice) || targetPrice <= 0) {
    return {
      status: "NO_TARGET",
      marketPrice,
      targetPrice: null,
      distance: null,
      distancePct: null,
      label: "BRAK POZIOMU PLANU",
    };
  }

  if (!Number.isFinite(marketPrice) || marketPrice <= 0) {
    return {
      status: "NO_MARKET_PRICE",
      marketPrice: null,
      targetPrice,
      distance: null,
      distancePct: null,
      label: "BRAK BIEŻĄCEGO KURSU",
    };
  }

  const distance = marketPrice - targetPrice;
  const distancePct = (distance / targetPrice) * 100;
  const epsilon = 0.000001;

  if (Math.abs(distance) <= epsilon) {
    return {
      status: "AT_TARGET",
      marketPrice,
      targetPrice,
      distance: 0,
      distancePct: 0,
      label: "NA POZIOMIE PLANU",
    };
  }

  return {
    status: distance > 0 ? "ABOVE" : "BELOW",
    marketPrice,
    targetPrice,
    distance,
    distancePct,
    label: distance > 0 ? "POWYŻEJ PLANU" : "PONIŻEJ PLANU",
  };
}

function dailyActionWorkflowTargetProximity(signal) {
  if (!signal || signal.status === "NO_TARGET") {
    return { level: "NONE", label: "BRAK POZIOMU", message: "Ustaw poziom ceny, aby ocenić bliskość planu." };
  }
  if (signal.status === "NO_MARKET_PRICE") {
    return { level: "UNKNOWN", label: "BRAK KURSU", message: "Brak bieżącego kursu do oceny bliskości planu." };
  }
  const pct = Math.abs(Number(signal.distancePct || 0));
  if (signal.status === "AT_TARGET" || pct <= 0.000001) {
    return { level: "AT_TARGET", label: "NA POZIOMIE", message: "Bieżący kurs znajduje się na zapisanym poziomie planu." };
  }
  if (pct <= 1) {
    return { level: "VERY_CLOSE", label: "BARDZO BLISKO", message: "Kurs jest w odległości do 1% od poziomu planu." };
  }
  if (pct <= 2) {
    return { level: "CLOSE", label: "BLISKO", message: "Kurs jest w odległości do 2% od poziomu planu." };
  }
  if (pct <= 5) {
    return { level: "NEAR", label: "ZBLIŻA SIĘ", message: "Kurs jest w odległości do 5% od poziomu planu." };
  }
  return { level: "FAR", label: "DALEKO OD PLANU", message: "Kurs jest dalej niż 5% od zapisanego poziomu planu." };
}

function renderDailyActionWorkflowTargetProximity(signal) {
  const proximity = dailyActionWorkflowTargetProximity(signal);
  return `<div class="daily-action-workflow-proximity"
       data-workflow-target-proximity
       data-proximity-level="${proximity.level}">
    <span>Bliskość planu</span>
    <strong>${proximity.label}</strong>
    <small>${proximity.message}</small>
  </div>`;
}

function dailyActionWorkflowAttentionSummary(items) {
  const rows = Array.isArray(items) ? items : [];
  const summary = { total: rows.length, planned: 0, missingMarketPrice: 0, near: 0, close: 0, veryClose: 0, atTarget: 0, attention: 0 };
  const seen = new Set();
  for (const item of rows) {
    const symbol = dailyActionWorkflowSymbol(item?.symbol || item?.ticker || "");
    if (!symbol || seen.has(symbol)) continue;
    seen.add(symbol);
    const context = dailyActionWorkflowContextForSymbol(symbol);
    const targetPrice = Number(context?.targetPrice);
    if (!Number.isFinite(targetPrice) || targetPrice <= 0) continue;
    summary.planned += 1;
    const distance = dailyActionWorkflowTargetDistance(item, context);
    const proximity = dailyActionWorkflowTargetProximity(distance);
    if (proximity.level === "UNKNOWN") { summary.missingMarketPrice += 1; continue; }
    if (proximity.level === "AT_TARGET") { summary.atTarget += 1; summary.attention += 1; continue; }
    if (proximity.level === "VERY_CLOSE") { summary.veryClose += 1; summary.attention += 1; continue; }
    if (proximity.level === "CLOSE") { summary.close += 1; summary.attention += 1; continue; }
    if (proximity.level === "NEAR") { summary.near += 1; summary.attention += 1; }
  }
  return summary;
}

function dailyActionWorkflowAttentionHeadline(summary) {
  if (!summary?.planned) return { level: "NONE", label: "BRAK AKTYWNYCH POZIOMÓW", message: "Dodaj poziom ceny w planie instrumentu, aby śledzić bliskość." };
  if (summary.atTarget > 0 || summary.veryClose > 0) return { level: "HIGH", label: "WYMAGA UWAGI", message: `${summary.atTarget + summary.veryClose} instrumentów jest na poziomie lub maksymalnie 1% od planu.` };
  if (summary.close > 0) return { level: "MEDIUM", label: "BLISKO PLANU", message: `${summary.close} instrumentów jest maksymalnie 2% od poziomu planu.` };
  if (summary.near > 0) return { level: "LOW", label: "ZBLIŻA SIĘ", message: `${summary.near} instrumentów jest maksymalnie 5% od poziomu planu.` };
  return { level: "QUIET", label: "BRAK BLISKICH POZIOMÓW", message: "Żaden instrument z dostępnym kursem nie znajduje się obecnie w odległości do 5% od planu." };
}

function renderDailyActionWorkflowAttentionSummary(items) {
  const summary = dailyActionWorkflowAttentionSummary(items);
  const headline = dailyActionWorkflowAttentionHeadline(summary);
  return `<div class="daily-action-workflow-attention-summary" data-daily-action-workflow-attention-summary data-workflow-attention-level="${headline.level}">
    <div class="daily-action-workflow-attention-summary__headline"><span>Plany cenowe</span><strong>${headline.label}</strong><small>${headline.message}</small></div>
    <div class="daily-action-workflow-attention-summary__stats">
      <span data-attention-stat="PLANNED">Poziomy: <b>${summary.planned}</b></span>
      <span data-attention-stat="NEAR">&lt;=5%: <b>${summary.near}</b></span>
      <span data-attention-stat="CLOSE">&lt;=2%: <b>${summary.close}</b></span>
      <span data-attention-stat="VERY_CLOSE">&lt;=1%: <b>${summary.veryClose}</b></span>
      <span data-attention-stat="AT_TARGET">Na poziomie: <b>${summary.atTarget}</b></span>
      <span data-attention-stat="NO_MARKET_PRICE">Bez kursu: <b>${summary.missingMarketPrice}</b></span>
    </div>
  </div>`;
}

function dailyActionWorkflowTargetDistanceText(signal) {
  if (!signal || signal.status === "NO_TARGET") {
    return "Ustaw poziom ceny, aby zobaczyć odległość od planu.";
  }

  if (signal.status === "NO_MARKET_PRICE") {
    return "Brak bieżącego kursu w danych tego instrumentu.";
  }

  const absDistance = Math.abs(Number(signal.distance || 0));
  const absPct = Math.abs(Number(signal.distancePct || 0));

  return `Kurs ${Number(signal.marketPrice).toFixed(2)} · plan ${Number(signal.targetPrice).toFixed(2)} · różnica ${absDistance.toFixed(2)} (${absPct.toFixed(1)}%)`;
}

function dailyActionWorkflowEscapeAttribute(value) {
  return String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function dailyActionWorkflowSymbol(value) {
  return String(value || "").trim().toUpperCase();
}

function dailyActionWorkflowStateMap() {
  try {
    const raw = window.localStorage?.getItem(DAILY_ACTION_WORKFLOW_BY_SYMBOL_STORAGE_KEY) || "{}";
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
  } catch (_error) {
    return {};
  }
}

function dailyActionWorkflowStoredStateForSymbol(symbol) {
  const key = dailyActionWorkflowSymbol(symbol);
  const map = dailyActionWorkflowStateMap();
  const value = String(map[key] || "").trim().toUpperCase();
  if (["WATCHING", "WAIT_PRICE", "PLANNING", "SKIP"].includes(value)) return value;
  return dailyActionWorkflowStoredState();
}


function dailyActionWorkflowStoredState() {
  try {
    const value = String(window.localStorage?.getItem(DAILY_ACTION_WORKFLOW_STORAGE_KEY) || "").trim().toUpperCase();
    return ["WATCHING", "WAIT_PRICE", "PLANNING", "SKIP"].includes(value) ? value : "WATCHING";
  } catch (_error) {
    return "WATCHING";
  }
}

function dailyActionWorkflowFoundationState(value) {
  const state = String(value || "").trim().toUpperCase();
  const allowed = new Set(["WATCHING", "WAIT_PRICE", "PLANNING", "SKIP"]);
  return allowed.has(state) ? state : "WATCHING";
}

function dailyActionWorkflowFoundationMeta(value) {
  const state = dailyActionWorkflowFoundationState(value);

  if (state === "WAIT_PRICE") {
    return {
      state,
      label: "CZEKAM NA CENĘ",
      message: "Instrument pozostaje na radarze, ale decyzja czeka na lepszy poziom wejścia.",
    };
  }

  if (state === "PLANNING") {
    return {
      state,
      label: "PLANUJĘ",
      message: "Instrument jest kandydatem do przygotowania planu działania.",
    };
  }

  if (state === "SKIP") {
    return {
      state,
      label: "POMIJAM",
      message: "Instrument pozostaje poza aktywnym planem na dziś.",
    };
  }

  return {
    state: "WATCHING",
    label: "OBSERWUJĘ",
    message: "Instrument jest obserwowany bez automatycznego działania.",
  };
}

function renderDailyActionWorkflowFoundation(items = [], activeSymbol = "") {
  const rows = Array.isArray(items) ? items : [];
  const normalizedActiveSymbol = dailyActionWorkflowSymbol(activeSymbol);
  const activeItem = normalizedActiveSymbol
    ? rows.find(
        (item) =>
          dailyActionWorkflowSymbol(item?.symbol || item?.ticker || "") ===
          normalizedActiveSymbol
      )
    : null;
  const firstItem =
    activeItem ||
    rows.find((item) => item && (item.symbol || item.ticker)) ||
    null;
  const symbol = dailyActionWorkflowSymbol(firstItem?.symbol || firstItem?.ticker || "");
  const market = String(firstItem?.market || "GPW").trim().toUpperCase();
  const workflow = dailyActionWorkflowFoundationMeta(dailyActionWorkflowStoredStateForSymbol(symbol));
  const context = dailyActionWorkflowContextForSymbol(symbol);
  const targetDistance = dailyActionWorkflowTargetDistance(firstItem, context);

  return `
    <div class="daily-action-workflow-foundation"
         data-daily-action-workflow
         data-workflow-persisted
         data-workflow-symbol="${symbol}"
         data-workflow-market="${market}"
         data-workflow-current-price="${targetDistance.marketPrice ?? ""}"
         data-workflow-state="${workflow.state}">
      <div class="daily-action-workflow-foundation__header">
        <span>Plan działania${symbol ? ` · ${symbol}` : ""}</span>
        <strong>${workflow.label}</strong>
      </div>
      <small>${workflow.message}</small>
      <div class="daily-action-workflow-foundation__states"
           aria-label="Dostępne stany planu działania">
        <button type="button" data-workflow-option="WATCHING" data-set-daily-action-workflow="WATCHING">Obserwuję</button>
        <button type="button" data-workflow-option="WAIT_PRICE" data-set-daily-action-workflow="WAIT_PRICE">Czekam na cenę</button>
        <button type="button" data-workflow-option="PLANNING" data-set-daily-action-workflow="PLANNING">Planuję</button>
        <button type="button" data-workflow-option="SKIP" data-set-daily-action-workflow="SKIP">Pomijam</button>
      </div>
      <div class="daily-action-workflow-target-distance"
           data-workflow-target-distance
           data-target-distance-status="${targetDistance.status}">
        <span>Odległość od planu</span>
        <strong>${targetDistance.label}</strong>
        <small>${dailyActionWorkflowTargetDistanceText(targetDistance)}</small>
      </div>
      ${renderDailyActionWorkflowTargetProximity(targetDistance)}
      <div class="daily-action-workflow-context" data-daily-action-workflow-context>
        <label>
          <span>Poziom ceny</span>
          <input type="number"
                 inputmode="decimal"
                 step="0.01"
                 min="0"
                 data-workflow-target-price
                 value="${dailyActionWorkflowEscapeAttribute(context.targetPrice)}"
                 placeholder="np. 52.00">
        </label>
        <label class="daily-action-workflow-context__reason">
          <span>Powód / warunek</span>
          <input type="text"
                 maxlength="240"
                 data-workflow-reason
                 value="${dailyActionWorkflowEscapeAttribute(context.reason)}"
                 placeholder="np. Czekam na korektę do strefy wejścia">
        </label>
        <button type="button"
                class="daily-action-workflow-context__save"
                data-save-daily-action-workflow-context>Zapisz plan</button>
        <small data-workflow-context-status aria-live="polite"></small>
      </div>
    </div>
  `;
}

function renderDailyActionRanking(items, limit = 5, activeSymbol = "") {
  const ranked = rankDailyActionItems(items).slice(0, Math.max(0, limit));
  if (!ranked.length) {
    return `<section class="daily-action-ranking" data-daily-action-ranking>
      <div class="daily-action-ranking__header"><span>Priorytety dnia</span><strong>Brak pozycji do oceny</strong></div>
    </section>`;
  }
  return `<section class="daily-action-ranking" data-daily-action-ranking>
    <div class="daily-action-ranking__header"><span>Priorytety dnia ${renderDailyActionReadinessAttentionSignal(items)}</span><strong>Top ${ranked.length}</strong></div>
    ${renderDailyActionWorkflowAttentionSummary(items)}
    ${renderDailyActionWorkflowFoundation(items, activeSymbol)}
    ${renderDailyActionCoverageSummary(items)}
    ${renderDailyActionDataReadiness(items)}
    ${renderDailyActionReadinessExplanation(items)}
    ${renderDailyActionRankingTrustGuard(items)}
    ${renderDailyActionMissingCoverageDiagnostics(items)}
    <ol class="daily-action-ranking__list">
      ${ranked.map((item,index)=>`<li data-daily-action-rank="${index + 1}" data-daily-action-level="${item.level}">
        <span class="daily-action-ranking__position">${index + 1}</span>
        <div class="daily-action-ranking__instrument"><strong>${item.symbol}</strong>${item.name ? `<small>${item.name}</small>` : ""}</div>
        <div class="daily-action-ranking__state">
          <strong>${item.label}</strong>
          <small>${item.headline}</small>
          <span class="daily-action-ranking__coverage" data-history-coverage="${item.coverage.level}">
            ${item.coverage.label}${item.coverage.count ? ` · ${item.coverage.count}` : ""}
          </span>
        </div>
        <button type="button"
                class="daily-action-ranking__open"
                data-open-daily-action-instrument
                data-symbol="${item.symbol}">Otwórz</button>
      </li>`).join("")}
    </ol>
  </section>`;
}

function renderDecisionDailyActionSummary(history) {
  const daily = decisionDailyActionSummary(history);
  return `
    <section class="decision-daily-action"
             data-decision-daily-action
             data-daily-action-level="${daily.level}"
             data-daily-action-priority="${daily.priority}">
      <div class="decision-daily-action__header">
        <span>Dzisiaj</span>
        <strong>${daily.label}</strong>
      </div>
      <h4>${daily.headline}</h4>
      <p>${daily.reason}</p>
      <div class="decision-daily-action__next">
        <span>Następny krok</span>
        <b>${daily.nextAction}</b>
      </div>
    </section>
  `;
}

function renderDecisionAttentionCompactSignal(history) {
  const signal = decisionAttentionCompactSignal(history);
  const guidance = decisionAttentionCompactGuidance(signal);
  const showDetails = signal.level === "WATCH" || signal.level === "WARNING";
  return `
    <div class="decision-attention-compact"
         data-decision-attention-compact
         data-attention-role="primary"
         data-attention-level="${signal.level}">
      <span>Stan decyzji</span>
      <strong>${signal.label}</strong>
      <small>${signal.detail}</small>
      <div class="decision-attention-compact__guidance">
        <span>${guidance.label}</span>
        <b>${guidance.action}</b>
        ${showDetails
          ? `<button type="button" class="decision-attention-compact__details" data-show-decision-attention-details>Pokaż szczegóły</button>`
          : ""}
      </div>
    </div>
  `;
}

function renderDecisionTimelineTrendSummary(history) {
  const summary = decisionTimelineTrendSummary(history);
  return `${renderDecisionTimelineTrendAlert(summary)}
  <div class="decision-timeline-summary" data-decision-timeline-summary>
    <div class="decision-timeline-summary__title">Trend historii decyzji</div>
    <div class="decision-timeline-summary__grid">
      <div><span>Stabilność decyzji</span><strong>${summary.stability}</strong></div>
      <div><span>Decision Confidence</span><strong>${summary.confidenceTrend}</strong></div>
      <div><span>Fair Value</span><strong>${summary.fairValueTrend}</strong></div>
      <div><span>Istotne zmiany</span><strong>${summary.significantChanges}</strong></div>
    </div>
  </div>`;
}

function renderUnifiedDecisionTimeline(history) {
  const entries = unifiedDecisionTimeline(history);
  if (!entries.length) {
    return `<p class="muted">Brak zapisanej historii decyzji i rechecków.</p>`;
  }
  return `<ol class="decision-history-timeline decision-history-timeline--unified">${entries.map((entry) => {
    const item = entry.item || {};
    if (entry.kind === "RECHECK") {
      const significant = Boolean(item.changed || (Array.isArray(item.changes) && item.changes.length));
      return `<li class="decision-history-entry decision-history-entry--recheck" data-history-kind="RECHECK" data-history-significant="${significant ? "true" : "false"}" data-recheck-changed="${item.changed ? "true" : "false"}">
        <div class="decision-history-entry__header"><span class="decision-history-entry__badge">RECHECK</span><strong>${item.created_at || "—"}</strong><span>${item.action_label || item.action_code || "Odświeżenie"}</span></div>
        <div class="muted">${item.changed ? "Decyzja zmieniona po odświeżeniu" : "Decyzja bez zmian po odświeżeniu"}</div>
        ${Array.isArray(item.changes) && item.changes.length
          ? `<ul>${item.changes.map((change) => `<li>${change}</li>`).join("")}</ul>`
          : `<div class="muted">Brak istotnych różnic w decyzji, score, confidence lub Fair Value.</div>`}
      </li>`;
    }
    const significant = Array.isArray(item.changes) && item.changes.length > 0;
    return `<li class="decision-history-entry decision-history-entry--snapshot" data-history-kind="SNAPSHOT" data-history-significant="${significant ? "true" : "false"}">
      <div class="decision-history-entry__header"><span class="decision-history-entry__badge">SNAPSHOT</span><strong>${item.created_at || "—"}</strong><span>${item.priority_action || "WAIT"}</span><span>confidence ${Number(item.decision_confidence_score || 0).toFixed(1)}</span></div>
      <div class="muted">Evidence: ${item.evidence_quality || "INSUFFICIENT"} · Fair Value: ${item.valuation_alignment || "NEUTRAL"} · Quality: ${item.final_quality_status || "CAUTION"}</div>
      ${Array.isArray(item.changes) && item.changes.length
        ? `<ul>${item.changes.map((change) => `<li><strong>${change.label || change.field}:</strong> ${change.before ?? "—"} → ${change.after ?? "—"}</li>`).join("")}</ul>`
        : `<div class="muted">${item.change_status === "NO_BASELINE" ? "Stan bazowy historii." : "Brak zmian względem poprzedniego snapshotu."}</div>`}
    </li>`;
  }).join("")}</ol>`;
}

export function renderCompositeDecisionDetails(root, data, history = null) {
  const dailyActionHistory = Array.isArray(history?.items)
    ? history.items
    : Array.isArray(data?.history)
      ? data.history
      : [];
  registerDailyActionLiveDecision({
    ...data,
    history: dailyActionHistory,
  });
  if (!root) return;
  const components = Array.isArray(data?.components) ? data.components : [];
  const strengths = Array.isArray(data?.strengths) ? data.strengths : [];
  const weaknesses = Array.isArray(data?.weaknesses) ? data.weaknesses : [];
  const followUp = Array.isArray(data?.follow_up) ? data.follow_up : [];

  root.innerHTML = `
    <div class="decision-details__headline">
      <div>
        <span class="decision-details__instrument">${data.market}:${data.ticker}</span>
        <strong>${fmt(data.score)}/100</strong>
      </div>
      <div>
        <span>${data.priority_label || data.priority_action || "—"}</span>
        <span>${data.queue_label || data.queue_action || "—"}</span>
        <span>Coverage ${pct(data.coverage_pct)}</span>
        <span>Confidence ${pct(data.confidence_pct)}</span>
        <span>Jakość danych <strong>${data.data_quality_label || "—"}</strong></span>
        <span>${data.decision_ready ? "GOTOWE DO DECYZJI" : "WYNIK WSTĘPNY"}</span>
      </div>
    </div>

    <section class="decision-ux-summary" data-decision-ux="executive" data-priority-action="${data.priority_action || "WAIT"}" data-final-quality="${data.final_decision_quality_status || "CAUTION"}" data-fair-value-alignment="${data.decision_confidence_valuation_alignment || "NEUTRAL"}">
      <div class="decision-ux-summary__hero">
        <div class="decision-ux-summary__lead">
          <span class="decision-ux-summary__eyebrow">DECYZJA</span>
          <h3>${data.priority_label || data.priority_action || "—"}</h3>
          <p>${data.decision_summary || data.decision_reason || "Ocena wymaga dalszej analizy."}</p>
        </div>
        <div class="decision-ux-summary__decision-meta">
          <div class="decision-ux-summary__score" aria-label="Composite score">
            <strong>${fmt(data.score)}</strong><span>/100</span>
          </div>
          <span class="decision-ux-summary__readiness" data-ready="${data.decision_ready ? "true" : "false"}">${data.decision_ready ? "GOTOWE DO DECYZJI" : "WYNIK WSTĘPNY"}</span>
        </div>
      </div>
      <div class="decision-ux-summary__grid">
        <article data-ux-section="why">
          <span>DLACZEGO</span>
          <strong>${data.decision_explanation_headline || "Dlaczego ta decyzja?"}</strong>
          <p>${data.decision_explanation_summary || data.decision_reason || data.priority_reason || "Brak dodatkowego uzasadnienia."}</p>
        </article>
        <article data-ux-section="now">
          <span>CO TERAZ</span>
          <strong>${data.decision_next_action || data.next_step || "Obserwuj sytuację"}</strong>
          <p>${data.decision_actionability_summary || "Działanie powinno wynikać z aktualnej jakości decyzji i triggerów."}</p>
        </article>
        <article data-ux-section="watch">
          <span>CO OBSERWOWAĆ</span>
          <strong>${data.decision_monitoring_urgency || "NORMAL"}</strong>
          <p>${Array.isArray(data.decision_watch_for) && data.decision_watch_for.length ? data.decision_watch_for.slice(0, 2).join(" · ") : (data.decision_monitoring_summary || "Brak dodatkowych warunków obserwacji.")}</p>
        </article>
        <article data-ux-section="changed">
          <span>CO SIĘ ZMIENIŁO</span>
          <strong>${data.decision_change_status || "NO_BASELINE"}</strong>
          <p>${data.decision_change_summary || (data.decision_change_status === "NO_BASELINE" ? "Pierwszy zapisany stan jest bazą porównawczą." : "Brak istotnych zmian względem poprzedniej oceny.")}</p>
        </article>
      </div>
      ${renderDailyActionLiveRanking(5, data?.ticker || data?.symbol || "")}
      ${renderDecisionDailyActionSummary(history)}
      ${renderDecisionAttentionCompactSignal(history)}
      <div class="decision-ux-summary__signals" aria-label="Najważniejsze sygnały decyzji">
        <span class="decision-ux-signal" data-signal="confidence" data-level="${data.decision_confidence_level || "VERY_LOW"}">Confidence <strong>${fmt(data.decision_confidence_score)}/100</strong></span>
        <span class="decision-ux-signal" data-signal="evidence" data-level="${data.evidence_quality || "INSUFFICIENT"}">Evidence <strong>${data.evidence_quality || "INSUFFICIENT"}</strong></span>
        <span class="decision-ux-signal" data-signal="fair-value" data-level="${data.decision_confidence_valuation_alignment || "NEUTRAL"}">Fair Value <strong>${data.decision_confidence_valuation_alignment || "NEUTRAL"}</strong></span>
        <span class="decision-ux-signal" data-signal="quality" data-level="${data.final_decision_quality_status || "CAUTION"}">Quality <strong>${data.final_decision_quality_label || data.final_decision_quality_status || "CAUTION"}</strong></span>
        <span class="decision-ux-signal decision-ux-signal--secondary" data-signal="freshness" data-level="${data.decision_freshness_status || "PARTIAL"}">Freshness <strong>${data.decision_freshness_label || "NIEPEŁNA ŚWIEŻOŚĆ"}</strong></span>
        <span class="decision-ux-signal decision-ux-signal--secondary" data-signal="trust" data-level="${data.decision_trust_status || "LIMITED"}">Trust <strong>${data.decision_trust_label || "WYMAGA WERYFIKACJI"}</strong></span>
      </div>
      <div class="decision-freshness" data-decision-freshness="${data.decision_freshness_status || "PARTIAL"}">
        <strong>${data.decision_freshness_label || "NIEPEŁNA ŚWIEŻOŚĆ"}</strong>
        <span>${data.decision_freshness_summary || "Brak pełnej informacji o wieku danych."}</span>
        ${data.decision_freshness_recheck_required ? `<em>Odśwież dane przed podjęciem decyzji.</em>` : ""}
      </div>
      <div class="decision-trust-guard" data-decision-trust="${data.decision_trust_status || "LIMITED"}">
        <div>
          <strong>${data.decision_trust_label || "WYMAGA WERYFIKACJI"}</strong>
          <span>${data.decision_trust_summary || "Zweryfikuj świeżość danych przed oceną decyzji."}</span>
        </div>
        <b>${decisionTrustReadinessLabel(data)}</b>
      </div>
      <div class="decision-refresh-guidance" data-decision-refresh="${data.decision_refresh_status || "VERIFY_REQUIRED"}">
        <div>
          <strong>${data.decision_refresh_label || "ZWERYFIKUJ DANE"}</strong>
          <span>${data.decision_refresh_summary || "Sprawdź, które źródła wymagają odświeżenia."}</span>
        </div>
        ${Array.isArray(data.decision_refresh_actions) && data.decision_refresh_actions.length
          ? `<ul>${data.decision_refresh_actions.map((x) => `<li><div><strong>${x.label || x.code}</strong><span>${x.reason || ""}</span></div><button type="button" class="decision-refresh-action" data-refresh-action="${x.code || ""}" data-refresh-source="${x.source || ""}">${x.label || "Odśwież"}</button></li>`).join("")}</ul>`
          : `<b>DANE GOTOWE</b>`}
        ${data.decision_refresh_recheck_after_updates ? `<em>Po odświeżeniu uruchom ponowną ocenę decyzji.</em>` : ""}
        <p class="decision-refresh-action-status" data-refresh-action-status aria-live="polite"></p>
      </div>
    </section>

    <details class="decision-details__diagnostics">
      <summary>Pełna analiza i diagnostyka decyzji</summary>

    <details class="decision-diagnostic-group" data-diagnostic-group="quality">
      <summary>Ocena i wiarygodność</summary>
      <div class="decision-diagnostic-group__body">
    <section class="decision-details__freshness-detail">
      <h4>Świeżość danych decyzji</h4>
      <p><strong>${data.decision_freshness_label || "NIEPEŁNA ŚWIEŻOŚĆ"}:</strong> ${data.decision_freshness_summary || "Brak pełnej informacji o wieku danych."}</p>
      ${Array.isArray(data.decision_freshness_sources) && data.decision_freshness_sources.length
        ? `<ul>${data.decision_freshness_sources.map((x) => `<li><strong>${x.label || x.kind}:</strong> ${x.status || "UNKNOWN"}${Number.isFinite(Number(x.age_hours)) ? ` · ${Number(x.age_hours).toFixed(1)} h` : ""}${x.timestamp ? ` · ${x.timestamp}` : ""}</li>`).join("")}</ul>`
        : `<p class="muted">Brak znaczników czasu źródeł.</p>`}
    </section>
    <p class="decision-details__reason"><strong>${data.decision_summary || "Ocena wymaga dalszej analizy."}</strong></p>
    <p class="decision-details__reason">${data.decision_reason || data.priority_reason || "Brak dodatkowego uzasadnienia."}</p>
    ${data.risk_summary ? `<p class="decision-details__reason"><strong>Ryzyko:</strong> ${data.risk_summary}</p>` : ""}
    ${data.next_step ? `<p class="decision-details__reason"><strong>Następny krok:</strong> ${data.next_step}</p>` : ""}
    ${data.data_quality_reason ? `<p class="decision-details__reason"><strong>Jakość danych:</strong> ${data.data_quality_reason}</p>` : ""}

    <div class="decision-details__conviction" data-conviction-level="${data.conviction_level || "VERY_LOW"}">
      <div>
        <span>Siła okazji</span>
        <strong>${fmt(data.conviction_score)}/100</strong>
      </div>
      <div>
        <span>Conviction</span>
        <strong>${data.conviction_label || "—"}</strong>
      </div>
      <div>
        <span>Zgodność filarów</span>
        <strong>${pct(data.conviction_agreement_pct)}</strong>
      </div>
    </div>
    ${data.conviction_summary ? `<p class="decision-details__reason"><strong>Siła decyzji:</strong> ${data.conviction_summary}</p>` : ""}
    ${Array.isArray(data.conviction_limiting_factors) && data.conviction_limiting_factors.length
      ? `<p class="decision-details__reason"><strong>Co ogranicza conviction:</strong> ${data.conviction_limiting_factors.join(", ")}.</p>`
      : ""}

    <div class="decision-details__confidence" data-decision-confidence-level="${data.decision_confidence_level || "VERY_LOW"}">
      <div>
        <span>Decision Confidence</span>
        <strong>${fmt(data.decision_confidence_score)}/100</strong>
      </div>
      <div>
        <span>Wiarygodność decyzji</span>
        <strong>${data.decision_confidence_label || "—"}</strong>
      </div>
      <div>
        <span>Evidence</span>
        <strong>${data.evidence_quality || "INSUFFICIENT"}</strong>
      </div>
      <div>
        <span>Fair Value vs decyzja</span>
        <strong>${data.decision_confidence_valuation_alignment || "NEUTRAL"}</strong>
      </div>
    </div>
    ${data.decision_confidence_summary
      ? `<p class="decision-details__reason"><strong>Wiarygodność:</strong> ${data.decision_confidence_summary}</p>`
      : ""}
    ${Array.isArray(data.decision_confidence_limiting_factors) && data.decision_confidence_limiting_factors.length
      ? `<p class="decision-details__reason"><strong>Co ogranicza wiarygodność:</strong> ${data.decision_confidence_limiting_factors.join(", ")}.</p>`
      : ""}

    <div class="decision-details__confidence" data-final-decision-quality="${data.final_decision_quality_status || "CAUTION"}">
      <div>
        <span>Final Decision Quality</span>
        <strong>${data.final_decision_quality_label || "OSTROŻNOŚĆ"}</strong>
      </div>
      <div>
        <span>Sprzeczności</span>
        <strong>${Array.isArray(data.final_decision_contradictions) ? data.final_decision_contradictions.length : 0}</strong>
      </div>
      <div>
        <span>Flagi ryzyka</span>
        <strong>${Array.isArray(data.final_decision_risk_flags) ? data.final_decision_risk_flags.length : 0}</strong>
      </div>
    </div>
    ${data.final_decision_quality_summary
      ? `<p class="decision-details__reason"><strong>Spójność decyzji:</strong> ${data.final_decision_quality_summary}</p>`
      : ""}
    ${Array.isArray(data.final_decision_contradictions) && data.final_decision_contradictions.length
      ? `<p class="decision-details__reason"><strong>Sprzeczności:</strong> ${data.final_decision_contradictions.join("; ")}.</p>`
      : ""}
    ${Array.isArray(data.final_decision_risk_flags) && data.final_decision_risk_flags.length
      ? `<p class="decision-details__reason"><strong>Flagi ryzyka:</strong> ${data.final_decision_risk_flags.join("; ")}.</p>`
      : ""}
    ${data.final_decision_quality_recommendation
      ? `<p class="decision-details__reason"><strong>Kontrola jakości:</strong> ${data.final_decision_quality_recommendation}</p>`
      : ""}
      </div>
    </details>

    <details class="decision-diagnostic-group" data-diagnostic-group="explainability">
      <summary>Uzasadnienie i działanie</summary>
      <div class="decision-diagnostic-group__body">
    <section class="decision-details__explanation" data-decision-explanation-status="${data.decision_explanation_quality_status || "CAUTION"}">
      <h4>${data.decision_explanation_headline || "Dlaczego ta decyzja?"}</h4>
      ${data.decision_explanation_summary ? `<p>${data.decision_explanation_summary}</p>` : ""}
      <div class="decision-details__columns">
        <section>
          <h4>Argumenty ZA</h4>
          ${Array.isArray(data.decision_explanation_pros) && data.decision_explanation_pros.length
            ? `<ul>${data.decision_explanation_pros.map((x) => `<li>${x}</li>`).join("")}</ul>`
            : `<p class="muted">Brak jednoznacznych argumentów wspierających.</p>`}
        </section>
        <section>
          <h4>Ryzyka / przeciw</h4>
          ${Array.isArray(data.decision_explanation_risks) && data.decision_explanation_risks.length
            ? `<ul>${data.decision_explanation_risks.map((x) => `<li>${x}</li>`).join("")}</ul>`
            : `<p class="muted">Brak dodatkowych ryzyk.</p>`}
        </section>
      </div>
      ${data.decision_explanation_fair_value ? `<p><strong>Fair Value:</strong> ${data.decision_explanation_fair_value}</p>` : ""}
      ${data.decision_explanation_confidence ? `<p><strong>Confidence:</strong> ${data.decision_explanation_confidence}</p>` : ""}
    </section>

    <section class="decision-details__explanation" data-decision-actionability-status="${data.decision_actionability_status || "WAIT_FOR_TRIGGER"}">
      <h4>Co teraz zrobić?</h4>
      ${data.decision_actionability_summary ? `<p>${data.decision_actionability_summary}</p>` : ""}
      ${data.decision_next_action ? `<p><strong>Next Action:</strong> ${data.decision_next_action}</p>` : ""}
      <div class="decision-details__columns">
        <section>
          <h4>Na co czekać / co obserwować</h4>
          ${Array.isArray(data.decision_watch_for) && data.decision_watch_for.length
            ? `<ul>${data.decision_watch_for.map((x) => `<li>${x}</li>`).join("")}</ul>`
            : `<p class="muted">Brak dodatkowych warunków obserwacji.</p>`}
        </section>
        <section>
          <h4>Co poprawi decyzję</h4>
          ${Array.isArray(data.decision_upgrade_triggers) && data.decision_upgrade_triggers.length
            ? `<ul>${data.decision_upgrade_triggers.map((x) => `<li>${x}</li>`).join("")}</ul>`
            : `<p class="muted">Brak dodatkowych triggerów poprawy.</p>`}
        </section>
        <section>
          <h4>Co pogorszy decyzję</h4>
          ${Array.isArray(data.decision_downgrade_triggers) && data.decision_downgrade_triggers.length
            ? `<ul>${data.decision_downgrade_triggers.map((x) => `<li>${x}</li>`).join("")}</ul>`
            : `<p class="muted">Brak dodatkowych triggerów pogorszenia.</p>`}
        </section>
      </div>
    </section>
      </div>
    </details>

    <details class="decision-diagnostic-group" data-diagnostic-group="monitoring">
      <summary>Monitoring i historia</summary>
      <div class="decision-diagnostic-group__body">
    <section class="decision-details__explanation" data-decision-monitoring-status="${data.decision_monitoring_status || "MONITOR"}">
      <h4>Monitoring decyzji / Change Triggers</h4>
      ${data.decision_monitoring_summary ? `<p>${data.decision_monitoring_summary}</p>` : ""}
      <p><strong>Priorytet ponownej oceny:</strong> ${data.decision_monitoring_urgency || "NORMAL"}</p>
      ${Array.isArray(data.decision_change_triggers) && data.decision_change_triggers.length
        ? `<ul>${data.decision_change_triggers.map((x) => `<li><strong>${x.severity || "MEDIUM"} · ${x.kind || "CHANGE"}:</strong> ${x.label || ""}</li>`).join("")}</ul>`
        : `<p class="muted">Brak dodatkowych triggerów zmiany.</p>`}
      ${data.decision_recheck_required ? `<p><strong>Wymagana ponowna ocena przed działaniem.</strong></p>` : ""}
    </section>

    <section class="decision-details__explanation" data-decision-change-status="${data.decision_change_status || "NO_BASELINE"}">
      <h4>Decision Snapshot / zmiany</h4>
      ${data.decision_change_summary ? `<p>${data.decision_change_summary}</p>` : ""}
      ${data.decision_snapshot_fingerprint ? `<p><strong>Snapshot:</strong> ${data.decision_snapshot_fingerprint}</p>` : ""}
      <p><strong>Historia:</strong> ${Number(data.decision_snapshot_history_count || 0)} zapisanych stanów${data.decision_snapshot_baseline_at ? ` · poprzednia baza: ${data.decision_snapshot_baseline_at}` : ""}</p>
      ${Array.isArray(data.decision_changes) && data.decision_changes.length
        ? `<ul>${data.decision_changes.map((x) => `<li><strong>${x.label || x.field}:</strong> ${x.before ?? "—"} → ${x.after ?? "—"}</li>`).join("")}</ul>`
        : `<p class="muted">${data.decision_change_status === "NO_BASELINE" ? "Pierwszy snapshot zapisany jako baza porównawcza." : "Brak zmian względem poprzedniego zapisanego snapshotu."}</p>`}
    </section>

    <section class="decision-details__explanation decision-details__timeline" data-unified-decision-history>
      <div class="decision-history-timeline__heading">
        <div>
          <h4>Historia decyzji i rechecków</h4>
          <p class="muted decision-history-timeline__hint">Chronologiczny zapis zmian decyzji oraz ręcznych odświeżeń danych — najnowsze zdarzenia są na górze.</p>
        </div>
        <div class="decision-history-filters" role="group" aria-label="Filtry historii decyzji">
          <button type="button" class="decision-history-filter is-active" data-history-filter="ALL">Wszystko</button>
          <button type="button" class="decision-history-filter" data-history-filter="SNAPSHOT">Snapshoty</button>
          <button type="button" class="decision-history-filter" data-history-filter="RECHECK">Rechecki</button>
          <button type="button" class="decision-history-filter" data-history-filter="SIGNIFICANT">Istotne zmiany</button>
        </div>
      </div>
      ${renderDecisionTimelineTrendSummary(history)}
      ${renderUnifiedDecisionTimeline(history)}
      <p class="muted decision-history-filter-empty" data-history-filter-empty hidden>Brak wpisów dla wybranego filtra.</p>
    </section>
      </div>
    </details>

    <details class="decision-diagnostic-group" data-diagnostic-group="fundamentals">
      <summary>Dane bazowe i filary</summary>
      <div class="decision-diagnostic-group__body">

    ${data.fair_value != null || data.current_price != null ? `
      <div class="decision-details__valuation" data-valuation-signal="${data.valuation_signal || "UNKNOWN"}">
        <div><span>Kurs</span><strong>${fmt(data.current_price)}</strong></div>
        <div><span>Fair Value</span><strong>${fmt(data.fair_value)}</strong></div>
        <div><span>Potencjał</span><strong>${data.valuation_potential_pct == null ? "—" : `${Number(data.valuation_potential_pct).toFixed(1)}%`}</strong></div>
        <div><span>Ocena wyceny</span><strong>${data.valuation_label || "BRAK WYCENY"}</strong></div>
        <div><span>Confidence FV</span><strong>${pct(data.valuation_confidence_pct)}</strong></div>
      </div>
      <p class="decision-details__reason"><strong>Wycena:</strong> ${data.valuation_summary || "Brak podsumowania wyceny."}</p>
    ` : ""}

    ${
      data?.historical_context?.status === "OK" ? `
      <section class="decision-details__historical-context" data-historical-context data-informational-only="true">
        <div class="decision-details__historical-context-head">
          <div>
            <span>Kontekst historyczny · ${Number(data.historical_context.horizon_months || 12)} mies.</span>
            <strong>${data.historical_context.headline || "Historyczny profil instrumentu"}</strong>
          </div>
          <span class="decision-details__historical-context-badge">INFORMACYJNIE</span>
        </div>
        ${
          data?.historical_context?.decision_alignment?.status === "OK" ? `
          <div class="decision-details__historical-alignment"
               data-historical-alignment="${data.historical_context.decision_alignment.alignment || "NEUTRAL"}">
            <div>
              <span>Zgodność z historią</span>
              <strong>${data.historical_context.decision_alignment.label || "NEUTRALNA"}</strong>
            </div>
            <p>${data.historical_context.decision_alignment.summary || ""}</p>
            ${
              Array.isArray(data.historical_context.decision_alignment.reasons)
              && data.historical_context.decision_alignment.reasons.length
                ? `<ul>${data.historical_context.decision_alignment.reasons.map((reason) => `<li>${reason}</li>`).join("")}</ul>`
                : ""
            }
          </div>
          ` : ""
        }
        <div class="decision-details__historical-context-grid">
          <div><span>Potencjał historyczny</span><strong>${data.historical_context.potential_label || "—"}</strong></div>
          <div><span>Ryzyko historyczne</span><strong>${data.historical_context.risk_label || "—"}</strong></div>
          <div><span>Powtarzalność</span><strong>${data.historical_context.repeatability_label || "—"}</strong></div>
          <div><span>Mediana</span><strong>${data.historical_context.median_pct == null ? "—" : `${Number(data.historical_context.median_pct).toFixed(1)}%`}</strong></div>
          <div><span>Słaby scenariusz P10</span><strong>${data.historical_context.p10_pct == null ? "—" : `${Number(data.historical_context.p10_pct).toFixed(1)}%`}</strong></div>
          <div><span>Najgorsze obsunięcie</span><strong>${data.historical_context.worst_drawdown_pct == null ? "—" : `${Number(data.historical_context.worst_drawdown_pct).toFixed(1)}%`}</strong></div>
        </div>
        <p>${data.historical_context.summary || ""}</p>
        <small>${data.historical_context.notice || "Kontekst historyczny nie wpływa na aktualną decyzję ani Decision Confidence."}</small>
      </section>
      ` : data?.historical_context?.status === "INSUFFICIENT_HISTORY" ? `
      <section class="decision-details__historical-context" data-historical-context data-informational-only="true">
        <div class="decision-details__historical-context-head">
          <div><span>Kontekst historyczny</span><strong>Niewystarczająca historia</strong></div>
          <span class="decision-details__historical-context-badge">INFORMACYJNIE</span>
        </div>
        <p>${data.historical_context.reason || "Brak wystarczającej historii do stabilnej interpretacji."}</p>
        <small>${data.historical_context.notice || ""}</small>
      </section>
      ` : ""
    }

    <div class="decision-details__components">
      ${components.map((item) => `
        <article>
          <span>${COMPONENT_LABELS[item.name] || item.name}</span>
          <strong>${fmt(item.score)}</strong>
          <small>${item.available ? "dostępny" : "brak danych"}</small>
        </article>
      `).join("")}
    </div>

    <div class="decision-details__columns">
      <section>
        <h4>Mocne strony</h4>
        ${strengths.length
          ? `<ul>${strengths.map((x) => `<li>${x}</li>`).join("")}</ul>`
          : `<p class="muted">Brak wyraźnych mocnych filarów.</p>`}
      </section>
      <section>
        <h4>Słabe strony</h4>
        ${weaknesses.length
          ? `<ul>${weaknesses.map((x) => `<li>${x}</li>`).join("")}</ul>`
          : `<p class="muted">Brak istotnych słabych filarów.</p>`}
      </section>
      <section>
        <h4>Co sprawdzić dalej</h4>
        ${followUp.length
          ? `<ul>${followUp.map((x) => `<li>${x}</li>`).join("")}</ul>`
          : `<p class="muted">Brak dodatkowych zaleceń diagnostycznych.</p>`}
      </section>
    </div>

    <p class="decision-details__safety">
      Automatyczny handel: <strong>${data.automatic_trading ? "ON" : "OFF"}</strong>
    </p>
      </div>
    </details>
    </details>
  `;

  const historyFilters = root.querySelectorAll("[data-history-filter]");
  const historyEntries = root.querySelectorAll("[data-history-kind]");
  const historyEmpty = root.querySelector("[data-history-filter-empty]");
  historyFilters.forEach((button) => {
    button.addEventListener("click", () => {
      const filter = String(button.dataset.historyFilter || "ALL").toUpperCase();
      let visible = 0;
      historyFilters.forEach((candidate) => candidate.classList.toggle("is-active", candidate === button));
      historyEntries.forEach((entry) => {
        const kind = String(entry.dataset.historyKind || "").toUpperCase();
        const significant = entry.dataset.historySignificant === "true";
        const show = filter === "ALL" || kind === filter || (filter === "SIGNIFICANT" && significant);
        entry.hidden = !show;
        if (show) visible += 1;
      });
      if (historyEmpty) historyEmpty.hidden = visible !== 0;
    });
  });
}

export function renderCompositeDecisionDetailsError(root, message) {
  if (!root) return;
  root.innerHTML = `<div class="decision-details__empty">${message || "Nie udało się pobrać szczegółów decyzji."}</div>`;
}
