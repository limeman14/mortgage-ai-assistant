import pytest

from app.domain.money import round_half_up


@pytest.mark.parametrize(
    ("numerator", "denominator", "expected"),
    [
        (0, 120_000, 0),
        (59_999, 120_000, 0),
        (60_000, 120_000, 1),
        (120_000, 120_000, 1),
        (1, 2, 1),
        (1, 3, 0),
        (2, 3, 1),
        (-60_000, 120_000, -1),
        (-59_999, 120_000, 0),
    ],
)
def test_round_half_up_uses_integer_half_away_from_zero(
    numerator: int,
    denominator: int,
    expected: int,
) -> None:
    result = round_half_up(numerator, denominator)

    assert result == expected
    assert type(result) is int


@pytest.mark.parametrize("denominator", [0, -1])
def test_round_half_up_rejects_non_positive_denominator(denominator: int) -> None:
    with pytest.raises(ValueError):
        round_half_up(1, denominator)
