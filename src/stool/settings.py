"""
Settings management
~~~~~~~~~~~~~~~~~~~

Configuration and settings for stool.
"""

import importlib
from typing import Any

import invoke

from . import _shell


class Settings(dict):
    """Settings dictionary with attribute access."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.__dict__ = self


def create_env(**kwargs: Any) -> Settings:
    """
    Create base environment settings.

    :param kwargs: Additional settings to merge
    :return: Settings object
    """
    defaults = dict(
        user=_shell.find_user(),
        disabled_tasks=[],
        default_port=8000,
        worktree_symlink=[],
        worktree_copy=[],
    )
    defaults.update(kwargs)
    result = Settings(**defaults)
    return result


def load() -> Settings:
    """
    Load final settings from third-party project.

    This attempts to import settings from the local '_stool' module
    in the third-party project.

    :return: Settings object
    """
    if _shell.root is not None and not (_shell.root / "_stool/_settings.py").is_file():
        return create_env()
    try:
        module = importlib.import_module("_stool._settings")
    except ModuleNotFoundError as exc:
        if exc.name in {"_stool", "_stool._settings"}:
            return create_env()
        raise invoke.Exit(f"Unable to import _stool._settings: {exc}", code=1) from exc
    except ImportError as exc:
        raise invoke.Exit(f"Unable to import _stool._settings: {exc}", code=1) from exc
    env = getattr(module, "env", None)
    if not isinstance(env, Settings):
        raise invoke.Exit("_stool._settings must define env = create_env(...).", code=1)
    return env
