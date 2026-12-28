from figures.grid_faults import (
    LEAD,
    NET_HEIGHT,
    NET_WIDTH,
    SOURCE_RADIUS,
    impedance,
    sequence_network,
    voltage_source,
    wire,
)
from figures.grid_oneline import TERMINAL_RADIUS
from figures.style import BLUE, INK
from figures.svg import Canvas
from grid_svg import elements, number, points, texts


def test_sequence_network_returns_its_terminals_above_and_below() -> None:
    c = Canvas(300, 200)
    t = sequence_network(c, 20, 40, "red inversa", "Z2", index="2")
    assert t.fault == (20 + NET_WIDTH / 2, 40 - LEAD)
    assert t.neutral == (20 + NET_WIDTH / 2, 40 + NET_HEIGHT + LEAD)
    assert texts(c) == ["red inversa", "Z2", "F2", "N2"]


def test_sequence_network_leads_stop_at_the_terminal_circles() -> None:
    c = Canvas(300, 200)
    t = sequence_network(c, 20, 40, "red directa", "Z1", index="1")
    up, down = (points(e) for e in elements(c, "polyline"))
    assert up[-1] == (t.fault[0], t.fault[1] + TERMINAL_RADIUS)
    assert down[-1] == (t.neutral[0], t.neutral[1] - TERMINAL_RADIUS)
    labels = elements(c, "text")[2:]
    assert all(number(e, "x") > t.fault[0] for e in labels)


def test_wire_colours() -> None:
    c = Canvas(100, 100)
    wire(c, [(10, 20), (50, 20)], accent=True)
    wire(c, [(10, 30), (50, 30)])
    assert [p.get("stroke") for p in elements(c, "polyline")] == [BLUE, INK]


def test_impedance_is_a_box_between_two_leads_in_either_direction() -> None:
    c = Canvas(200, 200)
    impedance(c, (50, 10), (50, 110), "Z0")
    impedance(c, (10, 150), (150, 150))
    assert len(elements(c, "rect")) == 2
    leads = [points(e) for e in elements(c, "polyline")]
    assert [leads[0][0], leads[1][-1], leads[2][0], leads[3][-1]] == [
        (50, 10), (50, 110), (10, 150), (150, 150)]
    assert texts(c) == ["Z0"]


def test_voltage_source_returns_its_bottom_point() -> None:
    c = Canvas(100, 100)
    assert voltage_source(c, 40, 10, "Vk") == (40, 10 + 2 * SOURCE_RADIUS)
    assert texts(c)[-1] == "Vk"
