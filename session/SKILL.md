---
name: session
description: Use when querying, searching, archiving, deleting, or unarchiving Codex session JSONL files, including active and archived sessions.
---

# Codex Session Management

Use this skill to manage Codex session files. Session mutation is filesystem-sensitive, so use the bundled CLI for all query, delete, archive, and unarchive operations. Do not hand-write `rm` or `mv` commands for sessions unless the script is unavailable and the user explicitly approves the fallback.

## Commands

Run commands from this skill directory:

```bash
python3 scripts/codex_sessions.py list --all
python3 scripts/codex_sessions.py list --archived --query movie
python3 scripts/codex_sessions.py list --all --id 019e91b6
python3 scripts/codex_sessions.py delete 019e91b6
python3 scripts/codex_sessions.py delete 019e91b6 --confirm-permanent-delete
python3 scripts/codex_sessions.py unarchive 019e91b6
```

## Behavior

- Active sessions live under `~/.codex/sessions/YYYY/MM/DD/*.jsonl`.
- Archived sessions live under `~/.codex/archived_sessions/*.jsonl`.
- `list` defaults to active sessions. Use `--archived` for archived only, or `--all` for both.
- Query filters include `--query`, `--id`, `--cwd`, `--date`, and `--path`.
- `delete <target>` archives an active session by moving it to `archived_sessions`.
- `delete <target> --confirm-permanent-delete` permanently removes an archived session.
- `unarchive <target>` restores an archived session into the dated active session tree.

## Safety Rules

- Show matching sessions before destructive operations when the user has not provided a precise id or path.
- Treat permanent deletion as irreversible; require clear user intent before passing `--confirm-permanent-delete`.
- If the CLI reports ambiguous matches, ask the user for a more specific id or path.
- If the CLI reports an existing destination during unarchive, do not overwrite it.

## Manual Location

The CLI defaults to `~/.codex`. For tests or alternate Codex homes, pass:

```bash
python3 scripts/codex_sessions.py --codex-home /path/to/.codex list --all
```
