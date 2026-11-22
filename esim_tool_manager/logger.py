"""Persistent action log (installs, updates, errors)."""
import logging
import os
from pathlib import Path

# Data folder (log + config). Override with the ESIM_TOOL_MANAGER_HOME environment variable.
LOG_DIR = Path(os.environ.get("ESIM_TOOL_MANAGER_HOME", Path.home() / ".esim_tool_manager"))
LOG_FILE = LOG_DIR / "actions.log"


def get_logger() -> logging.Logger:
    logger = logging.getLogger("esim_tool_manager")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s"))
        logger.addHandler(handler)
    except OSError:
        logger.addHandler(logging.NullHandler())
    return logger


def read_log(lines: int = 20) -> str:
    if not LOG_FILE.exists():
        return "(no actions logged yet)"
    return "".join(LOG_FILE.read_text(encoding="utf-8").splitlines(keepends=True)[-lines:])
