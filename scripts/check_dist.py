"""Validate built release contents and, optionally, the matching Git tag."""

import argparse
import email
import tarfile
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Release tag, exactly v<package-version>")
    args = parser.parse_args()
    wheels = list(Path("dist").glob("*.whl"))
    sources = list(Path("dist").glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        parser.error("dist/ must contain exactly one wheel and one source distribution")
    with zipfile.ZipFile(wheels[0]) as wheel:
        names = wheel.namelist()
        required = {"stool/__init__.py", "stool/cli.py", "stool/tasks.py"}
        if not required.issubset(names):
            parser.error("Wheel is missing required stool modules")
        metadata_path = next(
            name for name in names if name.endswith(".dist-info/METADATA")
        )
        metadata = email.message_from_bytes(wheel.read(metadata_path))
        if metadata["Name"] != "stool-tasks" or metadata["Requires-Python"] != ">=3.11":
            parser.error("Unexpected package name or Python requirement")
        version = metadata["Version"]
        if args.tag and args.tag != f"v{version}":
            parser.error(f"Tag {args.tag!r} does not match package version {version!r}")
        if not wheels[0].name.endswith("-py3-none-any.whl"):
            parser.error("Expected a universal pure-Python wheel")
    with tarfile.open(sources[0]) as source:
        relative = {name.split("/", 1)[-1] for name in source.getnames()}
        if not {"src/stool/tasks.py", "pyproject.toml", "LICENSE"}.issubset(relative):
            parser.error("Source distribution is missing required files")
        forbidden = {".agent-work", ".venv", "__pycache__", ".git"}
        if any(forbidden.intersection(Path(name).parts) for name in relative):
            parser.error("Source distribution contains local/generated files")
    print(f"Validated stool-tasks {version}: {wheels[0].name} and {sources[0].name}")


if __name__ == "__main__":
    main()
