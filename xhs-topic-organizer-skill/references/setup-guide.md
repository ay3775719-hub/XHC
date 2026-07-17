# 首次运行与授权

3.0 版把可分发的能力都放进了 Skill，但账号身份不能安全共享。每位使用者只需做一次自己的
登录和授权，不需要再安装四个协作 Skill。

## 一键安装运行时

在 Skill 目录运行：

```powershell
python scripts/bootstrap.py install
python scripts/bootstrap.py doctor
```

安装器优先复用电脑上的 Node；没有时下载官方便携版并校验 SHA256。OpenCLI 和 Lark CLI
固定版本安装到 `.runtime/`，不会污染全局 npm，也不会修改别人的 Skill。

## 小红书登录

小红书读取通过 Chrome 当前使用者自己的登录状态完成。保持 Chrome 打开并登录小红书，连接
OpenCLI Browser Bridge，然后运行：

```powershell
python scripts/xhs_client.py doctor
```

有多个 Browser Bridge profile 时，搜索、详情和封面命令加：

```text
--profile <profile-name>
```

如果页面出现安全验证、短信、二维码或 300011/300013，客户端会停止。使用者在浏览器手动
完成后再继续。不要把创建者的 cookie 或浏览器目录压进 zip，也不要通过换号轮询规避限制。

## 飞书授权

运行：

```powershell
python scripts/feishu_client.py configure --url "<自己的飞书多维表格 URL>"
```

Lark CLI 首次调用会提示当前使用者完成飞书授权。授权成功后，客户端只在用户目录保存 Base
的资源坐标和字段映射，不保存密码、cookie 或 OAuth token。真实令牌由官方 Lark CLI 自己的
凭据存储管理。

配置命令会检查表中是否有这些字段：来源标题、作品链接、点赞、收藏、发布时间、对标账号、
真实标签、关键词/方向、标题公式/类型、为什么适合你、给你的改写标题、适合你的素材、封面图、
我的视频素材封面。两个封面字段必须是附件类型。

## 朋友使用时最短流程

1. 安装这个 Skill。
2. 第一次调用时让 Skill 运行 `bootstrap.py install`。
3. 在 Chrome 登录自己的小红书并连接 Browser Bridge。
4. 把自己的飞书多维表格链接放在请求里，按提示授权一次。
5. 以后直接说“按我们流程走”。

这四步中的第 3、4 步是账号授权，不是额外 Skill 依赖。
