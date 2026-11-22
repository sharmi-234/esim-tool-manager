"""Named sets of tools that can be installed or updated with one command."""
import json
from pathlib import Path
from typing import Dict, List

PROFILE_FILE = Path(__file__).with_name("profiles.json")


def load_profiles(path: Path = PROFILE_FILE) -> Dict[str, dict]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def profile_tools(name: str, registry, profiles: Dict[str, dict] = None) -> List:
    """Return the Tool objects of a profile (KeyError if the profile is unknown)."""
    profiles = profiles if profiles is not None else load_profiles()
    return [registry[t] for t in profiles[name]["tools"]]
