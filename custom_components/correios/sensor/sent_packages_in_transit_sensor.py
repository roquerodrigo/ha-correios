"""Sensor que conta os pacotes enviados pelo titular da conta."""

from ..models import CorreiosPackageDirection
from .packages_in_transit_sensor import CorreiosPackagesInTransitSensor


class CorreiosSentPackagesInTransitSensor(CorreiosPackagesInTransitSensor):
    """Quantidade de pacotes enviados pelo titular da conta ainda não entregues."""

    _attr_icon = "mdi:truck-fast-outline"
    _attr_translation_key = "sent_packages_in_transit"
    _direction = CorreiosPackageDirection.SENT
