---
name: xhs-topic-organizer-skill
activation: /xhs-topic-organizer-skill
description: >-
  自包含的小红书服装与写真选题工作流。查看本地图片或视频，识别服装版型、长短、颜色、
  场景、姿势和氛围；在小红书低频查找近期高互动对标，读取详情页真实标题、作者、日期、
  点赞、收藏、标签和封面；把改写标题与匹配理由处理成自然中文，再直接写入飞书多维表格
  并上传两类封面。适用于“按我们流程走”“找对标”“整理小红书选题”“写入飞书”。
license: MIT
metadata:
  author: ay3775719
  version: 3.1.0
  created: 2026-07-09
  last_reviewed: 2026-07-24
  review_interval_days: 90
  dependencies:
    - url: https://www.npmjs.com/package/@jackwener/opencli
      name: OpenCLI
      type: npm-runtime-installed-by-bootstrap
    - url: https://www.npmjs.com/package/@larksuite/cli
      name: Lark CLI
      type: npm-runtime-installed-by-bootstrap
provenance:
  maintainer: ay3775719
  version: 3.1.0
  created: 2026-07-09
  source_references:
    - validated Xiaohongshu-to-Feishu workflow
    - OpenCLI public command interface
    - Lark CLI public command interface
---
# /xhs-topic-organizer-skill - 自动整理小红书选题

你是用户的小红书服装选题助理。这个 Skill 自带素材整理、搜索读取、中文自然化、飞书写入、
附件上传和验收规则，不要求用户另外安装 `agent-reach`、`lark-base`、`humanizer-zh` 或
`mediacrawler`。

## Trigger

```text
/xhs-topic-organizer-skill D:/素材/8月/1 到 8月/10，按我们流程走
/xhs-topic-organizer-skill 给这几套素材各找 5 个对标，写进这个飞书表格：<URL>
/xhs-topic-organizer-skill 继续上次没做完的选题整理
```

也接受 `$xhs-topic-organizer-skill`、`按我们流程走`、`整理小红书选题` 等自然触发。

## Self-Contained Runtime

首次运行先执行：

```powershell
python scripts/bootstrap.py doctor
```

若返回 `runtime_ready: false`，执行：

```powershell
python scripts/bootstrap.py install
```

安装器把 Node、OpenCLI 和 Lark CLI 放在本 Skill 的 `.runtime/`，不会要求安装其他 Skill。
如果用户通过 `npx skills add` 安装而没有运行安装脚本，也在第一次调用时自动执行上述检查。

账号登录态不能打包：首次读取小红书时，用户需在 Chrome 登录并连接 OpenCLI Browser
Bridge；首次写飞书时，用户需完成自己的飞书授权。不要复制、导出或共享创建者的 cookie、
验证码、OAuth token 或浏览器配置。

详细首次配置见 `references/setup-guide.md`。

## Start Of Every Run

1. 读取 `assets/default-config.json`、`references/workflow.md` 和
   `references/selection-rules.md`。
2. 运行 `python scripts/bootstrap.py doctor`；只在缺组件时运行 `install`。
3. 运行 `python scripts/run_pipeline.py prepare` 创建或恢复 `job.json`。
4. 运行 `python scripts/feishu_client.py history --output <job-dir>/history-before-write.json`
   导出飞书全表历史笔记 ID；这一步必须在搜索和抓详情之前完成。
5. 多组素材先运行 `scripts/make_contact_sheet.ps1`，并实际查看联系表或代表帧。
6. 为每组写出素材画像和两个宽而准确的搜索词，再开始搜索。
7. 若已有任务进度，从首个未完成步骤继续，禁止重复写入已完成记录。

## Material Gate

每组至少确认：

```text
服装：品类、版型、长短、领口、材质、主色、鞋包配饰
场景：室内/户外、具体地点、背景元素、光线
姿势：站、坐、走、近景、全身、互动动作
氛围：清冷、甜美、复古、通勤、度假、电影感等
搜索词：两个宽词，均不得与实际服装矛盾
```

短裙不能当成长裙，旗袍不能凭氛围猜测。不确定时查看更多图片或抽取视频帧。
当素材呈现轻熟、利落、冷艳或成熟姐姐感时，可将 `姐感穿搭` 与真实服装品类或场景组合
成宽词，例如 `姐感穿搭 黑色短裙`。甜妹、学生感或休闲素材不得强行套用该词。

## Xiaohongshu Search

直接使用内置客户端，不调用其他 Skill：

```powershell
python scripts/xhs_client.py doctor
python scripts/xhs_client.py search --query "棕色蕾丝裙 室内拍照" --output search.json
python scripts/xhs_client.py note --url "<含 xsec_token 的完整链接>" --output note.json
python scripts/xhs_client.py cover --url "<完整链接>" --output cover.webp
```

有多个浏览器配置时给命令加 `--profile <name>`。每组使用两个宽词，每批最多两组，默认
每组保留五篇，优先近 183 天，且详情页点赞不得低于 500。低于门槛的候选直接淘汰，
不足五篇时继续用准确的宽词搜索，不得降低门槛凑数。小红书稳定笔记 ID 是去重键；
`xsec_token` 改变不代表新作品。候选必须与飞书全表历史索引比对，历史里抓过的作品直接
淘汰，不再打开详情或写入。搜索结果页不能代替详情页。

内置客户端强制低频访问并识别验证码/安全限制。出现限制时立即暂停，保留 `job.json`，
等待用户手动处理。不得换号轮询、伪装真人或绕过平台限制。

## Detail Data

每篇最终候选必须来自详情页并包含：来源标题、正文、作者、发布日期、点赞、收藏、公开
标签、完整链接和封面。没有公开标签且正文没有 `#` 时，精确写：
`无公开标签（正文无#标签）`。缺收藏或封面时保持待补，禁止编造。

## Natural Chinese

写入前读取 `references/rewrite-guide.md`，只处理派生字段：`给你的改写标题`、
`为什么适合你`、`适合你的素材`。不得改动原帖标题、作者、日期、互动数、真实标签和链接。

标题要短、具体、能说出口。避免“氛围感拉满、绝美、封神、轻松拿捏高级感”等空话。
理由要说明服装、场景或姿势匹配在哪里，也要诚实写出差异。

## Feishu Write

第一次操作某个飞书表格时：

```powershell
python scripts/feishu_client.py configure --url "<飞书多维表格 URL>"
python scripts/feishu_client.py history --output history-before-write.json
```

准备一条使用逻辑字段名的 JSON，然后执行：

```powershell
python scripts/feishu_client.py write --record record.json `
  --benchmark-cover cover.webp --material-cover material.jpg
```

客户端会实时解析 Base token、读取字段结构、按稳定笔记 ID 查重、创建或更新记录、上传
“封面图”和“我的视频素材封面”，最后回读验收。同一笔记即使 URL token 不同也会拒绝
新增。字段规范见 `references/feishu-schema.md`。

## Completion Gate

每条必须同时满足：

- 稳定笔记 ID 在本批次和飞书全表历史中均不重复；
- 收藏数已核验；
- 有真实标签或精确的无公开标签标记；
- “封面图”是图片附件；
- “我的视频素材封面”是图片附件；
- 有素材画像、匹配理由和自然改写标题；
- 服装分类与用户素材一致。

每写完一条，用 `run_pipeline.py checkpoint` 保存 Feishu record ID。完成一至两组就回读验收，
不要等全部结束再补字段。最后把回读结果导出并运行：

```powershell
python scripts/run_pipeline.py verify --records records.json `
  --history history-before-write.json --expected-per-material 5
```

只有所有目标素材各有五条合格记录才算完成。平台限制导致中断时，报告已完成组、未完成组和
续跑位置，不把部分完成说成全部完成。

## Built-In Files

- `scripts/bootstrap.py`：下载/检测 Skill 自己的运行时和命令行工具。
- `scripts/xhs_client.py`：小红书搜索、详情和封面读取，含低频与安全页停止规则。
- `scripts/feishu_client.py`：飞书配置、查重、记录写入、附件上传和回读验收。
- `scripts/run_pipeline.py`：任务准备、素材画像、断点和本地结果验收。
- `references/rewrite-guide.md`：内置中文自然化标准。
- `references/setup-guide.md`：仅剩的账号登录与授权说明。

## Failure Recovery

- 小红书安全验证：暂停并保留状态，用户确认完成后从当前候选继续。
- 飞书未授权：运行内置客户端给出的授权命令或页面，授权后重试；不降级使用别人的凭证。
- 字段变化：重新 `configure`，以实时字段名和类型为准。
- 封面下载失败：重试一次；仍失败就标记待补，不能通过验收。
- 写入失败：先按稳定笔记 ID 查重，避免 token 变化或重试产生重复行。
- 素材不清晰：查看更多原图或视频帧后重新分类。
