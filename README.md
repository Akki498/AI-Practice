# Jira Test Case Generator

Auto-generates structured QA test cases from Jira user stories using Claude.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Browser (React + Vite + Tailwind)                      │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐ │
│  │ Connection   │  │ Input Panel  │  │ Output Table  │ │
│  │ Panel        │  │ + Template   │  │ (editable)    │ │
│  └──────────────┘  └──────────────┘  └───────────────┘ │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP (proxy /api → :8000)
┌────────────────────────▼────────────────────────────────┐
│  FastAPI Backend (:8000)                                │
│  POST /api/jira/test-connection                         │
│  POST /api/jira/fetch-issue                             │
│  POST /api/testcases/generate  ──► Anthropic Claude     │
│  POST /api/testcases/export                             │
└─────────────────────────────────────────────────────────┘
```

## Quick Start

### 1. Backend

```bash
cd backend
cp .env.example .env
# Edit .env — add your ANTHROPIC_API_KEY
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:5173
```

### 3. Docker (optional)

```bash
docker build -t jira-tc-backend ./backend
docker run -p 8000:8000 --env-file backend/.env jira-tc-backend
```

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | ✅ | Your Anthropic API key |
| `ANTHROPIC_MODEL` | No | Default: `claude-sonnet-4-5` |
| `FRONTEND_ORIGIN` | No | CORS origin, default `http://localhost:5173` |

Jira credentials are entered in the UI and held in browser memory only — never sent to or stored by the backend beyond the request lifetime.

## Templates

Templates live in `/templates/*.yaml`. Each defines:

- `name` — display name
- `coverage_categories` — types of tests to generate
- `depth` — shallow / standard / thorough
- `guidance` — freeform instructions for the LLM

To use a custom template, select "Custom" in the UI and paste your YAML directly.

## Test Case Schema

```json
{
  "id": "TC_001",
  "title": "string",
  "type": "Positive | Negative | Edge | Boundary | Security",
  "priority": "P0 | P1 | P2",
  "preconditions": "string",
  "steps": ["step 1", "step 2"],
  "test_data": "string",
  "expected_result": "string",
  "linked_jira_id": "PROJ-123"
}
```

## Export Formats

- **Copy TSV** — paste directly into Jira/Xray/TestRail
- **Export Markdown** — `.md` file download
- **Export CSV** — `.csv` file download

All cells in the output table are editable before export.
