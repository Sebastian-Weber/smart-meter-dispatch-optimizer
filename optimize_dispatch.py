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

  # Techniker-Profil mit Start-Standort anreichern (Simulation Stammdaten)
  base_locations = ["Köln-Kalk", "Köln-Ehrenfeld", "Bonn"]
  tech_profiles = {}
  for idx, res in enumerate(resources):
    loc = base_locations[idx % len(base_locations)]
    tech_profiles[res["id"]] = {
        "id": res["id"],
        "name": res["name"],
        "base_location": loc,
        "coords": REGION_COORDS[loc],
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
      # Score: Niedriger ist besser (gewichtet Distanz + aktuelle Auslastung)
      score = round(dist_km + (workload * 5.0), 1)
      candidates.append({
          "id": tech["id"],
          "name": tech["name"],
          "base": tech["base_location"],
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

    winner = candidates[0]
    print(
        f"\n   ✅ EMPFEHLUNG: Zuweisung an **{winner['name']}** (kürzeste"
        f" Anfahrt: {winner['distance_km']} km)."
    )

    # UX-Workflow: Human-in-the-Loop statt Zwangszuweisung
    print(f"\n   📱 UX-WORKFLOW (1-Klick-Anfrage an {winner['name']}):")
    print(
        f"      Push-Nachricht: 'Hi {winner['name'].split()[0]}, Notfall-Einsatz"
        f" in {customer_name} ({winner['distance_km']} km entfernt) im"
        f" Zeitfenster {open_slot['start_datetime'][11:16]}-"
        f"{open_slot['end_datetime'][11:16]} Uhr. Kannst du übernehmen?'"
    )
    print(
        "      Aktionen im Techniker-UI: [ ✅ Einsatz annehmen ]  [ ❌"
        " Ablehnen (Nächster Kandidat) ]"
    )

    # Optional: Als unverbindlichen Entwurf ('1_draft') in Odoo vormerken
    if auto_assign_in_odoo and URL:
      ux_status_title = (
          f"[ANGEFRAGT: {winner['name']}] {customer_name} ({role_name})"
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
                  "resource_ids": [(6, 0, [winner["id"]])],
                  "state": (
                      "1_draft"
                  ),  # Bewusst NICHT 'published', bis Techniker bestätigt!
                  "name": ux_status_title,
              },
          ],
      )
      print(
          f"\n   🔄 ODOO-UPDATE: Einsatz #{open_slot['id']} wurde als"
          " Entwurf ('1_draft') vorgemerkt."
      )
      print(
          f"      -> Sichtbar für Disposition als '{ux_status_title}', aber"
          " noch nicht verbindlich im Kalender veröffentlicht."
      )


if __name__ == "__main__":
  # Zuerst als reine Entscheidungshilfe (Dry-Run) ausführen:
  run_optimizer(auto_assign_in_odoo=False)
