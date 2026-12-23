import shutil
import subprocess
from unittest.mock import Mock

import invoke
import pytest

from stool import storage

fcntl = pytest.importorskip("fcntl", reason="Cache locking requires POSIX")


@pytest.fixture
def home(tmp_path, monkeypatch):
    home = (tmp_path / "home").resolve()
    home.mkdir()
    monkeypatch.setattr(storage, "_home", lambda: home)
    return home


def make_target(home, name):
    target = next(item for item in storage.TARGETS if item.name == name)
    path = home / target.relative_path
    if target.directory:
        path.mkdir(parents=True, exist_ok=True)
        (path / "data").write_text("cached data")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("crash dump")
    return path


def test_default_clear_removes_only_the_four_targets(home, monkeypatch):
    paths = [
        make_target(home, name) for name in ("pre-commit", "uv", "node", "pycharm-dump")
    ]
    preserved = [
        make_target(home, name)
        for name in (
            "huggingface",
            "docker",
            "colima",
            "insomnia-responses",
            "codex-worktrees",
        )
    ]
    installed_node = home / ".nvm/versions/node/v24/bin/node"
    installed_node.parent.mkdir(parents=True)
    installed_node.write_text("installed runtime")
    clear_uv = Mock(side_effect=lambda path, force: shutil.rmtree(path))
    monkeypatch.setattr(storage, "_clear_uv", clear_uv)

    storage.clear(invoke.Context())

    assert all(not path.exists() for path in paths)
    assert all((path / "data").read_text() == "cached data" for path in preserved)
    assert installed_node.read_text() == "installed runtime"
    clear_uv.assert_called_once_with(home / ".cache/uv", False)


def test_dry_run_never_deletes_or_runs_uv(home, monkeypatch, capsys):
    paths = [
        make_target(home, name) for name in ("pre-commit", "uv", "node", "pycharm-dump")
    ]
    clear_uv = Mock()
    remove = Mock()
    monkeypatch.setattr(storage, "_clear_uv", clear_uv)
    monkeypatch.setattr(storage.shutil, "rmtree", remove)

    storage.clear(invoke.Context(), dry_run=True, force_uv=True)

    assert all(path.exists() for path in paths)
    clear_uv.assert_not_called()
    remove.assert_not_called()
    assert "no files deleted" in capsys.readouterr().out


def test_target_selection_leaves_other_candidates_alone(home):
    node = make_target(home, "node")
    dump = make_target(home, "pycharm-dump")
    pre_commit = make_target(home, "pre-commit")

    storage.clear(invoke.Context(), target="node, pycharm-dump,node")

    assert not node.exists()
    assert not dump.exists()
    assert (pre_commit / "data").exists()


@pytest.mark.parametrize("name", ["docker", "../other", "node,unknown"])
def test_unknown_or_review_only_target_fails_before_deletion(home, name):
    node = make_target(home, "node")
    with pytest.raises(invoke.Exit, match="Unknown cleanup target"):
        storage.clear(invoke.Context(), target=name)
    assert (node / "data").exists()


@pytest.mark.parametrize("parent_link", [True, False])
def test_clear_refuses_symlinked_roots_and_parents(home, tmp_path, parent_link):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "data").write_text("keep")
    if parent_link:
        (home / ".cache").symlink_to(outside, target_is_directory=True)
        (outside / "pre-commit").mkdir()
        (outside / "pre-commit/data").write_text("keep")
    else:
        (home / ".cache").mkdir()
        (home / ".cache/pre-commit").symlink_to(outside, target_is_directory=True)

    with pytest.raises(invoke.Exit, match="could not be cleared"):
        storage.clear(invoke.Context(), target="pre-commit")

    assert (outside / "data").read_text() == "keep"
    if parent_link:
        assert (outside / "pre-commit/data").read_text() == "keep"


def test_nested_symlinks_are_removed_without_deleting_their_targets(home, tmp_path):
    cache = make_target(home, "pre-commit")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "data").write_text("keep")
    (cache / "linked-directory").symlink_to(outside, target_is_directory=True)

    storage.clear(invoke.Context(), target="pre-commit")

    assert not cache.exists()
    assert (outside / "data").read_text() == "keep"


@pytest.mark.parametrize("name", ["node", "pycharm-dump"])
def test_unexpected_file_types_are_not_removed(home, name):
    item = next(item for item in storage.TARGETS if item.name == name)
    path = home / item.relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    if item.directory:
        path.write_text("keep")
    else:
        path.mkdir()
        (path / "keep").write_text("keep")

    with pytest.raises(invoke.Exit, match="could not be cleared"):
        storage.clear(invoke.Context(), target=name)
    assert path.exists()


def test_failure_does_not_prevent_other_targets_being_cleared(home, monkeypatch):
    busy = make_target(home, "pre-commit")
    node = make_target(home, "node")
    dump = make_target(home, "pycharm-dump")
    remove = shutil.rmtree

    def fail_busy(path):
        if path == busy:
            raise PermissionError("cache is protected")
        remove(path)

    monkeypatch.setattr(storage.shutil, "rmtree", fail_busy)
    with pytest.raises(invoke.Exit, match="could not be cleared"):
        storage.clear(invoke.Context())
    assert busy.exists()
    assert not node.exists()
    assert not dump.exists()


def test_uv_busy_lock_is_detected_and_no_command_is_started(home, monkeypatch):
    path = make_target(home, "uv")
    lock = path / ".lock"
    lock.touch()
    run = Mock()
    monkeypatch.setattr(storage.shutil, "which", lambda command: "/bin/uv")
    monkeypatch.setattr(storage.subprocess, "run", run)

    with lock.open("rb") as held:
        fcntl.flock(held, fcntl.LOCK_SH)
        with pytest.raises(RuntimeError, match="cache is in use"):
            storage._clear_uv(path, force=False)
        fcntl.flock(held, fcntl.LOCK_UN)

    assert not storage._uv_busy(path)
    run.assert_not_called()
    assert (path / "data").exists()


@pytest.mark.parametrize("force", [True, False])
def test_uv_cleanup_uses_native_command_with_explicit_force(home, monkeypatch, force):
    path = make_target(home, "uv")
    monkeypatch.setattr(storage.shutil, "which", lambda command: "/bin/uv")
    run = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(storage.subprocess, "run", run)

    storage._clear_uv(path, force=force)

    expected = ["/bin/uv", "cache", "clean", "--cache-dir", str(path), "--no-config"]
    if force:
        expected.append("--force")
    run.assert_called_once_with(expected, check=False)


def test_uv_failure_is_reported(home, monkeypatch):
    path = make_target(home, "uv")
    monkeypatch.setattr(storage.shutil, "which", lambda command: "/bin/uv")
    monkeypatch.setattr(
        storage.subprocess, "run", Mock(return_value=subprocess.CompletedProcess([], 2))
    )
    with pytest.raises(RuntimeError, match="status 2"):
        storage._clear_uv(path, force=False)
    assert path.exists()


def test_missing_uv_does_not_fall_back_to_unsafe_deletion(home, monkeypatch):
    path = make_target(home, "uv")
    monkeypatch.setattr(storage.shutil, "which", lambda command: None)
    with pytest.raises(invoke.Exit, match="could not be cleared"):
        storage.clear(invoke.Context(), target="uv")
    assert (path / "data").exists()


def test_usage_retains_partial_sizes_and_reports_permission_errors(home, monkeypatch):
    make_target(home, "docker")
    result = subprocess.CompletedProcess(
        [], 1, stdout="2048\t/path with spaces\n", stderr="du: access denied\n"
    )
    monkeypatch.setattr(storage.subprocess, "run", Mock(return_value=result))
    target = next(item for item in storage.TARGETS if item.name == "docker")

    size, error = storage._usage(home, target)

    assert size == 2048 * 1024
    assert error == "du: access denied"


def test_report_is_read_only_sorts_sizes_and_distinguishes_review(
    home, monkeypatch, capsys
):
    cache = make_target(home, "pre-commit")
    docker = make_target(home, "docker")
    monkeypatch.setattr(
        storage,
        "_usage",
        lambda home, target: (
            {"docker": 10 * 1024**3, "pre-commit": 2 * 1024**3}.get(target.name, 0),
            None,
        ),
    )

    storage.report(invoke.Context())

    output = capsys.readouterr().out
    assert output.index("docker") < output.index("pre-commit")
    assert "10.00 GiB" in output
    assert "Measured cleanup candidates: 2.00 GiB" in output
    assert "review" in output
    assert "clearable" in output
    assert (cache / "data").exists()
    assert (docker / "data").exists()


def test_unsupported_platform_exits_before_accessing_home(monkeypatch):
    monkeypatch.setattr(storage.sys, "platform", "linux")
    with pytest.raises(invoke.Exit, match="only on macOS"):
        storage._home()
