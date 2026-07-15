# xhs-topic-organizer-skill

Reusable Xiaohongshu topic workflow for fashion materials: visual inspection, recent
benchmark discovery, detail extraction, natural rewriting, Feishu Base writing and
post-write verification.

## Use

```text
/xhs-topic-organizer-skill D:/桌面/红书发/10月/1 到 10月/10，按我们流程走
```

The skill is installed in the Codex skills directory. It coordinates the installed
`agent-reach`, `lark-base`, and `humanizer-zh` skills.

## Local Checks

```powershell
python scripts/run_pipeline.py prepare --job-dir .work --folders D:/素材/1 D:/素材/2
python scripts/run_pipeline.py verify --records records.json --expected-per-material 5
```

