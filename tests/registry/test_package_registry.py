import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.correios.const import DOMAIN
from custom_components.correios.registry import CorreiosPackageRegistry

from ..conftest import DELIVERED_CODE, TRACKED_CODES

LEGACY_CODE = "ZZ999999999BR"


@pytest.fixture
def legacy_sensor(hass, loaded_entry) -> er.RegistryEntry:
    """Sensor de uma versão que não criava um subdispositivo por pacote."""
    return er.async_get(hass).async_get_or_create(
        "sensor",
        DOMAIN,
        f"{loaded_entry.entry_id}_package_{LEGACY_CODE.lower()}",
        config_entry=loaded_entry,
        device_id=loaded_entry.runtime_data.account_device_id,
    )


def _package_codes(hass, entry) -> set[str]:
    children = dr.async_child_entries_for_config_entry(
        dr.async_get(hass), entry.entry_id
    )
    return {code for child in children for _, code in child.identifiers}


async def test_every_registered_package_is_known(hass, loaded_entry, legacy_sensor):
    registry = CorreiosPackageRegistry(hass, loaded_entry)
    assert registry.tracking_codes == TRACKED_CODES | {LEGACY_CODE}


async def test_only_the_tracked_packages_stay(hass, loaded_entry, legacy_sensor):
    entities = er.async_get(hass)
    before = len(er.async_entries_for_config_entry(entities, loaded_entry.entry_id))
    CorreiosPackageRegistry(hass, loaded_entry).remove_untracked(
        TRACKED_CODES - {DELIVERED_CODE}
    )
    await hass.async_block_till_done()
    assert _package_codes(hass, loaded_entry) == TRACKED_CODES - {DELIVERED_CODE}
    after = er.async_entries_for_config_entry(entities, loaded_entry.entry_id)
    assert len(after) == before - len({"status", "delivery", "code"}) - 1
    assert entities.async_get(legacy_sensor.entity_id) is None


async def test_a_tracked_sensor_without_a_device_stays(
    hass, loaded_entry, legacy_sensor
):
    CorreiosPackageRegistry(hass, loaded_entry).remove_untracked({LEGACY_CODE})
    assert er.async_get(hass).async_get(legacy_sensor.entity_id) is not None
