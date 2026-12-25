"""Coordinator que consulta os pacotes da conta."""

from typing import TYPE_CHECKING

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from ..api import (
    CorreiosApiClientAuthenticationError,
    CorreiosApiClientError,
)
from ..const import (
    DOMAIN,
    FAILURE_GRACE_PERIOD,
    LOGGER,
    MISSING_PACKAGE_GRACE_PERIOD,
)
from ..tracking import detect_package_changes

if TYPE_CHECKING:
    from datetime import datetime, timedelta

    from homeassistant.core import HomeAssistant

    from ..api import CorreiosApiClient
    from ..models import (
        CorreiosConfigEntry,
        CorreiosPackage,
        CorreiosPackageChange,
        CorreiosPackages,
    )


class CorreiosPackagesCoordinator(DataUpdateCoordinator["CorreiosPackages"]):
    """Coordinator com os pacotes que ainda vale exibir, por código de rastreamento."""

    config_entry: CorreiosConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: CorreiosConfigEntry,
        client: CorreiosApiClient,
        scan_interval: timedelta,
        delivered_retention: timedelta,
    ) -> None:
        """Inicializa com o cliente da conta e as opções da entry."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=DOMAIN,
            update_interval=scan_interval,
            always_update=False,
            config_entry=config_entry,
        )
        self._client = client
        self._delivered_retention = delivered_retention
        self._first_failure_at: datetime | None = None
        self._missing_since: dict[str, datetime] = {}
        self.latest_changes: tuple[CorreiosPackageChange, ...] = ()

    async def _async_update_data(self) -> CorreiosPackages:
        """Busca os pacotes, tolerando quedas mais curtas que o período de carência."""
        try:
            packages = await self._client.async_get_packages()
        except CorreiosApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(exception) from exception
        except CorreiosApiClientError as exception:
            return self._handle_failure(exception)

        self._first_failure_at = None
        previous: CorreiosPackages | None = self.data
        kept_missing = self._missing_packages_within_grace(previous, packages)
        relevant = {
            tracking_code: package
            for tracking_code, package in packages.items()
            if self._is_relevant(package)
        } | kept_missing
        self.latest_changes = detect_package_changes(previous, relevant)
        LOGGER.debug(
            "Fetched %d packages, %d relevant, %d missing but kept, %d changed",
            len(packages),
            len(relevant),
            len(kept_missing),
            len(self.latest_changes),
        )
        return relevant

    def _missing_packages_within_grace(
        self,
        previous: CorreiosPackages | None,
        packages: CorreiosPackages,
    ) -> CorreiosPackages:
        """
        Mantém, com os últimos valores conhecidos, os pacotes que sumiram há pouco.

        O site às vezes responde com a listagem vazia ou incompleta para uma
        sessão válida, e o pacote volta na consulta seguinte. Descartá-lo na hora
        apagaria o sensor, faria as contagens oscilarem e anunciaria o retorno
        como um pacote novo; só uma ausência que dura mais que a carência é
        tratada como a saída real do pacote.
        """
        now = dt_util.utcnow()
        missing = {
            tracking_code: package
            for tracking_code, package in (previous or {}).items()
            if tracking_code not in packages
        }
        self._missing_since = {
            tracking_code: self._missing_since.get(tracking_code, now)
            for tracking_code in missing
        }
        return {
            tracking_code: package
            for tracking_code, package in missing.items()
            if now - self._missing_since[tracking_code] < MISSING_PACKAGE_GRACE_PERIOD
            and self._is_relevant(package)
        }

    def _is_relevant(self, package: CorreiosPackage) -> bool:
        """Mantém os pacotes a caminho e os entregues dentro da retenção."""
        if not package.delivered:
            return True
        if package.last_event_at is None:
            return False
        return dt_util.utcnow() - package.last_event_at <= self._delivered_retention

    def _handle_failure(self, exception: CorreiosApiClientError) -> CorreiosPackages:
        """
        Serve os últimos dados conhecidos enquanto a queda é mais curta que a carência.

        O site de rastreamento tem quedas curtas e frequentes, e um pacote não
        deixa de existir porque uma consulta falhou: marcar todas as entidades
        como indisponíveis poluiria o histórico e quebraria automações por uma
        oscilação que se resolve sozinha na consulta seguinte. Uma queda real
        ainda aparece quando a janela se fecha, e um erro de autenticação nunca
        chega aqui.
        """
        now = dt_util.utcnow()
        if self._first_failure_at is None:
            self._first_failure_at = now

        last_known_data: CorreiosPackages | None = self.data
        if (
            last_known_data is not None
            and now - self._first_failure_at < FAILURE_GRACE_PERIOD
        ):
            LOGGER.warning(
                "Failed to fetch packages; serving the last known values: %s",
                exception,
            )
            self.latest_changes = ()
            return last_known_data

        raise UpdateFailed(exception) from exception
