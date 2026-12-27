#!/usr/bin/env python3
"""Smoke test of the packaged MCP server: a client session over stdio.

    scripts/package/smoke_mcp.py path/to/jouleon      (the program)
    scripts/package/smoke_mcp.py jouleon-mcp-X.mcpb   (the bundle: unpacked and started as its
                                                       manifest says for this platform)

It connects, creates a new schematic and simulates it. The expected value is the closed form of
the charging RC network, not a result of Jouleon. Only the Python standard library is used.
"""

import json
import math
import queue
import subprocess
import sys
import tempfile
import threading
import zipfile
from pathlib import Path

TIMEOUT_S = 60


def command(target: Path, scratch: Path) -> list[str]:
    """The command that starts the server of a program or a bundle."""
    if target.suffix != ".mcpb":
        return [str(target.resolve()), "mcp"]
    unpacked = scratch / "bundle"
    projects = scratch / "projects"
    projects.mkdir()
    with zipfile.ZipFile(target) as z:
        z.extractall(unpacked)
        for info in z.infolist():
            # extractall does not restore the permissions.
            (unpacked / info.filename).chmod((info.external_attr >> 16) & 0o777 or 0o644)
    config = json.loads((unpacked / "manifest.json").read_text(encoding="utf-8"))["server"][
        "mcp_config"
    ]
    config |= config["platform_overrides"][sys.platform]
    values = {"${__dirname}": str(unpacked), "${user_config.project_dir}": str(projects)}
    out = []
    for word in [config["command"], *config["args"]]:
        for key, value in values.items():
            word = word.replace(key, value)
        out.append(word)
    return out


class Client:
    """A minimal MCP client over the standard streams of a child process."""

    def __init__(self, argv: list[str]) -> None:
        self.process = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8"
        )
        self.lines: queue.Queue[str] = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()
        self.last_id = 0

    def _read(self) -> None:
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put("")

    def send(self, message: dict) -> None:
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.process.stdin.flush()

    def request(self, method: str, params: dict) -> dict:
        self.last_id += 1
        self.send({"id": self.last_id, "method": method, "params": params})
        while True:
            line = self.lines.get(timeout=TIMEOUT_S)
            assert line, f"the server ended before it answered {method}"
            answer = json.loads(line)
            # Anything else is a notification of the server.
            if answer.get("id") == self.last_id:
                break
        assert "result" in answer, answer
        return answer["result"]

    def tool(self, name: str, arguments: dict) -> dict:
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        assert not result.get("isError"), result
        return result["structuredContent"]


def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as scratch:
        argv = command(Path(sys.argv[1]), Path(scratch))
        print("start:", *argv)
        c = Client(argv)
        try:
            info = c.request(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "smoke", "version": "1"},
                },
            )
            assert info["serverInfo"]["name"] == "jouleon", info
            c.send({"method": "notifications/initialized"})
            tools = {t["name"] for t in c.request("tools/list", {})["tools"]}

            # 10 V through 1 kΩ into 1 µF: v(t) = 10 V · (1 - exp(-t / RC)), RC = 1 ms.
            created = c.tool(
                "schematic_create",
                {
                    "title": "RC",
                    "probes": ["out"],
                    "circuit": {
                        "elements": [
                            {"kind": "voltage_source", "name": "V1", "nodes": ["in", "0"], "v": 10},
                            {"kind": "resistor", "name": "R1", "nodes": ["in", "out"], "r": 1000},
                            {"kind": "capacitor", "name": "C1", "nodes": ["out", "0"], "c": 1e-6},
                        ]
                    },
                },
            )
            run = c.tool(
                "schematic_simulate",
                {
                    "schematic": created["schematic"],
                    "t_stop": 2e-3,
                    "dt_max": 1e-5,
                    "sample_times": [1e-3],
                },
            )
            v = run["samples"]["v_out"][0]
            expected = 10 * (1 - math.exp(-1))
            assert abs(v - expected) < 1e-3, (v, expected)
            c.process.stdin.close()
            assert c.process.wait(timeout=TIMEOUT_S) == 0
        finally:
            c.process.kill()
            c.process.wait()
    print(f"ok: {len(tools)} tools, v(1 ms) = {v:.4f} V (closed form {expected:.4f} V)")


if __name__ == "__main__":
    main()
