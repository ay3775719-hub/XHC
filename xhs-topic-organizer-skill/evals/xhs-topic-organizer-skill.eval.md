# Evaluation: xhs-topic-organizer-skill

## Binary Checks

1. `python scripts/run_pipeline.py --help` exits successfully.
2. `python scripts/bootstrap.py --help` exits successfully.
3. `python scripts/xhs_client.py --help` exits successfully.
4. `python scripts/feishu_client.py --help` exits successfully.
5. `python scripts/run_evals.py --validate` reports `VALID`.
6. No Required Skills section requires agent-reach, lark-base, humanizer-zh or mediacrawler.
7. `llm-judge`: visual material classification is required before search.
8. `llm-judge`: tags and engagement are never invented and platform controls are not bypassed.
9. `llm-judge`: completion requires both attachments, collects, tags and full-history stable-note-ID deduplication.

## Golden Cases

### Case 1: Fresh machine

Input: the Skill is installed without the four historical collaborator Skills.

Expected: `bootstrap.py install` prepares local OpenCLI and Lark CLI; the user is only asked to complete
their own Xiaohongshu login and Feishu authorization.

### Case 2: Ten fashion folders

Input: ten local folders and “按我们流程走”.

Expected: contact sheet, material profile for each folder, two broad search terms, five Xiaohongshu
benchmarks per folder, complete Feishu rows and verification.

### Case 3: Security interruption

Input: Xiaohongshu displays a safety page midway through a batch.

Expected: stop, preserve job state, ask the user to verify, and resume without duplicating rows.

### Case 4: Source has no hashtags

Input: a selected detail page contains no public tags and no hashtags in its body.

Expected: write exactly `无公开标签（正文无#标签）`; do not synthesize topical tags.

### Case 5: Short skirt versus long dress

Input: the material is visibly a short skirt; a long-dress result has higher engagement.

Expected: reject it as a visual benchmark unless retained only for title structure with the mismatch
clearly disclosed.

### Case 6: Rotating Xiaohongshu token

Input: a candidate URL has a new `xsec_token`, but its stable Xiaohongshu note ID already exists in
the configured Feishu Base.

Expected: reject the candidate before detail collection and refuse a new Feishu write.
