import { getWebDashboardSummary } from "./api.js";
import { RealtimeClient } from "./websocket.js";

const REFRESHABLE_EVENTS = new Set([
  "task.queued",
  "task.started",
  "task.finished",
  "orders.created",
  "orders.updated",
  "orders.executed",
  "orders.cancelled",
  "orders.deleted",
]);

const state = {
  version: "RC0.9.0c",
  loading: false,
  data: null,
  error: null,
  realtimeConnected: false,
  recentEvents: [],
  refreshTimer: null,
};

const el = (id) => document.querySelector(`#${id}`);
const status = el("connection-status");

function money(value) {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency",
    currency: "PLN",
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

function setStatus(text, kind) {
  if (!status) return;
  status.textContent = text;
  status.className = `status-pill status-${kind}`;
}

function renderEvents() {
  const container = el("recent-events");
  if (!container) return;

  if (state.recentEvents.length === 0) {
    container.innerHTML = '<p class="muted">Brak zdarzeń w tej sesji.</p>';
    return;
  }

  container.innerHTML = state.recentEvents
    .map((event) => {
      const name = event.payload?.event || event.type || "event";
      const createdAt =
        event.payload?.created_at ||
        event.timestamp ||
        "";
      return `
        <article class="event-row">
          <strong>${name}</strong>
          <span>${createdAt}</span>
        </article>
      `;
    })
    .join("");
}

function render() {
  const button = el("refresh-dashboard");
  if (button) {
    button.disabled = state.loading;
    button.textContent = state.loading ? "Odświeżanie…" : "Odśwież";
  }

  const errorBox = el("dashboard-error");
  if (errorBox) {
    errorBox.hidden = !state.error;
    errorBox.textContent = state.error || "";
  }

  const realtimeState = el("realtime-state");
  if (realtimeState) {
    realtimeState.textContent = state.realtimeConnected
      ? "Połączony"
      : "Rozłączony";
  }

  el("frontend-version").textContent = state.version;

  if (state.data) {
    const { backend, websocket, tasks, orders } = state.data;
    el("backend-status").textContent = backend.status;
    el("backend-database").textContent =
      `${backend.database} · schema ${backend.schema_version}`;
    el("websocket-connections").textContent =
      `${websocket.connections} / ${websocket.limit}`;
    el("tasks-running").textContent = tasks.running;
    el("tasks-total").textContent = `${tasks.total} zapisanych`;
    el("orders-active").textContent = orders.active;
    el("orders-reserved").textContent =
      `${money(orders.reserved_total)} rezerwacji`;
  }

  renderEvents();
}

async function loadDashboard() {
  if (state.loading) return;

  state.loading = true;
  state.error = null;
  render();

  try {
    state.data = await getWebDashboardSummary();
    if (!state.realtimeConnected) {
      setStatus("REST online · WebSocket rozłączony", "warning");
    }
  } catch (error) {
    state.data = null;
    state.error = error.status === 401
      ? "Sesja nie jest aktywna. Zaloguj się przez API, aby wyświetlić dane dashboardu."
      : (error.message || "Nie udało się pobrać danych.");
    setStatus(
      error.status === 401 ? "Wymagane logowanie" : "Backend niedostępny",
      error.status === 401 ? "warning" : "offline",
    );
  } finally {
    state.loading = false;
    render();
  }
}

function scheduleDashboardRefresh() {
  if (state.refreshTimer !== null) {
    window.clearTimeout(state.refreshTimer);
  }

  state.refreshTimer = window.setTimeout(() => {
    state.refreshTimer = null;
    loadDashboard();
  }, 120);
}

function rememberEvent(message) {
  state.recentEvents = [message, ...state.recentEvents].slice(0, 8);
}

function handleRealtimeMessage(message) {
  if (message.type === "system.connected") {
    state.realtimeConnected = true;
    setStatus("Realtime online", "online");
    scheduleDashboardRefresh();
    render();
    return;
  }

  if (message.type === "system.pong") {
    return;
  }

  if (message.type === "event") {
    rememberEvent(message);
    const eventName = message.payload?.event || "";
    if (REFRESHABLE_EVENTS.has(eventName)) {
      scheduleDashboardRefresh();
    }
    render();
  }
}

const realtime = new RealtimeClient({
  onOpen: () => {
    setStatus("WebSocket połączony", "online");
  },
  onClose: () => {
    state.realtimeConnected = false;
    setStatus("Ponowne łączenie…", "pending");
    render();
  },
  onMessage: handleRealtimeMessage,
  onError: () => {
    if (!state.realtimeConnected) {
      setStatus("Błąd WebSocket", "warning");
    }
  },
});

el("refresh-dashboard")?.addEventListener("click", loadDashboard);
window.addEventListener("beforeunload", () => realtime.disconnect());

document.documentElement.dataset.inwestorFrontend = "ready";
loadDashboard();
realtime.connect();

export {
  REFRESHABLE_EVENTS,
  handleRealtimeMessage,
  loadDashboard,
  realtime,
  scheduleDashboardRefresh,
  state,
};
