#!/usr/bin/env python3
import argparse
import json
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


ARCHIVED_DIR = "archived_sessions"
SESSIONS_DIR = "sessions"


@dataclass(frozen=True)
class SessionRecord:
    status: str
    path: Path
    session_id: str
    timestamp: str
    cwd: str
    first_user_message: str

    @property
    def searchable_text(self):
        return "\n".join(
            [
                self.status,
                self.session_id,
                self.timestamp,
                self.cwd,
                str(self.path),
                self.path.name,
                self.first_user_message,
            ]
        ).lower()


def parse_record(path, status):
    meta = {}
    first_user_message = ""
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                payload = row.get("payload") or {}
                if row.get("type") == "session_meta" and not meta:
                    meta = payload
                if (
                    row.get("type") == "event_msg"
                    and payload.get("type") == "user_message"
                    and not first_user_message
                ):
                    first_user_message = str(payload.get("message") or "")
                if meta and first_user_message:
                    break
    except OSError as exc:
        return SessionRecord(status, path, "", "", f"<read error: {exc}>", "")

    return SessionRecord(
        status=status,
        path=path,
        session_id=str(meta.get("id") or id_from_filename(path.name)),
        timestamp=str(meta.get("timestamp") or timestamp_from_filename(path.name) or ""),
        cwd=str(meta.get("cwd") or ""),
        first_user_message=first_user_message,
    )


def id_from_filename(name):
    match = re.search(r"([0-9a-f]{8}-[0-9a-f-]{27,})\.jsonl$", name, re.IGNORECASE)
    return match.group(1) if match else ""


def filename_date(name):
    match = re.search(r"(\d{4})-(\d{2})-(\d{2})T", name)
    if match:
        return match.groups()
    return None


def timestamp_date(timestamp):
    if not timestamp:
        return None
    normalized = timestamp.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    return f"{parsed.year:04d}", f"{parsed.month:02d}", f"{parsed.day:02d}"


def iter_records(codex_home, include_active=True, include_archived=False):
    if include_active:
        active_root = codex_home / SESSIONS_DIR
        if active_root.exists():
            for path in sorted(active_root.rglob("*.jsonl")):
                yield parse_record(path, "active")
    if include_archived:
        archived_root = codex_home / ARCHIVED_DIR
        if archived_root.exists():
            for path in sorted(archived_root.glob("*.jsonl")):
                yield parse_record(path, "archived")


def apply_filters(records, args):
    filtered = list(records)
    if getattr(args, "query", None):
        needle = args.query.lower()
        filtered = [record for record in filtered if needle in record.searchable_text]
    if getattr(args, "id", None):
        needle = args.id.lower()
        filtered = [record for record in filtered if record.session_id.lower().startswith(needle)]
    if getattr(args, "cwd", None):
        needle = args.cwd.lower()
        filtered = [record for record in filtered if needle in record.cwd.lower()]
    if getattr(args, "date", None):
        needle = args.date
        filtered = [record for record in filtered if needle in record.timestamp or needle in str(record.path)]
    if getattr(args, "path", None):
        needle = args.path.lower()
        filtered = [record for record in filtered if needle in str(record.path).lower()]
    return filtered


def print_records(records):
    for record in records:
        message = one_line(record.first_user_message)
        print(
            f"{record.status}\t{record.session_id}\t{record.timestamp}\t"
            f"{record.cwd}\t{record.path}\t{message}"
        )


def one_line(text, limit=120):
    compact = " ".join(str(text).split())
    return compact if len(compact) <= limit else compact[: limit - 3] + "..."


def include_flags(args):
    if getattr(args, "all", False):
        return True, True
    if getattr(args, "archived", False):
        return False, True
    if getattr(args, "active", False):
        return True, False
    return True, False


def resolve_unique(codex_home, target, include_active=True, include_archived=True):
    target_path = Path(target).expanduser()
    if target_path.exists():
        return parse_record(target_path, "archived" if ARCHIVED_DIR in target_path.parts else "active")

    target_lower = target.lower()
    records = list(iter_records(codex_home, include_active, include_archived))
    matches = [
        record
        for record in records
        if record.session_id.lower().startswith(target_lower)
        or target_lower in record.path.name.lower()
        or target_lower in str(record.path).lower()
    ]
    if not matches:
        raise UserError(f"No session matched: {target}")
    if len(matches) > 1:
        lines = "\n".join(
            f"  {record.status}\t{record.session_id}\t{record.path}" for record in matches[:20]
        )
        raise UserError(f"Ambiguous session match for {target}:\n{lines}")
    return matches[0]


def archive_active(codex_home, record):
    archived_root = codex_home / ARCHIVED_DIR
    archived_root.mkdir(parents=True, exist_ok=True)
    destination = archived_root / record.path.name
    if destination.exists():
        raise UserError(f"Archive destination already exists: {destination}")
    record.path.rename(destination)
    print(f"archived\t{record.session_id}\t{destination}")


def delete_archived(record):
    record.path.unlink()
    print(f"deleted\t{record.session_id}\t{record.path}")


def unarchive(codex_home, record):
    if record.status != "archived":
        raise UserError(f"Only archived sessions can be unarchived: {record.path}")
    parts = filename_date(record.path.name) or timestamp_date(record.timestamp)
    if not parts:
        raise UserError(f"Could not determine session date: {record.path}")
    year, month, day = parts
    destination = codex_home / SESSIONS_DIR / year / month / day / record.path.name
    if destination.exists():
        raise UserError(f"Destination already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    record.path.rename(destination)
    print(f"unarchived\t{record.session_id}\t{destination}")


class UserError(Exception):
    pass


def command_list(args):
    include_active, include_archived = include_flags(args)
    records = iter_records(args.codex_home, include_active, include_archived)
    print_records(apply_filters(records, args))
    return 0


def command_delete(args):
    record = resolve_unique(args.codex_home, args.target, True, True)
    if record.status == "active":
        archive_active(args.codex_home, record)
        return 0
    if not args.confirm_permanent_delete:
        raise UserError(
            "Refusing permanent delete for archived session without --confirm-permanent-delete"
        )
    delete_archived(record)
    return 0


def command_unarchive(args):
    record = resolve_unique(args.codex_home, args.target, False, True)
    unarchive(args.codex_home, record)
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="Manage Codex session JSONL files.")
    parser.add_argument(
        "--codex-home",
        type=Path,
        default=Path.home() / ".codex",
        help="Codex home directory. Defaults to ~/.codex.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="List or search sessions.")
    list_parser.add_argument("--all", action="store_true", help="Include active and archived sessions.")
    list_parser.add_argument("--active", action="store_true", help="Include only active sessions.")
    list_parser.add_argument("--archived", action="store_true", help="Include only archived sessions.")
    list_parser.add_argument("--query", help="Substring search across id, path, cwd, and first user message.")
    list_parser.add_argument("--id", help="Session id prefix.")
    list_parser.add_argument("--cwd", help="Substring search in cwd.")
    list_parser.add_argument("--date", help="Date substring, for example 2026-06-05.")
    list_parser.add_argument("--path", help="Substring search in file path.")
    list_parser.set_defaults(func=command_list)

    delete_parser = subparsers.add_parser("delete", help="Archive active sessions or delete archived sessions.")
    delete_parser.add_argument("target", help="Session id prefix, filename substring, or path.")
    delete_parser.add_argument(
        "--confirm-permanent-delete",
        action="store_true",
        help="Required to permanently delete an archived session.",
    )
    delete_parser.set_defaults(func=command_delete)

    unarchive_parser = subparsers.add_parser("unarchive", help="Restore an archived session.")
    unarchive_parser.add_argument("target", help="Archived session id prefix, filename substring, or path.")
    unarchive_parser.set_defaults(func=command_unarchive)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    args.codex_home = args.codex_home.expanduser()
    try:
        return args.func(args)
    except UserError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
