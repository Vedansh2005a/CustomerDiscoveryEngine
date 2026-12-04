"""Stage 3: Decision-Maker Discovery Agent + its dedicated Decision-Maker Review Agent.

Only people whose *employment at the target* is stated by a retrieved source are listed. Contact fields are never
populated by this agent: publicly verifiable contact details are not in the evidence, and guessing is forbidden.
"""
from __future__ import annotations

import re
from collections import defaultdict

from ..checks import detect_role_conflicts
from ..schemas import Contact, DecisionMakerOutput, Evidence, Issue, Person
from .base import AgentContext, ReviewAgent, WorkingAgent

N = r"(?:Dr\.\s)?([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)"
# Each pattern asserts employment/leadership AT the target (Sarvam). group(1) is the person (and group(2) a 2nd founder/title).
EMPLOY = [
    ("founder", re.compile(r"founded .*? by " + N + r"(?:\s\(\w+\))?\s(?:and)\s" + N)),
    ("cofounder", re.compile(N + r",\s(?:co-founder)")),
    ("cofounder2", re.compile(r"[Cc]o-founder\s" + N)),
    ("role_paren", re.compile(N + r"\s\((CEO|CTO|COO|CFO)\)")),
    ("role_comma", re.compile(N + r",\s(CEO|CTO|COO|CFO)\b")),
    ("named_as", re.compile(r"named " + N + r" as ([a-z ]+ \(CBO\))")),
    ("joined", re.compile(N + r",[^.]*?\bjoined (?:Sarvam)")),
]
CUSTOMER_ORGS = ["Tata Capital", "SBI Life", "CRED", "IDFC", "LIC", "Lightspeed", "Peak XV", "Khosla", "Bessemer", "HCLTech", "Ministry of Agriculture"]
PRIORITY = [("CEO", "HIGH"), ("CTO", "HIGH"), ("chief business officer", "HIGH"), ("president", "HIGH"), ("co-founder", "HIGH"),
            ("CIO", "HIGH"), ("VP Engineering", "HIGH"), ("Head of AI", "HIGH"), ("Head of Business Development", "HIGH"), ("procurement", "MEDIUM")]
EXPECTED_ROLES = ["CIO", "VP Engineering", "Head of AI", "Head of Business Development", "Procurement lead"]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d\s().-]{8,}\d")


def relevance_for(title: str) -> str:
    t = title.lower()
    for kw, rel in PRIORITY:
        if kw.lower() in t:
            return rel
    return "LOW"


class DecisionMakerAgent(WorkingAgent):
    name, stage = "decision_maker_discovery_agent", "decision_makers"

    def run(self, ctx: AgentContext, feedback: list[Issue]) -> DecisionMakerOutput:
        people: dict[str, dict] = defaultdict(lambda: {"titles": [], "ev": [], "src": set()})
        rejected: list[str] = []
        for d in sorted(ctx.store.docs.values(), key=lambda x: x.source_id):
            for line in d.lines:
                for kind, pat in EMPLOY:
                    for m in pat.finditer(line):
                        names = [g for g in m.groups() if g and g[0].isupper() and " " in g]
                        titles = []
                        if kind == "founder":
                            titles = ["co-founder"] * len(names)
                        elif kind in ("cofounder", "cofounder2"):
                            titles = ["co-founder"]
                        elif kind in ("role_paren", "role_comma"):
                            titles = [m.group(2)]
                        elif kind == "named_as":
                            titles = [m.group(2)]
                        elif kind == "joined":
                            titles = ["research hire (title not stated in source)"]
                        for n, t in zip(names, titles):
                            n = n.replace("Dr. ", "")
                            if any(re.search(rf"{re.escape(o)}\s+(?:Chief|Head|CEO|CDO|CTO)\b.*{re.escape(n)}", line) for o in CUSTOMER_ORGS):
                                rejected.append(f"{n}: title belongs to a customer/investor organisation, not the target")
                                continue
                            p = people[n]
                            p["titles"].append((t, d.source_id))
                            p["ev"].append(Evidence(source_id=d.source_id, url=d.url, quote=line))
                            p["src"].add(d.source_id)
        conflicts = detect_role_conflicts(ctx.store)
        conflicted = {v.value.split(" is ")[0] for c in conflicts for v in c.values}
        out: list[Person] = []
        for n, p in sorted(people.items(), key=lambda kv: (-max({"HIGH": 2, "MEDIUM": 1, "LOW": 0}[relevance_for(t)] for t, _ in kv[1]["titles"]), kv[0])):
            seen, parts = set(), []
            for t, s in p["titles"]:
                if (t, s) not in seen:
                    seen.add((t, s))
                    parts.append(f"{t} ({s})")
            title = "; ".join(parts)
            rel = max((relevance_for(t) for t, _ in p["titles"]), key=lambda r: {"HIGH": 2, "MEDIUM": 1, "LOW": 0}[r])
            tl = title.lower()
            if "chief business officer" in tl or "president" in tl:
                reason = "Stated to lead enterprise and government business and to oversee marketing, finance, forward-deployed engineering and commercial operations (per source); the likeliest commercial counterpart."
            elif rel == "HIGH":
                reason = "Founder/C-level executive; likely sponsor for technology and strategy decisions."
            elif rel == "MEDIUM":
                reason = "Possible influence on purchasing."
            else:
                reason = "Not a likely buyer for this ICP (research role)."
            uniq_ev = list({e.quote: e for e in p["ev"]}.values())
            out.append(Person(name=n, title=title, relevance=rel, relevance_reason=reason, evidence=uniq_ev,  # type: ignore[arg-type]
                              contact=Contact(), title_conflict=n in conflicted))
        have_titles = " ".join(p.title.lower() for p in out)
        unknowns = [f"{r}: not identified in retrieved sources." for r in EXPECTED_ROLES if r.lower().split()[0] not in have_titles]
        unknowns.append("Contact details (email/phone/LinkedIn): not collected. None were present in verifiable sources; the BDA must enrich them with an authorised tool.")
        return DecisionMakerOutput(people=out, rejected_candidates=sorted(set(rejected)), unknowns=unknowns)


class DecisionMakerReviewAgent(ReviewAgent):
    name, stage = "decision_maker_review_agent", "decision_makers"

    def check(self, ctx: AgentContext, out: DecisionMakerOutput):
        issues, passed = [], []
        conflicted = {v.value.split(" is ")[0] for c in detect_role_conflicts(ctx.store) for v in c.values}
        for p in out.people:
            ok = True
            for ev in p.evidence:
                if not ctx.store.url_known(ev.source_id, ev.url):
                    issues.append(Issue(code="URL_MISMATCH", severity="critical", message=f"{p.name}: URL {ev.url} does not match source {ev.source_id}.")); ok = False
                elif not ctx.store.has_quote(ev.source_id, ev.quote):
                    issues.append(Issue(code="UNSUPPORTED_QUOTE", severity="critical", message=f"{p.name}: quote not found in {ev.source_id}.")); ok = False
            quotes = " ".join(e.quote for e in p.evidence)
            last = p.name.split()[-1]
            if last not in quotes:
                issues.append(Issue(code="NAME_NOT_IN_EVIDENCE", severity="critical", message=f"{p.name}: name does not appear in the cited evidence (possible fabrication)."))
                ok = False
            # affiliation: the quote must assert employment at the target by one of the known patterns, with this name
            asserted = any(last in (g or "") for e in p.evidence for _, pat in EMPLOY for m in pat.finditer(e.quote) for g in m.groups())
            if not asserted:
                issues.append(Issue(code="AFFILIATION_UNVERIFIED", severity="critical", message=f"{p.name}: no cited source asserts employment at {ctx.company}."))
                ok = False
            if any(re.search(rf"{re.escape(o)}\s+(?:Chief|Head|CEO|CDO|CTO)\b.*{re.escape(last)}", quotes) for o in CUSTOMER_ORGS):
                issues.append(Issue(code="WRONG_ORGANISATION", severity="critical", message=f"{p.name}: title belongs to another organisation."))
                ok = False
            # relevance
            expected = relevance_for(p.title)
            if p.relevance == "HIGH" and expected != "HIGH":
                issues.append(Issue(code="RELEVANCE_MISMATCH", severity="major", message=f"{p.name}: marked HIGH but title {p.title!r} is not a priority decision-maker role."))
            # contact info
            for kind, val, pat in (("email", p.contact.email, EMAIL), ("phone", p.contact.phone, PHONE)):
                if val:
                    corroborated = p.contact.evidence_quote and val in p.contact.evidence_quote and ctx.store.has_quote(p.evidence[0].source_id, p.contact.evidence_quote) or \
                        any(val in d.text for d in ctx.store.docs.values())
                    if not corroborated:
                        issues.append(Issue(code="UNVERIFIED_CONTACT", severity="critical", message=f"{p.name}: {kind} {val!r} appears in no retrieved source (fabricated?)."))
                        ok = False
            if p.name in conflicted and not p.title_conflict:
                issues.append(Issue(code="TITLE_CONFLICT_NOT_FLAGGED", severity="major", message=f"{p.name}: sources disagree on title but title_conflict is False."))
            if ok:
                passed.append(f"verified:{p.name}")
        if not any(p.relevance == "HIGH" for p in out.people):
            issues.append(Issue(code="NO_RELEVANT_DECISION_MAKER", severity="major", message="No HIGH-relevance decision-maker identified although the store names founders/executives." if ctx.store.docs else "none"))
        if not out.unknowns:
            issues.append(Issue(code="UNKNOWNS_NOT_DECLARED", severity="minor", message="No unknowns declared (priority roles not found / contacts not collected)."))
        return issues, passed
