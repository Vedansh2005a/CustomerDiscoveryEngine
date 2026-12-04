# Agentic Customer Discovery Engine

Supervisor-orchestrated, stateful multi-agent pipeline that researches a target company, qualifies it against an explicit (hypothetical) ICP and
hands a cited report to a human BDA. Every working agent has its own dedicated Review Agent; failed reviews trigger bounded rework; a
Final Action Review Agent audits the whole run; the BDA keeps final authority. See `docs/ARCHITECTURE.md` (diagrams, agent matrix, structure).

**Status:** executed and tested on Sarvam AI (see `reports/EVALUATION.md`). Not production-ready: see Known limitations.

## Setup
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # no keys needed for the bundled Sarvam corpus
pytest -q                       # 85 tests
python scripts/run_sarvam.py    # E2E; pauses at AWAITING_BDA; writes runs/<id>/{state,metrics,report.md,trace.jsonl}
python scripts/make_eval_report.py <run_id>
uvicorn cde.api:app_factory --factory --port 8000   # API + built frontend (if frontend/dist exists)
docker compose up --build       # API + PostgreSQL 16 (compose file NOT verified in this build: see limitations)
```

### Frontend (`frontend/`)
A React + TypeScript + Vite + Tailwind CSS BDA workbench is located in `frontend/`.
```bash
cd frontend
npm install
npm run build   # builds frontend/dist (automatically served by FastAPI at http://127.0.0.1:8000/)
npm run dev     # Vite dev server at http://localhost:5173 (proxies /api -> http://127.0.0.1:8000)
```
Approve from the CLI/API: `POST /runs/{id}/bda-decision {"decision":"APPROVE|REJECT|REQUEST_MODIFICATIONS","actor":"<your name>","comments":"...","next_step_decisions":{"NS-1":true}}`.
The engine contains no email/outreach code; `ActionGate` refuses any action until the BDA approves the report and that specific step.

## How the pieces are chosen
- **Orchestration:** LangGraph `StateGraph` (supervisor → work → review → … → final_review). **Schemas:** Pydantic. **API:** FastAPI. **Persistence:** SQLAlchemy (SQLite default, PostgreSQL via `DATABASE_URL`). **Logs:** JSON to stderr + DB events + `trace.jsonl`.
- **LLM provider** (`CDE_LLM_PROVIDER=none|anthropic|openai`, keys from env): Sarvam's own models are deliberately not the backend (the target is not the tool). In this build agents are deterministic/extractive so every claim is a verifiable quote; the LLM is used only for an optional semantic second pass inside review agents.
- **Research provider** (`local_corpus|tavily`): `local_corpus` reads retrieved documents with provenance (`data/evidence/<company>/`).

## Known limitations (read these)
1. **No LLM was used in any run here.** No LLM or search API keys existed in the sandbox. The Anthropic/OpenAI adapters and the semantic review pass are covered only by tests with fake clients; never executed live.
2. **Live web research is not exercised.** The Sarvam corpus was retrieved on 2026-12-03 with the WebFetch tool (sandbox shell has no direct web access) and is a *model-processed extract* of each page, transcribed one fact per line (`scripts/build_sarvam_corpus.py` documents this). Quotes are verified against these extracts, not raw pages. `TavilyProvider` is tested only with a mocked transport.
3. **Deterministic agents are narrow.** Extraction is regex/topic based; the signal→opportunity rules and ICP rubric (`icp.py`, `agents/qualification.py`) encode my judgment, were not validated by a BDA, and the weights are adjustable assumptions. Another company will need new patterns/rules; a real deployment needs LLM-backed agents behind the same review gates.
4. **Reviewers are heuristic.** Lexical entailment, token-overlap corroboration and regex role detection can miss subtle errors (the first run proved this: see EVALUATION.md). Treat approval as "passed automated checks", not "correct".
5. **Human review state:** the delivered E2E run is `AWAITING_BDA`; no human has approved it. Tests use `SIMULATED_BDA(test)`.
6. **Docker:** `Dockerfile`/`docker-compose.yml` were written but not built or run (no Docker daemon in the sandbox). PostgreSQL persistence *was* verified against a local PostgreSQL 16 server outside Docker.
7. Runs execute synchronously inside the request; no auth, rate limiting or multi-tenant isolation on the API.
8. Free-text BDA instructions are stored and passed as context, not interpreted (that needs an LLM).

## Future improvements
LLM-backed working agents with the same reviewers; live search provider run; raw-HTML capture with content hashes; stricter entailment (NLI model); human-labelled gold set for qualification; background workers + auth; build/verify the container.
