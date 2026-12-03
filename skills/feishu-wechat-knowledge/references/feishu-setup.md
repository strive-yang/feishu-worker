# 首次连接飞书与绑定归档位置

## Agent 先确定用户需要做哪一步

1. 从当前工作区读取 `article-status.json` 的 `index.document_url`。有已绑定入口就复用，除非用户指定新入口。缺入口时，请用户发一个自己能编辑的飞书知识库页面链接。用户还没有总索引时，引导他在自己的知识库中创建一个空白页面，再贴链接。用户明确指定目标并授权创建时，才在该目标下创建。已有地址访问失败时先排查授权和页面权限。
2. 发现宿主已连接的用户身份飞书 MCP。对当前目标先验证 Wiki 解析、读取和本次所需写入工具。能用就继续归档。Windows 上若宿主没有可用连接，走下方随包接入。其他平台使用宿主支持的飞书连接，核对实际工具与权限后继续。
3. 对确认的 Wiki 链接调用节点详情，回读实际 Docx 正文、空间和子节点列表。若用户给的是 Docx 链接，核对它已有等价的 Wiki 节点和规范地址，再将实际 Wiki 页面地址保存到工作区 `article-status.json` 的 `index.document_url`，记录核验时间。保留其他状态字段。该 URL 只随工作区状态保存，公共技能中使用空模板。之后收到同一工作区的文章链接，直接复用绑定结果。

## Windows 上由 Agent 完成接入

下面的 `<技能目录>` 和 `<工作区>` 都替换成绝对路径。使用当前任务的工作区，不从安装目录推断位置。在 Git 工作区先确保本地 `config.conf`、`article-status.json` 和 `.runtime/` 已被忽略。若仍未忽略，先补齐工作区忽略规则。项目已有配置时直接保留。

```powershell
python -B "<技能目录>/scripts/feishu_setup.py" prepare --workspace "<工作区>"
python -B "<技能目录>/scripts/feishu_setup.py" check --workspace "<工作区>"
```

`prepare` 用随包锁文件安装官方 `lark-mcp` 到工作区 `.runtime/feishu-mcp`，所需环境是 Windows PowerShell、Node.js 20+、npm、Python 3.10+ 和网络。缺少 `config.conf` 时创建占位模板。`check` 验证本地应用配置和依赖，只返回状态。可以重试准备步骤，已有应用配置会被复用。遇到 `workspace_files_need_git_ignore` 时，检查这三项是否已跟踪或漏了忽略规则。已有跟踪文件须按工作区规则处理。

`app_configuration_required` 表示用户需要在本机填写或修正应用配置。用用户已有且可以访问目标知识库的自建应用优先；没有应用时，引导用户在飞书开放平台创建或让管理员配置。在平台开通用户身份权限 `docx:document`、`drive:drive`、`wiki:wiki` 和 `offline_access`，按平台要求发布，再设置 `http://localhost:3000/callback`。用户只在工作区 `config.conf` 填入 `APP_ID` 和 `APP_SECRET`，Agent 通过 `check` 判断是否就绪。不要让用户在聊天中粘贴凭据。 [飞书开放平台](https://open.feishu.cn/app) · [官方 Windows 启动器](../assets/windows-codex/scripts/start-feishu-mcp.ps1)

`check` 就绪后，可先用当前连接读取已绑定入口，以复用仍有效的授权。首次授权、令牌已失效或 scope 变更时，Agent 提示用户准备在浏览器确认后启动官方流程。用户在浏览器用应有权限的账号确认授权，Agent 等待 `authorized` 后继续核验入口。`callback_port_unavailable` 时检查本机 3000 端口是否被另一个授权会话占用。`authorization_not_completed` 或 `timeout` 时报告当前结果，确认用户准备好后再发起。授权失败、权限拒绝和目标不可访问分别处理。已有连接返回权限错误时，先排查原连接及目标，不能静默改用另一个账户。

```powershell
python -B "<技能目录>/scripts/feishu_setup.py" login --workspace "<工作区>"
```

## 当前会话调用飞书

宿主没有直接发现飞书工具时，Agent 使用随包的本地客户端，通过同一个官方 MCP 启动器发起 stdio 调用。普通使用无需为 Codex 注册一个新服务器或重启会话。`list` 确认工具发现，`schema` 按名称查看单个工具的输入，`call` 从 UTF-8 标准输入接收一个参数对象。它只使用选定工作区的配置及官方 OAuth 状态，调用采用用户身份。

```powershell
node "<技能目录>/scripts/feishu_mcp.cjs" "<工作区>" list
node "<技能目录>/scripts/feishu_mcp.cjs" "<工作区>" schema wiki_v2_space_getNode

$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
@{ params = @{ token = '<已选 Wiki 页面节点标识>'; obj_type = 'wiki' } } |
    ConvertTo-Json -Depth 8 -Compress |
    node "<技能目录>/scripts/feishu_mcp.cjs" "<工作区>" call wiki_v2_space_getNode
```

`result` 包含工具返回内容，按对应 schema 解析。`authorization_required` 表示需要浏览器授权。`permission_denied` 或有 API 错误码时核对应用权限、OAuth scope 和页面权限。工具发现、登录和实际访问目标页分别确认。写入请求若报 `mcp_request_failed` 或超时，先通过节点、文档地址、任务状态或列表确认是否已生效，再考虑续作。

若宿主支持原生 MCP 注册，并且用户希望也在客户端的工具列表中看到 `feishu`，可在项目级配置把 `powershell.exe` 指向随包启动器，传 `-Workspace` 和绝对工作区路径。已有配置先读取并保留，用户级配置由客户端和用户管理。官方 OAuth 存储可能在用户目录保存加密状态，日志与安装缓存位于选定工作区 `.runtime/`。
