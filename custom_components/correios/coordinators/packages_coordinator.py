"""Coordinator que consulta os pacotes da conta."""

from datetime import timedelta
from typing import TYPE_CHECKING, cast

from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from ..api import CorreiosApiClientAuthenticationError, CorreiosApiClientError
from ..const import (
    CONF_DELIVERED_RETENTION_DAYS,
    DEFAULT_DELIVERED_RETENTION_DAYS,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DOMAIN,
    FAILURE_GRACE_PERIOD,
    LOGGER,
)
from ..models import CorreiosTrackedPackages
from ..tracking import CorreiosMissingPackages, detect_package_changes

if TYPE_CHECKING:
    from datetime import datetime

    from homeassistant.core import HomeAssistant

    from ..api import CorreiosApiClient
    from ..models import (
        CorreiosConfigEntry,
        CorreiosOptionsData,
        CorreiosPackage,
        CorreiosPackageChange,
        CorreiosPackages,
    )


class CorreiosPackagesCoordinator(DataUpdateCoordinator["CorreiosTrackedPackages"]):
    """Consulta os pacotes e mantém os que ainda vale exibir."""

    config_entry: CorreiosConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: CorreiosConfigEntry,
        client: CorreiosApiClient,
        registered_codes: frozenset[str],
    ) -> None:
        """
        Inicializa com o cliente da conta e as opções guardadas na entry.

        ``registered_codes`` são os pacotes que o Home Assistant já conhece. Sem
        eles, uma listagem vazia logo depois de uma reinicialização apagaria todos,
        com os nomes e as áreas que o usuário deu.
        """
        options = cast("CorreiosOptionsData", config_entry.options)
        scan_interval = timedelta(
            seconds=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS)
        )
        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=DOMAIN,
            update_interval=scan_interval,
            always_update=False,
            config_entry=config_entry,
        )
        self._client = client
        self._registered_codes = registered_codes
        self._delivered_retention = timedelta(
            days=options.get(
                CONF_DELIVERED_RETENTION_DAYS, DEFAULT_DELIVERED_RETENTION_DAYS
            )
        )
        self._missing_packages = CorreiosMissingPackages(scan_interval)
        self._first_failure_at: datetime | None = None
        self.latest_changes: tuple[CorreiosPackageChange, ...] = ()

    async def _async_update_data(self) -> CorreiosTrackedPackages:
        """Busca os pacotes, tolerando quedas mais curtas que o período de carência."""
        self.latest_changes = ()
        try:
            listed = await self._client.async_get_packages()
        except CorreiosApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN,
                translation_key="invalid_auth",
            ) from exception
        except CorreiosApiClientError as exception:
            return self._handle_failure(exception)

        self._first_failure_at = None
        previous: CorreiosTrackedPackages | None = self.data
        tracked = self._tracked_packages(previous, listed)
        self.latest_changes = detect_package_changes(previous, tracked)
        LOGGER.debug(
            "Fetched %d packages, %d tracked, %d missing but kept, %d changed",
            len(listed),
            len(tracked.tracking_codes),
            len(tracked.tracking_codes - listed.keys()),
            len(self.latest_changes),
        )
        return tracked

    def _tracked_packages(
        self,
        previous: CorreiosTrackedPackages | None,
        listed: CorreiosPackages,
    ) -> CorreiosTrackedPackages:
        """
        Junta os pacotes listados aos que sumiram há menos que a carência.

        Um pacote ausente mantém os últimos valores conhecidos. O que o site ainda
        não listou desde o início não tem valores, e fica sem confirmação.
        """
        if previous is None:
            previous = CorreiosTrackedPackages(
                packages={}, unconfirmed_codes=self._registered_codes
            )
        kept_codes = self._missing_packages.update(
            previous.tracking_codes - listed.keys()
        )
        last_known = {
            tracking_code: package
            for tracking_code, package in previous.packages.items()
            if tracking_code in kept_codes
        }
        return CorreiosTrackedPackages(
            packages={
                tracking_code: package
                for tracking_code, package in (listed | last_known).items()
                if self._is_relevant(package)
            },
            unconfirmed_codes=previous.unconfirmed_codes & kept_codes,
        )

    def _is_relevant(self, package: CorreiosPackage) -> bool:
        """Mantém os pacotes a caminho e os entregues dentro da retenção."""
        if not package.delivered:
            return True
        if package.last_event_at is None:
            return False
        return dt_util.utcnow() - package.last_event_at <= self._delivered_retention

    def _handle_failure(
        self, exception: CorreiosApiClientError
    ) -> CorreiosTrackedPackages:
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

        last_known_data: CorreiosTrackedPackages | None = self.data
        if (
            last_known_data is not None
            and now - self._first_failure_at < FAILURE_GRACE_PERIOD
        ):
            LOGGER.debug("Serving the last known packages: %s", exception)
            return last_known_data

        raise UpdateFailed(
            translation_domain=DOMAIN,
            translation_key="update_failed",
            translation_placeholders={"error": str(exception)},
        ) from exception
