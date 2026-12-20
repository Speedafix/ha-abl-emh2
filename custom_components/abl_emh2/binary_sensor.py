"""Binary sensors for the ABL eMH2 integration."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .const import DOMAIN
from .entity import ABLEntity


class ABLConnectedSensor(ABLEntity, BinarySensorEntity):
    """On while the wallbox answers on the Modbus bus."""

    _attr_name = "Verbunden"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_connected"

    @property
    def available(self) -> bool:
        # The connectivity sensor itself must stay available so it can
        # report "off" instead of disappearing when the bus is down.
        return True

    @property
    def is_on(self):
        return bool(
            self.coordinator.last_update_success
            and self.coordinator.data
            and self.coordinator.data.get("available")
        )


class ABLErrorSensor(ABLEntity, BinarySensorEntity):
    """On while the wallbox reports an error status (0xF1-0xFB)."""

    _attr_name = "Fehler"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_error"

    @property
    def is_on(self):
        if not self.coordinator.data:
            return None
        return bool(self.coordinator.data.get("error"))


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [
            ABLConnectedSensor(coordinator, entry),
            ABLErrorSensor(coordinator, entry),
        ]
    )
