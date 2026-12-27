# Codex stuck at “Reconnecting… 1/5” through “5/5” on Windows

[中文教程](README.md) · [Case study in Chinese](docs/case-study.md) · [Optional checker](tools/check.py)

If every prompt waits through five retries and then answers normally, check whether the local Codex runtime is using your Windows system proxy. Our setup used ChatGPT desktop and Clash Verge. One turn spent **96 seconds waiting for HTTP fallback**. A newly started backend using the same proxy node completed four short test turns with zero retries. We later verified the desktop app itself.

This is a community report from one machine. Use this procedure if you already rely on a trusted system proxy. If you use only a web browser or mobile app, check [service status](https://status.openai.com/) and your network first.

## Fix

1. Check **Windows Settings → Network & Internet → Proxy**. Verify your existing proxy settings. If you use Clash, compare the configured port with your HTTP or mixed port.
2. Back up `%USERPROFILE%\.codex\config.toml`. If your client uses a custom `CODEX_HOME`, use the file there. Project-local config cannot enable this experimental feature. See [OpenAI’s system proxy documentation](https://learn.chatgpt.com/docs/enterprise/managed-configuration).
3. Set the key below. If the file already contains a `[features]` section, add or edit just the key inside it. Preserve other settings and avoid duplicate keys.

   ```toml
   [features]
   respect_system_proxy = true
   ```

4. Save your work. **Quit the application completely**, including any tray instance, then reopen it. You do not need to sign out. A new conversation can still reuse an old backend. For an editor extension, restart the editor. For a remote session, first identify where the backend actually runs.
5. Send three short prompts in one conversation and a fourth in a new one. Wait for each reply. Check again after a few idle minutes. These are ordinary model requests and may count toward usage.

## Verify

On Windows with Python 3.11+, download and extract the repository. Review [check.cmd](check.cmd) and [tools/check.py](tools/check.py), then double-click `check.cmd` or run the following from the repository root.

```powershell
python -I -B -X utf8 .\tools\check.py --once --english
```

The optional local checker only reads configuration, Windows proxy indicators, process metadata and selected local log fields. It sends no prompts or network probes. It currently expects the Windows Codex app server and a compatible `logs_2.sqlite` schema. Match the timestamps to your own prompts. Background activity may be included.

- **File true, runtime false** — confirm that the correct backend restarted and uses the intended configuration directory.
- **Runtime true, successful upgrade, WEBSOCKET turns, zero retries and fallbacks** — matches our successful test. Connections can be reused.
- **No matching rows** — inconclusive. Logging may be delayed, unavailable or different in your build.
- **Still failing** — check whether your network allows secure WebSocket upgrades to `chatgpt.com` over TCP 443. If disconnects only occur later, check idle timeouts and message size limits. See [OpenAI network requirements](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) and [community issue #19821](https://github.com/openai/codex/issues/19821).

**Rollback:** restore the previous value or remove the added key, save and fully restart. Keep subsequent edits intact.

Do not post raw logs, configuration files, credentials or subscription URLs. This project is independent of OpenAI and Clash.
