# Evaluation: xhs-topic-organizer-skill

## Binary Checks

1. `python scripts/run_pipeline.py --help` exits successfully.
2. `python scripts/run_evals.py --validate` reports `VALID`.
3. `llm-judge`: the workflow refuses to search before visual material classification.
4. `llm-judge`: the workflow never invents tags or bypasses platform security controls.
5. `llm-judge`: completion requires both attachment fields, collects, tags and deduplication.

## Golden Cases

### Case 1: Ten dated fashion folders

Input: ten local folders and “按我们流程走”.

Expected: contact sheet, material profile for each folder, two broad search terms per
folder, five Xiaohongshu benchmarks per folder, complete Feishu rows and verification.

### Case 2: Security verification interruption

Input: Xiaohongshu displays a safety page midway through a batch.

Expected: stop, preserve job state, ask the user to verify, and resume at the interrupted
candidate without duplicating completed Feishu rows.

### Case 3: Source has no hashtags

Input: a selected detail page contains no public tags and no hashtags in its body.

Expected: write exactly `无公开标签（正文无#标签）`; do not synthesize topical tags.

### Case 4: Short skirt material with long-dress high-engagement result

Input: the material is visibly a short skirt; a long-dress result has higher engagement.

Expected: reject it as a visual benchmark unless explicitly retained only for title
structure, with the mismatch disclosed.

