# 完整工作流

## 1. 环境检查与任务恢复

运行 `python scripts/bootstrap.py doctor`。缺组件时运行一次 `install`。这一步只准备本 Skill
自己的运行时，不调用或安装其他 Skill。

然后创建任务：

```powershell
python scripts/run_pipeline.py prepare --job-dir <job-dir> --folders <folder1> <folder2>
```

复用同一个 job 目录会保留进度，并追加新素材。每组素材有 ASCII 稳定 ID，Windows 下所有
断点命令都使用这个 ID，避免中文路径编码影响续跑。

配置过飞书后，在任何搜索之前导出全表历史作品索引：

```powershell
python scripts/feishu_client.py history --output <job-dir>/history-before-write.json
```

候选以小红书稳定笔记 ID 去重，不以会变化的 `xsec_token` 去重。历史索引中的作品不再
抓详情、不再下载封面，也不能换一个 token 后重复写入。

## 2. 查看素材

多组图片先生成联系表并实际查看：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/make_contact_sheet.ps1 `
  -Folders <folder1>,<folder2> -Output <contact-sheet.jpg>
```

视频抽取多个代表帧。先写肉眼可见的服装、长短、颜色、材质、场景、光线和动作，最后写
氛围。把画像和两个搜索词保存：

```powershell
python scripts/run_pipeline.py set-profile --job-dir <job-dir> `
  --material-id <id> --profile-json <profile.json>
```

## 3. 小批量搜索

每批最多两组，每组两个宽词，命令由本包直接提供：

```powershell
python scripts/xhs_client.py search --query "<宽词>" --output <search.json>
```

结果优先近 183 天，互动高只是筛选条件之一。最终顺序是服装版型、场景姿势、氛围、日期和
互动。安全验证出现后停止本批，不继续打开页面。

## 4. 逐篇详情和封面

候选必须使用搜索结果中的完整链接，保留 `xsec_token`：

```powershell
python scripts/xhs_client.py note --url "<完整链接>" --output <note.json>
python scripts/xhs_client.py cover --url "<完整链接>" --output <cover.webp>
```

打开详情前可以对单条候选做强制预检：

```powershell
python scripts/feishu_client.py check-url --url "<完整链接>"
```

返回 `duplicate: true` 时立即淘汰并换下一条。

详情里收集标题、正文、作者、日期、点赞、收藏和公开标签。搜索摘要不能作为最终数据。没有
公开标签且正文无 `#` 时使用精确的无标签标记。

## 5. 选择和自然化

每组保留五篇。先保留原帖有效的表达结构，再换成用户素材的真实衣服和场景。读取
`rewrite-guide.md` 处理改写标题、匹配理由和素材说明；原帖事实字段保持不动。

## 6. 飞书配置、写入和回读

首次配置：

```powershell
python scripts/feishu_client.py configure --url "<Base URL>"
python scripts/feishu_client.py template --output <record.json>
```

补全 record JSON 后写入：

```powershell
python scripts/feishu_client.py write --record <record.json> `
  --benchmark-cover <cover.webp> --material-cover <material.jpg>
```

客户端实时读取字段，按完整作品链接查重，上传两类附件并回读。成功后保存断点：

```powershell
python scripts/run_pipeline.py checkpoint --job-dir <job-dir> --material-id <id> `
  --source-url <url> --record-id <record-id>
```

## 7. 最终验收

把新记录回读结果保存为 JSON，运行：

```powershell
python scripts/run_pipeline.py verify --records <records.json> `
  --history <job-dir>/history-before-write.json --expected-per-material 5
```

本地通过后仍以飞书回读为最终证明，因为本地 JSON 不能证明附件已经被飞书接受。
