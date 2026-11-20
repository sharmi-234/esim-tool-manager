"""Command-line interface: python -m esim_tool_manager <command>."""
import argparse
import sys

from . import __version__
from .logger import LOG_FILE, read_log
from .manager import ToolManager
from .registry import load_registry


def _select(registry, names):
    if not names or names == ["all"]:
        return list(registry.values())
    unknown = [n for n in names if n not in registry]
    if unknown:
        sys.exit(f"Unknown tool(s): {', '.join(unknown)}. Known: {', '.join(registry)}")
    return [registry[n] for n in names]


def build_parser():
    p = argparse.ArgumentParser(prog="esim-tool-manager",
                                description="Automated tool manager for eSim dependencies.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--dry-run", action="store_true", help="show commands without running them")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="show installed tools and versions")
    sub.add_parser("check", help="check for available updates")
    sub.add_parser("doctor", help="verify environment and dependencies")
    i = sub.add_parser("install", help="install tools")
    i.add_argument("tools", nargs="*", help="tool names or 'all'")
    i.add_argument("--tool-version", help="pin a specific version (apt/dnf/choco)")
    u = sub.add_parser("update", help="update installed tools")
    u.add_argument("tools", nargs="*", help="tool names or 'all'")
    g = sub.add_parser("get-esim", help="download an official eSim installer and verify SHA256")
    g.add_argument("--release", default="2.6")
    g.add_argument("--dest", default=".", help="download directory")
    v = sub.add_parser("verify", help="verify a downloaded eSim installer against its SHA256")
    v.add_argument("file")
    v.add_argument("--release", default="2.6")
    l = sub.add_parser("log", help="show recent actions")
    l.add_argument("-n", type=int, default=20)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    registry = load_registry()
    mgr = ToolManager(registry, dry_run=args.dry_run)

    if args.command == "list":
        print(f"{'TOOL':<12}{'STATUS':<16}{'VERSION':<12}{'MIN':<8}PATH")
        for st in mgr.status_all():
            state = "not installed" if not st.installed else ("OK" if st.meets_minimum else "too old")
            print(f"{st.tool.name:<12}{state:<16}{(st.version or '-'):<12}"
                  f"{st.tool.min_version:<8}{st.path or '-'}")
        return 0

    if args.command == "check":
        print(f"{'TOOL':<12}{'INSTALLED':<12}{'LATEST':<20}UPDATE?")
        for info in mgr.check_updates():
            flag = "yes" if info.available else ("unknown" if not info.latest else "no")
            print(f"{info.status.tool.name:<12}{(info.status.version or '-'):<12}"
                  f"{(info.latest or '?'):<20}{flag}")
        return 0

    if args.command == "doctor":
        return 1 if mgr.doctor() else 0

    if args.command == "install":
        tools = _select(registry, args.tools)
        ok = all([mgr.install(t, args.tool_version) for t in tools])
        return 0 if ok else 1

    if args.command == "update":
        tools = _select(registry, args.tools)
        ok = all([mgr.update(t) for t in tools])
        return 0 if ok else 1

    if args.command in ("get-esim", "verify"):
        from pathlib import Path
        from . import downloader as dl
        try:
            info = dl.release_info(args.release)
        except KeyError as exc:
            print(exc)
            return 1
        if args.command == "get-esim":
            target = Path(args.dest) / info["url"].rsplit("/", 1)[-1]
            if args.dry_run:
                print(f"[dry-run] would download {info['url']} -> {target}")
                print(f"[dry-run] expected SHA256 {info['sha256']}")
                return 0
            dl.download(info["url"], target)
        else:
            target = Path(args.file)
        if not target.exists():
            print(f"File not found: {target}")
            return 1
        ok = dl.verify(target, info["sha256"])
        print("✓ checksum OK" if ok else "✗ checksum MISMATCH, do not use this file")
        return 0 if ok else 1

    if args.command == "log":
        print(f"# {LOG_FILE}")
        print(read_log(args.n))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
