from figures.la_svd_pca_model import (
    NAMES,
    arc_data,
    columns,
    deviations,
    explained,
    pca,
    sensor_data,
)

PERCENT = 100


def test_sensor_data_is_reproducible() -> None:
    rows = sensor_data()
    assert len(rows) == 300 and len(rows[0]) == len(NAMES)
    assert rows[0] == [53.35, 27.37, 6.33, 12.48, 2436.0]


def test_standardized_pca_matches_the_chapter() -> None:
    shares = explained(pca(sensor_data(), standardize=True).variances)
    assert [round(PERCENT * s, 2) for s in shares] == [77.48, 22.1, 0.29, 0.08, 0.05]


def test_covariance_pca_is_dominated_by_the_fan() -> None:
    shares = explained(pca(sensor_data()).variances)
    assert round(PERCENT * shares[0], 3) == 99.994


def test_arc_needs_two_components() -> None:
    arc = arc_data()
    assert arc[0] == [1.0, 0.0] and arc[-1] == [-0.5, 0.866]
    assert [round(PERCENT * s, 1) for s in explained(pca(arc).variances)] == [92.4, 7.6]


def test_columns_picks_in_order() -> None:
    assert columns([[1.0, 2.0, 3.0]], [2, 0]) == [[3.0, 1.0]]


def test_deviations_use_n_minus_one() -> None:
    assert deviations([[1.0, 10.0], [3.0, 10.0]], [2.0, 10.0]) == [2 ** 0.5, 0.0]
