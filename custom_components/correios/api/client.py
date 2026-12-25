"""Cliente HTTP do site de rastreamento dos Correios."""

import asyncio
import json
import re
from collections.abc import Mapping
from http import HTTPStatus
from typing import TYPE_CHECKING, TypeGuard

import aiohttp
from yarl import URL

from ..const import (
    LOGGER,
    LOGIN_ENTRY_URL,
    PACKAGES_URL,
    SESSION_STATUS_URL,
    TRACKING_BASE_URL,
    TRACKING_PAGE_URL,
)
from ..models import CorreiosPackageDirection
from .exceptions import (
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientCommunicationError,
    CorreiosApiClientError,
    CorreiosApiClientListingExpiredError,
)
from .http_response import CorreiosHttpResponse
from .parsers import parse_packages, parse_page_counts

if TYPE_CHECKING:
    from ..models import CorreiosPackages, JsonObject, JsonValue

REQUEST_TIMEOUT_SECONDS = 60
MAX_LISTING_PAGES = 40
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)

_TRACKING_HOST = URL(TRACKING_BASE_URL).host
_LOGIN_EXECUTION_TOKEN = re.compile(r'name="execution"\s+value="([^"]+)"')
_LOGIN_CAPTCHA_ENABLED = re.compile(r'id="recaptchaEnabled"\s+value="true"')
_LISTING_TYPES: dict[CorreiosPackageDirection, str] = {
    CorreiosPackageDirection.RECEIVED: "D",
    CorreiosPackageDirection.SENT: "R",
}
_LISTING_EXPIRED_CODE = "SNAPSHOT_EXPIRADO"


class CorreiosApiClient:
    """Cliente da área de rastreamento de pacotes do site dos Correios."""

    def __init__(
        self,
        username: str,
        password: str,
        session: aiohttp.ClientSession,
    ) -> None:
        """
        Inicializa.

        O site autentica por cookies, então ``session`` precisa ter o seu
        próprio cookie jar em vez de compartilhar o do Home Assistant.
        """
        self._username = username
        self._password = password
        self._session = session

    async def async_authenticate(self) -> None:
        """Faz login e comprova que o site aceitou a sessão."""
        await self._async_log_in()
        if not await self._async_is_logged_in():
            msg = "Failed to log in: the website did not open a session"
            raise CorreiosApiClientError(msg)

    async def async_get_packages(self) -> CorreiosPackages:
        """Retorna todos os pacotes vinculados à conta, por código de rastreamento."""
        try:
            return await self._async_fetch_listing()
        except CorreiosApiClientListingExpiredError:
            LOGGER.debug("Package listing expired while paging; fetching it again")
            return await self._async_fetch_listing()

    async def _async_fetch_listing(self) -> CorreiosPackages:
        first_page = await self._async_fetch_first_page()
        if first_page is None:
            return {}
        packages = parse_packages(first_page)
        for direction, page_count in parse_page_counts(first_page).items():
            for page in range(2, min(page_count, MAX_LISTING_PAGES) + 1):
                packages.update(
                    parse_packages(await self._async_fetch_page(direction, page))
                )
        return packages

    async def _async_fetch_first_page(self) -> JsonObject | None:
        """
        Lê a primeira página, que também faz o site montar a listagem paginada.

        Uma requisição anônima recebe um erro em vez dos pacotes, então só o
        status da sessão diz se é preciso fazer login novamente.
        """
        payload = await self._async_fetch_packages({"cpfcnpj": ""})
        if _is_listing(payload):
            return payload
        if not await self._async_is_logged_in():
            await self.async_authenticate()
            payload = await self._async_fetch_packages({"cpfcnpj": ""})
        if not isinstance(payload, Mapping):
            LOGGER.debug("Package listing came back empty for an active session")
            return None
        _raise_for_error(payload)
        return payload

    async def _async_fetch_page(
        self, direction: CorreiosPackageDirection, page: int
    ) -> JsonObject:
        payload = await self._async_fetch_packages(
            {"tipo": _LISTING_TYPES[direction], "pagina": str(page)}
        )
        if not isinstance(payload, Mapping):
            msg = f"Failed to list packages: page {page} is not a listing"
            raise CorreiosApiClientError(msg)
        if payload.get("codigo") == _LISTING_EXPIRED_CODE:
            msg = "Failed to list packages: the listing expired while paging"
            raise CorreiosApiClientListingExpiredError(msg)
        _raise_for_error(payload)
        return payload

    async def _async_fetch_packages(self, query: Mapping[str, str]) -> JsonValue:
        response = await self._async_send("get", PACKAGES_URL, query=query)
        return _decode_json(response)

    async def _async_is_logged_in(self) -> bool:
        payload = _decode_json(await self._async_send("get", SESSION_STATUS_URL))
        return isinstance(payload, Mapping) and payload.get("logado") is True

    async def _async_log_in(self) -> None:
        login_page = await self._async_send("get", LOGIN_ENTRY_URL)
        if login_page.url.host == _TRACKING_HOST:
            return
        if _LOGIN_CAPTCHA_ENABLED.search(login_page.body):
            msg = "Failed to log in: the website is demanding a captcha"
            raise CorreiosApiClientError(msg)
        execution_token = _LOGIN_EXECUTION_TOKEN.search(login_page.body)
        if execution_token is None:
            msg = "Failed to log in: the login form was not recognised"
            raise CorreiosApiClientError(msg)

        landing_page = await self._async_send(
            "post",
            str(login_page.url),
            form={
                "username": self._username,
                "password": self._password,
                "execution": execution_token.group(1),
                "_eventId": "submit",
                "geolocation": "",
            },
            accepted_statuses=frozenset({HTTPStatus.UNAUTHORIZED}),
        )
        if landing_page.status == HTTPStatus.UNAUTHORIZED:
            msg = "Failed to log in: credentials rejected"
            raise CorreiosApiClientAuthenticationError(msg)
        if landing_page.url.host != _TRACKING_HOST:
            msg = "Failed to log in: the website did not hand the session over"
            raise CorreiosApiClientError(msg)

    async def _async_send(
        self,
        method: str,
        url: str,
        query: Mapping[str, str] | None = None,
        form: Mapping[str, str] | None = None,
        accepted_statuses: frozenset[int] = frozenset(),
    ) -> CorreiosHttpResponse:
        """
        Executa uma requisição, seguindo os redirecionamentos, e lê o corpo.

        Os erros são levantados com ``from None``: o login entrega a sessão num
        ticket na query string, e o aiohttp cita a URL nas mensagens dele.
        """
        resource = _resource(URL(url))
        try:
            async with (
                asyncio.timeout(REQUEST_TIMEOUT_SECONDS),
                self._session.request(
                    method=method,
                    url=url,
                    params=query,
                    data=form,
                    headers={"User-Agent": USER_AGENT, "Referer": TRACKING_PAGE_URL},
                ) as response,
            ):
                if (
                    response.status >= HTTPStatus.BAD_REQUEST
                    and response.status not in accepted_statuses
                ):
                    msg = f"Failed to fetch {resource}: HTTP {response.status}"
                    raise CorreiosApiClientCommunicationError(msg)
                return CorreiosHttpResponse(
                    status=response.status,
                    url=response.url,
                    body=await response.text(),
                )
        except TimeoutError:
            msg = (
                f"Failed to fetch {resource}: no answer in {REQUEST_TIMEOUT_SECONDS} s"
            )
            raise CorreiosApiClientCommunicationError(msg) from None
        except aiohttp.ClientError as exception:
            msg = f"Failed to fetch {resource}: {type(exception).__name__}"
            raise CorreiosApiClientCommunicationError(msg) from None
        except ValueError:
            msg = f"Failed to fetch {resource}: the answer is not text"
            raise CorreiosApiClientError(msg) from None


def _resource(url: URL) -> str:
    """Retorna o caminho sem o id de sessão que o login põe depois de um ``;``."""
    return url.path.partition(";")[0]


def _is_listing(payload: JsonValue) -> TypeGuard[JsonObject]:
    return isinstance(payload, Mapping) and payload.get("erro") is not True


def _raise_for_error(payload: JsonObject) -> None:
    if payload.get("erro") is True:
        reason = payload.get("mensagem") or "the website gave no reason"
        msg = f"Failed to list packages: {reason}"
        raise CorreiosApiClientError(msg)


def _decode_json(response: CorreiosHttpResponse) -> JsonValue:
    try:
        decoded: JsonValue = json.loads(response.body)
    except ValueError:
        msg = f"Failed to fetch {_resource(response.url)}: the answer is not JSON"
        raise CorreiosApiClientError(msg) from None
    return decoded
