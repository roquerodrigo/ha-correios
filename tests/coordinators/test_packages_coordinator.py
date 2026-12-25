import logging
from dataclasses import replace
from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from pytest_homeassistant.common import async_fire_time_changed

from custom_components.correios.api import (
    CorreiosApiClient,
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientCommunicationError,
)
from custom_components.correios.const import FAILURE_GRACE_PERIOD
from custom_components.correios.coordinators import CorreiosPackagesCoordinator

from ..conftest import ACCOUNT, DELIVERED_CODE, IN_TRANSIT_CODE, TRACKED_CODES

EVENT = f"event.{ACCOUNT}_package_update"
IN_TRANSIT = f"sensor.{ACCOUNT}_packages_in_transit"
OFFLINE = CorreiosApiClientCommunicationError("offline")


async def test_it_belongs_to_the_entry(hass, config_entry):
    coordinator = CorreiosPackagesCoordinator(
        hass=hass,
        config_entry=config_entry,
        client=CorreiosApiClient("jane.doe", "test-password", None),
        registered_codes=frozenset(),
    )
    assert coordinator.config_entry is config_entry


async def test_the_entry_polls_on_its_interval(
    hass, freezer, loaded_entry, get_packages
):
    get_packages.reset_mock()
    freezer.tick(loaded_entry.runtime_data.coordinator.update_interval * 1.1)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    get_packages.assert_awaited_once()


@pytest.fixture
def move(loaded_entry, get_packages, packages):
    """Faz o site informar um status novo do pacote em trânsito."""

    def _move(status: str) -> None:
        get_packages.side_effect = None
        get_packages.return_value = packages | {
            IN_TRANSIT_CODE: replace(packages[IN_TRANSIT_CODE], status=status)
        }

    return _move


@pytest.fixture
def fail(get_packages):
    """Faz as consultas falharem até o site voltar a responder."""

    def _fail(failure: Exception) -> None:
        get_packages.side_effect = failure

    return _fail


@pytest.mark.parametrize(
    "failure",
    [
        CorreiosApiClientAuthenticationError("rejected"),
        CorreiosApiClientCommunicationError("offline"),
        RuntimeError("unexpected"),
    ],
)
async def test_a_failed_poll_does_not_repeat_the_last_change(
    hass, poll, move, fail, failure
):
    move("Em rota")
    await poll()
    announced = hass.states.get(EVENT).state
    assert announced != STATE_UNKNOWN
    fail(failure)
    await poll()
    move("Em rota")
    await poll()
    assert hass.states.get(EVENT).state == announced


async def test_a_short_outage_keeps_the_last_packages(
    hass, loaded_entry, get_packages, poll
):
    get_packages.side_effect = OFFLINE
    await poll()
    await poll(FAILURE_GRACE_PERIOD - timedelta(seconds=1))
    assert hass.states.get(IN_TRANSIT).state == "2"


async def test_only_the_end_of_the_grace_period_reaches_the_log(
    hass, loaded_entry, get_packages, poll, caplog
):
    def _warnings() -> list[str]:
        return [
            record.getMessage()
            for record in caplog.records
            if record.name == "custom_components.correios"
            and record.levelno >= logging.WARNING
        ]

    get_packages.side_effect = OFFLINE
    await poll()
    await poll()
    assert _warnings() == []
    await poll(FAILURE_GRACE_PERIOD)
    await poll()
    [message] = _warnings()
    assert "Correios website: offline" in message


async def test_a_long_outage_ends_on_the_next_successful_poll(
    hass, loaded_entry, get_packages, poll
):
    get_packages.side_effect = OFFLINE
    await poll()
    await poll(FAILURE_GRACE_PERIOD)
    assert hass.states.get(IN_TRANSIT).state == STATE_UNAVAILABLE
    get_packages.side_effect = None
    await poll()
    assert hass.states.get(IN_TRANSIT).state == "2"
    get_packages.side_effect = OFFLINE
    await poll()
    assert hass.states.get(IN_TRANSIT).state == "2"


async def test_what_happened_during_an_outage_is_announced_after_it(
    hass, loaded_entry, get_packages, poll, move
):
    get_packages.side_effect = OFFLINE
    await poll()
    await poll(FAILURE_GRACE_PERIOD)
    move("Em rota")
    await poll()
    assert hass.states.get(EVENT).attributes["status"] == "Em rota"


async def test_rejected_credentials_start_reauth_at_once(
    hass, loaded_entry, get_packages, poll
):
    get_packages.side_effect = CorreiosApiClientAuthenticationError("rejected")
    await poll()
    assert hass.states.get(IN_TRANSIT).state == STATE_UNAVAILABLE
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH


async def test_the_retention_decides_which_delivered_packages_stay(
    hass, config_entry, get_packages
):
    hass.config_entries.async_update_entry(
        config_entry, options={"delivered_retention_days": 0.0}
    )
    await hass.config_entries.async_setup(config_entry.entry_id)
    coordinator = config_entry.runtime_data.coordinator
    assert coordinator.data.tracking_codes == TRACKED_CODES - {DELIVERED_CODE}


async def test_a_delivered_package_without_a_date_is_not_tracked(
    hass, loaded_entry, get_packages, packages, poll
):
    get_packages.return_value = packages | {
        DELIVERED_CODE: replace(packages[DELIVERED_CODE], last_event_at=None)
    }
    await poll()
    coordinator = loaded_entry.runtime_data.coordinator
    assert coordinator.data.tracking_codes == TRACKED_CODES - {DELIVERED_CODE}
