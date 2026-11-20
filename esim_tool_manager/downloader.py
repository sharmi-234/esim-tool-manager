"""Download official eSim installers and verify their SHA256 checksum."""
import hashlib
import json
import urllib.request
from pathlib import Path
from typing import Optional

from .logger import get_logger
from .platform_utils import detect_os

RELEASES_FILE = Path(__file__).with_name("esim_releases.json")
log = get_logger()


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def verify(path: Path, expected: str) -> bool:
    ok = sha256_file(path).lower() == expected.lower()
    log.info("VERIFY %s %s", path.name, "OK" if ok else "MISMATCH")
    return ok


def release_info(release: str, os_name: Optional[str] = None) -> dict:
    data = json.loads(RELEASES_FILE.read_text(encoding="utf-8"))["releases"]
    os_name = os_name or detect_os()
    if release not in data:
        raise KeyError(f"Unknown release {release}. Known: {', '.join(data)}")
    if os_name not in data[release]:
        raise KeyError(f"No installer for {os_name} in eSim {release}.")
    return data[release][os_name]


def download(url: str, dest: Path, out=print) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    out(f"Downloading {url}")

    urllib.request.urlretrieve(url, dest)
    log.info("DOWNLOAD %s -> %s", url, dest)
    return dest
