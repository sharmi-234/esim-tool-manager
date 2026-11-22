# eSim Automated Tool Manager

A Python CLI that installs, version-checks and updates the external tools eSim depends on
(Ngspice, KiCad, GHDL, Verilator) using the system's native package manager.
Uses **only the Python standard library**.

**Requirements covered:** (1) Installation + version control, (2) Update system, (3) Configuration
handling, (4) Dependency checker, (5) CLI with tool/version listing and an action log.

**Extras:** Windows (winget) and Linux (apt/dnf/pacman) support, Python-library management (pip), `uninstall`,
`--dry-run`, `list --json`, install profiles, a Markdown/HTML status `report`, and download + SHA256
verification of official eSim installers.

## Requirements
- Python 3.8+
- Linux (apt / dnf / pacman), macOS (Homebrew) or Windows (winget, or Chocolatey as fallback)
- `pip install pytest` only if you want to run the tests

## Run
```bash
git clone <your-repo-url> && cd esim-tool-manager

python3 -m esim_tool_manager list                 # installed tools, versions, status
python3 -m esim_tool_manager doctor               # environment / dependency check
python3 -m esim_tool_manager check                # which tools have updates
python3 -m esim_tool_manager --dry-run install all   # preview, changes nothing
python3 -m esim_tool_manager install ngspice      # real install (asks sudo on Linux)
python3 -m esim_tool_manager install ghdl --tool-version 3.0.0+dfsg-3   # pin a version (apt/dnf/choco)
python3 -m esim_tool_manager update all           # upgrade installed tools
python3 -m esim_tool_manager log -n 30            # recent actions
```
On Windows the tool uses **winget** (built in to Windows 10/11), or Chocolatey if winget is missing.
Not every tool has a winget package yet; the tool says so clearly. Tools installed to a folder that is not on PATH
(e.g. KiCad) can be registered with `config set-path`.

## Test
```bash
python3 -m pytest -q
```
Safe manual test: `--dry-run install all` then `log`.

## Adding a new tool
Add an entry in `esim_tool_manager/tools.json` (command, version regex, minimum version,
package name per package manager). No code change needed. Prefix `cask:` for Homebrew casks.

## Log file
`~/.esim_tool_manager/actions.log` (config is stored next to it). Set the `ESIM_TOOL_MANAGER_HOME`
environment variable to use another folder; the unit tests do this so they never touch your real log.

## Tested on
| Environment | What was verified |
|---|---|
| Ubuntu 24.04 (GitHub Codespaces, Python 3.14) | Real run: `doctor` (apt detected), `install ngspice` (installed Ngspice 42 and verified the version), `list`, `update ngspice`, `check` |
| Windows 11 (Python 3.12) | `doctor` (winget detected), `list`, `--dry-run install` (winget commands generated, manual-install hint shown when no package exists), `config`, all 18 unit tests pass |

Not yet tested: a real install on Windows through winget, macOS (Homebrew), dnf and pacman
(their command builders are unit-tested only).

## Limitations (prototype)
- Update checks implemented for apt, dnf, pacman, brew, winget (not choco yet).
- winget package IDs are filled in only where verified (KiCad.KiCad, ghdl.ghdl.ucrt64.mcode). Ngspice and Verilator
  have no winget package; the tool prints the official download link instead.
- Version pinning not possible with brew/pacman (falls back to latest, with a warning).
- Configuration handling writes a PATH script; it does not edit eSim's own settings files yet.

## Download + verify official eSim installer (uses data from esim.fossee.in/downloads)
```bash
python3 -m esim_tool_manager --dry-run get-esim          # preview
python3 -m esim_tool_manager get-esim --release 2.6 --dest ~/Downloads
python3 -m esim_tool_manager verify ~/Downloads/eSim-2.6.zip
```
SHA256 checksums come from `esim_tool_manager/esim_releases.json` (copied from the official downloads page).

## Configuration handling (Requirement 3)
```bash
python3 -m esim_tool_manager config detect              # find installed tools, save their paths
python3 -m esim_tool_manager config set-path ngspice "C:\\Spice64\\bin\\ngspice.exe"   # custom location
python3 -m esim_tool_manager config show                # view saved settings
python3 -m esim_tool_manager config export-env          # creates esim_env.bat (Windows) / esim_env.sh (Linux/macOS)
```
Saved paths override PATH lookup. Run the generated script so eSim sees the tools.
Settings live in `~/.esim_tool_manager/config.json`.

## Dependency checker (Requirement 4)
Tools can declare `depends_on` in `tools.json` (e.g. Verilator needs a C++ compiler `gcc`).
`install verilator` installs missing dependencies first; `doctor` reports missing or outdated ones.

## Python libraries (pip) and extra commands
The eSim installer also pip-installs `makerchip-app` and `sandpiper-saas`, so the manager handles them too
(it calls `python -m pip`, which also works where `pip.exe` is blocked by policy).
```bash
python3 -m esim_tool_manager libs list                  # installed Python libraries and versions
python3 -m esim_tool_manager libs check                 # compare with the latest version on PyPI
python3 -m esim_tool_manager libs install               # install all (or name one: libs install sandpiper-saas)
python3 -m esim_tool_manager libs update
python3 -m esim_tool_manager libs uninstall sandpiper-saas
python3 -m esim_tool_manager uninstall ngspice          # uninstall a tool (name required, safe by design)
python3 -m esim_tool_manager list --json                # machine-readable status
```
`doctor` now also reports missing Python libraries. Add libraries in `esim_tool_manager/libraries.json`.

## Profiles and status report
```bash
python3 -m esim_tool_manager profiles                         # esim-core, minimal, digital
python3 -m esim_tool_manager install --profile esim-core      # install a whole set with one command
python3 -m esim_tool_manager update --profile esim-core
python3 -m esim_tool_manager report                           # Markdown report on screen
python3 -m esim_tool_manager report --format html --output report.html
python3 -m esim_tool_manager report --no-updates              # faster: skips update lookups
```
Profiles live in `esim_tool_manager/profiles.json`. The report lists tools, versions, available updates,
Python libraries, problems and recent log lines, ready to attach to a bug report.
