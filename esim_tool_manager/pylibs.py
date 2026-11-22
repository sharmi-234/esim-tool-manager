"""Management of the Python libraries eSim needs (installed with pip)."""
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .logger import get_logger

LIB_FILE = Path(__file__).with_name("libraries.json")
log = get_logger()


@dataclass
class PyLib:
    name: str
    description: str = ""


def load_libraries(path: Path = LIB_FILE) -> Dict[str, PyLib]:
    with open(path, encoding="utf-8") as fh:
        return {n: PyLib(n, **spec) for n, spec in json.load(fh).items()}


def installed_version(name: str) -> Optional[str]:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def parse_latest(output: str) -> Optional[str]:
    """'makerchip-app (1.2.3)\\n  Available versions: ...' -> '1.2.3'."""
    match = re.match(r"\s*\S+ \(([^)]+)\)", output or "")
    return match.group(1) if match else None


def latest_version(name: str) -> Optional[str]:
    cmd = [sys.executable, "-m", "pip", "index", "versions", name]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return parse_latest(result.stdout) if result.returncode == 0 else None


def pip_cmd(action: str, name: str) -> List[str]:
    # "python -m pip" (not pip.exe) also works where pip.exe is blocked by policy.
    base = [sys.executable, "-m", "pip"]
    if action == "install":
        return base + ["install", name]
    if action == "update":
        return base + ["install", "--upgrade", name]
    if action == "uninstall":
        return base + ["uninstall", "-y", name]
    raise ValueError(f"Unknown action: {action}")


class LibraryManager:
    def __init__(self, libs: Dict[str, PyLib], dry_run: bool = False,
                 out: Callable[[str], None] = print):
        self.libs, self.dry_run, self.out = libs, dry_run, out

    def status(self):
        return [(lib, installed_version(lib.name)) for lib in self.libs.values()]

    def act(self, lib: PyLib, action: str) -> bool:
        cmd = pip_cmd(action, lib.name)
        line = " ".join(cmd)
        self.out(f"{action.capitalize()} {lib.name} ...")
        if self.dry_run:
            self.out(f"  [dry-run] {line}")
            log.info("DRY-RUN %s", line)
            return True
        log.info("RUN %s", line)
        try:
            rc = subprocess.call(cmd)
        except OSError as exc:
            self.out(f"  ! {exc}")
            log.error("LIB %s %s failed to start: %s", action, lib.name, exc)
            return False
        after = installed_version(lib.name)
        ok = rc == 0 and ((after is None) if action == "uninstall" else (after is not None))
        if ok:
            self.out(f"  ✓ {lib.name} {action} OK" + (f" (version {after})" if after else ""))
            log.info("LIB OK %s %s -> %s", action, lib.name, after)
        else:
            self.out(f"  ✗ {lib.name} {action} failed (exit code {rc})")
            log.error("LIB FAILED %s %s rc=%s", action, lib.name, rc)
        return ok
