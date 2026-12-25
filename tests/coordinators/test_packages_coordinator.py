from datetime import timedelta

from pytest_homeassistant.common import async_fire_time_changed

from custom_components.correios.api import (
    CorreiosApiClient,
    CorreiosApiClientCommunicationError,
)
from custom_components.correios.coordinators import CorreiosPackagesCoordinator

from ..conftest import (
    ACCOUNT,
)

IN_TRANSIT = f"sensor.{ACCOUNT}_packages_in_transit"
OFFLINE = CorreiosApiClientCommunicationError("offline")


def _coordinator(hass, entry, client=None, retention_days=7):
    return CorreiosPackagesCoordinator(
        hass=hass,
        config_entry=entry,
        client=client or CorreiosApiClient("jane.doe", "test-password", None),
        scan_interval=timedelta(minutes=15),
        delivered_retention=timedelta(days=retention_days),
    )


async def test_it_belongs_to_the_entry(hass, config_entry):
    assert _coordinator(hass, config_entry).config_entry is config_entry


async def test_the_entry_polls_on_its_interval(
    hass, freezer, loaded_entry, get_packages
):
    get_packages.reset_mock()
    freezer.tick(loaded_entry.runtime_data.coordinator.update_interval * 1.1)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    get_packages.assert_awaited_once()
