# ⚡ Smart-Meter Field Service Dispatch Optimizer (Odoo API + Python)

Ein datengestützter Prototyp zur automatisierten Einsatz- und Umplanung von Service-Techniker:innen im Smart-Meter-Rollout – entwickelt auf Basis der **Odoo 20.0 XML-RPC API** und Python.

## 🎯 Hintergrund & Problemstellung
Im operativen Alltag der Techniker-Disposition (Field Service Management) führen kurzfristige Ausfälle oder Terminverschiebungen schnell zu unproduktiven Leerfahrten und Verzögerungen beim Smart-Meter-Rollout. 

Dieses Projekt demonstriert, wie Disponent:innen durch eine Kombination aus **ERP-Live-Daten (Odoo)**, **Geodaten-Analyse** und **klarer Entscheidungsunterstützung** offene Einsätze in Sekunden optimal neu zuweisen können – und dient gleichzeitig als Diskussionsgrundlage für eine nutzerzentrierte Prozessgestaltung im Außendienst.

## ✨ Funktionen
* **Odoo 20.0 Live-Integration:** Authentifizierung und Abruf von Ressourcen (`resource.resource`) und Schichten (`planning.slot`) über die offene XML-RPC-Schnittstelle.
* **Automatisches Engpass- & Ausfall-Detection:** Erkennt ungeplante/offene Einsätze inklusive Kundenstandort und benötigter Qualifikation (z. B. *Smart-Meter-Installation*).
* **Geodaten- & Kapazitäts-Scoring:** Berechnet die Anfahrtsdistanz (Haversine-Formel) sowie die aktuelle Auslastung der verfügbaren Techniker:innen im Einsatzgebiet (z. B. Raum Köln/Bonn).
* **Human-in-the-Loop Simulation & Live-Writeback:** Erstellt ein transparentes Ranking für die Disposition, simuliert eine zweistufige Rückfrage-Logik und kann die Zuweisung live ins Odoo-ERP zurückschreiben.
* **Offline-Snapshot-Fallback:** Speichert automatisch einen anonymisierten JSON-Snapshot (`odoo_snapshot.json`), sodass das Tool auch ohne aktive ERP-Instanz reproduzierbar ausgeführt werden kann.

## 🧪 Test-Setup & ERP-Simulation (Odoo 20.0)
Um den End-to-End-Prozess aus beiden Perspektiven (Disposition & Außendienst) realistisch nachzustellen, wurde in einer Odoo-20.0-Testinstanz folgendes Setup aufgebaut und getestet:
* **Techniker-Ressourcen & Accounts:** Drei fiktive Techniker:innen im Raum Köln/Bonn (*Lukas, Max, Sarah*) inklusive hinterlegter Einsatzorte und Qualifikationen (`Smart-Meter-Installation`).
* **Rollen-, Rechte- & Kalender-Test:** Für den Test-Techniker *Lukas* wurde ein eigener Odoo-Benutzerzugang über E-Mail-Einladung angelegt und mit seiner Planungs-Ressource verknüpft, um die reduzierte Einzelansicht (`Mein Schichtplan`) im Vergleich zur Disponenten-Gesamtansicht zu validieren.
* **Status- & Benachrichtigungs-Flow (`1_draft` vs. `published`):** Verifizierung des Standard-Verhaltens in Odoo – Entwürfe (`1_draft`) bleiben für Techniker:innen im Feld verborgen, während veröffentlichte Schichten (`published`) verbindlich im Kalender erscheinen und automatisch eine Benachrichtigungs-E-Mail inklusive PDF-Planungsbericht auslösen.

### 📸 Visuelle Dokumentation (End-to-End-Simulation)

| 1. Ressourcen & Planungs-Entwurf (`1_draft`) | 2. Disponenten-Sicht & Integrierter Chat |
| :---: | :---: |
| ![Odoo Planungs-Entwurf](assets/1-mock-ressources-technicians-created.jpg) | ![Disponenten-Board und Chat](assets/3_mock-techniker-lukas-calendar.jpg) |
| *Techniker-Ressourcen & schraffierte Vormerkung im Kalender* | *Gesamtübersicht mit Odoo-Discuss-Chat an Lukas* |

| 3. Automatisierter E-Mail- & PDF-Versand | 4. Test-Techniker Setup (Odoo Benutzer) |
| :---: | :---: |
| ![Odoo E-Mail Benachrichtigung](assets/2_mock-techniker.lukas-odoo-account-confirmation-email-received.jpg) | ![Odoo Test-User Lukas](assets/4_mock-user-lukas-technician-profile.jpg) |
| *Automatischer Schichtplan-Bericht bei Veröffentlichung* | *Anlage & Rechtevergabe für Test-Techniker Lukas* |

## 🔍 UX-Erkenntnisse & Diskussionsgrundlage (UX Research vor UI-Entwicklung)
Während der Umsetzung dieses Prototyps zeigte sich eine zentrale Usability-Lücke im Standard-ERP:
* **Einseitige Benachrichtigung statt interaktiver Rückfrage:** Standard-Odoo unterscheidet lediglich zwischen unsichtbaren Entwürfen (`1_draft`) und verbindlich veröffentlichten Schichten (`published`, inkl. E-Mail/PDF). Eine gezielte, unverbindliche 1:1-Rückfrage an einen einzelnen Techniker bei kurzfristigen Umplanungen existiert out-of-the-box nicht.
* **Bewusster Verzicht auf vorschnelles UI-Prototyping:** Anstatt ohne reale Nutzerdaten ein separates Web-Frontend oder eine zusätzliche App zu bauen, setzt an dieser Stelle **UX Research im Feld** an.
* **Offene Fragen für die gemeinsame Gestaltung mit Team & Techniker:innen:**
  1. **Nutzungskontext im Alltag:** Wie sieht der reale Arbeitsablauf der Techniker:innen im Fahrzeug zwischen zwei Einsätzen oder vor Ort am Zählerschrank aus (Zeitdruck, kognitive Last, Mobilfunkempfang)?
  2. **Kanal- & Tool-Präferenzen:** Über welchen Kanal funktionieren kurzfristige Rückfragen im Alltag am reibungslosesten (z. B. direkter Anruf durch die Disposition, integrierter Odoo-Live-Chat, bestehende Messenger wie WhatsApp/Teams/Slack oder mobile Push-Benachrichtigungen), ohne zusätzliche Logins zu erzwingen?
  3. **Autonomie vs. Planbarkeit:** Wie viel Mitspracherecht wünschen sich Techniker:innen bei kurzfristigen Umplanungen, und ab wann ist eine direkte Zuweisung durch die Disposition effizienter?

## 🛠️ Tech-Stack
* **ERP / FSM:** Odoo 20.0 (Module: *Planung / Außendienst*)
* **Backend & Analytics:** Python 3 (`xmlrpc.client`, `math`, `json`, `pathlib`)
* **Sicherheit:** Trennung von Zugangsdaten über `.env` und `.gitignore`

## 🚀 Schnellstart
1. Repository klonen:
   ```bash
   git clone https://github.com
   cd smart-meter-dispatch-optimizer
   ```
2. Optional: `.env`-Datei mit eigenen Odoo-Zugangsdaten anlegen (`ODOO_URL`, `ODOO_DB`, `ODOO_USER`, `ODOO_API_KEY`). Ohne `.env` startet das Skript automatisch im reproduzierbaren Snapshot-Modus (`odoo_snapshot.json`).
3. Optimizer ausführen:
   ```bash
   python optimize_dispatch.py
   ```
