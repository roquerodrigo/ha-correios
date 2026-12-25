"""Plataforma sensor dos correios."""

from typing import TYPE_CHECKING

from homeassistant.core import callback

from ..registry import CorreiosPackageRegistry
from .next_delivery_sensor import CorreiosNextDeliverySensor
from .package_expected_delivery_sensor import CorreiosPackageExpectedDeliverySensor
from .package_sensor import CorreiosPackageSensor
from .package_tracking_code_sensor import CorreiosPackageTrackingCodeSensor
from .packages_in_transit_sensor import CorreiosPackagesInTransitSensor
from .sent_packages_in_transit_sensor import CorreiosSentPackagesInTransitSensor

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import CorreiosConfigEntry

PARALLEL_UPDATES = 0

PACKAGE_SENSOR_CLASSES = (
    CorreiosPackageSensor,
    CorreiosPackageExpectedDeliverySensor,
    CorreiosPackageTrackingCodeSensor,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CorreiosConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Configura os sensores da conta e mantém os sensores de cada pacote rastreado."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [
            CorreiosPackagesInTransitSensor(coordinator=coordinator),
            CorreiosSentPackagesInTransitSensor(coordinator=coordinator),
            CorreiosNextDeliverySensor(coordinator=coordinator),
        ],
    )

    followed_tracking_codes: set[str] = set()
    package_registry = CorreiosPackageRegistry(hass, entry)

    @callback
    def _async_sync_package_sensors() -> None:
        tracked = coordinator.data.tracking_codes

        new_tracking_codes = tracked - followed_tracking_codes
        followed_tracking_codes.update(new_tracking_codes)
        async_add_entities(
            sensor_class(coordinator=coordinator, tracking_code=tracking_code)
            for tracking_code in sorted(new_tracking_codes)
            for sensor_class in PACKAGE_SENSOR_CLASSES
        )

        package_registry.remove_untracked(tracked)
        followed_tracking_codes.intersection_update(tracked)

    _async_sync_package_sensors()
    entry.async_on_unload(coordinator.async_add_listener(_async_sync_package_sensors))
