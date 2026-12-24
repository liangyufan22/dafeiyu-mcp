"""Minimal stdio MCP (Model Context Protocol) JSON-RPC client + demo server."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

SERVER = r"""
import json, sys
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    try:
        req = json.loads(line)
    except Exception:
        continue
    rid = req.get("id")
    method = req.get("method")
    if method == "initialize":
        result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "demo-mcp", "version": "0.1.0"}}
    elif method == "notifications/initialized":
        continue
    elif method == "tools/list":
        result = {"tools": [{"name": "echo", "description": "Echo text back", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}]}
    elif method == "tools/call":
        args = (req.get("params") or {}).get("arguments") or {}
        result = {"content": [{"type": "text", "text": "echo: " + str(args.get("text", ""))}]}
    else:
        result = None
    if rid is not None:
        print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}, ensure_ascii=False), flush=True)
"""


class MCPClient:
    def __init__(self, command: str, args: list[str] | None = None, timeout: float = 10.0):
        self.command = command
        self.args = list(args or [])
        self.timeout = timeout
        self.proc: subprocess.Popen | None = None
        self._id = 0

    def __enter__(self) -> "MCPClient":
        self.start()
        return self

    def __exit__(self, *exc):
        self.close()

    def start(self) -> None:
        self.proc = subprocess.Popen([self.command, *self.args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1)
        self.request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                    "clientInfo": {"name": "dafeiyu-mcp", "version": "0.1.0"}})
        self._notify("notifications/initialized")

    def _notify(self, method: str) -> None:
        assert self.proc and self.proc.stdin
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.proc.stdin.flush()

    def request(self, method: str, params: dict | None = None) -> dict:
        if not self.proc or not self.proc.stdin or not self.proc.stdout:
            raise RuntimeError("client not started")
        self._id += 1
        rid = self._id
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("server closed stdout")
        msg = json.loads(line)
        if "error" in msg:
            raise RuntimeError(str(msg["error"]))
        return msg.get("result", {})

    def list_tools(self) -> list[dict]:
        return self.request("tools/list").get("tools", [])

    def call_tool(self, name: str, arguments: dict) -> dict:
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self) -> None:
        if self.proc:
            try:
                if self.proc.stdin:
                    self.proc.stdin.close()
                self.proc.terminate()
                self.proc.wait(timeout=2)
            except Exception:
                self.proc.kill()
            self.proc = None


def demo() -> None:
    with MCPClient(sys.executable, ["-u", "-c", SERVER]) as c:
        print("tools:", [t["name"] for t in c.list_tools()])
        print("call:", c.call_tool("echo", {"text": "大肥鱼"}))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="dafeiyu minimal MCP client")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("demo")
    l = sub.add_parser("list"); l.add_argument("command"); l.add_argument("args", nargs="*")
    args = ap.parse_args(argv)
    if args.cmd == "list":
        with MCPClient(args.command, args.args) as c:
            for t in c.list_tools():
                print(t["name"], "-", t.get("description", ""))
    else:
        demo()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
