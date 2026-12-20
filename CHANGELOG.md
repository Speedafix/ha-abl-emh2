# Changelog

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
