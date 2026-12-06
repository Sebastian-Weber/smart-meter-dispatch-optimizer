from datetime import datetime
import json
import math
import os
from pathlib import Path
import xmlrpc.client

# 1. .env laden
env_path = Path(__file__).parent / ".env"
if env_path.exists():
  for line in env_path.read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#") and "=" in line:
      key, value = line.strip().split("=", 1)
      os.environ[key.strip()] = value.strip()

URL = os.getenv("ODOO_URL")
DB = os.getenv("ODOO_DB")
USERNAME = os.getenv("ODOO_USER")
API_KEY = os.getenv("ODOO_API_KEY")
TEST_TECH_LUKAS_EMAIL = os.getenv(
    "TEST_TECH_LUKAS_EMAIL", "lukas.test@example.com"
)

# Geodaten-Mapping für realistische Distanz-Optimierung (Raum Köln/NRW)
REGION_COORDS = {
    "Köln-Deutz": (50.9355, 6.9735),
    "Köln-Kalk": (50.9380, 7.0050),
    "Köln-Ehrenfeld": (50.9485, 6.9178),
    "Bonn": (50.7374, 7.0982),
}

def calculate_distance_km(coord1, coord2):
  R = 6371.0
  lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
  lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])
  dlat, dlon = lat2 - lat1, lon2 - lon1
  a = (
      math.sin(dlat / 2) ** 2
      + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
  )
  return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)

def run_optimizer(auto_assign_in_odoo=False):
  try:
    common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
    uid = common.authenticate(DB, USERNAME, API_KEY, {})
    if not uid:
      raise ConnectionError("Odoo Login fehlgeschlagen.")
    models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

    # Techniker (Ressourcen) aus Odoo laden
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
    snapshot = {"resources": resources, "slots": slots}
    (Path(__file__).parent / "odoo_snapshot.json").write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("📡 Live-Daten aus Odoo geladen & Snapshot gespeichert.\n")

  except Exception as e:
    print(f"⚠️ Nutze lokalen Snapshot (Offline-Modus): {e}\n")
    snapshot = json.loads(
        (Path(__file__).parent / "odoo_snapshot.json").read_text(
            encoding="utf-8"
        )
    )
    resources = snapshot["resources"]
    slots = snapshot["slots"]

  # Techniker-Profil mit Start-Standort & Test-Account-Info anreichern
  base_locations = ["Köln-Kalk", "Köln-Ehrenfeld", "Bonn"]
  tech_profiles = {}
  for idx, res in enumerate(resources):
    loc = base_locations[idx % len(base_locations)]
    # Verknüpft den angelegten Odoo-Test-User für Lukas
    test_email = (
        TEST_TECH_LUKAS_EMAIL
        if "Lukas" in res["name"]
        else f"{res['name'].split()[0].lower()}@example.com"
    )
    tech_profiles[res["id"]] = {
        "id": res["id"],
        "name": res["name"],
        "base_location": loc,
        "coords": REGION_COORDS[loc],
        "email": test_email,
        "assigned_slots": [],
    }

  # Bestehende Schichten den Technikern zuordnen & offene Schichten finden
  open_slots = []
  for slot in slots:
    if not slot["resource_ids"]:
      open_slots.append(slot)
    else:
      for r_id in slot["resource_ids"]:
        if r_id in tech_profiles:
          tech_profiles[r_id]["assigned_slots"].append(slot)

  print(f"👷 Aktive Techniker im Feld: {len(tech_profiles)}")
  for t in tech_profiles.values():
    print(
        f"   - {t['name']} (Standort: {t['base_location']}) |"
        f" Geplante Einsätze: {len(t['assigned_slots'])}"
    )

  print(f"\n🚨 Offene / Ungeplante Einsätze: {len(open_slots)}")

  for open_slot in open_slots:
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
    target_coords = REGION_COORDS["Köln-Deutz"]
    for region, coords in REGION_COORDS.items():
      if region in customer_name:
        target_coords = coords

    # Kandidaten bewerten (Auslastung + Entfernung)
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

    candidates.sort(key=lambda x: x["score"])

    print("\n   📊 Entscheidungs-Matrix (UX Decision Support):")
    for rank, c in enumerate(candidates, 1):
      print(
          f"      #{rank} {c['name']} ({c['base']}) -> Anfahrt:"
          f" {c['distance_km']} km | Aktuelle Einsätze: {c['current_jobs']} |"
          f" Score: {c['score']}"
      )

    # Interaktive UX-Simulation: Was passiert bei Annahme vs. Ablehnung?
    assigned = False
    for rank, candidate in enumerate(candidates, 1):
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
      choice = (
          input(
              f"      👉 Reaktion von {candidate['name']} simulieren ([j] ="
              " ✅ Annehmen / [n] = ❌ Ablehnen): "
          )
          .strip()
          .lower()
      )

      if choice == "j":
        print(f"\n   🎉 {candidate['name']} hat den Einsatz ANGENOMMEN!")
        print(
            f"      -> Automatische Kunden-Info an {customer_name}: 'Ihr"
            f" Techniker {candidate['name']} ist bestätigt.'"
        )
        if auto_assign_in_odoo and URL:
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
        break
      else:
        print(
            f"      ⚠️ {candidate['name']} hat ABGELEHNT. Eskaliere automatisch"
            " an nächsten Kandidaten..."
        )

    if not assigned:
      print(
          "\n   🚨 ESKALATION AN DISPOSITION: Alle Kandidaten haben abgelehnt"
          " – manuelle Umplanung mit Kunden nötig!"
      )
      if auto_assign_in_odoo and URL:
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

if __name__ == "__main__":

  # Mit True starten, damit du das Ergebnis live in deinem Odoo-Kalender siehst!
  run_optimizer(auto_assign_in_odoo=True)
