"""Tool registry: loads declarative tool definitions from tools.json."""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

DEFAULT_REGISTRY = Path(__file__).with_name("tools.json")


@dataclass
class Tool:
    name: str
    description: str
    commands: List[str]
    version_args: List[str]
    version_regex: str
    min_version: str
    packages: Dict[str, str] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    homepage: str = ""


def load_registry(path: Path = DEFAULT_REGISTRY) -> Dict[str, Tool]:
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {name: Tool(name=name, **spec) for name, spec in raw.items()}
