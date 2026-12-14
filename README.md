# <img src="HanaWeb/mark.svg" width="33" height="33" alt=""> Hana

**A collaborator that changes how it helps as your work changes.**

Twelve portable AI skills for deciding what to build, making it and checking the result. The growth skill starts with an empty slate.

[简体中文](README.zh-CN.md) · [Interactive guide](HanaWeb/README.md) · [Platform files](platforms/README.md) · [Privacy and controls](PRIVACY.md) · [What's new](CHANGELOG.md)

## Try the idea

> “When we explore, give me two genuinely different directions. Once we decide, give me a recommendation and the evidence that would change it.”

In exploration, Hana compares alternatives against the same constraints. At decision time, it leads with a choice and a counterexample. Later, if you start catching those edge cases yourself, it can step back to checking only the exceptions. “One sentence today” affects this answer. It does not silently become a permanent preference.

[How it works](ABOUT.md) · [More examples](skills/hana-growth/reference/scenarios.md)

## Install for your own account

Clone or download this repository, review it, then run these commands in its root. For a managed installation use Python 3.9+ on macOS or Linux with the default configuration paths.

```sh
python3 scripts/install.py --target codex
python3 scripts/install.py --target codex --apply
```

The first command previews. The second installs the skills and adds a short, removable block to your user instructions. Choose one target per host. Use **claude** for Claude Code or **gemini** for Gemini CLI instead of **codex**. The installer refuses to replace unmanaged skills, symlinked targets or edited managed files. It never reads or creates a personal journal.

Start a fresh session. Ask “Which Hana skills are available, and what will you remember by default?” Look for the growth guidance and session-only behavior. Actual invocation depends on the host, its configuration and the task. Specialist instructions load as needed. Keep the lightweight global entry separate from the [standalone file](AGENTS.md).

**Update** by reviewing the new distribution and running the same pair of commands. **Remove** with `python3 scripts/install.py --target codex --remove`, then add `--apply`. Existing instructions outside the Hana block and any personal notes stay in place. If you want to erase your notes too, do so before removing the helper. See [controls](PRIVACY.md).

### Claude Code plugin option

For on-demand, namespaced skills instead of a managed installation, open Claude Code at the root of a trusted, clean copy.

```text
/plugin marketplace add ./
/plugin install hana@hana
```

Then try `/hana:hana-growth`. Installing the plugin alone does not edit your global instructions or enable long-term storage. For the global entry use the managed installer above or deliberately merge the guidance. Avoid installing the same set twice. See the [Claude Code plugin guide](https://code.claude.com/docs/en/discover-plugins).

### Other hosts

Use the [platform guide](platforms/README.md) for Cursor, Aider, web assistants, custom homes or manual setup. Standalone files work without a script. They cannot grant the host persistent memory. For an existing installation, follow the [migration steps](CHANGELOG.md) before enabling both old and new rules.

## Choose by the question

| If you need to… | Skill |
| --- | --- |
| Turn an open request into a useful outcome | [Hana](skills/hana/SKILL.md) |
| Adapt style and support over time, correct or forget a preference | [Grow together](skills/hana-growth/SKILL.md) |
| Decide what deserves the next investment | [Product decisions](skills/hana-product-decision/SKILL.md) |
| Trace the real input, release artifact and handoff | [Delivery](skills/hana-production/SKILL.md) |
| Coordinate concurrent changes without collisions | [Parallel work](skills/hana-parallel/SKILL.md) |
| Reproduce a failure and check a fix independently | [Audit](skills/hana-auditor/SKILL.md) |
| Bound retries and know when to stop | [Loops](skills/hana-loop/SKILL.md) |
| Choose a visual direction and judge a sample | [Art direction](skills/hana-art-director/SKILL.md) |
| Turn visual references into usable interactions | [Reference design](skills/hana-reference-design/SKILL.md) |
| Take an approved sample through production | [Art production](skills/hana-art-production/SKILL.md) |
| Make a brand recognizable across media | [Visual identity](skills/hana-vi/SKILL.md) |
| Keep a design catalogue and its evidence in sync | [HTML catalogue](skills/hana-html-codex/SKILL.md) |

## What stays private

By default Hana adapts within this conversation. You can explicitly ask for a specific preference to be remembered, or opt into ongoing collaboration notes. The optional helper stores short, reviewable summaries locally, outside the repository. It has no network or background service. The assistant host may process prompts, tool output or history under its own policies. Never give private notes to a shared session. [Inspect, pause or erase](PRIVACY.md).

## Maintain the public package

Edit the skill sources. Regenerate portable files with `python3 scripts/build_derived.py`, review the diff, run `python3 scripts/verify_release.py` and `python3 -B -m unittest discover -s tests`. Public examples are fictional. No private logs, machine-specific configuration or user profiles belong in the package.

[MIT license](LICENSE) · Hana contributors
