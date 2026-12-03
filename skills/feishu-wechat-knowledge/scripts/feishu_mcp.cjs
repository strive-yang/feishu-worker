// Use the bundled official MCP over stdio when the host has no Feishu connection.
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');

function readResult(result) {
  const data = result.content.filter(part => part.type === 'text').map(part => {
    try { return JSON.parse(part.text); } catch { return part.text; }
  });
  const value = data.length === 1 ? data[0] : data;
  const code = Number.isInteger(value?.code) ? value.code : undefined;
  if (!result.isError && !value?.errorMessage && (!code || code === 0)) return { result: value };
  const message = String(value?.errorMessage ?? value?.msg ?? value?.message ?? value);
  if ([99991668, 99991679].includes(code) || /user_access_token.*(invalid|expired)/i.test(message)) {
    return { error: 'authorization_required', code };
  }
  // OAuth instructions, diagnostics, and request headers can contain credentials.
  return { error: /permission|forbidden|access denied/i.test(message) ? 'permission_denied' : 'tool_failed', code };
}

async function main() {
  const [workspace, action, name] = process.argv.slice(2);
  if (process.platform !== 'win32' || !workspace || !path.isAbsolute(workspace) ||
      !['list', 'schema', 'call'].includes(action) || (action !== 'list' && !name)) {
    return { error: 'usage', usage: 'node feishu_mcp.cjs <absolute-workspace> list|schema|call [tool-name]' };
  }
  const runtime = path.join(workspace, '.runtime/feishu-mcp');
  if (!fs.existsSync(path.join(runtime, 'installed.sha256'))) return { error: 'prepare_required' };
  const localRequire = createRequire(path.join(runtime, 'package.json'));
  const { Client } = localRequire('@modelcontextprotocol/sdk/client/index.js');
  const { StdioClientTransport } = localRequire('@modelcontextprotocol/sdk/client/stdio.js');
  const launcher = path.resolve(__dirname, '../assets/windows-codex/scripts/start-feishu-mcp.ps1');
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) =>
    !['APP_ID', 'APP_SECRET', 'USER_ACCESS_TOKEN', 'DEBUG', 'NODE_OPTIONS'].includes(key.toUpperCase())));
  const transport = new StdioClientTransport({
    command: 'powershell.exe',
    args: ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', launcher, '-Workspace', workspace],
    cwd: workspace, env, stderr: 'ignore',
  });
  const client = new Client({ name: 'feishu-wechat-knowledge', version: '0.1.0' });
  const input = action === 'call' ? JSON.parse(fs.readFileSync(0, 'utf8').replace(/^\uFEFF/, '')) : {};
  if (!input || typeof input !== 'object' || Array.isArray(input)) return { error: 'invalid_arguments' };
  try {
    await client.connect(transport, { timeout: 10000 });
    if (action === 'call') {
      return readResult(await client.callTool({ name, arguments: { ...input, useUAT: true } },
        undefined, { timeout: 40000 }));
    }
    const tools = [];
    let cursor;
    do {
      const page = await client.listTools(cursor ? { cursor } : {}, { timeout: 10000 });
      tools.push(...page.tools);
      cursor = page.nextCursor;
    } while (cursor);
    if (action === 'list') return { tools: tools.map(tool => tool.name) };
    const schema = tools.find(tool => tool.name === name)?.inputSchema;
    return schema ? { inputSchema: schema } : { error: 'tool_unavailable' };
  } finally {
    await client.close();
  }
}

main().catch(error => ({ error: 'mcp_request_failed', code: Number.isInteger(error.code) ? error.code : undefined }))
  .then(result => {
    console.log(JSON.stringify(result));
    if (result.error) process.exitCode = 1;
  });
