"""Check release guards without contacting a package index."""

import io
import runpy
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from unittest.mock import Mock

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


@pytest.fixture
def distributions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    directory = tmp_path / "dist"
    directory.mkdir()
    wheel = directory / "stool_tasks-0.1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for module in ("__init__", "cli", "tasks"):
            archive.writestr(f"stool/{module}.py", "")
        archive.writestr(
            "stool_tasks-0.1.0.dist-info/METADATA",
            "Metadata-Version: 2.4\nName: stool-tasks\nVersion: 0.1.0\nRequires-Python: >=3.11\n",
        )
    with tarfile.open(directory / "stool_tasks-0.1.0.tar.gz", "w:gz") as archive:
        for name in ("src/stool/tasks.py", "pyproject.toml", "LICENSE"):
            member = tarfile.TarInfo(f"stool_tasks-0.1.0/{name}")
            member.size = 0
            archive.addfile(member, io.BytesIO())
    return wheel


def test_release_tag_must_match_metadata(distributions, monkeypatch, capsys):
    main = runpy.run_path(str(SCRIPTS / "check_dist.py"))["main"]
    monkeypatch.setattr(sys, "argv", ["check_dist.py", "--tag", "v9.9.9"])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert "does not match" in capsys.readouterr().err
    monkeypatch.setattr(sys, "argv", ["check_dist.py", "--tag", "v0.1.0"])
    main()


@pytest.mark.parametrize("same_wheel", [False, True])
def test_testpypi_download_must_match_validated_wheel(
    distributions, monkeypatch, same_wheel
):
    main = runpy.run_path(str(SCRIPTS / "verify_testpypi.py"))["main"]

    def run(arguments, **kwargs):
        if "download" in arguments:
            assert "stool-tasks==0.1.0" in arguments
            directory = Path(arguments[arguments.index("--dest") + 1])
            content = distributions.read_bytes() if same_wheel else b"other release"
            (directory / distributions.name).write_bytes(content)
        return subprocess.CompletedProcess(arguments, 0)

    runner = Mock(side_effect=run)
    monkeypatch.setattr(subprocess, "run", runner)
    if same_wheel:
        main()
        assert "--force-reinstall" in runner.call_args.args[0]
    else:
        with pytest.raises(RuntimeError, match="differs from this build"):
            main()
        assert runner.call_count == 2


def test_testpypi_failure_blocks_release(distributions, monkeypatch):
    main = runpy.run_path(str(SCRIPTS / "verify_testpypi.py"))["main"]
    runner = Mock(return_value=subprocess.CompletedProcess([], 1))
    monkeypatch.setattr(subprocess, "run", runner)
    monkeypatch.setattr(main.__globals__["time"], "sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="Could not download"):
        main()
    assert runner.call_count == 7  # Dependency install and six download attempts.
