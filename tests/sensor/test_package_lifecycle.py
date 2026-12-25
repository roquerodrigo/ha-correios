"""O que acontece com um pacote que some da listagem do site e volta."""

from dataclasses import replace
from datetime import timedelta

import pytest
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.correios.api import CorreiosApiClientCommunicationError
from custom_components.correios.const import DOMAIN
from custom_components.correios.models import CorreiosTrackedPackages

from ..conftest import (
    ACCOUNT,
    DELIVERED_CODE,
    IN_TRANSIT_CODE,
    LONG_DELIVERED_CODE,
    SECOND_IN_TRANSIT_CODE,
    TRACKED_CODES,
)

EVENT = f"event.{ACCOUNT}_package_update"
IN_TRANSIT = f"sensor.{ACCOUNT}_packages_in_transit"
NEXT_DELIVERY = f"sensor.{ACCOUNT}_next_delivery"
RENAMED = f"sensor.{ACCOUNT}_package_{IN_TRANSIT_CODE.lower()}"


def _device(hass, tracking_code):
    [entry] = hass.config_entries.async_entries(DOMAIN)
    return dr.async_get(hass).async_get_child_device_by_identifier(
        (DOMAIN, tracking_code), entry.entry_id
    )


def _package_codes(hass) -> set[str]:
    [entry] = hass.config_entries.async_entries(DOMAIN)
    children = dr.async_child_entries_for_config_entry(
        dr.async_get(hass), entry.entry_id
    )
    return {code for child in children for _, code in child.identifiers}


@pytest.fixture
def removed_devices(hass) -> list[str]:
    """Ids dos dispositivos removidos: um que volta recupera o id e o nome."""
    removed = []

    @callback
    def _record(event):
        if event.data["action"] == "remove":
            removed.append(event.data["device_id"])

    hass.bus.async_listen(dr.EVENT_DEVICE_REGISTRY_UPDATED, _record)
    return removed


@pytest.fixture
def restart(hass, loaded_entry, get_packages, removed_devices):
    """Reinicia a integração com o site devolvendo só alguns pacotes."""

    async def _restart(listed) -> None:
        device = _device(hass, IN_TRANSIT_CODE)
        dr.async_get(hass).async_update_child_device(device.id, name_by_user="Teclado")
        get_packages.return_value = listed
        assert await hass.config_entries.async_reload(loaded_entry.entry_id)
        await hass.async_block_till_done()

    return _restart


async def test_an_empty_listing_after_a_restart_removes_nothing(
    hass, loaded_entry, removed_devices, restart
):
    entities = er.async_entries_for_config_entry(
        er.async_get(hass), loaded_entry.entry_id
    )
    before = {entity.entity_id for entity in entities}
    await restart({})
    assert removed_devices == []
    assert _package_codes(hass) == TRACKED_CODES
    assert _device(hass, IN_TRANSIT_CODE).name_by_user == "Teclado"
    entities = er.async_entries_for_config_entry(
        er.async_get(hass), loaded_entry.entry_id
    )
    assert {entity.entity_id for entity in entities} == before
    assert hass.states.get(RENAMED).state == STATE_UNAVAILABLE
    assert "restored" not in hass.states.get(RENAMED).attributes
    assert hass.states.get(IN_TRANSIT).state == STATE_UNKNOWN


async def test_a_partial_listing_after_a_restart_removes_nothing(
    hass, removed_devices, restart, packages
):
    await restart({IN_TRANSIT_CODE: packages[IN_TRANSIT_CODE]})
    assert removed_devices == []
    assert _package_codes(hass) == TRACKED_CODES
    assert hass.states.get(RENAMED).state == packages[IN_TRANSIT_CODE].status


async def test_the_next_delivery_waits_for_the_missing_packages(
    hass, restart, packages, get_packages, poll
):
    """O pacote ausente é o que chega antes."""
    await restart({IN_TRANSIT_CODE: packages[IN_TRANSIT_CODE]})
    state = hass.states.get(NEXT_DELIVERY)
    assert state.state == STATE_UNKNOWN
    assert state.attributes["tracking_code"] is None
    get_packages.return_value = packages
    await poll()
    state = hass.states.get(NEXT_DELIVERY)
    assert state.attributes["tracking_code"] == SECOND_IN_TRANSIT_CODE


async def test_packages_that_return_after_a_restart_are_not_new(
    hass, restart, packages, get_packages, poll
):
    await restart({})
    get_packages.return_value = packages
    await poll()
    assert hass.states.get(RENAMED).state == packages[IN_TRANSIT_CODE].status
    assert hass.states.get(IN_TRANSIT).state == "2"
    assert hass.states.get(EVENT).state == STATE_UNKNOWN


async def test_a_new_package_is_announced_while_others_are_missing(
    hass, restart, packages, get_packages, poll
):
    await restart({})
    code = "EE666666666BR"
    get_packages.return_value = {
        code: replace(packages[IN_TRANSIT_CODE], tracking_code=code)
    }
    await poll()
    state = hass.states.get(EVENT)
    assert state.attributes["event_type"] == "new_package"
    assert state.attributes["tracking_code"] == code


async def test_a_package_that_left_is_removed_after_the_grace_period(
    hass, removed_devices, restart, packages, poll
):
    await restart({DELIVERED_CODE: packages[DELIVERED_CODE]})
    for _ in range(3):
        await poll()
    assert removed_devices == []
    await poll()
    assert _package_codes(hass) == {DELIVERED_CODE}
    assert hass.states.get(RENAMED) is None
    assert hass.states.get(IN_TRANSIT).state == "0"


async def test_an_outage_does_not_count_as_absence(
    hass, removed_devices, restart, get_packages, poll
):
    await restart({})
    get_packages.side_effect = CorreiosApiClientCommunicationError("offline")
    for _ in range(8):
        await poll()
    get_packages.side_effect = None
    await poll()
    await poll()
    assert removed_devices == []
    assert _package_codes(hass) == TRACKED_CODES


async def test_a_package_past_the_retention_is_removed_at_once(hass, restart, packages):
    long_delivered = replace(
        packages[LONG_DELIVERED_CODE], tracking_code=DELIVERED_CODE
    )
    await restart(packages | {DELIVERED_CODE: long_delivered})
    assert _package_codes(hass) == TRACKED_CODES - {DELIVERED_CODE}


async def test_a_sensor_without_a_device_gets_the_same_grace_period(
    hass, config_entry, get_packages, poll
):
    get_packages.return_value = {}
    legacy = er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{config_entry.entry_id}_package_{IN_TRANSIT_CODE.lower()}",
        config_entry=config_entry,
        original_name="Pacote",
    )
    er.async_get(hass).async_update_entity(legacy.entity_id, name="Teclado")
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    for _ in range(4):
        assert er.async_get(hass).async_get(legacy.entity_id).name == "Teclado"
        await poll()
    assert er.async_get(hass).async_get(legacy.entity_id) is None


async def test_a_missing_package_keeps_its_last_values(
    hass, loaded_entry, packages, get_packages, poll
):
    get_packages.return_value = {}
    await poll()
    assert hass.states.get(RENAMED).state == packages[IN_TRANSIT_CODE].status
    assert hass.states.get(IN_TRANSIT).state == "2"
    get_packages.return_value = packages
    await poll()
    assert hass.states.get(EVENT).state == STATE_UNKNOWN


async def test_a_package_that_returns_after_the_grace_period_is_new(
    hass, loaded_entry, packages, get_packages, poll
):
    get_packages.return_value = {
        code: package for code, package in packages.items() if code != IN_TRANSIT_CODE
    }
    for _ in range(5):
        assert hass.states.get(RENAMED) is not None
        await poll()
    assert hass.states.get(RENAMED) is None
    get_packages.return_value = packages
    await poll()
    assert hass.states.get(RENAMED).state == packages[IN_TRANSIT_CODE].status
    assert hass.states.get(EVENT).attributes["event_type"] == "new_package"


async def test_a_missing_package_past_the_retention_is_dropped(
    hass, loaded_entry, get_packages, poll
):
    get_packages.return_value = {}
    await poll()
    await poll(timedelta(days=6))
    assert DELIVERED_CODE not in _package_codes(hass)
    assert IN_TRANSIT_CODE in _package_codes(hass)


async def test_an_unloaded_entry_no_longer_touches_the_registries(hass, loaded_entry):
    coordinator = loaded_entry.runtime_data.coordinator
    await hass.config_entries.async_unload(loaded_entry.entry_id)
    coordinator.async_set_updated_data(CorreiosTrackedPackages(packages={}))
    assert _package_codes(hass) == TRACKED_CODES
