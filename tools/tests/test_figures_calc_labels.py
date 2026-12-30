from figures.calc_labels import grouped, legend, pow10_label, power_ticks
from figures.style import BG, BLUE
from figures.svg import Canvas
from grid_svg import elements, texts


def test_pow10_label_uses_superscripts_and_writes_one_for_the_zeroth_power() -> None:
    assert pow10_label(-8) == "10\N{SUPERSCRIPT MINUS}⁸"
    assert pow10_label(12) == "10¹²"
    assert pow10_label(0) == "1"


def test_power_ticks_step_through_the_exponents() -> None:
    assert power_ticks(range(-4, 1, 2)) == [(1e-4, "10⁻⁴"), (1e-2, "10⁻²"), (1.0, "1")]


def test_grouped_uses_decimal_comma_and_thousands_point() -> None:
    assert grouped(52812.5, 1) == "52.812,5"
    assert grouped(105625) == "105.625"
    assert grouped(-1234.5, 1) == "\N{MINUS SIGN}1.234,5"
    assert grouped(325) == "325"


def test_legend_writes_one_row_per_curve_in_its_colour() -> None:
    c = Canvas(200, 200)
    legend(c, 10, 20, [("a", BLUE), ("b", BG)], backdrop=True)
    assert texts(c) == ["a", "b"]
    assert [e.get("stroke") for e in elements(c, "polyline")] == [BLUE, BG]
    assert len(elements(c, "rect")) == 2
