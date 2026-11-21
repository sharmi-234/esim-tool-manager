"""Detect whether a tool is installed and which version."""
import os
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


def detect(tool: Tool, custom_path: Optional[str] = None) -> ToolStatus:
    """Find the tool. A user-configured path (custom_path) is tried first."""
    candidates = []
    if custom_path and os.path.isfile(custom_path):
        candidates.append(custom_path)
    candidates += [p for p in (shutil.which(c) for c in tool.commands) if p]
    for path in candidates:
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
