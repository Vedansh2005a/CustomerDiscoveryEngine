"""End-to-end run against Sarvam AI using the retrieved evidence corpus. Stops at AWAITING_BDA unless --simulate-bda is given."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cde.config import Settings  # noqa: E402
from cde.llm import get_llm  # noqa: E402
from cde.metrics import compute_metrics  # noqa: E402
from cde.schemas import BDADecision  # noqa: E402
from cde.store import Store  # noqa: E402
from cde.supervisor import Engine  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--company", default="Sarvam AI")
    ap.add_argument("--website", default="https://www.sarvam.ai/")
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--db", default=None)
    ap.add_argument("--simulate-bda", action="store_true", help="TEST ONLY: records a clearly-labelled SIMULATED_BDA approval")
    a = ap.parse_args()
    s = Settings(corpus_dir=str(ROOT / "data" / "evidence"), runs_dir=str(ROOT / "runs"))
    if a.db:
        s.database_url = a.db
    elif s.database_url.startswith("sqlite:///data"):
        s.database_url = f"sqlite:///{ROOT}/data/cde.db"
    db = Store(s.database_url, s.runs_dir)
    llm = get_llm(s)
    eng = Engine(s, db, llm=llm)
    t0 = time.perf_counter()
    wf = eng.start(a.company, a.website, "Research the target as a potential B2B customer for the hypothetical ICP.", run_id=a.run_id)
    wall = time.perf_counter() - t0
    print(f"run_id={wf.run_id} status={wf.status}", file=sys.stderr)
    if a.simulate_bda and wf.status == "AWAITING_BDA":
        wf = eng.submit_bda_decision(wf.run_id, BDADecision(decision="APPROVE", actor="SIMULATED_BDA(test)", comments="Automated test approval; not a human decision.", next_step_decisions={}))
    ctx = eng._ctx(wf)
    metrics = compute_metrics(wf, db.events(wf.run_id), ctx, llm.usage, wall)
    out = ROOT / "runs" / wf.run_id
    out.mkdir(parents=True, exist_ok=True)
    (out / "state.json").write_text(wf.model_dump_json(indent=2))
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    rep = wf.stages["reporting"].approved_output
    if rep:
        (out / "report.md").write_text(rep["markdown"])
    print(json.dumps({"run_id": wf.run_id, "status": wf.status, "metrics": metrics}, indent=2))
    return 0 if wf.status in ("AWAITING_BDA", "APPROVED_BY_BDA") else 1


if __name__ == "__main__":
    raise SystemExit(main())
