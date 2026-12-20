"""ABL eMH2 wallbox integration (Modbus ASCII over serial)."""

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_BAUDRATE,
    CONF_SCAN_INTERVAL,
    CONF_SLAVE,
    DOMAIN,
    ERROR_STATUS_MIN,
    PLATFORMS,
    STATUS_TEXT,
)
from .protocol import ABLProtocol

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up ABL eMH2 from a config entry."""
    client = ABLProtocol(
        entry.data["device"],
        entry.data.get(CONF_BAUDRATE, 38400),
        entry.data.get(CONF_SLAVE, 1),
    )

    async def async_update_data():
        try:
            await client.async_connect()
            # Firmware read is deliberately not polled continuously.
            status = await client.async_read_status()
            measurements = await client.async_read_measurements()
            enabled = await client.async_read_enable_setting()
        except Exception as err:
            # Coordinator marks all entities unavailable on UpdateFailed,
            # which is the correct availability behaviour on bus loss.
            raise UpdateFailed(f"ABL-Kommunikation fehlgeschlagen: {err}") from err
        return {
            **measurements,
            "status_code": status,
            "status": STATUS_TEXT.get(status, f"Unbekannter Status {status:#04x}"),
            "error": status >= ERROR_STATUS_MIN,
            **enabled,
            "desired_current": client.desired_current,
            "available": True,
        }

    interval = entry.options.get(CONF_SCAN_INTERVAL, 8)
    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="ABL eMH2",
        update_method=async_update_data,
        update_interval=timedelta(seconds=interval),
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception as err:
        await client.async_close()
        raise ConfigEntryNotReady(str(err)) from err

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "client": client,
        "coordinator": coordinator,
    }
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id)
        await data["client"].async_close()
    return unload_ok
