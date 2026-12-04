"""Pluggable research providers. Each returns an EvidenceStore of real retrieved documents.

local_corpus : reads previously retrieved documents from disk (data/evidence/<slug>/*.json) with recorded provenance.
tavily       : live web search via the Tavily API; requires TAVILY_API_KEY. Implemented but NOT exercised live in this
               build (no key and no outbound access from the sandbox) - covered only by a mocked-transport unit test.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx

from .evidence import EvidenceDoc, EvidenceStore, SourceUnavailable


def slug(company: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", company.lower().replace(" ai", "")).strip("-")


class LocalCorpusProvider:
    name = "local_corpus"

    def __init__(self, corpus_dir: str):
        self.corpus_dir = corpus_dir

    def load(self, company: str, website: str) -> EvidenceStore:
        return EvidenceStore.from_dir(f"{self.corpus_dir}/{slug(company)}")


class TavilyProvider:
    name = "tavily"

    def __init__(self, api_key: str | None, transport: httpx.BaseTransport | None = None):
        if not api_key:
            raise SourceUnavailable("TAVILY_API_KEY is not set; live web research is unavailable.")
        self.api_key, self.transport = api_key, transport

    def load(self, company: str, website: str) -> EvidenceStore:
        host = urlparse(website).netloc.replace("www.", "")
        docs: list[EvidenceDoc] = []
        with httpx.Client(transport=self.transport, timeout=30) as c:
            for i, q in enumerate([f"{company} company products funding", f"{company} leadership executives", f"{company} partnerships customers hiring"]):
                r = c.post("https://api.tavily.com/search", json={"api_key": self.api_key, "query": q, "max_results": 5, "include_raw_content": False})
                if r.status_code != 200:
                    raise SourceUnavailable(f"Tavily returned HTTP {r.status_code}")
                for j, hit in enumerate(r.json().get("results", [])):
                    u = hit["url"]
                    official = urlparse(u).netloc.replace("www.", "").endswith(host)
                    text = "\n".join(s.strip() for s in re.split(r"(?<=[.!?])\s+", hit.get("content", "")) if len(s.strip()) > 20)
                    if not text:
                        continue
                    docs.append(EvidenceDoc(
                        source_id=f"T{i}{j}", url=u, title=hit.get("title", u), publisher=urlparse(u).netloc,
                        source_type="OFFICIAL" if official else "PRESS", published_date=None,
                        retrieved_at=datetime.now(timezone.utc), retrieval_method="Tavily search snippet",
                        fidelity_note="Search-result snippet, not full page text.", text=text))
        if not docs:
            raise SourceUnavailable("Tavily returned no usable results.")
        return EvidenceStore(list({d.url: d for d in docs}.values()))


def get_research_provider(settings):
    p = settings.research_provider.lower()
    if p == "local_corpus":
        return LocalCorpusProvider(settings.corpus_dir)
    if p == "tavily":
        return TavilyProvider(settings.tavily_api_key)
    raise SourceUnavailable(f"Unknown research provider: {p}")
