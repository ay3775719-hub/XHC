#!/usr/bin/env python3
"""Install and diagnose the self-contained runtime used by this Skill.

The installer uses only Python's standard library. It reuses a suitable local Node when
available, otherwise downloads a verified portable Node archive, then installs pinned
OpenCLI and Lark CLI packages below `.runtime/`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from tool_runner import RUNTIME_ROOT, SKILL_ROOT, ToolError, find_node, run_tool


NODE_VERSION = "22.23.1"
OPENCLI_VERSION = "1.8.6"
LARK_VERSION = "1.0.70"


def _platform_tag() -> tuple[str, str]:
    """Return Node distribution OS and architecture tags."""
    system = platform.system().lower()
    machine = platform.machine().lower()
    os_tag = {"windows": "win", "darwin": "darwin", "linux": "linux"}.get(system)
    arch_tag = "arm64" if machine in {"arm64", "aarch64"} else "x64"
    if not os_tag:
        raise RuntimeError(f"暂不支持自动下载 Node：{platform.system()}")
    return os_tag, arch_tag


def _download(url: str, destination: Path) -> None:
    """Download a URL to a local file with a browser-like user agent."""
    request = urllib.request.Request(url, headers={"User-Agent": "xhs-topic-organizer-skill/3.0"})
    with urllib.request.urlopen(request, timeout=60) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)


def _verified_node_archive(temp_dir: Path) -> Path:
    """Download a Node archive and verify it against the official SHA256 list."""
    os_tag, arch_tag = _platform_tag()
    extension = "zip" if os_tag == "win" else "tar.xz"
    filename = f"node-v{NODE_VERSION}-{os_tag}-{arch_tag}.{extension}"
    base_url = f"https://nodejs.org/dist/v{NODE_VERSION}"
    checksum_file = temp_dir / "SHASUMS256.txt"
    archive = temp_dir / filename
    _download(f"{base_url}/SHASUMS256.txt", checksum_file)
    _download(f"{base_url}/{filename}", archive)
    expected = None
    for line in checksum_file.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == filename:
            expected = parts[0]
            break
    if not expected:
        raise RuntimeError(f"官方校验文件中没有 {filename}")
    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError("Node 下载文件 SHA256 校验失败，已停止安装")
    return archive


def _install_portable_node() -> Path:
    """Install verified portable Node below the Skill runtime directory."""
    node_dir = RUNTIME_ROOT / "node"
    if node_dir.exists():
        shutil.rmtree(node_dir)
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="xhs-topic-node-") as raw_temp:
        temp_dir = Path(raw_temp)
        archive = _verified_node_archive(temp_dir)
        unpacked = temp_dir / "unpacked"
        unpacked.mkdir()
        if archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as bundle:
                bundle.extractall(unpacked)
        else:
            with tarfile.open(archive, mode="r:xz") as bundle:
                root = unpacked.resolve()
                for member in bundle.getmembers():
                    target = (unpacked / member.name).resolve()
                    if root != target and root not in target.parents:
                        raise RuntimeError("Node 压缩包包含不安全路径")
                bundle.extractall(unpacked)
        roots = [item for item in unpacked.iterdir() if item.is_dir()]
        if len(roots) != 1:
            raise RuntimeError("Node 压缩包目录结构异常")
        shutil.move(str(roots[0]), str(node_dir))
    node = node_dir / ("node.exe" if os.name == "nt" else "bin/node")
    if not node.is_file():
        raise RuntimeError("Node 安装完成但找不到可执行文件")
    if os.name != "nt":
        node.chmod(node.stat().st_mode | 0o111)
    return node


def _npm_cli(node: Path) -> Path:
    """Locate npm-cli.js next to a Node installation."""
    candidates = [
        node.parent / "node_modules" / "npm" / "bin" / "npm-cli.js",
        node.parent.parent / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    npm = shutil.which("npm")
    if npm:
        raise RuntimeError("发现系统 npm 但无法可靠定位 npm-cli.js；请使用带 npm 的 Node 发行版")
    raise RuntimeError("找不到 npm-cli.js")


def _runtime_versions_match() -> bool:
    """Return true when both pinned npm packages are already installed locally."""
    expected = {
        RUNTIME_ROOT / "npm" / "node_modules" / "@jackwener" / "opencli" / "package.json": OPENCLI_VERSION,
        RUNTIME_ROOT / "npm" / "node_modules" / "@larksuite" / "cli" / "package.json": LARK_VERSION,
    }
    for path, version in expected.items():
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("version") != version:
                return False
        except (OSError, json.JSONDecodeError):
            return False
    return True


def install(_: argparse.Namespace) -> int:
    """Install pinned JavaScript tools into the Skill-local runtime."""
    if _runtime_versions_match():
        print(json.dumps({"installed": True, "reused": True, "runtime": str(RUNTIME_ROOT)}, ensure_ascii=False, indent=2), flush=True)
        return doctor(argparse.Namespace())
    node = find_node(required=False)
    if node:
        version = subprocess.run([str(node), "--version"], capture_output=True, text=True, check=False).stdout.strip()
        try:
            major = int(version.lstrip("v").split(".", 1)[0])
        except (ValueError, IndexError):
            major = 0
        if major < 20:
            node = None
    node = node or _install_portable_node()
    npm_cli = _npm_cli(node)
    prefix = RUNTIME_ROOT / "npm"
    prefix.mkdir(parents=True, exist_ok=True)
    command = [
        str(node),
        str(npm_cli),
        "install",
        "--prefix",
        str(prefix),
        "--omit=dev",
        "--no-audit",
        "--no-fund",
        f"@jackwener/opencli@{OPENCLI_VERSION}",
        f"@larksuite/cli@{LARK_VERSION}",
    ]
    print("正在安装 Skill 本地运行时，飞书 CLI 首次下载可能需要几分钟...", flush=True)
    process = subprocess.run(
        command,
        cwd=SKILL_ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    if process.returncode != 0:
        raise RuntimeError(f"npm 安装失败，退出码 {process.returncode}")
    print(json.dumps({"installed": True, "runtime": str(RUNTIME_ROOT)}, ensure_ascii=False, indent=2))
    return doctor(argparse.Namespace())


def _probe(tool: str, args: list[str], timeout: int = 20) -> dict[str, Any]:
    """Run a non-mutating diagnostic command and normalize its status."""
    try:
        process = run_tool(tool, args, timeout=timeout, check=False)
        text = (process.stdout + "\n" + process.stderr).strip()
        return {"installed": True, "ok": process.returncode == 0, "message": text[:1000]}
    except (ToolError, OSError, subprocess.TimeoutExpired) as exc:
        return {"installed": False, "ok": False, "message": str(exc)}


def doctor(_: argparse.Namespace) -> int:
    """Report runtime, browser bridge, and Feishu authorization readiness."""
    node = find_node(required=False)
    opencli = _probe("opencli", ["doctor"]) if node else {"installed": False, "ok": False}
    lark = _probe("lark", ["whoami"]) if node else {"installed": False, "ok": False}
    runtime_ready = bool(node and opencli.get("installed") and lark.get("installed"))
    browser_message = str(opencli.get("message", ""))
    lark_message = str(lark.get("message", ""))
    browser_ready = bool(opencli.get("ok") and "[FAIL]" not in browser_message and "AUTH_REQUIRED" not in browser_message)
    feishu_ready = bool(lark.get("ok") and '"available": true' in lark_message and "needs_refresh" not in lark_message)
    report = {
        "ready": runtime_ready and browser_ready and feishu_ready,
        "runtime_ready": runtime_ready,
        "browser_ready": browser_ready,
        "feishu_ready": feishu_ready,
        "node": str(node) if node else None,
        "opencli": opencli,
        "lark": lark,
        "notes": [
            "OpenCLI installed 但 doctor 不通过时，请在 Chrome 连接 Browser Bridge。",
            "Lark installed 但 whoami 不通过时，请完成当前使用者自己的飞书授权。",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if runtime_ready else 1


def build_parser() -> argparse.ArgumentParser:
    """Create the bootstrap command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("install", help="安装 Skill 本地运行时").set_defaults(func=install)
    commands.add_parser("doctor", help="检查运行时、浏览器和飞书授权").set_defaults(func=doctor)
    return parser


def main() -> int:
    """Run the selected bootstrap command with concise errors."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = build_parser().parse_args()
        return args.func(args)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
