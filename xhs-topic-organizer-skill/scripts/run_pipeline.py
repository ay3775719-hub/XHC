"""Prepare, resume, checkpoint, and verify Xiaohongshu topic-organizer jobs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit


REQUIRED_RECORD_FIELDS = (
    "material_id",
    "source_title",
    "source_url",
    "collects",
    "real_tags",
    "rewritten_title",
    "why_fit",
    "benchmark_cover_attachment",
    "material_cover_attachment",
)
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".avi", ".webm"}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def material_id(folder: Path) -> str:
    normalized = str(folder.resolve()).replace("\\", "/").casefold()
    return "material-" + hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:10]


def scan_folder(folder: Path) -> dict[str, Any]:
    if not folder.is_dir():
        raise ValueError(f"素材文件夹不存在：{folder}")
    files = sorted(item for item in folder.iterdir() if item.is_file())
    images = [str(item.resolve()) for item in files if item.suffix.lower() in IMAGE_SUFFIXES]
    videos = [str(item.resolve()) for item in files if item.suffix.lower() in VIDEO_SUFFIXES]
    if not images and not videos:
        raise ValueError(f"文件夹中没有支持的图片或视频：{folder}")
    return {
        "id": material_id(folder),
        "label": f"{folder.parent.name}-{folder.name}",
        "folder": str(folder.resolve()),
        "images": images,
        "videos": videos,
        "suggested_cover": images[0] if images else None,
        "profile": None,
        "search_terms": [],
        "status": "pending_inspection",
        "records": [],
    }


def prepare(args: argparse.Namespace) -> int:
    job_dir = Path(args.job_dir).resolve()
    job_path = job_dir / "job.json"
    job = load_json(job_path) if job_path.exists() else {
        "version": 1,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "materials": [],
    }
    known = {item["folder"]: item for item in job["materials"]}
    for raw in args.folders:
        scanned = scan_folder(Path(raw).resolve())
        if scanned["folder"] not in known:
            job["materials"].append(scanned)
    job["updated_at"] = now_iso()
    save_json(job_path, job)
    print(job_path)
    return 0


def set_profile(args: argparse.Namespace) -> int:
    job_path = Path(args.job_dir).resolve() / "job.json"
    job = load_json(job_path)
    profile = load_json(Path(args.profile_json).resolve())
    terms = profile.get("search_terms", [])
    if not isinstance(terms, list) or len(terms) != 2 or not all(str(x).strip() for x in terms):
        raise ValueError("素材画像必须包含两个非空 search_terms")
    for item in job["materials"]:
        if item["id"] == args.material_id:
            item["profile"] = profile
            item["search_terms"] = terms
            item["status"] = "ready_to_search"
            job["updated_at"] = now_iso()
            save_json(job_path, job)
            print(args.material_id)
            return 0
    raise ValueError(f"找不到素材编号：{args.material_id}")


def normalize_url(value: str) -> str:
    parts = urlsplit(value.strip())
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, ""))


def checkpoint(args: argparse.Namespace) -> int:
    job_path = Path(args.job_dir).resolve() / "job.json"
    job = load_json(job_path)
    url = normalize_url(args.source_url)
    for item in job["materials"]:
        if item["id"] == args.material_id:
            if not any(normalize_url(row["source_url"]) == url for row in item["records"]):
                item["records"].append({
                    "source_url": url,
                    "record_id": args.record_id,
                    "completed_at": now_iso(),
                })
            item["status"] = "complete" if len(item["records"]) >= 5 else "writing"
            job["updated_at"] = now_iso()
            save_json(job_path, job)
            print(len(item["records"]))
            return 0
    raise ValueError(f"找不到素材编号：{args.material_id}")


def attachment_present(value: Any) -> bool:
    if isinstance(value, list):
        return len(value) > 0
    if isinstance(value, dict):
        return bool(value)
    return False


def verify(args: argparse.Namespace) -> int:
    raw = load_json(Path(args.records).resolve())
    records = raw.get("records", raw) if isinstance(raw, dict) else raw
    if not isinstance(records, list):
        raise ValueError("records 文件必须是数组，或包含 records 数组")
    errors: list[str] = []
    urls: set[str] = set()
    counts: dict[str, int] = {}
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            errors.append(f"第 {index} 条不是对象")
            continue
        for field in REQUIRED_RECORD_FIELDS:
            value = record.get(field)
            if field.endswith("_attachment"):
                if not attachment_present(value):
                    errors.append(f"第 {index} 条缺少附件：{field}")
            elif value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"第 {index} 条缺少字段：{field}")
        source_url = str(record.get("source_url", ""))
        if source_url:
            normalized = normalize_url(source_url)
            if normalized in urls:
                errors.append(f"第 {index} 条作品链接重复：{normalized}")
            urls.add(normalized)
        material = str(record.get("material_id", "")).strip()
        if material:
            counts[material] = counts.get(material, 0) + 1
        if record.get("collects") is not None:
            try:
                if int(record["collects"]) < 0:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"第 {index} 条收藏数无效")
    for material, count in sorted(counts.items()):
        if count != args.expected_per_material:
            errors.append(f"素材 {material} 有 {count} 条，应为 {args.expected_per_material} 条")
    report = {"checked": len(records), "materials": counts, "ok": not errors, "errors": errors}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    prepare_parser = commands.add_parser("prepare")
    prepare_parser.add_argument("--job-dir", required=True)
    prepare_parser.add_argument("--folders", nargs="+", required=True)
    prepare_parser.set_defaults(func=prepare)

    profile_parser = commands.add_parser("set-profile")
    profile_parser.add_argument("--job-dir", required=True)
    profile_parser.add_argument("--material-id", required=True)
    profile_parser.add_argument("--profile-json", required=True)
    profile_parser.set_defaults(func=set_profile)

    checkpoint_parser = commands.add_parser("checkpoint")
    checkpoint_parser.add_argument("--job-dir", required=True)
    checkpoint_parser.add_argument("--material-id", required=True)
    checkpoint_parser.add_argument("--source-url", required=True)
    checkpoint_parser.add_argument("--record-id", required=True)
    checkpoint_parser.set_defaults(func=checkpoint)

    verify_parser = commands.add_parser("verify")
    verify_parser.add_argument("--records", required=True)
    verify_parser.add_argument("--expected-per-material", type=int, default=5)
    verify_parser.set_defaults(func=verify)
    return parser


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = build_parser().parse_args()
        return args.func(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
