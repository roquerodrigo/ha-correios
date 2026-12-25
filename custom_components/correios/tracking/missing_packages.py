"""Carência dos pacotes que somem da listagem do site."""

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.util import dt as dt_util

from ..const import MISSING_PACKAGE_GRACE_PERIOD

if TYPE_CHECKING:
    from collections.abc import Set as AbstractSet
    from datetime import datetime


class CorreiosMissingPackages:
    """
    Conta há quanto tempo cada pacote falta nas consultas que o site respondeu.

    O site às vezes devolve a listagem vazia ou incompleta para uma sessão válida,
    e o pacote volta na consulta seguinte. Só uma ausência que dura a carência
    inteira é a saída real do pacote.

    Entre duas respostas conta no máximo um intervalo de consulta: o tempo em que
    o site ficou fora do ar não prova a ausência de ninguém.
    """

    def __init__(self, poll_interval: timedelta) -> None:
        """Inicializa sem nenhum pacote ausente."""
        self._poll_interval = poll_interval
        self._missing_for: dict[str, timedelta] = {}
        self._last_answer_at: datetime | None = None

    def update(self, missing_codes: AbstractSet[str]) -> frozenset[str]:
        """Registra uma resposta do site e retorna os ausentes ainda na carência."""
        now = dt_util.utcnow()
        elapsed = timedelta(0)
        if self._last_answer_at is not None:
            elapsed = min(now - self._last_answer_at, self._poll_interval)
        self._last_answer_at = now
        self._missing_for = {
            tracking_code: self._missing_for[tracking_code] + elapsed
            if tracking_code in self._missing_for
            else timedelta(0)
            for tracking_code in missing_codes
        }
        return frozenset(
            tracking_code
            for tracking_code, missing_for in self._missing_for.items()
            if missing_for < MISSING_PACKAGE_GRACE_PERIOD
        )
