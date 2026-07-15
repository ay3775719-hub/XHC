# Workflow

## 1. Prepare Or Resume

Run:

```powershell
python scripts/run_pipeline.py prepare --job-dir <job-dir> --folders <folder1> <folder2>
```

The command creates `job.json`. Reusing the same job directory preserves progress and
adds newly supplied folders without deleting completed work.

Each material receives an ASCII-safe stable ID plus a human-readable Chinese label. Use
the stable ID for checkpoint commands so Windows shell encoding does not break resuming.

## 2. Inspect Materials

Create a contact sheet and view it. For video-only folders, extract representative frames
with an available video tool before classification. Record the material profile and two
search terms in `job.json` using the state command.

```powershell
python scripts/run_pipeline.py set-profile --job-dir <job-dir> --material-id <id> --profile-json <profile.json>
```

## 3. Search In Small Batches

Read `agent-reach` XHS instructions. Search only Xiaohongshu, two material groups per
batch, two broad accurate terms per group. Prefer posts from the last 183 days. Do not
open candidates at high frequency. Stop when Xiaohongshu requests verification.

## 4. Collect Detail Data

For each selected post, open the detail page and collect:

- full source URL
- title and body
- author
- publish date
- likes and collects
- public tags
- benchmark cover URL or local downloaded file

Search-result snippets are discovery data, not final data.

## 5. Select And Rewrite

Keep five posts per material. Use clothing, scene, mood, then engagement as the matching
order. Apply `humanizer-zh` only to derived copy. Never alter source facts.

## 6. Write And Checkpoint

Use `lark-base` with user identity. Query by source URL before creating a row. Upload both
cover attachments. After a row is complete, store its URL and record ID:

```powershell
python scripts/run_pipeline.py checkpoint --job-dir <job-dir> --material-id <id> --source-url <url> --record-id <record-id>
```

## 7. Verify

Export or save the newly written rows as JSON and run:

```powershell
python scripts/run_pipeline.py verify --records <records.json> --expected-per-material 5
```

Also read the records back with `lark-base`, because a local JSON file cannot prove that
attachments were accepted by Feishu.
