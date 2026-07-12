from __future__ import annotations

from datetime import datetime
from pathlib import Path
import logging
import traceback

from app.config import LOG_DIR, LOG_PATH


def configure_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=LOG_PATH,
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        encoding="utf-8",
    )


def log_exception(context: str, error: BaseException) -> None:
    configure_logging()
    logging.error(
        "%s: %s\n%s",
        context,
        error,
        "".join(traceback.format_exception(type(error), error, error.__traceback__)),
    )


def log_info(message: str) -> None:
    configure_logging()
    logging.info(message)
