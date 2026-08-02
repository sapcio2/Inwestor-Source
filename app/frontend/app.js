const readyState = {
  version: "RC0.9.0a",
  initializedAt: new Date().toISOString(),
};

const status = document.querySelector("#connection-status");
const version = document.querySelector("#frontend-version");

if (status) {
  status.textContent = "Frontend gotowy";
}

if (version) {
  version.textContent = readyState.version;
}

document.documentElement.dataset.inwestorFrontend = "ready";

export { readyState };
