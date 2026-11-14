"""Update checking and upgrading."""
from typing import Dict, List, Optional

from . import version as ver
from .backends import get_backend
from .logger import get_logger
from .platform_info import detect_manager
from .registry import Tool


class Updater:
    def __init__(self, registry: Dict[str, Tool], manager: Optional[str] = None, dry_run=False):
        self.registry = registry
        self.dry_run = dry_run
        self.mgr_key = detect_manager(manager)
        self.log = get_logger()

    def check(self, names: List[str]) -> List[dict]:
        """Return rows: name, installed, available, update."""
        rows = []
        backend = get_backend(self.mgr_key) if self.mgr_key else None
        for n in names:
            tool = self.registry[n]
            _, installed = ver.detect(tool)
            pkg = tool.packages.get(self.mgr_key) if self.mgr_key else None
            avail = backend.candidate_version(pkg) if (backend and pkg) else None
            upd = bool(installed and avail and ver.compare(avail, installed) > 0)
            rows.append({"name": n, "installed": installed, "available": avail, "update": upd})
        return rows

    def upgrade(self, names: List[str]) -> bool:
        all_ok = True
        for row in self.check(names):
            if not row["installed"]:
                self.log.info("[skip] %s not installed", row["name"])
            elif not row["update"]:
                self.log.info("[ok] %s %s is up to date", row["name"], row["installed"])
            else:
                pkg = self.registry[row["name"]].packages[self.mgr_key]
                self.log.info("[update] %s %s -> %s", row["name"], row["installed"], row["available"])
                ok = get_backend(self.mgr_key, self.dry_run).upgrade(pkg)
                if not ok:
                    self.log.error("[fail] upgrade of %s failed", row["name"])
                all_ok &= ok
        return all_ok
