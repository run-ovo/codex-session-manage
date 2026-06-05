# Codex Session Manager Skill

A Codex skill for managing Codex session JSONL files. It can list/search active and archived sessions, archive active sessions, permanently delete archived sessions with confirmation, and unarchive archived sessions.

## Install

Use the Codex skill installer:

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo run-ovo/codex-session-manage --path session
```

Restart Codex after installation so the new skill is picked up.

## Use With Codex

Ask Codex naturally:

```text
Use session to list all Codex sessions, including archived ones.
Use session to search archived sessions for movie.
Use session to delete session 019e91b6.
Use session to unarchive session 019e91b6.
```

## Manual CLI

```bash
python3 ~/.codex/skills/session/scripts/codex_sessions.py list --all
python3 ~/.codex/skills/session/scripts/codex_sessions.py list --archived --query movie
python3 ~/.codex/skills/session/scripts/codex_sessions.py delete <id-or-path>
python3 ~/.codex/skills/session/scripts/codex_sessions.py delete <id-or-path> --confirm-permanent-delete
python3 ~/.codex/skills/session/scripts/codex_sessions.py unarchive <id-or-path>
```

The CLI defaults to `~/.codex`. For alternate locations, pass `--codex-home /path/to/.codex`.
