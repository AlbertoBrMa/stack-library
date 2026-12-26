import pytest
from figures.blocks import LINE_GAP
from figures.fit import TextTooWideError, box_height, check_fits
from figures.style import FONT_SIZE, SMALL_SIZE, text_width


def test_box_height_adds_one_small_line_per_detail() -> None:
    assert box_height(0, 10) == 20 + FONT_SIZE
    assert box_height(2, 10) - box_height(1, 10) == SMALL_SIZE + LINE_GAP


def test_check_fits_accepts_text_up_to_the_width() -> None:
    check_fits(["abc"], text_width("abc"))
    check_fits([], 0)


def test_check_fits_names_the_first_text_that_overflows() -> None:
    width = text_width("abc", SMALL_SIZE)
    with pytest.raises(TextTooWideError, match="«abcd»"):
        check_fits(["ab", "abcd", "abcde"], width, SMALL_SIZE)


def test_check_fits_measures_at_the_given_size() -> None:
    width = text_width("abc", SMALL_SIZE)
    check_fits(["abc"], width, SMALL_SIZE)
    with pytest.raises(TextTooWideError):
        check_fits(["abc"], width)
