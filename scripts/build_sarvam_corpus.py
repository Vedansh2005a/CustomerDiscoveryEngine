"""Write the Sarvam AI evidence corpus to data/evidence/sarvam/*.json.

PROVENANCE (read this before trusting the corpus):
  Every page below was retrieved on 2026-12-03 with the Claude WebFetch tool,
  which returns a *model-processed extract* of the page, not raw HTML. The lines
  in `text` are a one-fact-per-line transcription of those extracts. Wording may
  differ from the live page; numbers/names were transcribed without adding any
  information that the extract did not contain. Anything an extract said was
  "not in the source" is NOT present here.
  The shell sandbox cannot reach these sites directly (network allowlist), which
  is why retrieval went through WebFetch. Nothing in this file was written from
  model memory.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "evidence" / "sarvam"
NOW = datetime(2026, 12, 3, 7, 0, tzinfo=timezone.utc).isoformat()
METHOD = "WebFetch (model-processed extract, transcribed one fact per line)"
NOTE = "Extract of the page, not verbatim HTML. Wording may differ from the live page."

DOCS = [
    dict(
        source_id="S1", url="https://www.sarvam.ai/index.html.md", title="Sarvam: India's Full-Stack Sovereign AI Platform (homepage, markdown)",
        publisher="Sarvam AI", source_type="OFFICIAL", published_date=None,
        text="""
Sarvam is an Indian company building sovereign AI: foundation models, APIs, and enterprise applications tuned for Indian languages, accents, and culture.
Sarvam was founded in August 2023 by Dr. Vivek Raghavan (CEO) and Dr. Pratyush Kumar (CTO).
Sarvam has raised $41M from Lightspeed, Peak XV Partners, and Khosla Ventures.
Sarvam's tagline is "AI for all from India."
The Sarvam platform spans applications, foundation models, and serving infrastructure, supports 11 Indian languages, and reports 62M+ conversations handled at 99.9% uptime.
Voice Agents are conversational agents for collections, support, sales, lead generation, KYC, onboarding, appointment booking, payment follow-ups, and cart recovery.
Sarvam Voice Agents run over voice, WhatsApp, and web, connect to enterprise tools, and are reported to offer sub-500ms latency, 100M+ conversations, 10x ROI, and deployment in under 24 hours.
Studio offers AI dubbing, translation, and subtitles for video, documents, and audio in 11 Indian languages.
Studio lists the Prime Minister's Office, IndiaAI/MeitY, NPTEL, and NCERT as users.
Arya is an enterprise workflow platform for agents covering compliance, customer operations, and document processing, with observability, audit trails, sovereign data residency, and model-agnostic design.
Doc Agents provide document parsing, extraction, and translation for scanned archives, handwritten notes, ancient scripts, complex tables, and Indic scripts.
Text-to-Speech API (Bulbul V4 Flash) supports 11 languages, 83 voices, 224 styles, and under 250 ms to first audio, priced at Rs 20 per 10K characters.
Speech-to-Text API (Saaras v3) transcribes Indian accents and code-mixed speech with diarization, priced at Rs 0.49/min pay-as-you-go.
Translation API (Mayura v1) translates directly between Indian languages across 10+ languages, priced at Rs 20 per 10K characters.
Document Intelligence (Sarvam Vision) is a 3B vision-language model behind the Parse API for OCR, tables, and structure, priced at Rs 0.50 per page.
The Sarvam API also offers Transliteration and Language Identification endpoints.
Sarvam LLMs are Sarvam 105B (flagship, enterprise) and Sarvam 30B (fast, cost-efficient), and both have free tiers.
Sarvam provides developer documentation and a generous free tier for developers.
Sarvam-M is an open-weight hybrid reasoning LLM published on Hugging Face.
Sarvam Translate is an open-weights translation model for 22 languages.
Saaras v3 is a streaming speech recognition model covering 22 languages.
Tata Capital reported a 3x increase in customer engagement with Sarvam multilingual voice agents for consumer loans.
SBI Life uses Sarvam to automate millions of policy calls in 10+ languages covering inquiries, renewals, and claims.
The Ministry of Agriculture used Sarvam for 50,000+ farmer feedback calls for Farmer Field School programs in Maharashtra.
Sarvam says it is sovereign by design: built, deployed, and run in India, with DPDP compliance and data residency controls.
Sarvam says 100% of data stays in India.
Sarvam deploys forward-deployed engineers who work with customer teams.
Sarvam offers deployment flexibility: on-prem, cloud, or edge.
Sarvam's developer dashboard is at indus.sarvam.ai and its documentation is at docs.sarvam.ai.
""",
    ),
    dict(
        source_id="S2", url="https://www.sarvam.ai/about-us", title="About Sarvam AI",
        publisher="Sarvam AI", source_type="OFFICIAL", published_date=None,
        text="""
Sarvam AI's headline is "AI for all from India."
Sarvam AI says it aims to build a full-stack AI platform developed, deployed, and governed entirely in India.
Sarvam AI was founded in August 2023 by Dr. Vivek Raghavan and Dr. Pratyush Kumar.
Dr. Vivek Raghavan has experience building India's digital public infrastructure.
Dr. Pratyush Kumar has led the country's open-source AI efforts across Indian languages.
Sarvam AI's About page lists no executives or titles beyond the two founders.
Sarvam AI is headquartered in Bengaluru, Karnataka, India (732, Chinmaya Mission Hospital Road, Indiranagar Stage 1, Bengaluru 560038).
The legal entity behind Sarvam AI is Axonwise Private Limited.
Sarvam AI lists its investors as Lightspeed, Peak XV Partners, Khosla Ventures, HCLTech, Bessemer Venture Partners, and NVIDIA.
Sarvam AI's About page lists these products: Content Studio, Token Factory, Document AI, Work Agents, Coding Agents, Sarvam Edge, and Model Training.
Sarvam AI's About page lists these APIs: Text to Speech, Speech to Text, Dictate, Doc Digitisation, Translation, and Models.
Sarvam AI states it holds ISO certification and SOC 2 Type II certification.
Sarvam AI says it is recruiting across functions through its careers page.
""",
    ),
    dict(
        source_id="S3", url="https://www.sarvam.ai/announcing-series-a", title="Announcing Series A",
        publisher="Sarvam AI", source_type="OFFICIAL", published_date=None,
        text="""
Sarvam's Series A announcement does not state a funding amount or date in the retrieved text.
Sarvam plans a full-stack offering for Generative AI covering research-led model training and an "enterprise-grade platform for authoring and deployment."
Sarvam plans to train AI models for India's many languages and for voice-first interfaces.
Sarvam plans to co-build domain-specific models with Indian enterprises using their data.
Sarvam aims at "layering GenAI on top of the highly successful India stack specifically for public-good applications."
Hemant Mohapatra, Partner at Lightspeed, says "Lightspeed will be close partners and contribute with our deep capital stack."
""",
    ),
    dict(
        source_id="S4", url="https://www.sarvam.ai/careers", title="Careers at Sarvam AI",
        publisher="Sarvam AI", source_type="OFFICIAL", published_date=None,
        text="""
Sarvam AI's careers page lists 45 open positions, all full time and on-site, in Bengaluru and Delhi.
Sarvam AI's careers page says "Join us in building AI for India, from foundational models to enterprise-grade systems."
Sarvam AI is hiring in Deployment Engineering (4 roles): Agent Engineer; Deployment Strategist; Strategic Deployment Engineer, Chanakya; Technical Partner Enablement Manager.
Sarvam AI is hiring in Engineering (14 roles) including Data Scientist - Evaluations, Chanakya; Infrastructure Engineer; ML Ops Engineer, Chanakya; SDE3, Infrastructure Security Engineer (DevSecOps); Staff Engineer, API Platform; and Staff Engineer - Telephony.
Sarvam AI is hiring in Infrastructure (5 roles): DevOps Engineer; Infrastructure SRE - HPC; Performance Engineer, Inference; Performance Engineer, Kernels; Platform Engineer - AI Infrastructure.
Sarvam AI is hiring in Business Development (1 role): Engagement Manager, Chanakya.
Sarvam AI is hiring in Sales/GTM (4 roles): Engagement Principal, Chanakya; GTM Strategy - Chanakya; GTM & Strategy, Model API; Solution Architect.
Sarvam AI is hiring in Models (3 roles): ML Engineer (Training Infra), Foundational Models; ML Researcher, Foundational Models; Product Manager, Model APIs.
Sarvam AI is hiring in Product (6 roles) including Product Manager On-Device & Edge AI and Product Manager - Chanakya.
Sarvam AI's careers page does not explain what "Chanakya" refers to.
""",
    ),
    dict(
        source_id="S5", url="https://inc42.com/buzz/sarvam-ropes-in-google-cloud-india-md-sashikumar-sreedharan-as-president-cbo/",
        title="Sarvam Ropes In Google Cloud India MD Sashikumar Sreedharan As President & CBO",
        publisher="Inc42", source_type="PRESS", published_date="2026-11-10",
        text="""
Sarvam AI named Sashikumar Sreedharan as president and chief business officer (CBO) and he will also join the company's board of directors.
Sashikumar Sreedharan is the former managing director of Google Cloud India and earlier spent about 35 years at companies including Microsoft India, IBM, Wipro, and Happiest Minds Technologies.
Sashikumar Sreedharan will lead Sarvam's business with enterprises and government institutions and will expand work with digital-native companies, developers, and partners.
Sashikumar Sreedharan will oversee marketing, finance, forward-deployed engineering, service delivery, and commercial operations at Sarvam.
Sarvam says it provides its full-stack AI offerings to "over 100 enterprises and government institutions."
The appointment follows Sarvam's launch of Prism, a decision model, and comes as the company seeks to build a larger enterprise business around its models.
Sarvam closed the first tranche of a $300 Mn Series B, raising $234 Mn at a $1.5 Bn valuation.
Sarvam is reported to be in talks with Cognizant to raise about $300 Mn more at a $3.5-4 Bn valuation.
""",
    ),
    dict(
        source_id="S6", url="https://yourstory.com/ai-story/sarvam-ai-unicorn-raising-234m-india-home-grown-ai",
        title="Sarvam AI becomes unicorn after raising $234M as India doubles down on home-grown AI",
        publisher="YourStory", source_type="PRESS", published_date=None,
        text="""
Sarvam AI raised $234 million in the first close of its Series B funding round.
The Sarvam AI Series B round values the company at $1.5 billion.
The Sarvam AI Series B was led by HCLTech with Bessemer Venture Partners, and Khosla Ventures and Peak XV Partners also participated.
Sarvam AI's prior round in late 2023 raised $41 million from Lightspeed Venture Partners, Peak XV Partners, and Khosla Ventures.
Sarvam AI plans to use the new capital to "train its next generation of frontier AI models."
Sarvam AI plans to expand research in "agentic AI, coding and cybersecurity systems."
Sarvam AI plans to scale computing infrastructure and speed up rollouts to enterprises and government bodies.
Sarvam AI is collecting data from "17 million farmers for India's Ministry of Agriculture."
Sarvam AI supports "outreach efforts involving 45 million insurance policyholders" through AI voice systems.
Sarvam AI is partnering with HCLTech to combine Sarvam's models and infrastructure with HCLTech's engineering expertise and enterprise customer base.
Sarvam AI reports "more than 2 million conversations every day," "over 10 million API calls daily," "digitised more than 35 million pages," and "transcribed over 500,000 hours of audio every month."
""",
    ),
    dict(
        source_id="S7", url="https://india.entrepreneur.com/business-news/sarvam-unveils-new-ai-models-hires-former-xai-researcher-devendra-chaplot",
        title="Sarvam Unveils New AI Models, Hires Former xAI Researcher Devendra Chaplot",
        publisher="Entrepreneur India", source_type="PRESS", published_date="2026-07-31",
        text="""
Sarvam AI announced product updates at its two-day Epoch conference, including a new suite of Indian language AI models and developer tools.
Devendra Chaplot, most recently of xAI, joined Sarvam AI to strengthen its research team and the article does not give his title.
The Sarvam AI hire came weeks after Sarvam raised USD 234 million in the first close of its Series B round.
Sarvam AI is a Bengaluru-based startup building foundation models and AI infrastructure for India.
Co-founder Pratyush Kumar said the total compute for three models was about USD 20 million and described it as "a single-digit million dollar model."
""",
    ),
    dict(
        source_id="S8", url="https://www.businesstoday.in/technology/news/story/meet-the-minds-behind-sarvam-ai-how-pratyush-kumar-and-vivek-raghavan-are-building-indias-sovereign-ai-stack-515472-2026-02-10",
        title="Meet the minds behind Sarvam AI: How Pratyush Kumar and Vivek Raghavan are building India's sovereign AI stack",
        publisher="Business Today", source_type="PRESS", published_date="2026-02-10",
        text="""
Pratyush Kumar, CEO, leads product development, research, and overall strategy at Sarvam AI.
Pratyush Kumar co-founded One Fourth Labs and AI4Bharat before founding Sarvam AI in August 2023.
Vivek Raghavan, co-founder, volunteered with the Unique Identification Authority of India (UIDAI) on Aadhaar's biometric systems for nearly 12 years.
Sarvam AI is backed by Lightspeed Venture Partners and Peak XV Partners.
Sarvam AI pursues an "India-first strategy" combining multilingual intelligence, "sovereign data approaches," and "enterprise-ready deployment."
Sarvam AI is a participant in the IndiaAI Mission, developing what the article calls India's first sovereign, multilingual foundational large language model.
Sarvam AI's recent releases include Bulbul V3, Sarvam Arya, and Sarvam Vision, part of a 14-day launch streak.
Sarvam Vision is a document intelligence model and the company claims it "outperformed leading global models in Optical Character Recognition (OCR) benchmarks," a claim the article reports without independent verification.
""",
    ),
    dict(
        source_id="S9", url="https://analyticsindiamag.com/ai-news/sarvam-ai-opens-hiring-for-forward-deployed-engineers",
        title="Sarvam AI opens hiring for forward deployed engineers",
        publisher="Analytics India Magazine", source_type="PRESS", published_date="2026-07-08",
        text="""
Sarvam AI is hiring forward-deployed engineers (FDEs) who write integration scripts, configure the platform, fix bugs, and serve as the main technical contact for enterprise accounts.
Sarvam AI is expanding deployments of its AI platform across Indian enterprises and public institutions.
Sarvam AI's customers include Tata Capital, SBI Life, CRED, IDFC, and LIC according to the article.
Sarvam AI recently closed $234 million toward a planned $300 million Series B at a $1.5 billion valuation led by HCLTech and Bessemer Venture Partners, with Khosla Ventures and Peak XV Partners participating.
Sarvam AI's job listing says "We're looking for an FDE to work directly with enterprise clients integrating our platform into their business workflows."
Sarvam AI said FDEs will "own the technical arc of customer engagements, from scoping the solution through to the system running in production."
""",
    ),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for d in DOCS:
        d = dict(d)
        d["text"] = "\n".join(l.strip() for l in d["text"].strip().splitlines() if l.strip())
        d.update(retrieved_at=NOW, retrieval_method=METHOD, fidelity_note=NOTE)
        (OUT / f"{d['source_id']}.json").write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(DOCS)} evidence docs to {OUT}")


if __name__ == "__main__":
    main()
