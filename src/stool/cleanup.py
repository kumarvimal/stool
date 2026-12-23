"""Clean rebuildable macOS caches and logs."""

import errno
import shutil
import sys
from pathlib import Path

import invoke


def _cache_roots(home: Path) -> list[Path]:
    caches = home / "Library/Caches"
    roots = [
        caches / "Google/Chrome",
        caches / "pip",
        caches / "Homebrew/downloads",
        caches / "go-build",
        caches / "pnpm",
        caches / "node-gyp",
    ]
    jetbrains = caches / "JetBrains"
    if jetbrains.is_dir() and not jetbrains.is_symlink():
        roots.extend(
            path
            for path in jetbrains.iterdir()
            if path.name.startswith(("PyCharm", "WebStorm"))
        )
    return roots


def _clear_root(root: Path, dry_run: bool) -> int:
    if not root.is_dir() or root.is_symlink():
        return 0

    count = 0
    for entry in root.iterdir():
        if entry.name == "LocalHistory":
            continue
        print(f"{'Would remove' if dry_run else 'Removing'} {entry}")
        if not dry_run:
            try:
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
            except OSError as exc:
                if exc.errno not in (errno.ENOTEMPTY, errno.ENOENT):
                    raise
                print(f"Skipped busy entry {entry}: {exc}")
                continue
        count += 1
    return count


@invoke.task(default=True)
def clear(ctx: invoke.Context, dry_run: bool = False, system: bool = False) -> None:
    """Clear user logs and rebuildable caches; optionally erase system logs."""
    if sys.platform != "darwin":
        raise RuntimeError("cleanup is supported only on macOS")

    home = Path.home()
    free_before = shutil.disk_usage(home).free
    roots = [home / "Library/Logs", *_cache_roots(home)]
    count = sum(_clear_root(root, dry_run) for root in roots)

    if system:
        commands = (
            "sudo /usr/bin/log erase --all",
            "sudo /usr/bin/log erase --uuidtext",
        )
        for command in commands:
            if dry_run:
                print(f"Would run {command}")
            else:
                ctx.run(command, pty=True, echo=True)

    if dry_run:
        print(f"Would remove {count} user cache/log entries")
    else:
        free_after = shutil.disk_usage(home).free
        print(
            f"Removed {count} user cache/log entries; "
            f"available space: {free_before / 1024**3:.1f} → "
            f"{free_after / 1024**3:.1f} GiB"
        )
