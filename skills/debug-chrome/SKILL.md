---
name: debug-chrome
description: Use a locally running Chrome Remote Debugging instance through Chrome DevTools Protocol (CDP) to inspect, navigate, interact with, and monitor web pages while reusing the browser's authenticated session.
---

# Debug Chrome 操作指南

## 适用范围

当用户已经启动一个带 Remote Debugging 的 Chrome 实例，并希望直接操作这个实例中的网页时，使用本流程。典型用途包括：

- 复用用户已经登录的网页会话；
- 打开网页、读取标题、URL 和页面文本；
- 查找 DOM 元素并执行输入、点击、选择等操作；
- 每隔一段时间轮询任务状态；
- 在完成或失败时弹出本机提醒。

本地 Skill 文件记录启动和操作方法；阅读文档不会自动启动 Chrome，也不需要安装或发布 Skill。

## 启动 Debug Chrome（Windows PowerShell）

先检查 `http://127.0.0.1:9222/json/version`。如果已有可用的调试实例，直接复用，不要重复启动或关闭用户的普通 Chrome。

需要新实例时，在 PowerShell 中运行以下命令。示例使用独立的 `qso-cdp-profile`，打开 `baidu.com`；可将 `$debugUrl` 换成目标 CRM 或其他网页地址。

```powershell
$chromeExe = "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
$debugProfileDir = "$env:LOCALAPPDATA\qso-cdp-profile"
$debugUrl = "https://www.baidu.com"

if (-not (Test-Path -LiteralPath $chromeExe)) {
    throw "Chrome 路径不存在，请将 chromeExe 改为本机 chrome.exe 的实际路径。"
}

Start-Process -FilePath $chromeExe -WindowStyle Hidden -ArgumentList @(
    "--remote-debugging-port=9222",
    "--remote-debugging-address=127.0.0.1",
    "--user-data-dir=`"$debugProfileDir`"",
    "--no-first-run",
    "--new-window",
    $debugUrl
)
```

- `--user-data-dir` 使用专用目录，不要指向日常 Chrome 的用户数据目录。首次使用时，公司网站可能需要在这个调试实例中重新登录；之后复用同一目录保留会话，但仍须检查登录有效性。
- 默认后台启动，不抢用户桌面。用户需要可见窗口进行首次登录时，可由用户去掉 `-WindowStyle Hidden` 后运行。
- 如果上述 Chrome 路径不存在，检查 `C:\Program Files\Google\Chrome\Application\chrome.exe` 或 `C:\Program Files (x86)\Google\Chrome\Application\chrome.exe`，确认存在后修改 `$chromeExe`。
- 启动后按下文的端口检查验证。端口可连接不等于公司网站已登录；执行认证任务前，还要快速检查目标页 URL、标题及登录标识。
- 若 9222 被其他程序占用，先确认占用者；不要强制结束未知进程或自动删除 profile。不要把调试端口暴露到局域网或公网。

## 工作原理

Debug Chrome 通常使用以下参数启动：

```text
--remote-debugging-port=9222
```

脚本通过 `http://127.0.0.1:9222` 访问 Chrome 的调试 HTTP 接口，再通过返回的 WebSocket 地址使用 Chrome DevTools Protocol：

```text
HTTP /json/version       检查浏览器是否可连接
HTTP PUT /json/new       创建一个新标签页
WebSocket                发送 Page、Runtime、Input 等 CDP 命令
HTTP /json/close/<id>    关闭脚本创建的标签页
```

由于操作的是用户已启动的 Chrome 实例，页面中的 Cookie、SSO 登录状态和会话信息会被复用。不要把登录凭据写入脚本，也不要绕过页面权限。

## 前置检查

先确认调试端口可用：

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9222/json/version
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9222/json/list
```

如果连接失败，应让用户先启动 Debug Chrome。Python 示例依赖 `websocket-client`：

```powershell
python -m pip install websocket-client
```

9222 端口具有完整的浏览器控制能力，必须限制在 `127.0.0.1`，不要暴露到局域网或公网。

## 完整示例：操作 `baidu.com`

下面的示例演示从连接到清理的完整流程。它会创建一个标签页，打开百度，读取页面信息，填写搜索框并点击搜索按钮，最后输出结果页信息。

```python
import json
import time
import urllib.request

import websocket


BASE = "http://127.0.0.1:9222"


def http_json(path, method="GET"):
    request = urllib.request.Request(BASE + path, method=method)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def cdp_call(ws, state, method, params=None):
    state["id"] += 1
    message_id = state["id"]
    ws.send(json.dumps({
        "id": message_id,
        "method": method,
        "params": params or {},
    }))

    while True:
        reply = json.loads(ws.recv())
        if reply.get("id") != message_id:
            continue
        if "error" in reply:
            raise RuntimeError(f"CDP {method} failed: {reply['error']}")
        return reply.get("result", {})


def evaluate(ws, state, expression):
    result = cdp_call(
        ws,
        state,
        "Runtime.evaluate",
        {
            "expression": expression,
            "returnByValue": True,
            "awaitPromise": True,
        },
    )
    if "exceptionDetails" in result:
        raise RuntimeError(str(result["exceptionDetails"]))
    return result.get("result", {}).get("value")


target = http_json("/json/new?about:blank", method="PUT")
target_id = target["id"]
ws = websocket.create_connection(
    target["webSocketDebuggerUrl"],
    timeout=45,
    suppress_origin=True,
)
state = {"id": 0}

try:
    cdp_call(ws, state, "Runtime.enable")
    cdp_call(ws, state, "Page.enable")

    # 1. 打开百度。
    cdp_call(ws, state, "Page.navigate", {"url": "https://www.baidu.com"})
    time.sleep(3)

    # 2. 先读取页面，而不是假设元素一定存在。
    page = evaluate(ws, state, """
        JSON.stringify({
          title: document.title,
          url: location.href,
          readyState: document.readyState,
          text: document.body ? document.body.innerText.slice(0, 1000) : ''
        })
    """)
    print("Initial page:", json.loads(page))

    # 3. 查看交互控件，便于页面改版时重新确认选择器。
    controls = evaluate(ws, state, """
        JSON.stringify(Array.from(document.querySelectorAll('input, textarea, button'))
          .map(e => ({tag: e.tagName, id: e.id, name: e.name,
                     type: e.type, text: (e.innerText || '').trim()})))
    """)
    print("Controls:", json.loads(controls))

    # 4. 填写百度搜索框。#kw 是常见选择器，name=wd 是备用选择器。
    filled = evaluate(ws, state, """
        (() => {
          const input = document.querySelector('#kw, input[name="wd"]');
          if (!input) return 'search input not found';
          input.focus();
          input.value = 'Chrome DevTools Protocol';
          input.dispatchEvent(new Event('input', {bubbles: true}));
          input.dispatchEvent(new Event('change', {bubbles: true}));
          return 'filled';
        })()
    """)
    if filled != "filled":
        raise RuntimeError(filled)

    # 5. 点击搜索按钮；按钮选择器也要先验证。
    clicked = evaluate(ws, state, """
        (() => {
          const button = document.querySelector('#su, input[type="submit"]');
          if (!button) return 'search button not found';
          button.click();
          return 'clicked';
        })()
    """)
    if clicked != "clicked":
        raise RuntimeError(clicked)

    # 6. 导航完成需要等待；真实任务应优先轮询 readyState 或目标元素。
    time.sleep(3)
    result = evaluate(ws, state, """
        JSON.stringify({
          title: document.title,
          url: location.href,
          text: document.body ? document.body.innerText.slice(0, 1500) : ''
        })
    """)
    print("Search result:", json.loads(result))
finally:
    ws.close()
    try:
        http_json(f"/json/close/{target_id}")
    except Exception:
        pass
```

## 通用操作模式

### 1. 先发现，再操作

不要一开始就假定页面结构。先读取 `document.title`、`location.href`、`document.body.innerText`，必要时列出候选元素。页面更新后重新确认选择器。

### 2. 优先使用稳定选择器

优先级通常为：固定 `id`、稳定的 `name` 或 `data-*` 属性、带精确文本的可见按钮。避免依赖坐标、随机 CSS 类名和第几个元素。

点击前应确认元素可见：

```javascript
const r = element.getBoundingClientRect();
const visible = r.width > 0 && r.height > 0;
```

React 或其他受控组件不能只修改 `value` 就认为操作成功。输入后应触发 `input`/`change` 事件，点击选项后还应重新读取隐藏字段或页面显示值进行确认。

### 3. 轮询任务状态

一个可靠的轮询循环应满足：

```text
创建一个专用标签页
连接一次 WebSocket
读取页面状态
如果成功，进入下一阶段
如果失败，提醒并停止
如果仍在运行，等待 interval 秒后重试
最终成功或失败时关闭 WebSocket 和标签页
```

不要每次轮询都创建新标签页，也不要同时启动多个监控进程，否则会出现多个页面互相导航、重复提交或难以判断哪个进程在操作浏览器的问题。推荐每个任务只保留一个进程、一个 CDP WebSocket 和一个脚本创建的标签页。

## 错误处理

- `9222` 无法连接：检查 Chrome 是否使用 Remote Debugging 启动，以及端口是否被其他实例占用。
- 页面标题或正文显示未登录：停止自动化并让用户在 Debug Chrome 中完成登录。
- 元素找不到：重新读取 DOM，确认页面是否加载完成或发生了页面改版。
- 页面加载慢：不要立即判断失败；等待或轮询 `document.readyState`、目标元素和页面状态。
- CDP 返回异常：记录方法名、页面 URL 和异常信息；关闭当前标签页后再决定是否重试。
- 提交类操作：在点击最终提交按钮前确认目标 ID、站点、格式和当前页面状态，并检查是否已有相同的进行中或已完成请求。

## 清理和验证

脚本结束时必须关闭 WebSocket，并关闭自己创建的标签页；不要关闭用户原有标签页。完成后可用以下命令确认没有残留页面或进程：

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9222/json/list
Get-Process python -ErrorAction SilentlyContinue
```

对于需要长时间后台运行的任务，应把标准输出和错误输出写入独立日志，并记录每次轮询时间、阶段、状态和最终动作。
