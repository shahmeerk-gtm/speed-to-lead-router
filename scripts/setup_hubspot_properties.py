"""Create the three custom contact properties the workflow writes to.

Usage:
    HUBSPOT_TOKEN=pat-xxx python scripts/setup_hubspot_properties.py

Needs a HubSpot service key (Development > Keys > Service keys) with crm.schemas.contacts.write and
crm.objects.contacts.read/write scopes. Safe to re-run: existing properties are skipped.
"""
import json
import os
import sys
import urllib.error
import urllib.request

TOKEN = os.environ.get("HUBSPOT_TOKEN") or sys.exit("Set HUBSPOT_TOKEN first.")
BASE = "https://api.hubapi.com/crm/v3/properties/contacts"

PROPERTIES = [
    {"name": "ai_lead_score", "label": "AI Lead Score", "type": "number", "fieldType": "number",
     "description": "0-100 ICP fit score from the n8n speed-to-lead router"},
    {"name": "ai_lead_tier", "label": "AI Lead Tier", "type": "enumeration", "fieldType": "select",
     "description": "Routing tier assigned by the n8n speed-to-lead router",
     "options": [{"label": t.title(), "value": t, "displayOrder": i}
                 for i, t in enumerate(["hot", "warm", "cold", "disqualified", "review"])]},
    {"name": "ai_lead_reason", "label": "AI Lead Reason", "type": "string", "fieldType": "textarea",
     "description": "One-sentence explanation of the AI score"},
]

for prop in PROPERTIES:
    body = json.dumps({**prop, "groupName": "contactinformation"}).encode()
    req = urllib.request.Request(BASE, data=body, method="POST", headers={
        "Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req)
        print(f"created  {prop['name']}")
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        if e.code == 409:
            print(f"exists   {prop['name']}")
        else:
            print(f"FAILED   {prop['name']}: {e.code} {msg[:200]}")
