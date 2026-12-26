import pytest
from figures.rel_families import (
    Rung,
    TextTooWideError,
    box_height,
    diagnosis_ladder,
    ladder_height,
)

RUNGS = [
    Rung("¿Sale tensión?", ["mide la salida"], "Carga en corto", ["quita la carga"]),
    Rung("¿Hay rizado?", ["osciloscopio en alterna", "20 mV/div"], "ESR alta"),
]


def test_box_height_grows_with_the_lines() -> None:
    assert box_height(2) > box_height(1) > box_height(0)


def test_ladder_draws_every_box_and_answer() -> None:
    svg = diagnosis_ladder("No arranca", ["con 12 V"], RUNGS, "Otra causa", ["mira el reloj"])
    for text in ("No arranca", "¿Sale tensión?", "Carga en corto", "ESR alta", "Otra causa"):
        assert text in svg
    assert svg.count(">sí<") == len(RUNGS)
    assert svg.count(">no<") == len(RUNGS)


def test_ladder_height_matches_the_viewbox() -> None:
    svg = diagnosis_ladder("No arranca", [], RUNGS, "Otra causa")
    height = ladder_height(RUNGS, 0, 0)
    assert f'viewBox="0 0 680 {height:g}"' in svg


def test_text_that_does_not_fit_raises() -> None:
    long = Rung("x" * 80, [], "y")
    with pytest.raises(TextTooWideError):
        diagnosis_ladder("s", [], [long], "f")


def test_each_rung_labels_the_way_down() -> None:
    rungs = [Rung("¿Llega?", [], "Antes", yes="no", next="sí"), Rung("¿Baja?", [], "Carga")]
    svg = diagnosis_ladder("s", [], rungs, "f")
    assert svg.count(">sí<") == 2
    assert svg.count(">no<") == 2
