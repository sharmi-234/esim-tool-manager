from esim_tool_manager import platform_utils
from esim_tool_manager.package_managers import install_cmd, update_cmd


def test_winget_install_and_pin():
    cmd = install_cmd("winget", "KiCad.KiCad", "10.0.5")
    assert cmd[:5] == ["winget", "install", "-e", "--id", "KiCad.KiCad"]
    assert "--accept-package-agreements" in cmd
    assert cmd[-2:] == ["--version", "10.0.5"]


def test_winget_update():
    assert update_cmd("winget", "KiCad.KiCad")[:2] == ["winget", "upgrade"]


def test_windows_prefers_winget(monkeypatch):
    monkeypatch.setattr(platform_utils, "detect_os", lambda: "windows")
    monkeypatch.setattr(platform_utils.shutil, "which", lambda b: "C:/x/" + b)
    assert platform_utils.detect_package_manager() == "winget"


def test_windows_falls_back_to_choco(monkeypatch):
    monkeypatch.setattr(platform_utils, "detect_os", lambda: "windows")
    monkeypatch.setattr(platform_utils.shutil, "which",
                        lambda b: "C:/x/choco" if b == "choco" else None)
    assert platform_utils.detect_package_manager() == "choco"


def test_ghdl_has_verified_winget_id():
    from esim_tool_manager.registry import load_registry
    assert load_registry()["ghdl"].packages["winget"] == "ghdl.ghdl.ucrt64.mcode"


def test_no_package_prints_manual_hint_and_skips_dependencies(tmp_path):
    from esim_tool_manager.config import Config
    from esim_tool_manager.manager import ToolManager
    from esim_tool_manager.registry import load_registry
    reg = load_registry()
    reg["verilator"].commands = ["definitely-not-installed"]
    lines = []
    m = ToolManager(reg, dry_run=True, out=lines.append)
    m.manager = "winget"
    m.config = Config(path=tmp_path / "c.json")
    assert m.install(reg["verilator"]) is False
    text = "\n".join(lines)
    assert "no package defined" in text and "https://verilator.org" in text
    assert "needs gcc" not in text   # did not waste time on dependencies
