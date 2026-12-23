# Example Third-Party Project

This directory demonstrates how a third-party project would use `stool`.
Install the `stool-tasks` distribution to provide the `stool` commands and Python package.

## Structure

```
my-project/
├── tasks.py              # Bootstrap file (2 lines)
├── _stool/               # Custom tasks directory
│   ├── __init__.py
│   ├── _settings.py      # Project configuration
│   └── deploy.py         # Example custom tasks
└── src/                  # Your actual project code
    └── myapp/
        └── __init__.py
```

## Usage

Requires Python 3.11+. For custom tasks using project dependencies, install `stool-tasks`
into that same project environment.

1. Install `stool-tasks` into your project:
   ```bash
   uv add --dev stool-tasks
   # Or, inside an active virtual environment:
   python -m pip install stool-tasks
   ```

   With uv, prefix the following commands with `uv run`. An isolated
   `uv tool install stool-tasks` is also available for tasks that do not need packages
   from the project's environment.

2. Initialize (two options):
   ```bash
   # Option 1: Use standalone command
   stool-init            # Creates tasks.py
   stool init.project --no-gitignore  # Creates _stool/ without prompts

   # Option 2: Manual
   # Create tasks.py with 2 lines, then:
   stool init.project --no-gitignore
   ```

3. Use commands:
   ```bash
   stool -l                # List all tasks
   stool hello             # Run builtin command
   stool deploy            # Run custom command
   st deploy               # Short alias
   ```

## Key Points

- Only `tasks.py` and `_stool/` are needed
- `tasks.py` is just 2 lines
- Custom tasks in `_stool/*.py` are auto-discovered
- All builtin commands from `stool` are available
- Configuration in `_stool/_settings.py`
