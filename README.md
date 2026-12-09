# 📆🚚 Dispatch Assistant v2.0

**Terminausfallplanung mit Odoo**

Dieser Prototyp plant Einsätze von Service-Techniker:innen im Smart-Meter-Rollout automatisch um, wenn jemand kurzfristig ausfällt.

## 🎯 Problemstellung

Wenn ein Techniker kurzfristig ausfällt, bleiben seine Termine offen, und die Disposition muss sie schnell auf andere Kolleg:innen verteilen. Passiert das unter Zeitdruck, entstehen leicht Leerfahrten und Verzögerungen. Dieser Prototyp zeigt, wie sich solche Einsätze mit Live-Daten aus dem ERP und einer einfachen Geodaten-Auswertung in wenigen Sekunden neu zuweisen lassen, ohne dass die Entscheidung der Disposition aus der Hand genommen wird.

## ⚙️ Lösungsansatz

Der Prototyp verbindet Live-Daten aus Odoo mit einer Auswertung von Entfernung und Auslastung, damit die Disposition schnell entscheiden kann, wer einen offenen Einsatz übernimmt. Dabei geht das Skript in vier Schritten vor:

1. Das Skript liest Ressourcen (`resource.resource`) und Schichten (`planning.slot`) aus Odoo aus und erkennt offene Einsätze, denen noch niemand zugewiesen ist.
2. Es bewertet alle Techniker:innen für den offenen Einsatz. Welche Kriterien dabei einfließen, hängt von der Version ab (siehe unten).
3. Daraus entsteht ein Ranking, nach dem das Skript die Techniker:innen der Reihe nach anfragt und den Einsatz in Odoo als Entwurf vormerkt. Sagt jemand zu, wird die Schicht veröffentlicht. Sagen alle ab, geht der Einsatz zurück an die Disposition.
4. Bei jeder Verbindung speichert das Skript die geladenen Daten in `odoo_snapshot.json`. Damit es auch ohne Odoo-Instanz läuft, liegt im Repo ein Snapshot mit fiktiven Testdaten.

## 🌿 Versionen

Der Prototyp liegt in zwei Versionen vor:

| | v1.0 Basisversion | v2.0 Erweiterte Version |
|---|---|---|
| Branch | `basic-version` | `main` |
| Entfernung | Luftlinie in km (Haversine-Formel) | geschätzte Fahrzeit in Minuten, mit Umwegfaktor 1,3 für den Straßenverlauf und Faktor 1,5 im Berufsverkehr |
| Auslastung | +5 je zugewiesenem Einsatz | +20 Min. je weiterem Einsatz am selben Tag |
| Qualifikation | wird nicht geprüft | Ausschluss, wenn die Qualifikation für die Auftragsart fehlt |
| Zeitkonflikt | wird nicht geprüft | Ausschluss bei Überschneidung, +15 Min. bei weniger als 30 Min. Puffer zum Nachbartermin |
| Material im Fahrzeug | wird nicht geprüft | +30 Min. für den Umweg übers Lager, Hinweis für die Disposition, Lagerhinweis an die Techniker:in erst nach der Zusage |
| Ausgabe | Ranking aller Techniker:innen | Ranking plus Liste "Nicht verfügbar" mit Begründung |

Die **Basisversion (v1.0)** zeigt den Kern der Idee: offene Einsätze erkennen, ein einfaches Ranking bilden und die Techniker:innen der Reihe nach anfragen.

Die **erweiterte Version (v2.0)** lagert die Bewertung in `scoring.py` aus. Wer die Qualifikation für die Auftragsart nicht hat oder zur selben Zeit schon einen Einsatz hat, wird mit Begründung ausgeschlossen. Standorte, Qualifikationen und Fahrzeugbestand sind dafür als fiktive Stammdaten im Raum Köln/Bonn hinterlegt, weil die Odoo-Testinstanz diese Angaben nicht liefert.

## 📋 Test-Setup in Odoo 20.0

In einer Testinstanz wurden drei fiktive Techniker:innen im Raum Köln/Bonn mit der Qualifikation `Smart-Meter-Installation` angelegt, für Lukas zusätzlich ein eigener Benutzerzugang. Beim Testen hat sich gezeigt, dass Entwürfe (`1_draft`) für Techniker:innen unsichtbar bleiben, während veröffentlichte Schichten (`2_published`) im Kalender erscheinen und automatisch eine E-Mail mit PDF-Bericht auslösen. Über den integrierten Chat lassen sich Techniker:innen zwar direkt anschreiben, eine Rückfrage zu einem bestimmten Einsatz ist damit aber nicht verknüpft.

## 🔄 Ablauf in v1.0: Vom Anruf bis zur Zusage

Der folgende Durchlauf zeigt einen vollständigen Fall, von der Terminvereinbarung mit der Kundin bis zur Zusage eines Technikers. Die Antworten der Techniker:innen werden dabei im Terminal simuliert.

Die Screenshots stammen aus der **Basisversion (v1.0)**. In v2.0 wird Lukas nicht angefragt, weil sich laut Snapshot sein Einsatz am Dienstag (09:00 bis 11:00 Uhr) mit dem Termin bei Familie Lindner überschneidet. Wie der Ablauf in v2.0 aussieht, zeigt der Abschnitt danach.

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

## 🔄 Ablauf in v2.0: Ausschluss, Absage und Weitergabe

Termin anlegen und Daten auslesen laufen wie in v1.0. Der Termin bei Familie Lindner liegt diesmal am Dienstag, 08.12.2026, von 10:00 bis 12:00 Uhr.

### 1. Ausgangslage

Der Termin steht in "Offene Schichten". Lukas hat am selben Tag bereits einen Einsatz von 09:00 bis 11:00 Uhr, der sich mit dem Termin überschneidet.

<p>
  <img src="assets/flow_v2_04_open-shift-lukas-busy.png" alt="Offene Schicht am Dienstag und Einsatz von Lukas am selben Tag" width="600"><br>
  <em>Offener Termin bei Familie Lindner, darunter der Einsatz von Lukas</em>
</p>

<br>

### 2. Bewertung und erste Anfrage

Lukas steht unter "Nicht verfügbar", weil er zur selben Zeit schon einen Einsatz hat. Max liegt mit 11 Min. Fahrzeit vorn, obwohl ihm ein Smart-Meter-Gateway im Fahrzeug fehlt. Den Umweg übers Lager rechnet das Skript mit 30 Min. ein. Diesen Hinweis sieht nur die Disposition. Die Anfrage an Max nennt nur Zeit, Ort, Auftrag und die Fahrzeit von ca. 41 Min., in der der Umweg schon enthalten ist.

<p>
  <img src="assets/flow_v2_05_ranking-request-max.png" alt="Terminalausgabe mit Vorschlag, Nicht verfügbar und Anfrage an Max" width="600"><br>
  <em>Vorschlag mit Max und Sarah, Lukas mit Begründung ausgeschlossen</em>
</p>

<br>

### 3. Absage und Weitergabe

Max sagt ab, das Skript fragt Sarah an. Sie hat mit 62 Min. die längste Anfahrt, ist aber verfügbar und hat alles Material dabei. Sie sagt zu, und der Einsatz wird in Odoo veröffentlicht.

<p>
  <img src="assets/flow_v2_06_max-declines-sarah-accepts.png" alt="Terminalausgabe mit Absage von Max und Zusage von Sarah" width="600"><br>
  <em>Absage von Max, Weitergabe an Sarah und Zusage</em>
</p>

<br>

### 4. Ergebnis in Odoo

Der Einsatz steht jetzt in der Zeile von Sarah, die Zeile "Offene Schichten" ist leer.

<p>
  <img src="assets/flow_v2_07_shift-assigned-sarah.png" alt="Planung mit dem Einsatz bei Sarah" width="600"><br>
  <em>Einsatz bei Familie Lindner ist Sarah zugewiesen</em>
</p>

<br>

## 💡 Was mir beim Testen aufgefallen ist

Odoo kennt im Standard nur zwei Zustände: Entweder ist eine Schicht ein unsichtbarer Entwurf, oder sie ist verbindlich veröffentlicht. Um die UX bei kurzfristigen Umplanungen zu verbessern, fehlt eine unverbindliche Rückfrage an einzelne Techniker:innen. Ich habe bewusst darauf verzichtet, dafür ein eigenes Frontend zu bauen, weil ich nicht weiß, wie Techniker:innen im Alltag tatsächlich arbeiten. Bevor man das gestaltet, sollte man mit ihnen sprechen und die folgenden offenen Fragen klären:

* Wie sieht ihr Ablauf zwischen zwei Einsätzen aus, und wie viel Zeit und Empfang haben sie dann?
* Über welchen Kanal bekommen sie Rückfragen am liebsten, per Anruf, im Odoo-Chat, über einen Messenger oder als Push-Nachricht?
* Wie viel Mitsprache wünschen sie sich, und ab wann ist eine direkte Zuweisung für alle einfacher?

In v2.0 habe ich zuerst alle Informationen in die Anfrage gepackt, also auch den Hinweis, dass Max das Gateway im Lager abholen muss. Beim Durchspielen fiel auf, dass Max diese Information für seine Entscheidung nicht braucht. Wenn er gerade installiert oder fährt, belastet ihn jedes zusätzliche Detail, und wenn er absagt, hat er es umsonst gelesen. Deshalb sind die Informationen jetzt nach Empfänger getrennt:

| Empfänger | Bekommt |
|---|---|
| Disposition | vollständiges Ranking mit Wert, "Nicht verfügbar" mit Begründung, Hinweise wie fehlendes Material |
| Techniker:in, Anfrage | wann, wo, was und die Fahrzeit, in die ein Umweg übers Lager schon eingerechnet ist |
| Techniker:in, nach der Zusage | was vorher im Lager abzuholen ist |

## 🔭 Ausblick

Der Prototyp berücksichtigt bisher nur zwei Kriterien: Distanz und Auslastung. In der Praxis spielen weitere Faktoren eine Rolle, aus denen sich folgende Fragen ergeben:

1. **Vorab-Check:** Lassen sich Probleme vor Ort vermeiden, wenn Kund:innen schon bei der Buchung ein Foto ihres Zählerschranks hochladen?
2. **Erweitertes Scoring (umgesetzt):** Qualifikation je Auftragsart, Zeitkonflikte, Puffer zum Folgetermin, Berufsverkehr und Material im Fahrzeug fließen inzwischen in das Ranking ein. Offen ist noch eine echte Routenberechnung statt der Schätzung über die Luftlinie.
3. **Datenanalyse:** In welchen Regionen, zu welchen Uhrzeiten oder bei welchen Gebäudetypen kommt es laut ERP-Daten häufig zu Verspätungen?
4. **Rückfrage statt Zuweisung:** Wie können Techniker:innen eine Umplanung erst bestätigen, bevor der Termin veröffentlicht und der Kunde informiert wird?
5. **Forecasting & Kapazitätsplanung:** Wie lassen sich historische Auftrags-, Sales- und Einsatzdaten aus dem ERP nutzen, um regionale Nachfrage-Spitzen, Ausfallwahrscheinlichkeiten und den Hardware-Bedarf mehrere Wochen im Voraus zu prognostizieren, sodass Pufferzeiten und Kapazitäten geplant werden können, bevor Engpässe entstehen?



## 🛠️ Technik

* Odoo 20.0 XML-RPC API (Planung, Außendienst)
* Python 3 (`xmlrpc.client`, `math`, `json`, `os`, `pathlib`, `datetime`)
* Zugangsdaten in `.env`, ausgeschlossen über `.gitignore`

## ▶️ Starten

```bash
git clone https://github.com/Sebastian-Weber/smart-meter-dispatch-optimizer.git
cd smart-meter-dispatch-optimizer
python optimize_dispatch.py
```

Damit startet v2.0. Für die Basisversion v1.0 vorher den Branch wechseln:

```bash
git checkout basic-version
python optimize_dispatch.py
```

Das Skript fragt im Terminal für jeden Kandidaten ab, ob er den Einsatz annimmt (`j`) oder ablehnt (`n`), und simuliert so die Rückfrage.

Ohne `.env` läuft es mit dem Snapshot. Wer eine eigene Odoo-Instanz anbinden möchte, legt eine `.env` mit `ODOO_URL`, `ODOO_DB`, `ODOO_USER` und `ODOO_API_KEY` an. In diesem Fall schreibt das Skript die Zuweisungen direkt in die Instanz zurück.

Mit `python fetch_odoo.py` lässt sich vorab prüfen, ob die Verbindung steht. Das Skript liest nur die Schichten aus und verändert nichts.
