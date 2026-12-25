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
