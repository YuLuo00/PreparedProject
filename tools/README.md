# 本地查询辅助工具

`travel_cdp_probe.py` 原样迁自用户曾实际使用的本机辅助脚本；本次只复制，没有启动浏览器或执行查价。

依赖：Python 3、`requests`、`websocket-client`，以及本机已启动的 Debug Chrome `127.0.0.1:9222`。先完整读 [Debug Chrome skill](../skills/debug-chrome/SKILL.md)，确认端口和目标页状态。不要复制浏览器 profile、Cookie 或凭据进仓库。

从仓库根目录运行：

```powershell
python tools/travel_cdp_probe.py new
# 记下返回的 targetId，只使用自己创建的标签页
python tools/travel_cdp_probe.py nav <targetId> 'https://www.kayak.com/'
@'
JSON.stringify({title:document.title,url:location.href,text:document.body.innerText.slice(0,2000)})
'@ | python tools/travel_cdp_probe.py eval <targetId>
python tools/travel_cdp_probe.py shot <targetId> trip/example-query.png
python tools/travel_cdp_probe.py close <targetId>
```

示例截图名不是已有查询证据。实际查询要用日期和条件命名，防止覆盖旧截图；没有需要时不要运行示例。

注意：脚本虽然顶层说明是Read/inspect，但`eval`可执行任意网页JavaScript，`nav`会导航，`close`可关闭传入的目标。它没有自动限制目标归属或最终提交按钮；操作者必须保证只读查价、只操作自己的后台页，不提交下单/登录/支付，不关闭用户页。

`hover-refund`是旧川航页面的专用选择器，页面变化可能失效；先读当前DOM，不要把它当所有航司通用退票查询。`shot`会向指定路径写图片，使用新文件名。

## 签证申请表出生日期字符限制修复（2026-12-01）

[fix_pdf_birth_date_limit.py](fix_pdf_birth_date_limit.py) 使用本机 PyMuPDF，把申请表中出生日期栏的8字符限制改为10，使其能完整输入 `DD/MM/YYYY`。同时调整存在的 XFA 模板限制，保存为新文件，验证其他字段内容、页面显示和原文件保持一致。

```powershell
python tools/fix_pdf_birth_date_limit.py "原申请表.pdf" "申请表-出生日期修正版.pdf"
```

必须指定尚不存在的输出文件。填写后的申请表含个人信息，保留本地即可，不纳入 Git 提交。来源：2026-12-01检查旅行社提供的申请表，出生日期栏及其 XFA 模板均设为8字符，而日期提示为日/月/年。待办：使用修正版填写并在打印预览中核对完整日期。

## 仓库资料验证命令

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/Validate-Context.ps1
```

这是离线只读检查；不会查价、导航浏览器、安装依赖、修改文档或推送Git。
