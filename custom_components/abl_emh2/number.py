"""Current setpoint number for the ABL eMH2 integration."""

from homeassistant.components.number import NumberMode, RestoreNumber
from homeassistant.const import UnitOfElectricCurrent

from .const import DOMAIN, MAX_CURRENT, MIN_CURRENT
from .entity import ABLEntity


class ABLCurrentNumber(ABLEntity, RestoreNumber):
    """Desired charging current in amps (6-16 A).

    While charging is disabled, changing this value only stores the
    desired current; it does not enable charging. The stored value is
    written to the wallbox when charging is enabled, and immediately
    while charging is already enabled.
    """

    _attr_name = "Stromvorgabe"
    _attr_native_min_value = MIN_CURRENT
    _attr_native_max_value = MAX_CURRENT
    _attr_native_step = 0.06
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:current-ac"

    def __init__(self, coordinator, entry, client):
        super().__init__(coordinator, entry)
        self.client = client
        self._attr_unique_id = f"{entry.entry_id}_current_setpoint"

    async def async_added_to_hass(self):
        """Restore the persisted setpoint after a restart.

        Restoring only stores the desired value in the client; it
        never writes to the wallbox and never enables charging.
        A running session keeps its live setpoint instead.
        """
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if (
            last is not None
            and last.native_value is not None
            and MIN_CURRENT <= last.native_value <= MAX_CURRENT
            and not self.client.enabled
        ):
            self.client.set_desired_current(last.native_value)

    @property
    def native_value(self):
        # Show the desired current, not the raw register: while disabled
        # the register holds 1000, which is not a current at all.
        return self.client.desired_current

    async def async_set_native_value(self, value):
        await self.client.async_set_current(value)
        await self.coordinator.async_request_refresh()


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ABLCurrentNumber(data["coordinator"], entry, data["client"])])
