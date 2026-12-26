import math
import xml.etree.ElementTree as ET

import pytest
from figures.plot_axes import DB_FLOOR, LogScaleError, Plot, db, decades, decimal, logspace, ticks
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def texts(svg: str) -> list[str]:
    return [t.text or "" for t in parse(svg).iter(f"{SVG}text")]


def polylines(svg: str) -> list[str]:
    return [p.get("points", "") for p in parse(svg).iter(f"{SVG}polyline")]


def test_decimal_uses_comma_and_typographic_minus() -> None:
    assert decimal(-1.25, 1) == "\N{MINUS SIGN}1,2"
    assert decimal(3, 0) == "3"
    assert decimal(0.1) == "0,1"
    assert decimal(-6) == "\N{MINUS SIGN}6"


def test_ticks_label_values_with_digits_and_unit() -> None:
    assert ticks([0, 0.5], 1) == [(0, "0,0"), (0.5, "0,5")]
    assert ticks(range(0, 21, 10), unit="ns") == [(0, "0 ns"), (10, "10 ns"), (20, "20 ns")]


def test_decades_label_with_decimal_comma() -> None:
    assert decades(0.1, 100, "MHz") == [
        (0.1, "0,1 MHz"), (1.0, "1 MHz"), (10.0, "10 MHz"), (100.0, "100 MHz"),
    ]
    assert decades(2, 50) == [(10.0, "10")]


def test_logspace_includes_both_ends() -> None:
    values = logspace(1e3, 1e6, 4)
    assert [round(math.log10(v)) for v in values] == [3, 4, 5, 6]


def test_logspace_with_one_value_returns_the_start() -> None:
    assert logspace(10, 1000, 1) == [10]


def test_db_has_a_floor_for_exact_zeros() -> None:
    assert db(10) == pytest.approx(20)
    assert db(1j) == pytest.approx(0)
    assert db(0) == DB_FLOOR


def test_linear_plot_maps_corners() -> None:
    plot = Plot(10, 20, 100, 50, (0, 10), (0, 5))
    assert plot.px(0, 0) == (10, 70)
    assert plot.px(10, 5) == (110, 20)
    assert (plot.bottom, plot.right) == (70, 110)


def test_log_plot_puts_each_decade_at_the_same_distance() -> None:
    plot = Plot(0, 0, 300, 300, (1, 1000), (0.01, 10), x_log=True, y_log=True)
    assert plot.x(10) == pytest.approx(100)
    assert plot.x(1000) == pytest.approx(300)
    assert plot.y(0.1) == pytest.approx(200)


@pytest.mark.parametrize("kwargs", [{"x_log": True}, {"y_log": True}])
def test_log_plot_rejects_non_positive_range(kwargs: dict[str, bool]) -> None:
    with pytest.raises(LogScaleError, match="logarítmico"):
        Plot(0, 0, 10, 10, (0, 10), (0, 1), **kwargs)


def test_frame_draws_labels_in_order_and_vertical_grid_only_when_asked() -> None:
    plot = Plot(40, 20, 140, 90, (1, 100), (0, 10), x_log=True)
    plain, gridded = Canvas(200, 150), Canvas(200, 150)
    plot.frame(plain, decades(1, 100), ticks([0, 10]), "f", "dB")
    plot.frame(gridded, decades(1, 100), ticks([0, 10]), "f", "dB", x_grid=True)
    assert texts(plain.render()) == ["0", "10", "1", "10", "100", "f", "dB"]
    # Dos líneas de rejilla, tres marcas y la esquina; con x_grid, tres líneas verticales más.
    assert len(polylines(plain.render())) == 6
    assert len(polylines(gridded.render())) == 9


def test_frame_places_tick_numbers_and_axis_names() -> None:
    c = Canvas(300, 200)
    plot = Plot(40, 20, 200, 100, (0, 10), (0, 5))
    plot.frame(c, ticks([0]), [], "t", "V", tick_gap=18, y_label_at=(-40, -16))
    root = parse(c.render())
    positions = {t.text: (t.get("x"), t.get("y")) for t in root.iter(f"{SVG}text")}
    assert positions == {"0": ("40", "138"), "t": ("140", "158"), "V": ("0", "4")}


def test_curve_is_clipped_to_the_vertical_range() -> None:
    c = Canvas(300, 200)
    plot = Plot(40, 20, 200, 100, (0, 10), (0, 5))
    plot.curve(c, [(0, -3), (10, 9)], dashed=True)
    assert polylines(c.render()) == ["40,120 240,20"]


def test_function_samples_the_x_range_or_the_given_points() -> None:
    c = Canvas(300, 200)
    plot = Plot(0, 0, 100, 100, (0, 10), (0, 10))
    plot.function(c, lambda x: x, steps=2)
    plot.function(c, lambda x: 10 - x, [0, 10])
    assert polylines(c.render()) == ["0,100 50,50 100,0", "0,0 100,100"]


def test_stems_skip_values_below_the_floor() -> None:
    c = Canvas(200, 150)
    plot = Plot(40, 20, 140, 90, (1, 100), (0, 10), x_log=True)
    plot.stems(c, [(2, 5), (20, -1)])
    assert len(list(parse(c.render()).iter(f"{SVG}circle"))) == 1


def test_label_and_note_write_text_at_the_data_point() -> None:
    c = Canvas(300, 200)
    plot = Plot(0, 0, 100, 100, (0, 10), (0, 10))
    plot.label(c, 5, 5, "con fondo")
    plot.note(c, 5, 5, "sin fondo", anchor="end")
    svg = c.render()
    assert texts(svg) == ["con fondo", "sin fondo"]
    assert len(list(parse(svg).iter(f"{SVG}rect"))) == 1
