# Selection And Writing Rules

## Material Classification

Describe observable facts before aesthetic labels:

1. Garment category and silhouette.
2. Length, neckline, sleeves, fabric, color and pattern.
3. Shoes, bag, hosiery, jewelry and hair.
4. Indoor or outdoor scene, background and light.
5. Full-body, sitting, walking, close-up or interaction pose.
6. Mood as the final layer.

If one image is ambiguous, inspect more files or video frames. Never infer a qipao,
long dress or short skirt from mood alone.

## Search Terms

Each term should contain two or three accurate dimensions:

```text
品类/版型 + 场景
颜色/材质 + 氛围
服装 + 姿势/拍照
```

Terms should be broad enough to return results but must not contradict the material.
For mature, polished, cool or feminine materials, `姐感穿搭` is an approved expansion
keyword. Combine it with an observable garment or scene, and do not use it for materials
whose visual style does not support that direction.

## Candidate Scoring

Apply the hard filter first:

- Deduplicate stable Xiaohongshu note IDs within the current batch and local job progress.
- Do not export the full Feishu Base history before searching. Existing table records are
  checked by the Feishu client at write time, even when `xsec_token` changes.
- The detail-page like count must be at least 500.
- Never write a post below 500 likes, even when its visual match is strong.
- If fewer than five qualified posts remain, broaden the accurate search terms and keep
  searching. Do not lower the threshold to fill the quota.

Among qualified posts, use this decision order rather than a blind numeric score:

1. Clothing and silhouette match.
2. Scene and pose match.
3. Mood and account fit.
4. Published within six months.
5. Likes and collects are strong relative to the result set.

## Real Data

Open the detail page. Tags must come from the source. When no public tags exist and the
body contains no hashtags, use exactly `无公开标签（正文无#标签）`.

Before opening a detail page, reject IDs already present in the current batch or `job.json`.
The Feishu client performs the old-table check at write time and must not create a second row
for the same stable note ID.

## Natural Rewriting

Good:

- 白衬衫配蓝鞋，整套一下就轻了
- 黑裙配丝袜，不用多说就很有画面
- 这条短裙很适合坐在窗边拍

Avoid:

- 氛围感拉满
- 一键封神
- 轻松拿捏高级感
- 绝美爆棚

The reason field should name the matching garment, scene or pose. It should also disclose
meaningful differences instead of pretending every benchmark is a perfect match.
