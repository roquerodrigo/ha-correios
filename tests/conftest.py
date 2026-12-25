from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry

from custom_components.correios.api.parsers import parse_packages
from custom_components.correios.const import DOMAIN

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

    from custom_components.correios.models import CorreiosPackages


IN_TRANSIT_CODE = "AA111111111BR"
SECOND_IN_TRANSIT_CODE = "AA444444444BR"
DELIVERED_CODE = "BB222222222BR"
LONG_DELIVERED_CODE = "CC333333333BR"
SENT_CODE = "DD555555555BR"
TRACKED_CODES = {IN_TRANSIT_CODE, SECOND_IN_TRANSIT_CODE, DELIVERED_CODE, SENT_CODE}
CREDENTIALS = {"username": "123.456.789-09", "password": "test-password"}
TITLE = "***.456.789-**"
UNIQUE_ID = "123_456_789_09"
ACCOUNT = "correios_456_789"


def raw_timestamp(days_ago: float) -> dict:
    moment = dt_util.now(dt_util.get_time_zone("America/Sao_Paulo")) - timedelta(
        days=days_ago
    )
    return {
        "date": moment.strftime("%Y-%m-%d %H:%M:%S.000000"),
        "timezone_type": 3,
        "timezone": "America/Sao_Paulo",
    }


def raw_event(description: str, days_ago: float, *, destination: bool = False) -> dict:
    unit = {
        "nome": "",
        "tipo": "Unidade de Logística Integrada",
        "endereco": {"cidade": "Valinhos", "uf": "SP"},
    }
    return {
        "codigo": "RO",
        "tipo": "01",
        "dtHrCriado": raw_timestamp(days_ago),
        "descricao": description,
        "detalhe": "",
        "unidade": unit,
        "unidadeDestino": {
            "nome": "",
            "tipo": "Unidade de Tratamento",
            "endereco": {"cidade": "Sao Paulo", "uf": "SP"},
        }
        if destination
        else None,
    }


def raw_package(
    tracking_code: str,
    description: str = "Objeto em transferência - por favor aguarde",
    days_ago: float = 0.5,
    expected_delivery: str = "25/09/2026",
    *,
    delayed: bool = False,
) -> dict:
    return {
        "data_prevista": expected_delivery,
        "cod_objeto": tracking_code,
        "uf": "SP",
        "cidade": "Valinhos",
        "data_evento": raw_timestamp(days_ago),
        "codEvento": "RO",
        "tipoEvento": "01",
        "descricao": description,
        "detalhe": "",
        "objeto": {
            "codObjeto": tracking_code,
            "tipoPostal": {"sigla": "AA", "categoria": "PACKET STANDARD IMPORTAÇÃO"},
            "eventos": [
                raw_event(description, days_ago, destination=True),
                raw_event("Objeto postado", days_ago + 3),
            ],
            "atrasado": delayed,
        },
    }


def build_raw_payload() -> dict:
    return {
        "enviadoParaVoce": {
            "transito": [
                raw_package(IN_TRANSIT_CODE),
                raw_package(SECOND_IN_TRANSIT_CODE, expected_delivery="20/09/2026"),
            ],
            "entregue": [
                raw_package(
                    DELIVERED_CODE,
                    description="Objeto entregue ao destinatário",
                    days_ago=2,
                ),
                raw_package(
                    LONG_DELIVERED_CODE,
                    description="Objeto entregue ao destinatário",
                    days_ago=40,
                ),
            ],
        },
        "enviadoPorVoce": {
            "transito": [raw_package(SENT_CODE, expected_delivery="")],
            "entregue": [],
        },
    }


@pytest.fixture(autouse=True)
def fail_on_deprecated_usage(caplog) -> Generator:
    yield
    assert not [
        record.getMessage()
        for phase in ("setup", "call")
        for record in caplog.get_records(phase)
        if record.name == "homeassistant.helpers.frame"
    ]


@pytest.fixture
def raw_payload() -> dict:
    return build_raw_payload()


@pytest.fixture
def packages(raw_payload) -> CorreiosPackages:
    return parse_packages(raw_payload)


@pytest.fixture
def get_packages(packages) -> Generator:
    """Substitui a consulta dos pacotes em todo lugar em que o cliente é usado."""
    with patch(
        "custom_components.correios.api.client.CorreiosApiClient.async_get_packages",
        AsyncMock(return_value=packages),
    ) as mock:
        yield mock


@pytest.fixture
def config_entry(hass) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, title=TITLE, data=CREDENTIALS, unique_id=UNIQUE_ID
    )
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
async def loaded_entry(hass, config_entry, get_packages) -> MockConfigEntry:
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


@pytest.fixture
def poll(hass, freezer, config_entry) -> Callable:
    """Consulta os pacotes de novo, com o relógio adiantado."""

    async def _poll(after: timedelta = timedelta(minutes=15)) -> None:
        freezer.tick(after)
        await config_entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    return _poll


@pytest.fixture
def move(get_packages, packages) -> Callable:
    """Faz o site informar um status novo do pacote em trânsito."""

    def _move(status: str) -> None:
        get_packages.side_effect = None
        get_packages.return_value = packages | {
            IN_TRANSIT_CODE: replace(packages[IN_TRANSIT_CODE], status=status)
        }

    return _move
