"""
research_agent.py

Pipeline:

    apps_seed.json
        -> search (SearchProvider)
        -> evidence extraction (candidate URLs + snippets)
        -> structured classification (Extractor -> AppRecord fields)
        -> confidence assignment
        -> data/candidates.json  (NOT yet verified)

This does NOT write directly to the final dataset. verify.py consumes
candidates.json and produces data/apps.json, so "found by the agent" and
"confirmed correct" stay two separate, auditable steps (see schemas.py:
VerificationStatus).

--------------------------------------------------------------------------
ACTION REQUIRED TO RUN THIS FOR REAL
--------------------------------------------------------------------------
This module needs two things this sandbox does not have:

  1. A web search/fetch backend with outbound internet to arbitrary
     documentation domains (this sandbox's egress is allowlisted to
     package registries only - npm/pypi/GitHub - not to salesforce.com,
     stripe.com, etc.)
  2. An LLM API key (ANTHROPIC_API_KEY) to run the extraction step,
     which turns raw search results into structured fields.

Without both, `python research_agent.py` will raise NotImplementedError
at the SearchProvider call. This is intentional - the alternative is
silently returning fake data, which is exactly what this project is
trying to stop doing.

For this project phase, the candidate data in data/candidates.json was
produced by manually running the equivalent steps (web search + manual
extraction) once per flagged app, and is logged in logs/research_log.json
with the real query and source used. See README.md, "How this dataset
was actually produced" for the honest account.
--------------------------------------------------------------------------
"""

import json
import os
import sys
import datetime
from dataclasses import dataclass
from typing import Optional

sys.path.insert(0, os.path.dirname(__file__))
from schemas import AppRecord, Evidence, Confidence, VerificationStatus


class SearchProvider:
    """Abstract interface. Plug in Tavily / SerpAPI / Bing / Composio search toolkit / etc."""
    def search(self, query: str, max_results: int = 5) -> list:
        raise NotImplementedError(
            "No SearchProvider configured. Set SEARCH_API_KEY and wire a real "
            "provider (see README) - this sandbox has no general internet access."
        )

    def fetch(self, url: str) -> str:
        raise NotImplementedError("No fetch backend configured.")


class Extractor:
    """Abstract interface. Turns raw search/fetch results into structured fields.
    A real implementation calls an LLM (e.g. Anthropic API) with the search
    results and the schemas.AppRecord field definitions as a structured-output
    prompt."""
    def extract(self, app_name: str, search_results: list) -> dict:
        raise NotImplementedError(
            "No Extractor configured. Set ANTHROPIC_API_KEY and wire a real "
            "extraction call (see README)."
        )


class ResearchAgent:
    def __init__(self, search_provider: SearchProvider, extractor: Extractor, log_path: str):
        self.search = search_provider
        self.extract = extractor
        self.log_path = log_path
        self.log_entries = []

    def research_app(self, seed: dict) -> dict:
        """seed: {id, app, category, hint} -> candidate record dict (unverified)."""
        query = f"{seed['app']} API documentation authentication"
        t0 = datetime.datetime.utcnow().isoformat()

        results = self.search.search(query, max_results=5)
        extracted = self.extract.extract(seed["app"], results)

        confidence = self._assign_confidence(extracted, results)

        record = {
            "id": seed["id"],
            "app": seed["app"],
            "category": seed["category"],
            "description": extracted.get("description", ""),
            "auth_method": extracted.get("auth_method", ""),
            "access_model": extracted.get("access_model", "unknown"),
            "access_detail": extracted.get("access_detail", ""),
            "api_type": extracted.get("api_type", "unknown"),
            "api_breadth": extracted.get("api_breadth", "not_applicable"),
            "api_notes": extracted.get("api_notes", ""),
            "mcp_status": extracted.get("mcp_status", "unknown"),
            "mcp_source": extracted.get("mcp_source", ""),
            "mcp_notes": extracted.get("mcp_notes", ""),
            "buildable_today": extracted.get("buildable_today", False),
            "blocker_category": extracted.get("blocker_category", "other"),
            "blocker_detail": extracted.get("blocker_detail", ""),
            "evidence": extracted.get("evidence", []),
            "agent_confidence": confidence,
            "verification_status": VerificationStatus.UNVERIFIED.value,
            "verified_at": None,
        }

        self.log_entries.append({
            "app": seed["app"],
            "query": query,
            "started_at": t0,
            "finished_at": datetime.datetime.utcnow().isoformat(),
            "num_results": len(results),
            "sources": [r.get("url") for r in results],
            "assigned_confidence": confidence,
        })
        return record

    def _assign_confidence(self, extracted: dict, results: list) -> str:
        """Deterministic rule, not model-vibes: confidence depends on source
        agreement and whether a primary (vendor) domain was found, not on how
        fluent the extraction sounds."""
        if not results:
            return Confidence.LOW.value
        vendor_domains = extracted.get("_vendor_domain_hits", 0)
        conflicting = extracted.get("_conflicting_sources", False)
        if conflicting:
            return Confidence.LOW.value
        if vendor_domains >= 1 and len(results) >= 2:
            return Confidence.HIGH.value
        if vendor_domains >= 1:
            return Confidence.MEDIUM.value
        return Confidence.LOW.value

    def run(self, seed_path: str, out_path: str):
        seeds = json.load(open(seed_path))
        candidates = []
        for seed in seeds:
            print(f"researching {seed['app']}...", file=sys.stderr)
            candidates.append(self.research_app(seed))
        json.dump(candidates, open(out_path, "w"), indent=2)
        json.dump(self.log_entries, open(self.log_path, "w"), indent=2)
        print(f"wrote {len(candidates)} candidates to {out_path}", file=sys.stderr)
        print(f"wrote research log to {self.log_path}", file=sys.stderr)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="data/apps_seed.json")
    p.add_argument("--output", default="data/candidates.json")
    p.add_argument("--log", default="logs/research_log.json")
    args = p.parse_args()

    # Real run requires real providers - this will raise NotImplementedError
    # by design if no backend is wired. See module docstring.
    agent = ResearchAgent(SearchProvider(), Extractor(), args.log)
    agent.run(args.input, args.output)
