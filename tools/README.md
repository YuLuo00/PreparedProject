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

## PDF表单显示修复（2026-12-01）

2026-12-01补充：日期修复工具增加 `--include-expiry`，同时修复出生日期与护照有效日期的8字符限制（含XFA模板），其余输入值和页面显示保持一致。用户明确指定原名申请表为准并授权原地修复；先保存本地备份，再用已验证的输出替换原路径。备份及已填写PDF含个人信息，不纳入Git。修复只调整字符限制，日期分隔符和内容仍由用户填写。

[fix_pdf_form_appearance.py](fix_pdf_form_appearance.py) 使用本机 PyMuPDF 和 Windows 宋体，将已保存的文字生成带中文字体的显示层；原PDF缺少 AcroForm 时补回表单登记、原有字段分组及字体设置。保留输入值，可另生成固化当前内容的打印副本。

```powershell
python tools/fix_pdf_form_appearance.py "原表.pdf" "表单-显示修复版.pdf" --print-output "表单-当前填写打印版.pdf"
```

输出路径必须尚不存在。来源：2026-12-01检查已保存的紧急联系人表，姓名、关系字段有值，但显示层为空且缺少 AcroForm。已验证现有输入值保留、填写文字可见、打印副本画面一致，并在内存中测试新中文输入保存后可见；未操作用户的 Edge 页面。修复后的个人材料仅在本地保留，不提交。待办：继续填写修复版，保存后检查打印预览。

## 申请表已确认内容整理（2026-12-01）

[complete_visa_application.py](complete_visa_application.py) 按用户授权原地处理申请表：保留原日期含义，出生日期与护照有效期加日/月/年分隔符，CHN改为CHINA，无其他国籍改为“无”，按表内起止日期含首尾计算停留天数。实际雇主及行程日期不自动变更。依赖本机PyMuPDF和Windows宋体；修改前保存临时目录备份，验证其他字段值不变、第二页像素一致、修改字段可见后替换原文件。个人材料及备份不提交。

```powershell
python tools/complete_visa_application.py "docs/3801386746日本申请表单次(2).pdf"
```

来源：用户2026-12-01明确要求以原名PDF为准原地修复，随后授权处理其待完善内容；字段值与旅行社示例核对。该命令会修改指定文件，请先保存并退出该文件的编辑页面，避免旧页面覆盖修改。

## 仓库验证命令

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/Validate-Context.ps1
```

这是离线只读检查；不会查价、导航浏览器、安装依赖、修改文档或推送Git。
