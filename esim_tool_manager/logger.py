"""Logging: console + persistent action log in the user's data directory."""
import logging
import os
from pathlib import Path

DATA_DIR = Path(os.environ.get("ESIM_TM_HOME", Path.home() / ".esim_tool_manager"))
LOG_FILE = DATA_DIR / "tool_manager.log"


def get_logger(verbose: bool = False) -> logging.Logger:
    log = logging.getLogger("esim_tm")
    if log.handlers:
        return log
    log.setLevel(logging.DEBUG)
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        log.addHandler(fh)
    except OSError:
        pass
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG if verbose else logging.INFO)
    ch.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(ch)
    return log


def tail(n: int = 30) -> str:
    if not LOG_FILE.exists():
        return "(log is empty)"
    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    return "\n".join(lines[-n:])
