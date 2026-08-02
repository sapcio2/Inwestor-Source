async function requestJson(path, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    headers: { Accept: "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    let detail = "";
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail || body);
    } catch {
      detail = await response.text();
    }
    const error = new Error(detail || `Żądanie zakończone kodem ${response.status}.`);
    error.status = response.status;
    throw error;
  }
  return response.json();
}
async function getWebDashboardSummary() {
  return requestJson("/api/v1/dashboard/summary");
}
export { getWebDashboardSummary, requestJson };
