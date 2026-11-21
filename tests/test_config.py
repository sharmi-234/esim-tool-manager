from esim_tool_manager.config import Config, build_env_script
from esim_tool_manager.registry import load_registry


def test_config_roundtrip(tmp_path):
    cfg = Config(path=tmp_path / "config.json")
    cfg.set_tool_path("ngspice", "/opt/ngspice/bin/ngspice")
    cfg.save()
    assert Config.load(tmp_path / "config.json").tool_path("ngspice") == "/opt/ngspice/bin/ngspice"


def test_config_missing_file_is_empty(tmp_path):
    assert Config.load(tmp_path / "nope.json").tool_paths == {}


def test_env_script_linux(tmp_path):
    cfg = Config({"ngspice": "/opt/ng/bin/ngspice", "ghdl": "/opt/ng/bin/ghdl"}, tmp_path / "c.json")
    name, text = build_env_script(cfg, "linux")
    assert name == "esim_env.sh"
    assert text.count("export PATH") == 1  # duplicate dirs collapsed
    assert "/opt/ng/bin" in text


def test_env_script_windows(tmp_path):
    cfg = Config({"ngspice": r"C:\Spice64\bin\ngspice.exe"}, tmp_path / "c.json")
    name, text = build_env_script(cfg, "windows")
    assert name == "esim_env.bat"
    assert 'set "PATH=C:\\Spice64\\bin;%PATH%"' in text


def test_verilator_depends_on_gcc():
    reg = load_registry()
    assert reg["verilator"].depends_on == ["gcc"]
    assert "gcc" in reg
