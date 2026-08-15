function automationRecoveryHint(latest) {
  if (!latest) return "—";
  const status = String(latest.status || "").toUpperCase();
  const failed = Number(latest.failed_count || 0);
  if (status === "FAILED") return "Sprawdź komunikat błędu i ponów odświeżenie po usunięciu przyczyny.";
  if (status === "PARTIAL" || failed > 0) return "Część instrumentów nie została odświeżona — kolejny slot spróbuje ponownie.";
  return "Nie wymaga działania.";
}

function formatScheduleTimestamp(value) {
  if (!value) return "—";
  const match = String(value).match(
    /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::\d{2})?([+-]\d{2}:\d{2})$/
  );
  if (!match) return value;
  const [, year, month, day, hour, minute, offset] = match;
  const zone = offset === "+02:00" ? "CEST" : offset === "+01:00" ? "CET" : `UTC${offset}`;
  return `${day}.${month}.${year} ${hour}:${minute} ${zone}`;
}

export class AutomationView {
  constructor(documentRef, { getStatus, runFullUpdate, onUpdated }) {
    this.document = documentRef;
    this.getStatusRequest = getStatus;
    this.runFullUpdateRequest = runFullUpdate;
    this.onUpdated = onUpdated;
    this.busy = false;
    this.bind();
  }

  el(id) { return this.document.querySelector(`#${id}`); }

  bind() {
    this.el("automation-refresh-status")?.addEventListener("click", () => this.loadStatus());
    this.el("automation-run-full-update")?.addEventListener("click", () => this.run());
  }

  setMessage(text, kind = "neutral") {
    const el = this.el("automation-message");
    if (!el) return;
    el.textContent = text;
    el.className = `automation-message automation-message-${kind}`;
  }

  setBusy(value) {
    this.busy = Boolean(value);
    const button = this.el("automation-run-full-update");
    const refresh = this.el("automation-refresh-status");
    const progress = this.el("automation-progress");
    if (button) {
      button.disabled = this.busy;
      button.textContent = this.busy ? "Aktualizowanie…" : "Aktualizuj wszystko";
    }
    if (refresh) refresh.disabled = this.busy;
    if (progress) progress.hidden = !this.busy;
  }

  renderStatus(data) {
    const target = this.el("automation-status");
    if (!target) return;
    const latest = data?.latest_run;
    const running = Boolean(data?.running);
    const stale = Number(data?.stale_run_count || 0);
    const policy = data?.web_policy || {};
    const scheduledQuotes = data?.scheduled_quotes?.latest || null;
    const operational = data?.operational_schedule || {};
    const scheduledQuotesLabel = scheduledQuotes
      ? `${scheduledQuotes.scope} · ${scheduledQuotes.status} · ${scheduledQuotes.finished_at || scheduledQuotes.started_at || "—"} · ${Number(scheduledQuotes.updated || 0)}/${Number(scheduledQuotes.targets || 0)}`
      : "Brak zarejestrowanego przebiegu";
    const scheduledFailureCount = Number(scheduledQuotes?.failed_count || 0);
    const scheduledError = String(scheduledQuotes?.error || "").trim();
    const recoveryHint = automationRecoveryHint(scheduledQuotes);
    const tasks = Array.isArray(data?.tasks) ? data.tasks : [];
    target.innerHTML = `
      <div><span>Stan</span><strong>${running ? "TRWA AKTUALIZACJA" : "GOTOWY"}</strong></div>
      <div><span>Ostatni run</span><strong>${latest ? `#${latest.id} · ${latest.status}` : "—"}</strong></div>
      <div><span>Pełna aktualizacja</span><strong>${policy.startup_update === "SCHEDULED_03_00" ? "Codziennie o 03:00" : "Ręcznie"}</strong></div>
      <div><span>Notowania automatyczne</span><strong>${policy.quotes_schedule || "GPW/USA · co 15 min w dni robocze"}</strong></div>
      <div><span>Ostatni auto-refresh</span><strong>${scheduledQuotesLabel}</strong></div>
      ${scheduledQuotes && (scheduledFailureCount > 0 || scheduledError) ? `<div><span>Problemy auto-refresh</span><strong>${scheduledFailureCount ? `${scheduledFailureCount} nieudanych` : "Błąd"}${scheduledError ? ` · ${scheduledError}` : ""}</strong></div>` : ""}
      ${scheduledQuotes ? `<div><span>Odzyskanie</span><strong>${recoveryHint}</strong></div>` : ""}
      <div><span>Scheduler</span><strong>${operational.scheduler_active ? "AKTYWNY" : "NIEAKTYWNY"}</strong></div>
      <div><span>Następny FULL</span><strong>${formatScheduleTimestamp(operational.next_full_update)}</strong></div>
      <div><span>Następne GPW</span><strong>${formatScheduleTimestamp(operational.next_gpw_quotes)}</strong></div>
      <div><span>Następne USA</span><strong>${formatScheduleTimestamp(operational.next_usa_quotes)}</strong></div>
      <div><span>XTB</span><strong>${policy.xtb_import === "MANUAL_WEB" ? "Ręczny import WWW (poza full-update)" : "—"}</strong></div>
      <div><span>Historyczne RUNNING</span><strong>${stale ? `${stale} · nie oznacza aktywnego zadania` : "0"}</strong></div>
      <p class="automation-task-list">${tasks.join(" → ")}</p>
    `;
  }

  async loadStatus() {
    try {
      const data = await this.getStatusRequest();
      this.renderStatus(data);
      return data;
    } catch (error) {
      this.setMessage(error.message || "Nie udało się pobrać statusu automatyzacji.", "error");
      return null;
    }
  }

  async run() {
    if (this.busy) return;
    this.setBusy(true);
    this.setMessage(
      "Pełna aktualizacja trwa. XTB nie jest częścią tego przebiegu — raport XLSX importujesz osobno w widoku Import XTB.",
      "pending",
    );
    try {
      const result = await this.runFullUpdateRequest();
      const failures = Array.isArray(result?.failures) ? result.failures : [];
      this.setMessage(
        failures.length
          ? `Aktualizacja zakończona z błędami (${failures.length}).`
          : `Pełna aktualizacja zakończona poprawnie (run #${result.run_id}).`,
        failures.length ? "warning" : "success",
      );
      await this.loadStatus();
      await this.onUpdated?.(result);
    } catch (error) {
      this.setMessage(error.message || "Pełna aktualizacja nie powiodła się.", "error");
    } finally {
      this.setBusy(false);
    }
  }
}
