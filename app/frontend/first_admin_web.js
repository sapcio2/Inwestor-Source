async function requestBootstrapJson(path, options = {}) {
  const response = await fetch(path, {
    credentials: "same-origin",
    ...options,
    headers: {
      Accept: "application/json",
      ...(options.headers || {}),
    },
  });

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : null;

  if (!response.ok) {
    const error = new Error(payload?.detail || `Błąd HTTP ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return payload;
}

function getView(documentRef = document) {
  return {
    overlay: documentRef.querySelector("#first-admin-overlay"),
    form: documentRef.querySelector("#first-admin-form"),
    username: documentRef.querySelector("#first-admin-username"),
    displayName: documentRef.querySelector("#first-admin-display-name"),
    password: documentRef.querySelector("#first-admin-password"),
    confirm: documentRef.querySelector("#first-admin-password-confirm"),
    error: documentRef.querySelector("#first-admin-error"),
    submit: documentRef.querySelector("#first-admin-submit"),
  };
}

function setError(view, message = "") {
  if (!view.error) return;
  view.error.hidden = !message;
  view.error.textContent = message;
}

function setBusy(view, busy) {
  if (!view.submit) return;
  view.submit.disabled = busy;
  view.submit.textContent = busy ? "Tworzenie administratora…" : "Utwórz administratora";
}

async function bootstrapRequired() {
  const data = await requestBootstrapJson("/api/v1/auth/bootstrap-status");
  return Boolean(data?.required);
}

function waitForFirstAdminCreation(documentRef = document) {
  const view = getView(documentRef);
  if (!view.overlay || !view.form) throw new Error("Brak formularza pierwszego administratora.");

  view.overlay.hidden = false;
  documentRef.body.classList.add("auth-required");
  window.setTimeout(() => view.username?.focus(), 0);

  return new Promise((resolve) => {
    const submit = async (event) => {
      event.preventDefault();
      setError(view, "");

      const username = view.username?.value.trim() || "";
      const displayName = view.displayName?.value.trim() || "";
      const password = view.password?.value || "";
      const confirmation = view.confirm?.value || "";

      if (password !== confirmation) {
        setError(view, "Hasła nie są identyczne.");
        return;
      }
      if (password.length < 12) {
        setError(view, "Hasło musi mieć co najmniej 12 znaków.");
        return;
      }

      setBusy(view, true);
      try {
        await requestBootstrapJson("/api/v1/auth/bootstrap-admin", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            username,
            display_name: displayName,
            password,
          }),
        });

        view.form.removeEventListener("submit", submit);
        view.overlay.hidden = true;
        documentRef.body.classList.remove("auth-required");
        if (view.password) view.password.value = "";
        if (view.confirm) view.confirm.value = "";
        resolve(true);
      } catch (error) {
        if (error?.status === 409) {
          view.form.removeEventListener("submit", submit);
          view.overlay.hidden = true;
          documentRef.body.classList.remove("auth-required");
          resolve(false);
          return;
        }
        setError(view, error?.message || "Nie udało się utworzyć administratora.");
      } finally {
        setBusy(view, false);
      }
    };
    view.form.addEventListener("submit", submit);
  });
}

async function ensureWebFirstAdmin(documentRef = document) {
  if (!(await bootstrapRequired())) return false;
  return waitForFirstAdminCreation(documentRef);
}

export { bootstrapRequired, ensureWebFirstAdmin, waitForFirstAdminCreation };
