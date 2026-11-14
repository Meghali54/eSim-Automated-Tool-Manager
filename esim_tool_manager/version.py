"""Version detection and comparison."""
import glob
import os
import re
import shutil
import subprocess
from typing import Optional, Tuple

from .registry import Tool


def version_tuple(v: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v))


def compare(a: str, b: str) -> int:
    """Return -1, 0, 1 for a<b, a==b, a>b (missing parts treated as 0)."""
    ta, tb = version_tuple(a), version_tuple(b)
    n = max(len(ta), len(tb))
    ta += (0,) * (n - len(ta))
    tb += (0,) * (n - len(tb))
    return (ta > tb) - (ta < tb)


def parse_version(text: str, regex: str) -> Optional[str]:
    m = re.search(regex, text)
    return m.group(1) if m else None


def find_binary(tool: Tool) -> Optional[str]:
    for b in tool.binaries:
        p = shutil.which(b)
        if p:
            return p
    # Fallback: well-known install dirs that installers don't add to PATH
    for pattern in tool.search_paths:
        for d in sorted(glob.glob(os.path.expandvars(pattern)), reverse=True):
            for b in tool.binaries:
                p = shutil.which(b, path=d)
                if p:
                    return p
    return None


def detect(tool: Tool) -> Tuple[Optional[str], Optional[str]]:
    """Return (path, version). Either may be None if not found / unparsable."""
    path = find_binary(tool)
    if not path:
        return None, None
    try:
        out = subprocess.run([path] + tool.version_cmd, capture_output=True,
                             text=True, timeout=20, stdin=subprocess.DEVNULL)
        text = (out.stdout or "") + "\n" + (out.stderr or "")
    except (OSError, subprocess.TimeoutExpired):
        return path, None
    return path, parse_version(text, tool.version_regex)
