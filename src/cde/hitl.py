"""Human-in-the-loop gate. The engine contains NO outreach/email code; the only consequential action is `export_report`,
and it is blocked until the BDA has approved both the report and the specific next step."""
from __future__ import annotations

from typing import Callable

from .schemas import WorkflowState


class ApprovalRequired(Exception):
    pass


class ActionGate:
    def __init__(self, handlers: dict[str, Callable[[WorkflowState], str]] | None = None):
        self.handlers = handlers or {}

    def execute(self, wf: WorkflowState, step_id: str, actor: str) -> str:
        if wf.status != "APPROVED_BY_BDA":
            raise ApprovalRequired(f"Run is {wf.status}; the BDA has not approved the report.")
        last = wf.bda_decisions[-1]
        if not last.next_step_decisions.get(step_id):
            raise ApprovalRequired(f"Next step {step_id} was not explicitly approved by the BDA.")
        handler = self.handlers.get(step_id)
        if handler is None:
            raise ApprovalRequired(f"No automated handler exists for {step_id}; it is a manual BDA action.")
        return handler(wf)
