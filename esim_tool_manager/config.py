"""Configuration handling: record tool paths and emit an env script for eSim."""
import json
import os
from pathlib import Path
from typing import Dict

from . import version as ver
from .logger import DATA_DIR, get_logger
from .platform_info import os_name
from .registry import Tool

CONFIG_FILE = DATA_DIR / "config.json"


def load() -> dict:
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    return {"tools": {}, "env": {}}


def configure(registry: Dict[str, Tool]) -> Path:
    """Detect installed tools, persist their paths, and write an env script."""
    log = get_logger()
    cfg = load()
    dirs = []
    for name, tool in registry.items():
        path, v = ver.detect(tool)
        if path:
            cfg["tools"][name] = {"path": path, "version": v}
            dirs.append(str(Path(path).parent))
            log.info("[config] %s -> %s (%s)", name, path, v)
    cfg["env"] = {"ESIM_TOOL_PATHS": os.pathsep.join(sorted(set(dirs)))}
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

    windows = os_name() == "Windows"
    script = DATA_DIR / ("esim_env.bat" if windows else "esim_env.sh")
    paths = cfg["env"]["ESIM_TOOL_PATHS"]
    if windows:
        script.write_text(f"@echo off\r\nset ESIM_TOOL_PATHS={paths}\r\nset PATH=%PATH%;{paths}\r\n")
    else:
        script.write_text(f'export ESIM_TOOL_PATHS="{paths}"\nexport PATH="$PATH:{paths}"\n')
    log.info("[config] saved %s and %s", CONFIG_FILE, script)
    return script
