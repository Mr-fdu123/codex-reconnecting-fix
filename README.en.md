# Codex stuck at “Reconnecting… 1/5” through “5/5” on Windows

[中文教程](README.md) · [Optional checker](tools/check.py)

If your PC relies on a Windows system proxy and Codex keeps reconnecting before it answers, try the steps below. The manual fix requires no downloads or Python installation.

## 1. Open the user configuration

1. Check **Windows Settings → Network & Internet → Proxy**. If you use Clash Verge, verify the address and HTTP or mixed port.
2. Enter `%USERPROFILE%\.codex` in the File Explorer address bar. If your client uses a custom `CODEX_HOME`, open that directory instead.
3. Back up `config.toml`, then open the original in Notepad. If it is missing, confirm the directory and create `config.toml` without a trailing `.txt` extension.

## 2. Enable the system proxy

If the file has no `[features]` section, append this block:

```toml
[features]
respect_system_proxy = true
```

If `[features]` already exists, add or edit only `respect_system_proxy = true` inside it, before the next section. If you already have a top-level `features.respect_system_proxy = false`, change its value to `true`. Keep other settings intact and avoid duplicate keys or sections. Save the file.

## 3. Fully restart the client

Save your work and wait for running tasks to finish. Keep the proxy enabled.

- **Desktop:** choose **Quit** from the application menu or system tray, then reopen the app. You do not need to sign out. Closing a window or starting a new chat can leave the old backend running.
- **Editor extension:** fully restart the editor.
- **CLI:** exit the current Codex session and launch Codex again.

## 4. Verify

Send a short prompt, wait for the reply, then ask a follow-up. Try a new chat too. Check whether the repeated reconnects have stopped.

For an optional read-only check on Windows with Python 3.11+, choose **Code → Download ZIP**, extract the archive and run this command in the extracted repository folder:

```powershell
python -I -B -X utf8 .\tools\check.py --once --english
```

- **File true, runtime false:** check the backend start time and configuration directory. Project-local configuration cannot enable this option.
- **Runtime true, WEBSOCKET turns, no retries or fallbacks:** the setting is active.
- **Runtime true, still reconnecting:** verify that the proxy and gateway permit WebSocket upgrades to `chatgpt.com` over TCP 443. For mid-response disconnects, check idle timeouts.
- **No matching records:** wait for logs to update. The checker requires a local Windows Codex app server and a compatible `logs_2.sqlite` database.

## Undo

Restore the previous value or remove the key you added. Save and restart the client.

---

This experimental option applies to supported local Codex runtimes. For browser or mobile issues, check your device network and [OpenAI service status](https://status.openai.com/).

[OpenAI system proxy configuration](https://learn.chatgpt.com/docs/enterprise/managed-configuration) · [WebSocket network requirements](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)
