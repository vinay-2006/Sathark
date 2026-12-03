# SATHARK

SATHARK is a hackathon prototype for routing civic complaints. A citizen submits a report in text or by voice; the pipeline extracts details, suggests a category and priority, and checks for possible duplicates. Officers review complaints and track their status in a separate workspace.

## How it is built

| Component | Where to look |
| --- | --- |
| FastAPI service, authentication, and complaint workflow | [backend](backend/) |
| Speech intake, triage, summarization, and similarity checks | [backend/agents](backend/agents/) |
| Citizen and officer interfaces | [frontend/sathark-connect](frontend/sathark-connect/) |
| Agent evaluation material | [evals](evals/) |

## Run locally

From the repository root, copy [`backend/.env.example`](backend/.env.example) to `backend/.env` and configure your own development database and provider settings. Use a Python 3.10 virtual environment for the backend.

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

In a second terminal, from the repository root:

```bash
cd frontend/sathark-connect
npm ci
npm run dev
```

Use the address printed by Vite. The [API contracts](docs/API_CONTRACTS.md) and [architecture report](docs/ARCHITECTURE_REPORT.md) describe the backend and integrations. Run `python -m pytest tests` from `backend/` to exercise the test suite with the appropriate development configuration.

Use synthetic reports for demos. Triage, priority, and duplicate suggestions need human review; this is not an emergency reporting service.
