from dataclasses import replace

from homeassistant.const import STATE_UNKNOWN, EntityCategory
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from ..conftest import (
    ACCOUNT,
    DELIVERED_CODE,
    IN_TRANSIT_CODE,
    LONG_DELIVERED_CODE,
    SENT_CODE,
)


def _sensor(tracking_code: str, suffix: str = "") -> str:
    return f"sensor.{ACCOUNT}_package_{tracking_code.lower()}{suffix}"


async def test_status_and_attributes(hass, loaded_entry):
    state = hass.states.get(_sensor(IN_TRANSIT_CODE))
    assert state.state == "Objeto em transferência - por favor aguarde"
    assert state.attributes["direction"] == "received"
    assert state.attributes["delivered"] is False
    assert state.attributes["location"] == "Valinhos - SP"
    latest, first = state.attributes["events"]
    assert latest["destination"] == "Sao Paulo - SP"
    assert first["destination"] is None


async def test_the_history_is_not_recorded(hass, loaded_entry):
    state = hass.states.get(_sensor(IN_TRANSIT_CODE))
    assert "events" in state.state_info["unrecorded_attributes"]


async def test_a_long_status_fits_in_the_state(
    hass, loaded_entry, get_packages, packages, poll
):
    get_packages.return_value = packages | {
        IN_TRANSIT_CODE: replace(packages[IN_TRANSIT_CODE], status="x" * 300)
    }
    await poll()
    assert hass.states.get(_sensor(IN_TRANSIT_CODE)).state == "x" * 255


async def test_expected_delivery(hass, loaded_entry):
    state = hass.states.get(_sensor(IN_TRANSIT_CODE, "_expected_delivery"))
    assert dt_util.parse_datetime(state.state) == dt_util.start_of_local_day(
        dt_util.parse_date("2026-09-25")
    )
    state = hass.states.get(_sensor(SENT_CODE, "_expected_delivery"))
    assert state.state == STATE_UNKNOWN


async def test_tracking_code(hass, loaded_entry):
    entity_id = _sensor(IN_TRANSIT_CODE, "_tracking_number")
    assert hass.states.get(entity_id).state == IN_TRANSIT_CODE
    entity = er.async_get(hass).async_get(entity_id)
    assert entity.entity_category is EntityCategory.DIAGNOSTIC


async def test_a_package_delivered_long_ago_has_no_sensor(hass, loaded_entry):
    assert hass.states.get(_sensor(DELIVERED_CODE)) is not None
    assert hass.states.get(_sensor(LONG_DELIVERED_CODE)) is None


async def test_a_new_package_gets_its_sensors(
    hass, loaded_entry, get_packages, packages, poll
):
    code = "EE666666666BR"
    get_packages.return_value = packages | {
        code: replace(packages[IN_TRANSIT_CODE], tracking_code=code)
    }
    await poll()
    for suffix in ("", "_expected_delivery", "_tracking_number"):
        assert hass.states.get(_sensor(code, suffix)) is not None
