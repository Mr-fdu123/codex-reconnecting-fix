# Codex 重连 1/5 到 5/5 怎么办？

[English](README.en.md) · [Windows 自检工具说明](docs/checker.md)

如果 Windows 已开启系统代理，Codex 发消息时却反复显示 `Reconnecting... 1/5` 到 `5/5`，可以让 Codex 读取系统代理设置，再完整重启客户端。**手动修改无需安装 Python 或下载仓库。**

## 1. 打开用户配置文件

1. 打开 Windows **设置 → 网络和 Internet → 代理**，确认系统代理可用。使用 Clash Verge 时，检查地址和端口是否与 Clash 的 HTTP 或 Mixed 端口一致。
2. 在文件资源管理器地址栏输入 `%USERPROFILE%\.codex`，按回车。如果设置了 `CODEX_HOME`，请打开它指向的目录。
3. 复制一份 `config.toml` 作为备份，再用记事本打开原文件。若文件不存在，确认目录正确后新建 `config.toml`，注意不要保存成 `config.toml.txt`。

## 2. 开启系统代理

在文件中搜索 `[features]`。如果没有这一段，在文件末尾另起一行添加：

```toml
[features]
respect_system_proxy = true
```

如果已有 `[features]`，就在它下面、下一个段名之前加入或修改这一行：

```toml
respect_system_proxy = true
```

如果文件顶层已经写了 `features.respect_system_proxy = false`，直接把值改成 `true`。保留其他设置，不要重复添加同名段或键。保存文件。

## 3. 完整退出并重新打开

保存工作，等运行中的任务结束，保持代理开启。

- **桌面端**：在应用菜单或系统托盘选择 **退出应用（Quit）**，然后重新打开。无需退出账号（Log out）。只点窗口右上角的 × 或新建对话，可能仍在使用旧后台。
- **编辑器扩展**：完全退出对应编辑器，再打开。
- **命令行**：退出当前 Codex 会话，再启动 Codex。

## 4. 确认是否生效

在原对话发一条短消息，收到回复后继续追问，再新建对话试一次。观察是否还出现连续重连。

想检查后台是否读到了新配置，可以点 **Code → Download ZIP**，完整解压后双击 `check.cmd`。这个可选的[只读自检工具](docs/checker.md)需要 Windows 和 Python 3.11+。收到回复后，按回车刷新。

| 看到的结果 | 下一步 |
| --- | --- |
| 文件为 `true`，运行中为 `false` | 核对后台的启动时间和配置目录。项目里的 `.codex/config.toml` 不能开启这个选项。 |
| 运行中为 `true`，消息使用 `WEBSOCKET`，没有重试或回退 | 设置已生效，正常使用即可。 |
| 运行中为 `true`，依然重连 | 核对代理规则和网关是否允许 `chatgpt.com:443` 的 WebSocket 升级。若回复中途断开，检查长连接超时。 |
| 没有记录 | 稍等后刷新。若仍为空，检查[工具适用范围](docs/checker.md)。 |

## 如何撤销

把 `respect_system_proxy` 恢复为原值。原来没有这个键就删除新增的那一行，保存并完整重启客户端。

---

本方法适用于支持该实验选项的本地 Codex 后台。仅网页或手机端出现问题时，请检查设备网络和 [OpenAI 服务状态](https://status.openai.com/)。

[OpenAI 系统代理配置说明](https://learn.chatgpt.com/docs/enterprise/managed-configuration) · [WebSocket 网络要求](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)
