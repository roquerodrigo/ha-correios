from datetime import date

from homeassistant.const import STATE_UNKNOWN
from homeassistant.util import dt as dt_util

from ..conftest import ACCOUNT, IN_TRANSIT_CODE, SECOND_IN_TRANSIT_CODE, SENT_CODE

IN_TRANSIT = f"sensor.{ACCOUNT}_packages_in_transit"
SENT = f"sensor.{ACCOUNT}_sent_packages_in_transit"
NEXT_DELIVERY = f"sensor.{ACCOUNT}_next_delivery"


async def test_each_direction_is_counted_apart(hass, loaded_entry):
    received = hass.states.get(IN_TRANSIT)
    assert received.state == "2"
    assert received.attributes["tracking_codes"] == [
        IN_TRANSIT_CODE,
        SECOND_IN_TRANSIT_CODE,
    ]
    sent = hass.states.get(SENT)
    assert sent.state == "1"
    assert sent.attributes["tracking_codes"] == [SENT_CODE]


async def test_next_delivery_is_the_earliest_date(hass, loaded_entry):
    state = hass.states.get(NEXT_DELIVERY)
    midnight = dt_util.start_of_local_day(date(2026, 9, 20))
    assert dt_util.parse_datetime(state.state) == midnight
    assert state.attributes["tracking_code"] == SECOND_IN_TRANSIT_CODE
    assert state.attributes["expected_delivery"] == "2026-09-20"


async def test_an_account_without_packages(hass, config_entry, get_packages):
    get_packages.return_value = {}
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(IN_TRANSIT).state == "0"
    assert hass.states.get(SENT).state == "0"
    state = hass.states.get(NEXT_DELIVERY)
    assert state.state == STATE_UNKNOWN
    assert state.attributes["tracking_code"] is None
    assert state.attributes["expected_delivery"] is None
