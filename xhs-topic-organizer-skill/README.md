# xhs-topic-organizer-skill

一个可分享、可续跑的小红书服装选题 Skill：看本地素材，找近期对标，读取真实详情，改写成
自然中文，并把文本、数据和两类封面写入飞书多维表格。

## 3.0 有什么不同

不再要求另外安装 `agent-reach`、`lark-base`、`humanizer-zh` 或 `mediacrawler`。
所需命令行组件由 Skill 自己安装在 `.runtime/`，自然化和飞书操作规则也已内置。

仍有两项必须由每位使用者自己完成一次：

1. 在 Chrome 登录小红书并连接 OpenCLI Browser Bridge。
2. 给 Lark CLI 授权访问自己的飞书多维表格。

账号 cookie、验证码和 OAuth token 不会被打包或共享。

## 安装

### Codex / Agents

```bash
npx skills add https://github.com/ay3775719-hub/XHC --skill xhs-topic-organizer-skill
```

安装后新开一个任务，直接输入：

```text
/xhs-topic-organizer-skill D:/素材/8月/1，按我们流程走，写进这个飞书表格：<URL>
```

Skill 第一次运行会自动检查环境。`runtime_ready: false` 时才需要安装；
`browser_ready` 或 `feishu_ready` 为 false 时按提示完成当前使用者自己的登录授权。也可以手动执行：

```powershell
python scripts/bootstrap.py install
python scripts/bootstrap.py doctor
```

### 本地目录安装

Windows：

```powershell
.\install.ps1
```

macOS / Linux：

```bash
sh ./install.sh
```

## 第一次授权

飞书：

```powershell
python scripts/feishu_client.py configure --url "<你的飞书多维表格 URL>"
```

小红书：保持 Chrome 已登录小红书，完成 Browser Bridge 连接后运行：

```powershell
python scripts/xhs_client.py doctor
```

详细说明见 `references/setup-guide.md`。

## 验证安装

```powershell
python scripts/run_evals.py --validate
python scripts/run_pipeline.py --help
python scripts/bootstrap.py doctor
```

## 安全边界

只读取用户可见的公开内容，控制频率，不绕过验证码、登录或平台安全限制。真实标签、互动数和
链接必须来自详情页，缺失时保持待补。飞书附件字段上传真实图片，不用文本 URL 冒充附件。

## License

MIT。第三方运行时及其许可证见 `THIRD_PARTY.md`。
