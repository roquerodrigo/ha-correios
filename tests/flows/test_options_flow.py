from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType


async def test_the_form_starts_with_the_defaults(hass, loaded_entry):
    result = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["data_schema"]({}) == {
        "scan_interval": 900,
        "delivered_retention_days": 7,
    }


async def test_the_form_starts_with_the_stored_options(hass, loaded_entry):
    stored = {"scan_interval": 1200.0, "delivered_retention_days": 30.0}
    hass.config_entries.async_update_entry(loaded_entry, options=stored)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    assert result["data_schema"]({}) == stored


async def test_new_options_reload_the_entry_once(hass, loaded_entry, get_packages):
    flow = await hass.config_entries.options.async_init(loaded_entry.entry_id)
    get_packages.reset_mock()
    options = {"scan_interval": 600, "delivered_retention_days": 0}
    result = await hass.config_entries.options.async_configure(flow["flow_id"], options)
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert loaded_entry.options == options
    assert loaded_entry.state is ConfigEntryState.LOADED
    assert loaded_entry.runtime_data.coordinator.update_interval.total_seconds() == 600
    get_packages.assert_awaited_once()
