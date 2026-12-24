# stool

Modern Python project task management with automatic command discovery.

Install the PyPI distribution `stool-tasks`; use the `st` or `stool` command and import
the `stool` Python package.

<img src="https://images.pexels.com/photos/11112743/pexels-photo-11112743.jpeg?auto=compress&amp;cs=srgb&amp;w=640" alt="A rustic wooden stool with blue and white painted legs" width="320">

Photo by [Ksenia Chernaya](https://www.pexels.com/photo/photo-of-a-wooden-stool-chair-11112743/), used under the [Pexels License](https://www.pexels.com/license/).

## Overview

`stool` is a task management framework built with modern Python practices. It provides:

- **Zero-config task discovery**: Install the package and bootstrap with one command
- **Automatic merging**: Builtin commands + your custom commands unified
- **Minimal footprint**: Only `tasks.py` (2 lines) and `_stool/` directory needed
- **Python 3.11+**: Uses `pyproject.toml`, src layout, and pathlib

## Installation

Requires Python 3.11 or newer. CI covers CPython 3.11–3.15 on Linux and on Intel
and Apple Silicon macOS, with Windows checks on Python 3.11 and 3.15.

For custom tasks that import your project's dependencies, install `stool-tasks` into the
project environment:

```bash
uv add --dev stool-tasks
uv run stool-init
uv run st init.project --no-gitignore
uv run st hello
```

Or activate your project's virtual environment and use pip:

```bash
python -m pip install stool-tasks
stool-init
st init.project --no-gitignore
st hello
```

For a standalone installation:

```bash
uv tool install stool-tasks
# Alternatively: pipx install stool-tasks
```

Use `st` as a shorter alias for `stool`. An isolated tool uses its own Python
environment; it does not automatically have your project's dependencies. Use
`uv tool install --python 3.11 stool-tasks` to select an interpreter explicitly.
The examples below assume stool is available in your active environment; with
a uv project, prefix commands with `uv run`.

For PDF commands:

```bash
python -m pip install "stool-tasks[pdf]"
# For an isolated installation: uv tool install --force "stool-tasks[pdf]"
brew install ghostscript  # for image recompression
```

On Debian/Ubuntu, install Ghostscript with `apt install ghostscript`.
`stool-tasks[all]` includes all optional runtime features and currently equals
`stool-tasks[pdf]`. Lossless PDF compression uses pypdf and does not require Ghostscript.

Upgrade with `uv add --dev --upgrade stool-tasks`, `python -m pip install --upgrade stool-tasks`,
or `uv tool upgrade stool-tasks`, according to how you installed it. Remove it with
`uv remove --dev stool-tasks`, `python -m pip uninstall stool-tasks`, or `uv tool uninstall stool-tasks`.

## Quick Start

### Method 1: Using stool-init (Recommended)

```bash
# Navigate to your project
cd my-project

# Bootstrap stool (creates tasks.py)
stool-init

# Complete setup (creates _stool/ directory)
stool init.project

# Complete setup without prompts or Git ignore changes:
stool init.project --no-gitignore

# Or with gitignore: 
# (in case you don't want to commit stool related files in your project)
stool init.project --add-to-gitignore
stool init.project --global-gitignore
```

### Method 2: Manual Setup

1. Create `tasks.py` in your project root:
    ```python
    from stool.tasks import init as namespace
    namespace = namespace(__file__)
    ```

2. Complete setup:
    ```bash
    stool init.project
    ```

### Verify Installation

```bash
# List all available tasks
stool -l

# Run the hello world example
stool hello

# Get help for a specific task
stool --help hello
```

## Project Structure

After initialization, your project will have:

```
my-project/
├── tasks.py              # Bootstrap (2 lines)
├── _stool/               # Your custom tasks
│   ├── __init__.py
│   ├── _settings.py      # Configuration
│   └── mycommand.py      # Your tasks
└── ... your project files
```

## Creating Custom Tasks

Add Python files in the `_stool/` directory:

```python
# _stool/deploy.py

import invoke

@invoke.task(default=True)
def production(ctx):
    """Deploy to production."""
    print("Deploying to production...")
    ctx.run("./deploy.sh production")

@invoke.task()
def staging(ctx):
    """Deploy to staging."""
    print("Deploying to staging...")
    ctx.run("./deploy.sh staging")
```

Your tasks are immediately available:

```bash
stool deploy              # Runs deploy.production (default)
stool deploy.staging      # Runs deploy.staging
```

## Configuration

Edit `_stool/_settings.py` to configure stool for your project:

```python
from stool.settings import create_env

env = create_env(
    # Disable specific base commands
    disabled_tasks=[
        'hello.*',           # Disable all hello tasks
        'hello.user',        # Or disable a specific task
    ],

    # Add custom settings
    deployment_env='production',
    api_endpoint='https://api.example.com',
)
```

Access settings in your tasks:

```python
@invoke.task()
def deploy(ctx):
    env = ctx.config.deployment_env
    print(f"Deploying to {env}")
```

## Built-in Commands

### stool-init

Standalone command to bootstrap stool (creates `tasks.py`):

```bash
stool-init              # Creates tasks.py
```

### hello - Example commands

```bash
stool hello              # Hello current user (default)
stool hello.user         # Greet current user
```

### init - Project initialization

```bash
stool init.project       # Initialize stool in current project
stool init.clean         # Remove stool from project
```

### pdf - PDF utilities

```bash
stool pdf.compress --source input.pdf --output output.pdf
stool pdf.compress --source input.pdf --quality screen     # Smaller, lower quality
stool pdf.compress --source input.pdf --lossless           # No image recompression
stool pdf.compres --source input.pdf --output output.pdf   # Alias
```

## How It Works

### The Bootstrap Problem

Without `tasks.py`, you can't run `stool` commands. The `stool-init` command solves this:

```bash
pip install stool-tasks      # Install the stool-tasks distribution
cd my-project
stool-init             # Creates tasks.py before the project has any tasks
stool init.project       # Now stool works! Creates _stool/
```

### Task Discovery

When you run `stool`, the system:

1. Scans `stool/` (installed package) for builtin commands
2. Scans your project's `_stool/` for local commands
3. Merges them into a unified namespace
4. Respects `disabled_tasks` configuration

### Bootstrap Pattern

Your `tasks.py` contains just:

```python
from stool.tasks import init as namespace
namespace = namespace(__file__)
```

This:
- Sets the project root
- Discovers all tasks
- Returns a merged collection
- Makes everything available to `invoke`

## Gitignore Support

The `stool init.project` command can automatically add stool files to gitignore.

### Interactive Prompt

When you run `stool init.project` (after `stool-init`), it will ask:

```
Add tasks.py and _stool/ to global Git ignore? [Y/n]:
```

### Command Line Flags

Or use flags to skip the prompt:

```bash
# Add to local .gitignore
stool init.project --add-to-gitignore

# Add to global ~/.gitignore_global
stool init.project --global-gitignore

# Keep files visible to Git, without a prompt
stool init.project --no-gitignore
```

## Advanced Usage

### Custom Namespace

Override the default namespace in your task file:

```python
# _stool/mycommand.py

NAMESPACE = 'deploy'  # Use 'deploy' instead of 'mycommand'

import invoke

@invoke.task()
def prod(ctx):
    """Deploy to production."""
    pass
```

Now available as: `stool deploy.prod`

### Task Dependencies

```python
@invoke.task()
def build(ctx):
    """Build the project."""
    ctx.run("python -m build")

@invoke.task(pre=[build])
def deploy(ctx):
    """Deploy (builds first)."""
    ctx.run("./deploy.sh")
```

### Accessing Other Tasks

```python
from stool.tasks import exists, context

@invoke.task()
def check(ctx):
    """Check if a task exists."""
    if exists('hello.user'):
        print("hello.user exists")
```

### Git worktrees

```bash
st git.worktree feat/example
st git.worktree feat/example --path ../custom-checkout
st git.list
```

New worktrees default to `<project>/.worktree/<sanitized-branch>`.
New branches start at the current HEAD; existing branches reuse their checkout.
The command adds `.worktree/` to the global Git ignore file, preserving other rules.
It uses `core.excludesFile` when set, otherwise `$XDG_CONFIG_HOME/git/ignore`
(or `~/.config/git/ignore`). Ignore-file errors stop creation.

Choose files separately for each project in `_stool/_settings.py`:

```python
from stool.settings import create_env

env = create_env(
    worktree_symlink=["_stool", "tasks.py", ".venv"],
    worktree_copy=[".env"],
)
```

Both lists default to empty. Paths are relative to the source checkout.
Missing sources and existing destinations are skipped. Directories can be copied
or linked. Running the command again also prepares missing files in an existing
worktree. Remove any local `git.worktree` task to use the built-in task.

### macOS disk cleanup

```bash
st cleanup --dry-run       # Preview selected user caches and logs
st cleanup                 # Clear selected user caches and logs
st cleanup --system        # Also erase unified system logs (sudo password required)
```

The command clears user logs, Chrome cache, pip and build caches, Homebrew
downloads, and PyCharm/WebStorm caches. It preserves JetBrains Local History.
System log cleanup uses macOS's `log erase` command and requires administrator
access. The command is built in, so projects using `tasks.py` and `_stool/`
inherit it automatically.

### Storage analysis and cleanup

```bash
st storage                              # Report known storage locations, largest first
st storage.clear --dry-run              # Preview the four cleanup targets
st storage.clear                        # Clear all four targets
st storage.clear --target node,uv       # Clear selected targets
st storage.clear --target uv --force-uv  # Override an in-use uv cache lock
```

The report shows available disk space and sizes for development caches, container
VMs, downloaded models, saved Insomnia responses, Codex worktrees, and `~/Dev`.
Protected folders are marked when their sizes cannot be fully read. Folder sizes
are estimates; actual recovered space can differ because files may share blocks.

Only four targets can be cleared: `pre-commit` (`~/.cache/pre-commit`), `uv`
(`~/.cache/uv`), `node` (`~/.nvm/.cache`), and `pycharm-dump`
(`~/java_error_in_pycharm.hprof`). Caches rebuild or download again when needed;
the crash dump is deleted. Other reported locations require a separate review.
Cleanup prints the change in available disk space and rejects symlinked target
paths. A failed target is reported while the remaining targets are processed.

The uv target uses `uv cache clean`. In-use caches are skipped unless you pass
`--force-uv` after checking the active jobs. These commands are macOS-only and
are discovered automatically in projects that use stool.

### Development ports

```bash
st port.clear               # Stop processes listening on the default port
st port.clear --port 9000   # Override for this invocation
```

`port.clear-used-port` is also available. Requires `lsof` and a POSIX shell.
The default port is 8000. Override it per project in `_stool/_settings.py`:

```python
from stool.settings import create_env

env = create_env(default_port=9000)
```

## Platform support

| Commands | Requirements |
| --- | --- |
| Initialization, task discovery, settings, hello | Python 3.11+ on Linux, macOS, or Windows |
| Git commands and worktrees | Git on PATH; configured symlink paths need OS symlink support |
| PDF lossless compression | `stool-tasks[pdf]` |
| PDF image recompression | Ghostscript (`gs` on PATH) |
| Port clearing | POSIX shell and `lsof` |
| Cleanup and storage | macOS; storage cache cleanup also needs `uv` for its uv target |

Cleanup commands delete selected files, and port commands terminate listening
processes. Use the documented dry-run options before cleanup. Unsupported commands
report their platform or dependency requirements.

## Public API and contributing

The supported integration points are `stool.tasks.init`, `stool.tasks.exists`,
`stool.tasks.context`, and `stool.settings.create_env`, along with documented CLI
commands and configuration keys. Modules starting with `_` are implementation details.
Local tasks with the same namespace and task name override built-ins; a local
default takes precedence. `disabled_tasks` filters built-ins, leaving local tasks
available. Custom tasks run with the Python environment that launched stool.

During the 0.x series, breaking changes may appear in minor releases and will be
recorded in the [changelog](https://github.com/kumarvimal/stool/blob/main/CHANGELOG.md).
Python versions are added to CI before being advertised and may be retired in a
minor release after upstream support ends.

See [contributing](https://github.com/kumarvimal/stool/blob/main/CONTRIBUTING.md)
and [release instructions](https://github.com/kumarvimal/stool/blob/main/RELEASING.md).
Report bugs with your stool version, Python version, OS, and a minimal example in
[GitHub Issues](https://github.com/kumarvimal/stool/issues).
