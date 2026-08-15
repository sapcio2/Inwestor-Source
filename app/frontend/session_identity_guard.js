const STORAGE_KEY = "inwestor.session.identity.user_id";
const CHECK_INTERVAL_MS = 1200;

let checking = false;

async function resolveCurrentUserId() {
  try {
    const response = await fetch("/api/v1/auth/me", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
      headers: { Accept: "application/json" },
    });

    if (!response.ok) {
      return null;
    }

    const payload = await response.json();
    const candidates = [
      payload?.user?.id,
      payload?.id,
      payload?.identity?.user?.id,
    ];

    for (const candidate of candidates) {
      const value = Number(candidate);
      if (Number.isInteger(value) && value > 0) {
        return String(value);
      }
    }
  } catch (_error) {
    // Backend may be restarting.
  }
  return null;
}

async function checkIdentitySwitch() {
  if (checking) return;
  checking = true;

  try {
    const current = await resolveCurrentUserId();
    if (!current) return;

    const previous = window.sessionStorage.getItem(STORAGE_KEY);

    if (!previous) {
      window.sessionStorage.setItem(STORAGE_KEY, current);
      return;
    }

    if (previous !== current) {
      window.sessionStorage.setItem(STORAGE_KEY, current);
      window.location.reload();
    }
  } finally {
    checking = false;
  }
}

window.addEventListener("focus", checkIdentitySwitch);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) checkIdentitySwitch();
});
document.addEventListener("click", () => {
  window.setTimeout(checkIdentitySwitch, 350);
}, true);

window.setInterval(checkIdentitySwitch, CHECK_INTERVAL_MS);
checkIdentitySwitch();
