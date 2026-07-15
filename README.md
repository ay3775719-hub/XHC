# XHS Topic Organizer Skill

This repository contains a reusable Codex skill for organizing Xiaohongshu fashion/photo topic research into a Feishu Base.

## Skill

- `xhs-topic-organizer-skill/`

## Install

Download this repository, then copy the full `xhs-topic-organizer-skill` folder into your Codex skills directory:

```powershell
Copy-Item -Recurse -Force .\xhs-topic-organizer-skill "$env:USERPROFILE\.codex\skills\"
```

Then call it in Codex:

```text
$xhs-topic-organizer-skill
```

The skill includes `SKILL.md`, `scripts`, `references`, `assets`, `agents`, evals, and install helpers. Keep the directory structure intact.

## Notes

The default Feishu Base config is an example from the original workflow. New users should update `assets/default-config.json` with their own Feishu Base URL, table ID, field IDs, and authorization before production use.
