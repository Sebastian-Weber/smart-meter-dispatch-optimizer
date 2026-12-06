import json
import os
from pathlib import Path
import xmlrpc.client

# 1. .env-Datei sicher laden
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

# 2. Mit Odoo verbinden
common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
uid = common.authenticate(DB, USERNAME, API_KEY, {})

if uid:
  print(f"✅ Verbunden mit Odoo 20.0! User-ID: {uid}\n")
  models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

  # Verfügbare Felder in Odoo 20.0 prüfen, damit nichts crasht
  available_fields = models.execute_kw(
      DB, uid, API_KEY, "planning.slot", "fields_get", [], {"attributes": []}
  ).keys()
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
  valid_fields = [f for f in desired_fields if f in available_fields]

  slots = models.execute_kw(
      DB,
      uid,
      API_KEY,
      "planning.slot",
      "search_read",
      [[]],
      {"fields": valid_fields},
  )

  print(f"📋 Gefundene Einsätze in Odoo: {len(slots)}\n")
  print(json.dumps(slots, indent=2, ensure_ascii=False))
else:
  print("❌ Verbindung fehlgeschlagen.")
