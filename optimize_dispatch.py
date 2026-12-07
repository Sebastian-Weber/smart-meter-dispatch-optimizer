# Dispatch Optimizer: Dieses Skript sucht offene Einsätze in der
# Odoo-Planung, bewertet alle Techniker:innen nach Entfernung und
# Auslastung und fragt sie der Reihe nach an, ob sie den Einsatz übernehmen.
# Die Antworten werden im Terminal simuliert (j = ja, n = nein).

from datetime import datetime
import json
import math
import os
from pathlib import Path
import xmlrpc.client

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
    print("📡 Live-Daten aus Odoo geladen & Snapshot gespeichert.\n")

  except Exception as e:
    # Keine Verbindung möglich (z. B. keine .env vorhanden):
    # dann die gespeicherten Daten aus odoo_snapshot.json verwenden
    print(f"⚠️ Nutze lokalen Snapshot (Offline-Modus): {e}\n")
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
  print(f"👷 Aktive Techniker im Feld: {len(tech_profiles)}")
  for t in tech_profiles.values():
    print(
        f"   - {t['name']} (Standort: {t['base_location']}) |"
        f" Geplante Einsätze: {len(t['assigned_slots'])}"
    )

  print(f"\n🚨 Offene / Ungeplante Einsätze: {len(open_slots)}")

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
    print(
        f"\n👉 Analysiere Einsatz ID #{open_slot['id']}: {customer_name}"
        f" [{role_name}]"
    )
    print(
        f"   Zeitfenster: {open_slot['start_datetime']} bis"
        f" {open_slot['end_datetime']}"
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
    print("\n   📊 Entscheidungs-Matrix (UX Decision Support):")
    for rank, c in enumerate(candidates, 1):
      print(
          f"      #{rank} {c['name']} ({c['base']}) -> Anfahrt:"
          f" {c['distance_km']} km | Aktuelle Einsätze: {c['current_jobs']} |"
          f" Score: {c['score']}"
      )

    # Interaktive UX-Simulation: Was passiert bei Annahme vs. Ablehnung?
    # Die Kandidaten werden in der Reihenfolge des Rankings angefragt,
    # bis jemand zusagt.
    assigned = False
    for rank, candidate in enumerate(candidates, 1):
      # So könnte die Anfrage auf dem Handy der Person aussehen
      print(
          f"\n   📱 UX-WORKFLOW (Stufe {rank} – 1-Klick-Anfrage an"
          f" {candidate['name']}):"
      )
      print(
          f"      Push-Nachricht: 'Hi {candidate['name'].split()[0]},"
          f" Notfall-Einsatz bei {customer_name} ({candidate['distance_km']} km"
          f" entfernt) am {open_slot['start_datetime'][:10]} ("
          f"{open_slot['start_datetime'][11:16]}-"
          f"{open_slot['end_datetime'][11:16]} Uhr). Kannst du übernehmen?'"
      )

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
            f"      🔄 Odoo-Status: Vorgemerkt für {candidate['name']} als"
            " Entwurf ('1_draft')."
        )

      # Simuliere Reaktion des Technikers im Terminal
      # Hier tippt man j (annehmen) oder n (ablehnen) ein
      choice = (
          input(
              f"      👉 Reaktion von {candidate['name']} simulieren ([j] ="
              " ✅ Annehmen / [n] = ❌ Ablehnen): "
          )
          .strip()
          .lower()
      )

      if choice == "j":
        # Zusage: Einsatz ist vergeben, Kunde wird informiert
        print(f"\n   🎉 {candidate['name']} hat den Einsatz ANGENOMMEN!")
        print(
            f"      -> Automatische Kunden-Info an {customer_name}: 'Ihr"
            f" Techniker {candidate['name']} ist bestätigt.'"
        )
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
              f"      ✅ ODOO LIVE-UPDATE: Einsatz #{open_slot['id']} steht"
              f" jetzt als VERÖFFENTLICHT ('{published_state}') bei"
              f" {candidate['name']}!"
          )
          print(
              "      📧 Odoo-Benachrichtigung & PDF-Planungsbericht"
              f" verknüpft mit Test-Account: {candidate['email']}"
          )
        assigned = True
        break  # Einsatz ist vergeben, niemand weiteres wird angefragt
      else:
        # Absage: weiter mit der nächsten Person im Ranking
        print(
            f"      ⚠️ {candidate['name']} hat ABGELEHNT. Eskaliere automatisch"
            " an nächsten Kandidaten..."
        )

    # Haben alle abgesagt, geht der Einsatz zurück an die Disposition
    if not assigned:
      print(
          "\n   🚨 ESKALATION AN DISPOSITION: Alle Kandidaten haben abgelehnt"
          " – manuelle Umplanung mit Kunden nötig!"
      )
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
