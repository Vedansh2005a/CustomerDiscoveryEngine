"""Stage 4: Lead Qualification Agent + its dedicated Qualification Review Agent.

Scoring is a transparent, deterministic rubric (see RUBRIC below). Every criterion cites the FACT claims that earned its points.
"""
from __future__ import annotations

import re

from ..icp import CRITERIA_WEIGHTS, ICP_NAME, tier_for
from ..schemas import Claim, ClaimKind, CriterionScore, Issue, QualificationOutput
from .base import AgentContext, ReviewAgent, WorkingAgent

VENDOR_DEMAND = re.compile(r"\bRFP\b|seeking (?:a )?vendor|procure|vendor selection|tender", re.I)

# criterion -> list of (points, regex over claim text, label). Points are summed (capped at 5). `buy_vs_build_headroom` starts at 5 and subtracts.
RUBRIC: dict[str, list[tuple[float, str, str]]] = {
    "industry_fit": [
        (2.0, r"Indian company building sovereign AI|foundation models", "builds foundation models / AI platform"),
        (1.0, r"Sarvam 105B|Sarvam 30B|Bulbul|Saaras|Mayura", "ships multiple production models"),
        (1.0, r"Voice Agents|Arya|Doc Agents|Work Agents", "sells enterprise AI applications"),
        (1.0, r"Tata Capital|SBI Life|Ministry of Agriculture|CRED", "enterprise/government deployments"),
    ],
    "business_fit": [
        (1.0, r"Tata Capital|SBI Life", "named enterprise customers"),
        (1.0, r"CRED|IDFC|LIC|Ministry of Agriculture", "additional enterprise/government customers"),
        (1.0, r"over 100 enterprises", "100+ enterprise/government customers"),
        (1.0, r"Series B", "Series B funding signals scale"),
        (1.0, r"on-prem, cloud, or edge|on-prem", "flexible enterprise deployment"),
    ],
    "technical_fit": [
        (1.0, r"Performance Engineer, Inference|Infrastructure SRE - HPC|Platform Engineer - AI Infrastructure", "hiring for inference/HPC/AI infrastructure"),
        (1.0, r"10 million API calls daily|2 million conversations every day", "high-volume API/conversation traffic"),
        (1.0, r"scale computing infrastructure", "stated plan to scale compute"),
        (1.0, r"SOC 2|DPDP|data residency", "compliance/security requirements"),
        (1.0, r"on-prem, cloud, or edge|Sarvam Edge|On-Device & Edge", "multi-environment deployment (cloud/on-prem/edge)"),
    ],
    "commercial_relevance": [
        (2.0, r"\$234", "recent large funding round (Series B first close)"),
        (1.0, r"\$1\.5 (?:Bn|billion)", "valuation disclosed"),
        (1.0, r"chief business officer", "new CBO to lead enterprise/government business"),
        (1.0, r"HCLTech", "strategic partner/investor with enterprise reach"),
    ],
}
BUILD_PENALTIES: list[tuple[float, str, str]] = [
    (1.0, r"Performance Engineer, Inference|Infrastructure SRE - HPC|Platform Engineer - AI Infrastructure", "hiring its own infrastructure/HPC team"),
    (1.0, r"Infrastructure Security Engineer \(DevSecOps\)", "hiring its own infrastructure-security engineer"),
    (1.0, r"Data Scientist - Evaluations", "hiring its own evaluation team"),
    (1.0, r"Arya is an enterprise workflow platform for agents|Doc Agents", "sells competing agent/document-AI products"),
    (1.0, r"NVIDIA", "NVIDIA listed as investor (likely preferred infrastructure supplier)"),
    (0.5, r"forward-deployed engineers", "builds integration capability in-house (forward-deployed engineers)"),
]
OPP_POINTS = {"STRONG": 2.0, "MODERATE": 1.0, "WEAK": 0.5}


def _claims(ctx: AgentContext) -> dict[str, Claim]:
    out: dict[str, Claim] = {}
    for st in ("discovery", "research"):
        for c in ctx.prior.get(st, {}).get("claims", []):
            cl = Claim.model_validate(c)
            out[cl.id] = cl
    return out


def score_icp(ctx: AgentContext) -> tuple[list[CriterionScore], dict[str, Claim], bool]:
    claims = _claims(ctx)
    facts = [c for c in sorted(claims.values(), key=lambda c: c.id) if c.kind == ClaimKind.FACT]

    def match(pat: str) -> str | None:
        hit = next((c.id for c in facts if re.search(pat, c.text, re.I)), None)
        return hit

    crit: list[CriterionScore] = []
    for name in ("industry_fit", "business_fit", "technical_fit"):
        pts, basis, why = 0.0, [], []
        for p, pat, label in RUBRIC[name]:
            cid = match(pat)
            if cid:
                pts += p; basis.append(cid); why.append(f"+{p:g} {label}")
        crit.append(CriterionScore(name=name, weight=CRITERIA_WEIGHTS[name], score=min(5.0, pts), rationale="; ".join(why) or "No supporting evidence found.", basis_claim_ids=list(dict.fromkeys(basis))))
    # use-case fit from research opportunities
    opps = ctx.prior.get("research", {}).get("opportunities", [])
    raw = sum(OPP_POINTS[o["fit"]] for o in opps)
    explicit = any(VENDOR_DEMAND.search(c.text) for c in facts)
    cap = 5.0 if explicit else 3.0
    uc = min(5.0, raw, cap)
    basis = sorted({b for o in opps for b in o["basis_claim_ids"]})
    crit.append(CriterionScore(
        name="use_case_fit", weight=CRITERIA_WEIGHTS["use_case_fit"], score=uc,
        rationale=f"{len(opps)} inferred opportunities worth {raw:g} pts; capped at {cap:g} because " +
                  ("explicit vendor-demand evidence exists." if explicit else "no retrieved source states that Sarvam is seeking a vendor or procuring these capabilities (all opportunities are inferences)."),
        basis_claim_ids=basis))
    pts, basis, why = 0.0, [], []
    for p, pat, label in RUBRIC["commercial_relevance"]:
        cid = match(pat)
        if cid:
            pts += p; basis.append(cid); why.append(f"+{p:g} {label}")
    crit.append(CriterionScore(name="commercial_relevance", weight=CRITERIA_WEIGHTS["commercial_relevance"], score=min(5.0, pts), rationale="; ".join(why) or "No supporting evidence found.", basis_claim_ids=list(dict.fromkeys(basis))))
    pen, basis, why = 0.0, [], []
    for p, pat, label in BUILD_PENALTIES:
        cid = match(pat)
        if cid:
            pen += p; basis.append(cid); why.append(f"-{p:g} {label}")
    crit.append(CriterionScore(name="buy_vs_build_headroom", weight=CRITERIA_WEIGHTS["buy_vs_build_headroom"], score=max(0.0, 5.0 - pen),
                               rationale="Starts at 5; " + ("; ".join(why) if why else "no build-in-house signals found."), basis_claim_ids=list(dict.fromkeys(basis))))
    return crit, claims, explicit


def total(crit: list[CriterionScore]) -> float:
    return round(sum(c.weight * c.score / 5 for c in crit), 2)


class QualificationAgent(WorkingAgent):
    name, stage = "lead_qualification_agent", "qualification"

    def run(self, ctx: AgentContext, feedback: list[Issue]) -> QualificationOutput:
        crit, claims, explicit = score_icp(ctx)
        t = total(crit)
        gaps = [c.rationale for c in crit if c.name == "buy_vs_build_headroom"]
        gaps.append("Sarvam sells agent, document-AI and voice products itself, so the ICP's agent/RAG offering competes with Sarvam's own products rather than meeting a stated need.")
        if not explicit:
            gaps.append("No retrieved source shows Sarvam seeking external vendors for any ICP capability.")
        unc = [f for f in ctx.prior.get("research", {}).get("flags", [])] or ["None flagged by research."]
        unc.append("Score rests on public-web evidence only; internal priorities, budgets and procurement processes are unknown.")
        return QualificationOutput(
            icp_name=ICP_NAME, criteria=crit, total_score=t, tier=tier_for(t), fit_gaps=gaps, uncertainties=unc,
            demand_vs_capability_note=("The ICP is hypothetical. Fit scores describe where HypotheticalCo's capabilities could map onto Sarvam's observable activity. "
                                       "They are not evidence of Sarvam's demand; demand is evidenced only where a FACT claim shows Sarvam hiring, planning or stating a need."))


class QualificationReviewAgent(ReviewAgent):
    name, stage = "qualification_review_agent", "qualification"

    def check(self, ctx: AgentContext, out: QualificationOutput):
        issues, passed = [], []
        by = {c.name: c for c in out.criteria}
        if set(by) != set(CRITERIA_WEIGHTS) or len(by) != len(out.criteria):
            issues.append(Issue(code="CRITERIA_MISMATCH", severity="critical", message=f"Criteria {sorted(by)} differ from the ICP definition {sorted(CRITERIA_WEIGHTS)}."))
        else:
            passed.append("criteria_match_icp")
        for c in out.criteria:
            if c.name in CRITERIA_WEIGHTS and c.weight != CRITERIA_WEIGHTS[c.name]:
                issues.append(Issue(code="WEIGHT_TAMPERED", severity="critical", message=f"{c.name}: weight {c.weight} != ICP weight {CRITERIA_WEIGHTS[c.name]}."))
        calc = total(out.criteria)
        if abs(calc - out.total_score) > 0.05:
            issues.append(Issue(code="ARITHMETIC_ERROR", severity="critical", message=f"Reported total {out.total_score} != recomputed {calc}."))
        else:
            passed.append("arithmetic_correct")
        if out.tier != tier_for(out.total_score):
            issues.append(Issue(code="TIER_MISMATCH", severity="major", message=f"Tier {out.tier} inconsistent with score {out.total_score} (expected {tier_for(out.total_score)})."))
        known = _claims(ctx)
        for c in out.criteria:
            if not c.rationale.strip():
                issues.append(Issue(code="NO_RATIONALE", severity="major", message=f"{c.name} has no rationale."))
            missing = [b for b in c.basis_claim_ids if b not in known]
            if missing:
                issues.append(Issue(code="UNKNOWN_BASIS_CLAIM", severity="critical", message=f"{c.name} cites claims not in approved upstream outputs: {missing[:3]}"))
            if c.score >= 4 and not any(b in known and known[b].kind == ClaimKind.FACT for b in c.basis_claim_ids):
                issues.append(Issue(code="UNSUPPORTED_HIGH_SCORE", severity="critical", message=f"{c.name} scored {c.score} with no FACT claim in its basis."))
            if c.score > 0 and c.name != "use_case_fit" and not c.basis_claim_ids:
                issues.append(Issue(code="SCORE_WITHOUT_BASIS", severity="major", message=f"{c.name} has points but no cited evidence."))
        # independent re-score against the rubric
        crit, _, explicit = score_icp(ctx)
        for c in crit:
            got = by.get(c.name)
            if got and abs(got.score - c.score) > 0.5:
                issues.append(Issue(code="RUBRIC_DEVIATION", severity="major", message=f"{c.name}: reported {got.score}, rubric re-score gives {c.score}."))
        uc = by.get("use_case_fit")
        if uc and not explicit and uc.score > 3:
            issues.append(Issue(code="DEMAND_NOT_EVIDENCED", severity="critical", message="use_case_fit > 3 without any explicit vendor-demand evidence (capability conflated with demand)."))
        if "hypothetical" not in out.demand_vs_capability_note.lower():
            issues.append(Issue(code="ICP_NOT_LABELLED_HYPOTHETICAL", severity="major", message="Note must label the ICP as hypothetical and separate demand from capability."))
        if not out.fit_gaps or not out.uncertainties:
            issues.append(Issue(code="NO_GAPS_OR_UNCERTAINTIES", severity="major", message="Fit gaps and uncertainties must be stated."))
        if all(c.score >= 4.5 for c in out.criteria):
            issues.append(Issue(code="IMPLAUSIBLY_PERFECT", severity="major", message="Every criterion near maximum; likely uncritical scoring."))
        if not any(i.severity in ("critical", "major") for i in issues):
            passed.append("rubric_rescore_consistent")
        return issues, passed
