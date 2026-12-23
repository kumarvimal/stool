# Changelog

## 0.1.0a1

- Published under the PyPI distribution name `stool-tasks`, providing the `stool`
  Python package and CLI commands.
- First public alpha release, supporting CPython 3.11–3.15.
- Automatic discovery of built-in tasks and project-local tasks with overrides,
  aliases, settings, and task dependencies.
- `stool`, `st`, and `stool-init` console commands.
- Noninteractive initialization with `--no-gitignore`; explicit local/global
  Git ignore options preserve existing project files and settings.
- Git worktree helpers, PDF compression, POSIX port clearing, and macOS storage
  and cache utilities.
- Clear errors for missing task dependencies and unsupported commands.
- GitHub Actions checks and TestPyPI/PyPI releases through Trusted Publishing.
