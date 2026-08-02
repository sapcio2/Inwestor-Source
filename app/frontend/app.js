import { getWebDashboardSummary } from "./api.js";

const state = { version: "RC0.9.0b", loading: false, data: null, error: null };
const el = (id) => document.querySelector(`#${id}`);
const status = el("connection-status");

function money(value) {
  return new Intl.NumberFormat("pl-PL", {
    style: "currency", currency: "PLN", maximumFractionDigits: 2,
  }).format(Number(value || 0));
}
function setStatus(text, kind) {
  if (!status) return;
  status.textContent = text;
  status.className = `status-pill status-${kind}`;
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
  el("frontend-version").textContent = state.version;
  if (!state.data) return;
  const { backend, websocket, tasks, orders } = state.data;
  el("backend-status").textContent = backend.status;
  el("backend-database").textContent = `${backend.database} · schema ${backend.schema_version}`;
  el("websocket-connections").textContent = `${websocket.connections} / ${websocket.limit}`;
  el("tasks-running").textContent = tasks.running;
  el("tasks-total").textContent = `${tasks.total} zapisanych`;
  el("orders-active").textContent = orders.active;
  el("orders-reserved").textContent = `${money(orders.reserved_total)} rezerwacji`;
}
async function loadDashboard() {
  if (state.loading) return;
  state.loading = true;
  state.error = null;
  setStatus("Łączenie z backendem", "pending");
  render();
  try {
    state.data = await getWebDashboardSummary();
    setStatus("Backend online", "online");
  } catch (error) {
    state.data = null;
    state.error = error.status === 401
      ? "Sesja nie jest aktywna. Zaloguj się przez API, aby wyświetlić dane dashboardu."
      : (error.message || "Nie udało się pobrać danych.");
    setStatus(error.status === 401 ? "Wymagane logowanie" : "Backend niedostępny",
      error.status === 401 ? "warning" : "offline");
  } finally {
    state.loading = false;
    render();
  }
}
el("refresh-dashboard")?.addEventListener("click", loadDashboard);
document.documentElement.dataset.inwestorFrontend = "ready";
loadDashboard();
export { loadDashboard, state };
