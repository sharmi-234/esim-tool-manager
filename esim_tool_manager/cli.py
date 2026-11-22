"""Command-line interface: python -m esim_tool_manager <command>."""
import argparse
import json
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


def _tools_for(registry, args):
    """Tools chosen by --profile (if given) or by name."""
    profile = getattr(args, "profile", None)
    if profile:
        from .profiles import load_profiles, profile_tools
        profiles = load_profiles()
        if profile not in profiles:
            sys.exit(f"Unknown profile: {profile}. Known: {', '.join(profiles)}")
        return profile_tools(profile, registry, profiles)
    return _select(registry, args.tools)


def build_parser():
    p = argparse.ArgumentParser(prog="esim-tool-manager",
                                description="Automated tool manager for eSim dependencies.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--dry-run", action="store_true", help="show commands without running them")
    sub = p.add_subparsers(dest="command", required=True)
    ls = sub.add_parser("list", help="show installed tools and versions")
    ls.add_argument("--json", action="store_true", help="machine-readable output")
    sub.add_parser("check", help="check for available updates")
    sub.add_parser("doctor", help="verify environment and dependencies")
    i = sub.add_parser("install", help="install tools")
    i.add_argument("tools", nargs="*", help="tool names or 'all'")
    i.add_argument("--tool-version", help="pin a specific version (apt/dnf/winget/choco)")
    i.add_argument("--profile", help="install a named set of tools (see 'profiles')")
    un = sub.add_parser("uninstall", help="uninstall tools (names required)")
    un.add_argument("tools", nargs="+")
    u = sub.add_parser("update", help="update installed tools")
    u.add_argument("tools", nargs="*", help="tool names or 'all'")
    u.add_argument("--profile", help="update a named set of tools (see 'profiles')")
    g = sub.add_parser("get-esim", help="download an official eSim installer and verify SHA256")
    g.add_argument("--release", default="2.6")
    g.add_argument("--dest", default=".", help="download directory")
    v = sub.add_parser("verify", help="verify a downloaded eSim installer against its SHA256")
    v.add_argument("file")
    v.add_argument("--release", default="2.6")
    sub.add_parser("profiles", help="list the available tool profiles")
    rp = sub.add_parser("report", help="generate a status report (Markdown or HTML)")
    rp.add_argument("--format", choices=["md", "html"], default="md")
    rp.add_argument("--output", help="write the report to this file instead of printing it")
    rp.add_argument("--no-updates", action="store_true", help="skip the (slower) update lookups")
    lb = sub.add_parser("libs", help="manage Python libraries used by eSim (pip)")
    lsub = lb.add_subparsers(dest="libs_cmd", required=True)
    lsub.add_parser("list", help="show Python libraries and versions")
    lsub.add_parser("check", help="check Python libraries for updates")
    for action in ("install", "update"):
        sp_ = lsub.add_parser(action, help=f"{action} Python libraries")
        sp_.add_argument("names", nargs="*")
    ul = lsub.add_parser("uninstall", help="uninstall Python libraries (names required)")
    ul.add_argument("names", nargs="+")
    c = sub.add_parser("config", help="manage tool paths and environment settings")
    csub = c.add_subparsers(dest="config_cmd", required=True)
    csub.add_parser("show", help="show saved configuration")
    csub.add_parser("detect", help="detect installed tools and save their paths")
    sp = csub.add_parser("set-path", help="set a custom executable path for a tool")
    sp.add_argument("tool")
    sp.add_argument("path")
    csub.add_parser("export-env", help="generate a script that adds tool folders to PATH")
    l = sub.add_parser("log", help="show recent actions")
    l.add_argument("-n", type=int, default=20)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    registry = load_registry()
    mgr = ToolManager(registry, dry_run=args.dry_run)

    if args.command == "list" and args.json:
        print(json.dumps([{"name": st.tool.name, "installed": st.installed,
                           "version": st.version, "path": st.path,
                           "min_version": st.tool.min_version,
                           "meets_minimum": st.meets_minimum}
                          for st in mgr.status_all()], indent=2))
        return 0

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
        tools = _tools_for(registry, args)
        ok = all([mgr.install(t, args.tool_version) for t in tools])
        return 0 if ok else 1

    if args.command == "update":
        tools = _tools_for(registry, args)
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

    if args.command == "profiles":
        from .profiles import load_profiles
        for name, spec in load_profiles().items():
            print(f"{name:<12}{', '.join(spec['tools']):<40}{spec['description']}")
        return 0

    if args.command == "report":
        from pathlib import Path
        from . import report as rp_mod
        data = rp_mod.build_report_data(mgr, include_updates=not args.no_updates)
        text = rp_mod.render_html(data) if args.format == "html" else rp_mod.render_markdown(data)
        if args.output:
            Path(args.output).write_text(text, encoding="utf-8")
            print(f"Report written: {args.output}")
        else:
            print(text)
        return 0

    if args.command == "uninstall":
        tools = _tools_for(registry, args)
        return 0 if all([mgr.uninstall(t) for t in tools]) else 1

    if args.command == "libs":
        from . import pylibs
        libs = pylibs.load_libraries()
        lm = pylibs.LibraryManager(libs, dry_run=args.dry_run)
        if args.libs_cmd == "list":
            print(f"{'LIBRARY':<18}{'STATUS':<16}VERSION")
            for lib, ver in lm.status():
                print(f"{lib.name:<18}{('OK' if ver else 'not installed'):<16}{ver or '-'}")
            return 0
        if args.libs_cmd == "check":
            from .versions import is_older
            print(f"{'LIBRARY':<18}{'INSTALLED':<12}{'LATEST':<12}UPDATE?")
            for lib, ver in lm.status():
                latest = pylibs.latest_version(lib.name)
                if not ver:
                    flag = "not installed"
                elif is_older(ver, latest):
                    flag = "yes"
                else:
                    flag = "unknown" if not latest else "no"
                print(f"{lib.name:<18}{(ver or '-'):<12}{(latest or '?'):<12}{flag}")
            return 0
        names = args.names or list(libs)
        unknown = [n for n in names if n not in libs]
        if unknown:
            sys.exit(f"Unknown librar(ies): {', '.join(unknown)}. Known: {', '.join(libs)}")
        return 0 if all([lm.act(libs[n], args.libs_cmd) for n in names]) else 1

    if args.command == "config":
        from pathlib import Path
        from . import config as cfgmod
        cfg = mgr.config
        if args.config_cmd == "show":
            print(f"# {cfg.path}")
            if not cfg.tool_paths:
                print("(no tool paths saved; run 'config detect')")
            for name, path in cfg.tool_paths.items():
                print(f"{name:<12}{path}")
        elif args.config_cmd == "detect":
            count = 0
            for st in mgr.status_all():
                if st.installed and st.path:
                    cfg.set_tool_path(st.tool.name, st.path)
                    print(f"saved {st.tool.name} -> {st.path}")
                    count += 1
            cfg.save()
            print(f"{count} tool path(s) saved.")
        elif args.config_cmd == "set-path":
            if args.tool not in registry:
                sys.exit(f"Unknown tool: {args.tool}. Known: {', '.join(registry)}")
            if not Path(args.path).is_file():
                print(f"File not found: {args.path}")
                return 1
            cfg.set_tool_path(args.tool, args.path)
            cfg.save()
            print(f"{args.tool} -> {args.path}")
        elif args.config_cmd == "export-env":
            target = cfgmod.write_env_script(cfg)
            print(f"Environment script written: {target}")
            hint = f"call {target}" if target.suffix == ".bat" else f"source {target}"
            print(f"Activate it with: {hint}")
        return 0

    if args.command == "log":
        print(f"# {LOG_FILE}")
        print(read_log(args.n))
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
