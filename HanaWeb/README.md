# Hana · 介绍页 / Landing page

从完整仓库直接打开 [index.html](index.html)，默认中文、浅色。无需构建、网络或第三方依赖。完整安装说明见[中文文档](../README.zh-CN.md)和[英文文档](../README.md)。

Open [index.html](index.html) in the repository. The page starts in Chinese with a light theme. Select **EN** for English. It works offline with no build step or third-party dependencies. See the [installation guide](../README.md) for the skills.

## 独立托管 / Static hosting

保留以下五个文件的相对位置。独立托管只需发布这五个文件。网页会列出安装命令和仓库文档名。只有从磁盘直接打开时，文档名才链接到上级目录的对应文件。安装技能仍需完整的仓库。

Serve these five files together. The hosted page displays installation instructions and the repository guide’s filename. Only the local file view links to the parent directory. Installing the skills requires the full repository.

| 文件 / File | 用途 / Purpose |
| --- | --- |
| [index.html](index.html) | 中文正文与英文翻译、示例和命令 / Chinese content, English translations, examples and commands |
| [styles.css](styles.css) | 版式、深浅主题与响应式布局 / Typography, themes and responsive layout |
| [app.js](app.js) | 语言、主题、场景与复制 / Language, theme, example selection and copying |
| [mark.svg](mark.svg) | 标志与网页图标 / Brand mark and favicon |
| [bloom.svg](bloom.svg) | 原创花卉插图 / Original botanical illustration |

网页只展示预设对话，不运行命令，不读取或写入个人协作摘要，也不保存浏览偏好。禁用脚本后仍可阅读中文正文、全部场景、技能和安装命令。

The examples are scripted. The page does not execute commands, access personal collaboration summaries or store browsing preferences. Without JavaScript, all examples, skills and commands remain readable in Chinese.

## 修改后检查 / Checks after editing

- 断网打开页面，检查宽屏与窄屏、两种语言和两套颜色。 / Open offline and check both languages and themes at desktop and mobile widths.
- 用键盘切换三个阶段，展开技能并复制示例。 / Use the keyboard to change stages, open a skill and copy its prompt.
- 切换 Codex 与 Claude Code，核对两条命令。只有正式安装含有 `--apply`。 / Switch between Codex and Claude Code. Only the installation command should include `--apply`.
- 禁用剪贴板写入时，检查手动复制反馈。 / Check the manual-copy fallback when clipboard writing is unavailable.
