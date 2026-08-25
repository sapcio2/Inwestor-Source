from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


_USER_RE = re.compile(r"^[a-z_][a-z0-9_-]*[$]?$")


@dataclass(frozen=True, slots=True)
class SystemdBackendServiceConfig:
    user: str = "inwestor"
    home: Path | None = None
    port: int = 8000
    appdir: Path = Path("/opt/inwestor/AppDir")
    service_name: str = "inwestor-backend.service"

    def resolved_home(self) -> Path:
        if self.home is not None:
            return Path(self.home)
        if self.user == "inwestor":
            return Path("/var/lib/inwestor")
        return Path("/home") / self.user

    def validate(self) -> None:
        if not _USER_RE.fullmatch(self.user):
            raise ValueError("Nieprawidłowa nazwa użytkownika systemowego.")

        if not (1 <= int(self.port) <= 65535):
            raise ValueError("Port musi mieścić się w zakresie 1..65535.")

        home = self.resolved_home()
        if not home.is_absolute():
            raise ValueError("HOME musi być ścieżką bezwzględną.")

        appdir = Path(self.appdir)
        if not appdir.is_absolute():
            raise ValueError("AppDir musi być ścieżką bezwzględną.")

        if not self.service_name.endswith(".service"):
            raise ValueError(
                "Nazwa jednostki systemd musi kończyć się na .service."
            )


def render_systemd_backend_service(
    config: SystemdBackendServiceConfig | None = None,
) -> str:
    cfg = config or SystemdBackendServiceConfig()
    cfg.validate()

    appdir = Path(cfg.appdir)
    app_root = appdir / "usr/lib/inwestor/application"
    site_packages = appdir / "usr/lib/inwestor/python3.13/site-packages"
    python = appdir / "usr/bin/python3"
    home = cfg.resolved_home()

    lines = [
        "[Unit]",
        "Description=Inwestor 5.0 Backend LAN",
        "After=network-online.target",
        "Wants=network-online.target",
        "",
        "[Service]",
        "Type=simple",
        f"User={cfg.user}",
        f"Environment=HOME={home}",
        f"Environment=PYTHONHOME={appdir / 'usr'}",
        "Environment=PYTHONNOUSERSITE=1",
        f"Environment=TCL_LIBRARY={appdir / 'usr/lib/inwestor/tcltk/tcl8.6'}",
        f"Environment=TK_LIBRARY={appdir / 'usr/lib/inwestor/tcltk/tk8.6'}",
        f"Environment=LD_LIBRARY_PATH={appdir / 'usr/lib'}",
        f"Environment=PYTHONPATH={site_packages}:{app_root}",
        f"Environment=MPLCONFIGDIR={home / '.cache/inwestor/matplotlib'}",
        f"WorkingDirectory={app_root}",
        (
            "ExecStartPre=/usr/bin/mkdir -p "
            f"{home / '.local/share/inwestor'} "
            f"{home / '.config/inwestor'} "
            f"{home / '.local/state/inwestor/logs'} "
            f"{home / '.cache/inwestor/matplotlib'}"
        ),
        (
            f"ExecStart={python} -m deployment.backend_cli "
            f"--lan --port {int(cfg.port)}"
        ),
        "Restart=on-failure",
        "RestartSec=5",
        "TimeoutStopSec=15",
        "KillSignal=SIGTERM",
        "",
        "[Install]",
        "WantedBy=multi-user.target",
        "",
    ]
    return "\n".join(lines)


def write_systemd_backend_service(
    output: Path,
    config: SystemdBackendServiceConfig | None = None,
) -> Path:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        render_systemd_backend_service(config),
        encoding="utf-8",
    )
    return path
