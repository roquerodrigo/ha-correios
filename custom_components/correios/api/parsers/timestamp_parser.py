"""Parser das datas com hora do site."""

from datetime import datetime
from typing import TYPE_CHECKING

from homeassistant.util import dt as dt_util

from .json_values import read_object, read_text

if TYPE_CHECKING:
    from ...models import JsonValue

DEFAULT_TIME_ZONE = "America/Sao_Paulo"


def parse_timestamp(raw_timestamp: JsonValue) -> datetime | None:
    """Retorna o instante no fuso que o site informa, ou no de Brasília."""
    timestamp = read_object(raw_timestamp)
    try:
        naive = datetime.fromisoformat(read_text(timestamp.get("date")) or "")
    except ValueError:
        return None
    time_zone = dt_util.get_time_zone(
        read_text(timestamp.get("timezone")) or DEFAULT_TIME_ZONE
    ) or dt_util.get_time_zone(DEFAULT_TIME_ZONE)
    return naive.replace(tzinfo=time_zone)
