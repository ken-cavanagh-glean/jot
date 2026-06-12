# Jot

Lightweight MCP server for tasks and notes. Single Python file, markdown storage, zero config.

## Install

```bash
pip install mcp
# or
uv pip install mcp
```

## Run

```bash
python jot.py
# or
uv run --with mcp jot.py
```

## Configure

### Claude Code / Claude Desktop / Glean Local MCP

```json
{
  "mcpServers": {
    "jot": {
      "command": "uv",
      "args": ["run", "--with", "mcp", "/path/to/jot.py"]
    }
  }
}
```

## Storage

Files live in `~/.jot/` by default. Override with `JOT_DIR` env var.

```
~/.jot/
├── tasks.md        # Checkbox-style task list
└── notes/
    ├── 2026-06-10.md   # Daily notes (auto-named)
    └── meeting.md      # Named notes
```

All files are plain markdown — readable in any editor, Obsidian, VS Code, etc.

## Tools

| Tool | Description |
|------|-------------|
| `add_task` | Add a task with optional tags and priority |
| `list_tasks` | List tasks filtered by status or tag |
| `complete_task` | Mark a task done (substring match) |
| `delete_task` | Remove a task entirely |
| `write_note` | Create or overwrite a note |
| `append_note` | Append to an existing note |
| `read_note` | Read a note or search across all notes |

## Environment

| Var | Default | Description |
|-----|---------|-------------|
| `JOT_DIR` | `~/.jot` | Storage directory |
