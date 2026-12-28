import pytest
from figures.grid_protection import CT_RADIUS, relay, tc_plot
from figures.svg import Canvas
from grid_svg import elements, number, texts


def test_tc_plot_is_log_log_and_maps_the_corners() -> None:
    c = Canvas(400, 300)
    ax = tc_plot(c, (60, 20, 300, 200), (0.1, 10), (0.01, 10), ("I (kA)", "t (s)"),
                 i_ticks=[0.1, 1, 10], t_ticks=[0.01, 0.1, 1, 10])
    assert ax.x_log and ax.y_log
    assert ax.px(0.1, 10) == pytest.approx((60, 20))
    assert ax.px(10, 0.01) == pytest.approx((360, 220))
    assert ax.x(1) == pytest.approx(210)
    assert {"0,1", "10", "0,01", "I (kA)", "t (s)"} <= set(texts(c))


@pytest.mark.parametrize("side", [1, -1])
def test_relay_draws_the_ct_on_the_conductor_and_the_box_to_the_chosen_side(side: int) -> None:
    c = Canvas(300, 100)
    cx, cy = relay(c, 150, 50, "51", side=side)
    circle = elements(c, "circle")[0]
    assert number(circle, "cx") == 150
    assert number(circle, "r") == CT_RADIUS
    assert cy == 50
    assert (cx - 150) * side > CT_RADIUS
    assert texts(c) == ["51"]


def test_relay_below_hangs_the_box_under_a_horizontal_conductor() -> None:
    c = Canvas(300, 120)
    cx, cy = relay(c, 100, 30, "21", side=0)
    assert cx == 100
    assert cy > 30 + CT_RADIUS
