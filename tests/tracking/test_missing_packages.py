from datetime import timedelta

import pytest

from custom_components.correios.const import MISSING_PACKAGE_GRACE_PERIOD
from custom_components.correios.tracking import CorreiosMissingPackages

CODE = "AA111111111BR"
INTERVAL = timedelta(minutes=15)


@pytest.fixture
def missing_packages(hass) -> CorreiosMissingPackages:
    return CorreiosMissingPackages(INTERVAL)


def test_the_grace_period_starts_at_the_first_absence(freezer, missing_packages):
    assert missing_packages.update(frozenset()) == frozenset()
    for _ in range(MISSING_PACKAGE_GRACE_PERIOD // INTERVAL):
        freezer.tick(INTERVAL)
        assert missing_packages.update({CODE}) == {CODE}
    freezer.tick(INTERVAL)
    assert missing_packages.update({CODE}) == frozenset()


def test_a_return_restarts_the_count(freezer, missing_packages):
    for missing in ({CODE}, {CODE}, {CODE}, {CODE}, frozenset()):
        missing_packages.update(missing)
        freezer.tick(INTERVAL)
    assert missing_packages.update({CODE}) == {CODE}
    freezer.tick(INTERVAL)
    assert missing_packages.update({CODE}) == {CODE}


def test_a_long_silence_counts_as_one_interval(freezer, missing_packages):
    missing_packages.update({CODE})
    freezer.tick(timedelta(days=1))
    assert missing_packages.update({CODE}) == {CODE}
