"""Install the exact TestPyPI wheel after resolving dependencies from PyPI."""

import email
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path


def main():
    wheels = list(Path("dist").glob("*.whl"))
    if len(wheels) != 1:
        raise RuntimeError("Expected exactly one validated wheel in dist/")
    with zipfile.ZipFile(wheels[0]) as wheel:
        path = next(
            name for name in wheel.namelist() if name.endswith(".dist-info/METADATA")
        )
        metadata = email.message_from_bytes(wheel.read(path))
    name = metadata["Name"]
    version = metadata["Version"]
    # The local wheel resolves dependencies from normal PyPI, not TestPyPI.
    subprocess.run([sys.executable, "-m", "pip", "install", str(wheels[0])], check=True)
    with tempfile.TemporaryDirectory(prefix=f"{name}-testpypi-") as temporary:
        for attempt in range(6):
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "download",
                    "--no-deps",
                    "--only-binary=:all:",
                    "--no-cache-dir",
                    "--dest",
                    temporary,
                    "--index-url=https://test.pypi.org/simple/",
                    f"{name}=={version}",
                ],
                check=False,
            )
            if result.returncode == 0:
                break
            if attempt < 5:
                time.sleep(10)  # Allow time for the index to expose the new release.
        else:
            raise RuntimeError(f"Could not download {name} {version} from TestPyPI")
        downloaded = list(Path(temporary).glob("*.whl"))
        if len(downloaded) != 1 or downloaded[0].read_bytes() != wheels[0].read_bytes():
            raise RuntimeError(
                "TestPyPI wheel differs from this build; use a new version"
            )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--no-deps",
                "--force-reinstall",
                str(downloaded[0]),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
