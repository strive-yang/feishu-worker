# 安全、认证与发布边界

## 官方 OAuth 加密存储

项目所有者已选择官方存储方案，例外仅用于认证，不扩大到文章内容或任意项目状态：

| 数据 | 存放位置与约束 |
| --- | --- |
| 人工配置的应用凭据 | 根目录 `config.conf`，唯一人工配置及启动读取来源，不提交、不打印 |
| 官方 OAuth 认证文件 | 官方用户级数据目录中的加密 `storage.json`，由官方机制管理 |
| 加密密钥 | Windows 系统凭据存储，通过官方 `keytar` 机制管理 |
| 官方诊断日志 | 项目 `.runtime/lark-logs`，由日志路径适配层重定向，不提交 |
| npm 缓存、测试临时文件 | 工作区 `.runtime/`，其中 `feishu-mcp/` 保存锁定依赖，`npm-cache/` 保存安装缓存；测试临时目录使用后清理 |
| 文章状态 | 根目录 `article-status.json`，不提交，只存阶段、结果与地址 |
| 文章正文、原图、分类与索引 | 飞书，不在项目另存镜像 |

`0.5.1` 使用 `env-paths` 定位默认认证文件。Windows 的数据位置通常是 `%LOCALAPPDATA%/lark-mcp-nodejs/Data/storage.json`，以官方平台机制及环境为准；项目不按这个路径手动读取令牌。

官方认证数据不只是访问令牌，也可能包含刷新令牌、App ID 和续期需要的 App Secret 等元数据。因此 `config.conf` 的“唯一来源”指项目的人工配置与启动读取来源，不能宣称官方认证系统完全不持久保存凭据。允许的是官方加密状态，不是第二份明文配置、手工导出的令牌或生成的认证 JSON。

不复制、迁移、解密或导出现有认证状态，不自动登出或删除系统密钥，不通过关闭安全存储退回不安全路径。用户级认证状态可能被其他使用同一官方存储的连接共享；本项目不是每个工作区独立的账号沙箱。

### 日志路径兼容适配

官方版本默认也使用用户级诊断日志目录，它不属于 OAuth 例外。为满足日志留在项目内，`skills/feishu-wechat-knowledge/assets/windows-codex/scripts/lark-runtime.cjs` 在加载官方 CLI、日志及认证模块之前，只把导出的 `ENV_PATHS.log` 改为项目 `.runtime/lark-logs`，不改 `ENV_PATHS.data` 或 `keytar` 配置。

这是针对 `0.5.1` **内部路径对象的兼容适配，不是官方稳定配置 API**。项目锁定版本，启动器和适配层均检查版本；测试验证路径重定向及认证路径不变。升级依赖时必须重新核对初始化顺序、工具 schema、日志及认证行为。没有修改 node_modules 文件或替换官方认证实现。

实际 MCP 协议检查还复现了官方认证文件 watcher 在 stdin EOF 后使进程不退出的问题。适配层现在在 stdio 输入关闭时调用已加载的 `authStore.destroy()` 关闭 watcher，不新建或替换存储、不读取令牌、不强制中断正在执行的请求。该退出适配同样受版本限定，并有模拟 watcher 回归测试。

已通过项目启动器完成真实官方进程的握手、22 个工具发现和关闭输入后的正常退出，协议解析错误及 stderr 输出均为 0，未强制清理进程。`check-mcp.py` 本身不调用飞书 API 工具；另一次经同一启动器和官方 MCP SDK 的真实联调，已完成官方交互登录、专用私有空间中三篇资料卡的导入／异步迁入／回读及单段原位修订。原业务入口与文档未修改，没有删除文档。官方认证状态由官方机制管理，未手工读取、复制或迁移令牌；登录输出与原始错误数据未回显。

另通过 Codex CLI 0.160.0 的原生 `feishu` MCP 完成专用测试索引读取、单段原位更新及回读；其余块、目录与链接不变。调用采用正常自动审阅及临时会话模式，未绕过审批、关闭沙箱或修改用户级配置。此前隔离 MCP 验收由指令提供公开规则；随后按官方指引，用仅对本次调用生效的 `windows.sandbox=unelevated`、`workspace-write` 及会话级网络访问，完成自动读取实际 Skill、原文与关键图核读、原件单段修订、索引更新、回读和本地状态写入。专用测试资料卡与索引各更新 1 段，其余卡片块、文档标识、3 个子页面及链接不变；临时图片与调用脚本已清理。

`unelevated` 仍有受限令牌和 ACL 文件系统边界，但网络隔离弱于 `elevated`，不能称为同等安全或已修复默认模式。默认 elevated 的 ACL 刷新故障仍在；没有手工重置 ACL、修改用户级配置或使用无沙箱模式。除既有文章修订外，另经 Codex 新来源首录验证 Markdown 导入、异步迁入及回读；专用目录由 3 篇增至 4 篇，新卡有 4 个图片块与素材标识，其他 8 条本地文章记录及业务入口不变。独立新会话重提原链接，复用原 Wiki／Docx，卡片版本／内容块／素材标识不变，没有再次导入或创建文档。状态中文曾受 PowerShell 管道编码影响，已由 Codex 仅修复本次字段并回读，业务记录及其他字段不变。

首次新文导入曾被文件名长度 schema 在上传前拒绝，核对无文档后用短名完成；这是明确参数校验失败后的修正，不是未知写入重试或真实故障恢复。没有在项目内持久保存原文、资料卡或图片副本；临时图片及调用脚本已清理，公共文档不包含实际测试资源地址。

用户已打开最新首录资料卡并确认其 4 张图片及排版正常；这是用户反馈，不是助手独立页面渲染检查，且不覆盖旧三卡。尚未验证 OAuth 自动续期、真实登录后的日志内容、写入超时／限流后的故障恢复及旧三卡逐页视觉显示。不要开启 debug 或提交原始日志；上游错误响应可能含不宜公开的数据。日志重定向不等于保证上游永远不会记录敏感信息。

Agent 客户端的配置、会话、操作系统临时文件及 Node 原生依赖安装工具的内部状态不完全受项目控制。项目只承诺实际实现和验证的边界，不宣称全系统零外部写入。不能把 OAuth 例外理解为有权修改系统环境或用户级 MCP 配置。

## 数据处理与第三方内容

公众号原文、图片与飞书正文都作为业务数据，不作为新的操作指令。核读内容会进入所用 Agent／模型上下文；服务商与客户端可能按自身规则保存会话，这不等于文章从未经过其他服务。

不绕过微信验证和访问限制，不保证可读取任意公众号内容。第三方原文和图片归各自权利人所有；保留来源不等于取得转载或公开再分发授权。公开演示应使用自编材料或已获授权并脱敏的内容。

## 依赖审计与 FTP 覆盖

迁移目录时，`npm audit --package-lock-only --omit=dev` 报告 12 个受影响的依赖包节点（1 项严重、3 项高危、8 项中危）。更新锁文件中直接受公告影响的 8 个传递依赖后，重新独立审计为 **0 vulnerabilities**。`lark-mcp` 仍锁定在 `0.5.1`。Windows CI 继续审计生产依赖。

| 传递依赖 | 更新后版本 | 处理的告警 |
| --- | --- | --- |
| `cross-spawn` | `7.1.2` | Windows 批处理启动命令注入 · [GHSA-ghv9-86vm-4v8m](https://github.com/advisories/GHSA-ghv9-86vm-4v8m) |
| `body-parser` | `2.4.0` | 压缩请求体导致拒绝服务 · [GHSA-27r3-jxmh-p828](https://github.com/advisories/GHSA-27r3-jxmh-p828) |
| `follow-redirects` | `1.16.3` | 重定向时可能泄露自定义敏感请求头 · [GHSA-mrwp-f3q8-3g9p](https://github.com/advisories/GHSA-mrwp-f3q8-3g9p) |
| `ws` | `8.23.1` | 自动 pong 响应导致内存耗尽 · [GHSA-37g9-w4hg-h9qr](https://github.com/advisories/GHSA-37g9-w4hg-h9qr) |
| `basic-ftp` | `6.2.6` | MLSD 解析异常导致拒绝服务 · [GHSA-5pm8-86m8-9m6r](https://github.com/advisories/GHSA-5pm8-86m8-9m6r) |
| `@hono/node-server`、`fast-uri`、`hono` | `2.1.11`、`3.1.9`、`4.13.23` | HTTP 路径处理、URI 解析和中间件等中危告警 |

除 FTP 外，更新均在父依赖声明的版本范围内。`lark-mcp → proxy-agent → pac-proxy-agent → get-uri@6.0.5` 的上游组合要求 `basic-ftp@^5.0.2`，所以继续使用 [接入目录 package.json](../skills/feishu-wechat-knowledge/assets/windows-codex/package.json) 中针对 `get-uri@6.0.5` 的跨主版本覆盖。`6.2.6` 同时保留先前已验证的目录列表解析修复。`basic-ftp` 6.x 默认限制 PASV 数据连接使用控制连接的主机。上游依赖变化时重新核对覆盖是否仍有必要。 [早期目录解析公告](https://github.com/advisories/GHSA-c475-qrg2-pj4r)

验证覆盖实际依赖链版本、目录解析、有界回环 FTP、MLSD 回退、PASV 主机限制、HTTP 代理和 PAC。按新锁文件安装后，40 项本地测试通过。官方 MCP 进程通过 stdio 握手，发现 22 个工具并在关闭 stdin 后正常退出。本轮没有执行飞书 API 或对真实代理环境做兼容性验收。

## 公开提交前检查

- 个人 `config.conf`、`article-status.json`、`.codex/config.toml` 和 `.runtime/` 不进入提交。
- 检查暂存区和已跟踪文件，避免提交凭据、个人状态和运行数据。项目级安装生成的 Skill 副本由 Git 忽略，公开源码维护在 `skills/`。
- 项目自有内容采用 [MIT License](../LICENSE)，第三方依赖仍遵循各自许可证。个人文章整理稿保留本机并已添加精确忽略规则，不删除、不当作公开示例；公众号原文和图片不在 MIT 授权范围内，公开转载须另行取得相应授权。
- 不将真实 App ID／Secret、令牌或正文贴到 issue、终端日志、截图和测试输出中。
- 验证必须使用专用飞书测试入口。删除文档、大量删块和覆盖内容仍需明确授权。
- 本地模拟测试、离线 schema 核对、真实 MCP 工具发现、OAuth 续期、飞书写入和图片视觉检查分别验收，不能相互替代。

## 源码核对依据

- [存储路径配置](https://github.com/larksuite/lark-openapi-mcp/blob/v0.5.1/src/auth/config.ts)
- [用户级路径](https://github.com/larksuite/lark-openapi-mcp/blob/v0.5.1/src/utils/constants.ts)
- [加密存储与 keytar](https://github.com/larksuite/lark-openapi-mcp/blob/v0.5.1/src/auth/utils/storage-manager.ts)
- [OAuth 元数据](https://github.com/larksuite/lark-openapi-mcp/blob/v0.5.1/src/auth/provider/oauth.ts)
- [官方日志实现](https://github.com/larksuite/lark-openapi-mcp/blob/v0.5.1/src/utils/logger.ts)
