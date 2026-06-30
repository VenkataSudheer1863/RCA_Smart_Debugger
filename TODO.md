# Westpac RCA Smart Debugger — Setup & Run Guide

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| Python | 3.11+ | |
| Node.js | 18+ | For the React frontend |
| Jira access | — | API token for ticket ingestion (optional) |
| Groq API key | — | Free at https://console.groq.com |

## 1. Install Python Dependencies

```bash
cd "3.Westpac_RCA_Smart Debugger"
pip install -r requirements.txt
```

> The sentence-transformer model (`BAAI/bge-small-en-v1.5`) downloads automatically on first run (~130 MB).

## 2. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

## 3. Configure Environment

```bash
copy app\.env.example app\.env
```

Edit `app/.env`:

```env
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama-3.3-70b-versatile

# Jira integration (optional)
JIRA_URL=https://your-company.atlassian.net
JIRA_EMAIL=you@company.com
JIRA_API_TOKEN=your-jira-token
JIRA_PROJECT_KEY=WPS
```

## 4. Initialize the Database

On first run the SQLite database and FAISS index are created automatically under `projects/`.

## 5. Run the Backend

```bash
cd app
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

API docs available at `http://localhost:8000/docs`.

## 6. Run the Frontend

```bash
cd frontend
npm run dev
```

Opens at `http://localhost:5173`.

## 7. Usage

1. Create a project in the UI (or via POST `/api/projects`)
2. Ingest Jira tickets via the webhook endpoint or manual upload
3. The RCA engine clusters related tickets and generates root-cause analyses
4. Download HTML reports or view the fix suggestions in-browser

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `groq.AuthenticationError` | Check `GROQ_API_KEY` in `app/.env` |
| FAISS index error on startup | Delete `projects/*/faiss_index/` and restart — it will rebuild |
| Frontend cannot reach backend | Ensure backend is running on port 8000 before starting the frontend |
| Jira webhook 401 | Verify `JIRA_API_TOKEN` is a current API token, not a password |
