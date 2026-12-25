from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntryType

from custom_components.correios.const import DOMAIN

from ..conftest import ACCOUNT, DELIVERED_CODE, IN_TRANSIT_CODE, TITLE, TRACKED_CODES


def _account(hass, entry):
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )


def _package(hass, entry, tracking_code):
    return dr.async_get(hass).async_get_child_device_by_identifier(
        (DOMAIN, tracking_code), entry.entry_id
    )


async def test_the_account_device(hass, loaded_entry):
    account = _account(hass, loaded_entry)
    assert account.id == loaded_entry.runtime_data.account_device_id
    assert account.name == f"Correios {TITLE}"
    assert account.manufacturer == "Correios"
    assert account.entry_type is DeviceEntryType.SERVICE


async def test_each_package_is_a_child_of_the_account(hass, loaded_entry):
    account = _account(hass, loaded_entry)
    children = dr.async_entries_for_parent_device(dr.async_get(hass), account.id)
    assert {(*child.identifiers, child.name) for child in children} == {
        ((DOMAIN, code), f"Package {code}") for code in TRACKED_CODES
    }


async def test_the_three_sensors_of_a_package_share_its_device(hass, loaded_entry):
    device = _package(hass, loaded_entry, IN_TRANSIT_CODE)
    prefix = f"{loaded_entry.entry_id}_package_{IN_TRANSIT_CODE.lower()}"
    assert {
        entity.unique_id
        for entity in er.async_entries_for_device(er.async_get(hass), device.id)
    } == {prefix, f"{prefix}_expected_delivery", f"{prefix}_tracking_code"}


async def test_a_sensor_of_an_older_version_moves_to_the_package_device(
    hass, config_entry, get_packages
):
    account = dr.async_get(hass).async_get_or_create(
        config_entry_id=config_entry.entry_id,
        identifiers={(DOMAIN, config_entry.entry_id)},
    )
    registry = er.async_get(hass)
    legacy = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{config_entry.entry_id}_package_{DELIVERED_CODE.lower()}",
        config_entry=config_entry,
        device_id=account.id,
        suggested_object_id=f"{ACCOUNT}_legacy",
    )

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    moved = registry.async_get(legacy.entity_id)
    assert moved.device_id == _package(hass, config_entry, DELIVERED_CODE).id
    assert hass.states.get(legacy.entity_id).state == "Objeto entregue ao destinatário"
