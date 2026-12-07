# 🚀 Smart-Meter Dispatch Assistant

**Ausfallplanung mit Odoo**

Dieser Prototyp plant Einsätze von Service-Techniker:innen im Smart-Meter-Rollout automatisch um, wenn jemand kurzfristig ausfällt.

## 🎯 Problemstellung

Wenn ein Techniker kurzfristig ausfällt, bleiben seine Termine offen, und die Disposition muss sie schnell auf andere Kolleg:innen verteilen. Passiert das unter Zeitdruck, entstehen leicht Leerfahrten und Verzögerungen. Dieser Prototyp zeigt, wie sich solche Einsätze mit Live-Daten aus dem ERP und einer einfachen Geodaten-Auswertung in wenigen Sekunden neu zuweisen lassen, ohne dass die Entscheidung der Disposition aus der Hand genommen wird.

## ⚙️ Lösungsansatz

Der Prototyp verbindet Live-Daten aus Odoo mit einer Auswertung von Entfernung und Auslastung, damit die Disposition schnell entscheiden kann, wer einen offenen Einsatz übernimmt. Dabei geht das Skript in vier Schritten vor:

1. Das Skript liest Ressourcen (`resource.resource`) und Schichten (`planning.slot`) aus Odoo aus und erkennt offene Einsätze, denen noch niemand zugewiesen ist.
2. Für alle Techniker:innen berechnet es die Anfahrtsdistanz mit der Haversine-Formel (Luftlinie zwischen zwei Koordinaten auf der Erdkugel, ohne Straßenverlauf und Verkehr) und berücksichtigt, wie viele Einsätze ihnen bereits zugewiesen sind. Die Standorte sind dafür als feste Koordinaten im Raum Köln/Bonn hinterlegt.
3. Daraus entsteht ein Ranking, nach dem das Skript die Techniker:innen der Reihe nach anfragt und den Einsatz in Odoo als Entwurf vormerkt. Sagt jemand zu, wird die Schicht veröffentlicht. Sagen alle ab, geht der Einsatz zurück an die Disposition.
4. Bei jeder Verbindung speichert das Skript die geladenen Daten in `odoo_snapshot.json`. Damit es auch ohne Odoo-Instanz läuft, liegt im Repo ein Snapshot mit fiktiven Testdaten.

## 📋 Test-Setup und Exploration in Odoo 20.0

### 1. Techniker:innen anlegen

In einer Testinstanz wurden drei fiktive Techniker:innen im Raum Köln/Bonn angelegt (Lukas, Max und Sarah), die alle die Qualifikation `Smart-Meter-Installation` haben. Für Lukas wurde ein Einsatz als Entwurf eingeplant.

<p>
  <img src="assets/1_mock-ressources-technicians-created.jpg" alt="Techniker-Ressourcen und Planungsentwurf in Odoo" width="600"><br>
  <em>Planungsansicht mit Lukas, Max und Sarah und einem schraffierten Entwurf für Lukas</em>
</p>

<br>

### 2. Benutzerzugang für Lukas

Für Lukas wurde ein eigener Benutzerzugang angelegt, per E-Mail eingeladen und mit seiner Planungsressource verknüpft. So lässt sich prüfen, wie sich seine Ansicht (`Mein Schichtplan`) von der Gesamtansicht der Disposition unterscheidet.

<p>
  <img src="assets/4_mock-user-lukas-technician-profile.jpg" alt="Benutzerprofil des Test-Technikers Lukas" width="600"><br>
  <em>Benutzerprofil von Lukas mit Status "Eingeladen" und Rolle "User"</em>
</p>

<br>

### 3. Disponentensicht mit Chat

In der Gesamtansicht sehen Disponent:innen alle Techniker:innen und ihre Einsätze. Über den integrierten Chat können sie Lukas direkt anschreiben, eine Rückfrage zu einem bestimmten Einsatz ist damit aber nicht verknüpft.

<p>
  <img src="assets/3_mock-techniker-lukas-calendar.jpg" alt="Disponentensicht mit Odoo-Chat an Lukas" width="600"><br>
  <em>Gesamtansicht der Disposition mit geöffnetem Chat an Lukas</em>
</p>

<br>

### 4. Schicht veröffentlichen

Anschließend wurde die Schicht veröffentlicht. Dabei hat sich herausgestellt, dass Entwürfe (`1_draft`) für Techniker:innen unsichtbar bleiben, während veröffentlichte Schichten (`2_published`) im Kalender erscheinen und automatisch eine E-Mail mit PDF-Bericht auslösen.

<p>
  <img src="assets/2_mock-techniker.lukas-odoo-account-confirmation-email-received.jpg" alt="Benachrichtigung per E-Mail mit PDF-Planungsbericht" width="600"><br>
  <em>E-Mail "Neue Schicht" mit angehängtem Planungsbericht als PDF</em>
</p>

<br>

## 🔄 Ablauf: Vom Anruf bis zur Zusage

Der folgende Durchlauf zeigt einen vollständigen Fall, von der Terminvereinbarung mit der Kundin bis zur Zusage eines Technikers. Die Antworten der Techniker:innen werden dabei im Terminal simuliert.

### 1. Ausgangslage

Lukas, Max und Sarah haben bereits je einen Einsatz in der Woche, offene Schichten gibt es keine.

<p>
  <img src="assets/flow_01_planning-initial-state.png" alt="Planungsansicht vor dem neuen Termin" width="600"><br>
  <em>Planung nach Ressource mit leerer Zeile "Offene Schichten"</em>
</p>

<br>

### 2. Termin anlegen

Nach einem Telefonat mit Familie Lindner wurde ein Termin für Dienstag, 08.12.2026, von 08:00 bis 10:00 Uhr mit der Rolle Smart-Meter-Installation angelegt. Eine Person wurde bewusst noch nicht eingetragen, und der Termin wurde als Entwurf gespeichert.

<p>
  <img src="assets/flow_02_dispatcher-creates-appointment.png" alt="Formular für den neuen Termin bei Familie Lindner" width="600"><br>
  <em>Neuer Termin mit Kunde, Zeitfenster und Rolle, aber ohne Ressource</em>
</p>

<br>

### 3. Offene Schicht

Der Termin erscheint am Dienstag in der Zeile "Offene Schichten" und wartet darauf, verteilt zu werden.

<p>
  <img src="assets/flow_03_open-shift-in-planning.png" alt="Offene Schicht am Dienstag in der Planung" width="600"><br>
  <em>Termin bei Familie Lindner als offene Schicht</em>
</p>

<br>

### 4. Daten aus Odoo auslesen

Mit `fetch_odoo.py` lässt sich prüfen, welche Daten das Skript aus Odoo bekommt. Beim Termin für Familie Lindner ist `resource_ids` leer, er gilt deshalb als offen.

<p>
  <img src="assets/flow_04_fetch-odoo-terminal.jpg" alt="Terminalausgabe von fetch_odoo.py" width="600"><br>
  <em>Alle Einsätze, wie sie über die XML-RPC API ankommen</em>
</p>

<br>

### 5. Ranking und erste Anfrage

`optimize_dispatch.py` bewertet alle Techniker:innen nach Entfernung und Auslastung. Lukas liegt mit 2,2 km Anfahrt vorn und wird zuerst angefragt. In Odoo wird der Termin für ihn als Entwurf vorgemerkt, sodass er ihn noch nicht sieht.

<p>
  <img src="assets/flow_05_dispatch-request-lukas.png" alt="Terminalausgabe mit Ranking und Anfrage an Lukas" width="600"><br>
  <em>Vorschlag und Anfrage an Lukas, das Skript wartet auf seine Antwort</em>
</p>

<br>

### 6. Absage und Zusage

Lukas sagt ab, deshalb geht die Anfrage automatisch an Max als Nächsten im Ranking. Max sagt zu, und das Skript veröffentlicht den Termin in Odoo.

<p>
  <img src="assets/flow_06_max-accepts-terminal.png" alt="Terminalausgabe mit Absage von Lukas und Zusage von Max" width="600"><br>
  <em>Lukas sagt ab, Max übernimmt den Einsatz</em>
</p>

<br>

### 7. Ergebnis in Odoo

Nach dem Neuladen steht der Termin veröffentlicht bei Max am Dienstag. Seine verfügbaren Stunden sind von 40 auf 38 gesunken.

<p>
  <img src="assets/flow_07_shift-assigned-max.png" alt="Planungsansicht mit dem Termin bei Max" width="600"><br>
  <em>Termin bei Familie Lindner ist jetzt Max zugewiesen und veröffentlicht</em>
</p>

<br>

## 💡 Was mir beim Testen aufgefallen ist

Odoo kennt im Standard nur zwei Zustände: Entweder ist eine Schicht ein unsichtbarer Entwurf, oder sie ist verbindlich veröffentlicht. Um die UX bei kurzfristigen Umplanungen zu verbessern, fehlt eine unverbindliche Rückfrage an einzelne Techniker:innen. Ich habe bewusst darauf verzichtet, dafür ein eigenes Frontend zu bauen, weil ich nicht weiß, wie Techniker:innen im Alltag tatsächlich arbeiten. Bevor man das gestaltet, sollte man mit ihnen sprechen und die folgenden offenen Fragen klären:

* Wie sieht ihr Ablauf zwischen zwei Einsätzen aus, und wie viel Zeit und Empfang haben sie dann?
* Über welchen Kanal bekommen sie Rückfragen am liebsten, per Anruf, im Odoo-Chat, über einen Messenger oder als Push-Nachricht?
* Wie viel Mitsprache wünschen sie sich, und ab wann ist eine direkte Zuweisung für alle einfacher?

## 🔭 Ausblick

Der Prototyp berücksichtigt bisher nur zwei Kriterien: Distanz und Auslastung. In der Praxis spielen weitere Faktoren eine Rolle, aus denen sich folgende Fragen ergeben:

1. **Vorab-Check:** Lassen sich Probleme vor Ort vermeiden, wenn Kund:innen schon bei der Buchung ein Foto ihres Zählerschranks hochladen?
2. **Erweitertes Scoring:** Wie lassen sich Qualifikation, Auftragsart (Neubau oder Altbau), Folgetermin, Verkehr, Zeitfenster der Kund:innen und Material im Fahrzeug in das Ranking einbeziehen?
3. **Datenanalyse:** In welchen Regionen, zu welchen Uhrzeiten oder bei welchen Gebäudetypen kommt es laut ERP-Daten häufig zu Verspätungen?
4. **Rückfrage statt Zuweisung:** Wie können Techniker:innen eine Umplanung erst bestätigen, bevor der Termin veröffentlicht und der Kunde informiert wird?

## 🛠️ Technik

* Odoo 20.0 XML-RPC API (Planung, Außendienst)
* Python 3 (`xmlrpc.client`, `math`, `json`, `os`, `pathlib`)
* Zugangsdaten in `.env`, ausgeschlossen über `.gitignore`

## ▶️ Starten

```bash
git clone https://github.com/Sebastian-Weber/smart-meter-dispatch-optimizer.git
cd smart-meter-dispatch-optimizer
python optimize_dispatch.py
```

Das Skript fragt im Terminal für jeden Kandidaten ab, ob er den Einsatz annimmt (`j`) oder ablehnt (`n`), und simuliert so die Rückfrage.

Ohne `.env` läuft es mit dem Snapshot. Wer eine eigene Odoo-Instanz anbinden möchte, legt eine `.env` mit `ODOO_URL`, `ODOO_DB`, `ODOO_USER` und `ODOO_API_KEY` an. In diesem Fall schreibt das Skript die Zuweisungen direkt in die Instanz zurück.

Mit `python fetch_odoo.py` lässt sich vorab prüfen, ob die Verbindung steht. Das Skript liest nur die Schichten aus und verändert nichts.
