"""Detect OS and the preferred package manager."""
import platform
import shutil

# Order = preference when several exist on one system.
_MANAGERS = {
    "Linux": ["apt", "dnf", "pacman"],
    "Darwin": ["brew"],
    "Windows": ["winget", "choco"],
}
_EXE = {"apt": "apt-get", "dnf": "dnf", "pacman": "pacman", "brew": "brew", "choco": "choco", "winget": "winget"}


def os_name() -> str:
    return platform.system()


def detect_manager(override: str = None):
    """Return the package-manager key (apt/dnf/pacman/brew/choco) or None."""
    if override:
        return override if shutil.which(_EXE.get(override, override)) else None
    for key in _MANAGERS.get(os_name(), []):
        if shutil.which(_EXE[key]):
            return key
    return None
