# Architecture

## 1. System architecture
```
BDA ──► FastAPI / CLI ──► Supervisor (LangGraph state machine) ──► SQLite/PostgreSQL (runs + events) + runs/<id>/trace.jsonl
                              │
        evidence store ◄──────┤  (research provider: local_corpus | tavily)
        (retrieved docs,      │
         provenance)          ├─ 6 Working Agents   (produce typed Pydantic output)
                              ├─ 6 Review Agents    (one dedicated reviewer per working agent; verify against the evidence store)
                              ├─ Final Action Review Agent (whole-workflow audit; separate from the BDA)
                              └─ HITL gate: AWAITING_BDA → approve / reject / request modifications / per-step approval
```
Working agents never review; reviewers never produce. Reviewers do not trust the working agent's claims: they re-check quotes, URLs,
arithmetic, conflicts and corroboration directly against the evidence store.

## 2. Agent responsibility matrix
| # | Agent | Kind | Distinct responsibility | Output schema |
|---|---|---|---|---|
| A | Supervisor / Orchestrator | control | state, routing, retries, failure handling, trace | `WorkflowState` |
| B | Company Discovery | work | identify company from official sources, products, business model, opportunity hypotheses | `DiscoveryOutput` |
| C | Discovery Review | review | right company/site, official source present, quotes verified, sufficiency | `ReviewResult` |
| D | Company Research | work | topic-complete research, inferences with basis, unknowns, flags | `ResearchOutput` |
| E | Research Review | review | source diversity, topic coverage vs store, unflagged contradictions, hedging | `ReviewResult` |
| F | Decision-Maker Discovery | work | people with employment evidence; never contact data | `DecisionMakerOutput` |
| G | Decision-Maker Review | review | employment at target, other-org titles, relevance, fabricated contacts | `ReviewResult` |
| H | Lead Qualification | work | transparent weighted ICP rubric | `QualificationOutput` |
| I | Qualification Review | review | arithmetic, weights, basis claims, unsupported high scores, demand≠capability | `ReviewResult` |
| J | Information Verification | work | corroboration counts, conflicts, staleness, confidence | `VerificationOutput` |
| K | Verification Review | review | recomputes statuses/conflicts, rejects unsupported "CONFIRMED" | `ReviewResult` |
| L | Reporting | work | structured report with citations and BDA-gated next steps | `ReportOutput` |
| M | Reporting Review | review | sections, citations, score consistency, unsupported figures/conclusions | `ReviewResult` |
| N | Final Action Review | review (workflow) | all stages passed, trace integrity, cross-stage consistency, blocks approval | `FinalReviewOutput` |

## 3. Workflow
```mermaid
flowchart LR
  S([start]) --> D[Discovery] --> DR{review}
  DR -->|APPROVED| R[Research] --> RR{review}
  RR -->|APPROVED| M[Decision makers] --> MR{review}
  MR -->|APPROVED| Q[Qualification] --> QR{review}
  QR -->|APPROVED| V[Verification] --> VR{review}
  VR -->|APPROVED| P[Reporting] --> PR{review}
  PR -->|APPROVED| F[Final Action Review]
  F -->|ready| B([AWAITING_BDA])
  F -->|blocked| H([NEEDS_HUMAN_REVIEW])
  B -->|approve| A([APPROVED_BY_BDA])
  B -->|reject| X([REJECTED_BY_BDA])
  B -->|modify| P
```
## 4. Review and rework loop (per stage)
```mermaid
flowchart TD
  W[Working agent runs] --> E{raised?}
  E -->|yes| RT{attempts <= max_retries?}
  E -->|no| RV[Dedicated reviewer]
  RV -->|reviewer crashed| RC{review_error_retries left?}
  RC -->|yes| RV
  RC -->|no| NH[NEEDS_HUMAN_REVIEW, output NOT accepted]
  RV -->|APPROVED| OK[stage approved, next stage]
  RV -->|REJECTED / NEEDS_REVISION| RT
  RT -->|yes: feedback to same agent, new attempt| W
  RT -->|no| NH
  RT -.agent never produced output.-> FL[FAILED]
```
Stored per attempt: output (all versions kept), review decision and issues, errors, timings. Per stage: retry limit, failure reason, pending feedback.
Hard backstop: LangGraph recursion limit.

## 5. Folder structure
```
src/cde/{schemas,config,evidence,checks,icp,llm,research_providers,store,supervisor,hitl,metrics,api}.py
src/cde/agents/{base,extract,discovery,research,decision_makers,qualification,verification,reporting,final_review}.py
tests/        data/evidence/sarvam/S1..S9.json   scripts/{build_sarvam_corpus,run_sarvam,make_eval_report}.py
reports/      runs/<run_id>/{state.json,trace.jsonl,structured_log.jsonl,metrics.json,report.md}
Dockerfile  docker-compose.yml  .env.example
```
