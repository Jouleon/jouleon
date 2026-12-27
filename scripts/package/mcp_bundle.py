#!/usr/bin/env python3
"""Packs the `jouleon` program as an MCP bundle (.mcpb) for Claude Desktop.

    scripts/package/mcp_bundle.py --version 3.12.0 --out dist/jouleon-mcp-3.12.0.mcpb \\
        --windows path/to/jouleon.exe --linux path/to/jouleon

An .mcpb file is a zip archive with a manifest.json; the format is specified in
https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md (manifest version 0.3).
One bundle holds the programs of all platforms. Only the Python standard library is used.
"""

import argparse
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "https://github.com/jouleon/jouleon"
# Paths of the programs in the bundle.
WINDOWS_PROGRAM = "server/windows-x64/jouleon.exe"
LINUX_PROGRAM = "server/linux-x64/jouleon"
ARGS = ["mcp", "--project-dir", "${user_config.project_dir}"]


def manifest(version: str, windows: bool, linux: bool) -> dict:
    """The manifest for a bundle with the programs of the given platforms."""
    # Platform of the bundle -> file in it. The first one is the default command.
    files = {}
    if windows:
        files["win32"] = WINDOWS_PROGRAM
    if linux:
        files["linux"] = LINUX_PROGRAM
    default = next(iter(files.values()))
    return {
        "manifest_version": "0.3",
        "name": "jouleon",
        "display_name": "Jouleon",
        "version": version,
        "description": "Losses, temperatures, circuit and 2D field simulation for power electronics",
        "long_description": (
            "Jouleon calculates the losses and temperatures of power electronic converters, "
            "simulates circuits that you describe in words and turns them into schematics for the "
            "Jouleon app. Everything is calculated on your computer. The server writes no "
            "files. It reads your project folder and files whose path is named in a request."
        ),
        "author": {"name": "Jouleon", "url": "https://github.com/jouleon"},
        "repository": {"type": "git", "url": f"{REPO}.git"},
        "homepage": REPO,
        "documentation": f"{REPO}/wiki/MCP-Server",
        "support": f"{REPO}/issues",
        "icon": "icon.png",
        "license": "AGPL-3.0-or-later",
        "keywords": ["power electronics", "simulation", "losses", "thermal", "circuit"],
        "server": {
            "type": "binary",
            "entry_point": default,
            "mcp_config": {
                "command": "${__dirname}/" + default,
                "args": ARGS,
                "env": {},
                "platform_overrides": {
                    platform: {"command": "${__dirname}/" + path, "args": ARGS}
                    for platform, path in files.items()
                },
            },
        },
        # The complete lists come from the running server.
        "tools": [
            {"name": "transient_simulate", "description": "Simulate a circuit over time"},
            {"name": "schematic_create", "description": "Turn a circuit into a schematic file"},
            {"name": "list_components", "description": "List the parts of the library"},
            {"name": "evaluate_project", "description": "Losses and temperatures of a project"},
        ],
        "tools_generated": True,
        "prompts_generated": True,
        "compatibility": {"platforms": list(files)},
        "user_config": {
            "project_dir": {
                "type": "directory",
                "title": "Project folder",
                "description": (
                    "Folder with your .jouleon project files. Claude can read them; "
                    "Jouleon never writes there."
                ),
                "required": True,
                "default": "${DOCUMENTS}",
            }
        },
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--version", required=True, help="product version, e.g. 3.12.0")
    p.add_argument("--out", required=True, type=Path, help="the .mcpb file to write")
    p.add_argument("--windows", type=Path, help="jouleon.exe for Windows x86-64")
    p.add_argument("--linux", type=Path, help="jouleon for Linux x86-64")
    a = p.parse_args()
    if not re.fullmatch(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?", a.version):
        p.error(f"--version is not a semantic version: {a.version!r}")
    if not (a.windows or a.linux):
        p.error("give at least one of --windows and --linux")
    m = manifest(a.version, bool(a.windows), bool(a.linux))
    files = [
        ("manifest.json", json.dumps(m, indent=2, ensure_ascii=False).encode() + b"\n", 0o644),
        ("icon.png", (ROOT / "assets/logo.png").read_bytes(), 0o644),
        ("LICENSE", (ROOT / "LICENSE").read_bytes(), 0o644),
        ("LICENSING.md", (ROOT / "LICENSING.md").read_bytes(), 0o644),
    ]
    if a.windows:
        files.append((WINDOWS_PROGRAM, a.windows.read_bytes(), 0o755))
    if a.linux:
        files.append((LINUX_PROGRAM, a.linux.read_bytes(), 0o755))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content, mode in files:
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            # Regular file with Unix permissions, so that the Linux program stays executable.
            info.create_system = 3
            info.external_attr = (0o100000 | mode) << 16
            z.writestr(info, content)
    print(f"{a.out}: {a.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
