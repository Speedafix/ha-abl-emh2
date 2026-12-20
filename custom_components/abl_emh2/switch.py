"""Charging enable switch for the ABL eMH2 integration."""

from homeassistant.components.switch import SwitchEntity

from .const import DOMAIN
from .entity import ABLEntity


class ABLChargingSwitch(ABLEntity, SwitchEntity):
    """Enable/disable charging.

    Turning on always writes the configured desired current (default
    minimum 6 A) together with the enable, never a stale register
    value, so the car cannot briefly start at 16 A.
    """

    _attr_name = "Ladefreigabe"
    _attr_icon = "mdi:ev-plug-type2"

    def __init__(self, coordinator, entry, client):
        super().__init__(coordinator, entry)
        self.client = client
        self._attr_unique_id = f"{entry.entry_id}_charging_enable"

    @property
    def is_on(self):
        if not self.coordinator.data:
            return None
        return bool(self.coordinator.data.get("enabled"))

    async def async_turn_on(self, **kwargs):
        await self.client.async_set_enabled(True)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        await self.client.async_set_enabled(False)
        await self.coordinator.async_request_refresh()


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ABLChargingSwitch(data["coordinator"], entry, data["client"])])
