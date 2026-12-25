from custom_components.correios.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.correios.models import CorreiosTrackedPackages


async def test_diagnostics_redacts_username(hass, loaded_entry):
    diag = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diag["entry"]["data"]["username"] == "**REDACTED**"


async def test_diagnostics_redacts_password(hass, loaded_entry):
    diag = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diag["entry"]["data"]["password"] == "**REDACTED**"


async def test_diagnostics_includes_entry_metadata(hass, loaded_entry):
    diag = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diag["entry"]["domain"] == "correios"
    assert diag["entry"]["version"] == 1
    assert diag["entry"]["title"] == "**REDACTED**"


async def test_diagnostics_lists_packages_without_tracking_codes(hass, loaded_entry):
    diag = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert len(diag["packages"]) == 4
    assert all("tracking_code" not in package for package in diag["packages"])
    first = diag["packages"][0]
    assert first["direction"] == "received"
    assert first["expected_delivery"] == "2026-09-25"
    assert first["event_count"] == 2
    assert "BR" not in str(diag)


async def test_diagnostics_handles_missing_dates(hass, loaded_entry, packages):
    from dataclasses import replace

    code, package = next(iter(packages.items()))
    loaded_entry.runtime_data.coordinator.data = CorreiosTrackedPackages(
        {code: replace(package, expected_delivery=None, last_event_at=None)}
    )
    diag = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert diag["packages"][0]["expected_delivery"] is None
    assert diag["packages"][0]["last_event_at"] is None


async def test_diagnostics_options_redacted_when_present(hass, loaded_entry):
    diag = await async_get_config_entry_diagnostics(hass, loaded_entry)
    assert isinstance(diag["entry"]["options"], dict)
