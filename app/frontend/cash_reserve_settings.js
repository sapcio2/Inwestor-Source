export class CashReserveSettingsView {
  constructor(documentRef, api) {
    this.document = documentRef;
    this.api = api;
    this.bind();
  }

  el(id) {
    return this.document.querySelector(`#${id}`);
  }

  bind() {
    this.el("cash-reserve-form")?.addEventListener("submit", (event) => {
      event.preventDefault();
      this.save();
    });
  }

  setMessage(text, error = false) {
    const node = this.el("cash-reserve-message");
    if (!node) return;
    node.textContent = text || "";
    node.hidden = !text;
    node.className = error
      ? "operation-message operation-message-error"
      : "operation-message operation-message-success";
  }

  render(data) {
    const value = Number(data?.min_cash_reserve_pct ?? 10);
    const input = this.el("cash-reserve-pct");
    if (input) input.value = String(value);
    const current = this.el("cash-reserve-current");
    if (current) current.textContent = `${value.toLocaleString("pl-PL")} %`;
    const deployable = this.el("cash-deployable-current");
    if (deployable) {
      deployable.textContent = `${Number(data?.deployable_pct ?? 100 - value).toLocaleString("pl-PL")} %`;
    }
  }

  async load() {
    try {
      this.render(await this.api.getCashReserveSetting());
    } catch (error) {
      this.setMessage(error?.message || "Nie udało się pobrać ustawienia zapasu gotówki.", true);
    }
  }

  async save() {
    const input = this.el("cash-reserve-pct");
    const value = Number(input?.value);
    if (!Number.isFinite(value) || value < 0 || value > 90) {
      this.setMessage("Podaj wartość od 0 do 90%.", true);
      return;
    }

    const button = this.el("cash-reserve-form")?.querySelector('button[type="submit"]');
    if (button) button.disabled = true;
    try {
      const result = await this.api.saveCashReserveSetting(value);
      this.render(result);
      this.setMessage(`Zapas gotówki ustawiony na ${result.min_cash_reserve_pct}%.`);
    } catch (error) {
      this.setMessage(error?.message || "Nie udało się zapisać ustawienia.", true);
    } finally {
      if (button) button.disabled = false;
    }
  }
}
