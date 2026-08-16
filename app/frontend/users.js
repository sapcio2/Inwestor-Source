import {
  createUser,
  deleteUser,
  getUsers,
  resetUserPassword,
  setUserEnabled,
  updateUser,
} from "./api.js";

const clean = (value) => String(value ?? "").trim();

class UserManagementView {
  constructor(documentRef = document) {
    this.document = documentRef;
    this.currentUser = null;
    this.items = [];
    this.tab = documentRef.querySelector("#users-tab");
    this.view = documentRef.querySelector("#users-view");
    this.form = documentRef.querySelector("#user-create-form");
    this.body = documentRef.querySelector("#users-items-body");
    this.count = documentRef.querySelector("#users-count");
    this.error = documentRef.querySelector("#users-error");
    this.success = documentRef.querySelector("#users-success");
    this.refresh = documentRef.querySelector("#users-refresh");
    this.bind();
  }

  bind() {
    this.form?.addEventListener("submit", (event) => {
      event.preventDefault();
      this.create();
    });
    this.refresh?.addEventListener("click", () => this.load());
    this.body?.addEventListener("click", (event) => {
      const button = event.target.closest("[data-user-action]");
      if (!button) return;
      this.action(
        button.dataset.userAction,
        Number(button.dataset.userId),
        button,
      );
    });
    this.body?.addEventListener("change", (event) => {
      const select = event.target.closest("[data-user-role]");
      if (!select) return;
      this.changeRole(Number(select.dataset.userRole), select.value, select);
    });
  }

  isAdmin() {
    return clean(this.currentUser?.role).toUpperCase() === "ADMIN";
  }

  async setCurrentUser(user) {
    this.currentUser = user || null;
    if (this.tab) this.tab.hidden = !this.isAdmin();
    if (this.isAdmin()) await this.load();
  }

  message(value, kind = "error") {
    if (this.error) {
      this.error.hidden = kind !== "error" || !value;
      this.error.textContent = kind === "error" ? value : "";
    }
    if (this.success) {
      this.success.hidden = kind !== "success" || !value;
      this.success.textContent = kind === "success" ? value : "";
    }
  }

  async load() {
    if (!this.isAdmin()) return;
    try {
      const report = await getUsers();
      this.items = Array.isArray(report?.items) ? report.items : [];
      this.render();
    } catch (error) {
      this.message(error?.message || "Nie udało się pobrać użytkowników.");
    }
  }

  async create() {
    const username = clean(this.document.querySelector("#user-username")?.value);
    const password = this.document.querySelector("#user-password")?.value || "";
    if (username.length < 3) {
      this.message("Nazwa użytkownika musi mieć co najmniej 3 znaki.");
      return;
    }
    if (password.length < 12) {
      this.message("Hasło musi mieć co najmniej 12 znaków.");
      return;
    }

    try {
      const result = await createUser({
        username,
        password,
        display_name: clean(
          this.document.querySelector("#user-display-name")?.value,
        ),
        role: this.document.querySelector("#user-role")?.value || "USER",
        enabled: Boolean(
          this.document.querySelector("#user-enabled")?.checked,
        ),
        must_change_password: Boolean(
          this.document.querySelector("#user-must-change-password")?.checked,
        ),
      });
      this.form.reset();
      this.document.querySelector("#user-enabled").checked = true;
      this.document.querySelector("#user-must-change-password").checked = true;
      this.message(`Utworzono konto ${result.user.username}.`, "success");
      await this.load();
    } catch (error) {
      this.message(
        error?.status === 409
          ? "Taki użytkownik już istnieje."
          : (error?.message || "Nie udało się utworzyć użytkownika."),
      );
    }
  }

  async action(action, userId, button) {
    const user = this.items.find((item) => Number(item.id) === userId);
    if (!user) return;
    button.disabled = true;
    try {
      if (action === "enable") await setUserEnabled(userId, true);
      if (action === "disable") await setUserEnabled(userId, false);
      if (action === "delete") {
        if (Number(this.currentUser?.id) === userId) {
          throw new Error("Nie można usunąć własnego konta administratora.");
        }
        const confirmed = window.confirm(
          `Usunąć konto ${user.username}?\n\n`
          + "Usunięte zostaną również prywatne dane należące wyłącznie do tego konta. "
          + "Tej operacji nie można cofnąć.",
        );
        if (!confirmed) return;
        await deleteUser(userId);
        this.message(`Usunięto konto ${user.username}.`, "success");
        await this.load();
        return;
      }
      if (action === "reset-password") {
        const password = window.prompt(
          `Nowe hasło dla ${user.username} (minimum 12 znaków):`,
        );
        if (password === null) return;
        if (password.length < 12) {
          throw new Error("Hasło musi mieć co najmniej 12 znaków.");
        }
        await resetUserPassword(userId, password);
      }
      this.message("Operacja zakończona poprawnie.", "success");
      await this.load();
    } catch (error) {
      this.message(error?.message || "Operacja nie powiodła się.");
    } finally {
      button.disabled = false;
    }
  }

  async changeRole(userId, role, select) {
    const user = this.items.find((item) => Number(item.id) === userId);
    try {
      await updateUser(userId, { role });
      this.message("Rola została zmieniona.", "success");
      await this.load();
    } catch (error) {
      if (user) select.value = user.role;
      this.message(error?.message || "Nie udało się zmienić roli.");
    }
  }

  render() {
    if (this.count) this.count.textContent = `${this.items.length} kont`;
    if (!this.body) return;
    if (!this.items.length) {
      this.body.innerHTML = '<tr><td colspan="8" class="empty-state">Brak użytkowników.</td></tr>';
      return;
    }

    this.body.innerHTML = this.items.map((user) => `
      <tr>
        <td class="numeric">${Number(user.id)}</td>
        <td><strong>${this.escape(user.username)}</strong></td>
        <td>${this.escape(user.display_name || "—")}</td>
        <td>
          <select class="compact-select" data-user-role="${Number(user.id)}">
            ${this.roleOptions(user.role)}
          </select>
        </td>
        <td>
          <span class="user-status ${user.enabled ? "user-enabled" : "user-disabled"}">
            ${user.enabled ? "Aktywne" : "Wyłączone"}
          </span>
        </td>
        <td>${user.must_change_password ? "Tak" : "Nie"}</td>
        <td class="user-last-login">${this.escape(this.formatLastLogin(user.last_login_at))}</td>
        <td class="user-actions">
          <button class="button button-secondary button-small"
            data-user-action="${user.enabled ? "disable" : "enable"}"
            data-user-id="${Number(user.id)}" type="button">
            ${user.enabled ? "Wyłącz" : "Włącz"}
          </button>
          <button class="button button-secondary button-small"
            data-user-action="reset-password"
            data-user-id="${Number(user.id)}" type="button">
            Reset hasła
          </button>
          <button class="button button-danger button-small"
            data-user-action="delete"
            data-user-id="${Number(user.id)}" type="button"
            ${Number(this.currentUser?.id) === Number(user.id) ? "disabled" : ""}>
            Usuń
          </button>
        </td>
      </tr>
    `).join("");
  }

  formatLastLogin(value) {
    const raw = clean(value);
    if (!raw) return "—";

    const parsed = new Date(raw);
    if (Number.isNaN(parsed.getTime())) {
      return raw.replace("T", " ")
        .replace(/(?:Z|[+-]\d{2}:\d{2})(?:\s+[A-Z]{2,5})?$/, "")
        .replace(/\s+[A-Z]{2,5}$/, "");
    }

    const formatter = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Warsaw",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hourCycle: "h23",
    });
    const parts = Object.fromEntries(
      formatter.formatToParts(parsed)
        .filter((part) => part.type !== "literal")
        .map((part) => [part.type, part.value]),
    );
    return `${parts.year}-${parts.month}-${parts.day} `
      + `${parts.hour}:${parts.minute}:${parts.second}`;
  }

  roleOptions(selected) {
    return ["ADMIN", "USER", "READONLY"].map(
      (role) => `<option value="${role}" ${role === selected ? "selected" : ""}>${role}</option>`,
    ).join("");
  }

  escape(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }
}

export { UserManagementView };
