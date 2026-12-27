"""Local Windows Codex connection summary. Python 3.11+ standard library only."""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import dataclass, field

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ required.")
import tomllib

FLAG = re.compile(r'"feature\.respect_system_proxy"\s*:\s*"?(true|false)\b')
TURN = re.compile(r'\bturn[._]id=([a-fA-F0-9-]{20,})')
TRANSPORT = re.compile(r'transport="responses_(websocket|http)"')
QUERY = """
    SELECT ts, target, feedback_log_body
    FROM logs
    WHERE process_uuid LIKE ? AND ts >= ?
      AND target IN ('feedback_tags', 'codex_core::responses_retry',
                     'codex_core::client', 'codex_api::endpoint::responses_websocket')
    ORDER BY id DESC LIMIT 1500
"""


@dataclass
class Turn:
    time: int
    transport: str = "?"
    retries: int = 0
    fallback: bool = False


@dataclass
class Summary:
    enabled: bool | None = None
    handshakes: int = 0
    retries: int = 0
    exhausted: int = 0
    fallbacks: int = 0
    turns: list[Turn] = field(default_factory=list)


def summarize(db, pid, start):
    """Keep a limited, aggregate view. The newest matching row is read first."""
    result = Summary()
    turns = {}
    for ts, target, body in db.execute(QUERY, (f"pid:{int(pid)}:%", int(start))):
        if not isinstance(body, str):
            continue
        if target == "feedback_tags" and result.enabled is None:
            match = FLAG.search(body)
            if match:
                result.enabled = match[1] == "true"
        if target.endswith("responses_websocket") and re.search(r"\bstatus=101\b", body):
            result.handshakes += 1
        retry = target.endswith("responses_retry") and "retrying response stream" in body
        fallback = target == "codex_core::client" and "falling back to HTTP" in body
        if retry:
            result.retries += 1
            if re.search(r"\bretries=5\s+max_retries=5\b", body):
                result.exhausted += 1
        if fallback:
            result.fallbacks += 1
        transport = TRANSPORT.search(body) if target == "feedback_tags" else None
        turn_id = TURN.search(body)
        if not turn_id or not (transport or retry or fallback):
            continue
        turn = turns.setdefault(turn_id[1], Turn(ts))
        if transport and turn.transport == "?":
            turn.transport = transport[1].upper()
        turn.retries += int(retry)
        turn.fallback |= fallback
    result.turns = list(turns.values())[:5]
    return result


def classify(configured, result):
    if configured is True and result.enabled is False:
        return "stale"
    if any(t.retries or t.fallback for t in result.turns[:3]):
        return "retry"
    if result.enabled is True and len(result.turns) >= 3 and all(
        t.transport == "WEBSOCKET" for t in result.turns[:3]
    ):
        return "observed"
    return "unknown"


def read_setting(path):
    if not path.is_file():
        return None
    config = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    features = config.get("features", {})
    if not isinstance(features, dict):
        raise ValueError("Invalid features table")
    value = features.get("respect_system_proxy")
    if value is not None and type(value) is not bool:
        raise ValueError("Invalid boolean")
    return value


def windows_processes():
    # Return only process identifiers, start times and broad categories.
    script = r"""
    $ErrorActionPreference = 'Stop'
    $items = Get-CimInstance Win32_Process -Filter "Name='codex.exe'" |
        Where-Object { $_.CommandLine -match '\bapp-server\b' } |
        ForEach-Object {
            $kind = if ($_.ExecutablePath -match 'OpenAI\.Codex_.*\\app\\resources\\') {
                'Desktop'
            } elseif ($_.ExecutablePath -match '\\extensions\\') { 'Editor' } else { 'Other' }
            [PSCustomObject]@{
                pidValue = $_.ProcessId
                start = [DateTimeOffset]::new($_.CreationDate).ToUnixTimeSeconds()
                kind = $kind
            }
        }
    ConvertTo-Json -Compress -InputObject @($items)
    """
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    response = subprocess.run(
        [str(exe), "-NoProfile", "-NonInteractive", "-Command", script],
        check=True, capture_output=True, timeout=20,
    )
    return json.loads(response.stdout.decode("utf-8-sig"))


def proxy_indicators():
    import winreg
    key_name = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_name) as key:
        def is_set(name):
            try:
                return bool(winreg.QueryValueEx(key, name)[0])
            except FileNotFoundError:
                return False
        return is_set("ProxyEnable"), is_set("AutoConfigURL")


def stamp(ts):
    return dt.datetime.fromtimestamp(ts).strftime("%m-%d %H:%M:%S")


def flag(value):
    return {True: "true", False: "false", None: "?"}[value]


def report(home, lang):
    def tr(zh, en):
        return en if lang else zh

    print(tr("\n本机 Codex 连接记录", "\nLocal Codex connection records"))
    manual, pac = proxy_indicators()
    print(tr("Windows 手动代理", "Windows manual proxy"), flag(manual), "  PAC", flag(pac))
    configured = read_setting(home / "config.toml")
    print(tr("文件", "File"), "respect_system_proxy =", flag(configured))
    procs = windows_processes()
    if not procs:
        print(tr("未找到本机 app-server 后台。", "No local app-server process found."))
        return
    path = home / "logs_2.sqlite"
    if not path.is_file():
        print(tr("找不到兼容日志库。", "No compatible local log database found."))
        return
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        db.execute("PRAGMA query_only=ON")
        for p in procs:
            print("\n", p["kind"], "PID", p["pidValue"], tr("启动", "started"), stamp(p["start"]))
            r = summarize(db, p["pidValue"], p["start"])
            print(tr("运行中", "Runtime"), "respect_system_proxy =", flag(r.enabled))
            print(tr("握手成功", "Upgrades"), r.handshakes, tr(" 重试", " retries"), r.retries,
                  " 5/5", r.exhausted, tr(" 回退", " fallbacks"), r.fallbacks)
            for t in r.turns:
                print(" ", stamp(t.time), t.transport, tr("重试", "retries"), t.retries,
                      tr("回退", "fallback") if t.fallback else "")
            messages = {
                "stale": tr("文件已开启，后台记录仍为 false。核对后台启动时间和配置目录。",
                            "File enabled, runtime false. Check restart and config location."),
                "retry": tr("近期有重试或回退。对照发送时间查对应轮次。",
                            "Recent retries or fallback. Match timestamps to your prompts."),
                "observed": tr("最近三轮记录为 WebSocket，未见这些轮次重试或回退。请确认已收到回答。",
                               "Last three recorded turns show WebSocket without retries or fallback. Verify replies."),
                "unknown": tr("证据不足。收到回复后再刷新，结合时间判断。",
                              "Inconclusive. Refresh after receiving replies and compare times."),
            }
            print(messages[classify(configured, r)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Print one snapshot and exit")
    parser.add_argument("--english", action="store_true", help="Display English messages")
    args = parser.parse_args()
    en = args.english
    if sys.platform != "win32":
        print("This checker supports Windows only. See README.md.")
        return 1
    print("Local only. Up to 1500 rows per process, including background tasks. ? = unknown."
          if en else "只读本机。每个后台最多统计 1500 条相关记录，可能含后台任务。? 表示未设置或未知。")
    while True:
        status = 0
        try:
            home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").resolve()
            report(home, en)
        except (sqlite3.Error, OSError, ValueError, subprocess.SubprocessError,
                KeyError, TypeError, OverflowError):
            print("Check TOML syntax, process visibility and log compatibility. No verdict."
                  if en else "无法确认。请检查 TOML 语法、后台是否可见及日志版本。")
            status = 1
        if args.once:
            return status
        try:
            if input("\nEnter = refresh, Q = quit > " if en else "\n回车刷新，Q 回车退出 > ").strip().lower() == "q":
                return status
        except (EOFError, KeyboardInterrupt):
            return status


if __name__ == "__main__":
    raise SystemExit(main())
