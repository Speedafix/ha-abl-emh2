"""Constants for the ABL eMH2 integration."""

from datetime import timedelta

DOMAIN = "abl_emh2"
PLATFORMS = ["sensor", "binary_sensor", "switch", "number"]

DEFAULT_BAUDRATE = 38400
DEFAULT_SLAVE = 1
DEFAULT_SCAN_INTERVAL = timedelta(seconds=8)

CONF_BAUDRATE = "baudrate"
CONF_SLAVE = "slave"
CONF_SCAN_INTERVAL = "scan_interval"

MIN_CURRENT = 6.0
MAX_CURRENT = 16.0
# Safe start value: charging is always enabled with the minimum current
# first, never with a stale value left in the wallbox register.
DEFAULT_CURRENT = MIN_CURRENT

# Register value that disables charging (1000 decimal / 0x03E8).
DISABLED_RAW = 0x03E8

STATUS_TEXT = {
    0xA1: "Wartet auf Fahrzeug",
    0xB1: "Fahrzeug fordert Laden an",
    0xB2: "Laden freigegeben",
    0xC2: "Fahrzeug lädt / geladen",
    0xC3: "Laden mit reduziertem Strom (F16/F17)",
    0xC4: "Laden mit reduziertem Strom (F15)",
    0xE0: "Steckdose deaktiviert",
    0xE1: "Produktionstest",
    0xE2: "EVCC-Einrichtungsmodus",
    0xE3: "Bus inaktiv",
    0xF1: "Fehler: Schütz unerwartet geschlossen",
    0xF2: "Interner Fehler",
    0xF3: "Fehler: DC-Fehlerstrom erkannt",
    0xF4: "Fehler: Kommunikation übergeordnet",
    0xF5: "Fehler: Verriegelung fehlgeschlagen",
    0xF6: "Fehler: CS außerhalb Bereich",
    0xF7: "Fehler: Fahrzeug fordert Zustand D",
    0xF8: "Fehler: CP außerhalb Bereich",
    0xF9: "Fehler: Überstrom",
    0xFA: "Fehler: Temperatur",
    0xFB: "Fehler: Schütz unerwartet geöffnet",
}

# Status codes in the 0xF0 range are error states.
ERROR_STATUS_MIN = 0xF0
