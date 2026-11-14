"""Tool registry: loads declarative tool definitions from JSON."""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

DEFAULT_REGISTRY = Path(__file__).with_name("registry.json")


@dataclass
class Tool:
    name: str
    description: str
    binaries: List[str]
    version_cmd: List[str]
    version_regex: str
    min_version: str = "0"
    requires: List[str] = field(default_factory=list)
    packages: Dict[str, str] = field(default_factory=dict)
    manual_url: str = ""
    search_paths: List[str] = field(default_factory=list)  # dirs (globs ok) not on PATH


def load_registry(path=None) -> Dict[str, Tool]:
    data = json.loads(Path(path or DEFAULT_REGISTRY).read_text(encoding="utf-8"))
    return {name: Tool(name=name, **spec) for name, spec in data["tools"].items()}
