"""Config flow dos correios."""

from typing import TYPE_CHECKING, cast

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.util import slugify

from .api import (
    CorreiosApiClient,
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientCommunicationError,
    CorreiosApiClientError,
)
from .const import CPF_LENGTH, DOMAIN, LOGGER
from .flows import CorreiosOptionsFlow, build_credentials_schema

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .models import CorreiosConfigData, CorreiosConfigEntry


def _normalized(user_input: CorreiosConfigData) -> CorreiosConfigData:
    """Remove os espaços que um usuário colado costuma trazer."""
    return {
        "username": user_input["username"].strip(),
        "password": user_input["password"],
    }


def _account_title(username: str) -> str:
    """Nomeia a entry de acordo com a conta, sem expor um CPF inteiro."""
    digits = username.replace(".", "").replace("-", "")
    if not digits.isdigit() or len(digits) != CPF_LENGTH:
        return username
    return f"***.{digits[3:6]}.{digits[6:9]}-**"


class CorreiosFlowHandler(ConfigFlow, domain=DOMAIN):
    """Config flow dos Correios."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: CorreiosConfigEntry,  # noqa: ARG004 -- parte da assinatura que o Home Assistant chama
    ) -> CorreiosOptionsFlow:
        """Retorna o handler do options flow."""
        return CorreiosOptionsFlow()

    # O Home Assistant declara ``dict[str, Any] | None`` na entrada dos passos; o
    # tipo mais estreito é o que o schema do formulário garante.
    async def async_step_user(  # type: ignore[override]
        self,
        user_input: CorreiosConfigData | None = None,
    ) -> ConfigFlowResult:
        """Trata o passo inicial."""
        errors: dict[str, str] = {}

        if user_input is not None:
            user_input = _normalized(user_input)
            errors = await self._async_validate(user_input)
            if not errors:
                await self.async_set_unique_id(slugify(user_input["username"]))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=_account_title(user_input["username"]),
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=build_credentials_schema(
                default_username=user_input["username"] if user_input else None,
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: Mapping[str, str],  # noqa: ARG002 -- parte da assinatura que o Home Assistant chama
    ) -> ConfigFlowResult:
        """Dispara o reauth quando a API rejeita as credenciais armazenadas."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: CorreiosConfigData | None = None,
    ) -> ConfigFlowResult:
        """Solicita novas credenciais da mesma conta."""
        return await self._async_update_credentials(
            "reauth_confirm", self._get_reauth_entry(), user_input
        )

    async def async_step_reconfigure(
        self,
        user_input: CorreiosConfigData | None = None,
    ) -> ConfigFlowResult:
        """Permite editar as credenciais de uma entry existente."""
        return await self._async_update_credentials(
            "reconfigure", self._get_reconfigure_entry(), user_input
        )

    async def _async_update_credentials(
        self,
        step_id: str,
        entry: CorreiosConfigEntry,
        user_input: CorreiosConfigData | None,
    ) -> ConfigFlowResult:
        """Exibe o formulário e atualiza a entry quando as credenciais funcionam."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = _normalized(user_input)
            errors = await self._async_validate(user_input)
            if not errors:
                await self.async_set_unique_id(slugify(user_input["username"]))
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates=user_input,
                )
        config = cast("CorreiosConfigData", entry.data)
        return self.async_show_form(
            step_id=step_id,
            data_schema=build_credentials_schema(default_username=config["username"]),
            errors=errors,
        )

    async def _async_validate(
        self,
        user_input: CorreiosConfigData,
    ) -> dict[str, str]:
        """Testa as credenciais e retorna os erros do formulário, vazio no sucesso."""
        # O login do site é por cookies, que não podem ir para a sessão compartilhada.
        session = async_create_clientsession(self.hass, auto_cleanup=False)
        try:
            await CorreiosApiClient(
                username=user_input["username"],
                password=user_input["password"],
                session=session,
            ).async_authenticate()
        except CorreiosApiClientAuthenticationError as exception:
            LOGGER.debug("Credentials rejected: %s", exception)
            return {"base": "auth"}
        except CorreiosApiClientCommunicationError as exception:
            LOGGER.debug("Website unreachable: %s", exception)
            return {"base": "connection"}
        except CorreiosApiClientError:
            LOGGER.exception("Failed to validate credentials")
            return {"base": "unknown"}
        finally:
            session.detach()
        return {}
