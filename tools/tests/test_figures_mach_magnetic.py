"""Tests de las piezas de magnetismo: el núcleo en U, la bobina y el modelo del electroimán."""

import math
import re

import pytest
from figures.mach_magnetic import (
    MU0,
    Electromagnet,
    UCore,
    coil,
    draw_core,
    flux_path,
    force_arrow,
    gap_mark,
    turn_lines,
)
from figures.svg import Canvas


def test_core_geometry() -> None:
    core = UCore(10, 20, 200, 120, 50, 80, gap=6)
    assert core.yoke == 40
    assert core.tips == 140
    assert core.armature_top == 146
    assert core.bottom == 266
    assert core.leg_x("right") == 160
    assert UCore(0, 0, 200, 120, 50, 80, gap=6, armature="i").bottom == 166
    assert UCore(0, 0, 200, 120, 50, 80, armature="none").bottom == 120


def test_drawing_has_core_coil_and_marks() -> None:
    canvas = Canvas(400, 400)
    core = UCore(100, 20, 200, 120, 50, 80, gap=10)
    draw_core(canvas, core)
    coil(canvas, core, "left", top=50, length=60, thickness=16, label="N = 1000")
    flux_path(canvas, core)
    gap_mark(canvas, core, "right", "g")
    force_arrow(canvas, (200, 300), (200, 260), "F")
    svg = canvas.render()
    assert svg.count("<path") == 2
    assert ">N = 1000<" in svg
    assert ">g<" in svg
    assert ">F<" in svg
    assert "var(--yel-bg" in svg


def test_ideal_force_is_b_squared_area_over_mu0() -> None:
    em = Electromagnet()
    g = 1e-3
    flux = em.turns * em.current / (1 / em.al + em.gap_reluctance(g))
    b = flux / (em.a * em.b)
    assert em.force(g) == pytest.approx(b**2 * em.a * em.b / MU0, rel=1e-6)


def test_numbers_of_the_chapters() -> None:
    em = Electromagnet()
    assert em.inductance(0.0) == pytest.approx(2.5)
    assert em.inductance(1e-3) * 1e3 == pytest.approx(64.3, abs=0.1)
    assert em.inductance(1e-3, fringing=True) * 1e3 == pytest.approx(77.3, abs=0.1)
    assert em.force(0.5e-3) / 9.81 * 1e3 == pytest.approx(517, abs=1)
    assert em.force(2e-3, fringing=True) / 9.81 * 1e3 == pytest.approx(33.2, abs=0.1)


def test_force_falls_roughly_as_one_over_gap_squared() -> None:
    em = Electromagnet()
    ratio = em.force(1e-3) / em.force(2e-3)
    assert 3.5 < ratio < 4
    assert not math.isclose(em.force(1e-3), em.force(1e-3, fringing=True))


def test_turn_lines_divide_the_span_evenly_in_coil_coordinates() -> None:
    canvas = Canvas(100, 100)

    def at(along: float, across: float) -> tuple[float, float]:
        return 50 + across, along

    turn_lines(canvas, at, (10, 40), 5, 4, "red")
    lines = re.findall(r'points="([^"]+)"', canvas.render())
    assert lines == ["45,20 55,20", "45,30 55,30", "45,40 55,40"]
