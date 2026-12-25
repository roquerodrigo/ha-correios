"""Parser da paginação da listagem."""

from typing import TYPE_CHECKING

from .json_values import read_object
from .sections import DIRECTION_BY_SECTION

if TYPE_CHECKING:
    from ...models import CorreiosPackageDirection, JsonObject


def parse_page_counts(payload: JsonObject) -> dict[CorreiosPackageDirection, int]:
    """Informa quantas páginas a listagem tem em cada direção."""
    pagination = read_object(payload.get("paginacao"))
    page_counts: dict[CorreiosPackageDirection, int] = {}
    for section, direction in DIRECTION_BY_SECTION.items():
        total_pages = read_object(pagination.get(section)).get("totalPaginas")
        if isinstance(total_pages, int) and not isinstance(total_pages, bool):
            page_counts[direction] = total_pages
    return page_counts
