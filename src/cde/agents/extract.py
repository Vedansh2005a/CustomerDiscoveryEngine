"""Deterministic evidence -> claim extraction shared by the discovery and research agents."""
from __future__ import annotations

import re

from ..evidence import EvidenceStore
from ..icp import RULES, SignalRule
from ..schemas import Claim, ClaimKind, Evidence, Opportunity

# topic -> regex over a source line. Order = priority for display only.
TOPICS: dict[str, str] = {
    "company_background": r"headquartered|legal entity|tagline|headline|\bfounded\b|aims to build|Indian company building|India-first|IndiaAI Mission",
    "leadership": r"founder|\bCEO\b|\bCTO\b|president and chief|chief business officer|co-founder",
    "products": r"Voice Agents|\bStudio\b|\bArya\b|Doc Agents|Content Studio|Token Factory|Document AI|Work Agents|Coding Agents|Sarvam Edge|Model Training|Prism",
    "models": r"Sarvam 105B|Sarvam 30B|Sarvam-M|Bulbul|Saaras|Sarvam Vision|Mayura|Sarvam Translate|new suite of Indian language AI models",
    "apis_developer": r"\bAPI\b|developer|Developer|documentation|free tier|dashboard",
    "voice_ai": r"[Vv]oice|[Ss]peech|Text-to-Speech|Bulbul|Saaras|telephony",
    "language_ai": r"Indian languages|multilingual|[Tt]ranslat|Indic|11 Indian languages|22 languages",
    "customers": r"Tata Capital|SBI Life|Ministry of Agriculture|\bCRED\b|IDFC|\bLIC\b|policyholders|farmers|customers include|over 100 enterprises",
    "partnerships": r"HCLTech|NVIDIA|Cognizant|partner",
    "funding": r"\braised\b|\braising\b|Series [AB]|\bvaluation\b|\binvestors?\b|\$\d",
    "hiring": r"hiring|open positions|FDEs?\b|forward-deployed|recruiting",
    "developments": r"Epoch|hire came|joined|named .* as|appointment|recent releases|launch|plans to|aims at|announced",
    "security_compliance": r"SOC 2|\bISO\b|DPDP|data residency|audit trails",
    "deployment_model": r"on-prem|forward-deployed|deployment flexibility|Sarvam Edge|On-Device",
}

REQUIRED_TOPICS = ["company_background", "leadership", "products", "models", "apis_developer", "voice_ai",
                   "language_ai", "customers", "partnerships", "funding", "hiring", "developments"]


def build_pool(store: EvidenceStore) -> list[Claim]:
    """Every (source line, topic) pair that matches becomes a FACT claim whose quote is the line itself."""
    pool: list[Claim] = []
    for d in sorted(store.docs.values(), key=lambda x: x.source_id):
        for i, line in enumerate(d.lines):
            for topic, pat in TOPICS.items():
                if re.search(pat, line):
                    pool.append(Claim(id=f"C-{d.source_id}-{i:02d}-{topic}", topic=topic, text=line, kind=ClaimKind.FACT,
                                      evidence=[Evidence(source_id=d.source_id, url=d.url, quote=line)]))
    return pool


def select(pool: list[Claim], store: EvidenceStore, per_topic: int) -> list[Claim]:
    """Per topic: official sources first, then press newest-first, then stable id order."""
    def key(c: Claim):
        d = store.docs[c.evidence[0].source_id]
        return (0 if d.source_type == "OFFICIAL" else 1, -(d.published_date.toordinal() if d.published_date else 0), c.id)
    out: list[Claim] = []
    for topic in TOPICS:
        out += sorted((c for c in pool if c.topic == topic), key=key)[:per_topic]
    return out


def run_rules(pool: list[Claim], kinds: tuple[str, ...], official_only_store: EvidenceStore | None = None) -> list[tuple[SignalRule, list[str]]]:
    """Return (rule, basis claim ids) for every rule whose requirements are all matched by FACT claims in the pool."""
    fired = []
    for r in RULES:
        if r.kind not in kinds:
            continue
        basis: list[str] = []
        for pat in r.requires:
            hit = next((c for c in sorted(pool, key=lambda c: c.id) if re.search(pat, c.text, re.I)), None)
            if hit is None:
                break
            basis.append(hit.id)
        else:
            fired.append((r, basis))
    return fired


def to_opportunity(rule: SignalRule, basis: list[str]) -> Opportunity:
    return Opportunity(id=f"OPP-{rule.id}", title=rule.title, icp_capability=rule.capability, fit=rule.fit,  # type: ignore[arg-type]
                       rationale=rule.rationale, basis_claim_ids=basis, counter_considerations=rule.counter)
