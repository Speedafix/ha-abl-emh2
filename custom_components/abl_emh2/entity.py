"""Base entity for the ABL eMH2 integration."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class ABLEntity(CoordinatorEntity):
    """Common base: device info and coordinator-based availability."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, description=None):
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.data.get("name", "ABL eMH2"),
            manufacturer="ABL",
            model="eMH2",
        )

    @property
    def available(self) -> bool:
        """Unavailable whenever the last Modbus poll failed."""
        return super().available and bool(
            self.coordinator.data and self.coordinator.data.get("available")
        )
