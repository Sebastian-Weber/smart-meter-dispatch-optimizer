# ⚡ Smart-Meter Field Service Dispatch Optimizer (Odoo API + Python)

Ein datengestützter Prototyp zur automatisierten Einsatz- und Umplanung von Service-Techniker:innen im Smart-Meter-Rollout – entwickelt auf Basis der **Odoo 20.0 XML-RPC API** und Python.

## 🎯 Hintergrund & Problemstellung
Im operativen Alltag der Techniker-Disposition (Field Service Management) führen kurzfristige Ausfälle oder Terminverschiebungen schnell zu unproduktiven Leerfahrten und Verzögerungen beim Smart-Meter-Rollout. 

Dieses Projekt demonstriert, wie Disponent:innen durch eine Kombination aus **ERP-Live-Daten (Odoo)**, **Geodaten-Analyse** und **klarer UX-Entscheidungsunterstützung** offene Einsätze in Sekunden optimal neu zuweisen können.

## ✨ Funktionen
* **Odoo 20.0 Live-Integration:** Authentifizierung und Abruf von Ressourcen (`resource.resource`) und Schichten (`planning.slot`) über die offene XML-RPC-Schnittstelle.
* **Automatisches Engpass- & Ausfall-Detection:** Erkennt ungeplante/offene Einsätze inklusive Kundenstandort und benötigter Qualifikation (z. B. *Smart-Meter-Installation*).
* **Geodaten- & Kapazitäts-Scoring:** Berechnet die Anfahrtsdistanz (Haversine-Formel) sowie die aktuelle Auslastung der verfügbaren Techniker:innen im Einsatzgebiet (z. B. Raum Köln/Bonn).
* **Decision Support & Live-Writeback:** Erstellt ein transparentes Ranking für die Disposition und kann die optimale Zuweisung optional direkt über die API ins Odoo-ERP zurückschreiben.
* **Offline-Snapshot-Fallback:** Speichert automatisch einen anonymisierten JSON-Snapshot (`odoo_snapshot.json`), sodass das Tool auch ohne aktive ERP-Instanz reproduzierbar ausgeführt werden kann.

## 🛠️ Tech-Stack
* **ERP / FSM:** Odoo 20.0 (Module: *Planung / Außendienst*)
* **Backend & Analytics:** Python 3 (Standardbibliothek: `xmlrpc.client`, `math`, `json`, `pathlib`)
* **Sicherheit:** Trennung von Zugangsdaten über `.env` und `.gitignore`

## 🚀 Schnellstart
1. Repository klonen:
   ```bash
   git clone https://github.com
   cd smart-meter-dispatch-optimizer
   ```
2. Optional: `.env`-Datei mit eigenen Odoo-Zugangsdaten anlegen (`ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_API_KEY`). Ohne `.env` startet das Skript automatisch im reproduzierbaren Snapshot-Modus.
3. Optimizer ausführen:
   ```bash
   python optimize_dispatch.py
   ```
