import errno
import os
from pathlib import Path
from unittest.mock import Mock

import invoke
import pytest

from stool import cleanup


@pytest.mark.skipif(os.name == "nt", reason="Requires POSIX symlinks")
def test_clear_preserves_local_history_and_symlink_target(tmp_path: Path) -> None:
    home = tmp_path / "home"
    cache = home / "Library/Caches/JetBrains/PyCharm2025.3"
    history = cache / "LocalHistory"
    history.mkdir(parents=True)
    (history / "change").write_text("keep")
    (cache / "index").mkdir()
    (cache / "index/data").write_text("remove")
    logs = home / "Library/Logs/JetBrains"
    logs.mkdir(parents=True)
    (logs / "ide.log").write_text("remove")
    outside = tmp_path / "outside"
    outside.write_text("keep")
    (cache / "link").symlink_to(outside)

    count = sum(
        cleanup._clear_root(root, dry_run=False)
        for root in [home / "Library/Logs", *cleanup._cache_roots(home)]
    )

    assert count == 3
    assert (history / "change").read_text() == "keep"
    assert not (cache / "index").exists()
    assert not (logs / "ide.log").exists()
    assert outside.read_text() == "keep"


def test_dry_run_keeps_files_and_does_not_run_sudo(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / "home"
    cache = home / "Library/Caches/pip"
    cache.mkdir(parents=True)
    (cache / "download").write_text("keep")
    monkeypatch.setattr(cleanup.Path, "home", lambda: home)
    monkeypatch.setattr(cleanup.sys, "platform", "darwin")
    run = Mock()
    ctx = invoke.Context()
    monkeypatch.setattr(ctx, "run", run)

    cleanup.clear(ctx, dry_run=True, system=True)

    assert (cache / "download").read_text() == "keep"
    run.assert_not_called()


def test_system_cleanup_uses_builtin_log_command(tmp_path: Path, monkeypatch) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(cleanup.Path, "home", lambda: home)
    monkeypatch.setattr(cleanup.sys, "platform", "darwin")
    run = Mock()
    ctx = invoke.Context()
    monkeypatch.setattr(ctx, "run", run)

    cleanup.clear(ctx, system=True)

    assert [call.args[0] for call in run.call_args_list] == [
        "sudo /usr/bin/log erase --all",
        "sudo /usr/bin/log erase --uuidtext",
    ]


def test_busy_cache_does_not_stop_other_cleanup(tmp_path: Path, monkeypatch) -> None:
    cache = tmp_path / "cache"
    (cache / "busy").mkdir(parents=True)
    (cache / "other").write_text("remove")
    remove = cleanup.shutil.rmtree

    def remove_busy(path: Path) -> None:
        if path.name == "busy":
            raise OSError(errno.ENOTEMPTY, "Directory not empty")
        remove(path)

    monkeypatch.setattr(cleanup.shutil, "rmtree", remove_busy)

    assert cleanup._clear_root(cache, dry_run=False) == 1
    assert (cache / "busy").exists()
    assert not (cache / "other").exists()
