"""Prepare and authorize the bundled Windows Feishu MCP in a user workspace."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


BUNDLE = Path(__file__).resolve().parents[1] / "assets/windows-codex"


def launcher(workspace):
    return ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
            str(BUNDLE / "scripts/start-feishu-mcp.ps1"), "-Workspace", str(workspace)]


def prepare(workspace, env):
    import msvcrt

    node = shutil.which("node")
    npm = shutil.which("npm.cmd")
    if not node or not npm:
        return "node_or_npm_missing"
    version = subprocess.check_output([node, "--version"], cwd=workspace, env=env, text=True).strip()
    if int(version.removeprefix("v").split(".")[0]) < 20:
        return "node_version_unsupported"

    git = shutil.which("git")
    if git and subprocess.run([git, "rev-parse", "--is-inside-work-tree"], cwd=workspace,
                              capture_output=True, env=env).returncode == 0:
        for private in ("config.conf", "article-status.json", ".runtime/"):
            ignored = subprocess.run([git, "check-ignore", "-q", "--", private], cwd=workspace, env=env)
            if ignored.returncode != 0:
                return "workspace_files_need_git_ignore"

    runtime = workspace / ".runtime/feishu-mcp"
    runtime.mkdir(parents=True, exist_ok=True)
    manifests = {name: (BUNDLE / name).read_bytes() for name in ("package.json", "package-lock.json", ".npmrc")}
    fingerprint = hashlib.sha256(b"\0".join(manifests.values())).hexdigest()
    stamp = runtime / "installed.sha256"
    cli = runtime / "node_modules/@larksuiteoapi/lark-mcp/dist/cli.js"
    with (runtime / "prepare.lock").open("a+b") as lock:
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return "prepare_in_progress"
        if not (cli.is_file() and stamp.is_file() and stamp.read_text(encoding="ascii") == fingerprint):
            stamp.unlink(missing_ok=True)
            for name, content in manifests.items():
                (runtime / name).write_bytes(content)
            result = subprocess.run([npm, "ci", "--no-audit", "--no-fund", "--fetch-retries=1",
                                     "--fetch-timeout=20000", "--cache", str(workspace / ".runtime/npm-cache")],
                                    cwd=runtime, env=env, capture_output=True, timeout=180)
            if result.returncode or not cli.is_file():
                return "dependency_install_failed"
            stamp.write_text(fingerprint, encoding="ascii")
    config = workspace / "config.conf"
    try:
        with config.open("xb") as target:
            target.write((BUNDLE / "config.conf.example").read_bytes())
        return "app_configuration_required"
    except FileExistsError:
        return "prepared"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "check", "login"))
    parser.add_argument("--workspace", required=True, type=Path)
    args = parser.parse_args()
    if sys.platform != "win32" or not shutil.which("powershell.exe"):
        parser.error("This setup requires Windows PowerShell")
    if not args.workspace.is_absolute() or not args.workspace.is_dir():
        parser.error("--workspace must be an existing absolute directory")
    workspace = args.workspace.resolve()
    env = {key: value for key, value in os.environ.items()
           if key.upper() not in {"APP_ID", "APP_SECRET", "USER_ACCESS_TOKEN", "DEBUG", "NODE_OPTIONS"}}
    try:
        if args.action == "prepare":
            status = prepare(workspace, env)
        else:
            login = args.action == "login"
            result = subprocess.run([*launcher(workspace), "-Login" if login else "-Check"],
                                    cwd=workspace, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=75 if login else 15)
            output = result.stdout
            if result.returncode == 0 and (not login or b"Successfully logged in" in output):
                status = "authorized" if login else "ready"
            elif b"config.conf" in output:
                status = "app_configuration_required"
            elif b"EADDRINUSE" in output:
                status = "callback_port_unavailable"
            elif b"Waiting for authorization" in output:
                status = "authorization_not_completed"
            else:
                status = "login_failed" if login else "check_failed"
    except subprocess.TimeoutExpired:
        status = "timeout"
    except (OSError, ValueError, subprocess.CalledProcessError):
        status = "setup_failed"
    print(json.dumps({"status": status}))
    return int(status not in {"ready", "prepared", "authorized"} and
               (args.action != "prepare" or status != "app_configuration_required"))


if __name__ == "__main__":
    raise SystemExit(main())
