import xml.etree.ElementTree as ET

import pytest
from figures.plot_axes import Plot
from figures.rel_design import (
    BinsError,
    basic_event,
    bin_counts,
    connect,
    event,
    gate,
    histogram,
)
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def test_bin_counts_puts_the_top_edge_in_the_last_bin_and_skips_outsiders() -> None:
    assert bin_counts([0, 0.5, 1.0, 1.99, 2.0, -1, 3], 0, 2, 2) == [2, 3]


def test_bin_counts_rejects_empty_ranges() -> None:
    with pytest.raises(BinsError):
        bin_counts([1], 1, 1, 3)


def test_histogram_draws_one_bar_per_non_empty_bin_from_the_floor() -> None:
    c = Canvas(200, 200)
    ax = Plot(0, 0, 100, 100, (0, 4), (0, 10))
    histogram(ax, c, [5, 0, 10, 2], 0, 4, gap=0)
    rects = list(parse(c.render()).iter(f"{SVG}rect"))
    assert len(rects) == 3
    first = rects[0]
    assert (first.get("x"), first.get("y"), first.get("width"), first.get("height")) == (
        "0", "50", "25", "50")


def test_gates_have_their_letter_and_connection_points() -> None:
    c = Canvas(200, 200)
    g_and = gate(c, (50, 50), "and")
    g_or = gate(c, (150, 50), "or")
    root = parse(c.render())
    paths = list(root.iter(f"{SVG}path"))
    assert len(paths) == 2
    assert " A " in (paths[0].get("d") or "")
    assert " Q " in (paths[1].get("d") or "")
    assert [t.text for t in root.iter(f"{SVG}text")] == ["Y", "O"]
    assert g_and.output == (50, 35)
    assert g_or.inputs == (150, 65)


def test_events_return_their_ends_and_show_the_probability() -> None:
    c = Canvas(300, 300)
    top, bottom = event(c, (100, 100), 120, ["Sobretemperatura"], "1e-3")
    tip = basic_event(c, (100, 200), ["MOSFET", "en corto"], "2e-4")
    connect(c, bottom, tip)
    texts = [t.text for t in parse(c.render()).iter(f"{SVG}text")]
    assert texts == ["Sobretemperatura", "1e-3", "2e-4", "MOSFET", "en corto"]
    assert top == (100, 100 - (12 + 17) / 2)
    assert bottom[1] > 100
    assert tip == (100, 176)
