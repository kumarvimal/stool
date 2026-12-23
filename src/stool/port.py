"""Tasks for local development ports."""

import os
import shutil

import invoke


@invoke.task(aliases=["clear"])
def clear_used_port(ctx: invoke.Context, port: int | None = None) -> None:
    """Stop processes listening on PORT, or the project's default_port."""
    port = int(port if port is not None else ctx.config.get("default_port", 8000))
    if not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535")
    if os.name == "nt":
        raise invoke.Exit("Port commands require a POSIX shell and lsof.", code=1)
    if shutil.which("lsof") is None:
        raise invoke.Exit(
            "Missing dependency: install lsof to use port commands.", code=1
        )
    ctx.run(
        f"pids=$(lsof -ti tcp:{port} -sTCP:LISTEN); "
        f'if [ -n "$pids" ]; then kill $pids; '
        f'else echo "No process listening on port {port}"; fi',
        pty=True,
        echo=True,
    )
