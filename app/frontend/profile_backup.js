function message(text, error = false) {
  const node = document.getElementById("profile-backup-message");
  if (!node) return;
  node.textContent = text;
  node.classList.toggle("negative", error);
}

async function api(path, options = {}) {
  const response = await fetch(path, {credentials: "same-origin", ...options});
  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try { const body = await response.json(); detail = body.detail || detail; } catch {}
    throw new Error(detail);
  }
  return response;
}

async function exportBackup() {
  message("Tworzenie backupu…");
  try {
    const response = await api("/api/v1/profile-backup/export", {method: "POST"});
    const blob = await response.blob();
    const disposition = response.headers.get("content-disposition") || "";
    const match = disposition.match(/filename="?([^";]+)"?/i);
    const name = match ? match[1] : "Inwestor_backup.inv";
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    message(`Backup utworzony: ${name}`);
  } catch (error) { message(`Błąd: ${error.message}`, true); }
}

function selectedFile() { return document.getElementById("profile-backup-file")?.files?.[0] || null; }

async function inspectBackup() {
  const file = selectedFile();
  if (!file) return message("Najpierw wybierz plik .inv.", true);
  message("Sprawdzanie backupu…");
  try {
    const response = await api("/api/v1/profile-backup/inspect", {method: "POST", headers: {"Content-Type": "application/octet-stream"}, body: file});
    const data = await response.json();
    document.getElementById("profile-backup-inspection").textContent =
      `${data.status_label} · wersja ${data.app_version} · schema ${data.schema_version ?? "—"} · plików ${data.file_count}` +
      (data.reason ? ` · ${data.reason}` : "");
    document.getElementById("profile-backup-restore").disabled = !data.compatible;
    message(data.compatible ? "Backup jest zgodny. Można go przywrócić." : "Backup nie jest zgodny.", !data.compatible);
  } catch (error) { message(`Błąd: ${error.message}`, true); }
}

async function restoreBackup() {
  const file = selectedFile();
  if (!file) return message("Najpierw wybierz plik .inv.", true);
  const ok = window.confirm("Przywrócić ten backup? Aktualne dane zostaną zastąpione. Przed operacją Inwestor utworzy backup bezpieczeństwa.");
  if (!ok) return;
  message("Przywracanie backupu… nie zamykaj strony.");
  try {
    const response = await api("/api/v1/profile-backup/restore", {method: "POST", headers: {"Content-Type": "application/octet-stream", "X-Inwestor-Restore-Confirm": "RESTORE"}, body: file});
    const data = await response.json();
    document.getElementById("profile-backup-restore").disabled = true;
    message(data.message || "Backup przywrócony.");
  } catch (error) { message(`Błąd przywracania: ${error.message}`, true); }
}

function init() {
  document.getElementById("profile-backup-export")?.addEventListener("click", exportBackup);
  document.getElementById("profile-backup-inspect")?.addEventListener("click", inspectBackup);
  document.getElementById("profile-backup-restore")?.addEventListener("click", restoreBackup);
  document.getElementById("profile-backup-file")?.addEventListener("change", () => {
    const button = document.getElementById("profile-backup-restore"); if (button) button.disabled = true;
    const info = document.getElementById("profile-backup-inspection"); if (info) info.textContent = "Najpierw sprawdź wybrany plik.";
  });
}

document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", init) : init();
