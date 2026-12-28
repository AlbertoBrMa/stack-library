from figures.inst_symbols import (
    CONTACT_HEIGHT,
    CT_RADIUS,
    FUSE_H,
    JUNCTION_RADIUS,
    LEAD,
    METER_SIDE,
    TOROID_RY,
    bond,
    breaker,
    ct_ring,
    fuse,
    junction,
    meter,
    rcd,
    surge_protector,
    switch,
)
from figures.svg import Canvas
from grid_svg import elements, number, texts


def test_switch_and_breaker_share_the_contact_and_only_the_breaker_has_a_cross() -> None:
    plain, auto = Canvas(100, 100), Canvas(100, 100)
    assert switch(plain, 50, 10) == (50, 10 + 2 * LEAD + CONTACT_HEIGHT)
    assert breaker(auto, 50, 10, "C1 10 A") == (50, 10 + 2 * LEAD + CONTACT_HEIGHT)
    assert len(elements(auto, "polyline")) == len(elements(plain, "polyline")) + 2
    assert texts(auto) == ["C1 10 A"]


def test_rcd_draws_the_toroid_on_its_output_and_leaves_below_it() -> None:
    c = Canvas(100, 100)
    out = rcd(c, 50, 10, "ID 30 mA")
    toroid = elements(c, "ellipse")[0]
    assert number(toroid, "cx") == 50
    assert out == (50, number(toroid, "cy") + LEAD / 2 + TOROID_RY)


def test_fuse_and_meter_return_their_bottom_and_label() -> None:
    c = Canvas(200, 200)
    assert fuse(c, 20, 0, "CGP") == (20, 2 * LEAD + FUSE_H)
    assert meter(c, 120, 0) == (120, 2 * LEAD + METER_SIDE)
    assert texts(c) == ["CGP", "kWh"]


def test_surge_protector_centres_its_lines_and_returns_its_bottom() -> None:
    c = Canvas(200, 200)
    assert surge_protector(c, 100, 20, ["transitorias", "y temporales"], (84, 34)) == (100, 54)
    ys = [number(t, "y") for t in elements(c, "text")]
    assert sum(ys) / len(ys) == 20 + 34 / 2
    assert texts(c) == ["transitorias", "y temporales"]


def test_small_pieces_junction_bond_and_ct_ring() -> None:
    c = Canvas(100, 100)
    junction(c, 10, 10)
    ct_ring(c, 50, 50)
    bond(c, [(0, 90), (100, 90)])
    radii = [number(e, "r") for e in elements(c, "circle")]
    assert radii == [JUNCTION_RADIUS, CT_RADIUS]
    assert "stroke-dasharray" in c.render()
