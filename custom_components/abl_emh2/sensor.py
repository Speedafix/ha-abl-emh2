"""Sensors for the ABL eMH2 integration."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import UnitOfElectricCurrent, UnitOfPower

from .const import DOMAIN
from .entity import ABLEntity


class ABLValueSensor(ABLEntity, SensorEntity):
    """Sensor reading one key from the coordinator data."""

    def __init__(self, coordinator, entry, key, name, unit=None, device_class=None):
        super().__init__(coordinator, entry)
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if unit is not None:
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self.key)


class ABLEVCCStatusSensor(ABLEntity, SensorEntity):
    """IEC 61851 state letter (A/B/C) for evcc's custom charger."""

    _attr_name = "EVCC Ladestatus"
    _attr_icon = "mdi:ev-station"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_evcc_status"

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        status = data.get("status_code")
        enabled = data.get("enabled", False)

        # Ladefreigabe aus: Fahrzeug bleibt ggf. angeschlossen,
        # darf aber nicht laden.
        if not enabled:
            return "B" if status in (0xB1, 0xB2, 0xC2, 0xC3, 0xC4) else "A"

        # Fahrzeug lädt tatsächlich.
        if status in (0xC2, 0xC3, 0xC4):
            return "C"

        # Fahrzeug angeschlossen, aber nicht am Laden.
        if status in (0xB1, 0xB2):
            return "B"

        return "A"


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [
            ABLValueSensor(coordinator, entry, "status", "Status"),
            ABLEVCCStatusSensor(coordinator, entry),
            ABLValueSensor(
                coordinator, entry, "current_l1", "Strom L1",
                UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT,
            ),
            ABLValueSensor(
                coordinator, entry, "current_l2", "Strom L2",
                UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT,
            ),
            ABLValueSensor(
                coordinator, entry, "current_l3", "Strom L3",
                UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT,
            ),
            ABLValueSensor(
                coordinator, entry, "power", "Leistung",
                UnitOfPower.WATT, SensorDeviceClass.POWER,
            ),
            ABLValueSensor(coordinator, entry, "duty_cycle_percent", "PWM Sollwert", "%"),
            ABLValueSensor(coordinator, entry, "raw_current", "Stromvorgabe Rohwert"),
        ]
    )
