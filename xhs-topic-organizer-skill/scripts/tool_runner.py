#!/usr/bin/env python3
"""Locate and run the Skill-local OpenCLI and Lark CLI tools.

The module prefers dependencies installed under `.runtime/`, then falls back to tools
already available on the machine. It also normalizes mixed log/JSON command output.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Sequence


SKILL_ROOT = Path(__file__).resolve().parent.parent
RUNTIME_ROOT = SKILL_ROOT / ".runtime"


class ToolError(RuntimeError):
    """Raised when a bundled command is unavailable or returns an error."""


def _node_candidates() -> list[Path]:
    """Return ordered Node executable candidates for this machine."""
    values: list[Path] = []
    if os.environ.get("XHS_TOPIC_NODE"):
        values.append(Path(os.environ["XHS_TOPIC_NODE"]))
    path_node = shutil.which("node")
    if path_node:
        values.append(Path(path_node))
    values.extend(
        [
            RUNTIME_ROOT / "node" / "node.exe",
            RUNTIME_ROOT / "node" / "bin" / "node",
            Path.home() / ".agent-reach" / "tools" / "node-v22.23.1-win-x64" / "node.exe",
        ]
    )
    return values


def find_node(required: bool = True) -> Path | None:
    """Find a Node executable, optionally raising a helpful error."""
    for candidate in _node_candidates():
        if candidate.is_file():
            return candidate.resolve()
    if required:
        raise ToolError("未找到 Node。请先运行：python scripts/bootstrap.py install")
    return None


def _tool_js(tool: str) -> Path | None:
    """Find a JavaScript entry point for OpenCLI or Lark CLI."""
    if tool == "opencli":
        relative = Path("@jackwener/opencli/dist/src/main.js")
    elif tool == "lark":
        relative = Path("@larksuite/cli/scripts/run.js")
    else:
        raise ValueError(f"未知工具：{tool}")
    roots = [
        RUNTIME_ROOT / "npm" / "node_modules",
        Path.home() / ".agent-reach" / "tools" / "npm-global" / "node_modules",
    ]
    for root in roots:
        candidate = root / relative
        if candidate.is_file():
            return candidate.resolve()
    return None


def tool_command(tool: str) -> list[str]:
    """Build an executable command prefix for a bundled tool."""
    js = _tool_js(tool)
    if js:
        return [str(find_node()), str(js)]
    executable = shutil.which("opencli" if tool == "opencli" else "lark-cli")
    if executable:
        return [executable]
    raise ToolError(f"未找到 {tool}。请先运行：python scripts/bootstrap.py install")


def run_tool(
    tool: str,
    args: Sequence[str],
    *,
    timeout: int = 120,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run a bundled CLI and return captured UTF-8 text output."""
    env = os.environ.copy()
    env["LARKSUITE_CLI_NO_UPDATE_NOTIFIER"] = "1"
    env["LARKSUITE_CLI_NO_SKILLS_NOTIFIER"] = "1"
    process = subprocess.run(
        [*tool_command(tool), *args],
        cwd=SKILL_ROOT,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    if check and process.returncode != 0:
        message = (process.stderr or process.stdout).strip()
        raise ToolError(f"{tool} 执行失败（{process.returncode}）：{message[:1200]}")
    return process


def parse_json_output(text: str) -> Any:
    """Extract the first valid JSON value from CLI output containing log lines."""
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char not in "[{":
            continue
        try:
            value, _ = decoder.raw_decode(text[index:])
            return value
        except json.JSONDecodeError:
            continue
    raise ToolError(f"命令没有返回可解析 JSON：{text[:500]}")


def run_json(tool: str, args: Sequence[str], *, timeout: int = 120) -> Any:
    """Run a command and parse its JSON response."""
    process = run_tool(tool, args, timeout=timeout)
    return parse_json_output(process.stdout)

