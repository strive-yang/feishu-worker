# feishu-worker

**面向已有 Codex 等 Agent 工具的用户，将微信公众号技术文章整理为易懂、可汇报、可迁移使用的知识资料卡，并通过飞书 MCP 归档到个人知识库。**

核心交付是可单独安装的 [feishu-wechat-knowledge Skill](skills/feishu-wechat-knowledge/SKILL.md)。已有用户身份飞书 MCP 时，可在自己的工作区直接使用 Skill。仓库附带经验证的 Windows + Codex 接入，使用官方 `@larksuiteoapi/lark-mcp`。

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

宿主已有用户身份飞书 MCP 时，可以直接使用 Skill。首次提供工作区和可编辑的飞书总索引 URL；之后在同一工作区复用已有的 `article-status.json`。需要新建飞书连接时，Windows + Codex 可按下面的步骤配置。

## Windows + Codex 飞书接入

### 1. 准备环境并安装依赖

需要 Node.js **20 或更高版本**、npm、Python **3.10 或更高版本**和支持 Skill、MCP stdio 的 Agent。Python 脚本只使用标准库。

下载或克隆项目后，在项目根目录的 PowerShell 中运行：

```powershell
node --version
python --version
Push-Location .\integrations\windows-codex
try { npm.cmd ci } finally { Pop-Location }
```

接入目录的 `.npmrc` 使用公共 npm registry，并将 npm 缓存指向仓库根目录的 `.runtime/npm-cache`；不修改全局 npm 配置。可显式调整项目 registry 以适应网络条件，但应重新核对锁文件和审计结果。上游 `keytar` 依赖原生模块，安装可能需要下载预编译产物；不要通过管理员权限或全局安装来掩盖具体错误。

### 2. 配置飞书应用

在[飞书开放平台](https://open.feishu.cn/app)创建自己的应用。仅当本地文件不存在时复制模板：

```powershell
if (-not (Test-Path -LiteralPath .\config.conf)) {
    Copy-Item .\integrations\windows-codex\config.conf.example .\config.conf
}
```

在本机编辑 `config.conf`，将占位值替换为自己的应用凭据：

```ini
APP_ID=cli_your_app_id
APP_SECRET=your_app_secret
```

格式为 `KEY=VALUE`，按首个 `=` 分隔；支持空行、整行 `#` 注释及成对外层引号。必填键不可重复、缺失、为空或仍为占位值。不执行文件内容，不把真实值放入命令行或客户端 JSON。

检查本地配置和安装，不启动 OAuth、不调用飞书 API：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\integrations\windows-codex\scripts\start-feishu-mcp.ps1 -Check
```

### 3. 开通权限并授权

按 [Windows 接入说明](docs/windows-setup.md)开通用户身份权限、配置 OAuth 回调地址，并确认自己的账号可以编辑目标知识库。

需要首次授权或新增 scope 后重新授权时，关闭项目 MCP 连接，再运行：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\integrations\windows-codex\scripts\start-feishu-mcp.ps1 -Login
```

此命令启动官方浏览器授权流程。历史验收通过了交互登录及专用测试空间的 API 调用。OAuth 自动续期尚待验收。

**存储边界：** 应用配置从根目录 `config.conf` 读取；官方 OAuth 机制使用用户级加密认证文件及 Windows 系统密钥存储，这是已明确允许的例外，不要求把它迁入项目。官方诊断日志通过版本限定的适配层重定向到 `.runtime/lark-logs`，不改认证位置、不复制旧令牌。详情见 [安全说明](docs/security.md)。

### 4. 配置 Agent 的项目级 MCP

Codex 示例在 [codex-config.toml.example](integrations/windows-codex/codex-config.toml.example)。没有现有配置时才复制：

```powershell
if (-not (Test-Path -LiteralPath .\.codex\config.toml)) {
    New-Item -ItemType Directory -Path .\.codex -Force | Out-Null
    Copy-Item .\integrations\windows-codex\codex-config.toml.example .\.codex\config.toml
}
```

将其中两处 `C:/path/to/feishu-worker` 改成本项目的绝对路径；Windows 路径使用 `/`，有空格也保留在字符串内。已有配置请保留。指向旧 `scripts/start-feishu-mcp.ps1` 的连接可继续使用转发入口，安装新位置的依赖即可。

在 Agent 中信任该项目并重新加载项目配置，确认发现名为 `feishu` 的连接与文档工具。工具能发现不代表已经有 API、OAuth 或目标文档权限。其他 Agent 应在其项目级配置中调用同一 PowerShell 启动器；不自动修改用户级配置。

Codex CLI 的原生 MCP 读写与本地命令执行需要分别验收。本机 `0.160.0` 已在官方备用沙箱中完成自动读取 Skill、重读原文与关键图、修订原件、核对 Wiki／索引及更新本地状态；没有关闭沙箱或持久修改客户端配置。另已用新来源完成 Markdown 导入、异步迁入、最终父节点与索引回读，并在独立新会话重提同链接确认复用原件；没有再次导入或创建重复文档。备用模式的隔离差异、非交互审批与排障见 [Windows 接入说明](docs/windows-setup.md#codex-cli-验收与沙箱限制)。

### 5. 指定归档入口并提交文章

已有 `article-status.json` 时直接保留。首次使用可以从空状态示例初始化：

```powershell
if (-not (Test-Path -LiteralPath .\article-status.json)) {
    Copy-Item .\skills\feishu-wechat-knowledge\assets\article-status.example.json .\article-status.json
}
```

在 Agent 中给出你有编辑权限的飞书总索引页面地址和公众号链接，例如：

```text
使用 $feishu-wechat-knowledge 整理以下公众号技术文章，生成适合技术分享的汇报式资料卡。
工作区是：<填写保存本地处理状态的目录，使用当前项目时可省略>
我的总索引地址是：<填写自己的飞书 Wiki 页面地址>
文章链接是：<填写完整公众号原链接>
请先核验总索引，归档为文章子页面，并回读正文、来源和目录关系。
```

首次使用缺少入口时会先询问，不默认采用他人的知识库，也不自动创建新空间。后续复用已核验的 `index.document_url`。用户明确授权新建隔离测试入口时，按 Skill 核验并记录在同一状态文件的 `test_index` 中，不替换业务入口；只有明确的测试任务才使用它。已有文章先读再修订；删除、大量删块和覆盖仍需明确授权。

## 本地测试

```powershell
python -B -m unittest discover -s tests -v
```

测试使用项目内临时目录、合成配置、自编页面和仅绑定 `127.0.0.1` 的 FTP／HTTP 服务，不读取真实凭据、不请求真实公众号或飞书，不保存用户文章内容。包含经实际 MCP 依赖链解析的 FTP 安全回归与代理兼容检查。Windows 之外会跳过 PowerShell 测试。

[Windows CI](.github/workflows/tests.yml)在接入目录安装并审计锁定依赖，从仓库根目录运行测试。测试环境为 Node.js 22 和 Python 3.12，无需飞书凭据。

需要检查实际官方 MCP 握手、工具发现和关闭行为时，可单独运行：

```powershell
python -B .\integrations\windows-codex\scripts\check-mcp.py
```

此命令通过项目启动器读取现有配置，只发送 `initialize`、`notifications/initialized` 和分页 `tools/list`。官方进程可能初始化已批准的认证存储。检查结果仅用于确认握手、工具发现和关闭行为。

安全审计命令（发现告警时会非零退出）：

```powershell
Push-Location .\integrations\windows-codex
try { npm.cmd audit --package-lock-only --omit=dev } finally { Pop-Location }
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
skills/feishu-wechat-knowledge/  # 可独立安装的 Skill、脚本和资源
integrations/windows-codex/     # 官方 MCP 启动器、依赖锁文件、配置示例和协议检查
scripts/start-feishu-mcp.ps1    # 旧客户端配置使用的转发入口
docs/                          # Windows 接入与安全说明
tests/                         # 仓库回归测试
```
