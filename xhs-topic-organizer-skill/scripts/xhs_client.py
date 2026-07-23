#!/usr/bin/env python3
"""Low-frequency Xiaohongshu search, detail, and cover client.

The client calls the Skill-local OpenCLI runtime, preserves full xsec_token URLs, and
stops on login, captcha, or safety pages. It performs read-only public-content access.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tool_runner import ToolError, parse_json_output, run_json, run_tool


STATE_DIR = Path.home() / ".xhs-topic-organizer"
RATE_FILE = STATE_DIR / "rate-state.json"
DEFAULT_INTERVAL = 3.0
SECURITY_MARKERS = (
    "安全限制",
    "安全验证",
    "请求太频繁",
    "访问频繁",
    "captcha",
    "verify",
    "300011",
    "300013",
    "AUTH_REQUIRED",
    "login required",
)


def _rate_limit(interval: float) -> None:
    """Enforce a persistent minimum interval between Xiaohongshu reads."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    last = 0.0
    if RATE_FILE.is_file():
        try:
            last = float(json.loads(RATE_FILE.read_text(encoding="utf-8")).get("last_request", 0))
        except (OSError, ValueError, json.JSONDecodeError):
            last = 0.0
    remaining = interval - (time.time() - last)
    if remaining > 0:
        time.sleep(remaining)
    RATE_FILE.write_text(
        json.dumps({"last_request": time.time(), "updated_at": datetime.now(timezone.utc).isoformat()}),
        encoding="utf-8",
    )


def _opencli_args(profile: str | None, *args: str) -> list[str]:
    """Build OpenCLI arguments with an optional Browser Bridge profile."""
    return (["--profile", profile] if profile else []) + list(args)


def _security_check(text: str) -> None:
    """Stop immediately when a platform security or authentication page appears."""
    lowered = text.casefold()
    if any(marker.casefold() in lowered for marker in SECURITY_MARKERS):
        raise ToolError("小红书要求登录或安全验证。已停止访问，请在 Chrome 手动完成后再继续。")


def _write_json(value: Any, output: str | None) -> None:
    """Write JSON to a file or stdout."""
    rendered = json.dumps(value, ensure_ascii=False, indent=2)
    if output:
        path = Path(output).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered + "\n", encoding="utf-8")
        print(path)
    else:
        print(rendered)


def doctor(args: argparse.Namespace) -> int:
    """Check OpenCLI and list Browser Bridge profiles."""
    process = run_tool("opencli", ["doctor"], timeout=30, check=False)
    text = (process.stdout + "\n" + process.stderr).strip()
    _security_check(text)
    profiles = run_tool("opencli", ["profile", "list"], timeout=20, check=False)
    print(json.dumps({"doctor_exit": process.returncode, "doctor": text, "profiles": profiles.stdout.strip()}, ensure_ascii=False, indent=2))
    return 0 if process.returncode == 0 else 1


def search(args: argparse.Namespace) -> int:
    """Search Xiaohongshu and save structured results."""
    _rate_limit(args.interval)
    command = _opencli_args(args.profile, "xiaohongshu", "search", args.query, "-f", "json")
    process = run_tool("opencli", command, timeout=args.timeout, check=False)
    raw = process.stdout + "\n" + process.stderr
    _security_check(raw)
    if process.returncode != 0:
        raise ToolError(raw.strip())
    _write_json(parse_json_output(process.stdout), args.output)
    return 0


def note(args: argparse.Namespace) -> int:
    """Read one detail page using its full search-result URL."""
    if "xsec_token=" not in args.url:
        raise ValueError("详情链接必须保留搜索结果中的 xsec_token，不能只传裸 note_id")
    _rate_limit(args.interval)
    command = _opencli_args(args.profile, "xiaohongshu", "note", args.url, "-f", "json")
    process = run_tool("opencli", command, timeout=args.timeout, check=False)
    raw = process.stdout + "\n" + process.stderr
    _security_check(raw)
    if process.returncode != 0:
        raise ToolError(raw.strip())
    _write_json(parse_json_output(process.stdout), args.output)
    return 0


def cover(args: argparse.Namespace) -> int:
    """Open a detail page, select its largest content image, and download it."""
    _rate_limit(args.interval)
    session = f"xhs_cover_{uuid.uuid4().hex[:10]}"
    prefix = _opencli_args(args.profile, "browser", session)
    try:
        opened = run_tool("opencli", [*prefix, "open", args.url, "--window", "background"], timeout=args.timeout, check=False)
        _security_check(opened.stdout + "\n" + opened.stderr)
        if opened.returncode != 0:
            raise ToolError((opened.stderr or opened.stdout).strip())
        time.sleep(args.page_wait)
        expression = """(()=>{
          const cleanBg=value=>{
            const match=String(value||'').match(/^url\\(["']?(.*?)["']?\\)$/);
            return match?match[1]:'';
          };
          const valid=src=>src&&!src.startsWith('data:')&&!src.includes('avatar')&&
            (src.includes('xhscdn')||src.includes('sns-webpic'));
          const roots=[
            ...document.querySelectorAll('.media-container,.note-slider,.swiper-container,.xgplayer-poster')
          ];
          const candidates=[];
          for(const root of roots){
            const bg=cleanBg(getComputedStyle(root).backgroundImage);
            if(valid(bg)) candidates.push({src:bg,w:root.clientWidth||0,h:root.clientHeight||0,priority:3});
            for(const el of root.querySelectorAll('*')){
              const childBg=cleanBg(getComputedStyle(el).backgroundImage);
              if(valid(childBg)) candidates.push({src:childBg,w:el.clientWidth||0,h:el.clientHeight||0,priority:3});
            }
            for(const img of root.querySelectorAll('img')){
              const src=img.currentSrc||img.src;
              if(valid(src)) candidates.push({src,w:img.naturalWidth,h:img.naturalHeight,priority:4});
            }
          }
          for(const img of document.images){
            if(img.closest('.comment-picture,[class*="comment"]')) continue;
            const src=img.currentSrc||img.src;
            if(valid(src)&&img.naturalWidth>=500&&img.naturalHeight>=500){
              candidates.push({src,w:img.naturalWidth,h:img.naturalHeight,priority:1});
            }
          }
          return candidates
            .filter(x=>x.src)
            .sort((a,b)=>(b.priority-a.priority)||((b.w*b.h)-(a.w*a.h)))[0]||null;
        })()"""
        evaluated = run_tool("opencli", [*prefix, "eval", expression, "--window", "background"], timeout=30, check=False)
        raw = evaluated.stdout + "\n" + evaluated.stderr
        _security_check(raw)
        image = parse_json_output(evaluated.stdout)
        if not isinstance(image, dict) or not image.get("src"):
            raise ToolError("详情页没有找到可下载的正文封面")
        output = Path(args.output).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(
            str(image["src"]),
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.xiaohongshu.com/"},
        )
        with urllib.request.urlopen(request, timeout=45) as response, output.open("wb") as target:
            target.write(response.read())
        print(json.dumps({"file": str(output), "source_url": image["src"], "width": image.get("w"), "height": image.get("h")}, ensure_ascii=False, indent=2))
        return 0
    finally:
        run_tool("opencli", [*prefix, "close"], timeout=20, check=False)


def _common(parser: argparse.ArgumentParser) -> None:
    """Add shared OpenCLI options to a subcommand."""
    parser.add_argument("--profile", help="OpenCLI Browser Bridge profile name")
    parser.add_argument("--interval", type=float, default=DEFAULT_INTERVAL)
    parser.add_argument("--timeout", type=int, default=90)


def build_parser() -> argparse.ArgumentParser:
    """Create the Xiaohongshu client parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    doctor_parser = commands.add_parser("doctor")
    doctor_parser.set_defaults(func=doctor)
    search_parser = commands.add_parser("search")
    search_parser.add_argument("--query", required=True)
    search_parser.add_argument("--output")
    _common(search_parser)
    search_parser.set_defaults(func=search)
    note_parser = commands.add_parser("note")
    note_parser.add_argument("--url", required=True)
    note_parser.add_argument("--output")
    _common(note_parser)
    note_parser.set_defaults(func=note)
    cover_parser = commands.add_parser("cover")
    cover_parser.add_argument("--url", required=True)
    cover_parser.add_argument("--output", required=True)
    cover_parser.add_argument("--page-wait", type=float, default=8.0)
    _common(cover_parser)
    cover_parser.set_defaults(func=cover)
    return parser


def main() -> int:
    """Run the selected client operation."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = build_parser().parse_args()
        return args.func(args)
    except (OSError, ValueError, ToolError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
