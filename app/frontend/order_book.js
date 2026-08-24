import {
  addOrderBookTicker,
  deleteOrderBookTicker,
  getOrderBookList,
  getOrderBookSnapshot,
  refreshOrderBooks,
} from "./api.js";

const money = (value, digits = 4) => {
  const n = Number(value);
  return Number.isFinite(n)
    ? n.toLocaleString("pl-PL", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })
    : "—";
};

const integer = (value) => {
  const n = Number(value);
  return Number.isFinite(n) ? Math.trunc(n).toLocaleString("pl-PL") : "—";
};

const escapeHtml = (value) => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#039;");

export class OrderBookView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.panel = documentRef.querySelector("#portfolio-order-book-panel");
    this.container = documentRef.querySelector("#order-book-items");
    this.message = documentRef.querySelector("#order-book-message");
    this.input = documentRef.querySelector("#order-book-ticker");
    this.addButton = documentRef.querySelector("#order-book-add");
    this.refreshButton = documentRef.querySelector("#order-book-refresh-all");

    this.loaded = false;
    this.snapshots = new Map();

    this.bind();
  }

  bind() {
    this.document.querySelectorAll("[data-portfolio-subview]").forEach((button) => {
      button.addEventListener("click", async () => {
        const isOrderBook = button.dataset.portfolioSubview === "order-book";
        const portfolio = this.document.querySelector("#portfolio-view");

        portfolio?.classList.toggle("order-book-mode", isOrderBook);

        if (this.panel) {
          this.panel.hidden = !isOrderBook;
        }

        if (isOrderBook && !this.loaded) {
          await this.load(true);
        }
      });
    });

    this.addButton?.addEventListener("click", () => this.add());

    this.input?.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        this.add();
      }
    });

    this.refreshButton?.addEventListener("click", () => this.refreshAll());

    this.container?.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-order-book-action]");
      if (!button) {
        return;
      }

      const ticker = button.dataset.ticker;

      if (button.dataset.orderBookAction === "refresh") {
        this.refreshOne(ticker);
      }

      if (button.dataset.orderBookAction === "delete") {
        this.remove(ticker);
      }
    });
  }

  showMessage(text, kind = "") {
    if (!this.message) {
      return;
    }

    this.message.textContent = text || "";
    this.message.hidden = !text;
    this.message.className = `operation-message ${kind}`.trim();
  }

  cardSelector(ticker) {
    return `[data-order-book-card="${CSS.escape(ticker)}"]`;
  }

  getCard(ticker) {
    return this.document.querySelector(this.cardSelector(ticker));
  }

  trackedTickersFromDom() {
    return new Set(
      [...(this.container?.querySelectorAll("[data-order-book-card]") || [])]
        .map((node) => node.dataset.orderBookCard)
        .filter(Boolean)
    );
  }

  async load(refresh = false) {
    try {
      this.showMessage("Ładowanie listy arkuszy…");

      const data = await getOrderBookList();
      const items = data?.items || [];

      this.loaded = true;
      this.reconcileTracked(items);

      this.showMessage("");

      if (refresh && items.length) {
        await this.refreshAll();
      }
    } catch (error) {
      this.showMessage(
        error?.message || "Nie udało się pobrać listy arkuszy.",
        "negative"
      );
    }
  }

  reconcileTracked(items) {
    if (!this.container) {
      return;
    }

    const wanted = new Set(items.map((item) => String(item.ticker).toUpperCase()));
    const existing = this.trackedTickersFromDom();

    // Usuń wyłącznie karty, których nie ma już na prywatnej liście.
    for (const ticker of existing) {
      if (!wanted.has(ticker)) {
        this.getCard(ticker)?.remove();
        this.snapshots.delete(ticker);
      }
    }

    // Dodaj tylko nowe karty. Istniejące zachowują aktualny snapshot i stan UI.
    for (const item of items) {
      const ticker = String(item.ticker).toUpperCase();

      if (!existing.has(ticker) && !this.getCard(ticker)) {
        this.container.insertAdjacentHTML("beforeend", this.cardShell(ticker));
      }
    }

    if (!items.length) {
      this.container.innerHTML = `
        <div class="card order-book-empty">
          <p class="empty-state">
            Dodaj pierwszy ticker GPW, np. OPM. Arkusz zostanie pobrany dopiero na tej podstronie.
          </p>
        </div>
      `;
      return;
    }

    this.container.querySelector(".order-book-empty")?.remove();
  }

  cardShell(ticker) {
    const safe = escapeHtml(ticker);

    return `
      <article class="card order-book-card" data-order-book-card="${safe}">
        <div class="order-book-card-head">
          <div>
            <p class="section-label">GPW</p>
            <h3>${safe}</h3>
            <p class="muted order-book-meta">Oczekiwanie na pobranie…</p>
          </div>

          <div class="heading-actions">
            <button
              class="button button-secondary"
              type="button"
              data-order-book-action="refresh"
              data-ticker="${safe}"
            >Odśwież</button>

            <button
              class="button button-secondary"
              type="button"
              data-order-book-action="delete"
              data-ticker="${safe}"
            >Usuń</button>
          </div>
        </div>

        <div class="order-book-content">
          <p class="empty-state">Oczekiwanie na pobranie…</p>
        </div>
      </article>
    `;
  }

  async add() {
    const ticker = String(this.input?.value || "").trim().toUpperCase();

    if (!ticker) {
      return;
    }

    try {
      if (this.addButton) {
        this.addButton.disabled = true;
      }

      this.showMessage(`Dodawanie ${ticker}…`);

      await addOrderBookTicker(ticker);

      if (this.input) {
        this.input.value = "";
      }

      // Synchronizujemy tylko listę kart; nie nadpisujemy istniejących snapshotów.
      await this.load(false);

      // Pobieramy wyłącznie nowo dodaną spółkę.
      await this.refreshOne(ticker);

      this.showMessage("");
    } catch (error) {
      this.showMessage(
        error?.message || "Nie udało się dodać tickera.",
        "negative"
      );
    } finally {
      if (this.addButton) {
        this.addButton.disabled = false;
      }
    }
  }

  async remove(ticker) {
    try {
      await deleteOrderBookTicker(ticker);

      this.getCard(ticker)?.remove();
      this.snapshots.delete(ticker);

      const remaining = this.trackedTickersFromDom();
      if (!remaining.size) {
        await this.load(false);
      }
    } catch (error) {
      this.showMessage(
        error?.message || "Nie udało się usunąć tickera.",
        "negative"
      );
    }
  }

  setRefreshing(ticker, refreshing) {
    const card = this.getCard(ticker);
    const button = card?.querySelector('[data-order-book-action="refresh"]');

    card?.classList.toggle("is-loading", refreshing);

    if (button) {
      button.disabled = refreshing;
      button.textContent = refreshing ? "Odświeżanie…" : "Odśwież";
    }

    if (refreshing && this.snapshots.has(ticker)) {
      const meta = card?.querySelector(".order-book-meta");
      if (meta) {
        meta.textContent = "Odświeżanie… poprzedni arkusz pozostaje widoczny.";
      }
    }
  }

  async refreshAll() {
    if (!this.refreshButton) {
      return;
    }

    const tickers = [...this.trackedTickersFromDom()];

    try {
      this.refreshButton.disabled = true;
      this.refreshButton.textContent = "Odświeżanie…";

      for (const ticker of tickers) {
        this.setRefreshing(ticker, true);
      }

      this.showMessage("Pobieranie opóźnionych arkuszy…");

      const response = await refreshOrderBooks();

      for (const item of response?.items || []) {
        if (item.ok) {
          this.renderSnapshot(item.ticker, item.snapshot);
        } else {
          this.renderError(item.ticker, item.error);
        }
      }

      this.showMessage("");
    } catch (error) {
      this.showMessage(
        error?.message || "Nie udało się odświeżyć arkuszy.",
        "negative"
      );
    } finally {
      for (const ticker of tickers) {
        this.setRefreshing(ticker, false);
      }

      this.refreshButton.disabled = false;
      this.refreshButton.textContent = "Odśwież wszystkie";
    }
  }

  async refreshOne(ticker) {
    if (!ticker) {
      return;
    }

    this.setRefreshing(ticker, true);

    try {
      const snapshot = await getOrderBookSnapshot(ticker);
      this.renderSnapshot(ticker, snapshot);
    } catch (error) {
      this.renderError(
        ticker,
        error?.message || "Błąd pobierania."
      );
    } finally {
      this.setRefreshing(ticker, false);
    }
  }

  renderError(ticker, text) {
    const card = this.getCard(ticker);
    if (!card) {
      return;
    }

    const content = card.querySelector(".order-book-content");
    const meta = card.querySelector(".order-book-meta");

    // Jeśli mamy wcześniejszy poprawny snapshot, nie niszczymy go po błędzie odświeżania.
    if (this.snapshots.has(ticker)) {
      if (meta) {
        meta.textContent = `Błąd odświeżania: ${text} · poprzedni arkusz zachowany`;
      }
      return;
    }

    if (meta) {
      meta.textContent = "Źródło chwilowo niedostępne";
    }

    if (content) {
      content.innerHTML = `<p class="alert">${escapeHtml(text)}</p>`;
    }
  }

  renderSnapshot(ticker, data) {
    const card = this.getCard(ticker);

    if (!card) {
      return;
    }

    this.snapshots.set(ticker, data);

    const content = card.querySelector(".order-book-content");
    const meta = card.querySelector(".order-book-meta");

    const spreadPct = Number(data?.spread_pct);
    const spread = Number(data?.spread);

    if (meta) {
      meta.textContent =
        `Pobrano: ${data?.fetched_at || "—"} · ` +
        `bez zmiany od: ${data?.unchanged_since || "—"}`;
    }

    const levels = Math.max(
      data?.bids?.length || 0,
      data?.asks?.length || 0
    );

    const rows = [];

    for (let i = 0; i < levels; i += 1) {
      const bid = data.bids?.[i] || {};
      const ask = data.asks?.[i] || {};

      rows.push(`
        <tr>
          <td class="numeric">${integer(bid.orders)}</td>
          <td class="numeric">${integer(bid.volume)}</td>
          <td class="numeric order-book-bid">${money(bid.price)}</td>
          <td class="numeric order-book-ask">${money(ask.price)}</td>
          <td class="numeric">${integer(ask.volume)}</td>
          <td class="numeric">${integer(ask.orders)}</td>
        </tr>
      `);
    }

    content.innerHTML = `
      <div class="order-book-kpis">
        <div>
          <span>Best Bid</span>
          <strong>${money(data.best_bid)}</strong>
        </div>

        <div>
          <span>Best Ask</span>
          <strong>${money(data.best_ask)}</strong>
        </div>

        <div>
          <span>Spread</span>
          <strong>${Number.isFinite(spread) ? money(spread) : "—"}</strong>
        </div>

        <div>
          <span>Spread %</span>
          <strong>${
            Number.isFinite(spreadPct)
              ? `${spreadPct.toLocaleString("pl-PL", { maximumFractionDigits: 3 })}%`
              : "—"
          }</strong>
        </div>
      </div>

      <div class="table-wrap">
        <table class="portfolio-table order-book-table">
          <thead>
            <tr>
              <th class="numeric">Zlec.</th>
              <th class="numeric">Wol. kupna</th>
              <th class="numeric">BID</th>
              <th class="numeric">ASK</th>
              <th class="numeric">Wol. sprzedaży</th>
              <th class="numeric">Zlec.</th>
            </tr>
          </thead>
          <tbody>${rows.join("")}</tbody>
        </table>
      </div>

      <p class="muted order-book-source">
        ${escapeHtml(data.source || "GraGieldowa.pl / Notoria S.A.")}
        ·
        ${escapeHtml(data.delay_notice || "Dane opóźnione.")}
      </p>
    `;
  }
}

function initOrderBookView() {
  if (!document.querySelector("#portfolio-order-book-panel")) {
    return;
  }

  window.inwestorOrderBookView = new OrderBookView(document);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initOrderBookView);
} else {
  initOrderBookView();
}
