"""Core orchestration: install, check updates, update, doctor."""
import subprocess
import sys
from dataclasses import dataclass
from typing import Callable, List, Optional

from . import package_managers as pm
from . import pylibs
from .config import Config
from .detector import ToolStatus, detect
from .logger import get_logger
from .platform_utils import detect_os, detect_package_manager
from .registry import Tool
from .versions import is_older

log = get_logger()


@dataclass
class UpdateInfo:
    status: ToolStatus
    latest: Optional[str]

    @property
    def available(self) -> bool:
        return is_older(self.status.version, self.latest)


class ToolManager:
    def __init__(self, registry, dry_run: bool = False, out: Callable[[str], None] = print):
        self.registry = registry
        self.dry_run = dry_run
        self.out = out
        self.manager = detect_package_manager()
        self.config = Config.load()

    # ---- helpers -----------------------------------------------------
    def _run(self, cmd: List[str]) -> int:
        line = " ".join(cmd)
        if self.dry_run:
            self.out(f"  [dry-run] {line}")
            log.info("DRY-RUN %s", line)
            return 0
        self.out(f"  $ {line}")
        log.info("RUN %s", line)
        try:
            return subprocess.call(cmd)
        except OSError as exc:
            log.error("Command failed to start: %s (%s)", line, exc)
            self.out(f"  ! {exc}")
            return 127

    def _spec(self, tool: Tool) -> Optional[str]:
        if not self.manager:
            self.out(f"  ! No supported package manager found on {detect_os()}.")
            return None
        spec = tool.packages.get(self.manager)
        if not spec:
            self.out(f"  ! {tool.name}: no package defined for '{self.manager}'.")
            if tool.homepage:
                self.out(f"    Install it manually from: {tool.homepage}")
        return spec

    def _detect(self, tool: Tool) -> ToolStatus:
        return detect(tool, self.config.tool_path(tool.name))

    # ---- operations --------------------------------------------------
    def status_all(self) -> List[ToolStatus]:
        return [self._detect(t) for t in self.registry.values()]

    def install(self, tool: Tool, version: Optional[str] = None) -> bool:
        current = self._detect(tool)
        if current.meets_minimum and not version:
            self.out(f"{tool.name}: already installed ({current.version}), skipping.")
            log.info("SKIP install %s (already %s)", tool.name, current.version)
            return True
        spec = self._spec(tool)
        if not spec:
            return False
        for dep in tool.depends_on:
            dep_tool = self.registry.get(dep)
            if dep_tool and not self._detect(dep_tool).meets_minimum:
                self.out(f"{tool.name} needs {dep}; installing it first.")
                if not self.install(dep_tool):
                    self.out(f"  ✗ cannot install {tool.name}: dependency {dep} failed.")
                    return False
        if version and self.manager in ("brew", "pacman"):
            self.out(f"  ! {self.manager} cannot pin versions; installing latest instead.")
            version = None
        self.out(f"Installing {tool.name}" + (f"=={version}" if version else "") + " ...")
        refresh = pm.refresh_cmd(self.manager)
        if refresh:
            self._run(refresh)
        rc = self._run(pm.install_cmd(self.manager, spec, version))
        return self._verify(tool, rc, "install")

    def uninstall(self, tool: Tool) -> bool:
        if not self._detect(tool).installed:
            self.out(f"{tool.name}: not installed, nothing to do.")
            return True
        spec = self._spec(tool)
        if not spec:
            return False
        self.out(f"Uninstalling {tool.name} ...")
        rc = self._run(pm.uninstall_cmd(self.manager, spec))
        if self.dry_run:
            return True
        if rc == 0:
            self.out(f"  ✓ {tool.name} uninstalled")
            log.info("OK uninstall %s", tool.name)
            return True
        self.out(f"  ✗ {tool.name} uninstall failed (exit code {rc})")
        log.error("FAILED uninstall %s rc=%s", tool.name, rc)
        return False

    def check_updates(self) -> List[UpdateInfo]:
        infos = []
        for st in self.status_all():
            spec = st.tool.packages.get(self.manager or "")
            latest = pm.latest_version(self.manager, spec) if (self.manager and spec) else None
            infos.append(UpdateInfo(st, latest))
        return infos

    def update(self, tool: Tool) -> bool:
        st = self._detect(tool)
        if not st.installed:
            self.out(f"{tool.name}: not installed, use 'install' first.")
            return False
        spec = self._spec(tool)
        if not spec:
            return False
        self.out(f"Updating {tool.name} ...")
        rc = self._run(pm.update_cmd(self.manager, spec))
        return self._verify(tool, rc, "update")

    def _verify(self, tool: Tool, rc: int, action: str) -> bool:
        if self.dry_run:
            return True
        after = self._detect(tool)
        if rc == 0 and after.installed:
            self.out(f"  ✓ {tool.name} {action} OK (version {after.version or 'unknown'})")
            log.info("OK %s %s -> %s", action, tool.name, after.version)
            return True
        if rc == 0:
            self.out(f"  ! {tool.name} {action} finished, but it is not on PATH yet. Restart the "
                     f"terminal, or run: config set-path {tool.name} <full path to the executable>")
            log.warning("%s %s ok but not on PATH", action, tool.name)
            return True
        self.out(f"  ✗ {tool.name} {action} failed (exit code {rc})")
        log.error("FAILED %s %s rc=%s", action, tool.name, rc)
        return False

    def doctor(self) -> List[str]:
        """Basic environment/dependency checks. Returns list of problems."""
        problems = []
        self.out(f"OS: {detect_os()} | Python: {sys.version.split()[0]}")
        if sys.version_info < (3, 8):
            problems.append("Python >= 3.8 is required.")
        if self.manager:
            self.out(f"Package manager: {self.manager}")
        else:
            problems.append("No supported package manager (apt/dnf/pacman/brew/choco) found.")
        for st in self.status_all():
            if not st.installed:
                problems.append(f"{st.tool.name} is missing.")
            elif not st.meets_minimum:
                problems.append(f"{st.tool.name} {st.version} is older than required "
                                f"{st.tool.min_version}.")
        for st in self.status_all():
            for dep in st.tool.depends_on:
                dep_tool = self.registry.get(dep)
                if dep_tool and st.installed and not self._detect(dep_tool).meets_minimum:
                    problems.append(f"{st.tool.name} requires {dep}, which is missing or too old.")
        for lib, version in pylibs.LibraryManager(pylibs.load_libraries()).status():
            if version is None:
                problems.append(f"python library {lib.name} is missing "
                                f"(run: libs install {lib.name})")
        for p in problems:
            self.out(f"  ✗ {p}")
        if not problems:
            self.out("  ✓ Everything looks good.")
        log.info("DOCTOR problems=%d", len(problems))
        return problems
