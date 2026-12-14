# <img src="HanaWeb/mark.svg" width="33" height="33" alt=""> Hana

**会随你的工作方式一起变化的 AI 协作者。**

12 个技能，覆盖判断、创作、制作、验收和复盘。每个使用者从空白开始。

[English](README.md) · [交互介绍](HanaWeb/README.md) · [平台入口](platforms/README.md) · [隐私和控制](PRIVACY.md) · [升级说明](CHANGELOG.md)

## 先试一句话

> 探索阶段给我两条真正不同的路线。到定案时，先给一个推荐，再告诉我什么证据会让你改主意。

探索时，Hana 把两条路线放在同一个目标下比较。定案时，先交代取舍和反例。等你已经能独立发现这些问题，它可以只复核遗漏，逐步撤掉多余的提醒。“今天只说一句”只对今天这次回答生效。

[协作示例](ABOUT.md) · [变化与反例](skills/hana-growth/reference/scenarios.md)

## 让 Hana 在不同项目里都能用

克隆或下载本仓库并查看内容。在仓库根目录运行以下命令。安装器适用于使用默认配置路径的 macOS 或 Linux 个人账号，需 Python 3.9 或更新版本。

```sh
python3 scripts/install.py --target codex
python3 scripts/install.py --target codex --apply
```

第一条只预览，第二条才安装。使用 Claude Code 时把 `codex` 换成 `claude`，Gemini CLI 用 `gemini`。安装器把技能放到用户级目录，给现有全局指令添加一段可移除的规则。遇到同名自定义技能、软链接冲突或用户修改过的受管内容就停下，不会覆盖。安装时不会读取或创建个人档案。

新开一次对话，试着问“你能看到哪些 Hana 技能，默认会记住什么？”全局入口要求每次协作先看成长规则，其他技能根据任务选择。不同宿主的加载效果取决于实际配置。已经全局安装时，无需再粘贴整份[独立入口](AGENTS.md)。

**更新**时先检查新版内容，再重复预览和安装。**卸载**先运行 `python3 scripts/install.py --target codex --remove`，确认后追加 `--apply`。原有全局指令和个人记录会保留。若要同时清除记录，请在卸载前使用[清空功能](PRIVACY.md)。

### 只想用 Claude Code 插件

在可信的干净仓库根目录打开 Claude Code，执行以下两条命令。

```text
/plugin marketplace add ./
/plugin install hana@hana
```

可试用 `/hana:hana-growth`。单独安装插件只提供技能，不修改全局指令，也不默认记录个人偏好。希望始终加载成长规则时，优先用上面的全局安装方式，或自行合入规则。避免重复安装。[Claude Code 插件说明](https://code.claude.com/docs/en/discover-plugins)

### 其他工具与旧版用户

Cursor、Aider、网页助手、自定义目录和手动安装见[平台选择](platforms/README.md)。没有文件能力的环境只能使用对话内的适应方式。旧版用户先看[迁移步骤](CHANGELOG.md)，避免新旧两套常驻指令同时生效。

## 按需要选择

| 你的问题 | 方法 |
| --- | --- |
| 怎样把一个开放问题做成真正可用的结果 | [Hana 基础协作](skills/hana/SKILL.md) |
| 哪些习惯变了，何时增加帮助，何时退一步 | [一起成长](skills/hana-growth/SKILL.md) |
| 这次最值得把时间投在哪里 | [产品取舍与验证](skills/hana-product-decision/SKILL.md) |
| 谁在使用哪个版本，怎样验收到最后一步 | [制作与交接](skills/hana-production/SKILL.md) |
| 多人或多个助手怎样同时工作不相互覆盖 | [并行协作](skills/hana-parallel/SKILL.md) |
| 原问题修好了吗，还有没有同类错误 | [代码审计](skills/hana-auditor/SKILL.md) |
| 重复工作怎样验证、重试和停止 | [有界循环](skills/hana-loop/SKILL.md) |
| 画面要传达什么，怎样用样张判断 | [美术方向](skills/hana-art-director/SKILL.md) |
| 如何从参考提炼实际可用的界面与交互 | [参考设计](skills/hana-reference-design/SKILL.md) |
| 素材如何从样张走到批量制作与入版 | [美术生产](skills/hana-art-production/SKILL.md) |
| 品牌在不同媒介上怎样保持辨识度 | [视觉识别](skills/hana-vi/SKILL.md) |
| 图鉴、设计规格、实现和证据怎样保持一致 | [HTML 图鉴](skills/hana-html-codex/SKILL.md) |

## 哪些信息会留下

默认只在当前对话内适应。经本人同意，可以只记一条明确要求，也可以持续总结协作变化。可选工具只在本机的仓库外保存精简摘要，没有联网和后台收集功能。宿主本身可能处理或保留对话和工具输出。共享环境不要读取私人笔记。[查看、纠正、暂停与忘记](PRIVACY.md)

## 维护公开版本

在技能源文件修改，随后运行 `python3 scripts/build_derived.py`，审阅差异，执行 `python3 scripts/verify_release.py` 和 `python3 -B -m unittest discover -s tests`。提交前逐项检查公开范围。使用虚构示例，不得附带私人档案、对话记录或本机配置。

[MIT 许可](LICENSE) · Hana contributors
