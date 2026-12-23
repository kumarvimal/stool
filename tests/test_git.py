from unittest.mock import Mock

import pytest

from stool import _git


def test_missing_git_is_actionable_without_starting_a_command(monkeypatch):
    monkeypatch.setattr(_git.shutil, "which", lambda _: None)
    runner = Mock()
    monkeypatch.setattr(_git.subprocess, "run", runner)
    with pytest.raises(RuntimeError, match="install Git"):
        _git._latest_branches(1)
    runner.assert_not_called()
