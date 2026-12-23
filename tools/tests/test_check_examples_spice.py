import shutil
from pathlib import Path

import check_examples_spice
import pytest

FENCE = "```"
NGSPICE = shutil.which("ngspice")
needs_ngspice = pytest.mark.skipif(NGSPICE is None, reason="no está ngspice")

DIVIDER = """divisor
V1 1 0 9
R1 1 2 10k
R2 2 0 4.7k
.control
op
print v(2)  $ => {expected}
.endc
.end"""


def write_chapter(tmp_path: Path, *blocks: str) -> str:
    chapter = tmp_path / "01-test.md"
    body = "\n".join(f"{FENCE}spice\n{block}\n{FENCE}\n" for block in blocks)
    chapter.write_text(f"# T\n\n{body}", encoding="utf-8")
    return str(chapter)


def run_main(tmp_path: Path, capsys: pytest.CaptureFixture[str], *blocks: str) -> tuple[int, str]:
    assert NGSPICE is not None
    code = check_examples_spice.main([NGSPICE, write_chapter(tmp_path, *blocks)])
    return code, capsys.readouterr().out


@pytest.mark.parametrize(
    ("text", "value", "tolerance"),
    [
        ("2,88 V", 2.88, 0.0288),
        ("612 \u00b5A", 612e-6, 6.12e-6),
        ("612 μA ±2 %", 612e-6, 12.24e-6),
        ("10 s ±0,5", 10.0, 0.5),
        ("1.5 kΩ", 1500.0, 15.0),
        ("4 mV ±1", 4e-3, 1e-3),
        ("-3 dB", -3.0, 0.03),
        ("0 V ±0,01", 0.0, 0.01),
        ("1 megOhm", 1e6, 1e4),
        ("0 A ±1e-12", 0.0, 1e-12),
    ],
)
def test_parse_expected(text: str, value: float, tolerance: float) -> None:
    expected = check_examples_spice.parse_expected(text)
    assert expected.value == pytest.approx(value)
    assert expected.tolerance == pytest.approx(tolerance)


def test_parse_expected_rejects_garbage() -> None:
    with pytest.raises(ValueError, match="ilegible"):
        check_examples_spice.parse_expected("unos dos voltios")


def test_instrument_replaces_annotated_prints_only() -> None:
    netlist, expected, problems = check_examples_spice.instrument(
        "t\n.control\n  print v(2)  $ => 1 V\nprint v(3)\nlet x = 2 $ => 2\n.endc"
    )
    assert "  let chk_1 = v(2)\n  echo CHK 1 $&chk_1\nprint v(3)" in netlist
    assert [e.value for e in expected] == [1.0]
    assert problems == ["SIN COMPROBAR línea 5: '$ =>' solo vale tras un print"]


@needs_ngspice
def test_main_accepts_a_correct_value(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run_main(tmp_path, capsys, DIVIDER.format(expected="2,88 V"))
    assert code == 0, out
    assert "1 bloques -> OK" in out


@needs_ngspice
def test_main_reports_a_wrong_value(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run_main(tmp_path, capsys, DIVIDER.format(expected="3 V"))
    assert code == 1
    assert "MISMATCH bloque 0 valor 1 | esperado: 3 V | obtenido: 2.87755" in out


@needs_ngspice
def test_main_fails_on_ngspice_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    broken = "roto\nR1 1 2\nV1 1 0 1\nR2 1 0 1k\n.control\nop\nprint v(9)\n.endc\n.end"
    code, out = run_main(tmp_path, capsys, broken)
    assert code == 1
    assert "ERROR:" in out
    assert "ignored!" in out


@needs_ngspice
def test_main_fails_when_a_value_is_never_printed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = DIVIDER.format(expected="1 V").replace("v(2)", "v(nada)")
    code, out = run_main(tmp_path, capsys, missing)
    assert code == 1
    assert "NO EJECUTADO bloque 0 valor 1" in out


@needs_ngspice
def test_main_writes_aux_files_for_include(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    model = "* archivo: r.lib\n.subckt carga a b\nR1 a b 4.7k\n.ends"
    user = DIVIDER.format(expected="2,88 V").replace(
        "R2 2 0 4.7k", '.include "r.lib"\nX1 2 0 carga'
    )
    code, out = run_main(tmp_path, capsys, model, user)
    assert code == 0, out


@needs_ngspice
def test_main_checks_every_iteration_of_a_loop(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    loop = "bucle\nR1 1 0 1\n.control\nforeach x 1 2\nlet a = $x\nprint a  $ => 2\nend\n.endc\n.end"
    code, out = run_main(tmp_path, capsys, loop)
    assert code == 1
    assert "MISMATCH bloque 0 valor 1 | esperado: 2 | obtenido: 1" in out


@needs_ngspice
def test_main_reports_aux_files_that_cannot_be_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # "a" ya es un fichero cuando el segundo bloque intenta crear "a/b".
    chapter = write_chapter(tmp_path, "* archivo: a\nR1 1 0 1", "* archivo: a/b\nR1 1 0 1")
    code = check_examples_spice.main(["ngspice", chapter])
    assert code == 1
    assert "ERROR bloque 1: [Errno 17]" in capsys.readouterr().out
