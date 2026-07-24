"""Validate the bundled eval specification and essential skill files."""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()
    if not args.validate:
        parser.error("use --validate")
    root = Path(__file__).resolve().parent.parent
    required = [
        root / "SKILL.md",
        root / "AGENTS.md",
        root / "assets" / "default-config.json",
        root / "package.json",
        root / "scripts" / "bootstrap.py",
        root / "scripts" / "tool_runner.py",
        root / "scripts" / "xhs_client.py",
        root / "scripts" / "feishu_client.py",
        root / "scripts" / "run_pipeline.py",
        root / "evals" / "xhs-topic-organizer-skill.eval.md",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    skill_text = (root / "SKILL.md").read_text(encoding="utf-8") if not missing else ""
    checks = [
        not missing,
        skill_text.startswith("---\n"),
        "name: xhs-topic-organizer-skill" in skill_text,
        "# /xhs-topic-organizer-skill" in skill_text,
        "Required Skills" not in skill_text,
        "version: 3.1.0" in skill_text,
        len(skill_text.splitlines()) < 500,
    ]
    if all(checks):
        print("VALID")
        return 0
    print("INVALID")
    if missing:
        print("Missing:", *missing, sep="\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
