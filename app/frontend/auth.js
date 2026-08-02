class AuthView {
  constructor({ documentRef = document, onLogin, onLogout }) {
    this.document = documentRef;
    this.onLogin = onLogin;
    this.onLogout = onLogout;
    this.overlay = this.document.querySelector("#auth-overlay");
    this.form = this.document.querySelector("#auth-login-form");
    this.username = this.document.querySelector("#auth-username");
    this.password = this.document.querySelector("#auth-password");
    this.remember = this.document.querySelector("#auth-remember");
    this.error = this.document.querySelector("#auth-error");
    this.submit = this.document.querySelector("#auth-submit");
    this.userPanel = this.document.querySelector("#current-user");
    this.userName = this.document.querySelector("#current-user-name");
    this.userRole = this.document.querySelector("#current-user-role");
    this.logoutButton = this.document.querySelector("#logout-button");
    this.bind();
  }

  bind() {
    this.form?.addEventListener("submit", async (event) => {
      event.preventDefault();
      this.setError("");
      this.setBusy(true);
      try {
        await this.onLogin({
          username: this.username?.value.trim() || "",
          password: this.password?.value || "",
          remember_me: Boolean(this.remember?.checked),
          client_name: "Inwestor Web",
        });
        if (this.password) this.password.value = "";
      } catch (error) {
        this.setError(
          error?.status === 401
            ? "Nieprawidłowa nazwa użytkownika lub hasło."
            : (error?.message || "Nie udało się zalogować."),
        );
      } finally {
        this.setBusy(false);
      }
    });
    this.logoutButton?.addEventListener("click", () => this.onLogout());
  }

  setBusy(busy) {
    if (!this.submit) return;
    this.submit.disabled = busy;
    this.submit.textContent = busy ? "Logowanie…" : "Zaloguj się";
  }

  setError(message) {
    if (!this.error) return;
    this.error.hidden = !message;
    this.error.textContent = message || "";
  }

  showLogin(message = "") {
    this.setError(message);
    if (this.overlay) this.overlay.hidden = false;
    this.document.body.classList.add("auth-required");
    window.setTimeout(() => this.username?.focus(), 0);
  }

  hideLogin() {
    this.setError("");
    if (this.overlay) this.overlay.hidden = true;
    this.document.body.classList.remove("auth-required");
  }

  setUser(user) {
    if (!user) {
      if (this.userPanel) this.userPanel.hidden = true;
      return;
    }
    if (this.userName) this.userName.textContent = user.display_name || user.username;
    if (this.userRole) this.userRole.textContent = user.role || "";
    if (this.userPanel) this.userPanel.hidden = false;
  }
}

export { AuthView };
