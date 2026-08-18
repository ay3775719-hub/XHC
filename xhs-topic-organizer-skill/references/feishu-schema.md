# 飞书多维表格字段规范

共享 Skill 不保存创建者的 Base token、table ID、cookie 或 OAuth token。每位使用者用
`feishu_client.py configure --url` 解析自己的表格，字段 ID 在每次写入前实时刷新。

## 必需字段

| 逻辑字段 | 默认显示名 | 类型 |
|---|---|---|
| source_title | 来源标题 | 文本 |
| source_url | 作品链接 | 文本/链接 |
| likes | 点赞 | 数字 |
| collects | 收藏 | 数字 |
| publish_date | 发布时间 | 日期或文本 |
| author | 对标账号 | 文本 |
| real_tags | 真实标签 | 文本 |
| benchmark_cover_attachment | 封面图 | 附件 |
| material_cover_attachment | 我的视频素材封面 | 附件 |
| keyword_direction | 关键词/方向 | 文本 |
| formula_type | 标题公式/类型 | 文本 |
| why_fit | 为什么适合你 | 文本 |
| rewritten_title | 给你的改写标题 | 文本 |
| material_description | 适合你的素材 | 文本 |
| status | 状态 | 单选（默认写入“未发”） |

`priority`（优先级）和 `cover_url`（封面）为可选字段。

每条新写入记录都必须先标记为 `未发`。发布完成后再由用户或后续流程改为 `已发`。

## 附件规则

先把对标封面下载到本地，再通过专用附件命令上传。用户素材封面必须来自对应素材文件夹。
附件字段里只有文本 URL 不算完成。两个本地文件都存在后才调用 `feishu_client.py write`。

## 查重

主键是规范化后的完整作品链接，包括详情读取所需的来源路径和查询参数。写入前搜索“作品
链接”，精确相同就更新原记录。只有链接确实不可用时，才人工使用来源标题加素材编号辅助
判断；不能用宽泛关键词去合并记录。

## 字段变化

字段被重命名或删除后，重新运行 `configure`。客户端按默认中文显示名匹配，不使用共享包里
的旧字段 ID。若朋友的表格列名不同，先将列名调整为上表默认名，或修改其本地
`assets/default-config.json` 映射后重新配置。
