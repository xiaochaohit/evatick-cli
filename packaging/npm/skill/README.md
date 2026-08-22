# EVA Skill for Codex

This package installs the EVA Codex Skill, which teaches Codex how to select and
use the locally installed `eva` CLI safely and predictably.

The Skill package depends on the matching EVA CLI version, so one npm command
installs both the `eva` command and the Skill installer:

```shell
npm install --global @evatick/skill
eva-skill install
eva-skill status
```

Restart Codex after installing or updating a Skill so it can rediscover the
instructions. To update an existing installation while preserving a recoverable
backup:

```shell
npm update --global @evatick/skill
eva-skill update
```

`eva-skill` installs into `$CODEX_HOME/skills/eva`, or `~/.codex/skills/eva`
when `CODEX_HOME` is unset. It does not use npm lifecycle scripts and never
silently overwrites an existing Skill.
