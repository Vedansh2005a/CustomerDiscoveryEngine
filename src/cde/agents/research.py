"""Stage 2: Company Research Agent + its dedicated Research Review Agent."""
from __future__ import annotations

import re
from datetime import date

from ..checks import all_conflicts
from ..schemas import ClaimKind, Issue, ResearchOutput
from .base import ABSOLUTES, HEDGES, AgentContext, ReviewAgent, WorkingAgent, verify_claims
from .discovery import drop_flagged
from .extract import REQUIRED_TOPICS, build_pool, run_rules, select, to_opportunity

SELF_REPORTED = re.compile(r"reported to|reports |reported |claims|says it|says |states it|according to the article|without independent verification|plans to|aims", re.I)


class ResearchAgent(WorkingAgent):
    name, stage = "company_research_agent", "research"

    def run(self, ctx: AgentContext, feedback: list[Issue]) -> ResearchOutput:
        pool = build_pool(ctx.store)
        per_topic = ctx.settings.max_claims_per_topic
        widen = {i.code.split(":", 1)[1] for i in feedback if i.code.startswith("MISSING_TOPIC:")}
        claims = select(pool, ctx.store, per_topic)
        for t in widen:  # rework: take more evidence for topics the reviewer said were thin
            have = {c.id for c in claims}
            claims += [c for c in pool if c.topic == t and c.id not in have]
        fired = run_rules(pool, ("opportunity", "pain_point"))
        have = {c.id for c in claims}
        for _, basis in fired:
            for bid in basis:
                if bid not in have:
                    claims.append(next(c for c in pool if c.id == bid))
                    have.add(bid)
        claims = drop_flagged(claims, feedback)
        opps = [to_opportunity(r, b) for r, b in fired if r.kind == "opportunity"]
        pains = [to_opportunity(r, b) for r, b in fired if r.kind == "pain_point"]
        covered = sorted({c.topic for c in claims})
        unknowns = [f"No evidence retrieved for topic: {t}" for t in REQUIRED_TOPICS if t not in covered]
        unknowns += ["Enterprise-tier (non-API) pricing: not found in retrieved sources.",
                     "Sarvam's internal technology stack and vendor relationships beyond those named in sources: not found in retrieved sources."]
        flags = [f"{c.kind}: {c.attribute} - {c.note}" for c in all_conflicts(ctx.store)]
        sr = [c.id for c in claims if SELF_REPORTED.search(c.text)]
        if sr:
            flags.append(f"SELF_REPORTED_OR_UNVERIFIED: {len(sr)} claim(s) are the company's own statements, stated plans, or reported without independent verification (e.g. {', '.join(sr[:3])}).")
        today = date.today()
        for d in ctx.store.docs.values():
            if d.published_date and (today - d.published_date).days > ctx.settings.stale_days:
                flags.append(f"STALE_SOURCE: {d.source_id} published {d.published_date}")
        return ResearchOutput(claims=claims, opportunities=opps, pain_points=pains, topics_covered=covered, unknowns=unknowns,
                              flags=flags, sources_used=sorted({c.evidence[0].source_id for c in claims}))


class ResearchReviewAgent(ReviewAgent):
    name, stage = "research_review_agent", "research"

    def check(self, ctx: AgentContext, out: ResearchOutput):
        issues, passed = [], []
        ci, facts, ok = verify_claims(out.claims, ctx)
        issues += ci
        if facts and ok == facts:
            passed.append("all_fact_claims_verified")
        # source quality / diversity (recomputed from claims' actual sources)
        srcs = {c.evidence[0].source_id for c in out.claims if c.evidence}
        types = {ctx.store.docs[s].source_type for s in srcs if s in ctx.store.docs}
        if len(srcs) < 3:
            issues.append(Issue(code="INSUFFICIENT_SOURCES", severity="major", message=f"Only {len(srcs)} distinct source(s) used; need at least 3."))
        else:
            passed.append("source_diversity>=3")
        if "OFFICIAL" not in types:
            issues.append(Issue(code="NO_OFFICIAL_SOURCE", severity="major", message="No official source among claims."))
        if "PRESS" not in types and len(ctx.store.docs) > len(ctx.store.official()):
            issues.append(Issue(code="NO_INDEPENDENT_SOURCE", severity="major", message="Independent (press) sources exist in the store but none were used."))
        elif "PRESS" in types:
            passed.append("independent_source_used")
        # topic coverage: a missing topic is only acceptable if the store truly has nothing for it
        pool_topics = {c.topic for c in build_pool(ctx.store)}
        covered = {c.topic for c in out.claims}
        for t in REQUIRED_TOPICS:
            if t not in covered:
                if t in pool_topics:
                    issues.append(Issue(code=f"MISSING_TOPIC:{t}", severity="major", message=f"Topic {t!r} has evidence in the store but is absent from the output."))
                elif not any(t in u for u in out.unknowns):
                    issues.append(Issue(code=f"UNDECLARED_UNKNOWN:{t}", severity="major", message=f"Topic {t!r} has no evidence and is not declared in unknowns."))
        if all(t in covered or t not in pool_topics for t in REQUIRED_TOPICS):
            passed.append("topic_coverage_complete_given_store")
        # contradictions / outdated info must be flagged
        for c in all_conflicts(ctx.store):
            if not any(c.attribute in f for f in out.flags):
                issues.append(Issue(code="UNFLAGGED_CONTRADICTION", severity="major", message=f"Detected {c.kind} on {c.attribute!r} but the research output does not flag it."))
        # inference hygiene
        have = {c.id for c in out.claims}
        for o in out.opportunities + out.pain_points:
            if any(b not in have for b in o.basis_claim_ids):
                issues.append(Issue(code="DANGLING_BASIS", severity="major", message=f"{o.id} cites claims missing from output."))
            if not o.counter_considerations.strip():
                issues.append(Issue(code="NO_COUNTER_CONSIDERATION", severity="major", message=f"{o.id} has no counter-considerations."))
            if ABSOLUTES.search(o.rationale):
                issues.append(Issue(code="ASSUMPTION_PRESENTED_AS_FACT", severity="critical", message=f"{o.id} rationale uses absolute language."))
            elif not HEDGES.search(o.rationale):
                issues.append(Issue(code="UNHEDGED_INFERENCE", severity="minor", message=f"{o.id} rationale is not hedged."))
            if any(c.id in o.basis_claim_ids and c.kind != ClaimKind.FACT for c in out.claims):
                issues.append(Issue(code="INFERENCE_BASED_ON_NON_FACT", severity="major", message=f"{o.id} rests on a non-FACT claim."))
        for c in out.claims:
            if c.kind == ClaimKind.INFERENCE and not HEDGES.search(c.text):
                issues.append(Issue(code="UNHEDGED_INFERENCE", severity="minor", claim_id=c.id, message="Inference claim not hedged."))
        return issues, passed
