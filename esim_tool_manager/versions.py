"""Small, dependency-free version parsing/comparison."""
import re
from typing import Optional, Tuple


def parse_version(text: str) -> Tuple[int, ...]:
    """'1:7.0.11+dfsg-1' -> (7, 0, 11); strips epoch and suffixes."""
    text = re.sub(r"^\d+:", "", text.strip())
    match = re.search(r"\d+(?:\.\d+)*", text)
    if not match:
        raise ValueError(f"No version number found in {text!r}")
    return tuple(int(p) for p in match.group(0).split("."))


def compare(a: str, b: str) -> int:
    """Return -1, 0, 1 like cmp(a, b). Missing parts count as 0."""
    pa, pb = parse_version(a), parse_version(b)
    n = max(len(pa), len(pb))
    pa += (0,) * (n - len(pa))
    pb += (0,) * (n - len(pb))
    return (pa > pb) - (pa < pb)


def is_older(current: Optional[str], other: Optional[str]) -> bool:
    return bool(current and other) and compare(current, other) < 0
