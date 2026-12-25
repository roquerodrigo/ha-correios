import re
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import callback
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import parse_yaml
from pytest_homeassistant.common import async_mock_service

from custom_components.correios.api import CorreiosApiClientCommunicationError

from ..conftest import ACCOUNT, IN_TRANSIT_CODE, SECOND_IN_TRANSIT_CODE

if TYPE_CHECKING:
    from collections.abc import Generator

README = Path(__file__).parents[2] / "README.md"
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


@pytest.fixture
def outage(get_packages, poll):
    """Deixa o site fora do ar por mais tempo que a tolerância."""

    async def _outage() -> None:
        get_packages.side_effect = CorreiosApiClientCommunicationError("offline")
        await poll()
        await poll(timedelta(hours=2))

    return _outage


async def test_the_recovery_is_written_before_the_event(
    hass, loaded_entry, poll, move, outage
):
    move("Em rota")
    await poll()
    before = hass.states.get(EVENT).state
    await outage()
    seen = []

    @callback
    def _record(event):
        if event.data["entity_id"] == EVENT:
            seen.append((event.data["old_state"].state, event.data["new_state"].state))

    hass.bus.async_listen("state_changed", _record)
    move("Saiu para entrega")
    await poll()
    after = hass.states.get(EVENT).state
    assert seen == [(STATE_UNAVAILABLE, before), (before, after)]
    assert after not in (before, STATE_UNKNOWN)


@pytest.fixture
def no_blueprints() -> Generator:
    """Impede que a automação copie os blueprints padrão para o disco."""
    with patch(
        "homeassistant.components.blueprint.models.DomainBlueprints.async_populate"
    ):
        yield


@pytest.mark.usefixtures("no_blueprints")
async def test_the_automation_of_the_readme_runs_once_per_change(
    hass, config_entry, poll, move, outage
):
    [example] = re.findall(
        r"```yaml\n(automation:.*?)```", README.read_text(encoding="utf-8"), re.DOTALL
    )
    calls = async_mock_service(hass, "notify", "notify")
    assert await async_setup_component(hass, "automation", parse_yaml(example))
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    await outage()
    assert calls == []
    move("Em rota")
    await poll()
    assert [call.data["message"] for call in calls] == ["Em rota (Valinhos - SP)"]
    await outage()
    await hass.config_entries.async_reload(config_entry.entry_id)
    move("Em rota")
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert len(calls) == 1
