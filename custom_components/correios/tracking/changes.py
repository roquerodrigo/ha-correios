"""Detecta o que mudou nos pacotes rastreados entre duas atualizações."""

from typing import TYPE_CHECKING

from ..models import CorreiosPackageChange, CorreiosPackageChangeType

if TYPE_CHECKING:
    from ..models import CorreiosPackage, CorreiosTrackedPackages


def detect_package_changes(
    previous: CorreiosTrackedPackages | None,
    current: CorreiosTrackedPackages,
) -> tuple[CorreiosPackageChange, ...]:
    """
    Retorna as mudanças que vale anunciar, na ordem em que os pacotes são listados.

    Nada é reportado sem um estado anterior: na primeira atualização todo pacote
    pareceria novo, e anunciar o histórico inteiro a cada reinicialização é ruído,
    não notícia. Pelo mesmo motivo, um pacote ainda sem dados que o site volta a
    listar não é novo nem mudou.
    """
    if previous is None:
        return ()
    changes: list[CorreiosPackageChange] = []
    for tracking_code, package in current.packages.items():
        if tracking_code in previous.unconfirmed_codes:
            continue
        change_type = _change_type(previous.packages.get(tracking_code), package)
        if change_type is not None:
            changes.append(
                CorreiosPackageChange(change_type=change_type, package=package)
            )
    return tuple(changes)


def _change_type(
    before: CorreiosPackage | None,
    after: CorreiosPackage,
) -> CorreiosPackageChangeType | None:
    if before is None:
        return CorreiosPackageChangeType.NEW_PACKAGE
    if after.delivered and not before.delivered:
        return CorreiosPackageChangeType.DELIVERED
    if (after.status, after.last_event_at) != (before.status, before.last_event_at):
        return CorreiosPackageChangeType.STATUS_CHANGED
    return None
