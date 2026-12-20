import voluptuous as vol
import serial.tools.list_ports
from homeassistant import config_entries
from homeassistant.const import CONF_DEVICE, CONF_NAME
from homeassistant.core import callback
from .const import DOMAIN, DEFAULT_BAUDRATE, DEFAULT_SLAVE
from .protocol import ABLProtocol, ABLConnectionError

class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        ports = await self.hass.async_add_executor_job(
            lambda: [p.device for p in serial.tools.list_ports.comports()]
        )
        if not ports:
            ports = ["/dev/ttyACM0", "/dev/ttyUSB0"]
        if user_input is not None:
            await self.async_set_unique_id(f"{user_input[CONF_DEVICE]}-{user_input['slave']}")
            self._abort_if_unique_id_configured()
            client = ABLProtocol(
                user_input[CONF_DEVICE], user_input["baudrate"], user_input["slave"]
            )
            try:
                await client.async_connect()
                await client.async_read_firmware()
            except Exception:
                errors["base"] = "cannot_connect"
            finally:
                await client.async_close()
            if not errors:
                return self.async_create_entry(
                    title=user_input.get(CONF_NAME, "ABL eMH2"),
                    data=user_input,
                )
        schema = vol.Schema({
            vol.Required(CONF_NAME, default="ABL eMH2"): str,
            vol.Required(CONF_DEVICE, default=ports[0]): vol.In(ports),
            vol.Required("baudrate", default=DEFAULT_BAUDRATE): vol.In([9600, 19200, 38400, 57600]),
            vol.Required("slave", default=DEFAULT_SLAVE): vol.All(vol.Coerce(int), vol.Range(min=1, max=16)),
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ABLOptionsFlow(config_entry)

class ABLOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Optional("scan_interval", default=self.config_entry.options.get("scan_interval", 8)):
                    vol.All(vol.Coerce(int), vol.Range(min=5, max=60))
            })
        )
