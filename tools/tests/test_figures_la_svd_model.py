import math

import pytest
from figures.la_svd_model import (
    SIZE,
    compressed_bytes,
    rank_k,
    reference_image,
    relative_error,
    svd_jacobi,
    to_pixels,
)

PIXEL_SUM = 505911      # lo que imprimen los capítulos 20 y 22 con su copia de la función


def test_reference_image_matches_the_chapters() -> None:
    image = reference_image()
    assert len(image) == SIZE and all(len(row) == SIZE for row in image)
    assert sum(map(sum, image)) == PIXEL_SUM
    assert all(0 <= g <= 255 for row in image for g in row)


def test_jacobi_matches_the_two_by_two_example() -> None:
    svd = svd_jacobi([[3.0, 0.0], [4.0, 5.0]])
    assert svd.s == pytest.approx([math.sqrt(45), math.sqrt(5)])
    assert abs(svd.v[0][0]) == pytest.approx(1 / math.sqrt(2))


def test_full_rank_reconstructs_the_image() -> None:
    image = reference_image()
    svd = svd_jacobi(image)
    assert to_pixels(rank_k(svd, SIZE)) == image
    assert svd.s == sorted(svd.s, reverse=True)


def test_relative_error_follows_eckart_young() -> None:
    image = reference_image()
    svd = svd_jacobi(image)
    approx = rank_k(svd, 5)
    diff = math.sqrt(sum((g - a) ** 2 for row, arow in zip(image, approx, strict=True)
                         for g, a in zip(row, arow, strict=True)))
    norm = math.sqrt(sum(g * g for row in image for g in row))
    assert diff / norm == pytest.approx(relative_error(svd.s, 5))
    assert round(relative_error(svd.s, 20), 4) == 0.0423


def test_compressed_bytes_match_the_project_format() -> None:
    assert compressed_bytes(1) == 146 and compressed_bytes(30) == 4090
