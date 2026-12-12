# 🛠️ Facility Assistant: AI Facility & Incident Management

A Streamlit chatbot that lets staff report facility problems in plain language. An LLM with
tool calling extracts the issue details, classifies the incident, assigns a priority and
maintenance team, and creates, retrieves and updates real records in PostgreSQL. A dashboard
lets you search, filter and update every incident.

**Live demo:** https://Facility-Assistant.streamlit.app
**Repository:** https://github.com/PRADEEP001007/Facility-Assistant

## Features

- **Natural-language reporting.** "The AC in Room 204 is leaking" becomes a structured incident.
- **Follow-up questions.** If the location or problem is unclear, the assistant asks before creating anything.
- **Classification.** The LLM picks the issue type and suggests a priority. Rule-based logic in
  `classifier.py` maps issue types to teams and escalates priority when safety keywords
  (fire, sparks, gas leak, flooding, trapped) appear, so routing stays consistent and explainable.
- **Create, retrieve, update** through four tools: `create_incident`, `get_incident`, `list_incidents`, `update_incident`.
- **Transparency.** Turn on **Show database actions** in the sidebar to see each tool call and its database result.
- **Dashboard** with summary cards, text search, status/priority/team filters, charts, an edit form and a per-incident change history.

## Architecture

```
User ──> Streamlit chat (views/chat.py)
            │
            ▼
        agent.py ── LLM (OpenAI-compatible API, tool calling)
            │  tool calls
            ▼
        tools.py ──> classifier.py (team + priority rules)
            │
            ▼
          db.py ──> PostgreSQL (Neon)  <── Dashboard (views/dashboard.py)
```

| File | Purpose |
|---|---|
| `app.py` | Entry point: page setup, theme and navigation |
| `views/chat.py` | Assistant (chat) page |
| `views/dashboard.py` | Search, filters, charts and updates |
| `styles.py` | Fonts, colours and UI components |
| `agent.py` | System prompt and tool-calling loop |
| `tools.py` | Tool schemas and implementations |
| `classifier.py` | Issue type → team mapping and priority escalation rules |
| `db.py` | PostgreSQL connection, table creation and queries |
| `config.py` | Reads settings from `.env` or Streamlit secrets |
| `seed_data.py` | Optional sample incidents |

### Incident record

```json
{
  "incident_id": "INC-0001",
  "issue_type": "HVAC",
  "location": "Block A, Floor 2, Room 204",
  "description": "AC leaking water onto the carpet",
  "priority": "High",
  "assigned_team": "HVAC Team",
  "status": "Open",
  "reported_by": "Priya",
  "classification_reason": "Escalated to High: service disruption keyword detected",
  "created_at": "...", "updated_at": "...",
  "history": [{"at": "...", "change": "Incident created", "by": "assistant"}]
}
```

**Statuses:** Open, In Progress, On Hold, Resolved, Closed
**Priorities:** Critical, High, Medium, Low
**Teams:** Electrical, Plumbing, HVAC, IT Support, Housekeeping, Security, Fire & Safety, Elevator Maintenance, Civil & Structural, General Maintenance

Incident IDs come from a PostgreSQL sequence, so they stay unique even with several users at once. The change history is stored in a JSONB column, and every query is parameterised to prevent SQL injection. The `incidents` table is created automatically on first run.

## Setup (local)

**Requirements:** Python 3.10+, a PostgreSQL database (a free Neon project works), and an OpenAI or Groq API key.

```bash
git clone https://github.com/PRADEEP001007/Facility-Assistant.git
cd Facility-Assistant
python -m venv venv
venv\Scripts\activate           # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env, then fill in your values
python seed_data.py             # optional sample data
streamlit run app.py
```

Create a free project at neon.tech, click **Connect**, and copy the connection string into `DATABASE_URL`.

### Environment variables

| Variable | Example | Notes |
|---|---|---|
| `DATABASE_URL` | `postgresql://user:pass@host/db?sslmode=require` | Neon → Connect |
| `LLM_API_KEY` | `gsk_...` | OpenAI or Groq key |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Any model that supports tool calling |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | Leave blank for OpenAI |

For OpenAI, set `LLM_MODEL=gpt-4o-mini` and leave `LLM_BASE_URL` empty.

## Deployment (Streamlit Community Cloud)

1. Push the code to a public GitHub repository (`.env` is git-ignored).
2. Create a Neon project and copy its connection string.
3. Go to share.streamlit.io → **Create app** → choose the repo, branch `main`, main file `app.py`.
4. In **Advanced settings → Secrets**, paste the values from `.streamlit/secrets.toml.example`.
5. Deploy and test the public URL.

## Usage examples

| You type | What happens |
|---|---|
| "The AC in Room 204, Block A is leaking water" | Creates an HVAC incident routed to the HVAC Team |
| "Sparks from a socket near the 3rd floor pantry" | Creates a **Critical** Electrical incident and gives a safety warning |
| "The printer is broken" | The assistant asks where the printer is |
| "Show all open high-priority incidents" | Lists matching records from the database |
| "Status of INC-0002?" | Retrieves the record |
| "Move INC-0002 to In Progress, electrician assigned" | Updates the status and adds a note to the history |

## Possible improvements

- User authentication and roles (reporter vs. technician)
- Email or Slack notifications to assigned teams
- Image uploads for incidents
- SLA timers based on priority