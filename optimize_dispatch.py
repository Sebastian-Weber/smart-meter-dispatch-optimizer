# Dispatch Optimizer: Dieses Skript sucht offene Einsätze in der
# Odoo-Planung, bewertet alle Techniker:innen nach Entfernung und
# Auslastung und fragt sie der Reihe nach an, ob sie den Einsatz übernehmen.
# Die Antworten werden im Terminal simuliert (j = ja, n = nein).

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import xmlrpc.client

VERSION = "v1.0"

# 1. .env laden
# Die Zugangsdaten stehen in einer .env-Datei neben dem Skript, damit sie
# nicht im Code und nicht auf GitHub landen. Jede Zeile hat die Form
# NAME=WERT. Leere Zeilen und Kommentare (#) werden übersprungen.
env_path = Path(__file__).parent / ".env"
if env_path.exists():
  for line in env_path.read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#") and "=" in line:
      key, value = line.strip().split("=", 1)
      os.environ[key.strip()] = value.strip()

# Die Zugangsdaten aus der .env in Variablen übernehmen
URL = os.getenv("ODOO_URL")  # Adresse der Odoo-Instanz
DB = os.getenv("ODOO_DB")  # Name der Datenbank
USERNAME = os.getenv("ODOO_USER")  # Login, meist eine E-Mail-Adresse
API_KEY = os.getenv("ODOO_API_KEY")  # API-Schlüssel statt Passwort

# E-Mail-Adresse des Test-Accounts von Lukas. Steht sie nicht in der .env,
# wird eine Beispieladresse verwendet.
TEST_TECH_LUKAS_EMAIL = os.getenv(
    "TEST_TECH_LUKAS_EMAIL", "lukas.test@example.com"
)

# Geodaten-Mapping für realistische Distanz-Optimierung (Raum Köln/NRW)
# Feste Koordinaten (Breitengrad, Längengrad) für einige Orte. Odoo liefert
# im Test keine Koordinaten, deshalb sind sie hier hinterlegt.
REGION_COORDS = {
    "Köln-Deutz": (50.9355, 6.9735),
    "Köln-Kalk": (50.9380, 7.0050),
    "Köln-Ehrenfeld": (50.9485, 6.9178),
    "Bonn": (50.7374, 7.0982),
}

# --- Darstellung im Terminal -------------------------------------------

# Farben für das Terminal (ANSI-Codes). Unter Windows schaltet os.system("")
# die Farbunterstützung in der Konsole ein.
if os.name == "nt":
  os.system("")
BOLD, DIM, GREEN, RED, YELLOW, RESET = (
    "\033[1m", "\033[2m", "\033[32m", "\033[31m", "\033[33m", "\033[0m"
)

WEEKDAYS = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def heading(text):
  # Abschnittsüberschrift in Großbuchstaben und fett
  print(f"\n{BOLD}{text.upper()}{RESET}")


def short_name(name):
  # "Lukas (Techniker)" -> "Lukas"
  return name.split(" (")[0]


def customer_label(name):
  # "Familie Lindner (Köln-Deutz)" -> "Familie Lindner, Köln-Deutz"
  return name.replace(" (", ", ").rstrip(")")


def km(value):
  # 2.2 -> "2,2 km"
  return f"{value:.1f}".replace(".", ",") + " km"


def to_local(odoo_value):
  # Odoo speichert Zeiten in UTC. Hier wird in die Ortszeit des Rechners
  # umgerechnet. Hat der Einsatz keinen Termin, kommt None zurück.
  if not odoo_value:
    return None
  utc = datetime.strptime(odoo_value, "%Y-%m-%d %H:%M:%S")
  return utc.replace(tzinfo=timezone.utc).astimezone()


def time_window(slot, short=False):
  # Lesbares Zeitfenster, z. B. "Di, 08.12.2026, 08:00 bis 10:00 Uhr"
  start = to_local(slot["start_datetime"])
  end = to_local(slot["end_datetime"])
  if not start or not end:
    return None
  day = WEEKDAYS[start.weekday()]
  date = start.strftime("%d.%m.") if short else start.strftime("%d.%m.%Y")
  return f"{day}, {date}, {start:%H:%M} bis {end:%H:%M} Uhr"


def ask_yes_no(question):
  # Fragt so lange nach, bis j oder n eingegeben wird
  while True:
    answer = input(f"  {question} [j/n]: ").strip().lower()
    if answer in ("j", "n"):
      return answer == "j"
    print(f"  {DIM}Bitte j für ja oder n für nein eingeben.{RESET}")


# --- Berechnung ----------------------------------------------------------

def calculate_distance_km(coord1, coord2):
  # Berechnet die Luftlinie zwischen zwei Koordinaten in Kilometern
  # (Haversine-Formel). Straßen und Verkehr spielen dabei keine Rolle.
  R = 6371.0  # Erdradius in km
  # Grad in Bogenmaß umrechnen, weil die Winkelfunktionen das brauchen
  lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
  lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])
  # Unterschied zwischen den beiden Punkten
  dlat, dlon = lat2 - lat1, lon2 - lon1
  a = (
      math.sin(dlat / 2) ** 2
      + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
  )
  # Ergebnis auf eine Nachkommastelle runden
  return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)

def run_optimizer(auto_assign_in_odoo=False):
  # Hauptablauf. Ist auto_assign_in_odoo True, schreibt das Skript die
  # Anfragen und Zusagen direkt in Odoo zurück. Bei False wird nur simuliert.

  # 2. Daten laden: zuerst live aus Odoo, sonst aus dem Snapshot
  try:
    # Bei Odoo anmelden
    common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
    uid = common.authenticate(DB, USERNAME, API_KEY, {})
    if not uid:
      raise ConnectionError("Odoo Login fehlgeschlagen.")
    models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

    # Techniker (Ressourcen) aus Odoo laden
    # Nur Ressourcen vom Typ "user", also Personen und keine Räume oder Geräte
    resources = models.execute_kw(
        DB,
        uid,
        API_KEY,
        "resource.resource",
        "search_read",
        [[("resource_type", "=", "user")]],
        {"fields": ["id", "name"]},
    )
    # Schichten aus Odoo laden
    # Alle Schichten mit Techniker, Kunde, Qualifikation, Zeit und Status
    slots = models.execute_kw(
        DB,
        uid,
        API_KEY,
        "planning.slot",
        "search_read",
        [[]],
        {
            "fields": [
                "id",
                "resource_ids",
                "partner_id",
                "role_id",
                "start_datetime",
                "end_datetime",
                "state",
            ]
        },
    )

    # Snapshot für GitHub-Offline-Modus sichern
    # Die geladenen Daten werden in odoo_snapshot.json gespeichert, damit
    # das Skript später auch ohne Odoo läuft. Achtung: Die Datei wird dabei
    # mit den echten Daten aus Odoo überschrieben.
    snapshot = {"resources": resources, "slots": slots}
    (Path(__file__).parent / "odoo_snapshot.json").write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    source_info = "Daten live aus Odoo geladen, Snapshot aktualisiert"

  except Exception as e:
    # Keine Verbindung möglich (z. B. keine .env vorhanden):
    # dann die gespeicherten Daten aus odoo_snapshot.json verwenden
    source_info = (
        "Keine Verbindung zu Odoo, es werden die gespeicherten Testdaten"
        " aus odoo_snapshot.json verwendet"
    )
    snapshot = json.loads(
        (Path(__file__).parent / "odoo_snapshot.json").read_text(
            encoding="utf-8"
        )
    )
    resources = snapshot["resources"]
    slots = snapshot["slots"]

  # Techniker-Profil mit Start-Standort & Test-Account-Info anreichern
  # Odoo liefert keinen Standort. Deshalb bekommt jede Person der Reihe nach
  # einen der drei Orte zugewiesen.
  base_locations = ["Köln-Kalk", "Köln-Ehrenfeld", "Bonn"]
  tech_profiles = {}
  for idx, res in enumerate(resources):
    loc = base_locations[idx % len(base_locations)]
    # Verknüpft den angelegten Odoo-Test-User für Lukas
    # Alle anderen bekommen eine Beispieladresse wie max@example.com
    test_email = (
        TEST_TECH_LUKAS_EMAIL
        if "Lukas" in res["name"]
        else f"{res['name'].split()[0].lower()}@example.com"
    )
    # Pro Person ein "Profil" mit allen Angaben, die später gebraucht werden
    tech_profiles[res["id"]] = {
        "id": res["id"],
        "name": res["name"],
        "base_location": loc,
        "coords": REGION_COORDS[loc],
        "email": test_email,
        "assigned_slots": [],  # wird gleich mit ihren Einsätzen gefüllt
    }

  # Bestehende Schichten den Technikern zuordnen & offene Schichten finden
  # Hat eine Schicht keine Person zugewiesen, gilt sie als offen.
  # Sonst wird sie bei der zugewiesenen Person eingetragen.
  open_slots = []
  for slot in slots:
    if not slot["resource_ids"]:
      open_slots.append(slot)
    else:
      for r_id in slot["resource_ids"]:
        if r_id in tech_profiles:
          tech_profiles[r_id]["assigned_slots"].append(slot)

  # Überblick im Terminal ausgeben
  # Kopfzeile mit Hinweis, woher die Daten stammen
  print(f"\n{BOLD}Smart-Meter Dispatch Assistant {VERSION}{RESET}")
  print(f"{DIM}{source_info}{RESET}")

  # Team mit Standort und Anzahl der zugewiesenen Einsätze
  heading("Team")
  for t in tech_profiles.values():
    count = len(t["assigned_slots"])
    label = "Einsatz" if count == 1 else "Einsätze"
    print(
        f"  {short_name(t['name']):<9}{t['base_location']:<18}{count} {label}"
    )

  if not open_slots:
    heading("Keine offenen Einsätze")
    print("  Alle Einsätze sind zugewiesen, es gibt nichts umzuplanen.\n")
    return

  heading(
      "1 offener Einsatz" if len(open_slots) == 1
      else f"{len(open_slots)} offene Einsätze"
  )

  # 3. Jeden offenen Einsatz einzeln bearbeiten
  for open_slot in open_slots:
    # Kundenname und Qualifikation aus der Schicht lesen. Odoo liefert sie
    # als [ID, Name], deshalb wird mit [1] der Name genommen.
    customer_name = (
        open_slot["partner_id"][1]
        if open_slot["partner_id"]
        else "Unbekannter Kunde"
    )
    role_name = open_slot["role_id"][1] if open_slot["role_id"] else "Standard"
    window = time_window(open_slot)
    print(f"  {BOLD}{customer_label(customer_name)}{RESET}")
    print(
        f"  {role_name} am {window}" if window
        else f"  {role_name}, Termin noch offen"
    )

    # Zielort bestimmen (Fallback Köln-Deutz)
    # Steht ein bekannter Ort im Kundennamen, z. B. "(Köln-Deutz)", werden
    # dessen Koordinaten genommen. Sonst gilt Köln-Deutz.
    target_coords = REGION_COORDS["Köln-Deutz"]
    for region, coords in REGION_COORDS.items():
      if region in customer_name:
        target_coords = coords

    # Kandidaten bewerten (Auslastung + Entfernung)
    # Score = Entfernung in km + 5 Punkte pro bereits zugewiesenem Einsatz.
    # Je niedriger der Score, desto besser passt die Person.
    candidates = []
    for tech in tech_profiles.values():
      dist_km = calculate_distance_km(tech["coords"], target_coords)
      workload = len(tech["assigned_slots"])
      score = round(dist_km + (workload * 5.0), 1)
      candidates.append({
          "id": tech["id"],
          "name": tech["name"],
          "base": tech["base_location"],
          "email": tech["email"],
          "distance_km": dist_km,
          "current_jobs": workload,
          "score": score,
      })

    # Nach Score sortieren: der beste Kandidat steht vorn
    candidates.sort(key=lambda x: x["score"])

    # Ranking im Terminal ausgeben
    # Vorschlag als Tabelle, beste Person zuerst
    heading("Vorschlag")
    print(f"  {DIM}#  Name     Anfahrt   Einsätze   Wert{RESET}")
    for rank, c in enumerate(candidates, 1):
      score = f"{c['score']:.1f}".replace(".", ",")
      print(
          f"  {rank}  {short_name(c['name']):<8}{km(c['distance_km']):>8}"
          f"{c['current_jobs']:>11}{score:>7}"
      )
    print(
        f"  {DIM}Wert = Anfahrt in km + 5 je Einsatz, niedrigster zuerst{RESET}"
    )

    # Interaktive UX-Simulation: Was passiert bei Annahme vs. Ablehnung?
    # Die Kandidaten werden in der Reihenfolge des Rankings angefragt,
    # bis jemand zusagt.
    assigned = False
    for rank, candidate in enumerate(candidates, 1):
      # So könnte die Anfrage auf dem Handy der Person aussehen
      # So könnte die Anfrage auf dem Handy der Person aussehen
      first = short_name(candidate["name"])
      heading(f"Anfrage {rank} von {len(candidates)} an {first}")
      when = time_window(open_slot, short=True)
      if when:
        # "Di, 08.12., 08:00 bis 10:00 Uhr" -> "am Di, 08.12., von 08:00 ..."
        day_date, hours = when.rsplit(", ", 1)
        when_text = f"am {day_date}, von {hours}"
      else:
        when_text = "zu einem noch offenen Termin"
      place = customer_label(customer_name).replace(", ", " in ")
      print(f'  "Hallo {first}, kannst Du {when_text}')
      print(f"   eine {role_name} bei {place} übernehmen?")
      print(f'   Die Anfahrt beträgt etwa {km(candidate["distance_km"])}."')

      # Vormerkung als Entwurf ('1_draft') in Odoo schreiben
      # Die Schicht wird der angefragten Person zugewiesen, bleibt aber ein
      # Entwurf. Für die Person ist sie damit noch unsichtbar.
      if auto_assign_in_odoo and URL:
        draft_title = (
            f"[ANGEFRAGT: {candidate['name']}] {customer_name} ({role_name})"
        )
        models.execute_kw(
            DB,
            uid,
            API_KEY,
            "planning.slot",
            "write",
            [
                [open_slot["id"]],
                {
                    # (6, 0, [ID]) heißt in Odoo: Zuweisung durch diese
                    # eine Person ersetzen
                    "resource_ids": [(6, 0, [candidate["id"]])],
                    "state": "1_draft",
                    "name": draft_title,
                },
            ],
        )
        print(
            f"  {DIM}In Odoo als Entwurf vorgemerkt, für {first} noch nicht"
            f" sichtbar.{RESET}"
        )

      # Simuliere Reaktion des Technikers im Terminal
      # Hier tippt man j (annehmen) oder n (ablehnen) ein
      print()
      if ask_yes_no(f"Sagt {first} zu?"):
        # Zusage: Einsatz ist vergeben, Kunde wird informiert
        print(f"  {GREEN}✓ {first} hat zugesagt.{RESET}")
        if auto_assign_in_odoo and URL:
          # Herausfinden, welche Status-Werte es in Odoo für Schichten gibt,
          # um den Wert für "veröffentlicht" zu finden
          state_info = models.execute_kw(
              DB,
              uid,
              API_KEY,
              "planning.slot",
              "fields_get",
              [["state"]],
              {"attributes": ["selection"]},
          )
          valid_states = [s[0] for s in state_info["state"]["selection"]]
          published_state = next(
              (s for s in valid_states if "publish" in s or s != "1_draft"),
              "2_published",
          )

          # Schicht veröffentlichen. Damit erscheint sie im Kalender der
          # Person, und Odoo verschickt die E-Mail mit dem PDF-Bericht.
          confirmed_title = (
              f"[BESTÄTIGT: {candidate['name']}] {customer_name} ({role_name})"
          )
          models.execute_kw(
              DB,
              uid,
              API_KEY,
              "planning.slot",
              "write",
              [
                  [open_slot["id"]],
                  {
                      "resource_ids": [(6, 0, [candidate["id"]])],
                      "state": published_state,
                      "name": confirmed_title,
                  },
              ],
          )
          print(
              f"    Der Einsatz ist in Odoo veröffentlicht, und {first} bekommt"
              " eine E-Mail mit dem Planungsbericht."
          )
        else:
          print(f"    {DIM}Simulation: In Odoo wurde nichts geändert.{RESET}")
        print(
            f"    Info an {customer_label(customer_name).split(', ')[0]}"
            f" (simuliert): Ihr Termin wird von {first} übernommen."
        )
        print()
        assigned = True
        break  # Einsatz ist vergeben, niemand weiteres wird angefragt
      else:
        # Absage: weiter mit der nächsten Person im Ranking
        print(f"  {RED}✗ {first} hat abgesagt.{RESET}", end="")
        if rank < len(candidates):
          nxt = short_name(candidates[rank]["name"])
          print(f" Weiter mit {nxt}.")
        else:
          print()

    # Haben alle abgesagt, geht der Einsatz zurück an die Disposition
    if not assigned:
      heading("Zurück an die Disposition")
      print(
          f"  {YELLOW}Niemand hat zugesagt.{RESET} Der Einsatz muss manuell"
          " geplant und mit dem Kunden abgestimmt werden."
      )
      if auto_assign_in_odoo and URL:
        print(
            "  In Odoo ist er als 'Manuelle Klärung nötig' markiert."
        )
      print()
      if auto_assign_in_odoo and URL:
        # Zuweisung in Odoo wieder entfernen und Schicht markieren.
        # (5, 0, 0) heißt in Odoo: alle zugewiesenen Personen entfernen.
        models.execute_kw(
            DB,
            uid,
            API_KEY,
            "planning.slot",
            "write",
            [
                [open_slot["id"]],
                {
                    "resource_ids": [(5, 0, 0)],
                    "state": "1_draft",
                    "name": f"[MANUELLE KLÄRUNG NÖTIG] {customer_name}",
                },
            ],
        )

# Startpunkt: Dieser Teil läuft, wenn man "python optimize_dispatch.py"
# aufruft.
if __name__ == "__main__":

  # Mit True starten, damit du das Ergebnis live in deinem Odoo-Kalender siehst!
  # Achtung: Mit True und einer .env werden Schichten in Odoo verändert.
  run_optimizer(auto_assign_in_odoo=True)