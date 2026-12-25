from datetime import timedelta

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pytest_homeassistant.common import MockConfigEntry

from custom_components.correios import async_remove_config_entry_device
from custom_components.correios.api import (
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientCommunicationError,
)
from custom_components.correios.const import DEFAULT_SCAN_INTERVAL_SECONDS, DOMAIN

from .conftest import IN_TRANSIT_CODE


async def test_unload_and_reload(hass, loaded_entry):
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert await hass.config_entries.async_setup(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.LOADED


async def test_each_account_has_its_own_cookies(hass, loaded_entry):
    other = MockConfigEntry(
        domain=DOMAIN,
        data={"username": "jane.doe", "password": "test-password"},
        unique_id="jane_doe",
    )
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    sessions = [
        async_get_clientsession(hass),
        *(
            entry.runtime_data.coordinator._client._session
            for entry in (loaded_entry, other)
        ),
    ]
    assert len({id(session.cookie_jar) for session in sessions}) == len(sessions)


async def test_setup_retries_when_the_website_is_unreachable(
    hass, config_entry, get_packages
):
    get_packages.side_effect = CorreiosApiClientCommunicationError("offline")
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    assert config_entry.error_reason_translation_key == "update_failed"
    assert config_entry.error_reason_translation_placeholders == {"error": "offline"}


async def test_setup_starts_reauth_when_the_credentials_are_rejected(
    hass, config_entry, get_packages
):
    get_packages.side_effect = CorreiosApiClientAuthenticationError("rejected")
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    assert config_entry.error_reason_translation_key == "invalid_auth"
    [flow] = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH


@pytest.mark.parametrize(
    ("options", "seconds"),
    [({}, DEFAULT_SCAN_INTERVAL_SECONDS), ({"scan_interval": 600.0}, 600)],
)
async def test_polling_interval(hass, config_entry, get_packages, options, seconds):
    hass.config_entries.async_update_entry(config_entry, options=options)
    await hass.config_entries.async_setup(config_entry.entry_id)
    coordinator = config_entry.runtime_data.coordinator
    assert coordinator.update_interval == timedelta(seconds=seconds)


@pytest.mark.parametrize("is_loaded", [True, False])
async def test_the_account_device_cannot_be_removed(hass, loaded_entry, is_loaded):
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, loaded_entry.entry_id), loaded_entry.entry_id
    )
    if not is_loaded:
        await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert not await async_remove_config_entry_device(hass, loaded_entry, device)


async def test_a_tracked_package_can_only_be_removed_when_unloaded(hass, loaded_entry):
    device = dr.async_get(hass).async_get_child_device_by_identifier(
        (DOMAIN, IN_TRANSIT_CODE), loaded_entry.entry_id
    )
    assert not await async_remove_config_entry_device(hass, loaded_entry, device)
    await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert await async_remove_config_entry_device(hass, loaded_entry, device)


async def test_a_stale_device_can_be_removed(hass, loaded_entry):
    stale = dr.async_get(hass).async_get_or_create(
        config_entry_id=loaded_entry.entry_id,
        identifiers={(DOMAIN, "device-that-went-away")},
    )
    assert await async_remove_config_entry_device(hass, loaded_entry, stale)
