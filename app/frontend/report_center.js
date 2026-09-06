const esc = (value) => String(value ?? "")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;")
  .replaceAll(">", "&gt;")
  .replaceAll('"', "&quot;")
  .replaceAll("'", "&#39;");

const fmtDate = (value) => {
  const text = String(value || "").slice(0, 10);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return "—";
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

class ReportCenterView {
  constructor(root = document) {
    this.root = root;
    this.loaded = false;
    this.loading = false;
    this.items = [];
    this.filter = "upcoming";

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
      }))
      .filter(
        (item) =>
          item.ticker &&
          item.event_date,
      )
      .sort(
        (a, b) =>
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

    if (this.filter === "past") {
      return this.items
        .filter(
          (item) =>
            item.event_date < today,
        )
        .reverse();
    }

    if (this.filter === "all") {
      return [...this.items];
    }

    return this.items.filter(
      (item) =>
        item.event_date >= today,
    );
  }

  renderSummary() {
    const today = new Date()
      .toISOString()
      .slice(0, 10);

    const future = this.items.filter(
      (item) =>
        item.event_date >= today,
    );

    const next = future[0];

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

  renderTable() {
    const body = this.el(
      "report-center-body",
    );

    if (!body) return;

    const rows = this.filteredItems();

    if (!rows.length) {
      body.innerHTML =
        '<tr><td colspan="7" class="empty-state">Brak raportów dla wybranego filtra.</td></tr>';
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

        return `
          <tr>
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
            <td>${esc(
              item.notes || "—",
            )}</td>
          </tr>
        `;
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
      });

    this.renderSummary();
    this.renderTable();
  }
}

export {
  ReportCenterView,
};
