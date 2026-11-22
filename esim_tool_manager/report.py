"""Status report (Markdown or HTML) of tools, libraries and problems."""
import html
import platform
import sys
from datetime import datetime
from typing import Dict, List

from . import package_managers as pm
from . import pylibs
from .logger import read_log
from .platform_utils import detect_os
from .versions import is_older


def build_report_data(mgr, include_updates: bool = True) -> Dict:
    tools, problems = [], []
    for st in mgr.status_all():
        t = st.tool
        latest = None
        spec = t.packages.get(mgr.manager or "")
        if include_updates and st.installed and mgr.manager and spec:
            latest = pm.latest_version(mgr.manager, spec)
        update = "-" if not st.installed else (
            "yes" if is_older(st.version, latest) else ("unknown" if not latest else "no"))
        tools.append({"name": t.name, "status": ("OK" if st.meets_minimum else
                      "too old" if st.installed else "not installed"),
                      "version": st.version or "-", "minimum": t.min_version,
                      "latest": latest or "-", "update": update, "path": st.path or "-"})
        if not st.installed:
            problems.append(f"{t.name} is missing.")
        elif not st.meets_minimum:
            problems.append(f"{t.name} {st.version} is older than required {t.min_version}.")
        for dep in t.depends_on:
            dep_tool = mgr.registry.get(dep)
            if dep_tool and st.installed and not mgr._detect(dep_tool).meets_minimum:
                problems.append(f"{t.name} requires {dep}, which is missing or too old.")
    libs = []
    for lib, version in pylibs.LibraryManager(pylibs.load_libraries()).status():
        latest = pylibs.latest_version(lib.name) if include_updates else None
        libs.append({"name": lib.name, "status": "OK" if version else "not installed",
                     "version": version or "-", "latest": latest or "-"})
        if not version:
            problems.append(f"python library {lib.name} is missing.")
    return {"generated": datetime.now().strftime("%Y-%m-%d %H:%M"), "os": detect_os(),
            "python": platform.python_version(), "package_manager": mgr.manager or "none",
            "tools": tools, "libraries": libs, "problems": problems,
            "recent_log": read_log(10).strip()}


def _md_table(headers: List[str], rows: List[List[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def render_markdown(d: Dict) -> str:
    tool_rows = [[t["name"], t["status"], t["version"], t["minimum"], t["latest"],
                  t["update"], t["path"]] for t in d["tools"]]
    lib_rows = [[l["name"], l["status"], l["version"], l["latest"]] for l in d["libraries"]]
    issues = "\n".join(f"- {p}" for p in d["problems"]) or "No issues found."
    return "\n\n".join([
        "# eSim Tool Manager Report",
        f"Generated: {d['generated']} | OS: {d['os']} | Python: {d['python']} | "
        f"Package manager: {d['package_manager']}",
        "## Tools", _md_table(["Tool", "Status", "Version", "Minimum", "Latest", "Update", "Path"],
                              tool_rows),
        "## Python libraries", _md_table(["Library", "Status", "Version", "Latest"], lib_rows),
        "## Issues", issues,
        "## Recent actions", "```\n" + d["recent_log"] + "\n```"]) + "\n"


def render_html(d: Dict) -> str:
    esc = html.escape

    def table(headers, rows):
        head = "".join(f"<th>{esc(h)}</th>" for h in headers)
        body = "".join("<tr>" + "".join(f"<td>{esc(str(c))}</td>" for c in r) + "</tr>"
                       for r in rows)
        return f"<table><tr>{head}</tr>{body}</table>"

    tool_rows = [[t["name"], t["status"], t["version"], t["minimum"], t["latest"],
                  t["update"], t["path"]] for t in d["tools"]]
    lib_rows = [[l["name"], l["status"], l["version"], l["latest"]] for l in d["libraries"]]
    issues = ("<ul>" + "".join(f"<li>{esc(p)}</li>" for p in d["problems"]) + "</ul>"
              if d["problems"] else "<p>No issues found.</p>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>eSim Tool Manager Report</title>
<style>body{{font-family:sans-serif;margin:2em;max-width:1000px}}
table{{border-collapse:collapse;margin:1em 0}}td,th{{border:1px solid #888;padding:4px 10px;text-align:left}}
th{{background:#eee;color:#000}}pre{{background:#f4f4f4;color:#000;padding:1em;overflow:auto}}</style></head>
<body><h1>eSim Tool Manager Report</h1>
<p>Generated: {esc(d['generated'])} | OS: {esc(d['os'])} | Python: {esc(d['python'])} |
Package manager: {esc(d['package_manager'])}</p>
<h2>Tools</h2>{table(["Tool","Status","Version","Minimum","Latest","Update","Path"], tool_rows)}
<h2>Python libraries</h2>{table(["Library","Status","Version","Latest"], lib_rows)}
<h2>Issues</h2>{issues}
<h2>Recent actions</h2><pre>{esc(d['recent_log'])}</pre></body></html>
"""
