import type {
  EvidenceResponse,
  HealthResponse,
  ICPInfo,
  ReportResponse,
  RunMetrics,
  RunSummary,
  TraceEvent,
  WorkflowDetail,
} from "./types";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body && typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // keep default message
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => request<HealthResponse>("/health"),
  icp: () => request<ICPInfo>("/icp"),
  listRuns: () => request<RunSummary[]>("/runs"),
  startRun: (payload: { company: string; website: string; instruction: string }) =>
    request<{ run_id: string; status: string }>("/runs", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getRunDetail: (runId: string) => request<WorkflowDetail>(`/runs/${encodeURIComponent(runId)}/detail`),
  getEvidence: (runId: string) => request<EvidenceResponse>(`/runs/${encodeURIComponent(runId)}/evidence`),
  getTrace: (runId: string) => request<TraceEvent[]>(`/runs/${encodeURIComponent(runId)}/trace`),
  getReport: (runId: string) => request<ReportResponse>(`/runs/${encodeURIComponent(runId)}/report`),
  getMetrics: (runId: string) => request<RunMetrics>(`/runs/${encodeURIComponent(runId)}/metrics`),
  submitBdaDecision: (
    runId: string,
    payload: {
      decision: "APPROVE" | "REJECT" | "REQUEST_MODIFICATIONS";
      actor: string;
      comments: string;
      rework_stage: string | null;
      next_step_decisions: Record<string, boolean>;
    },
  ) =>
    request<{ run_id: string; status: string }>(`/runs/${encodeURIComponent(runId)}/bda-decision`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
