#!/usr/bin/env python3
"""Jot — lightweight MCP server for tasks and notes. Markdown storage, zero config."""

import os
import re
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

NOTES_DIR = Path(os.environ.get("JOT_DIR", os.path.expanduser("~/.jot")))
TASKS_FILE = NOTES_DIR / "tasks.md"
NOTES_SUBDIR = NOTES_DIR / "notes"

mcp = FastMCP("jot", instructions="Task and note tracking via markdown files.")


def _ensure_dirs():
    NOTES_SUBDIR.mkdir(parents=True, exist_ok=True)


def _ensure_tasks_file():
    _ensure_dirs()
    if not TASKS_FILE.exists():
        TASKS_FILE.write_text("# Tasks\n\n## Active\n\n## Done\n", encoding="utf-8")


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── Tasks ──────────────────────────────────────────────


@mcp.tool()
def add_task(title: str, tags: str = "", priority: str = "") -> str:
    """Add a task to the active list.

    Args:
        title: Task description.
        tags: Space-separated tags (e.g. "high-impact quick").
        priority: Optional priority marker (e.g. "high", "low").
    """
    _ensure_tasks_file()
    tag_str = " ".join(f"#{t.lstrip('#')}" for t in tags.split() if t)
    line = f"- [ ] {title}"
    if tag_str:
        line += f" {tag_str}"

    text = TASKS_FILE.read_text(encoding="utf-8")
    marker = "## Active"
    if marker in text:
        text = text.replace(marker, f"{marker}\n{line}", 1)
    else:
        text += f"\n{line}\n"
    TASKS_FILE.write_text(text, encoding="utf-8")
    return f"Added: {line}"


@mcp.tool()
def list_tasks(status: str = "active", tag: str = "") -> str:
    """List tasks, optionally filtered.

    Args:
        status: "active", "done", or "all".
        tag: Filter to tasks containing this tag.
    """
    _ensure_tasks_file()
    text = TASKS_FILE.read_text(encoding="utf-8")
    lines = text.splitlines()

    section = None
    results = []
    for line in lines:
        if line.strip().startswith("## Active"):
            section = "active"
            continue
        elif line.strip().startswith("## Done"):
            section = "done"
            continue
        elif line.strip().startswith("## "):
            section = None
            continue

        is_task = line.strip().startswith("- [")
        if not is_task:
            continue

        if status == "active" and section != "active":
            continue
        if status == "done" and section != "done":
            continue

        if tag and f"#{tag.lstrip('#')}" not in line:
            continue

        results.append(line.strip())

    if not results:
        return "No tasks found."
    return "\n".join(results)


@mcp.tool()
def complete_task(query: str) -> str:
    """Mark a task as done. Moves it from Active to Done with a timestamp.

    Args:
        query: Text that uniquely matches the task title (substring match).
    """
    _ensure_tasks_file()
    text = TASKS_FILE.read_text(encoding="utf-8")
    lines = text.splitlines()

    pattern = query.lower()
    matched_idx = None
    matched_line = None

    for i, line in enumerate(lines):
        if line.strip().startswith("- [ ]") and pattern in line.lower():
            if matched_idx is not None:
                return f"Ambiguous: multiple tasks match '{query}'. Be more specific."
            matched_idx = i
            matched_line = line

    if matched_idx is None:
        return f"No active task matching '{query}'."

    lines.pop(matched_idx)
    done_line = matched_line.replace("- [ ]", "- [x]", 1).rstrip() + f" ({_today()})"

    done_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith("## Done"):
            done_idx = i
            break

    if done_idx is not None:
        lines.insert(done_idx + 1, done_line)
    else:
        lines.append("\n## Done")
        lines.append(done_line)

    TASKS_FILE.write_text("\n".join(lines), encoding="utf-8")
    return f"Completed: {done_line.strip()}"


@mcp.tool()
def delete_task(query: str) -> str:
    """Remove a task entirely (no Done record).

    Args:
        query: Text that uniquely matches the task (substring match).
    """
    _ensure_tasks_file()
    text = TASKS_FILE.read_text(encoding="utf-8")
    lines = text.splitlines()

    pattern = query.lower()
    matched_idx = None

    for i, line in enumerate(lines):
        if line.strip().startswith("- [") and pattern in line.lower():
            if matched_idx is not None:
                return f"Ambiguous: multiple tasks match '{query}'. Be more specific."
            matched_idx = i

    if matched_idx is None:
        return f"No task matching '{query}'."

    removed = lines.pop(matched_idx).strip()
    TASKS_FILE.write_text("\n".join(lines), encoding="utf-8")
    return f"Deleted: {removed}"


# ── Notes ──────────────────────────────────────────────


def _resolve_note(name: str | None) -> tuple[Path, bool]:
    """Returns (path, is_daily)."""
    _ensure_dirs()
    if not name:
        return NOTES_SUBDIR / f"{_today()}.md", True
    safe = re.sub(r"[^\w\-. ]", "", name).strip().replace(" ", "-").lower()
    if not safe.endswith(".md"):
        safe += ".md"
    return NOTES_SUBDIR / safe, False


@mcp.tool()
def write_note(content: str, name: str = "") -> str:
    """Create or overwrite a note.

    Args:
        content: Note content (markdown).
        name: Note name. Omit for today's daily note.
    """
    path, is_daily = _resolve_note(name or None)
    if is_daily:
        path.write_text(f"# {_today()}\n\n{content}\n", encoding="utf-8")
    else:
        frontmatter = f"---\ncreated: {_now_iso()}\n---\n\n"
        path.write_text(frontmatter + content + "\n", encoding="utf-8")
    return f"Wrote {path.name} ({len(content)} chars)"


@mcp.tool()
def append_note(content: str, name: str = "") -> str:
    """Append content to an existing note (or create it).

    Args:
        content: Content to append (markdown).
        name: Note name. Omit for today's daily note.
    """
    path, is_daily = _resolve_note(name or None)
    if not path.exists():
        return write_note(content, name)
    existing = path.read_text(encoding="utf-8")
    if is_daily and not content.startswith("- "):
        content = f"- {content}"
    path.write_text(existing.rstrip("\n") + "\n" + content + "\n", encoding="utf-8")
    return f"Appended to {path.name} ({len(content)} chars)"


@mcp.tool()
def read_note(name: str = "", query: str = "") -> str:
    """Read a note by name, or search all notes for a string.

    Args:
        name: Note name to read. Omit to search.
        query: Search string (grep across all notes). Ignored if name is given.
    """
    _ensure_dirs()
    if name:
        path, _ = _resolve_note(name)
        if not path.exists():
            return f"Note '{name}' not found."
        return path.read_text(encoding="utf-8")

    if query:
        results = []
        pattern = query.lower()
        for f in sorted(NOTES_SUBDIR.glob("*.md")):
            text = f.read_text(encoding="utf-8")
            if pattern in text.lower():
                preview = next(
                    (ln.strip() for ln in text.splitlines() if pattern in ln.lower()),
                    "",
                )
                results.append(f"**{f.stem}**: {preview}")
        if not results:
            return f"No notes matching '{query}'."
        return "\n".join(results)

    files = sorted(NOTES_SUBDIR.glob("*.md"), reverse=True)[:20]
    if not files:
        return "No notes yet."
    return "Recent notes:\n" + "\n".join(f"- {f.stem}" for f in files)


if __name__ == "__main__":
    mcp.run()
