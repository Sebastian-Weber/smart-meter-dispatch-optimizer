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

### 5. Ausfall simulieren und Skript ausführen

Um einen kurzfristigen Ausfall nachzustellen, wurde Lukas aus dem Einsatz bei Familie Lindner (Köln-Deutz) herausgenommen, sodass der Einsatz wieder offen war. Anschließend wurde `optimize_dispatch.py` gestartet. Das Skript erstellt ein Ranking der Techniker:innen und fragt sie der Reihe nach an. Im Terminal lässt sich simulieren, ob jemand zusagt oder absagt.

<p>
  <img src="assets/5_mock-dispatch-assistant-terminal-ranking.jpg" alt="Terminalausgabe mit Ranking und Anfrage an die Techniker:innen" width="600"><br>
  <em>Ranking nach Entfernung und Auslastung, Absage von Lukas und Zusage von Max</em>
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