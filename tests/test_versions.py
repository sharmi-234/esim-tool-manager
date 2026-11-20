from esim_tool_manager.versions import compare, is_older, parse_version
from esim_tool_manager.package_managers import install_cmd


def test_parse_handles_epoch_and_suffix():
    assert parse_version("1:7.0.11+dfsg-1") == (7, 0, 11)


def test_compare():
    assert compare("36", "36.0") == 0
    assert compare("7.0.1", "7.0") == 1
    assert compare("2.9", "2.10") == -1


def test_is_older():
    assert is_older("35", "36")
    assert not is_older(None, "36")


def test_install_cmd_pins_version_for_apt():
    cmd = install_cmd("apt", "ngspice", "36-1")
    assert cmd[-1] == "ngspice=36-1"


def test_brew_cask():
    assert install_cmd("brew", "cask:kicad") == ["brew", "install", "--cask", "kicad"]


def test_sha256_verify(tmp_path):
    from esim_tool_manager.downloader import sha256_file, verify
    f = tmp_path / "x.bin"
    f.write_bytes(b"hello")
    good = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    assert sha256_file(f) == good
    assert verify(f, good)
    assert not verify(f, "0" * 64)


def test_release_info_has_checksum():
    from esim_tool_manager.downloader import release_info
    assert len(release_info("2.6", "linux")["sha256"]) == 64
