from unittest.mock import Mock

import invoke
import pytest

from stool import _shell, cli
from stool import init as initialization


def test_noninteractive_initialization_preserves_project_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(_shell, "root", tmp_path)
    prompt = Mock(side_effect=AssertionError("Unexpected prompt"))
    monkeypatch.setattr(initialization, "confirm", prompt)
    cli.init_project()
    initialization.project(invoke.Context(), no_gitignore=True)
    files = [
        tmp_path / "tasks.py",
        tmp_path / "_stool/__init__.py",
        tmp_path / "_stool/_settings.py",
    ]
    for path in files:
        path.write_text(path.read_text() + "\n# Keep my customization\n")
    expected = {path: path.read_text() for path in files}
    cli.init_project()
    initialization.project(invoke.Context(), no_gitignore=True)
    assert {path: path.read_text() for path in files} == expected
    assert not (tmp_path / ".gitignore").exists()
    prompt.assert_not_called()


def test_local_gitignore_is_explicit_and_idempotent(tmp_path, monkeypatch):
    monkeypatch.setattr(_shell, "root", tmp_path)
    ignore = tmp_path / ".gitignore"
    ignore.write_text("my-tasks.py\n")
    initialization.project(invoke.Context(), add_to_gitignore=True)
    initialization.project(invoke.Context(), add_to_gitignore=True)
    assert ignore.read_text().splitlines().count("tasks.py") == 1
    assert ignore.read_text().startswith("my-tasks.py\n")
    assert ignore.read_text().splitlines().count("_stool/") == 1


@pytest.mark.parametrize(
    "flags",
    [
        {"add_to_gitignore": True, "global_gitignore": True},
        {"add_to_gitignore": True, "no_gitignore": True},
        {"global_gitignore": True, "no_gitignore": True},
    ],
)
def test_conflicting_flags_fail_before_writing(tmp_path, monkeypatch, flags):
    monkeypatch.setattr(_shell, "root", tmp_path)
    with pytest.raises(invoke.Exit, match="only one"):
        initialization.project(invoke.Context(), **flags)
    assert not list(tmp_path.iterdir())
