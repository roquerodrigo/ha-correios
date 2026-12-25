from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType

from custom_components.correios.api import (
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientCommunicationError,
    CorreiosApiClientError,
)
from custom_components.correios.const import DOMAIN

from .conftest import CREDENTIALS, TITLE, UNIQUE_ID

if TYPE_CHECKING:
    from collections.abc import Generator

NEW_CREDENTIALS = {**CREDENTIALS, "password": "new-test-password"}
OTHER_ACCOUNT = {"username": "jane.doe", "password": "test-password"}
ERRORS = pytest.mark.parametrize(
    ("exception", "error"),
    [
        (CorreiosApiClientAuthenticationError("rejected"), "auth"),
        (CorreiosApiClientCommunicationError("offline"), "connection"),
        (CorreiosApiClientError("unexpected"), "unknown"),
    ],
)
UPDATES = pytest.mark.parametrize(
    ("start", "reason"),
    [
        ("start_reauth_flow", "reauth_successful"),
        ("start_reconfigure_flow", "reconfigure_successful"),
    ],
)


@pytest.fixture(autouse=True)
def authenticate(get_packages) -> Generator:
    """Substitui o login que valida as credenciais."""
    with patch(
        "custom_components.correios.api.client.CorreiosApiClient.async_authenticate",
        AsyncMock(),
    ) as mock:
        yield mock


async def _start_user_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )


async def _submit(hass, flow, user_input):
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], user_input)
    await hass.async_block_till_done()
    return result


async def test_user_creates_the_entry(hass):
    flow = await _start_user_flow(hass)
    assert flow["type"] is FlowResultType.FORM
    result = await _submit(
        hass, flow, {"username": f" {CREDENTIALS['username']} ", "password": " pass "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == TITLE
    assert result["data"] == {**CREDENTIALS, "password": " pass "}
    assert result["result"].unique_id == UNIQUE_ID


async def test_a_username_that_is_not_a_cpf_is_the_title(hass):
    result = await _submit(hass, await _start_user_flow(hass), OTHER_ACCOUNT)
    assert result["title"] == "jane.doe"


@ERRORS
async def test_user_recovers_from_an_error(hass, authenticate, exception, error):
    flow = await _start_user_flow(hass)
    authenticate.side_effect = exception
    result = await _submit(hass, flow, CREDENTIALS)
    assert result["errors"] == {"base": error}
    authenticate.side_effect = None
    result = await _submit(hass, flow, CREDENTIALS)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_aborts_on_a_configured_account(hass, config_entry):
    result = await _submit(hass, await _start_user_flow(hass), CREDENTIALS)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_validation_releases_its_session(hass):
    with patch(
        "custom_components.correios.config_flow.async_create_clientsession"
    ) as create:
        await _submit(hass, await _start_user_flow(hass), CREDENTIALS)
    create.assert_called_once_with(hass, auto_cleanup=False)
    create.return_value.detach.assert_called_once_with()


async def test_validation_releases_its_session_after_a_failure(hass, authenticate):
    authenticate.side_effect = CorreiosApiClientCommunicationError("offline")
    with patch(
        "custom_components.correios.config_flow.async_create_clientsession"
    ) as create:
        await _submit(hass, await _start_user_flow(hass), CREDENTIALS)
    create.return_value.detach.assert_called_once_with()


@UPDATES
async def test_new_credentials_reload_a_loaded_entry_once(
    hass, loaded_entry, get_packages, start, reason
):
    flow = await getattr(loaded_entry, start)(hass)
    get_packages.reset_mock()
    result = await _submit(hass, flow, NEW_CREDENTIALS)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == reason
    assert loaded_entry.data == NEW_CREDENTIALS
    assert loaded_entry.state is ConfigEntryState.LOADED
    get_packages.assert_awaited_once()


@UPDATES
async def test_the_credentials_of_another_account_are_refused(
    hass, loaded_entry, start, reason
):
    flow = await getattr(loaded_entry, start)(hass)
    result = await _submit(hass, flow, OTHER_ACCOUNT)
    assert result["reason"] == "unique_id_mismatch"
    assert loaded_entry.data == CREDENTIALS


@ERRORS
async def test_reauth_recovers_from_an_error(
    hass, loaded_entry, authenticate, exception, error
):
    flow = await loaded_entry.start_reauth_flow(hass)
    authenticate.side_effect = exception
    result = await _submit(hass, flow, NEW_CREDENTIALS)
    assert result["errors"] == {"base": error}
    authenticate.side_effect = None
    result = await _submit(hass, flow, NEW_CREDENTIALS)
    assert result["reason"] == "reauth_successful"
