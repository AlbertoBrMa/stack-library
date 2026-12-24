import schemdraw.elements as elm
from figures import circuits_parts, schem


def test_battery_marks_the_long_plate_with_a_plus_sign() -> None:
    with schem.drawing() as d:
        cell = circuits_parts.battery("9 V")
    svg = schem.to_svg(d)
    assert ">9 V<" in svg
    assert ">+<" in svg
    assert cell.end.y > cell.start.y  # dibujada hacia arriba


def test_battery_label_can_go_on_the_other_side() -> None:
    with schem.drawing() as d:
        circuits_parts.battery("1,5 V", loc="bottom")
    assert ">1,5 V<" in schem.to_svg(d)


def test_current_draws_an_arrow_with_its_label() -> None:
    with schem.drawing() as d:
        wire = elm.Line().right(3)
        circuits_parts.current(wire, "I1")
        circuits_parts.current(wire, "I2", reverse=True, loc="bottom")
    svg = schem.to_svg(d)
    assert ">I1<" in svg and ">I2<" in svg
    assert "black" not in svg
