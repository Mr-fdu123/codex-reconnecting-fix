# Codex 每次提问都在 Reconnecting… 1/5 到 5/5，怎么修？

**Windows · ChatGPT 桌面端 / Codex · Clash 系统代理**　|　[English](README.en.md)　|　[实测记录](docs/case-study.md)　|　[可选自检工具](tools/check.py)

每次发消息，先盯着 `Reconnecting... 1/5` 一路数到 `5/5`，等了一分多钟，回答又正常了。网页能打开，Clash 也有流量。我们遇到的就是这种情况。

在这台电脑上，**一次提问光等连接回退就花了 96 秒**。保留原来的 Clash 节点、模型和推理强度，只改一项用户配置，完全退出再打开客户端。随后同一对话连续三轮、另开一个对话一轮，四轮都没有重连。最后我们还在日常使用的桌面端确认了修复。[查看测试条件和计时方法](docs/case-study.md)

> [!TIP]
> **已经改成 `true` 还在转圈？** 我们也踩过这个坑。配置文件保存了，正在接收消息的旧后台还在用 `false`。先看[怎么完整重启](#第三步完整退出应用再打开)。
>
> 本文是一次社区实测。适用于电脑需要通过系统代理访问服务、且本地 Codex 后台支持该设置的情况。其他网络故障也可能显示同一条提示。

## 先看你是否适用

| 你遇到的情况 | 建议从哪里开始 |
| --- | --- |
| Windows 已开系统代理，发消息常常重试五次，最后又能回答 | 继续下面三步。全程可以手动完成，无需 Python。 |
| 写过配置，重开聊天仍然重试 | 核对配置目录和后台启动时间，再做[连续对话验证](#怎样确认真的好了)。 |
| 回答到一半才掉线，或者只有长回复出问题 | 先看[长连接排查](#如果还有重连)。 |
| 没有使用系统代理，或只有网页、手机出问题 | 先看 [OpenAI 服务状态](https://status.openai.com/) 和设备网络。这个开关只作用于支持它的本地 Codex 运行时。 |

## 第一步：确认系统代理和配置文件

打开 Windows **设置 → 网络和 Internet → 代理**。如果你使用 Clash Verge 的系统代理模式，核对系统代理地址和端口是否与 Clash 当前的 HTTP 或 Mixed 端口一致。只使用自己信任、获准使用的代理。使用单位的自动配置脚本（PAC）时，保留管理员提供的设置。

在资源管理器地址栏输入 `%USERPROFILE%\.codex`，找到 `config.toml`。先复制一份留作备份，再用记事本打开原文件。建议打开资源管理器的「文件扩展名」显示，以免保存成 `config.toml.txt`。

- 如果设置过 `CODEX_HOME`，以客户端实际使用的目录为准。
- 如果只找到项目里的 `.codex/config.toml`，不要写到那里。这个开关需要从用户级或受支持的管理配置启用。[官方配置说明](https://learn.chatgpt.com/docs/enterprise/managed-configuration)
- 目录存在但没有文件时，确认路径无误后可以新建 UTF-8 文本文件 `config.toml`。目录也不存在时，先确认运行 Codex 的是这台电脑。

<details>
<summary>习惯用 PowerShell？展开后可以自动备份并打开文件</summary>

以下命令使用当前终端的 `CODEX_HOME`，没有设置时使用默认路径。它只备份已有文件并打开记事本。若应用和终端用的目录不同，请手动打开应用的实际配置。

```powershell
$dir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$file = Join-Path $dir 'config.toml'
if (-not (Test-Path -LiteralPath $dir -PathType Container)) {
    throw '请先确认 Codex 配置目录'
}
if (Test-Path -LiteralPath $file -PathType Leaf) {
    $backup = "$file.bak-$(Get-Date -Format yyyyMMdd-HHmmssfff)"
    Copy-Item -LiteralPath $file -Destination $backup -ErrorAction Stop
}
notepad.exe $file
```

</details>

## 第二步：让 Codex 使用系统代理

在文件中搜索 `respect_system_proxy` 和 `[features]`。

**如果已经有 `[features]`**，在这个段里加入或修改一行，放在下一个段名之前。原来有其他配置就保留。

```toml
respect_system_proxy = true
```

**如果没有 `[features]`**，也没有以 `features.respect_system_proxy` 单独写过这个键，在文件末尾另起一行添加下面两行。

```toml
[features]
respect_system_proxy = true
```

如果原来在顶层写的是 `features.respect_system_proxy = false`，直接把原值改成 `true`。重复定义同一个键或段会导致 TOML 解析失败。保存时不要覆盖其他内容。

这个实验选项让原生 Codex 运行时为自己的请求读取系统代理。它不替你安装或启动代理，也不会把全部浏览器、插件和命令行流量改道。[OpenAI 对作用范围的说明](https://learn.chatgpt.com/docs/enterprise/managed-configuration)

## 第三步：完整退出应用再打开

1. 保存工作，等运行中的任务结束。保持原来的系统代理可用。
2. 从应用菜单或系统托盘选择 **退出应用 / Quit**。无需点击账号里的 **退出登录 / Log out**，也无需删除登录文件。只点窗口右上角的 × 有时会留下后台。
3. 如果开着多个共享同一后台的桌面入口，逐个正常退出。重新打开应用，再打开原来的对话。使用编辑器扩展时重启对应编辑器，使用 CLI 时退出原会话再启动。

可以用下面的自检工具看对应后台的启动时间是否更新。不要批量结束所有 `codex.exe`，其他任务可能也在用。官方同样要求修改此项后重启客户端。[配置与重启说明](https://learn.chatgpt.com/docs/enterprise/managed-configuration)

## 怎样确认真的好了

**不用工具也可以验收。** 在同一个对话里依次发「只回复 A」「只回复 B」「只回复 C」，每次等收到回复再发下一条。再开一个新对话发「只回复 D」。这会产生四次正常的模型请求。记下有没有重连，隔几分钟再追问一次。

如果四次都能直接得到回答，说明原来的卡顿在这次测试中没有复现。想确认走的连接、是否仍然偷偷回退到 HTTP，可以进一步看日志。

### 可选的 Windows 只读自检

1. 在 GitHub 仓库首页点 **Code → Download ZIP** 并完整解压。先查看 [启动脚本](check.cmd) 和 [Python 源码](tools/check.py)。
2. 有 **Python 3.11+** 时，双击解压目录的 `check.cmd`。无需管理员权限和第三方库。也可以在仓库根目录用 PowerShell 运行下面的命令，检查一次后退出。

   ```powershell
   python -I -B -X utf8 .\tools\check.py --once
   ```

3. 对照发送时间看相应后台。双击运行时按回车刷新，输入 Q 回车退出。日志写入可能有延迟，刚收到回答时可以稍等几秒再刷新。

| 看到的结果 | 怎么理解 |
| --- | --- |
| 文件 `true`，运行中 `false` | 这次记录里设置还没生效。先检查是否重启了正确的后台。 |
| 运行中 `true`，有握手成功记录，测试轮次显示 `WEBSOCKET`，重试和回退均为 0 | 和本次修复成功时的表现一致。复用连接时，每轮不一定都有新握手。 |
| 显示 `HTTP`，仍能收到回答 | HTTP 本身可以正常工作。结合有没有重试、有没有回退和实际等待时间判断。 |
| 暂无记录、未找到后台或日志不兼容 | 暂时无法下结论。请查看[工具的适用范围](docs/checker.md)。 |

工具只在本机查看代理状态、配置、后台进程与部分日志字段，不发网络探测，不发模型请求，不改配置。统计可能包含后台任务。**请勿上传原始日志、配置文件、代理订阅或登录凭据。**

## 为什么网页能开，Codex 还要重连五次？

这台机器上的一次请求经历了以下过程。时间是相对值，其他版本的重试节奏可能不同。

| 从发送开始 | 后台发生了什么 |
| ---: | --- |
| 0 秒 | 尝试建立 Responses WebSocket 连接 |
| 15、30、45、61、78 秒 | 先后出现第 1 到第 5 次重试，错误为 `request_timeout` |
| 96 秒 | 记录 `falling back to HTTP`，随后通过 HTTP 得到回答 |

登录、网页和模型流式回答可以走不同的连接。OpenAI 列出的 Codex 模型连接目标是 `wss://chatgpt.com/`，而 `wss://ws.chatgpt.com` 用于 ChatGPT 的对话更新和通知。只看到后者有流量，还不能确认前者成功。[OpenAI 网络要求](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)

在我们的测试里，直连超时，经过原来的 Clash 节点能收到响应。启用系统代理选项并换到新后台后，模型连接成功。这些证据支持优先检查 **Codex 的 WebSocket 请求有没有用上系统代理**。仅凭 `5/5` 无法断定是代理节点故障。[类似的社区案例 #19821](https://github.com/openai/codex/issues/19821)

## 如果还有重连

| 观察到的现象 | 下一步检查 |
| --- | --- |
| 新后台依旧显示 `false` | 检查用户目录、重复段名、客户端版本和管理员策略。远程开发时确认后台在哪台主机运行。 |
| 显示 `true`，建连阶段依然超时 | 对照消息时间检查代理规则、例外列表、PAC 和 `chatgpt.com:443` 的连接记录。确认网关允许 WebSocket Upgrade。 |
| 连上以后才断开 | 检查网络切换、长连接空闲超时、帧大小限制及 TLS 检查策略。单位网络可请管理员对照[官方网络要求](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)核查。 |
| 有 401、403、429 或 5xx | 分别核对登录、访问限制、用量或限流、服务状况。保留错误码和发生时间。 |
| 没有重试，仍然慢 | 记录发出到首字、首字到结束、工具执行各用了多久，再判断是否与推理、上下文或工具有关。 |

在别人的网络上，打开这个选项也可能仍然超时。[Windows 用户反馈 #29958](https://github.com/openai/codex/issues/29958) 记录了这种情况。排查时一次只改一项，保留证书校验和防火墙。

## 如何撤销

把 `respect_system_proxy` 改回之前的值。原本没有这个键就删除新增的那一行，保存后完整重启。只有在确认没有其他新改动时，才用备份还原整个文件。

---

[实测记录与局限](docs/case-study.md) · [自检工具说明](docs/checker.md) · [English guide](README.en.md)

这是独立的社区排障记录，与 OpenAI 或 Clash 项目无隶属关系。
