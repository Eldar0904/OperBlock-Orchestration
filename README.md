# Operations Department — AI Agent Orchestration System

A multi-agent AI system for a 6-person operations department.
Each team member gets a personal AI agent that handles their daily workload via WhatsApp.
The Conductor (Chief's Assistant) coordinates everything and reports to the Chief.

---

## Architecture

```
Chief
  │  (gives instructions via WhatsApp)
  ▼
Chief's Assistant ── Conductor Agent
  │
  ├──▶ SysAgent          (IT Specialist & System Admin)
  ├──▶ AI Projects Agent (AI & Automation Specialist)
  ├──▶ Logistics Agent   (Sys Admin & Logistics Coordinator)
  ├──▶ FrontDeskAgent    (Reception Manager)
  └──▶ PeopleAgent       (HR Specialist)
```

- **Conductor** routes the Chief's instructions, assigns tasks, and compiles daily summaries.
- **Sub-agents** each serve one person — they handle their daily queue and report back to the Conductor.
- All communication goes through **WhatsApp** (Meta Cloud API).
- Tasks are persisted to `tasks.json` (swap for a real DB when ready).

---

## Project Structure

```
ops-agent-system/
├── main.py                    # FastAPI server — WhatsApp webhook
├── config.py                  # Settings (reads from .env)
├── requirements.txt
├── .env.example               # Copy to .env and fill in
├── tasks.json                 # Auto-created — task store
│
├── agents/
│   ├── base.py                # Shared agent builder (ReAct + GPT-4o)
│   ├── conductor.py           # Conductor Agent
│   ├── sysagent.py            # IT Specialist Agent
│   ├── ai_projects.py         # AI Projects Agent
│   ├── logistics.py           # Logistics Agent
│   ├── frontdesk.py           # FrontDesk Agent
│   └── hr.py                  # HR Agent
│
├── tools/
│   ├── whatsapp.py            # WhatsApp Cloud API sender
│   └── task_tracker.py        # Task CRUD tools (JSON-backed)
│
└── graph/
    └── orchestration.py       # LangGraph router + history manager
```

---

## Setup

### 1. Install Python dependencies

```bash
cd ops-agent-system
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and fill in:
- `OPENAI_API_KEY` — from https://platform.openai.com/api-keys
- `WHATSAPP_TOKEN` — permanent system user token from your Meta app
- `WHATSAPP_PHONE_NUMBER_ID` — from Meta → WhatsApp → API Setup
- `WHATSAPP_VERIFY_TOKEN` — any secret string you choose
- Phone numbers for each team member (international format, no `+`)

### 3. Set up the Meta WhatsApp App

1. Go to https://developers.facebook.com → Create App → Business
2. Add **WhatsApp** product
3. Under **API Setup**, copy your **Phone Number ID** and generate a **Permanent Token**
4. Under **Webhooks**, set:
   - Callback URL: `https://your-domain.com/webhook`
   - Verify Token: the same value you put in `WHATSAPP_VERIFY_TOKEN`
   - Subscribe to: `messages`

> For local testing, use [ngrok](https://ngrok.com):
> ```bash
> ngrok http 8000
> ```
> Use the ngrok HTTPS URL as your webhook callback URL.

### 4. Run the server

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## How it works day-to-day

| Who sends a message | What happens |
|---|---|
| Chief's Assistant | Conductor Agent processes it, assigns tasks, notifies team via WhatsApp |
| IT Specialist | SysAgent handles it — logs tickets, tracks systems, escalates if needed |
| AI Specialist | AI Projects Agent handles it — tracks automations, logs requests |
| Sys Admin / Logistics | Logistics Agent handles it — logs deliveries, dispatches, admin tasks |
| Reception Manager | FrontDeskAgent handles it — logs visitors, books rooms, routes calls |
| HR Specialist | PeopleAgent handles it — processes doc requests, leave, onboarding |

Every agent can:
- Respond to its team member directly via WhatsApp
- Create and track tasks (`tasks.json`)
- Notify the Conductor when escalation is needed

---

## Extending the system

### Add a new tool to an agent
Open the agent file (e.g. `agents/hr.py`), define a new `@tool` function,
and add it to the `tools` list in the `build_*_agent()` function.

### Connect real integrations
Each tool file has placeholder tools (e.g. `check_system_status`, `pending_deliveries_report`).
Replace their return strings with real API calls to your actual systems
(monitoring tools, delivery trackers, HR systems, etc.).

### Persist history in Redis
Replace the `_history` dict in `graph/orchestration.py` with a Redis client.
Each key is a phone number, each value is a serialized message list.

### Deploy to production
- Use a cloud VM or container (Railway, Render, AWS EC2, Azure)
- Point your Meta webhook to your public HTTPS URL
- Use a process manager (systemd, PM2, or Docker) to keep it running

---

## WhatsApp quick-test checklist

- [ ] `.env` filled in with real values
- [ ] Server running on port 8000
- [ ] ngrok tunnel active (for local testing)
- [ ] Meta webhook verified (GET /webhook returns 200)
- [ ] Send a WhatsApp message from each registered number
- [ ] Confirm replies arrive back on WhatsApp
