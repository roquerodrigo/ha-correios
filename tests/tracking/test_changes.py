from dataclasses import replace

from custom_components.correios.models import (
    CorreiosPackageChangeType,
    CorreiosTrackedPackages,
)
from custom_components.correios.tracking import detect_package_changes

from ..conftest import IN_TRANSIT_CODE


def _changes(previous, current, unconfirmed=frozenset()):
    return detect_package_changes(
        None
        if previous is None
        else CorreiosTrackedPackages(previous, frozenset(unconfirmed)),
        CorreiosTrackedPackages(current),
    )


def test_first_snapshot_announces_nothing(packages):
    assert _changes(None, packages) == ()


def test_identical_snapshots_announce_nothing(packages):
    assert _changes(dict(packages), packages) == ()


def test_unknown_package_is_new(packages):
    previous = {
        code: package for code, package in packages.items() if code != IN_TRANSIT_CODE
    }
    changes = _changes(previous, packages)
    assert [(c.change_type, c.package.tracking_code) for c in changes] == [
        (CorreiosPackageChangeType.NEW_PACKAGE, IN_TRANSIT_CODE)
    ]


def test_status_change_is_detected(packages):
    current = dict(packages)
    current[IN_TRANSIT_CODE] = replace(
        packages[IN_TRANSIT_CODE], status="Objeto saiu para entrega ao destinatário"
    )
    changes = _changes(packages, current)
    assert [c.change_type for c in changes] == [
        CorreiosPackageChangeType.STATUS_CHANGED
    ]


def test_delivery_wins_over_status_change(packages):
    current = dict(packages)
    current[IN_TRANSIT_CODE] = replace(
        packages[IN_TRANSIT_CODE],
        status="Objeto entregue ao destinatário",
        delivered=True,
    )
    changes = _changes(packages, current)
    assert [c.change_type for c in changes] == [CorreiosPackageChangeType.DELIVERED]


def test_package_leaving_the_list_announces_nothing(packages):
    current = {
        code: package for code, package in packages.items() if code != IN_TRANSIT_CODE
    }
    assert _changes(packages, current) == ()


def test_a_package_without_data_that_is_listed_again_is_not_new(packages):
    assert _changes({}, packages, unconfirmed=packages) == ()
