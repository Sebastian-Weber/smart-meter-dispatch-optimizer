# ⚡ Smart-Meter Field Service Dispatch Optimizer (Odoo API + Python)

Ein datengestützter Prototyp zur automatisierten Einsatz- und Umplanung von Service-Techniker:innen im Smart-Meter-Rollout – entwickelt auf Basis der **Odoo 20.0 XML-RPC API** und Python.

## 🎯 Hintergrund & Problemstellung
Im operativen Alltag der Techniker-Disposition (Field Service Management) führen kurzfristige Ausfälle, Terminverschiebungen oder unerwartete Hindernisse vor Ort schnell zu unproduktiven Leerfahrten und Verzögerungen beim Smart-Meter-Rollout. 

Dieses Projekt demonstriert am konkreten Szenario eines **kurzfristigen Techniker-Ausfalls**, wie Disponent:innen durch eine Kombination aus **ERP-Live-Daten (Odoo)**, **Geodaten-Analyse** und **klarer Entscheidungsunterstützung** offene Einsätze in Sekunden optimal neu zuweisen können – und dient gleichzeitig als strukturierte Diskussionsgrundlage für eine nutzerzentrierte Prozessgestaltung im Außendienst.

## ✨ Funktionen des Prototyps
* **Odoo 20.0 Live-Integration:** Authentifizierung und Abruf von Ressourcen (`resource.resource`) und Schichten (`planning.slot`) über die offene XML-RPC-Schnittstelle.
* **Automatisches Engpass- & Ausfall-Detection:** Erkennt ungeplante/offene Einsätze inklusive Kundenstandort und benötigter Qualifikation (z. B. *Smart-Meter-Installation*).
* **Geodaten- & Kapazitäts-Scoring:** Berechnet die Anfahrtsdistanz (Haversine-Formel) sowie die aktuelle Auslastung der verfügbaren Techniker:innen im Einsatzgebiet (z. B. Raum Köln/Bonn).
* **Human-in-the-Loop Simulation & Live-Writeback:** Erstellt ein transparentes Ranking für die Disposition, simuliert eine zweistufige Rückfrage-Logik und kann die Zuweisung live ins Odoo-ERP zurückschreiben.
* **Offline-Snapshot-Fallback:** Speichert automatisch einen anonymisierten JSON-Snapshot (`odoo_snapshot.json`), sodass das Tool auch ohne aktive ERP-Instanz reproduzierbar ausgeführt werden kann.

## 🔄 Ganzheitlicher Best-Practice-Workflow (End-to-End-Prozessdesign)
Damit die Einsatzplanung beim Wachstum eines Techniker-Teams nicht nur verwaltet, sondern aktiv verbessert und automatisiert wird, verbindet das Konzept **Prozess-UX**, **Operative Disposition** und **Data Analytics** in vier Phasen:

### 1. Prävention vor dem Einsatz (Kunden-UX & Vorab-Check)
* **Digitaler Vorab-Check (z. B. Foto vom Zählerschrank):** Kund:innen laden bereits bei der Terminbuchung ein Foto des Zählerschranks und der Einbausituation hoch.
* **Nutzen im Feld:** Überraschungen vor Ort (veraltete Technik, Platzmangel, fehlender Mobilfunkempfang für das Smart-Meter-Gateway) werden vorab erkannt – dadurch lassen sich realistischere Zeitfenster planen und die richtige Hardware (Zählertyp, Antennen) direkt einpacken.

### 2. Intelligentes Scoring bei Ausfällen & Umplanungen (Real-World Constraints)
Während der aktuelle Prototyp Distanz und offene Terminanzahl berechnet, fließen in einer ausgebauten Dispositions-Logik weitere operative Faktoren ein:
* **Auftragskomplexität & Erfahrungswerte:** Unterscheidung zwischen Standard-Tausch (z. B. Neubau, 45 Min.) und komplexem Einbau (Altbau/Keller, 2–3 Std.) inklusive des Erfahrungslevels der jeweiligen Techniker:innen.
* **Chain-Routing (Vorher-Nachher-Kette):** Berücksichtigung nicht nur der Anfahrt *zum* Notfall-Kunden, sondern auch der Weiterfahrt *zum anschließenden Folgetermin* sowie realer Verkehrsengpässe (z. B. Rheinbrücken/Rushhour im Raum Köln/NRW).
* **Zeitfenster & Kunden-Flexibilität:** Gewichtung zwischen harten Terminfenstern (Kunde hat sich freigenommen) und flexiblen Zeitfenstern (Homeoffice), unter Einhaltung von Pausen- und Arbeitszeiten.
* **Material- & Qualifikations-Match:** Abgleich, ob der Ersatz-Techniker die nötige Zertifizierung und den passenden Smart-Meter-Typ aktuell im Fahrzeug mitführt.

### 3. Human-in-the-Loop statt „Termine reindrücken“ (Techniker-UX)
* **Frust minimieren durch Mitsprache:** Techniker:innen bekommen kurzfristige Umplanungen nicht ungefragt und verbindlich in den Kalender gedrückt, sondern erhalten zunächst eine transparente Anfrage mit Kontext (Entfernung, geschätzte Dauer, Zeitfenster).
* **Proaktive Kundenkommunikation:** Erst nach Bestätigung durch den Techniker wird der Termin verbindlich veröffentlicht und der Kunde transparent informiert – bei Absage eskaliert das System automatisch an den nächsten Kandidaten oder zurück an die Disposition.

### 4. Kontinuierliche Prozessverbesserung (Data Analytics)
* **Engpässe messbar machen:** Auswertung wiederkehrender Muster aus den ERP-Daten (z. B. *Welche Regionen, Uhrzeiten oder Gebäudetypen führen am häufigsten zu Verspätungen oder Terminabbrüchen?*), um Pufferzeiten und Checklisten gemeinsam mit dem Team datenbasiert nachzuschärfen.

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

