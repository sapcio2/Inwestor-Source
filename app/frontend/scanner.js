const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (ch) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const num = (value, digits = 2) => Number(value || 0).toLocaleString("pl-PL", { maximumFractionDigits: digits });

class ScannerView {
  constructor(documentRef, api) {
    this.document = documentRef;
    this.api = api;
    this.profiles = [];
    this.items = [];
    this.bind();
  }
  el(id) { return this.document.querySelector(`#${id}`); }
  bind() {
    this.el("scanner-run")?.addEventListener("click", () => this.run());
    this.el("scanner-search")?.addEventListener("input", () => this.render());
    this.el("scanner-market-filter")?.addEventListener("change", () => this.render());
    this.el("scanner-score-filter")?.addEventListener("input", () => { this.el("scanner-score-value").textContent = this.el("scanner-score-filter").value; this.render(); });
  }
  async load() {
    try {
      const [profiles, results] = await Promise.all([this.api.getProfiles(), this.api.getResults()]);
      this.profiles = profiles.profiles || [];
      const select = this.el("scanner-profile");
      if (select) select.innerHTML = this.profiles.map((p) => `<option value="${esc(p.name)}">${esc(p.name)} (${p.instrument_count})</option>`).join("");
      const period = this.el("scanner-period");
      if (period) period.innerHTML = (profiles.periods || ["1y"]).map((p) => `<option value="${p}" ${p === "1y" ? "selected" : ""}>${p}</option>`).join("");
      this.items = results.items || [];
      this.el("scanner-last-run").textContent = results.latest_scan_time || "Brak zapisanego skanu";
      this.render();
    } catch (error) { this.message(error.message, true); }
  }
  async run() {
    const button = this.el("scanner-run");
    button.disabled = true; button.textContent = "Skanowanie…"; this.message("Pobieranie danych i obliczanie rankingu…");
    try {
      const result = await this.api.run({ profile: this.el("scanner-profile").value, period: this.el("scanner-period").value });
      this.items = result.items || [];
      this.el("scanner-last-run").textContent = result.scan_time;
      this.el("scanner-run-summary").innerHTML = `<strong>${result.success}/${result.total}</strong> instrumentów · błędy: ${result.failed_count} · ${num(result.duration_ms / 1000, 1)} s`;
      this.message("Skanowanie zakończone.");
      this.document.dispatchEvent(new CustomEvent("inwestor:scanner-finished", { detail: result }));
      this.render();
    } catch (error) { this.message(error.message, true); }
    finally { button.disabled = false; button.textContent = "Uruchom skaner"; }
  }
  message(text, error = false) { const box = this.el("scanner-message"); if (box) { box.textContent = text; box.className = `scanner-message ${error ? "negative" : "muted"}`; } }
  render() {
    const search = (this.el("scanner-search")?.value || "").toLowerCase();
    const market = this.el("scanner-market-filter")?.value || "";
    const minScore = Number(this.el("scanner-score-filter")?.value || 0);
    const visible = this.items.filter((item) => (!search || `${item.ticker} ${item.name} ${item.scan_signal}`.toLowerCase().includes(search)) && (!market || item.market === market) && Number(item.score) >= minScore);
    const markets = [...new Set(this.items.map((item) => item.market).filter(Boolean))].sort();
    const marketSelect = this.el("scanner-market-filter");
    if (marketSelect && marketSelect.options.length <= 1) marketSelect.innerHTML = '<option value="">Wszystkie</option>' + markets.map((m) => `<option>${esc(m)}</option>`).join("");
    const body = this.el("scanner-results-body");
    if (!body) return;
    body.innerHTML = visible.length ? visible.map((item, index) => `<tr><td class="numeric">${index + 1}</td><td><strong>${esc(item.ticker)}</strong><small>${esc(item.name)}</small></td><td>${esc(item.market)}</td><td class="numeric"><strong>${num(item.score,0)}</strong></td><td><span class="scanner-signal">${esc(item.scan_signal)}</span></td><td>${esc(item.trend)}</td><td class="numeric">${num(item.price)}</td><td class="numeric">${num(item.rsi,1)}</td><td class="numeric">${num(item.support)}</td><td class="numeric">${num(item.resistance)}</td><td class="numeric">${num(item.volume_ratio,2)}×</td></tr>`).join("") : '<tr><td colspan="11" class="empty-state">Brak wyników dla wybranych filtrów.</td></tr>';
    this.el("scanner-count").textContent = `${visible.length} / ${this.items.length}`;
  }
}
export { ScannerView };
