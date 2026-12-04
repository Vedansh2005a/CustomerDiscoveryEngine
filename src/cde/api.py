"""FastAPI surface for the BDA. Runs are executed synchronously in the request (the deterministic pipeline takes <1s);
with an LLM-backed provider you would move `engine.start` to a background worker."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import Settings
from .evidence import SourceUnavailable
from .icp import CRITERIA_WEIGHTS, ICP_CAPABILITIES, ICP_DESCRIPTION, ICP_NAME, TIERS
from .llm import get_llm
from .metrics import compute_metrics
from .schemas import BDADecision, WorkflowState
from .store import Store
from .supervisor import Engine


class StartRequest(BaseModel):
    company: str = "Sarvam AI"
    website: str = "https://www.sarvam.ai/"
    instruction: str = ""


class DecisionRequest(BaseModel):
    decision: str
    actor: str
    comments: str = ""
    rework_stage: str | None = None
    next_step_decisions: dict[str, bool] = {}


def _run_summary(wf: WorkflowState) -> dict:
    rep = wf.stages.get("reporting")
    qual = wf.stages.get("qualification")
    rep_out = rep.approved_output if rep and rep.approved_output else {}
    qual_out = qual.approved_output if qual and qual.approved_output else {}
    return {
        "run_id": wf.run_id,
        "company": wf.company,
        "website": wf.website,
        "instruction": wf.instruction,
        "status": wf.status,
        "current_stage": wf.current_stage,
        "created_at": wf.created_at.isoformat(),
        "stages_approved": sum(1 for st in wf.stages.values() if st.status == "APPROVED"),
        "total_stages": len(wf.stages),
        "reported_score": rep_out.get("reported_score") if rep_out else qual_out.get("total_score"),
        "reported_tier": rep_out.get("reported_tier") if rep_out else qual_out.get("tier"),
        "open_issues_count": len(wf.open_issues),
        "bda_cycles": wf.bda_cycles,
    }


def _available_corpora(corpus_dir: str) -> list[str]:
    p = Path(corpus_dir)
    if not p.exists():
        return []
    return sorted(d.name for d in p.iterdir() if d.is_dir())


def create_app(engine: Engine | None = None, frontend_dist: Path | None = None) -> FastAPI:
    if engine is None:
        s = Settings()
        engine = Engine(s, Store(s.database_url, s.runs_dir), llm=get_llm(s))
    app = FastAPI(title="Customer Discovery Engine", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.engine = engine

    def load(run_id: str) -> WorkflowState:
        wf = engine.db.load(run_id)
        if wf is None:
            raise HTTPException(404, "run not found")
        return wf

    router = APIRouter()

    @router.get("/health")
    def health():
        return {
            "status": "ok",
            "llm_provider": engine.llm.name,
            "research_provider": engine.settings.research_provider,
            "available_corpora": _available_corpora(engine.settings.corpus_dir),
        }

    @router.get("/icp")
    def icp_info():
        return {
            "name": ICP_NAME,
            "description": ICP_DESCRIPTION,
            "capabilities": ICP_CAPABILITIES,
            "criteria_weights": CRITERIA_WEIGHTS,
            "tiers": [{"threshold": t, "name": n} for t, n in TIERS],
        }

    @router.get("/runs")
    def list_runs():
        return [_run_summary(wf) for wf in engine.db.list_runs()]

    @router.post("/runs")
    def start(req: StartRequest):
        wf = engine.start(req.company, req.website, req.instruction)
        return {"run_id": wf.run_id, "status": wf.status}

    @router.get("/runs/{run_id}")
    def status(run_id: str):
        wf = load(run_id)
        return {
            "run_id": wf.run_id,
            "company": wf.company,
            "website": wf.website,
            "instruction": wf.instruction,
            "created_at": wf.created_at.isoformat(),
            "status": wf.status,
            "current_stage": wf.current_stage,
            "stages": {
                k: {
                    "status": v.status,
                    "attempts": len(v.attempts),
                    "max_retries": v.max_retries,
                    "failure_reason": v.failure_reason,
                }
                for k, v in wf.stages.items()
            },
            "open_issues": [i.model_dump() for i in wf.open_issues],
        }

    @router.get("/runs/{run_id}/detail")
    def detail(run_id: str):
        return load(run_id).model_dump(mode="json")

    @router.get("/runs/{run_id}/evidence")
    def evidence(run_id: str):
        wf = load(run_id)
        try:
            store = engine._store_for(wf)
        except SourceUnavailable as e:
            return {"docs": [], "unavailable": {}, "error": str(e)}
        return {"docs": [d.model_dump(mode="json") for d in store.docs.values()], "unavailable": store.unavailable}

    @router.get("/runs/{run_id}/trace")
    def trace(run_id: str):
        load(run_id)
        return engine.db.events(run_id)

    @router.get("/runs/{run_id}/issues")
    def issues(run_id: str):
        wf = load(run_id)
        return {
            "status": wf.status,
            "open_issues": [i.model_dump() for i in wf.open_issues],
            "failed_stages": {k: v.failure_reason for k, v in wf.stages.items() if v.status in ("FAILED", "NEEDS_HUMAN_REVIEW")},
            "final_review": wf.final_review,
        }

    @router.get("/runs/{run_id}/report")
    def report(run_id: str):
        wf = load(run_id)
        if wf.status not in ("AWAITING_BDA", "APPROVED_BY_BDA", "REJECTED_BY_BDA"):
            raise HTTPException(409, f"Report is only released after Final Action Review passes (run is {wf.status}).")
        return {
            "markdown": wf.stages["reporting"].approved_output["markdown"],
            "status": wf.status,
            "next_steps": wf.stages["reporting"].approved_output["next_steps"],
        }

    @router.post("/runs/{run_id}/bda-decision")
    def decide(run_id: str, req: DecisionRequest):
        load(run_id)
        try:
            wf = engine.submit_bda_decision(run_id, BDADecision(**req.model_dump()))
        except ValueError as e:
            raise HTTPException(409, str(e))
        except Exception as e:  # pydantic validation of decision value
            raise HTTPException(422, str(e))
        return {"run_id": wf.run_id, "status": wf.status}

    @router.get("/runs/{run_id}/metrics")
    def metrics(run_id: str):
        wf = load(run_id)
        try:
            ctx = engine._ctx(wf)
        except SourceUnavailable as e:
            raise HTTPException(409, str(e))
        return compute_metrics(wf, engine.db.events(run_id), ctx, engine.llm.usage)

    app.include_router(router)
    app.include_router(router, prefix="/api", include_in_schema=False)

    dist = frontend_dist or (Path(__file__).resolve().parents[2] / "frontend" / "dist")
    if dist.is_dir() and (dist / "index.html").is_file():
        assets_dir = dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")

        @app.get("/", include_in_schema=False)
        def serve_index():
            return FileResponse(dist / "index.html")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            candidate = dist / full_path
            if full_path and candidate.is_file() and dist in candidate.resolve().parents:
                return FileResponse(candidate)
            return FileResponse(dist / "index.html")

    return app


def app_factory() -> FastAPI:  # uvicorn --factory cde.api:app_factory
    return create_app()
