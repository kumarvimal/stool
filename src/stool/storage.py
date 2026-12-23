"""Report macOS storage usage and clear selected rebuildable caches."""

import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import invoke


@dataclass(frozen=True)
class Target:
    name: str
    relative_path: str
    clearable: bool = False
    directory: bool = True


TARGETS = (
    Target("pre-commit", ".cache/pre-commit", clearable=True),
    Target("uv", ".cache/uv", clearable=True),
    Target("node", ".nvm/.cache", clearable=True),
    Target("pycharm-dump", "java_error_in_pycharm.hprof", True, False),
    Target("huggingface", ".cache/huggingface"),
    Target("npm", ".npm"),
    Target("app-caches", "Library/Caches"),
    Target("docker", "Library/Containers/com.docker.docker"),
    Target("colima", ".colima"),
    Target("claude-vm", "Library/Application Support/Claude/vm_bundles"),
    Target("podman", ".local/share/containers/podman"),
    Target("insomnia-responses", "Library/Application Support/Insomnia/responses"),
    Target("codex-worktrees", ".codex/worktrees"),
    Target("projects", "Dev"),
)


def _home() -> Path:
    if sys.platform != "darwin":
        raise invoke.Exit("Storage tasks are supported only on macOS.", code=1)
    return Path.home().resolve()


def _checked_path(home: Path, target: Target) -> Path | None:
    path = home / target.relative_path
    if path.resolve() != path:
        raise ValueError(f"Refusing a symlinked path: {path}")
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if target.directory and not stat.S_ISDIR(mode):
        raise ValueError(f"Expected a directory: {path}")
    if not target.directory and not stat.S_ISREG(mode):
        raise ValueError(f"Expected a regular file: {path}")
    return path


def _usage(home: Path, target: Target) -> tuple[int | None, str | None]:
    try:
        path = _checked_path(home, target)
        if path is None:
            return 0, None
        result = subprocess.run(
            ["du", "-skx", str(path)],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        fields = result.stdout.split(maxsplit=1)
        size = int(fields[0]) * 1024 if fields else None
        error = None
        if result.returncode:
            error = result.stderr.strip().splitlines()
            error = error[0] if error else "du could not inspect this target"
        return size, error
    except (OSError, ValueError, RuntimeError) as exc:
        return None, str(exc)


def _gib(size: int) -> str:
    return f"{size / 1024**3:.2f} GiB"


@invoke.task(default=True)
def report(ctx: invoke.Context) -> None:
    """Report storage usage, cleanup candidates, and larger folders to review."""
    home = _home()
    disk = shutil.disk_usage(home)
    print(f"Disk: {_gib(disk.free)} available / {_gib(disk.total)} total")
    print("Scanning known storage locations; large caches can take a while.")
    rows = [(target, *_usage(home, target)) for target in TARGETS]
    rows.sort(key=lambda row: row[1] if row[1] is not None else -1, reverse=True)
    print(f"{'Size':>14}  {'Target':<20}  {'Action':<10}  Path")
    total = 0
    for target, size, error in rows:
        label = "unavailable" if size is None else _gib(size)
        if error and size is not None:
            label += "*"
        action = "clearable" if target.clearable else "review"
        print(f"{label:>14}  {target.name:<20}  {action:<10}  ~/{target.relative_path}")
        if error:
            print(f"  {target.name}: {error}")
        if target.clearable and size is not None:
            total += size
    print(f"Measured cleanup candidates: {_gib(total)} (actual recovery may differ).")
    print("* Partial size; protected folders may not be fully counted.")
    print("Preview: st storage.clear --dry-run")
    print("Clear the four cleanup targets: st storage.clear")


def _selected_targets(names: str) -> list[Target]:
    available = {target.name: target for target in TARGETS if target.clearable}
    if not names:
        return list(available.values())
    selected = list(dict.fromkeys(name.strip() for name in names.split(",")))
    invalid = [name for name in selected if name not in available]
    if invalid:
        raise invoke.Exit(
            f"Unknown cleanup target(s): {', '.join(invalid)}. "
            f"Choose from: {', '.join(available)}.",
            code=1,
        )
    return [available[name] for name in selected]


def _uv_busy(path: Path) -> bool:
    # fcntl is unavailable on Windows; the command itself is macOS-only.
    import fcntl

    lock_path = path / ".lock"
    if lock_path.is_symlink():
        raise ValueError(f"Refusing a symlinked lock: {lock_path}")
    try:
        with lock_path.open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            fcntl.flock(lock, fcntl.LOCK_UN)
    except FileNotFoundError:
        pass
    return False


def _clear_uv(path: Path, force: bool) -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv is required to clear its cache")
    if not force and _uv_busy(path):
        raise RuntimeError(
            "uv cache is in use; retry after the jobs finish, or use "
            "--force-uv after checking their cache use"
        )
    command = [uv, "cache", "clean", "--cache-dir", str(path), "--no-config"]
    if force:
        command.append("--force")
    result = subprocess.run(command, check=False)
    if result.returncode:
        raise RuntimeError(f"uv cache clean exited with status {result.returncode}")


@invoke.task(
    help={
        "target": "Comma-separated targets: pre-commit, uv, node, pycharm-dump.",
        "dry_run": "Preview the selected cleanup targets without deleting files.",
        "force_uv": "Allow uv to clear an in-use cache after checking active jobs.",
    }
)
def clear(
    ctx: invoke.Context,
    target: str = "",
    dry_run: bool = False,
    force_uv: bool = False,
) -> None:
    """Clear the four cleanup targets, or select targets with --target."""
    home = _home()
    targets = _selected_targets(target)
    before = shutil.disk_usage(home).free
    count = 0
    failed = False
    for item in targets:
        try:
            path = _checked_path(home, item)
            if path is None:
                print(f"Already absent: {item.name}")
                continue
            if dry_run:
                size, error = _usage(home, item)
                label = _gib(size) if size is not None else "size unavailable"
                print(f"Would clear {item.name}: {path} ({label})")
                if error:
                    print(f"  {error}")
                continue
            print(f"Clearing {item.name}: {path}", flush=True)
            if item.name == "uv":
                _clear_uv(path, force_uv)
            elif item.directory:
                shutil.rmtree(path)
            else:
                path.unlink()
            print(f"Cleared {item.name}", flush=True)
            count += 1
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Skipped {item.name}: {exc}", file=sys.stderr)
            failed = True
    if dry_run:
        print("Preview complete; no files deleted.")
    else:
        after = shutil.disk_usage(home).free
        print(
            f"Cleared {count} target(s); available space: "
            f"{_gib(before)} -> {_gib(after)} "
            f"(change {(after - before) / 1024**3:+.2f} GiB)."
        )
    if failed:
        raise invoke.Exit("Some cleanup targets could not be cleared.", code=1)
