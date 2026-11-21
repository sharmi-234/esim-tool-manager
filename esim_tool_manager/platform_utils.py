"""OS and package-manager detection."""
import os
import platform
import shutil

# Preferred package managers per OS, in priority order.
_MANAGERS = {
    "linux": ["apt", "dnf", "pacman"],
    "macos": ["brew"],
    "windows": ["winget", "choco"],
}
_BINARIES = {"apt": "apt-get", "dnf": "dnf", "pacman": "pacman", "brew": "brew", "winget": "winget", "choco": "choco"}


def detect_os() -> str:
    system = platform.system().lower()
    return {"linux": "linux", "darwin": "macos", "windows": "windows"}.get(system, system)


def detect_package_manager():
    """Return the first available package manager name for this OS, or None."""
    for name in _MANAGERS.get(detect_os(), []):
        if shutil.which(_BINARIES[name]):
            return name
    return None


def is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def sudo_prefix(manager: str) -> list:
    """apt/dnf/pacman need root on Linux; brew and choco must not use sudo."""
    if manager in ("apt", "dnf", "pacman") and not is_root() and shutil.which("sudo"):
        return ["sudo"]
    return []
