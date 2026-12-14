# Privacy and control · 记录与控制

**Installing skills does not enable persistent notes.** The default is adaptation within the conversation. The public package contains general instructions, source code and fictional examples. It does not ship a user profile.

**安装不等于授权记录。** 仅在个人环境中、经本人明确同意后跨对话保存摘要。共同使用的账号、代办任务和公开展示都不要读取私人档案。用户随时可以改变范围，当前要求优先。

## Scope · 三种范围

| Choice | What Hana can do |
| --- | --- |
| Session · 当前对话 | Adapt here. No file is created by reading the initial context. 本次要求只影响本次任务。 |
| Selected · 指定偏好 | Store only the preference the user explicitly requested. 仅保存主动要求记住的内容。 |
| Ongoing · 持续磨合 | With separate consent, summarize useful changes, test a hypothesis and look for counterexamples. 允许有依据地更新协作方式，待验证的猜测不自动应用。 |

The optional helper keeps plain-text JSON files in `~/.hana/` outside version control, separated by the helper's installation path. The managed targets use `growth.json` (Codex), `growth-claude.json` or `growth-gemini.json`. Unrecognized manual copies share `growth-manual.json`. Enable, pause and erase apply to the chosen installation only. Hosts pointing at the same helper can see the same file. Do not give a different host access without separate consent. It uses directory mode 0700 and file mode 0600. It does not transmit files or start a background process. These permissions are not encryption. An assistant host may receive tool output, store conversations or sync settings. Another process with the same account or access to backups may read the file. Keep the directory out of sync services. Do not use this helper on shared accounts.

各安装入口分开授权，暂停和清空也只针对所选入口。手动副本之间可能共用文件。相同系统账号下，路径隔离不能阻止其他程序主动读取。写入中断后可能有临时文件，清空时只会清理该入口可确认归属的暂存文件，若提示异常需私下核对。工具只处理协作摘要。不要记录真实姓名、联系方式、账号、路径、项目名称、客户资料、敏感属性、完整引文、秘密或第三人的资料。不要把记录加入技能目录、项目、共享提示、截图、反馈报告或公开附件。程序的格式检查不能判断一段话是否能识别某个人。写入前由使用者和助手共同维护边界。

## User requests and commands · 可以直接这样说

These examples use an installed, trusted copy of the helper. Run only the command corresponding to your choice. You may ask the assistant to operate it on your behalf. There is no need to run an enable command just to try Hana.

Codex 默认安装路径如下。Claude Code 把 `.agents` 改为 `.claude`，Gemini CLI 改为 `.gemini`。只有本人明确要求长期记忆时才启用。选择一项需要的操作，不要依次执行整张表。

```sh
J="$HOME/.agents/skills/hana-growth/scripts/journal.py"
```

| You can say · 本人意愿 | Command for a trusted personal installation |
| --- | --- |
| 默认只在本次对话适应 / Check active guidance | `python3 -I -B "$J" context --stage explore` |
| 只记我指定的偏好 / Remember only what I specify | `python3 -I -B "$J" enable --consent --scope selected` |
| 同意持续总结协作习惯 / Opt into ongoing learning | `python3 -I -B "$J" enable --consent --scope ongoing` |
| 让我看一下当前记录 / Review my notes privately | `python3 -I -B "$J" review` |
| 暂停 / Pause recall and new entries | `python3 -I -B "$J" pause` |
| 恢复原范围 / Resume the previous scope | `python3 -I -B "$J" resume --consent` |
| 忘掉一个主题 / Forget one topic across stages | `python3 -I -B "$J" forget option-count` |
| 清空协作记录 / Erase the whole journal | `python3 -I -B "$J" erase --confirm` |

Changing scope requires fresh permission. Narrowing to selected disables earlier inferred adjustments without deleting them. Explicitly request `review --include-inactive` to inspect those entries, then forget any that should be removed. Restoring ongoing access can reactivate unexpired tested notes. Pausing preserves the original scope and allows deliberate inspection or deletion. Expiry stops automatic use, it does not erase data. Uninstalling skills leaves notes untouched. Erasure affects this helper only, not chat history, other tools or backups.

纠正时说清新的适用条件。助手应检查当前版本，使用 `put --expect` 替换旧内容，出现冲突时先重新核对。只保留对合作有用的变化。若删除阶段例外后会恢复不合适的通用行为，也要核对通用记录。完整输入格式及复核期限见[本地工具说明](skills/hana-growth/reference/local-memory.md)。

## Sharing a change · 贡献前的检查

Share the method and an invented test case. Review file names, generated outputs, hidden metadata, commit attribution and the contents of packaged archives. Never upload a private folder or a raw conversation. If private information was already distributed, changing the current file alone does not retract copies or repository history.
