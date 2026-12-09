# Verbindungstest: Dieses Skript meldet sich bei Odoo an und gibt alle
# Schichten aus der Planung im Terminal aus. Es liest nur und ändert nichts.

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import xmlrpc.client

# 1. .env-Datei sicher laden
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

# 2. Mit Odoo verbinden
# Über die "common"-Schnittstelle meldet man sich an. Bei Erfolg liefert
# Odoo die ID des Benutzers zurück, sonst False.
common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
uid = common.authenticate(DB, USERNAME, API_KEY, {})

if uid:
  print(f"✅ Verbunden mit Odoo 20.0! User-ID: {uid}\n")

  # Über die "object"-Schnittstelle liest und schreibt man Daten
  models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

  # Verfügbare Felder in Odoo 20.0 prüfen, damit nichts crasht
  # Nicht jede Odoo-Version hat dieselben Felder. Deshalb fragt das Skript
  # zuerst ab, welche Felder es bei den Schichten (planning.slot) gibt.
  available_fields = models.execute_kw(
      DB, uid, API_KEY, "planning.slot", "fields_get", [], {"attributes": []}
  ).keys()

  # Diese Felder möchten wir gern auslesen
  desired_fields = [
      "id",
      "name",
      "resource_id",
      "resource_ids",
      "employee_id",
      "partner_id",
      "role_id",
      "start_datetime",
      "end_datetime",
      "allocated_hours",
      "state",
  ]
  # Nur die Felder behalten, die es in dieser Odoo-Instanz wirklich gibt
  valid_fields = [f for f in desired_fields if f in available_fields]

  # Alle Schichten mit diesen Feldern laden. [[]] heißt: ohne Filter.
  slots = models.execute_kw(
      DB,
      uid,
      API_KEY,
      "planning.slot",
      "search_read",
      [[]],
      {"fields": valid_fields},
  )

  # Odoo liefert Zeiten in UTC. Damit man sie mit der Planung vergleichen
  # kann, kommen Start und Ende zusätzlich in Ortszeit dazu. Die Originalwerte
  # bleiben unverändert, so sieht man weiterhin, was die API liefert.
  def to_local(value):
    if not value:
      return None
    utc = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    return f"{utc.replace(tzinfo=timezone.utc).astimezone():%d.%m.%Y %H:%M}"

  for slot in slots:
    if "start_datetime" in slot:
      slot["start_ortszeit"] = to_local(slot["start_datetime"])
    if "end_datetime" in slot:
      slot["end_ortszeit"] = to_local(slot["end_datetime"])

  # Ergebnis lesbar im Terminal ausgeben
  print(f"📋 Gefundene Einsätze in Odoo: {len(slots)}")
  print("   start/end_datetime in UTC, start/end_ortszeit wie in der Planung\n")
  print(json.dumps(slots, indent=2, ensure_ascii=False))
else:
  # Anmeldung hat nicht geklappt, z. B. falscher API-Schlüssel
  print("❌ Verbindung fehlgeschlagen.")