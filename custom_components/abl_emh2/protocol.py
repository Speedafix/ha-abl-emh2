import asyncio
import logging
import serial_asyncio_fast

_LOGGER = logging.getLogger(__name__)

class ABLConnectionError(Exception):
    pass

class ABLProtocol:
    """ABL EVCC2/3 Modbus-ASCII transport. Requests start ':', replies start '>'."""
    def __init__(self, port: str, baudrate: int = 38400, slave: int = 1):
        self.port = port
        self.baudrate = baudrate
        self.slave = slave
        self.reader = None
        self.writer = None
        self._lock = asyncio.Lock()
        # Desired charging current in amps. Defaults to the minimum so a
        # fresh start can never enable charging at a high current.
        self._desired_current = 6.0
        # Last known enable state, refreshed by async_read_enable_setting.
        self._enabled = False

    def _connection_alive(self) -> bool:
        """False when the serial stream is dead but still open.

        After an RS485 adapter disappears, the writer can look open
        while the reader is already at EOF / the transport is closing.
        Detect that so the next transaction reconnects instead of
        hanging on a dead stream.
        """
        if self.writer is None or self.reader is None:
            return False
        if self.writer.is_closing() or self.reader.at_eof():
            return False
        transport = self.writer.transport
        if transport is not None and transport.is_closing():
            return False
        return True

    async def async_connect(self):
        if self._connection_alive():
            return
        if self.writer is not None or self.reader is not None:
            # Dead stream left over from an adapter failure: close it
            # cleanly before opening a fresh connection.
            await self.async_close()
        try:
            self.reader, self.writer = await serial_asyncio_fast.open_serial_connection(
                url=self.port, baudrate=self.baudrate, bytesize=8,
                parity="E", stopbits=1
            )
        except Exception as err:
            raise ABLConnectionError(f"Serieller Port {self.port} nicht erreichbar: {err}") from err

    async def async_close(self):
        if self.writer and not self.writer.is_closing():
            self.writer.close()
            try:
                await self.writer.wait_closed()
            except Exception:
                pass
        self.reader = None
        self.writer = None

    @staticmethod
    def _lrc(data: bytes) -> int:
        return (-sum(data)) & 0xFF

    def _request_frame(self, pdu: bytes) -> bytes:
        payload = bytes([self.slave]) + pdu
        return b":" + (payload + bytes([self._lrc(payload)])).hex().upper().encode("ascii") + b"\r\n"

    def _decode_frame(self, line: bytes) -> bytes:
        line = line.strip()
        if not line.startswith(b">"):
            raise ABLConnectionError(f"Unerwarteter Antwort-Start: {line!r}")
        try:
            raw = bytes.fromhex(line[1:].decode("ascii"))
        except (ValueError, UnicodeDecodeError) as err:
            raise ABLConnectionError(f"Ungültiger ASCII-Frame: {line!r}") from err
        if len(raw) < 4:
            raise ABLConnectionError("Antwort zu kurz")
        if self._lrc(raw[:-1]) != raw[-1]:
            raise ABLConnectionError("LRC-Prüfsumme der ABL-Antwort stimmt nicht")
        if raw[0] != self.slave:
            raise ABLConnectionError(f"Antwort von Modbus-ID {raw[0]}, erwartet {self.slave}")
        if raw[1] & 0x80:
            code = raw[2] if len(raw) > 2 else -1
            raise ABLConnectionError(f"ABL-Modbus-Fehlercode {code:#x}")
        return raw

    async def _transact_once(self, pdu: bytes, expected_function: int, timeout: float) -> bytes:
        """One physical request/response exchange. Caller holds the lock."""
        # Discard stale bytes from an earlier timed-out transaction.
        try:
            while self.reader and self.reader._buffer:
                await asyncio.wait_for(self.reader.read(1024), timeout=0.01)
        except Exception:
            pass
        self.writer.write(self._request_frame(pdu))
        await self.writer.drain()
        line = await asyncio.wait_for(self.reader.readuntil(b"\r\n"), timeout=timeout)
        raw = self._decode_frame(line)
        if raw[1] != expected_function:
            raise ABLConnectionError(
                f"Funktionscode {raw[1]:#x}, erwartet {expected_function:#x}"
            )
        return raw

    async def _transact(self, pdu: bytes, expected_function: int, timeout: float = 1.5) -> bytes:
        """Execute a command twice, like evcc does for this wallbox.

        The ABL controller is known to need every read/write issued
        twice; the response of the second execution is the one that
        counts and is validated. A failed first execution does not
        abort the transaction as long as the second one succeeds.
        If both fail, the pair is retried once after reconnecting.
        """
        async with self._lock:
            last_error = None
            for attempt in range(2):
                try:
                    await self.async_connect()
                    try:
                        await self._transact_once(pdu, expected_function, timeout)
                    except Exception as first_err:  # noqa: BLE001 - second run decides
                        _LOGGER.debug("Erste ABL-Ausführung fehlgeschlagen: %s", first_err)
                        if not self._connection_alive():
                            await self.async_connect()
                    return await self._transact_once(pdu, expected_function, timeout)
                except Exception as err:  # noqa: BLE001
                    last_error = err
                    # Assume a dead stream (e.g. RS485 adapter gone):
                    # close it so the retry / next poll reconnects.
                    await self.async_close()
                    if attempt == 0:
                        await asyncio.sleep(0.15)
            raise ABLConnectionError(f"Keine gültige ABL-Antwort: {last_error}") from last_error

    async def async_read_registers(self, address: int, count: int) -> bytes:
        pdu = bytes([0x03]) + address.to_bytes(2, "big") + count.to_bytes(2, "big")
        raw = await self._transact(pdu, 0x03)
        if len(raw) < 5 or raw[2] != count * 2 or len(raw) != 4 + raw[2]:
            raise ABLConnectionError("Antwortlänge passt nicht zur Registerabfrage")
        return raw[3:-1]

    async def async_write_register(self, address: int, value: int):
        data = value.to_bytes(2, "big")
        pdu = (bytes([0x10]) + address.to_bytes(2, "big") +
               b"\x00\x01\x02" + data)
        raw = await self._transact(pdu, 0x10)
        if len(raw) != 7 or raw[2:6] != address.to_bytes(2, "big") + b"\x00\x01":
            raise ABLConnectionError("ABL hat den Schreibbefehl nicht korrekt bestätigt")

    async def async_read_firmware(self):
        data = await self.async_read_registers(0x0001, 2)
        if len(data) != 4 or data[0] != 0x01:
            raise ABLConnectionError("Unerwartete Antwort auf Firmwareabfrage")
        return {"hardware": data[1], "firmware_major": data[2], "firmware_minor": data[3]}

    async def async_read_status(self):
        data = await self.async_read_registers(0x0004, 1)
        if len(data) != 2 or data[0] != 0x04:
            raise ABLConnectionError("Unerwartete Statusantwort")
        # Polling must never write to the wallbox. In particular, status
        # E0 (socket deactivated) is reported as-is; whoever deactivated
        # the socket is not overruled by a background poll. Waking the
        # socket happens only as part of an explicit user action, see
        # async_set_enabled(True).
        return data[1]

    async def async_wake_socket(self):
        """Wake a deactivated socket (status E0) back to waiting (0xA1).

        Writes 0xA1A1 to register 0x0005, as evcc does. Only call this
        from an explicit user action, never from polling.
        """
        _LOGGER.info("ABL-Status E0: wecke Wallbox auf (0xA1A1 -> 0x0005)")
        await self.async_write_register(0x0005, 0xA1A1)

    async def async_read_measurements(self):
        data = await self.async_read_registers(0x002E, 5)
        if len(data) != 10 or data[0] != 0x2E:
            raise ABLConnectionError("Unerwartete Messwertantwort")
        status = data[1]
        # Data bytes 4..9 contain the three phase currents, each 0.1 A.
        # The wallbox returns them in reverse phase order (L3, L2, L1),
        # as evcc's ABL driver documents; map them back to L1/L2/L3.
        # Total power is unaffected by the ordering.
        currents = []
        for offset in (4, 6, 8):
            raw = int.from_bytes(data[offset:offset+2], "big")
            currents.append(0.0 if raw in (0, 1, 0x03E8) else raw / 10.0)
        duty = (int.from_bytes(data[2:4], "big") & 0x0FFF) / 10.0
        return {"status_code": status, "duty_cycle_percent": duty,
                "current_l1": currents[2], "current_l2": currents[1],
                "current_l3": currents[0],
                "power": sum(currents) * 230.0}

    async def async_read_enable_setting(self):
        data = await self.async_read_registers(0x000F, 5)
        if len(data) != 10:
            raise ABLConnectionError("Unerwartete Antwort auf Freigabeabfrage")
        # ABL/EVCC reads the setpoint from the third word of this block.
        raw = int.from_bytes(data[6:8], "big") & 0x0FFF
        self._enabled = raw != 0x03E8
        if self._enabled and 100 <= raw <= 267:
            # Adopt the live setpoint so a restart does not silently
            # change the current of a running session.
            self._desired_current = self._raw_to_amps(raw)
        return {"enabled": self._enabled, "raw_current": raw}

    # ------------------------------------------------------------------
    # Charging control
    #
    # Register 0x0014 carries both the current setpoint and the enable
    # state: raw 100 (6 A) .. 267 (16 A) enables charging at that current,
    # raw 1000 (0x03E8) disables it. Writing a current therefore always
    # enables charging, and there is no separate "set current while
    # disabled" register.
    #
    # Version 1 exposed that directly: setting the current number while
    # disabled silently enabled charging, and enabling derived the start
    # current from whatever raw value happened to be in the register,
    # so the car could briefly start at 16 A (PWM duty 26.7 %) although
    # 6 A was configured.
    #
    # Version 2 keeps the desired current in the client instead:
    # * async_set_current() only stores the desired value while charging
    #   is disabled; it writes to the wallbox only when enabled.
    # * async_set_enabled(True) always writes the stored desired current
    #   (default: minimum 6 A) in the same write that enables charging,
    #   so the first PWM the car sees is the configured one.
    # ------------------------------------------------------------------

    @staticmethod
    def _amps_to_raw(amps: float) -> int:
        return int(round(amps / 0.06))

    @staticmethod
    def _raw_to_amps(raw: int) -> float:
        return round(raw * 0.06, 2)

    @property
    def desired_current(self) -> float:
        """Current that will be used when charging is enabled."""
        return self._desired_current

    def set_desired_current(self, amps: float) -> None:
        """Store the desired current without touching the wallbox.

        Used to restore the persisted setpoint after a restart; this
        never enables charging.
        """
        if not 6.0 <= amps <= 16.0:
            raise ValueError("Stromvorgabe muss zwischen 6 und 16 A liegen")
        self._desired_current = float(amps)

    @property
    def enabled(self) -> bool:
        """Last known enable state."""
        return self._enabled

    async def async_set_current(self, amps: float):
        """Store the desired current; write it only while enabled."""
        if not 6.0 <= amps <= 16.0:
            raise ValueError("Stromvorgabe muss zwischen 6 und 16 A liegen")
        self._desired_current = float(amps)
        if self._enabled:
            await self.async_write_register(0x0014, self._amps_to_raw(amps))

    async def async_set_enabled(self, enabled: bool):
        """Enable with the stored desired current, or disable charging.

        Turning the charging enable on is an explicit user action, so
        this is the one place that may wake a deactivated socket
        (status E0) before enabling. Polling never does that.
        """
        if enabled:
            if await self.async_read_status() == 0xE0:
                await self.async_wake_socket()
            # Single write: enable + configured current. Never reuse a
            # stale register value as the start current.
            await self.async_write_register(
                0x0014, self._amps_to_raw(self._desired_current)
            )
        else:
            await self.async_write_register(0x0014, 0x03E8)
        self._enabled = enabled
