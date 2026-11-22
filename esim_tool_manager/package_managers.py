"""Thin adapters over apt / dnf / pacman / brew / choco."""
import json
import re
import subprocess
from typing import List, Optional

from .platform_utils import sudo_prefix


_WINGET_FLAGS = ["--accept-package-agreements", "--accept-source-agreements"]


def _split(spec: str):
    """'cask:kicad' -> ('kicad', True)."""
    return (spec[5:], True) if spec.startswith("cask:") else (spec, False)


def _query(cmd: List[str]) -> Optional[str]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def install_cmd(manager: str, spec: str, version: Optional[str] = None) -> List[str]:
    pkg, cask = _split(spec)
    pre = sudo_prefix(manager)
    if manager == "apt":
        return pre + ["apt-get", "install", "-y", f"{pkg}={version}" if version else pkg]
    if manager == "dnf":
        return pre + ["dnf", "install", "-y", f"{pkg}-{version}" if version else pkg]
    if manager == "pacman":
        return pre + ["pacman", "-S", "--noconfirm", pkg]
    if manager == "brew":
        return ["brew", "install", *(["--cask"] if cask else []), pkg]
    if manager == "winget":
        return ["winget", "install", "-e", "--id", pkg, *_WINGET_FLAGS,
                *(["--version", version] if version else [])]
    if manager == "choco":
        return ["choco", "install", pkg, "-y", *(["--version", version] if version else [])]
    raise ValueError(f"Unsupported package manager: {manager}")


def update_cmd(manager: str, spec: str) -> List[str]:
    pkg, cask = _split(spec)
    pre = sudo_prefix(manager)
    if manager == "apt":
        return pre + ["apt-get", "install", "-y", "--only-upgrade", pkg]
    if manager == "dnf":
        return pre + ["dnf", "upgrade", "-y", pkg]
    if manager == "pacman":
        return pre + ["pacman", "-S", "--noconfirm", pkg]
    if manager == "brew":
        return ["brew", "upgrade", *(["--cask"] if cask else []), pkg]
    if manager == "winget":
        return ["winget", "upgrade", "-e", "--id", pkg, *_WINGET_FLAGS]
    if manager == "choco":
        return ["choco", "upgrade", pkg, "-y"]
    raise ValueError(f"Unsupported package manager: {manager}")


def uninstall_cmd(manager: str, spec: str) -> List[str]:
    pkg, cask = _split(spec)
    pre = sudo_prefix(manager)
    if manager == "apt":
        return pre + ["apt-get", "remove", "-y", pkg]
    if manager == "dnf":
        return pre + ["dnf", "remove", "-y", pkg]
    if manager == "pacman":
        return pre + ["pacman", "-R", "--noconfirm", pkg]
    if manager == "brew":
        return ["brew", "uninstall", *(["--cask"] if cask else []), pkg]
    if manager == "winget":
        return ["winget", "uninstall", "-e", "--id", pkg]
    if manager == "choco":
        return ["choco", "uninstall", pkg, "-y"]
    raise ValueError(f"Unsupported package manager: {manager}")


def refresh_cmd(manager: str) -> Optional[List[str]]:
    """Refresh package index (only apt needs it before installs)."""
    return sudo_prefix(manager) + ["apt-get", "update"] if manager == "apt" else None


def latest_version(manager: str, spec: str) -> Optional[str]:
    """Latest version the package manager knows about (None if unknown)."""
    pkg, cask = _split(spec)
    if manager == "apt":
        out = _query(["apt-cache", "policy", pkg])
        m = re.search(r"Candidate:\s*(\S+)", out or "")
        return m.group(1) if m and m.group(1) != "(none)" else None
    if manager == "brew":
        out = _query(["brew", "info", "--json=v2", *(["--cask"] if cask else []), pkg])
        try:
            data = json.loads(out or "")
            if cask:
                return data["casks"][0]["version"]
            return data["formulae"][0]["versions"]["stable"]
        except (ValueError, KeyError, IndexError):
            return None
    if manager == "dnf":
        out = _query(["dnf", "info", pkg])
        m = re.search(r"Version\s*:\s*(\S+)", out or "")
        return m.group(1) if m else None
    if manager == "pacman":
        out = _query(["pacman", "-Si", pkg])
        m = re.search(r"Version\s*:\s*(\S+)", out or "")
        return m.group(1) if m else None
    if manager == "winget":
        out = _query(["winget", "show", "-e", "--id", pkg, "--accept-source-agreements"])
        m = re.search(r"^Version:\s*(\S+)", out or "", re.MULTILINE)
        return m.group(1) if m else None
    return None  # choco: not implemented in prototype
