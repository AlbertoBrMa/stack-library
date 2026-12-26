import shutil
from pathlib import Path

import check_designs_kicad
import pytest
from kicad import checks

ROOT = Path(__file__).resolve().parents[2]
NEEDS_KICAD = pytest.mark.skipif(
    shutil.which("kicad-cli") is None or check_designs_kicad.find_python(None) is None,
    reason="no está kicad-cli o ningún Python con pcbnew",
)

DESIGN = '''
from pathlib import Path

from kicad.board import Board
from kicad.schematic import Schematic

G = 1.27
ERC_ADMITTED = {{"pin_to_pin": "prueba"}}


def build(out: Path) -> None:
    sch = Schematic("{name}")
    j1 = sch.symbol("Connector_Generic:Conn_01x02", "J1", "J", (20 * G, 20 * G),
                    footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
    r1 = sch.symbol("Device:R", "R1", "1k", (10 * G, 21 * G),
                    footprint="Resistor_SMD:R_0805_2012Metric")
    for net, pin in (("A", "1"), ("B", "2")):
        sch.label(net, j1.pin(pin))
        sch.label(net, r1.pin(pin))
    sch.write(out)
    pcb = Board(out, "{name}")
    pcb.outline_rect(100, 100, 20, 15)
    pcb.place("J1", (115, 106))
    pcb.place("R1", (106, 107), rotation=270)
    pcb.connect(("R1", "1"), ("J1", "1"))
    {extra}
    pcb.save()
'''
SECOND_TRACK = 'pcb.connect(("R1", "2"), ("J1", "2"))'


def write_design(root: Path, name: str, extra: str) -> Path:
    design = root / "designs" / name
    design.mkdir(parents=True)
    (design / "build.py").write_text(DESIGN.format(name=name, extra=extra), encoding="utf-8")
    return design


def test_find_designs_accepts_books_and_design_folders(tmp_path: Path) -> None:
    first = write_design(tmp_path, "b-uno", "")
    second = write_design(tmp_path, "a-dos", "")
    assert check_designs_kicad.find_designs([tmp_path]) == [second, first]
    assert check_designs_kicad.find_designs([first]) == [first]
    found = check_designs_kicad.find_designs([ROOT / "books" / "pcb"])
    assert "led-demo" in [d.name for d in found]


def test_every_design_passes_mypy_on_its_own() -> None:
    api = pytest.importorskip("mypy.api")
    designs = sorted(ROOT.glob("books/*/designs/*/build.py"))
    assert designs
    for build in designs:
        out, err, code = api.run(["--config-file", str(ROOT / "pyproject.toml"), str(build)])
        assert code == 0, out + err


def test_admitted_warnings_are_read_without_running_the_design(tmp_path: Path) -> None:
    design = write_design(tmp_path, "admitidos", "")
    assert check_designs_kicad.admitted_warnings(design) == {"pin_to_pin": "prueba"}


VIOLATION = {
    "severity": "warning", "type": "pin_to_pin", "description": "Pins of type X and Y",
    "items": [{"description": "Pin 1 of U1", "pos": {"x": 1.5, "y": 2.0}}],
}


def test_erc_admits_only_the_declared_warnings() -> None:
    report = {"sheets": [{"violations": [VIOLATION, {**VIOLATION, "severity": "error"}]}]}
    found = checks.erc_findings(report, {"pin_to_pin": "por qué"})
    assert [f.fails for f in found] == [False, True]
    assert "(admitido)" in found[0].line()
    assert "Pin 1 of U1 @ (1.5, 2)" in found[0].line()


def test_drc_fails_on_every_section() -> None:
    report = {"violations": [VIOLATION], "unconnected_items": [VIOLATION],
              "schematic_parity": [VIOLATION]}
    found = checks.drc_findings(report)
    assert [f.check for f in found] == ["DRC", "SIN CONECTAR", "PARIDAD"]
    assert all(f.fails for f in found)


def test_compare_reports_missing_and_different_files(tmp_path: Path) -> None:
    (tmp_path / "a.kicad_sch").write_text("(a\n\t(b 1)\n)\n", encoding="utf-8")
    found = checks.compare({"a.kicad_sch": "(a\n\t(b 2)\n)\n", "a.kicad_pcb": "(x)"}, tmp_path)
    texts = [f.line() for f in found]
    assert any("falta" in t and "a.kicad_pcb" in t for t in texts)
    assert any("línea 2" in t and "(b 2)" in t for t in texts)


def run(capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, str]:
    code = check_designs_kicad.main(list(args))
    return code, capsys.readouterr().out


@NEEDS_KICAD
def test_good_design_is_written_and_then_checked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    design = write_design(tmp_path, "bien", SECOND_TRACK)
    code, out = run(capsys, "--check", str(design))
    assert code == 1 and "falta" in out
    code, out = run(capsys, str(design))
    assert code == 0, out
    assert (design / "bien.kicad_pcb").is_file() and not (design / "__pycache__").exists()
    code, out = run(capsys, "--check", str(design))
    assert code == 0, out


@NEEDS_KICAD
def test_missing_connection_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(capsys, str(write_design(tmp_path, "sin-pista", "")))
    assert code == 1
    assert "SIN CONECTAR" in out and "R1" in out


@NEEDS_KICAD
def test_board_that_differs_from_schematic_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    extra = SECOND_TRACK + '\n    pcb.footprint("R1").SetValue("2k")'
    code, out = run(capsys, str(write_design(tmp_path, "distinta", extra)))
    assert code == 1
    assert "PARIDAD" in out and "R1" in out


@NEEDS_KICAD
def test_broken_build_reports_its_traceback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    code, out = run(capsys, str(write_design(tmp_path, "rota", 'pcb.place("R9", (0, 0))')))
    assert code == 1
    assert "GENERACIÓN" in out and "R9 no está en el esquema" in out


@NEEDS_KICAD
def test_versioned_led_demo_is_up_to_date(capsys: pytest.CaptureFixture[str]) -> None:
    code, out = run(capsys, "--check", str(ROOT / "books" / "pcb" / "designs" / "led-demo"))
    assert code == 0, out


def test_reports_without_the_expected_keys_never_pass() -> None:
    # Si otra versión de kicad-cli cambia el formato del JSON, el diseño no puede salir limpio.
    erc = checks.erc_findings({"sheets": [{"path": "/"}]}, {})
    drc = checks.drc_findings({"violations": []})
    assert [f.kind for f in erc] == ["informe_ilegible"]
    assert [f.kind for f in drc] == ["informe_ilegible"]
    assert "unconnected_items" in drc[0].text
    assert checks.erc_findings({"sheets": [{"violations": []}]}, {}) == []


def test_admitted_warnings_accept_a_type_annotation(tmp_path: Path) -> None:
    design = tmp_path / "anotado"
    design.mkdir()
    (design / "build.py").write_text(
        'ERC_ADMITTED: dict[str, str] = {"pin_not_driven": "motivo"}\n', encoding="utf-8")
    assert check_designs_kicad.admitted_warnings(design) == {"pin_not_driven": "motivo"}
