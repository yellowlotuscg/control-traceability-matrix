from control_traceability.models import Level, residual_rating

_EXPECTED = {
    (Level.LOW, Level.LOW): Level.LOW,
    (Level.LOW, Level.MODERATE): Level.LOW,
    (Level.LOW, Level.HIGH): Level.MODERATE,
    (Level.MODERATE, Level.LOW): Level.LOW,
    (Level.MODERATE, Level.MODERATE): Level.MODERATE,
    (Level.MODERATE, Level.HIGH): Level.HIGH,
    (Level.HIGH, Level.LOW): Level.MODERATE,
    (Level.HIGH, Level.MODERATE): Level.HIGH,
    (Level.HIGH, Level.HIGH): Level.HIGH,
}


def test_residual_rating_covers_the_three_by_three() -> None:
    pairs = {(likelihood, impact) for likelihood in Level for impact in Level}
    assert set(_EXPECTED) == pairs
    for pair, rating in _EXPECTED.items():
        assert residual_rating(*pair) is rating
