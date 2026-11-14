"""Tool installation with environment + version verification."""
from typing import Dict, Optional

from . import version as ver
from .backends import get_backend
from .deps import tool_dependencies
from .logger import get_logger
from .platform_info import detect_manager
from .registry import Tool


class Installer:
    def __init__(self, registry: Dict[str, Tool], manager: Optional[str] = None, dry_run=False):
        self.registry = registry
        self.dry_run = dry_run
        self.mgr_key = detect_manager(manager)
        self.log = get_logger()

    def status(self, tool: Tool) -> dict:
        path, v = ver.detect(tool)
        ok = v is not None and ver.compare(v, tool.min_version) >= 0
        return {"path": path, "version": v, "meets_min": ok}

    def install(self, name: str, wanted_version: Optional[str] = None) -> bool:
        tool = self.registry.get(name)
        if not tool:
            self.log.error("Unknown tool '%s'. Known: %s", name, ", ".join(self.registry))
            return False

        st = self.status(tool)
        if st["meets_min"] and (not wanted_version or ver.compare(st["version"], wanted_version) == 0):
            self.log.info("[skip] %s %s already installed (>= %s)", name, st["version"], tool.min_version)
            return True

        for c in tool_dependencies(tool, self.registry):
            if not c.ok:
                self.log.error("[fail] %s requires %s: %s", name, c.name, c.detail)
                return False

        if not self.mgr_key:
            self.log.error("[fail] No supported package manager. Install manually: %s", tool.manual_url)
            return False
        pkg = tool.packages.get(self.mgr_key)
        if not pkg:
            self.log.error("[fail] %s has no '%s' package. Install manually: %s",
                           name, self.mgr_key, tool.manual_url)
            return False

        self.log.info("[install] %s via %s (package '%s')%s", name, self.mgr_key, pkg,
                      f" version {wanted_version}" if wanted_version else "")
        ok = get_backend(self.mgr_key, self.dry_run).install(pkg, wanted_version)
        if self.dry_run:
            return True
        if not ok:
            self.log.error("[fail] package manager reported an error for %s", name)
            return False

        st = self.status(tool)  # post-install verification
        if st["version"] is None:
            self.log.error("[fail] %s installed but not found on PATH (restart shell?)", name)
            return False
        if not st["meets_min"]:
            self.log.error("[fail] %s %s is older than required %s", name, st["version"], tool.min_version)
            return False
        if wanted_version and ver.compare(st["version"], wanted_version) != 0:
            self.log.warning("[warn] requested %s but got %s", wanted_version, st["version"])
        self.log.info("[ok] %s %s installed at %s", name, st["version"], st["path"])
        return True
