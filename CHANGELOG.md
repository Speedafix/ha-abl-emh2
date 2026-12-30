# Changelog

## 2.2.1 (2026-12-30)

- Mindestversion Home Assistant in `hacs.json` auf 2024.12.0 angehoben:
  Der Options-Flow nutzt das eingebaute `self.config_entry`, das ältere
  Versionen nicht bereitstellen (Hinweis aus dem HACS-Default-Review).

## 2.2.0 (2026-12-30)

- Options-Flow repariert: „Konfigurieren“ stürzte mit AttributeError ab
  (`self.config_entry` ist in aktuellem Home Assistant read-only).
- Abfragen schreibt nie mehr an die Wallbox: Bei Status E0 (Steckdose
  deaktiviert) wird nicht mehr automatisch aufgeweckt. Aufwecken
  passiert nur noch beim bewussten Einschalten der Ladefreigabe.
- Feldbezeichnungen für Einrichtungs- und Optionsformular
  (Deutsch/Englisch), keine rohen Schlüssel wie `scan_interval` mehr.
- README: Installation führt mit der HACS-Suche, benutzerdefiniertes
  Repository nur noch als Fallback.

## 2.1.1 (2026-12-30)

- Brand-Icon als echte PNG-Datei neu erzeugt (Hassfest-Fix für HACS-Default).

## 2.1.0 (2026-12-20)

- Doppelte Lese-/Schreibvorgänge wie evcc: Jeder Befehl wird zweimal
  ausgeführt, die Antwort des zweiten Vorgangs wird geprüft.
- Automatisches Aufwecken bei Status E0 (Steckdose deaktiviert):
  0xA1A1 auf Register 0x0005, zurück zu „Wartet auf Fahrzeug“
  (höchstens einmal pro Minute).
- Phasenströme korrigiert: Die Wallbox liefert L3/L2/L1, die
  Sensoren zeigen jetzt die richtige Phase (Gesamtleistung gleich).
  Bitte bei Gelegenheit mit bekannter Phasenlast verifizieren.
- Robuste Wiederverbindung nach RS485-Ausfall: Toter Stream wird
  erkannt, sauber geschlossen und neu verbunden.
- Stromvorgabe wird dauerhaft gespeichert und nach Neustart
  wiederhergestellt (Standard weiterhin sichere 6 A, keine
  Ladefreigabe beim Neustart).

## 2.0.0 (2026-12-20)

- Sicherer Ladestart: Freigabe schreibt die konfigurierte Stromvorgabe
  (Standard Minimum 6 A) in einem Zug mit; kein kurzzeitiger 16-A-Start
  mehr durch alte Registerwerte.
- Stromvorgabe ändern aktiviert die Ladefreigabe nicht mehr unbemerkt;
  der Wert wird gespeichert und beim Freigeben verwendet.
- Stromvorgabe-Entität zeigt die gewünschte Vorgabe statt des Rohwerts
  1000 im deaktivierten Zustand.
- Verfügbarkeit bei Modbus-Ausfall: Entitäten werden `unavailable`.
- Neu: Binary-Sensoren „Verbunden“ und „Fehler“ (Statuscodes 0xF1–0xFB).
- Übersetzungen Deutsch/Englisch, HACS-Struktur, README, Lizenz.

## 1.0.0

- Erste Version: Status, EVCC-Ladestatus A/B/C, Phasenströme, Leistung,
  PWM-Sollwert, Ladefreigabe und Stromvorgabe über Modbus ASCII.
