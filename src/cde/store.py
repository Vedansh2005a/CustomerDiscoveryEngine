"""Persistence (SQLAlchemy: SQLite by default, PostgreSQL via DATABASE_URL) + structured event log."""
from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session

from .schemas import WorkflowState


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class RunRow(Base):
    __tablename__ = "runs"
    run_id = Column(String(64), primary_key=True)
    status = Column(String(32))
    state_json = Column(Text)
    updated_at = Column(DateTime)


class EventRow(Base):
    __tablename__ = "events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    ts = Column(DateTime)
    type = Column(String(48))
    stage = Column(String(32))
    agent = Column(String(64))
    payload = Column(Text)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        d = {"ts": datetime.now(timezone.utc).isoformat(), "level": record.levelname, "msg": record.getMessage()}
        d.update(getattr(record, "ctx", {}))
        return json.dumps(d, default=str)


def get_logger(name: str = "cde") -> logging.Logger:
    log = logging.getLogger(name)
    if not log.handlers:
        h = logging.StreamHandler(sys.stderr)
        h.setFormatter(JsonFormatter())
        log.addHandler(h)
        log.setLevel(logging.INFO)
        log.propagate = False
    return log


class Store:
    def __init__(self, database_url: str, runs_dir: str = "runs"):
        if database_url.startswith("sqlite:///"):
            Path(database_url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(database_url)
        Base.metadata.create_all(self.engine)
        self.runs_dir = Path(runs_dir)
        self.log = get_logger()

    # ---- state ----
    def save(self, wf: WorkflowState) -> None:
        with Session(self.engine) as s:
            row = s.get(RunRow, wf.run_id) or RunRow(run_id=wf.run_id)
            row.status, row.state_json, row.updated_at = wf.status, wf.model_dump_json(), _utcnow()
            s.add(row)
            s.commit()

    def load(self, run_id: str) -> WorkflowState | None:
        with Session(self.engine) as s:
            row = s.get(RunRow, run_id)
            return WorkflowState.model_validate_json(row.state_json) if row else None

    def list_runs(self) -> list[WorkflowState]:
        with Session(self.engine) as s:
            rows = s.execute(select(RunRow).order_by(RunRow.updated_at.desc())).scalars().all()
            return [WorkflowState.model_validate_json(r.state_json) for r in rows]

    # ---- events / trace ----
    def event(self, run_id: str, type_: str, stage: str | None = None, agent: str | None = None, **payload) -> None:
        now = _utcnow()
        with Session(self.engine) as s:
            s.add(EventRow(run_id=run_id, ts=now, type=type_, stage=stage, agent=agent, payload=json.dumps(payload, default=str)))
            s.commit()
        rec = {"run_id": run_id, "event": type_, "stage": stage, "agent": agent, **payload}
        self.log.info(type_, extra={"ctx": rec})
        d = self.runs_dir / run_id
        d.mkdir(parents=True, exist_ok=True)
        with (d / "trace.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": now.isoformat() + "Z", **rec}, default=str) + "\n")

    def events(self, run_id: str) -> list[dict]:
        with Session(self.engine) as s:
            rows = s.execute(select(EventRow).where(EventRow.run_id == run_id).order_by(EventRow.id)).scalars().all()
            return [{"ts": r.ts.isoformat(), "type": r.type, "stage": r.stage, "agent": r.agent, **json.loads(r.payload)} for r in rows]
