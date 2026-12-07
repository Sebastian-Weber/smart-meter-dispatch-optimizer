# ⚡ Smart-Meter Field Service Dispatch Optimizer

Dieser Prototyp plant Einsätze von Service-Techniker:innen im Smart-Meter-Rollout automatisch um, wenn jemand kurzfristig ausfällt.

## 🎯 Problemstellung

Wenn ein Techniker kurzfristig ausfällt, bleiben seine Termine offen, und die Disposition muss sie schnell auf andere Kolleg:innen verteilen. Passiert das unter Zeitdruck, entstehen leicht Leerfahrten und Verzögerungen. Dieser Prototyp zeigt, wie sich solche Einsätze mit Live-Daten aus dem ERP und einer einfachen Geodaten-Auswertung in wenigen Sekunden neu zuweisen lassen, ohne dass die Entscheidung der Disposition aus der Hand genommen wird.

## ✨ Lösungsansatz

Der Prototyp verbindet Live-Daten aus Odoo mit einer Auswertung von Entfernung und Auslastung, damit die Disposition schnell entscheiden kann, wer einen offenen Einsatz übernimmt. Dabei geht das Skript in vier Schritten vor:

1. Das Skript liest Ressourcen (`resource.resource`) und Schichten (`planning.slot`) aus Odoo aus und erkennt offene Einsätze, zu denen es den Kundenstandort und die benötigte Qualifikation kennt.
2. Für alle verfügbaren Techniker:innen berechnet es die Anfahrtsdistanz mit der Haversine-Formel (Luftlinie zwischen zwei Koordinaten auf der Erdkugel, ohne Straßenverlauf und Verkehr) und berücksichtigt, wie viele Termine sie an dem Tag schon haben.
3. Daraus entsteht ein Ranking, das die Disposition prüft, bevor die Zuweisung ins ERP zurückgeschrieben wird.
4. Damit das Tool auch ohne laufende Odoo-Instanz funktioniert, speichert es einen anonymisierten Snapshot in `odoo_snapshot.json`.

## 🔄 Ausblick

Der Prototyp berücksichtigt bisher nur zwei Kriterien: Distanz und Auslastung. In der Praxis spielen weitere Faktoren eine Rolle, aus denen sich folgende Fragen ergeben:

1. **Vorab-Check:** Lassen sich Probleme vor Ort vermeiden, wenn Kund:innen schon bei der Buchung ein Foto ihres Zählerschranks hochladen?
2. **Erweitertes Scoring:** Wie lassen sich Auftragsart (Neubau oder Altbau), Folgetermin, Verkehr, Zeitfenster der Kund:innen und Material im Fahrzeug in das Ranking einbeziehen?
3. **Datenanalyse:** In welchen Regionen, zu welchen Uhrzeiten oder bei welchen Gebäudetypen kommt es laut ERP-Daten häufig zu Verspätungen?
4. **Rückfrage statt Zuweisung:** Wie können Techniker:innen eine Umplanung erst bestätigen, bevor der Termin veröffentlicht und der Kunde informiert wird?

## 🧪 Test-Setup und Exploration in Odoo 20.0

In einer Testinstanz wurden drei fiktive Techniker:innen im Raum Köln/Bonn angelegt (Lukas, Max und Sarah), die alle die Qualifikation `Smart-Meter-Installation` haben.

![Techniker-Ressourcen und Planungsentwurf in Odoo](assets/1-mock-ressources-technicians-created.jpg)
*Techniker:innen mit schraffiertem Planungsentwurf für Lukas*

Für Lukas wurde zusätzlich ein eigener Benutzerzugang eingerichtet, um zu prüfen, wie sich seine Ansicht (`Mein Schichtplan`) von der Gesamtansicht der Disposition unterscheidet.

![Benutzerprofil des Test-Technikers Lukas](assets/4_mock-user-lukas-technician-profile.jpg)
*Benutzerzugang für Lukas mit Rolle User*

![Disponentensicht mit Odoo-Chat an Lukas](assets/3_mock-techniker-lukas-calendar.jpg)
*Gesamtansicht der Disposition mit Chat an Lukas*

Dabei hat sich herausgestellt, dass Entwürfe (`1_draft`) für Techniker:innen unsichtbar bleiben, während veröffentlichte Schichten (`published`) im Kalender erscheinen und automatisch eine E-Mail mit PDF-Bericht auslösen.

![Benachrichtigung per E-Mail mit PDF-Planungsbericht](assets/2_mock-techniker.lukas-odoo-account-confirmation-email-received.jpg)
*E-Mail mit Planungsbericht nach der Veröffentlichung*

## 🔍 Was mir beim Testen aufgefallen ist

Odoo kennt im Standard nur zwei Zustände: Entweder ist eine Schicht ein unsichtbarer Entwurf, oder sie ist verbindlich veröffentlicht. Um die UX bei kurzfristigen Umplanungen zu verbessern, fehlt eine unverbindliche Rückfrage an einzelne Techniker:innen. Ich habe bewusst darauf verzichtet, dafür ein eigenes Frontend zu bauen, weil ich nicht weiß, wie Techniker:innen im Alltag tatsächlich arbeiten. Bevor man das gestaltet, sollte man mit ihnen sprechen und die folgenden offenen Fragen klären:

* Wie sieht ihr Ablauf zwischen zwei Einsätzen aus, und wie viel Zeit und Empfang haben sie dann?
* Über welchen Kanal bekommen sie Rückfragen am liebsten, per Anruf, im Odoo-Chat, über einen Messenger oder als Push-Nachricht?
* Wie viel Mitsprache wünschen sie sich, und ab wann ist eine direkte Zuweisung für alle einfacher?

## 🛠️ Technik

* Odoo 20.0 XML-RPC API (Planung, Außendienst)
* Python 3 (`xmlrpc.client`, `math`, `json`, `pathlib`)
* Zugangsdaten in `.env`, ausgeschlossen über `.gitignore`

## 🚀 Starten

```bash
git clone https://github.com
cd smart-meter-dispatch-optimizer
python optimize_dispatch.py
```

Wer eine eigene Odoo-Instanz anbinden möchte, legt eine `.env` mit `ODOO_URL`, `ODOO_DB`, `ODOO_USER` und `ODOO_API_KEY` an. Ohne diese Datei läuft das Skript mit dem Snapshot.
