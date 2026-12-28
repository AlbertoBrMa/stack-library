from figures.svg import Canvas
from grid_svg import elements, number


def test_polygon_without_opacity_keeps_its_old_output() -> None:
    c = Canvas(10, 10)
    c.polygon([(0, 0), (1, 0), (0, 1)], fill="red")
    assert c.parts == ['<polygon points="0,0 1,0 0,1" fill="red" stroke="none"'
                       ' stroke-linejoin="round"/>']


def test_polygon_with_opacity_is_translucent() -> None:
    c = Canvas(10, 10)
    c.polygon([(0, 0), (1, 0), (0, 1)], fill="red", opacity=0.35)
    assert 'fill="red" fill-opacity="0.35" stroke="none"' in c.parts[0]


def test_ellipse_has_both_semi_axes() -> None:
    c = Canvas(40, 40)
    c.ellipse(20, 10, 9, 4, fill="none", stroke="black")
    ellipse = elements(c, "ellipse")[0]
    assert (number(ellipse, "rx"), number(ellipse, "ry")) == (9, 4)
    assert ellipse.get("stroke") == "black"
