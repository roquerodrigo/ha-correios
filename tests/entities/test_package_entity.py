from homeassistant.const import STATE_UNAVAILABLE

from custom_components.correios.sensor import PACKAGE_SENSOR_CLASSES

from ..conftest import IN_TRANSIT_CODE


async def test_a_package_that_is_not_tracked_is_unavailable(hass, loaded_entry):
    coordinator = loaded_entry.runtime_data.coordinator
    for sensor_class in PACKAGE_SENSOR_CLASSES:
        sensor = sensor_class(coordinator, "ZZ999999999BR")
        assert sensor.available is False
        assert sensor_class(coordinator, IN_TRANSIT_CODE).available is True


async def test_every_entity_is_unavailable_after_the_unload(hass, loaded_entry):
    await hass.config_entries.async_unload(loaded_entry.entry_id)
    states = hass.states.async_all(("sensor", "event"))
    assert {state.state for state in states} == {STATE_UNAVAILABLE}
