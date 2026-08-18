#!/usr/bin/env python3
"""Configure, write, attach, and verify Feishu Base benchmark records.

The client resolves a user-provided Base URL, maps live field names to logical names,
deduplicates by Xiaohongshu's stable note ID, writes ordinary cells, uploads two local
image attachments, and reads the record back before reporting success.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import parse_qs, urlsplit, urlunsplit

from tool_runner import ToolError, run_json


STATE_DIR = Path.home() / ".xhs-topic-organizer"
CONFIG_FILE = STATE_DIR / "feishu.json"
DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "assets" / "default-config.json"
ATTACHMENT_KEYS = {"benchmark_cover_attachment", "material_cover_attachment"}
REQUIRED_LOGICAL = {
    "source_title",
    "source_url",
    "collects",
    "real_tags",
    "why_fit",
    "rewritten_title",
    "material_description",
    "status",
}


def _walk(value: Any) -> Iterable[Any]:
    """Yield nested JSON values depth-first."""
    yield value
    if isinstance(value, dict):
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def _find_first(value: Any, keys: tuple[str, ...]) -> Any:
    """Find the first non-empty value for any key in a nested response."""
    for item in _walk(value):
        if isinstance(item, dict):
            for key in keys:
                if item.get(key) not in (None, ""):
                    return item[key]
    return None


def _field_objects(value: Any) -> list[dict[str, Any]]:
    """Extract field descriptors from a field-list response."""
    fields: dict[str, dict[str, Any]] = {}
    for item in _walk(value):
        if not isinstance(item, dict):
            continue
        field_id = item.get("field_id") or item.get("id")
        name = item.get("field_name") or item.get("name")
        if isinstance(field_id, str) and field_id.startswith("fld") and isinstance(name, str):
            fields[field_id] = item
    return list(fields.values())


def _table_rows(value: Any) -> list[dict[str, Any]]:
    """Convert Lark CLI's matrix response into dictionaries keyed by ID and name."""
    for item in _walk(value):
        if not isinstance(item, dict):
            continue
        rows = item.get("data")
        field_ids = item.get("field_id_list")
        names = item.get("fields")
        record_ids = item.get("record_id_list")
        if not (isinstance(rows, list) and isinstance(field_ids, list) and isinstance(names, list)):
            continue
        converted: list[dict[str, Any]] = []
        for index, row in enumerate(rows):
            if not isinstance(row, list):
                continue
            mapped: dict[str, Any] = {}
            for column, cell in enumerate(row):
                if column < len(field_ids):
                    mapped[str(field_ids[column])] = cell
                if column < len(names):
                    mapped[str(names[column])] = cell
            if isinstance(record_ids, list) and index < len(record_ids):
                mapped["record_id"] = record_ids[index]
            converted.append(mapped)
        return converted
    return []


def _plain_url(value: Any) -> str:
    """Return a URL from either plain text or Feishu's markdown-link rendering."""
    text = str(value or "").strip()
    if text.startswith("[") and "](" in text and text.endswith(")"):
        return text.rsplit("](", 1)[-1][:-1].strip()
    return text


def _normalized_url(value: Any) -> str:
    """Normalize a full URL for idempotent reruns while retaining its query."""
    parts = urlsplit(_plain_url(value))
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, ""))


def _note_id(value: Any) -> str:
    """Extract Xiaohongshu's stable note ID, independent of rotating xsec tokens."""
    path_parts = [part for part in urlsplit(_plain_url(value)).path.split("/") if part]
    for marker in ("search_result", "explore", "discovery", "note"):
        if marker in path_parts:
            index = path_parts.index(marker) + 1
            if index < len(path_parts) and path_parts[index]:
                return path_parts[index].lower()
    return path_parts[-1].lower() if path_parts else _normalized_url(value)


def _default_field_names() -> dict[str, str]:
    """Load the distributable logical-to-display-name mapping."""
    raw = json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    return dict(raw["feishu"]["field_names"])


def _save_config(value: dict[str, Any]) -> None:
    """Persist non-secret Base coordinates and field mapping per user."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load_config() -> dict[str, Any]:
    """Load configured Base coordinates or raise a one-command setup hint."""
    if not CONFIG_FILE.is_file():
        raise ValueError("尚未配置飞书表格。请运行：python scripts/feishu_client.py configure --url <URL>")
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def _lark(args: list[str], timeout: int = 120) -> Any:
    """Run Lark CLI with the current user's identity and JSON output."""
    output_flag = [] if "--json" in args or "--format" in args else ["--json"]
    return run_json("lark", [*args, "--as", "user", *output_flag], timeout=timeout)


def _live_fields(base_token: str, table_id: str) -> list[dict[str, Any]]:
    """Read the live Base field schema."""
    result = _lark(["base", "+field-list", "--base-token", base_token, "--table-id", table_id, "--limit", "200"])
    fields = _field_objects(result)
    if not fields:
        raise ToolError("飞书字段列表为空或返回结构无法识别")
    return fields


def _map_fields(fields: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Map logical field keys to live field descriptors by exact display name."""
    by_name = {(item.get("field_name") or item.get("name")): item for item in fields}
    mapped: dict[str, dict[str, Any]] = {}
    for logical, name in _default_field_names().items():
        if name in by_name:
            mapped[logical] = by_name[name]
    return mapped


def configure(args: argparse.Namespace) -> int:
    """Resolve a Base URL and save its current table/field coordinates."""
    resolved = _lark(["base", "+url-resolve", "--url", args.url])
    base_token = _find_first(resolved, ("base_token", "app_token"))
    table_id = _find_first(resolved, ("table_id",))
    view_id = _find_first(resolved, ("view_id",))
    query = parse_qs(urlsplit(args.url).query)
    table_id = table_id or (query.get("table") or [None])[0]
    view_id = view_id or (query.get("view") or [None])[0]
    if not isinstance(base_token, str) or not isinstance(table_id, str):
        raise ToolError("无法从链接解析 base_token 和 table_id，请确认链接指向多维表格的数据表")
    fields = _live_fields(base_token, table_id)
    mapped = _map_fields(fields)
    missing = sorted((REQUIRED_LOGICAL | ATTACHMENT_KEYS) - set(mapped))
    config = {
        "base_url": args.url,
        "base_token": base_token,
        "table_id": table_id,
        "view_id": view_id,
        "fields": {key: {"name": _default_field_names()[key], "id": value.get("field_id") or value.get("id"), "type": value.get("type")} for key, value in mapped.items()},
    }
    _save_config(config)
    print(json.dumps({"configured": True, "config": str(CONFIG_FILE), "mapped_fields": len(mapped), "missing_required": missing}, ensure_ascii=False, indent=2))
    return 0 if not missing else 1


def _record_id(value: Any) -> str | None:
    """Extract a Feishu record ID from nested CLI output."""
    for item in _walk(value):
        if isinstance(item, dict):
            for key in ("record_id", "id"):
                candidate = item.get(key)
                if isinstance(candidate, str) and candidate.startswith("rec"):
                    return candidate
    return None


def _matching_record(config: dict[str, Any], source_url: str) -> tuple[str, str] | None:
    """Return a record with the same stable note ID, if any."""
    source_field = config["fields"]["source_url"]
    note_key = _note_id(source_url)
    keyword = (note_key or source_url)[:50]
    request_body = {
        "keyword": keyword,
        "search_fields": [source_field["id"]],
        "select_fields": [source_field["id"]],
        "limit": 100,
    }
    result = run_json(
        "lark",
        [
            "base", "+record-search", "--base-token", config["base_token"], "--table-id", config["table_id"],
            "--json", json.dumps(request_body, ensure_ascii=False), "--format", "json", "--as", "user",
        ],
        timeout=120,
    )
    for row in _table_rows(result):
        existing_url = _plain_url(row.get(source_field["id"], row.get(source_field["name"])))
        if _note_id(existing_url) == note_key and isinstance(row.get("record_id"), str):
            return str(row["record_id"]), existing_url
    return None


def _history_records(config: dict[str, Any]) -> list[dict[str, str]]:
    """Read the complete historical URL index from the configured Base."""
    source_field = config["fields"]["source_url"]
    title_field = config["fields"].get("source_title")
    field_ids = [source_field["id"]]
    if title_field:
        field_ids.append(title_field["id"])
    output: list[dict[str, str]] = []
    offset = 0
    while True:
        command = [
            "base", "+record-list", "--base-token", config["base_token"],
            "--table-id", config["table_id"], "--limit", "200", "--offset", str(offset),
        ]
        for field_id in field_ids:
            command.extend(["--field-id", field_id])
        result = run_json("lark", [*command, "--format", "json", "--as", "user"], timeout=120)
        rows = _table_rows(result)
        for row in rows:
            source_url = _plain_url(row.get(source_field["id"], row.get(source_field["name"])))
            if not source_url:
                continue
            output.append({
                "note_id": _note_id(source_url),
                "source_url": source_url,
                "source_title": str(
                    row.get(title_field["id"], row.get(title_field["name"], "")) if title_field else ""
                ).strip(),
                "record_id": str(row.get("record_id", "")),
            })
        has_more = bool(_find_first(result, ("has_more",)))
        if not has_more or not rows:
            break
        offset += len(rows)
    return output


def history(args: argparse.Namespace) -> int:
    """Export all historical note IDs for candidate-stage deduplication."""
    config = _refresh_config(_load_config())
    records = _history_records(config)
    counts: dict[str, int] = {}
    for record in records:
        counts[record["note_id"]] = counts.get(record["note_id"], 0) + 1
    duplicates = sorted(note_id for note_id, count in counts.items() if count > 1)
    report = {
        "exported_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"),
        "count": len(records),
        "unique_note_ids": len(counts),
        "duplicate_note_ids": duplicates,
        "records": records,
    }
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "output": str(output), "count": len(records), "duplicate_note_ids": duplicates}, ensure_ascii=False, indent=2))
    return 0


def check_url(args: argparse.Namespace) -> int:
    """Check one candidate URL against the complete configured Base."""
    config = _refresh_config(_load_config())
    match = _matching_record(config, args.url)
    report = {
        "ok": match is None,
        "duplicate": match is not None,
        "note_id": _note_id(args.url),
        "record_id": match[0] if match else None,
        "existing_url": match[1] if match else None,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if match else 0


def _refresh_config(config: dict[str, Any]) -> dict[str, Any]:
    """Refresh field IDs from the live schema before every write."""
    fields = _map_fields(_live_fields(config["base_token"], config["table_id"]))
    missing = sorted((REQUIRED_LOGICAL | ATTACHMENT_KEYS) - set(fields))
    if missing:
        names = [_default_field_names()[key] for key in missing]
        raise ValueError(f"飞书表缺少必需字段：{', '.join(names)}")
    config["fields"] = {
        key: {"name": _default_field_names()[key], "id": value.get("field_id") or value.get("id"), "type": value.get("type")}
        for key, value in fields.items()
    }
    _save_config(config)
    return config


def _validate_input(record: dict[str, Any]) -> None:
    """Validate mandatory logical fields before any external write."""
    missing = [key for key in sorted(REQUIRED_LOGICAL) if record.get(key) in (None, "")]
    if missing:
        raise ValueError(f"record JSON 缺少字段：{', '.join(missing)}")
    if not isinstance(record.get("collects"), (int, float)) or record["collects"] < 0:
        raise ValueError("collects 必须是非负数字")
    if not str(record["source_url"]).startswith("http"):
        raise ValueError("source_url 必须是完整链接")


def _attachment_present(value: Any) -> bool:
    """Return true for non-empty Feishu attachment cell values."""
    return (isinstance(value, list) and bool(value)) or (isinstance(value, dict) and bool(value))


def _readback(config: dict[str, Any], record_id: str) -> Any:
    """Read a written record with required fields projected."""
    args = ["base", "+record-get", "--base-token", config["base_token"], "--table-id", config["table_id"], "--record-id", record_id]
    for key in sorted(REQUIRED_LOGICAL | ATTACHMENT_KEYS):
        args.extend(["--field-id", config["fields"][key]["id"]])
    return run_json("lark", [*args, "--format", "json", "--as", "user"], timeout=120)


def _verify_readback(config: dict[str, Any], value: Any) -> list[str]:
    """Return human-readable missing-field errors from a record response."""
    field_maps = _table_rows(value)
    if not field_maps:
        field_maps = [item["fields"] for item in _walk(value) if isinstance(item, dict) and isinstance(item.get("fields"), dict)]
    if not field_maps:
        return ["回读结果没有 fields"]
    fields = field_maps[0]
    errors: list[str] = []
    for logical in REQUIRED_LOGICAL:
        descriptor = config["fields"][logical]
        value_at_field = fields.get(descriptor["id"], fields.get(descriptor["name"]))
        if value_at_field in (None, "", []):
            errors.append(f"缺少 {descriptor['name']}")
    for logical in ATTACHMENT_KEYS:
        descriptor = config["fields"][logical]
        value_at_field = fields.get(descriptor["id"], fields.get(descriptor["name"]))
        if not _attachment_present(value_at_field):
            errors.append(f"附件为空：{descriptor['name']}")
    return errors


def write(args: argparse.Namespace) -> int:
    """Create/update one record, upload both covers, and verify the result."""
    record_path = Path(args.record).resolve()
    benchmark_cover = Path(args.benchmark_cover).resolve()
    material_cover = Path(args.material_cover).resolve()
    for path in (record_path, benchmark_cover, material_cover):
        if not path.is_file():
            raise ValueError(f"文件不存在：{path}")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ValueError("record JSON 必须是对象")
    record.setdefault("status", "未发")
    _validate_input(record)
    config = _refresh_config(_load_config())
    match = _matching_record(config, str(record["source_url"]))
    record_id = match[0] if match else None
    if match and _normalized_url(match[1]) != _normalized_url(record["source_url"]):
        raise ValueError(
            f"历史重复，拒绝写入：笔记 ID {_note_id(record['source_url'])} "
            f"已存在于飞书记录 {match[0]}"
        )
    updated_existing = record_id is not None
    payload: dict[str, Any] = {}
    for logical, value in record.items():
        if logical in ATTACHMENT_KEYS or logical not in config["fields"]:
            continue
        payload[config["fields"][logical]["id"]] = value
    command = ["base", "+record-upsert", "--base-token", config["base_token"], "--table-id", config["table_id"]]
    if record_id:
        command.extend(["--record-id", record_id])
    command.extend(["--json", json.dumps(payload, ensure_ascii=False)])
    result = _lark(command)
    if not record_id:
        record_id = _record_id(result)
    if not record_id:
        rematch = _matching_record(config, str(record["source_url"]))
        record_id = rematch[0] if rematch else None
    if not record_id:
        raise ToolError("飞书写入成功响应中没有 record_id")
    skill_root = Path(__file__).resolve().parent.parent
    staging = skill_root / ".xhs-topic-organizer-upload"
    staging.mkdir(parents=True, exist_ok=True)
    staged_paths: list[Path] = []
    try:
        for logical, path in (
            ("benchmark_cover_attachment", benchmark_cover),
            ("material_cover_attachment", material_cover),
        ):
            staged = staging / f"{uuid.uuid4().hex}{path.suffix.lower()}"
            shutil.copy2(path, staged)
            staged_paths.append(staged)
            relative = f"./{staged.relative_to(skill_root).as_posix()}"
            _lark(
                [
                    "base", "+record-upload-attachment", "--base-token", config["base_token"],
                    "--table-id", config["table_id"], "--record-id", record_id,
                    "--field-id", config["fields"][logical]["id"], "--file", relative,
                ],
                timeout=300,
            )
    finally:
        for staged in staged_paths:
            staged.unlink(missing_ok=True)
        try:
            staging.rmdir()
        except OSError:
            pass
    readback = _readback(config, record_id)
    errors = _verify_readback(config, readback)
    report = {"ok": not errors, "record_id": record_id, "updated_existing": updated_existing, "errors": errors, "readback": readback}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


def template(args: argparse.Namespace) -> int:
    """Write a complete logical-field JSON template for one benchmark row."""
    output = Path(args.output).resolve()
    value = {
        "source_title": "原帖标题",
        "keyword_direction": "服装/场景/氛围",
        "likes": 0,
        "collects": 0,
        "publish_date": "2026-07-17",
        "author": "原帖作者",
        "formula_type": "场景+情绪",
        "why_fit": "具体说明服装、场景和姿势匹配点，也说明差异。",
        "rewritten_title": "像真人说出口的改写标题",
        "material_description": "素材编号：服装、场景、姿势、氛围。",
        "priority": "高",
        "status": "未发",
        "source_url": "https://www.xiaohongshu.com/search_result/...?...xsec_token=...",
        "real_tags": "无公开标签（正文无#标签）",
        "cover_url": "https://sns-webpic...",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Create the Feishu client parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    configure_parser = commands.add_parser("configure")
    configure_parser.add_argument("--url", required=True)
    configure_parser.set_defaults(func=configure)
    write_parser = commands.add_parser("write")
    write_parser.add_argument("--record", required=True)
    write_parser.add_argument("--benchmark-cover", required=True)
    write_parser.add_argument("--material-cover", required=True)
    write_parser.set_defaults(func=write)
    template_parser = commands.add_parser("template")
    template_parser.add_argument("--output", default="record-template.json")
    template_parser.set_defaults(func=template)
    history_parser = commands.add_parser("history")
    history_parser.add_argument("--output", required=True)
    history_parser.set_defaults(func=history)
    check_parser = commands.add_parser("check-url")
    check_parser.add_argument("--url", required=True)
    check_parser.set_defaults(func=check_url)
    return parser


def main() -> int:
    """Run the selected Feishu operation."""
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
