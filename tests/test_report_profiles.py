import pytest

from esim_tool_manager.cli import main
from esim_tool_manager.profiles import load_profiles
from esim_tool_manager.registry import load_registry


def test_every_profile_tool_exists_in_registry():
    reg = load_registry()
    for name, spec in load_profiles().items():
        assert spec["tools"], name
        assert all(t in reg for t in spec["tools"]), name


def test_profiles_command(capsys):
    assert main(["profiles"]) == 0
    assert "esim-core" in capsys.readouterr().out


def test_install_profile_dry_run(capsys):
    assert main(["--dry-run", "install", "--profile", "minimal"]) in (0, 1)
    assert "ngspice" in capsys.readouterr().out


def test_unknown_profile_exits():
    with pytest.raises(SystemExit):
        main(["install", "--profile", "does-not-exist"])


def test_report_markdown(capsys):
    assert main(["report", "--no-updates"]) == 0
    out = capsys.readouterr().out
    assert "# eSim Tool Manager Report" in out and "| ngspice |" in out


def test_report_html_to_file(tmp_path, capsys):
    target = tmp_path / "report.html"
    assert main(["report", "--format", "html", "--no-updates", "--output", str(target)]) == 0
    text = target.read_text(encoding="utf-8")
    assert "<table>" in text and "ngspice" in text
