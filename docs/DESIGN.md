# Design Document: eSim Automated Tool Manager

## 1. Problem
eSim relies on external tools (Ngspice, KiCad, GHDL, Verilator). Installing them by hand per OS,
tracking versions and updating them is error-prone. The Tool Manager automates this behind one CLI.

## 2. Goals / Non-goals
**Goals:** automatic install, version detection and minimum-version enforcement, update checks
and upgrades, cross-platform behaviour, action logging, easy extensibility.
**Non-goals (prototype):** GUI, building tools from source, auto-configuring eSim paths (planned).

## 3. Architecture
```
                    +-------------------+
   user  ---------> |   cli.py (argparse)|
                    +---------+---------+
                              |
                    +---------v---------+       +---------------+
                    |   manager.py      |<----->|  logger.py    |  ~/.esim_tool_manager/actions.log
                    |  (orchestrator)   |       +---------------+
                    +--+------+------+--+
                       |      |      |
          +------------+  +---+---+  +----------------+
          |               |       |                   |
  +-------v------+ +------v----+ +-v-----------------+ +-v-------------+
  | registry.py  | | detector  | | package_managers  | | platform_utils|
  | tools.json   | | (version) | | apt/dnf/pacman/   | | OS, pm, sudo  |
  +--------------+ +-----------+ | brew/choco        | +---------------+
                                 +-------------------+     versions.py (compare)
```

## 4. Modules
| Module | Responsibility |
|---|---|
| `tools.json` / `registry.py` | Declarative tool definitions: executables, version command + regex, minimum version, package name per package manager. Adding a tool = editing JSON. |
| `platform_utils.py` | Detects OS (Linux/macOS/Windows), picks the available package manager, decides whether `sudo` is needed. |
| `detector.py` | Finds the executable with `shutil.which`, runs its version command, extracts the version with the regex, compares with `min_version`. |
| `versions.py` | Parses messy versions (`1:7.0.11+dfsg-1`) into tuples and compares them. |
| `package_managers.py` | Builds install/update/refresh commands per manager and queries the latest available version. Pure functions, easy to unit-test. |
| `manager.py` | Orchestrates the flows below, runs commands (supports `--dry-run`), verifies results. |
| `logger.py` | Persistent log of every command, success, skip and failure. |
| `cli.py` | Subcommands: `list`, `check`, `doctor`, `install`, `update`, `log`. |

## 5. Key flows
**Install:** detect → if installed and >= min version, skip → resolve package name for the detected
package manager → (apt: refresh index) → run install (optionally pinned version) → re-detect to
verify → log result.

**Update check:** for each tool, detect installed version → ask package manager for the candidate
version → compare → report `yes / no / unknown`.

**Update:** require tool installed → run manager's upgrade command → re-detect → log.

**Doctor (dependency check):** verifies Python version, package manager presence, and that each tool
exists and satisfies its minimum version; prints actionable messages; exit code 1 on problems.

## 6. Design decisions
- **Use native package managers** instead of downloading binaries: they handle transitive
  dependencies, signatures and OS compatibility; much safer than custom downloaders.
- **Declarative registry:** tool knowledge lives in data, not code → modular, easy to extend.
- **Verify after acting:** exit code alone isn't trusted; the tool is re-detected afterwards.
- **Dry-run mode:** lets users (and reviewers) see exact commands without changing the system.
- **Standard library only:** zero install friction for eSim users.
- **Version control:** minimum versions enforced via registry; exact pinning where the package
  manager supports it (apt `pkg=ver`, dnf `pkg-ver`, choco `--version`); warning otherwise.
- **Security:** commands are passed as argument lists (no `shell=True`), preventing injection.

## 7. Planned extensions
1. **Configuration handling:** `config.json` storing resolved tool paths; generate an `env` script/
   registry entries so eSim finds tools; user overrides for custom install locations.
2. **Dependency graph:** `depends_on` field in the registry (e.g. NGHDL needs GHDL + Verilator),
   installed in topological order.
3. **Checksums/fallback downloads** for platforms where a package is unavailable.
4. **Tkinter/PyQt GUI** wrapping `ToolManager`, which already reports through an `out` callback.
5. **Choco update checks**, CI matrix testing on Ubuntu/macOS/Windows.

## 8. Testing
Unit tests for version parsing/comparison and command generation (`tests/`). End-to-end checks with
`--dry-run` and real installs on a Ubuntu VM/container.
