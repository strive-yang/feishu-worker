param(
    [switch]$Login,
    [switch]$Check
)

# Existing Codex configurations can keep this project-relative entry point.
$Workspace = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../../..")).Path
$Launcher = Join-Path $Workspace "skills/feishu-wechat-knowledge/assets/windows-codex/scripts/start-feishu-mcp.ps1"
& $Launcher -Workspace $Workspace @PSBoundParameters
exit $LASTEXITCODE
