from figures import pcb_copper
from figures.svg import Canvas


def test_stackup_returns_the_centre_of_each_layer_and_labels_both_sides() -> None:
    c = Canvas(400, 200)
    layers = [
        pcb_copper.Layer("L1", "35 \N{MICRO SIGN}m", 10, copper=True),
        pcb_copper.Layer("prepreg", "0,20 mm", 30, copper=False),
    ]
    centers = pcb_copper.stackup(c, 100, 20, 200, layers)
    assert centers == [25, 45]
    svg = c.render()
    assert ">L1<" in svg and ">35 \N{MICRO SIGN}m<" in svg and ">0,20 mm<" in svg
    assert "var(--yel" in svg  # el cobre, con la variable de la página


def test_stackup_skips_empty_labels() -> None:
    c = Canvas(400, 100)
    pcb_copper.stackup(c, 10, 10, 100, [pcb_copper.Layer("", "", 10, copper=False)])
    assert "<text" not in c.render()
