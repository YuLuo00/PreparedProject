# 2026-11-27 资料迁入记录

用户要求把 `HoneyTokyoTrip` 当作旅行 AI 分析上下文的版本化资料盘，并明确不要继承原项目代码。

## 来源和处理

| 来源 | 仓库位置 | 处理 |
|---|---|---|
| `C:\Users\yubizhan\Documents\tokyo` 全部15个文件 | `trip/`，保留目录结构 | 原样复制，含活动计划、报价、3张地图、4张查询截图、历史备份与旧skill副本 |
| 上述目录的 `flight-fare-search/SKILL.md` | `skills/flight-fare-search/SKILL.md` | 原样复制为操作入口，原副本仍留在trip中 |
| `C:\Users\yubizhan\_debugChrome\SKILL-DebugChrome.md` | `skills/debug-chrome/SKILL.md` | 原样复制用户已有操作经验 |
| `C:\Users\yubizhan\output\travel_cdp_probe.py` | `tools/travel_cdp_probe.py` | 原样复制实际用过的辅助脚本，无凭据导出 |
| 对话中11/24～25预算与最新约束 | `context/CURRENT.md`、`context/BUDGET.md` | 新写会话摘要和可复算明细，不伪称新查询 |

18份文件复制时全部与源文件SHA-256一致。随后检查发现旧备份主计划自带一处失效skill链接，仅在仓库副本中改为`../../flight-fare-search/SKILL.md`；源备份未改。17份保持原样，1份仅做该相对路径校准，源哈希和校准后哈希分别记录在 [IMPORT-MANIFEST.json](IMPORT-MANIFEST.json)。新增README、维护规则、摘要、预算、工具说明及验证脚本不是历史查询原件。

源文件保留，没有删除或移动。后续默认在本仓库维护，不自动与旧目录双写。历史查询图片和备份仅是原日期证据，复制时间不代表报价更新。

## Git结构

- 整理前 `dev` 干净，指向 `6689a9977daa6d83b1397f96347c2f9686f5f967`。
- 首先从dev创建同名分支；用户随后明确要求不继承代码，因此在确认无独有提交/跟踪改动后撤销该空分支，重新创建orphan `HoneyTokyoTrip`。
- 当前初始提交将没有父提交，原项目代码及历史仍在dev，不在本分支文件树内。
- 没有改远程配置、推送或发布。远程是原项目远程，私人资料上传前要另行确认可见范围。

## 接手时注意

- 原件内相对地图、截图和文档链接保持原目录关系，避免迁移后失效。
- 旧主计划尚含失效日期表格和旧待办；按 [CURRENT.md](CURRENT.md) 取当前版本，不把历史改成事实。
- 预算¥43,225/¥51,896含自定预留，尚未全项核价；用户对超预算有担忧，没有同意加预算。
- 不把学校/个人预算等背景当公开材料；不含个人证件原件或浏览器会话。图片发布前仍需按实际内容审阅。
