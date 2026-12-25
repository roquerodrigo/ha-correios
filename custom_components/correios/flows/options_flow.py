"""Fluxo de opções dos correios."""

from typing import TYPE_CHECKING, cast

import probatio
from homeassistant.config_entries import ConfigFlowResult, OptionsFlowWithReload
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.helpers import selector

from ..const import (
    CONF_DELIVERED_RETENTION_DAYS,
    DEFAULT_DELIVERED_RETENTION_DAYS,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    MAX_DELIVERED_RETENTION_DAYS,
    MIN_SCAN_INTERVAL_SECONDS,
)

if TYPE_CHECKING:
    from ..models import CorreiosOptionsData


class CorreiosOptionsFlow(OptionsFlowWithReload):
    """Edita as opções e recarrega a entry quando elas mudam."""

    async def async_step_init(
        self,
        user_input: CorreiosOptionsData | None = None,
    ) -> ConfigFlowResult:
        """Gerencia as opções."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = cast("CorreiosOptionsData", self.config_entry.options)
        return self.async_show_form(
            step_id="init",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_SCAN_INTERVAL,
                        default=options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_SECONDS
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL_SECONDS,
                            step=60,
                            unit_of_measurement="s",
                            mode=selector.NumberSelectorMode.BOX,
                        ),
                    ),
                    probatio.Required(
                        CONF_DELIVERED_RETENTION_DAYS,
                        default=options.get(
                            CONF_DELIVERED_RETENTION_DAYS,
                            DEFAULT_DELIVERED_RETENTION_DAYS,
                        ),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0,
                            max=MAX_DELIVERED_RETENTION_DAYS,
                            step=1,
                            unit_of_measurement="d",
                            mode=selector.NumberSelectorMode.BOX,
                        ),
                    ),
                },
            ),
        )
