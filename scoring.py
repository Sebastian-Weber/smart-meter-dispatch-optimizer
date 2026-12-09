# Scoring: Bewertet Techniker:innen für einen offenen Einsatz.
# Harte Kriterien schließen jemanden aus (fehlende Qualifikation,
# Zeitkonflikt). Weiche Kriterien gehen als Minuten in einen Wert ein:
# je niedriger der Wert, desto besser passt die Person.

from datetime import datetime, timezone
import math

# --- Stammdaten ----------------------------------------------------------

# Feste Koordinaten (Breitengrad, Längengrad) für einige Orte im Raum
# Köln/Bonn. Odoo liefert in der Testinstanz keine Koordinaten.
REGION_COORDS = {
    "Köln-Deutz": (50.9355, 6.9735),
    "Köln-Kalk": (50.9380, 7.0050),
    "Köln-Ehrenfeld": (50.9485, 6.9178),
    "Bonn": (50.7374, 7.0982),
}

# Stammdaten der Techniker:innen. Standort, Qualifikationen und Material im
# Fahrzeug gibt es in der Odoo-Testinstanz nicht, deshalb stehen sie hier.
# Schlüssel ist der Vorname, so wie er in Odoo steht.
TECHNICIANS = {
    "Lukas": {
        "base": "Köln-Kalk",
        "qualifications": ["Smart-Meter-Installation"],
        "stock": ["Moderne Messeinrichtung", "Smart-Meter-Gateway"],
    },
    "Max": {
        "base": "Köln-Ehrenfeld",
        "qualifications": ["Smart-Meter-Installation"],
        "stock": ["Moderne Messeinrichtung"],
    },
    "Sarah": {
        "base": "Bonn",
        "qualifications": ["Smart-Meter-Installation", "Zählerschrank-Umbau"],
        "stock": [
            "Moderne Messeinrichtung",
            "Smart-Meter-Gateway",
            "Zählerschrank-Bausatz",
        ],
    },
}

# Anforderungen je Auftragsart. Die Auftragsart entspricht der Rolle in
# Odoo. Ein Zählerschrank-Umbau fällt vor allem im Altbau an, wenn der
# vorhandene Schrank nicht mehr den technischen Anforderungen entspricht.
JOB_TYPES = {
    "Smart-Meter-Installation": {
        "qualification": "Smart-Meter-Installation",
        "material": ["Moderne Messeinrichtung", "Smart-Meter-Gateway"],
    },
    "Zählerschrank-Umbau": {
        "qualification": "Zählerschrank-Umbau",
        "material": ["Moderne Messeinrichtung", "Zählerschrank-Bausatz"],
    },
}

# --- Gewichtung ----------------------------------------------------------

DETOUR_FACTOR = 1.3  # Straße ist länger als Luftlinie
CITY_SPEED_KMH = 30  # Durchschnittstempo im Stadtverkehr
RUSH_HOURS = [(7, 9), (16, 18)]  # Berufsverkehr (Ortszeit, Start bis Ende)
RUSH_FACTOR = 1.5  # Fahrzeit im Berufsverkehr
MINUTES_PER_JOB_SAME_DAY = 20  # Aufschlag je weiterem Einsatz am selben Tag
MISSING_MATERIAL_MINUTES = 30  # Umweg über das Lager
MIN_BUFFER_MINUTES = 30  # gewünschter Puffer zu Nachbarterminen
TIGHT_BUFFER_MINUTES = 15  # Aufschlag, wenn der Puffer knapp ist


# --- Hilfsfunktionen -----------------------------------------------------

def parse_odoo_time(value):
  # Odoo speichert Zeiten als Text in UTC, z. B. "2026-12-08 07:00:00".
  # Ohne Termin kommt False, dann wird None zurückgegeben.
  if not value:
    return None
  utc = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
  return utc.replace(tzinfo=timezone.utc)


def calculate_distance_km(coord1, coord2):
  # Luftlinie zwischen zwei Koordinaten in Kilometern (Haversine-Formel)
  R = 6371.0  # Erdradius in km
  lat1, lon1 = math.radians(coord1[0]), math.radians(coord1[1])
  lat2, lon2 = math.radians(coord2[0]), math.radians(coord2[1])
  dlat, dlon = lat2 - lat1, lon2 - lon1
  a = (
      math.sin(dlat / 2) ** 2
      + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
  )
  return round(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def is_rush_hour(start):
  # Liegt der Terminbeginn (Ortszeit) im Berufsverkehr?
  if not start:
    return False
  hour = start.astimezone().hour
  return any(begin <= hour < end for begin, end in RUSH_HOURS)


def travel_minutes(distance_km, start):
  # Geschätzte Fahrzeit: Luftlinie mal Umwegfaktor, im Berufsverkehr länger
  minutes = distance_km * DETOUR_FACTOR / CITY_SPEED_KMH * 60
  if is_rush_hour(start):
    minutes *= RUSH_FACTOR
  return round(minutes)


def target_location(customer_name):
  # Steht ein bekannter Ort im Kundennamen, z. B. "(Köln-Deutz)", wird er
  # genommen. Sonst gilt Köln-Deutz.
  for region in REGION_COORDS:
    if region in customer_name:
      return region
  return "Köln-Deutz"


def build_profile(resource, index):
  # Verbindet eine Ressource aus Odoo mit den Stammdaten von oben. Fehlt
  # jemand in TECHNICIANS, bekommt die Person der Reihe nach einen Standort
  # und gilt als für alles qualifiziert, damit niemand verloren geht.
  first = resource["name"].split(" (")[0].split()[0]
  fallback_bases = ["Köln-Kalk", "Köln-Ehrenfeld", "Bonn"]
  data = TECHNICIANS.get(first)
  if data is None:
    data = {
        "base": fallback_bases[index % len(fallback_bases)],
        "qualifications": None,  # None = keine Angabe, nicht prüfen
        "stock": None,
    }
  return {
      "id": resource["id"],
      "name": resource["name"],
      "base_location": data["base"],
      "coords": REGION_COORDS[data["base"]],
      "qualifications": data["qualifications"],
      "stock": data["stock"],
      "assigned_slots": [],
  }


# --- Bewertung -----------------------------------------------------------

def evaluate(tech, slot, role_name, customer_name):
  # Bewertet eine Person für einen offenen Einsatz. Ergebnis ist ein dict
  # mit Score, Fahrzeit, Hinweisen und ggf. dem Grund für den Ausschluss.
  start = parse_odoo_time(slot["start_datetime"])
  end = parse_odoo_time(slot["end_datetime"])
  job = JOB_TYPES.get(role_name, {"qualification": None, "material": []})

  result = {
      "id": tech["id"],
      "name": tech["name"],
      "base": tech["base_location"],
      "excluded": None,  # Grund, warum jemand nicht infrage kommt
      "notes": [],  # Hinweise, die den Wert erhöhen
      "missing_material": [],
  }

  # 1. Qualifikation (hartes Kriterium)
  quals = tech["qualifications"]
  if job["qualification"] and quals is not None:
    if job["qualification"] not in quals:
      result["excluded"] = f"keine Qualifikation für {role_name}"
      return result

  # 2. Zeitkonflikt mit eigenen Einsätzen (hartes Kriterium)
  #    und Puffer zu Terminen davor und danach (weiches Kriterium)
  same_day = 0
  tight = False
  if start and end:
    for other in tech["assigned_slots"]:
      o_start = parse_odoo_time(other["start_datetime"])
      o_end = parse_odoo_time(other["end_datetime"])
      if not o_start or not o_end:
        continue
      if o_start.astimezone().date() == start.astimezone().date():
        same_day += 1
      if o_start < end and start < o_end:
        local = o_start.astimezone()
        result["excluded"] = (
            f"hat zur selben Zeit schon einen Einsatz"
            f" ({local:%H:%M} bis {o_end.astimezone():%H:%M} Uhr)"
        )
        return result
      gap = min(
          abs((start - o_end).total_seconds()),
          abs((o_start - end).total_seconds()),
      ) / 60
      if gap < MIN_BUFFER_MINUTES:
        tight = True
  else:
    # Ohne Termin zählt die gesamte Auslastung
    same_day = len(tech["assigned_slots"])

  # 3. Entfernung und Fahrzeit, im Berufsverkehr länger
  target = target_location(customer_name)
  distance = calculate_distance_km(tech["coords"], REGION_COORDS[target])
  minutes = travel_minutes(distance, start)
  score = minutes
  result["distance_km"] = distance
  result["travel_min"] = minutes
  result["rush_hour"] = is_rush_hour(start)

  # 4. Auslastung am selben Tag
  result["jobs_same_day"] = same_day
  score += same_day * MINUTES_PER_JOB_SAME_DAY

  # 5. Knapper Puffer zum Termin davor oder danach
  if tight:
    score += TIGHT_BUFFER_MINUTES
    result["notes"].append(
        f"weniger als {MIN_BUFFER_MINUTES} Min. Puffer zum Nachbartermin"
    )

  # 6. Material im Fahrzeug
  if tech["stock"] is not None:
    missing = [m for m in job["material"] if m not in tech["stock"]]
    if missing:
      score += MISSING_MATERIAL_MINUTES
      result["missing_material"] = missing
      result["notes"].append(
          f"{', '.join(missing)} fehlt im Fahrzeug, Umweg übers Lager"
      )

  # Fahrzeit für die Anfrage an die Techniker:in: Der Umweg übers Lager ist
  # schon eingerechnet, damit die Nachricht nur eine Zahl nennen muss.
  result["arrival_min"] = minutes + (
      MISSING_MATERIAL_MINUTES if result["missing_material"] else 0
  )
  result["score"] = score
  return result


def rank(techs, slot, role_name, customer_name):
  # Bewertet alle Personen und trennt in Kandidat:innen und Ausgeschlossene
  results = [evaluate(t, slot, role_name, customer_name) for t in techs]
  candidates = sorted(
      (r for r in results if not r["excluded"]), key=lambda r: r["score"]
  )
  excluded = [r for r in results if r["excluded"]]
  return candidates, excluded
