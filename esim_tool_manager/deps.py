"""Dependency checker: validates the environment and per-tool prerequisites."""
import os
import shutil
import socket
from dataclasses import dataclass
from typing import Dict, List

from . import version as ver
from .platform_info import detect_manager, os_name
from .registry import Tool


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    fatal: bool = True


def system_checks(manager_override=None, min_free_gb: float = 2.0) -> List[Check]:
    checks = []
    mgr = detect_manager(manager_override)
    checks.append(Check("package manager", mgr is not None,
                        mgr or f"none found for {os_name()} (apt/dnf/pacman/brew/choco/winget)"))
    if hasattr(os, "geteuid"):
        priv = os.geteuid() == 0 or shutil.which("sudo") is not None
        checks.append(Check("privileges", priv, "root/sudo available" if priv
                            else "need root or sudo to install packages"))
    free = shutil.disk_usage(os.path.expanduser("~")).free / 1e9
    checks.append(Check("disk space", free >= min_free_gb, f"{free:.1f} GB free (need {min_free_gb})"))
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=3).close()
        checks.append(Check("network", True, "reachable", fatal=False))
    except OSError:
        checks.append(Check("network", False, "offline: downloads will fail", fatal=False))
    return checks


def tool_dependencies(tool: Tool, registry: Dict[str, Tool]) -> List[Check]:
    """Check each prerequisite tool is present and meets its minimum version."""
    out = []
    for dep in tool.requires:
        d = registry.get(dep)
        if not d:
            out.append(Check(dep, False, "unknown dependency (not in registry)"))
            continue
        _, v = ver.detect(d)
        if v is None:
            out.append(Check(dep, False, "missing"))
        elif ver.compare(v, d.min_version) < 0:
            out.append(Check(dep, False, f"{v} < required {d.min_version}"))
        else:
            out.append(Check(dep, True, v))
    return out
