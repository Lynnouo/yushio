# 项目结构与交付证据

从一条需要核实的结果开始，例如“导出的时长为何变成了整秒”。若几行对照就能回答，直接列出来源、实际行为与证据。多人要反复沿引用追查时，可用这里的清册和离线页面。单次调研只需[调查记录](_project-recon-report.md)。

| 想回答的问题 | 阅读入口 | 打开示例后可以做的事 |
| --- | --- | --- |
| 数据从哪里来，谁还在使用旧值 | [数据流向](01_data-flow-audit-station.md) | 选“整秒时长”，区分迁移文档与旧导出器的引用 |
| 哪条约定仍适用，哪里缺了引用目标 | [文档审阅](02_design-doc-reader-station.md) | 看“编辑与导出手册”未收录的引用，追到格式约定 |
| 谁依赖这个模块，失败证据对应哪一版 | [模块关系](03_generic-module-map-station.md) | 选“新版导出器”，同时观察构建通过和运行时失败 |

三个视图共用一份输入，点击关系可跳转。它们只显示清单里声明的对象、关系和证据，不读取项目源码、历史提交、原文或证据文件。生成成功不表示产品通过验收。

## 试跑示例

将 `example.json` 和 `_build-script-templates/` 一起复制到独立的可写目录，在副本中执行。使用 Python 3.9 或更高版本的标准库。无参数时显示用法并返回非零。以下示例在当前目录创建两个新文件，已有同名文件会保留。只想预览 JSON 时省略 `--output`，结果发到标准输出，摘要写入标准错误。

```sh
python3 -I -B _build-script-templates/build_audit_data.py example.json --output audit-data.json
python3 -I -B _build-script-templates/build_audit_data.py example.json --html --output audit.html
python3 -I -B _build-script-templates/build_audit_data.py example.json --check audit-data.json
python3 -I -B _build-script-templates/build_audit_data.py example.json --html --check audit.html
```

[Python 生成器](_build-script-templates/build_audit_data.py)与[页面模板](_build-script-templates/report.html)放在同一目录。直接打开生成的 `audit.html`，可以断网使用，无需本地服务器。页面需要 JavaScript。若无法运行脚本，可读 JSON 清册。[Node 入口](_build-script-templates/build_audit_data.mjs)适合已有 Node 工具链，仍调用同目录的 Python 实现，参数和退出状态相同。

```sh
node _build-script-templates/build_audit_data.mjs example.json --check audit-data.json
```

[示例输入](example.json)有 4 条数据、2 份文档和 3 个模块。9 项中有 6 项待核，多个原因会合并到同一条目。切到数据视图，勾选“只看待核项”应剩 3 项。搜索未收录的词再重置，确认空结果不会留下上一个条目的详情。示例的文件位置和验证记录均为虚构，不代表真实测试。

## 接入现有项目

1. 选定交付对象、版本和可公开范围。按[字段约定](_schema-template.md)从获准数据整理独立清单。保留原有编辑来源，使用[适配方法](_customization-patterns.md)处理不同语言、数据和旧版资料。项目输入使用 `mode: project`，去除所有示例条目。
2. 先用少量已知记录核对方向、证据版本和异常，再扩展到声明的范围。空清单、重复编号、缺少必要字段等会阻止生成。引用未收录、旧版证据和运行失败会留在结果中供复核。
3. 通过 `--check` 比对当前清单重建的字节。清单本身是否完整，要对照项目的原始清单或构建输入验证。按[审计方法](../../../hana-auditor/SKILL.md)核对反例，并从[最终使用入口](../../../hana-production/SKILL.md)复验。
4. 分发前检查摘要、来源、定位符和版本能否公开。HTML 内嵌全部清册，筛选或折叠不会隐去底层数据。不要把凭证、私人记录、机器绝对路径或未获准内容放进清单。生成器不承担自动脱敏。

## 可选的暂存检查

如果项目把输入和派生 JSON 一起纳入版本管理，可从工作区根目录调用[只读检查脚本](_pre-commit-hook.sh)。下面假设可信工具副本在 `tools/overview/`，输入与报告已经由项目维护者暂存。两条参数都相对仓库根目录。

```sh
sh tools/overview/_pre-commit-hook.sh review/manifest.json review/audit-data.json
```

脚本通过 Git 暂存区中的普通文件对象重算并比较 JSON，保留工作区与暂存区原样。未暂存的修复不会让过期的暂存结果通过。缺失文件、冲突、符号链接、非法清单或字节不符均返回非零。只有内容一致时返回零，仍需读待核项。该模式不使用工作区的 HTML 模板。

工具本身应来自受信任的版本。脚本不安装钩子，不执行项目构建，也不会写入提交信息。需要集成时，在已授权的现有流程中调用，保留原有检查。只读评估无需创建文件或接入 Git。
