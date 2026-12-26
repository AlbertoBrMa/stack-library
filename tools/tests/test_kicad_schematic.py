import json
import shutil
from pathlib import Path

import pytest
from kicad import checks, cli, paths, sexpr, symbols
from kicad.schematic import Schematic

G = 1.27
needs_libraries = pytest.mark.skipif(
    not (paths.share_dir() / "symbols" / "Device.kicad_sym").is_file(),
    reason="no están las bibliotecas de KiCad",
)
needs_cli = pytest.mark.skipif(shutil.which("kicad-cli") is None, reason="no está kicad-cli")


@pytest.mark.parametrize(
    ("rotation", "pin1", "pin2"),
    [
        (0, (50.8, 46.99), (50.8, 54.61)),
        (90, (46.99, 50.8), (54.61, 50.8)),
        (180, (50.8, 54.61), (50.8, 46.99)),
        (270, (54.61, 50.8), (46.99, 50.8)),
    ],
)
def test_to_schematic_flips_y_and_rotates_counterclockwise(
    rotation: int, pin1: tuple[float, float], pin2: tuple[float, float],
) -> None:
    origin = (40 * G, 40 * G)
    assert symbols.to_schematic(origin, rotation, 0, 3.81) == pin1
    assert symbols.to_schematic(origin, rotation, 0, -3.81) == pin2


def test_to_schematic_rejects_odd_angles() -> None:
    with pytest.raises(ValueError, match="giro"):
        symbols.to_schematic((0, 0), 45, 1, 1)


def demo(name: str = "demo") -> Schematic:
    sch = Schematic(name)
    r1 = sch.symbol("Device:R", "R1", "1k", (40 * G, 40 * G),
                    footprint="Resistor_SMD:R_0805_2012Metric")
    j1 = sch.symbol("Connector_Generic:Conn_01x02", "J1", "J", (60 * G, 40 * G),
                    footprint="Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical")
    sch.label("A", r1.pin("1"))
    sch.label("A", j1.pin("1"))
    sch.label("B", r1.pin("2"))
    sch.label("B", j1.pin("2"))
    return sch


@needs_libraries
def test_symbol_returns_pin_ends_by_number_and_name() -> None:
    sch = Schematic("pines")
    d1 = sch.symbol("Device:LED", "D1", "rojo", (40 * G, 40 * G), rotation=90)
    assert d1.pin("A") == d1.pin("2") == (50.8, 46.99)
    assert d1.pin("K") == (50.8, 54.61)
    with pytest.raises(KeyError, match="D1"):
        d1.pin("X")


@needs_libraries
def test_symbol_resolves_extends_and_keeps_all_pins() -> None:
    lib = symbols.load("MCU_Microchip_ATmega:ATmega328P-A")
    assert lib.tree[1] == '"MCU_Microchip_ATmega:ATmega328P-A"'
    assert sexpr.first(lib.tree, "extends") is None
    assert len({p.number for p in lib.pins}) == 32
    units = [sexpr.atom(u) for u in sexpr.children(lib.tree, "symbol")]
    assert units and all(u.startswith("ATmega328P-A_") for u in units)


@needs_libraries
def test_symbol_checks_grid_and_duplicate_references() -> None:
    sch = Schematic("errores")
    with pytest.raises(ValueError, match="rejilla"):
        sch.symbol("Device:R", "R1", "1k", (10.0, 10.0))
    sch.symbol("Device:R", "R1", "1k", (8 * G, 8 * G))
    with pytest.raises(ValueError, match="ya está"):
        sch.symbol("Device:R", "R1", "2k", (16 * G, 8 * G))


@needs_libraries
def test_power_symbols_get_hidden_numbered_references() -> None:
    sch = Schematic("alimentacion")
    pin = sch.power("power:GND", (20 * G, 20 * G))
    assert pin == (25.4, 25.4)
    text = sexpr.dump(sch.tree())
    assert '(property "Reference" "#PWR01"' in text
    assert '(lib_id "power:GND")' in text


@needs_libraries
def test_write_is_deterministic_and_writes_tables(tmp_path: Path) -> None:
    demo().write(tmp_path / "a")
    demo().write(tmp_path / "b")
    for name in ["demo.kicad_sch", "demo.kicad_pro", "sym-lib-table", "fp-lib-table"]:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    table = (tmp_path / "a" / "fp-lib-table").read_text(encoding="utf-8")
    assert "${KICAD10_FOOTPRINT_DIR}/Resistor_SMD.pretty" in table
    assert "Connector_PinHeader_2.54mm" in table
    meta = json.loads((tmp_path / "a" / "demo.kicad_pro").read_text(encoding="utf-8"))
    assert meta["meta"]["filename"] == "demo.kicad_pro"
    other = Schematic("otro")
    assert other.root != demo().root


@needs_libraries
@needs_cli
def test_written_schematic_passes_erc_and_exports_the_nets(tmp_path: Path) -> None:
    demo().write(tmp_path)
    assert checks.erc(tmp_path / "demo.kicad_sch", {}) == []
    netlist = cli.read_netlist(tmp_path / "demo.kicad_sch")
    assert sorted(netlist.nets["/A"]) == [("J1", "1"), ("R1", "1")]
    assert netlist.components["R1"].footprint == "Resistor_SMD:R_0805_2012Metric"


@needs_libraries
@needs_cli
def test_library_private_notes_stay_out_of_the_instance(tmp_path: Path) -> None:
    # Device:Crystal_GND24 lleva notas `(property private "KLC_…")`: copiadas a la instancia,
    # kicad-cli no podría cargar el esquema.
    sch = Schematic("cristal")
    sch.symbol("Device:Crystal_GND24", "Y1", "16MHz", (40 * G, 40 * G),
               footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm")
    sch.write(tmp_path)
    tree = sexpr.parse((tmp_path / "cristal.kicad_sch").read_text(encoding="utf-8"))
    instance = next(sexpr.children(tree, "symbol"))
    assert all(sexpr.atom(p) != "private" for p in sexpr.children(instance, "property"))
    assert "Y1" in cli.read_netlist(tmp_path / "cristal.kicad_sch").components
