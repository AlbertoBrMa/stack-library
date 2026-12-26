import math
import re
from pathlib import Path

import pytest
from figures import kicad_view
from figures.style import BLUE_BG, YEL
from figures.svg import Canvas

PCB = """(kicad_pcb (version 20260206)
  (footprint "R" (layer "F.Cu") (at 10 10 90)
    (property "Reference" "R1" (at 0 -2 90) (layer "F.SilkS"))
    (property "Value" "1k" (at 0 2 90) (layer "F.Fab"))
    (fp_line (start -1 -1) (end 1 -1) (layer "F.SilkS"))
    (fp_circle (center 0 0) (end 0.5 0) (layer "F.SilkS"))
    (fp_arc (start 1 0) (mid 0 1) (end -1 0) (layer "F.SilkS"))
    (pad "1" thru_hole circle (at -2 0 90) (size 1.6 1.6) (drill 0.8) (layers "*.Cu" "*.Mask"))
    (pad "2" smd roundrect (at 2 0 90) (size 1 1.4) (layers "F.Cu" "F.Mask")
      (roundrect_rratio 0.25)))
  (gr_line (start 0 0) (end 20 0) (layer "Edge.Cuts"))
  (gr_line (start 20 0) (end 20 10) (layer "Edge.Cuts"))
  (gr_line (start 20 10) (end 0 10) (layer "Edge.Cuts"))
  (gr_line (start 0 10) (end 0 0) (layer "Edge.Cuts"))
  (gr_text "hola" (at 15 8 0) (layer "F.SilkS"))
  (segment (start 10 12) (end 18 12) (width 0.5) (layer "B.Cu") (net "A"))
  (via (at 18 12) (size 0.8) (drill 0.4) (layers "F.Cu" "B.Cu") (net "A"))
  (zone (net "GND") (layer "B.Cu")
    (filled_polygon (layer "B.Cu") (pts (xy 1 1) (xy 19 1) (xy 19 9) (xy 1 9)))))
"""


def write_pcb(tmp_path: Path, text: str = PCB) -> Path:
    path = tmp_path / "prueba.kicad_pcb"
    path.write_text(text, encoding="utf-8")
    return path


def test_placement_rotates_like_kicad() -> None:
    at = kicad_view.Placement(10, 10, 90)
    x, y = at.apply(2, 0)
    assert (round(x, 6), round(y, 6)) == (10, 8)  # +x gira hacia arriba (Y de la placa abajo)


def test_board_figure_is_sized_from_the_outline(tmp_path: Path) -> None:
    svg = kicad_view.board_figure(write_pcb(tmp_path), kicad_view.View(scale=10, margin=5))
    assert svg.startswith("<svg") and 'viewBox="0 0 210 110"' in svg


def test_board_figure_draws_every_kind_of_item(tmp_path: Path) -> None:
    svg = kicad_view.board_figure(write_pcb(tmp_path))
    assert f'fill="{BLUE_BG}"' in svg  # zona y pista de la cara inferior
    assert f'fill="{YEL}"' in svg  # pads de la cara superior
    assert "rotate(-90 " in svg  # el pad girado con su huella
    assert ">R1<" in svg and ">hola<" in svg and ">1k<" not in svg  # solo la serigrafía
    assert " A " in svg  # el arco
    assert "#" not in re.sub(r"var\(--[a-z-]+, #[0-9a-f]{6}\)", "", svg)  # sin colores fijos


def test_view_can_show_a_single_layer_without_silkscreen(tmp_path: Path) -> None:
    view = kicad_view.View(layers=("F.Cu",), silk=False)
    svg = kicad_view.board_figure(write_pcb(tmp_path), view)
    assert BLUE_BG not in svg and "<text" not in svg


def test_board_without_outline_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="contorno"):
        kicad_view.board_figure(write_pcb(tmp_path, "(kicad_pcb (version 1))"))


def test_arc_path_picks_the_short_arc_through_the_middle_point() -> None:
    frame = kicad_view.Frame(0, 0, 1, 0)
    path = kicad_view.arc_path(frame, (1, 0), (0, 1), (-1, 0))
    assert path == "M 1,0 A 1 1 0 0 1 -1,0"
    big = kicad_view.arc_path(frame, (1, 0), (0, -1), (0, 1))
    assert big.endswith("A 1 1 0 1 0 0,1")
    straight = kicad_view.arc_path(frame, (0, 0), (1, 0), (2, 0))
    assert straight == "M 0,0 L 2,0"


def test_draw_accepts_an_existing_canvas(tmp_path: Path) -> None:
    board = kicad_view.load(write_pcb(tmp_path))
    c = Canvas(300, 200)
    kicad_view.draw(c, board, kicad_view.Frame(0, 0, 10, 50), kicad_view.View())
    assert len(c.parts) > 10
    assert math.isclose(kicad_view.Frame(0, 0, 10, 50).d(2), 20)


def test_oval_drill_is_drawn_as_a_slot(tmp_path: Path) -> None:
    slot = PCB.replace("(drill 0.8)", "(drill oval 0.6 1.7)")
    svg = kicad_view.board_figure(write_pcb(tmp_path, slot), kicad_view.View(scale=10, margin=5))
    assert 'width="6" height="17" rx="3"' in svg
