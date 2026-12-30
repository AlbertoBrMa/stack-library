import pytest
from figures.la_svd_image import LevelsError, draw_pixels, level_paths, quantize
from figures.svg import Canvas
from grid_svg import elements, texts


def test_quantize_maps_black_and_white_to_the_ends() -> None:
    assert quantize(0, 8) == 0 and quantize(255, 8) == 7 and quantize(300, 8) == 7
    with pytest.raises(LevelsError):
        quantize(10, 1)


def test_runs_of_the_same_gray_become_one_rectangle() -> None:
    paths = level_paths([[0, 0, 0, 255]], 0, 0, 2, 2)
    assert paths == {0: ["M0 0h6v2h-6z"]}


def test_white_is_left_to_the_background() -> None:
    assert level_paths([[255, 255]], 0, 0, 1, 4) == {}


def test_draw_pixels_writes_one_path_per_gray_and_a_caption() -> None:
    c = Canvas(100, 100)
    draw_pixels(c, 0, 0, [[0, 128], [255, 0]], pixel=10, levels=3, caption="k = 1")
    assert len(elements(c, "path")) == 2 and texts(c) == ["k = 1"]
    opacities = sorted(p.get("fill-opacity", "") for p in elements(c, "path"))
    assert opacities == ["0.5", "1"]

