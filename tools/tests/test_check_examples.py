import sys
from pathlib import Path

import check_examples
import pytest


def test_instrument_line_wraps_checked_prints_only() -> None:
    line = check_examples.instrument_line(3, "    print(len(x))  # => 4", 7)
    assert line == "    _chk_(3, 7, '4', lambda: print(len(x)))"
    assert check_examples.instrument_line(0, "print(x)") == "print(x)"


def test_resolve_interpreter_keeps_symlink_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    link = tmp_path / "venv-python"
    link.symlink_to(sys.executable)
    monkeypatch.chdir(tmp_path)
    assert check_examples.resolve_interpreter("./venv-python") == str(link)
    assert check_examples.resolve_interpreter("no-existe-este-interprete") is None


def write_chapter(tmp_path: Path, code: str) -> str:
    chapter = tmp_path / "01-test.md"
    chapter.write_text(f"# T\n\n```python\n{code}\n```\n", encoding="utf-8")
    return str(chapter)


def test_main_passes_when_outputs_match(tmp_path: Path) -> None:
    chapter = write_chapter(tmp_path, "print(1 + 1)  # => 2")
    assert check_examples.main([sys.executable, chapter]) == 0


def test_main_fails_on_mismatch_and_missing_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert check_examples.main([sys.executable, write_chapter(tmp_path, "print(2)  # => 3")]) == 1
    assert "esperado: '3' | obtenido: '2'" in capsys.readouterr().out
    assert check_examples.main([sys.executable, str(tmp_path / "missing.md")]) == 1


def test_main_checks_prints_inside_classes(tmp_path: Path) -> None:
    code = "class A:\n    print(1)  # => 1"
    assert check_examples.main([sys.executable, write_chapter(tmp_path, code)]) == 0


def test_main_rejects_bad_arguments() -> None:
    assert check_examples.main([]) == 2
    assert check_examples.main(["no-existe-este-interprete", "x.md"]) == 2


def test_main_fails_on_expectations_it_cannot_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = "print(\n    1 + 1,\n)  # => 2"
    assert check_examples.main([sys.executable, write_chapter(tmp_path, code)]) == 1
    assert "SIN COMPROBAR bloque 0: )  # => 2" in capsys.readouterr().out


def test_main_fails_when_a_checked_print_never_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = "def nunca():\n    print(1)  # => 1\nif False:\n    print(2)  # => 2\nprint(3)  # => 3"
    assert check_examples.main([sys.executable, write_chapter(tmp_path, code)]) == 1
    out = capsys.readouterr().out
    assert "NO EJECUTADO bloque 0 | print(1)  # => 1" in out
    assert "NO EJECUTADO bloque 0 | print(2)  # => 2" in out
    assert "print(3)" not in out
