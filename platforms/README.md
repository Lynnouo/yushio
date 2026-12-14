# Platform guide · 平台入口

Choose one way to install per host. The [managed installer](../scripts/install.py) copies all twelve skills to your personal account and appends a short removable growth rule. The [standalone guide](../AGENTS.md) embeds the core and growth instructions plus a short working method for each specialty. It travels without companion files. Cursor gets a rule per skill. These options do not enable personal storage.

| Host | Recommended approach | Portable alternative |
| --- | --- | --- |
| [Codex](codex/README.md) | `--target codex` | [AGENTS.md](codex/AGENTS.md) |
| Claude Code | `--target claude` or the [plugin](../.claude-plugin/plugin.json) | Merge the standalone guide into a trusted instructions file |
| [Gemini CLI](gemini-cli/README.md) | `--target gemini` | [GEMINI.md](gemini-cli/GEMINI.md) |
| [Cursor](cursor/README.md) | [Project rules](cursor/.cursor/rules/) | Load only the rules needed |
| [Aider](aider/README.md) | [CONVENTIONS.md](aider/CONVENTIONS.md) | Supply it as a read-only reference |
| [ChatGPT](chatgpt/README.md) | [Compact prompt](chatgpt/system-prompt.md) | Use it only for this conversation |
| [Claude on the web](claude-web/README.md) | [Project knowledge](claude-web/project-knowledge.md) | Use the relevant parts in a conversation |

For a custom home, Windows, an existing override or managed enterprise environment, merge the relevant guidance manually in the location your host actually uses. Do not replace an existing file wholesale. Test a new session with a harmless prompt. A rule file cannot guarantee host support, cross-session recall or tool permissions.

全局安装适合个人工作环境。共享项目只放通用工作方法，禁止附带个人记录。按当前工具配置选择一个入口，手动合入时保留已有约定。每轮遵守本次要求，默认不持久化。参见[安装](../README.zh-CN.md)与[隐私控制](../PRIVACY.md)。
