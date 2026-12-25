import json
from dataclasses import replace

from custom_components.correios.api import CorreiosApiClientCommunicationError
from custom_components.correios.diagnostics import async_get_config_entry_diagnostics

from .conftest import CREDENTIALS, IN_TRANSIT_CODE, TITLE, TRACKED_CODES


async def test_diagnostics_describe_the_packages(hass, loaded_entry, packages):
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["entry"]["domain"] == "correios"
    assert diagnostics["entry"]["version"] == 1
    assert diagnostics["unconfirmed_packages"] == 0
    assert len(diagnostics["packages"]) == len(TRACKED_CODES)
    assert diagnostics["packages"][0] == {
        "direction": "received",
        "delivered": False,
        "delayed": False,
        "status": "Objeto em transferência - por favor aguarde",
        "category": "PACKET STANDARD IMPORTAÇÃO",
        "expected_delivery": "2026-09-25",
        "last_event_at": packages[IN_TRANSIT_CODE].last_event_at.isoformat(),
        "event_count": 2,
    }


async def test_diagnostics_hold_nothing_that_identifies_a_person_or_a_parcel(
    hass, loaded_entry, packages, get_packages, poll
):
    get_packages.return_value = {
        code: replace(package, status_detail="Endereço: Rua Exemplo, 1")
        for code, package in packages.items()
    }
    await poll()
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    dump = json.dumps(diagnostics, ensure_ascii=False)
    package = packages[IN_TRANSIT_CODE]
    identifiers = {
        *CREDENTIALS.values(),
        *TRACKED_CODES,
        TITLE,
        "Rua Exemplo",
        "Valinhos",
        "Sao Paulo",
        package.unit,
        package.destination_unit,
    }
    assert not [value for value in identifiers if value.lower() in dump.lower()]


async def test_diagnostics_count_the_packages_the_website_has_not_listed(
    hass, loaded_entry, get_packages
):
    get_packages.return_value = {}
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diagnostics["packages"] == []
    assert diagnostics["unconfirmed_packages"] == len(TRACKED_CODES)


async def test_diagnostics_of_an_entry_that_failed_to_load(
    hass, config_entry, get_packages
):
    get_packages.side_effect = CorreiosApiClientCommunicationError("offline")
    await hass.config_entries.async_setup(config_entry.entry_id)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert diagnostics["packages"] is None
    assert diagnostics["unconfirmed_packages"] is None
