# Evaluation report: run `sarvam-e2e-001` (target: Sarvam AI)

All numbers below are read from files produced by actual execution (`reports/e2e_metrics.json`, `reports/pytest_results.xml`, `runs/sarvam-e2e-001/state.json`).

## Test results (pytest, executed)
Total 85, passed 85, failed 0, errors 0, wall time 6.739s.

| Test file | Cases | Failed |
|---|---|---|
| test_agents_unit | 17 | 0 |
| test_hitl | 8 | 0 |
| test_metrics | 1 | 0 |
| test_providers_api | 8 | 0 |
| test_review_agents | 28 | 0 |
| test_rework | 15 | 0 |
| test_supervisor_state | 8 | 0 |

Scenario mapping (all executed through the real Supervisor graph; stubs are labelled MOCK in the tests):
- Scenario 1 first-attempt approval: 1 test(s), PASS
- Scenario 2 reject, correct, approve on attempt 2: 1 test(s), PASS
- Scenario 3 retry limit exhausted (limits 0, 1, 3): 3 test(s), PASS
- Scenario 4 reviewer itself errors: 2 test(s), PASS
- Scenario 5 critical source unavailable: 3 test(s), PASS
- Scenario 6 two sources contradict: 2 test(s), PASS
- Scenario 7 unsupported conclusion in report: 3 test(s), PASS

## End-to-end run on Sarvam AI (real retrieved sources, deterministic agents)
- Final workflow status: **AWAITING_BDA** (paused at the BDA gate; no BDA decision recorded, `bda_decisions` = []).
- Stage results: discovery: APPROVED in 1 attempt(s), research: APPROVED in 1 attempt(s), decision_makers: APPROVED in 1 attempt(s), qualification: APPROVED in 1 attempt(s), verification: APPROVED in 1 attempt(s), reporting: APPROVED in 1 attempt(s)
- Final Action Review: ready_for_bda = True; warnings = ['EXTRACT_FIDELITY', 'OPEN_CONFLICTS']

| Metric | Value |
|---|---|
| agent_task_success_rate | 1.0 |
| review_approval_rate | 1.0 |
| first_pass_approval_rate | 1.0 |
| rework_rate | 0.0 |
| total_retries | 0 |
| unsupported_claim_rate | 0.0 |
| fact_claims_reverified | 150 |
| workflow_completed | True |
| stages_approved | 6/6 |
| FACT claims with verified quote | 150/150 |
| claims corroborated by 2+ sources (heuristic) | 12/86 (0.14) |
| distinct sources cited / in corpus | 9/9 |
| research completeness | 12/12 topics |
| qualification consistency (5 shuffled re-scores) | scores [65.0, 65.0, 65.0, 65.0, 65.0], stdev 0.0 |
| latency: agent compute / wall clock | 0.0771s / 0.242s |
| tokens / cost | 0 LLM calls. No LLM provider was configured; all agent logic was deterministic, so tokens and cost are zero by construction. |

## How to read these numbers (limitations that matter)
- A 100% first-pass approval rate on the real run is **not** evidence that the reviewers are strict. Reviewer strictness is evidenced by the failure-injection tests above, and by the development finding below.
- `unsupported_claim_rate` = 0 is partly by construction: working agents are extractive (claim text = a source line). The check that matters is that reviewers reject fabricated quotes, wrong-year claims and invented people (tested).
- Corroboration uses a token-overlap heuristic across *differently worded* sources, so it undercounts; `critical_checks` in the verification output (explicit patterns across sources) is the better signal.
- Source text is a model-processed page extract (see `fidelity_note`), not raw HTML. Quotes were verified against these extracts only.
- Latency is deterministic-code latency; an LLM-backed deployment would be dominated by model calls, which were not run.
- Qualification consistency measures rubric determinism under input re-ordering, not agreement with a human BDA.

## Defects found by reading the first end-to-end output (all fixed, regression-tested)
The first E2E run was approved by every reviewer, yet the report contained: (1) a wrong funding figure ($300M planned round shown as the amount raised; correct: $234M), (2) the newer Series B fact wrongly labelled 'possibly outdated', (3) a careers line filed under 'funding' because the regex `valuation` matched 'Evaluations', (4) a duplicated/incoherent business-model line, (5) a missing '100+ enterprises' claim, (6) a static executive summary, (7) no check that claim text is entailed by its quote. Fixes: amount-adjacent-to-'raised' detection, stale-side-only downgrade, word-boundary regexes, derived summary, a lexical entailment guard, and reviewer checks that the conflict amount is the amount raised. Regression tests: `test_regression_*`, `test_verification_wrong_status_and_wrong_amount`, `test_discovery_unsupported_and_incorrect_claims`.

## Persistence check on PostgreSQL (executed)
The same E2E workflow was run against a local PostgreSQL 16 server (not the docker-compose container): status AWAITING_BDA, 1 run row and 28 event rows written, state reloaded from a fresh connection and compared equal to the in-memory state.
