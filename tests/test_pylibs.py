import json

from esim_tool_manager import pylibs
from esim_tool_manager.cli import main
from esim_tool_manager.package_managers import uninstall_cmd


def test_parse_latest():
    out = "makerchip-app (1.2.3)\nAvailable versions: 1.2.3, 1.2.2\n"
    assert pylibs.parse_latest(out) == "1.2.3"
    assert pylibs.parse_latest("") is None


def test_installed_version_known_and_unknown():
    assert pylibs.installed_version("pytest")  # pytest runs this test
    assert pylibs.installed_version("definitely-not-a-real-package-xyz") is None


def test_libraries_registry_matches_esim_installer():
    libs = pylibs.load_libraries()
    assert {"makerchip-app", "sandpiper-saas"} <= set(libs)


def test_pip_cmd_uses_python_dash_m_pip():
    cmd = pylibs.pip_cmd("update", "makerchip-app")
    assert cmd[1:5] == ["-m", "pip", "install", "--upgrade"]


def test_uninstall_commands():
    assert uninstall_cmd("winget", "KiCad.KiCad") == ["winget", "uninstall", "-e", "--id", "KiCad.KiCad"]
    assert uninstall_cmd("brew", "cask:kicad") == ["brew", "uninstall", "--cask", "kicad"]


def test_list_json(capsys):
    assert main(["list", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert {"name", "installed", "version", "path"} <= set(data[0])
    assert "ngspice" in [d["name"] for d in data]


def test_libs_dry_run_install(capsys):
    assert main(["--dry-run", "libs", "install", "makerchip-app"]) == 0
    assert "pip install makerchip-app" in capsys.readouterr().out
