from dataclasses import replace

from homeassistant.core import callback

from ..conftest import ACCOUNT, IN_TRANSIT_CODE, SECOND_IN_TRANSIT_CODE

EVENT = f"event.{ACCOUNT}_package_update"


async def test_nothing_is_announced_on_setup(hass, loaded_entry):
    assert hass.states.get(EVENT).state == "unknown"


async def test_a_refresh_without_changes_stays_silent(
    hass, loaded_entry, get_packages, packages, poll
):
    get_packages.return_value = dict(packages)
    await poll()
    assert hass.states.get(EVENT).state == "unknown"


async def test_every_change_of_a_refresh_is_written(
    hass, loaded_entry, get_packages, packages, poll
):
    get_packages.return_value = packages | {
        IN_TRANSIT_CODE: replace(packages[IN_TRANSIT_CODE], status="Em rota"),
        SECOND_IN_TRANSIT_CODE: replace(
            packages[SECOND_IN_TRANSIT_CODE], delivered=True, expected_delivery=None
        ),
    }
    seen = []

    @callback
    def _record(event):
        if event.data["entity_id"] == EVENT:
            attributes = event.data["new_state"].attributes
            seen.append(
                (
                    attributes["event_type"],
                    attributes["tracking_code"],
                    attributes["expected_delivery"],
                )
            )

    hass.bus.async_listen("state_changed", _record)
    await poll()
    assert seen == [
        ("status_changed", IN_TRANSIT_CODE, "2026-09-25"),
        ("delivered", SECOND_IN_TRANSIT_CODE, None),
    ]
