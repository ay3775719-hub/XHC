# Feishu Base Schema

Configuration is stored in `assets/default-config.json`. Before every write, use
`lark-base` to read the live table schema and compare field names and types. Field IDs are
a convenience, not proof that the schema is unchanged.

## Required Logical Fields

| Logical field | Current field name | Required |
|---|---|---|
| source_title | 来源标题 | yes |
| source_url | 作品链接 | yes |
| likes | 点赞 | yes |
| collects | 收藏 | yes |
| publish_date | 发布时间 | yes |
| author | 对标账号 | yes |
| real_tags | 真实标签 | yes |
| benchmark_cover_attachment | 封面图 | yes |
| material_cover_attachment | 我的视频素材封面 | yes |
| keyword_direction | 关键词/方向 | yes |
| formula_type | 标题公式/类型 | yes |
| why_fit | 为什么适合你 | yes |
| rewritten_title | 给你的改写标题 | yes |
| material_description | 适合你的素材 | yes |

## Attachment Rule

Download the benchmark cover locally and upload it as an attachment. Upload a real image
from the corresponding user folder for the material cover. A text URL in either
attachment field does not pass verification.

## Deduplication

Primary key: normalized full source URL.

Fallback key when URL is unavailable: exact source title plus exact material ID. Never
match records using a broad keyword or material name alone.

