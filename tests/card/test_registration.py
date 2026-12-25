import json
from http import HTTPStatus
from pathlib import Path

import pytest
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from custom_components.correios.api import CorreiosApiClientCommunicationError
from custom_components.correios.card import CorreiosCardRegistration, registration

CARD_URL = "/correios/correios-card.js"
OTHER_CARD_URL = "/hacsfiles/other-card/other-card.js"
SIMILAR_URL = "/correios/correios-card.json"
OTHER_CREDENTIALS = {"username": "jane.doe", "password": "test-password"}
MANIFEST = Path(registration.__file__).parent.parent / "manifest.json"


@pytest.fixture
def www(tmp_path, monkeypatch) -> Path:
    """Pasta do card trocada por uma que o teste pode editar."""
    (tmp_path / "correios-card.js").write_text("// first", encoding="utf-8")
    monkeypatch.setattr(registration, "_WWW_DIR", tmp_path)
    return tmp_path


@pytest.fixture
async def resources(hass):
    assert await async_setup_component(hass, "lovelace", {})
    collection = hass.data[LOVELACE_DATA].resources
    await collection.async_get_info()
    return collection


@pytest.fixture
async def extra_modules(hass) -> UrlManager:
    modules = hass.data.setdefault(
        DATA_EXTRA_MODULE_URL, UrlManager(lambda *_: None, [])
    )
    assert await async_setup_component(
        hass, "lovelace", {"lovelace": {"resource_mode": "yaml"}}
    )
    return modules


def _urls(resources) -> list[str]:
    return [item["url"] for item in resources.async_items()]


async def test_setup_registers_the_card_with_version_and_fingerprint(
    hass, resources, loaded_entry
):
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    [url] = _urls(resources)
    prefix, _, fingerprint = url.rpartition("-")
    assert prefix == f"{CARD_URL}?v={version}"
    assert len(fingerprint) == 8
    assert int(fingerprint, 16) >= 0


async def test_an_edited_card_gets_a_new_url_without_a_new_version(
    hass, www, resources
):
    card = CorreiosCardRegistration(hass)
    await card.async_register("1.0.0")
    [before] = _urls(resources)
    await card.async_register("1.0.0")
    assert _urls(resources) == [before]

    (www / "correios-card.js").write_text("// second", encoding="utf-8")
    await card.async_register("1.0.0")
    [after] = _urls(resources)
    assert after != before
    assert after.startswith(f"{CARD_URL}?v=1.0.0-")


async def test_a_stored_resource_is_updated_in_place(hass, resources, loaded_entry):
    [current] = resources.async_items()
    await resources.async_update_item(current["id"], {"url": f"{CARD_URL}?v=2.5.0"})

    await hass.config_entries.async_reload(loaded_entry.entry_id)
    assert resources.async_items() == [current]


async def test_other_resources_are_left_alone(hass, resources, loaded_entry):
    for url in (OTHER_CARD_URL, SIMILAR_URL):
        await resources.async_create_item({"res_type": "module", "url": url})

    await hass.config_entries.async_reload(loaded_entry.entry_id)
    assert _urls(resources)[1:] == [OTHER_CARD_URL, SIMILAR_URL]
    await hass.config_entries.async_remove(loaded_entry.entry_id)
    assert _urls(resources) == [OTHER_CARD_URL, SIMILAR_URL]


async def test_the_stored_resource_is_found_on_a_fresh_start(
    hass, hass_storage, config_entry, get_packages
):
    """A coleção ainda não foi lida do disco quando a integração inicia."""
    hass_storage["lovelace_resources"] = {
        "version": 1,
        "minor_version": 1,
        "key": "lovelace_resources",
        "data": {
            "items": [
                {"id": "stored", "type": "module", "url": f"{CARD_URL}?v=2.5.0"},
            ]
        },
    }
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    [resource] = hass.data[LOVELACE_DATA].resources.async_items()
    assert resource["id"] == "stored"
    assert resource["url"] != f"{CARD_URL}?v=2.5.0"


async def test_yaml_resources_fall_back_to_a_single_extra_module(
    hass, www, extra_modules, loaded_entry
):
    extra_modules.add(OTHER_CARD_URL)
    [before] = extra_modules.urls - {OTHER_CARD_URL}
    assert before.startswith(f"{CARD_URL}?v=")
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    assert extra_modules.urls == {OTHER_CARD_URL, before}

    (www / "correios-card.js").write_text("// second", encoding="utf-8")
    await hass.config_entries.async_reload(loaded_entry.entry_id)
    [after] = extra_modules.urls - {OTHER_CARD_URL}
    assert after != before
    assert after.startswith(f"{CARD_URL}?v=")

    assert await hass.config_entries.async_remove(loaded_entry.entry_id)


async def test_the_card_is_served_while_the_website_is_offline(
    hass, hass_client_no_auth, resources, config_entry, get_packages
):
    get_packages.side_effect = CorreiosApiClientCommunicationError("offline")
    await hass.config_entries.async_setup(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    [url] = _urls(resources)
    client = await hass_client_no_auth()
    assert (await client.get(url)).status == HTTPStatus.OK


async def test_two_accounts_that_start_together_share_the_card(
    hass, config_entry, get_packages
):
    """A coleção de recursos ainda não foi lida do disco."""
    MockConfigEntry(
        domain="correios", data=OTHER_CREDENTIALS, unique_id="jane_doe"
    ).add_to_hass(hass)
    assert await async_setup_component(hass, "correios", {})
    await hass.async_block_till_done()
    entries = hass.config_entries.async_entries("correios")
    assert [entry.state for entry in entries] == [ConfigEntryState.LOADED] * 2
    assert len(_urls(hass.data[LOVELACE_DATA].resources)) == 1


async def test_removing_the_card_without_lovelace_does_nothing(hass):
    await CorreiosCardRegistration(hass).async_remove()
    assert LOVELACE_DATA not in hass.data


async def test_the_card_stays_while_another_account_remains(
    hass, resources, loaded_entry
):
    other = MockConfigEntry(
        domain="correios", data=OTHER_CREDENTIALS, unique_id="jane_doe"
    )
    other.add_to_hass(hass)
    await hass.config_entries.async_remove(loaded_entry.entry_id)
    assert len(_urls(resources)) == 1
    await hass.config_entries.async_remove(other.entry_id)
    assert _urls(resources) == []
