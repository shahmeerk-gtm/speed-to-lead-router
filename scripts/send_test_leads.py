"""Fire the sample leads at your n8n webhook and print how each one was routed.

Usage:
    python scripts/send_test_leads.py https://YOUR-N8N/webhook-test/inbound-lead
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

if len(sys.argv) != 2:
    sys.exit(__doc__)

url = sys.argv[1]
leads = json.loads((pathlib.Path(__file__).parent.parent / "sample-data" / "sample_leads.json").read_text())

print(f"{'lead':<42} {'expected':<26} {'status':<6} result")
for lead in leads:
    expect = lead.pop("_expect", "")
    req = urllib.request.Request(url, data=json.dumps(lead).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status, body = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read().decode()
    except Exception as e:  # network error, timeout
        status, body = "ERR", str(e)
    print(f"{lead['email'][:41]:<42} {expect[:25]:<26} {status!s:<6} {body[:120]}")
    time.sleep(1)  # be gentle with rate limits
