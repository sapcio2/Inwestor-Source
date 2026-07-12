#!/usr/bin/env python3
from app.config import ensure_user_directories
from app.plugins.registry import register_builtin_plugins
from app.ui.main_window import run_app

if __name__ == "__main__":
    ensure_user_directories()
    register_builtin_plugins()
    run_app()
