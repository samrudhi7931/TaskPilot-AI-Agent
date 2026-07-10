# TaskPilot — Multi-Tool AI Agent for Expense Automation

An autonomous agent that doesn't just answer questions — it takes actions.
Ask it something like *"I spent 450 on food, log that"* or *"how much have I
spent on travel, and what's that plus 500?"* and it decides which tools to
call, calls them, and reasons over the results before answering.

## How it's different from a RAG chatbot
RAG (like the DocuMind project) retrieves static text and answers from it.
This agent **reasons in a loop**: the LLM looks at your request, picks a tool,
runs it, looks at the result, and decides whether it needs another tool or
can give a final answer. That loop is what "agentic AI" means.

## Tech stack
| Component | Tool |
|---|---|
| Agent orchestration | **LangGraph** (`create_react_agent`) — runs the reason → act → observe loop |
| LLM | **Groq** (`llama-3.3-70b-versatile`) — supports tool-calling |
| Tools | Python functions: `add_expense`, `query_expenses`, `calculator` |
| Backend | **FastAPI** |
| Database | **PostgreSQL** (via SQLAlchemy) — stores expenses *and* a log of every agent run (which tools it called, in what order) |

## Project layout
- `app/tools.py` — the 3 tools the agent can call (expense DB read/write + a safe calculator)
- `app/agent.py` — builds the LangGraph agent and runs the tool-calling loop
- `app/database.py` — SQLAlchemy models: `Expense`, `TaskLog`
- `app/main.py` — FastAPI routes: `/task`, `/history`, `/health`

## Setup

**1. Start Postgres locally with Docker (easiest option):**
```bash
docker compose up db -d
```
This alone gives you a running Postgres on `localhost:5432` — no local Postgres install needed.

**2. Install dependencies:**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**3. Configure:**
```bash
copy .env.example .env
```
Add your free Groq key from [console.groq.com](https://console.groq.com) to `GROQ_API_KEY`.

**4. Run:**
```bash
uvicorn app.main:app --reload
```
Tables are created automatically on startup. Open `http://127.0.0.1:8000/docs`.

## Try it

```
POST /task
{ "query": "I spent 450 on food for lunch, log it" }
```
```
POST /task
{ "query": "How much have I spent on food in total?" }
```
```
GET /history
```
Each response includes `steps` — the exact tool calls the agent made, so you
can see its reasoning, not just the final answer.

## Run everything with Docker Compose
```bash
export GROQ_API_KEY=your_key_here
docker compose up --build
```
Runs both the app and Postgres together.

## Deploy to Azure
```bash
export GROQ_API_KEY=your_key_here
bash deploy/azure-deploy.sh
```
Provisions an **Azure Database for PostgreSQL (Flexible Server)**, builds the
image in **Azure Container Registry**, and deploys it to **Azure Container
Apps**, printing the public URL and generated DB password at the end.

Tear down to avoid charges:
```bash
az group delete --name taskpilot-rg --yes --no-wait
```

## Next steps to extend this
- Add a real web-search tool (e.g. Tavily or SerpAPI) for research-style queries.
- Add a budget-limit tool that warns when a category exceeds a threshold.
- Stream intermediate steps back to the client instead of returning them all at once.
