param(
    [switch]$Login,
    [switch]$Check
)

# Keep existing project MCP configurations working after the integration move.
& (Join-Path $PSScriptRoot "../integrations/windows-codex/scripts/start-feishu-mcp.ps1") @PSBoundParameters
exit $LASTEXITCODE
