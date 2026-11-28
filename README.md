# Speed-to-Lead Router

An n8n workflow that qualifies, routes and alerts on inbound leads automatically. It validates each lead, enriches it, scores it against an ICP with an LLM, dedupes it into HubSpot, sends a Slack alert with a drafted reply for hot leads, and logs everything for reporting.

![Workflow](docs/canvas.png)

**Why it matters:** inbound leads go cold fast when they sit in a queue. This workflow routes each one in seconds instead of hours. It also keeps the CRM clean: no duplicate contacts, and updates never blank out existing fields.

```mermaid
flowchart LR
    A[Form / webhook] --> B[Normalize & validate]
    B -->|invalid| X[400 response]
    B --> C[Enrich company]
    C --> D[AI score vs ICP<br/>Claude]
    D --> E[Tier in code<br/>hot / warm / cold / disqualified / review]
    E --> F{Contact exists<br/>in HubSpot?}
    F -->|yes| G[Update record]
    F -->|no| H[Create record]
    G --> I{Hot?}
    H --> I
    I -->|yes| J[Slack alert<br/>+ drafted reply]
    I -->|no| K[Log row]
    J --> K
    K --> L[Google Sheet<br/>speed-to-lead metrics]
```

## Design decisions

- **The model scores and code decides.** The LLM returns a 0–100 score, a one-line reason and fit signals. The tier comes from thresholds in code, so routing stays consistent and can be audited and tuned without rewriting prompts.
- **Fail safe, not silent.** If the AI response can't be parsed, the lead is tagged `review` instead of being dropped or mis-scored. If Slack or Sheets fails, the CRM write still happens.
- **Dedupe before writing.** Contacts are matched on a normalized (lowercased) email. Existing records are updated, and only non-empty fields are sent, so good data is never overwritten with blanks.
- **ICP lives in config.** Products, industries, size band, regions, buyer titles and disqualifiers are all set in one *Settings* node.
- **Enrichment is pluggable.** The repo ships with a mock enrichment step so it runs for free. Swap in an Apollo or Clearbit call, or a Clay webhook, and keep the same output fields.

## Setup (≈20 minutes)

1. **n8n:** use n8n Cloud (free trial) or self-host with `npx n8n`. Go to *Workflows → Import from File* and choose `workflow/speed-to-lead-router.json`.
2. **Settings node:** paste your Slack incoming-webhook URL and HubSpot portal ID. Adjust the ICP if you like.
3. **Credentials** (all use *Header Auth*):
   - Claude node: name `x-api-key`, value = your Anthropic API key
   - HubSpot nodes: name `Authorization`, value = `Bearer <service key>` (Development → Keys → Service keys)
4. **HubSpot properties:** run `HUBSPOT_TOKEN=<service key> python scripts/setup_hubspot_properties.py`. It creates `ai_lead_score`, `ai_lead_tier` and `ai_lead_reason`. Use a free HubSpot developer test account, not a production portal.
5. **Google Sheet:** create a sheet with a tab named `Lead Log` and paste its URL into the *Log to Google Sheet* node. Connect your Google credential. The headers are created from the log row fields.
6. **Test:** click *Test workflow*, then run
   `python scripts/send_test_leads.py https://YOUR-N8N/webhook-test/inbound-lead`

## Test set

`sample-data/sample_leads.json` has 9 fictional leads covering every path: 2 hot, a warm, an out-of-band enterprise lead, a cold lead, a student and a vendor pitch (both disqualified), a duplicate with different email casing (should **update**, not create), and an invalid email (should return 400). All companies are fictional and use `example.com` subdomains (HubSpot rejects the `.example` TLD).

## Output

Each lead gets a row in the log: score, tier, reason, created vs. updated, Slack alerted, and `seconds_to_route`. From that sheet you can chart speed-to-lead and tier mix over time.

## Results (test run)

| Lead | Title | Score | Tier | AI reasoning (excerpt) |
|---|---|---|---|---|
| Northwind Freight | CFO | 92 | hot | Active AP automation buying intent and a demo request |
| LedgerLogic | VP Finance | 82 | hot | Strong fit; flagged to verify it isn't a competitor given the name similarity |
| BrightPath Health | Senior Accountant | 62 | warm | Good company fit, but not a buyer title |
| Harbor Capital | Finance Ops Manager | 50 | warm | Good fit, but 1,800 employees exceeds the size cap |
| Tinyleaf Studio | Founder | 10 | cold | 6-person agency asking for a free plan |
| (personal Gmail) | Student | 0 | disqualified | Internship request, no company |
| Quillstack | Account Executive | 5 | disqualified | Vendor pitching its own product |
| Northwind Freight (repeat) | CFO | 92 | hot | Same HubSpot contact updated, no duplicate created |

- **Routed in 1.8 to 5.5 seconds per lead (3.4 s average)**
- **0 duplicate contacts** across repeated submissions, including different email casing
- **Slack alerts only for hot leads**, each with a drafted, personalized reply

| Slack alert | Lead log |
|---|---|
| ![Slack alert](docs/slack-alert.png) | ![Lead log](docs/sheet-log.png) |

![AI scoring and dedupe](docs/ai-dedupe.png)

## Production notes

- The webhook replies after routing so the test script can show the result. For a live form, respond immediately and process in the background.
- Add a `Wait` node plus a follow-up check ("Was the hot lead contacted within 15 minutes?") to enforce an SLA.
- Use HubSpot round-robin or owner assignment to route by territory.

## Stack

n8n · Claude API · HubSpot CRM v3 API · Slack · Google Sheets · Python
