# feishu-worker

**面向已有 Codex 等 Agent 工具的用户，将微信公众号技术文章整理为易懂、可汇报、可迁移使用的知识资料卡，并通过飞书 MCP 归档到个人知识库。**

核心交付是可单独安装的 [feishu-wechat-knowledge Skill](skills/feishu-wechat-knowledge/SKILL.md)。下载完整 Skill 后，给 Agent 发公众号链接即可开始。Skill 会复用已有的飞书连接，也附带 Windows 上可直接调用的官方 MCP。

## 能做什么

- 核读公众号原文，提取标题、来源、正文和图片地址，识别验证页与不完整内容。
- 围绕核心问题组织背景、方法、证据、适用边界和实践建议，形成汇报式资料卡，而不是固定栏目填空。
- 按需核对论文、代码等一手来源，区分实际核验、公众号转述及整理者建议。
- 归档到用户指定且已核验的飞书总索引下，维护文章子页面与索引链接。
- 修订原文档，处理失败与未知阶段，回读正文和目录关系，避免自动生成重复版本。

项目开发及仓库内的云文档操作约束见 [AGENTS.md](AGENTS.md)。

## 当前状态与支持边界

| 项目 | 状态 |
| --- | --- |
| 操作系统 | Windows；本地测试环境为 Windows PowerShell、Node.js 22、Python 3.12 |
| Agent | Codex CLI 0.160.0 已在官方 `unelevated + workspace-write` 备用沙箱中通过原件修订、新文章导入／迁入及新会话同链接去重复用；默认 elevated 的 ACL 刷新故障仍未修复 |
| MCP | 固定 `lark-mcp@0.5.1`，提交锁文件，启动时不使用 npx 下载 |
| 本地测试 | 覆盖配置、公众号解析、日志适配、FTP／代理、模拟 stdio 及导入文件名 schema 边界 |
| 实际 MCP 协议 | 通过项目启动器完成握手、22 个工具发现及 stdin 关闭后退出；另通过同一启动器与官方 MCP SDK 完成真实 API 调用 |
| 真实飞书验收 | 官方 SDK 三类样例及 Codex 新文章首次收录／迁入／同链接去重通过；原样例 7 图、新卡 4 图结构已核验；用户确认新卡 4 图与排版正常，旧三卡未逐页视觉回归；续期及真实故障恢复未验证 |
| 安全审计 | 更新传递依赖后，当前锁文件审计为 0 项告警，详见 [安全说明](docs/security.md) |
| 发布阶段 | 已发布 [v0.1.0-preview.1](https://github.com/strive-yang/feishu-worker/releases/tag/v0.1.0-preview.1)；该版本的 [Windows CI](https://github.com/strive-yang/feishu-worker/actions/runs/38830573994) 已通过 |

其他 Agent 客户端及非 Windows 平台尚未完成端到端验收。

## 工作方式

```text
公众号链接
  → Agent 核读原文与必要的一手来源
  → 汇报式知识资料卡
  → 官方飞书 MCP 写入／修订
  → 总索引父页面 → 文章子页面
  → 回读正文、来源、目录与索引
  → 本地更新 article-status.json
```

资料卡先回答一个核心问题，再按文章内容展开。论文、工程案例、产品评测可以有不同章节；不强制三个知识点、七个模块或固定字数。重要数字就近说明条件与来源；读不到的资料不伪装成已经核验。

## 安装 Skill

安装整个 [`skills/feishu-wechat-knowledge`](skills/feishu-wechat-knowledge)，包括随附的脚本和参考资料。Codex 的项目级安装目录是 `.agents/skills/feishu-wechat-knowledge`，用户级安装可使用用户主目录下的同名路径。在仓库内使用时，可从根目录运行以下命令创建项目级安装副本：

```powershell
$skillHome = Join-Path (Get-Location) '.agents/skills'
$installedSkill = Join-Path $skillHome 'feishu-wechat-knowledge'
if (-not (Test-Path -LiteralPath $installedSkill)) {
    New-Item -ItemType Directory -Path $skillHome -Force | Out-Null
    Copy-Item -LiteralPath './skills/feishu-wechat-knowledge' -Destination $installedSkill -Recurse
}
```

重新加载 Agent 会话，使用 `$feishu-wechat-knowledge`。已有安装时，更新前请核对本地修改并更新原安装副本。使用其他 Agent 时，将同一个完整技能目录放到该客户端支持的安装位置。

安装后，直接发一条消息：

```text
使用 $feishu-wechat-knowledge 把这个公众号链接归档到飞书：<公众号原链接>
```

Agent 会检查现有连接和归档入口。第一次使用时，把自己有编辑权限的飞书知识库页面链接发给 Agent。若 Windows 上还没有飞书 MCP，Agent 会准备本地连接。需要自建应用时，在本机填写 `config.conf`，再按 Agent 提示在浏览器确认授权。同一工作区后续只需发公众号链接。已有归档入口和凭据继续复用。 [首次连接与绑定说明](skills/feishu-wechat-knowledge/references/feishu-setup.md)

文章按「原文发布日期｜标题」命名，同日多篇通过标题和原链接区分。

## 本地测试

```powershell
python -B -m unittest discover -s tests -v
```

测试使用项目内临时目录、合成配置、自编页面和仅绑定 `127.0.0.1` 的 FTP／HTTP 服务，不读取真实凭据、不请求真实公众号或飞书，不保存用户文章内容。包含经实际 MCP 依赖链解析的 FTP 安全回归与代理兼容检查。Windows 之外会跳过 PowerShell 测试。

[Windows CI](.github/workflows/tests.yml)用 Skill 自带的准备命令安装依赖，从仓库根目录运行测试，再审计工作区运行目录里的锁文件。测试环境为 Node.js 22 和 Python 3.12，无需飞书凭据。

需要检查实际官方 MCP 握手、工具发现和关闭行为时，可单独运行：

```powershell
python -B .\integrations\windows-codex\scripts\check-mcp.py
```

此命令通过项目启动器读取现有配置，只发送 `initialize`、`notifications/initialized` 和分页 `tools/list`。官方进程可能初始化已批准的认证存储。检查结果仅用于确认握手、工具发现和关闭行为。

安全审计命令（发现告警时会非零退出）：

```powershell
Push-Location .\.runtime\feishu-mcp
try { npm.cmd audit --package-lock-only --omit=dev --cache ../npm-cache } finally { Pop-Location }
```

## 数据、隐私与限制

- 文章正文、原图、分类与总索引只持久保存到飞书；本地 `article-status.json` 只保存来源、处理阶段、结果和地址。
- `config.conf`、个人状态、个人 `.codex/config.toml`、依赖及运行目录不应提交。忽略规则不会自动移除已暂存或已跟踪的文件，首次发布前必须检查索引。
- 原文及飞书内容会进入所用 Agent／模型的处理上下文；模型服务商和客户端自身的会话保留机制不由本项目控制。不要把敏感文章交给未经批准的模型服务。
- 不绕过微信验证、登录或访问控制。页面解析成功只表示提取到了结构，不保证内容完整或结论正确。
- 图片地址存在、图片块存在、视觉显示正常是不同检查；不保证任意图片上传下载或所有原图都能嵌入。
- 项目自有代码、技能规则与说明文档采用 [MIT License](LICENSE)。第三方依赖遵循各自许可证，公众号原文和图片归各自权利人所有，不因项目开源而获得转载授权。项目不附带个人文章库。

## 项目文件

```text
skills/feishu-wechat-knowledge/  # 可独立安装的 Skill，含飞书接入与锁文件
integrations/windows-codex/     # 已有项目配置的兼容入口和协议检查
scripts/start-feishu-mcp.ps1    # 旧客户端配置使用的转发入口
docs/                          # Windows 接入与安全说明
tests/                         # 仓库回归测试
```
