"""Detect whether a tool is installed and which version."""
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional

from .registry import Tool
from .versions import is_older


@dataclass
class ToolStatus:
    tool: Tool
    installed: bool
    path: Optional[str] = None
    version: Optional[str] = None

    @property
    def meets_minimum(self) -> bool:
        return self.installed and not is_older(self.version, self.tool.min_version)


def detect(tool: Tool) -> ToolStatus:
    for cmd in tool.commands:
        path = shutil.which(cmd)
        if not path:
            continue
        version = None
        try:
            out = subprocess.run([path, *tool.version_args], capture_output=True,
                                 text=True, timeout=15)
            match = re.search(tool.version_regex, out.stdout + "\n" + out.stderr)
            version = match.group(1) if match else None
        except (OSError, subprocess.TimeoutExpired):
            pass
        return ToolStatus(tool, True, path, version)
    return ToolStatus(tool, False)
