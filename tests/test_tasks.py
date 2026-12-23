import importlib
import sys

import invoke
import pytest

from stool import _shell, tasks


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(_shell, "root", None)
    monkeypatch.setattr(
        tasks, "_SPACES", {key: invoke.Collection() for key in tasks._SPACES}
    )
    package = tmp_path / "_stool"
    package.mkdir()
    (package / "__init__.py").touch()
    yield tmp_path
    for name in list(sys.modules):
        if name == "_stool" or name.startswith("_stool."):
            del sys.modules[name]
    importlib.invalidate_caches()


def test_custom_default_alias_settings_and_disabled_tasks(project):
    (project / "_stool/_settings.py").write_text(
        "from stool.settings import create_env\n"
        "env = create_env(user='tester', default_port=9000, "
        "disabled_tasks=['pdf.*', 'port.clear-used-port'])\n"
    )
    (project / "_stool/hello.py").write_text(
        "from invoke import task\n"
        "@task(default=True, aliases=['greet'])\n"
        "def welcome(ctx):\n"
        "    return ctx.user\n"
    )

    for _ in range(2):
        collection = tasks.init(str(project / "tasks.py"))
        assert collection["hello"].name == "welcome"
        assert collection["hello.greet"] is collection["hello.welcome"]
        assert tasks.exists("hello.user")
        assert not tasks.exists("pdf.compress")
        assert not tasks.exists("port.clear-used-port")
        assert tasks.context().config.default_port == 9000
        assert collection["hello"](tasks.context()) == "tester"


def test_override_replaces_builtin_task(project, capsys):
    (project / "_stool/hello.py").write_text(
        "from invoke import task\n"
        "@task(default=True)\n"
        "def user(ctx):\n"
        "    print('local hello')\n"
    )
    collection = tasks.init(str(project / "tasks.py"))
    collection["hello"](tasks.context())
    assert capsys.readouterr().out == "local hello\n"


def test_switching_projects_does_not_leak_settings_or_mutate_builtins(project):
    (project / "_stool/hello.py").write_text(
        "from invoke import task\n" "@task(default=True)\n" "def custom(ctx): pass\n"
    )
    (project / "_stool/_settings.py").write_text(
        "from stool.settings import create_env\nenv = create_env(default_port=9000)\n"
    )
    tasks.init(str(project / "tasks.py"))
    other = project / "other"
    other.mkdir()
    collection = tasks.init(str(other / "tasks.py"))
    assert collection["hello"].name == "user"
    assert not tasks.exists("hello.custom")
    assert tasks.context().config.default_port == 8000


@pytest.mark.parametrize("filename", ["broken.py", "_settings.py"])
def test_missing_custom_dependency_is_reported(project, filename):
    (project / "_stool" / filename).write_text("import missing_stool_test_dependency\n")
    with pytest.raises(invoke.Exit, match="missing_stool_test_dependency"):
        tasks.init(str(project / "tasks.py"))


def test_invalid_settings_are_reported(project):
    (project / "_stool/_settings.py").write_text("env = {}\n")
    with pytest.raises(invoke.Exit, match="create_env"):
        tasks.init(str(project / "tasks.py"))
