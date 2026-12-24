# Contributing

Use Python 3.11 or newer. Create a virtual environment and activate it using the
command appropriate to your shell, then install the development and PDF extras:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev,pdf]'
python -m pytest -q
python -m ruff check src tests scripts tasks.py example
python -m black --check src tests scripts tasks.py example
```

Format changed Python files with Black and use `ruff check --fix` for import
sorting. Keep changes compatible with the minimum Python version. Add regression
coverage for behavior changes; isolate filesystem, subprocess, and Git settings
so tests cannot modify the user's real projects, processes, caches, or global Git
configuration. Tests requiring POSIX symlinks or locking are skipped on Windows.

Build and exercise an actual distribution before changing packaging or discovery:

```bash
python -m build
python -m twine check --strict dist/*
python scripts/check_dist.py
python scripts/smoke_test.py
```

Run the smoke script with the interpreter from an environment in which the built
wheel was installed. It creates a separate temporary consumer project, exercises
all three console entry points, and verifies custom tasks and repeated setup.
`python -m build` builds the wheel from the source distribution by default.

CI installs the built wheel and tests CPython 3.11–3.15 on Linux and on both Intel
and Apple Silicon macOS. Each macOS architecture uses one runner and tests all
five Python versions sequentially in separate virtual environments, reducing
hosted runner requests. Windows checks cover the oldest/newest supported versions.
Separate jobs check the base installation without PDF dependencies and the declared
minimum runtime dependencies. The release gate requires both macOS architectures.

Keep `requires-python`, Python classifiers, tool targets, the CI matrix, and
README support statements in sync. Update the changelog for user-visible changes.
The version in `pyproject.toml` is authoritative; `stool.__version__` and the CLI
read the installed `stool-tasks` distribution metadata. Installation and publishing use
`stool-tasks`; Python imports use `stool`.
