import math

import pytest
from figures.grid_stability import EmptySpanError, Trace, marker, sample, shade_between, traces
from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, MUTE
from figures.svg import Canvas
from grid_svg import elements, points, texts


def axes() -> Plot:
    return Plot(0, 0, 100, 100, (0, 10), (0, 10))


def test_shade_between_follows_both_curves() -> None:
    c = Canvas(100, 100)
    shade_between(c, axes(), lambda x: 8.0, lambda x: x / 2, 2, 6, fill=BLUE_BG)
    poly = elements(c, "polygon")[0]
    pts = points(poly)
    assert poly.get("fill") == BLUE_BG
    assert pts[0] == (20, 20)                 # (2, 8) arriba a la izquierda
    assert pts[-1] == (20, 90)                # (2, 1) en la curva de abajo
    assert (60, 70) in pts                    # (6, 3): esquina de abajo a la derecha


def test_shade_between_rejects_an_empty_span() -> None:
    with pytest.raises(EmptySpanError):
        shade_between(Canvas(10, 10), axes(), math.sin, math.cos, 3, 3, fill=BLUE_BG)


def test_marker_is_a_dashed_vertical_with_its_label() -> None:
    c = Canvas(100, 100)
    marker(c, axes(), 4, "δc")
    line = elements(c, "polyline")[0]
    assert {x for x, _ in points(line)} == {40}
    assert line.get("stroke-dasharray") is not None
    assert line.get("stroke") == MUTE
    assert texts(c) == ["δc"]


def test_traces_draw_each_series_and_only_labelled_ones_get_text() -> None:
    c = Canvas(100, 100)
    traces(c, axes(), [
        Trace([(0, 0), (10, 20)], BLUE, label="sube", label_at=(1, 1)),
        Trace([(0, 5), (10, 5)], dashed=True),
    ])
    lines = elements(c, "polyline")
    assert len(lines) == 2
    assert points(lines[0])[-1] == (100, 0)   # recortada al techo de la gráfica
    assert lines[1].get("stroke-dasharray") is not None
    assert texts(c) == ["sube"]


def test_sample_includes_both_ends() -> None:
    pts = sample(lambda x: x * x, 0, 2, steps=4)
    assert pts == [(0, 0), (0.5, 0.25), (1, 1), (1.5, 2.25), (2, 4)]
