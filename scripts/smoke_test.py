"""Exercise the installed package in an unrelated, temporary project."""

import os
import subprocess
import sysconfig
import tempfile
from importlib.metadata import version
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory(prefix="stool-smoke-") as temporary:
        root = Path(temporary)
        home = root / "home"
        home.mkdir()
        project = root / "project"
        project.mkdir()
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)
        environment.update(
            HOME=str(home),
            USERPROFILE=str(home),
            XDG_CONFIG_HOME=str(home / ".config"),
            GIT_CONFIG_GLOBAL=str(home / ".gitconfig"),
            GIT_CONFIG_NOSYSTEM="1",
            PYTHONNOUSERSITE="1",
        )

        def run(binary, *arguments):
            executable = Path(sysconfig.get_path("scripts")) / binary
            if os.name == "nt":
                executable = executable.with_suffix(".exe")
            result = subprocess.run(
                [str(executable), *arguments],
                cwd=project,
                env=environment,
                text=True,
                encoding="utf-8",
                capture_output=True,
                check=False,
            )
            if result.returncode:
                raise RuntimeError(
                    f"{binary} {arguments} failed:\n{result.stdout}\n{result.stderr}"
                )
            return result.stdout

        installed_version = version("stool-tasks")
        for binary in ("stool", "st"):
            assert installed_version in run(binary, "--version")
        assert "_stool/" in run("stool-init", "--help")
        run("stool-init")
        bootstrap = (project / "tasks.py").read_bytes()
        run("stool", "init.project", "--no-gitignore")
        assert (project / "_stool/_settings.py").is_file()
        assert not (project / ".gitignore").exists()
        for task in ("hello", "pdf.compress", "git.worktree", "storage.clear"):
            assert task in run("stool", "-l")
        assert "Hello," in run("st", "hello")
        (project / "project_helper.py").write_text("MESSAGE = 'custom task works'\n")
        (project / "_stool/demo.py").write_text(
            "from invoke import task\n"
            "from project_helper import MESSAGE\n"
            "@task\n"
            "def prepare(ctx): print('dependency task works')\n"
            "@task(default=True, aliases=['run'], pre=[prepare])\n"
            "def check(ctx): print(MESSAGE)\n"
        )
        output = run("st", "demo.run")
        assert "custom task works" in output
        assert "dependency task works" in output
        run("stool-init")
        run("stool", "init.project", "--no-gitignore")
        assert (project / "tasks.py").read_bytes() == bootstrap
        assert (project / "_stool/demo.py").is_file()
        assert "custom task works" in run("stool", "demo")
        assert not (home / ".gitconfig").exists()
    print(
        f"Installed stool-tasks {installed_version} passes the consumer-project smoke test"
    )


if __name__ == "__main__":
    main()
