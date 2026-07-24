# Changelog

## 3.1.0 - 2026-07-24

- Added full-table history snapshots before Xiaohongshu candidate collection.
- Deduplicated by stable Xiaohongshu note ID instead of rotating `xsec_token` URLs.
- Added candidate URL preflight and a final write barrier for historical duplicates.
- Added history-aware final verification and checkpoint removal for replaced records.

## 3.0.1 - 2026-07-23

- Enforced a 500-like minimum using detail-page data.
- Added conditional `姐感穿搭` search expansion for visually compatible materials.
- Improved Xiaohongshu cover selection to avoid comment images.
- Hardened Feishu attachment staging and post-write record lookup.

## 3.0.0 - 2026-07-17

- Removed required Skill dependencies on agent-reach, lark-base, humanizer-zh and mediacrawler.
- Added a Skill-local Node/OpenCLI/Lark CLI bootstrapper.
- Added direct Xiaohongshu search, detail and cover commands with rate limiting and safety-page stops.
- Added direct Feishu Base configuration, deduplication, record writing, attachment upload and readback checks.
- Added a bundled Chinese rewriting guide and first-run setup guide.
- Removed personal Base IDs from the distributable default configuration.

## 2.0.0 - 2026-07-09

- Added resumable jobs, material profiles, attachment requirements and verification gates.
