"""
Contrato com as instalações existentes.

Nada aqui pode mudar sem uma migração: são identificadores guardados nos registros
do Home Assistant, atributos lidos por automações e pelo card, e a URL guardada nos
dashboards.
"""

from http import HTTPStatus

import pytest
from homeassistant.components.lovelace import LOVELACE_DATA
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant.common import MockConfigEntry

from .conftest import raw_event, raw_package

PACKAGES_URL = "https://rastreamento.correios.com.br/app/rastrocpfcnpj.php"
CODE = "AA111111111BR"
SENT_CODE = "DD555555555BR"
DATA = {"username": "123.456.789-09", "password": "test-password"}
OPTIONS = {"scan_interval": 900.0, "delivered_retention_days": 30.0}
STORED_CARD_URL = "/correios/correios-card.js?v=1.3.2-0a1b2c3d"
ACCOUNT = "correios_456_789"
RENAMED_PACKAGE_SENSOR = "sensor.teclado"
PACKAGE_SENSOR = f"sensor.{ACCOUNT}_package_{SENT_CODE.lower()}"
ATTRIBUTION = {"attribution": "Data provided by Correios"}


@pytest.fixture
async def existing_entry(hass, aioclient_mock, freezer):
    """Entry de uma versão anterior, com um pacote renomeado pelo usuário."""
    freezer.move_to("2026-09-18 15:00:00+00:00")
    package = raw_package(CODE)
    package["objeto"]["eventos"] = [
        raw_event("Objeto em transferência", 0.5, destination=True)
    ]
    aioclient_mock.get(
        PACKAGES_URL,
        json={
            "enviadoParaVoce": {"transito": [package], "entregue": []},
            "enviadoPorVoce": {
                "transito": [raw_package(SENT_CODE, expected_delivery="")],
                "entregue": [],
            },
        },
    )
    assert await async_setup_component(hass, "lovelace", {})
    resources = hass.data[LOVELACE_DATA].resources
    await resources.async_get_info()
    await resources.async_create_item({"res_type": "module", "url": STORED_CARD_URL})

    entry = MockConfigEntry(
        domain="correios",
        title="***.456.789-**",
        data=DATA,
        options=OPTIONS,
        unique_id="123_456_789_09",
        version=1,
    )
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    account = devices.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("correios", entry.entry_id)}
    )
    device = devices.async_get_or_create_child(
        config_entry_id=entry.entry_id,
        identifiers={("correios", CODE)},
        parent_device_id=account.id,
    )
    devices.async_update_child_device(device.id, name_by_user="Teclado")
    er.async_get(hass).async_get_or_create(
        "sensor",
        "correios",
        f"{entry.entry_id}_package_{CODE.lower()}",
        config_entry=entry,
        device_id=device.id,
        suggested_object_id="teclado",
    )

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_the_entry_still_loads(existing_entry):
    assert existing_entry.state is ConfigEntryState.LOADED
    assert existing_entry.version == 1
    assert existing_entry.unique_id == "123_456_789_09"
    assert existing_entry.data == DATA
    assert existing_entry.options == OPTIONS


async def test_entities_keep_their_identity(hass, existing_entry):
    entities = er.async_entries_for_config_entry(
        er.async_get(hass), existing_entry.entry_id
    )
    entry_id = existing_entry.entry_id
    package = f"{entry_id}_package_{CODE.lower()}"
    sent = f"{entry_id}_package_{SENT_CODE.lower()}"
    assert {
        (entity.entity_id, entity.unique_id, entity.translation_key)
        for entity in entities
    } == {
        (
            f"event.{ACCOUNT}_package_update",
            f"{entry_id}_package_update",
            "package_update",
        ),
        (
            f"sensor.{ACCOUNT}_packages_in_transit",
            f"{entry_id}_packages_in_transit",
            "packages_in_transit",
        ),
        (
            f"sensor.{ACCOUNT}_sent_packages_in_transit",
            f"{entry_id}_sent_packages_in_transit",
            "sent_packages_in_transit",
        ),
        (
            f"sensor.{ACCOUNT}_next_delivery",
            f"{entry_id}_next_delivery",
            "next_delivery",
        ),
        (RENAMED_PACKAGE_SENSOR, package, "package"),
        (
            f"sensor.{ACCOUNT}_teclado_expected_delivery",
            f"{package}_expected_delivery",
            "package_expected_delivery",
        ),
        (
            f"sensor.{ACCOUNT}_teclado_tracking_number",
            f"{package}_tracking_code",
            "package_tracking_code",
        ),
        (PACKAGE_SENSOR, sent, "package"),
        (
            f"{PACKAGE_SENSOR}_expected_delivery",
            f"{sent}_expected_delivery",
            "package_expected_delivery",
        ),
        (
            f"{PACKAGE_SENSOR}_tracking_number",
            f"{sent}_tracking_code",
            "package_tracking_code",
        ),
    }


async def test_devices_keep_their_identity(hass, existing_entry):
    registry = dr.async_get(hass)
    entry_id = existing_entry.entry_id
    [account] = dr.async_entries_for_config_entry(registry, entry_id)
    assert account.identifiers == {("correios", entry_id)}
    assert account.name == "Correios ***.456.789-**"
    assert account.manufacturer == "Correios"
    children = dr.async_child_entries_for_config_entry(registry, entry_id)
    assert {
        (*child.identifiers, child.parent_device_id, child.name, child.name_by_user)
        for child in children
    } == {
        (("correios", CODE), account.id, f"Package {CODE}", "Teclado"),
        (("correios", SENT_CODE), account.id, f"Package {SENT_CODE}", None),
    }


@pytest.mark.parametrize(
    ("entity_id", "value", "attributes"),
    [
        (
            f"sensor.{ACCOUNT}_packages_in_transit",
            "1",
            {
                "friendly_name": "Correios ***.456.789-** Packages in transit",
                "icon": "mdi:truck-delivery",
                "state_class": "measurement",
                "tracking_codes": [CODE],
            },
        ),
        (
            f"sensor.{ACCOUNT}_sent_packages_in_transit",
            "1",
            {
                "friendly_name": "Correios ***.456.789-** Sent packages in transit",
                "icon": "mdi:truck-fast-outline",
                "state_class": "measurement",
                "tracking_codes": [SENT_CODE],
            },
        ),
        (
            f"sensor.{ACCOUNT}_next_delivery",
            "2026-09-25T07:00:00+00:00",
            {
                "device_class": "timestamp",
                "expected_delivery": "2026-09-25",
                "friendly_name": "Correios ***.456.789-** Next delivery",
                "icon": "mdi:calendar-clock",
                "tracking_code": CODE,
            },
        ),
        (
            RENAMED_PACKAGE_SENSOR,
            "Objeto em transferência - por favor aguarde",
            {
                "category": "PACKET STANDARD IMPORTAÇÃO",
                "delayed": False,
                "delivered": False,
                "destination": "Sao Paulo - SP",
                "destination_unit": "Unidade de Tratamento",
                "detail": None,
                "direction": "received",
                "events": [
                    {
                        "description": "Objeto em transferência",
                        "destination": "Sao Paulo - SP",
                        "destination_unit": "Unidade de Tratamento",
                        "detail": None,
                        "location": "Valinhos - SP",
                        "occurred_at": "2026-09-18T00:00:00-03:00",
                        "unit": "Unidade de Logística Integrada",
                    }
                ],
                "expected_delivery": "2026-09-25",
                "friendly_name": "Teclado",
                "icon": "mdi:package-variant-closed",
                "last_event_at": "2026-09-18T00:00:00-03:00",
                "location": "Valinhos - SP",
                "tracking_code": CODE,
                "unit": "Unidade de Logística Integrada",
            },
        ),
        (
            f"{PACKAGE_SENSOR}_expected_delivery",
            "unknown",
            {
                "device_class": "timestamp",
                "friendly_name": f"Package {SENT_CODE} Expected delivery",
                "icon": "mdi:calendar-clock",
            },
        ),
        (
            f"{PACKAGE_SENSOR}_tracking_number",
            SENT_CODE,
            {
                "friendly_name": f"Package {SENT_CODE} Tracking number",
                "icon": "mdi:barcode",
            },
        ),
    ],
)
async def test_state_and_attributes(hass, existing_entry, entity_id, value, attributes):
    state = hass.states.get(entity_id)
    assert state.state == value
    assert state.attributes == ATTRIBUTION | attributes


async def test_the_event_keeps_its_attributes(hass, existing_entry, aioclient_mock):
    aioclient_mock.clear_requests()
    delivered = raw_package(
        CODE, description="Objeto entregue ao destinatário", days_ago=0
    )
    aioclient_mock.get(
        PACKAGES_URL, json={"enviadoParaVoce": {"entregue": [delivered]}}
    )
    await existing_entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(f"event.{ACCOUNT}_package_update").attributes == {
        **ATTRIBUTION,
        "destination": "Sao Paulo - SP",
        "destination_unit": "Unidade de Tratamento",
        "detail": None,
        "direction": "received",
        "event_type": "delivered",
        "event_types": ["new_package", "status_changed", "delivered"],
        "expected_delivery": "2026-09-25",
        "friendly_name": "Correios ***.456.789-** Package update",
        "icon": "mdi:package-variant",
        "location": "Valinhos - SP",
        "status": "Objeto entregue ao destinatário",
        "tracking_code": CODE,
        "unit": "Unidade de Logística Integrada",
    }


async def test_the_stored_card_resource_is_reused(hass, existing_entry):
    [resource] = hass.data[LOVELACE_DATA].resources.async_items()
    assert resource["type"] == "module"
    assert resource["url"].startswith("/correios/correios-card.js?v=")
    assert resource["url"] != STORED_CARD_URL


async def test_the_card_keeps_its_url_and_type(hass_client_no_auth, existing_entry):
    client = await hass_client_no_auth()
    response = await client.get("/correios/correios-card.js")
    assert response.status == HTTPStatus.OK
    assert 'const CARD_TYPE = "correios-card";' in await response.text()
