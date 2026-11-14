"""Package-manager backends (apt, dnf, pacman, brew, choco, winget).

Every backend exposes the same interface so installer/updater stay
platform-agnostic:  install(pkg, version), upgrade(pkg), candidate_version(pkg).
"""
import json
import os
import re
import shutil
import subprocess
from typing import List, Optional

from .logger import get_logger


class Backend:
    key = ""
    needs_root = False

    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.log = get_logger()

    def _prefix(self) -> List[str]:
        if self.needs_root and hasattr(os, "geteuid") and os.geteuid() != 0 and shutil.which("sudo"):
            return ["sudo"]
        return []

    def run(self, cmd: List[str]) -> subprocess.CompletedProcess:
        full = self._prefix() + cmd
        self.log.debug("RUN: %s", " ".join(full))
        if self.dry_run:
            self.log.info("[dry-run] would run: %s", " ".join(full))
            return subprocess.CompletedProcess(full, 0, "", "")
        return subprocess.run(full, text=True)

    def install(self, pkg: str, version: Optional[str] = None) -> bool: raise NotImplementedError
    def upgrade(self, pkg: str) -> bool: raise NotImplementedError
    def candidate_version(self, pkg: str) -> Optional[str]: raise NotImplementedError


class Apt(Backend):
    key, needs_root = "apt", True

    def install(self, pkg, version=None):
        spec = f"{pkg}={version}" if version else pkg
        self.run(["apt-get", "update"])
        return self.run(["apt-get", "install", "-y", spec]).returncode == 0

    def upgrade(self, pkg):
        return self.run(["apt-get", "install", "-y", "--only-upgrade", pkg]).returncode == 0

    def candidate_version(self, pkg):
        try:
            r = subprocess.run(["apt-cache", "policy", pkg], capture_output=True, text=True)
        except OSError:
            return None
        m = re.search(r"Candidate:\s*(\S+)", r.stdout)
        return None if not m or m.group(1) == "(none)" else _clean(m.group(1))


class Dnf(Backend):
    key, needs_root = "dnf", True

    def install(self, pkg, version=None):
        spec = f"{pkg}-{version}" if version else pkg
        return self.run(["dnf", "install", "-y", spec]).returncode == 0

    def upgrade(self, pkg):
        return self.run(["dnf", "upgrade", "-y", pkg]).returncode == 0

    def candidate_version(self, pkg):
        r = subprocess.run(["dnf", "repoquery", "--latest-limit=1", "--qf", "%{version}", pkg],
                           capture_output=True, text=True)
        return _clean(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else None


class Pacman(Backend):
    key, needs_root = "pacman", True

    def install(self, pkg, version=None):
        if version:
            self.log.warning("pacman cannot pin versions; installing latest.")
        return self.run(["pacman", "-S", "--noconfirm", "--needed", pkg]).returncode == 0

    def upgrade(self, pkg):
        return self.run(["pacman", "-S", "--noconfirm", pkg]).returncode == 0

    def candidate_version(self, pkg):
        r = subprocess.run(["pacman", "-Si", pkg], capture_output=True, text=True)
        m = re.search(r"Version\s*:\s*(\S+)", r.stdout)
        return _clean(m.group(1)) if m else None


class Brew(Backend):
    key = "brew"

    def install(self, pkg, version=None):
        if version:
            self.log.warning("brew cannot pin versions directly; installing latest.")
        return self.run(["brew", "install", pkg]).returncode == 0

    def upgrade(self, pkg):
        return self.run(["brew", "upgrade", pkg]).returncode == 0

    def candidate_version(self, pkg):
        r = subprocess.run(["brew", "info", "--json=v2", pkg], capture_output=True, text=True)
        try:
            data = json.loads(r.stdout)
            if data.get("formulae"):
                return _clean(data["formulae"][0]["versions"]["stable"])
            return _clean(data["casks"][0]["version"])
        except (ValueError, KeyError, IndexError):
            return None


class Choco(Backend):
    key = "choco"

    def install(self, pkg, version=None):
        cmd = ["choco", "install", pkg, "-y"] + (["--version", version] if version else [])
        return self.run(cmd).returncode == 0

    def upgrade(self, pkg):
        return self.run(["choco", "upgrade", pkg, "-y"]).returncode == 0

    def candidate_version(self, pkg):
        r = subprocess.run(["choco", "search", pkg, "--exact", "--limit-output"],
                           capture_output=True, text=True)
        parts = r.stdout.strip().split("|")
        return _clean(parts[1]) if len(parts) == 2 else None


def _clean(v: str) -> str:
    """Strip epoch/distro suffixes: '1:42-1ubuntu2' -> '42'."""
    v = v.split(":", 1)[-1]
    m = re.match(r"\d+(?:\.\d+)*", v)
    return m.group(0) if m else v


class Winget(Backend):
    key = "winget"
    _FLAGS = ["--exact", "--silent", "--accept-package-agreements", "--accept-source-agreements"]

    def install(self, pkg, version=None):
        cmd = ["winget", "install", "--id", pkg] + self._FLAGS + (["--version", version] if version else [])
        return self.run(cmd).returncode == 0

    def upgrade(self, pkg):
        return self.run(["winget", "upgrade", "--id", pkg] + self._FLAGS).returncode == 0

    def candidate_version(self, pkg):
        try:
            r = subprocess.run(["winget", "show", "--id", pkg, "--exact",
                                "--accept-source-agreements"], capture_output=True, text=True)
        except OSError:
            return None
        m = re.search(r"^Version:\s*(\S+)", r.stdout, re.M)
        return _clean(m.group(1)) if m else None


BACKENDS = {c.key: c for c in (Apt, Dnf, Pacman, Brew, Choco, Winget)}


def get_backend(key: str, dry_run=False) -> Backend:
    return BACKENDS[key](dry_run=dry_run)
