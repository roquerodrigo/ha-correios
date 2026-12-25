"""Seções em que o site divide os pacotes de uma conta."""

from ...models import CorreiosPackageDirection

DIRECTION_BY_SECTION: dict[str, CorreiosPackageDirection] = {
    "enviadoParaVoce": CorreiosPackageDirection.RECEIVED,
    "enviadoPorVoce": CorreiosPackageDirection.SENT,
}
