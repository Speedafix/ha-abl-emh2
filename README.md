# ABL eMH2 für Home Assistant

Home-Assistant-Integration für die **ABL eMH2** Wallbox über serielles
Modbus ASCII (EVCC2/3-Protokoll, 38400 Bd, 8E1). Entstanden, um die
Wallbox mit [evcc](https://evcc.io/) als Custom Charger zu steuern –
Überschussladen inklusive.

> **English summary:** Home Assistant custom integration for the ABL eMH2
> wallbox via serial Modbus ASCII. Provides status, phase currents, power,
> PWM duty cycle, an evcc-compatible IEC 61851 state sensor (A/B/C), a
> charging enable switch and a current setpoint (6–16 A). Install by
> searching for it in HACS, see below. Version 2 fixes a start-current
> bug: enabling charging could briefly signal 16 A although 6 A was set.

## Was Version 2 verbessert

- **Sicherer Ladestart:** Stromvorgabe und Ladefreigabe teilen sich in der
  eMH2 ein Register (1000 = deaktiviert, 100–267 = 6–16 A). In Version 1
  konnte das Auto beim Freigeben kurz mit 16 A (PWM 26,7 %) starten,
  obwohl 6 A eingestellt waren, und das Ändern der Stromvorgabe schaltete
  die Freigabe unbemerkt ein. Version 2 speichert die gewünschte
  Stromvorgabe, schreibt sie beim Freigeben in einem Zug mit (Start
  standardmäßig mit Minimum 6 A) und aktiviert beim bloßen Ändern der
  Vorgabe nichts mehr.
- **Verfügbarkeit:** Fällt die Modbus-Kommunikation aus, werden alle
  Entitäten `unavailable` statt alte Werte zu zeigen. Ein neuer
  „Verbunden“-Binary-Sensor meldet den Bus-Status.
- **Fehler-Sensor:** Neuer Problem-Binary-Sensor, aktiv bei
  Fehler-Statuscodes der Wallbox (0xF1–0xFB).
- Übersetzungen Deutsch/Englisch, HACS-Struktur, Codeowner.

Nicht enthalten, weil die Register im bisherigen Protokoll nicht belegt
sind: Energiezähler und Spannungen. Die Leistung wird wie bisher aus den
Phasenströmen berechnet (Summe × 230 V). Wer die Register kennt, ist
herzlich eingeladen, ein Issue oder einen Pull Request zu öffnen.

## Entitäten

| Entität | Beschreibung |
|---|---|
| `sensor.abl_emh2_status` | Status als Klartext |
| `sensor.abl_emh2_evcc_ladestatus` | IEC-61851-Status A/B/C für evcc |
| `sensor.abl_emh2_strom_l1/l2/l3` | Phasenströme in A |
| `sensor.abl_emh2_leistung` | Leistung in W (berechnet) |
| `sensor.abl_emh2_pwm_sollwert` | PWM-Tastverhältnis in % |
| `sensor.abl_emh2_stromvorgabe_rohwert` | Rohwert des Stromregisters (1000 = aus) |
| `binary_sensor.abl_emh2_verbunden` | Modbus-Verbindung ok |
| `binary_sensor.abl_emh2_fehler` | Wallbox meldet Fehler |
| `switch.abl_emh2_ladefreigabe` | Laden freigeben/sperren |
| `number.abl_emh2_stromvorgabe` | Gewünschte Stromvorgabe 6–16 A |

Hinweis: Die Stromvorgabe wirkt sofort, wenn die Freigabe an ist. Ist die
Freigabe aus, wird sie nur gespeichert und beim nächsten Freigeben
verwendet – genau so, wie evcc es erwartet.

## Installation

### HACS (empfohlen)

1. HACS → Integrationen → **„ABL eMH2“ suchen**
2. „ABL eMH2 Modbus ASCII“ installieren, Home Assistant neu starten
3. Einstellungen → Geräte & Dienste → Integration hinzufügen → **ABL eMH2**

Falls die Integration in HACS noch nicht auffindbar ist, geht es als
Fallback über ein benutzerdefiniertes Repository:
HACS → Integrationen → ⋮ → **Benutzerdefinierte Repositories**, URL
`https://github.com/Speedafix/ha-abl-emh2`, Kategorie **Integration**,
danach wie oben installieren.

### Manuell

Ordner `custom_components/abl_emh2` in das `custom_components`-Verzeichnis
deiner Home-Assistant-Konfiguration kopieren und neu starten.

### Einrichtung

Seriellen Port wählen (z. B. `/dev/ttyACM0`), Baudrate 38400, Modbus-ID
(Standard 1). Das Abfrageintervall lässt sich in den Optionen der
Integration einstellen (5–60 s, Standard 8 s).

## Was Version 2.1 verbessert

- Jeder Lese-/Schreibbefehl wird wie bei evcc zweimal ausgeführt, die
  Antwort des zweiten Vorgangs wird geprüft.
- Status E0 (Steckdose deaktiviert): Das Abfragen schreibt nie an die
  Wallbox. Aufgeweckt wird die Steckdose nur beim bewussten Einschalten
  der Ladefreigabe (Version 2.2).
- Phasenströme: Die Wallbox liefert sie in der Reihenfolge L3/L2/L1,
  die Sensoren ordnen sie korrekt zu (bitte mit bekannter Phasenlast
  verifizieren).
- Robuste Wiederverbindung, wenn der RS485-Adapter ausfällt.
- Stromvorgabe bleibt nach einem Neustart erhalten (Standard 6 A,
  keine Ladefreigabe beim Neustart).

## evcc-Hinweise

Die Integration liefert alles, was evcc als Custom Charger braucht:
Status (A/B/C), Freigabe-Schalter, Stromvorgabe und Ladeleistung.
Wichtig für saubere Überschussregelung: In evcc die Ladeleistung
(`sensor.abl_emh2_leistung`) als Charger-Meter verdrahten, damit evcc die
tatsächliche Leistung sieht statt zu schätzen.

## Spenden

Diese Integration ist ein privates Hobbyprojekt. Wenn sie dir hilft,
freue ich mich über eine kleine Spende:

- [GitHub Sponsors](https://github.com/sponsors/Speedafix)

## Lizenz

MIT, siehe [LICENSE](LICENSE). Kein offizielles ABL-Produkt, Nutzung auf
eigene Gefahr.
