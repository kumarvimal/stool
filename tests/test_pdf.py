import builtins
import subprocess
from unittest.mock import Mock

import invoke
import pytest

from stool import pdf


def test_lossless_compression_round_trip(tmp_path):
    from pypdf import PdfReader, PdfWriter

    source = tmp_path / "source.pdf"
    output = tmp_path / "compressed.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=300)
    writer.add_metadata({"/Title": "stool test"})
    with source.open("wb") as handle:
        writer.write(handle)
    original = source.read_bytes()
    pdf.compress(invoke.Context(), str(source), str(output), lossless=True)
    reader = PdfReader(output)
    assert len(reader.pages) == 1
    assert reader.metadata.title == "stool test"
    assert source.read_bytes() == original


def test_missing_optional_dependency_is_actionable(tmp_path, monkeypatch, capsys):
    real_import = builtins.__import__

    def without_pypdf(name, *args, **kwargs):
        if name == "pypdf":
            raise ImportError("pypdf is not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_pypdf)
    with pytest.raises(SystemExit):
        pdf._compress_lossless(tmp_path / "input.pdf", tmp_path / "output.pdf")
    assert "stool-tasks[pdf]" in capsys.readouterr().out


def test_ghostscript_command_and_missing_binary(tmp_path, monkeypatch, capsys):
    source = tmp_path / "source.pdf"
    output = tmp_path / "subdir/output.pdf"
    run = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(pdf.shutil, "which", lambda _: "/usr/bin/gs")
    monkeypatch.setattr(pdf.subprocess, "run", run)
    pdf._compress_with_ghostscript(source, output, "screen")
    args = run.call_args.args[0]
    assert "-dPDFSETTINGS=/screen" in args
    assert f"-sOutputFile={output}" in args
    assert args[-1] == str(source)
    monkeypatch.setattr(pdf.shutil, "which", lambda _: None)
    with pytest.raises(SystemExit):
        pdf._compress_with_ghostscript(source, output, "screen")
    assert "Ghostscript" in capsys.readouterr().out


def test_refuses_to_overwrite_source(tmp_path):
    source = tmp_path / "source.pdf"
    source.write_bytes(b"keep")
    with pytest.raises(SystemExit):
        pdf._paths(str(source), str(source))
    assert source.read_bytes() == b"keep"
