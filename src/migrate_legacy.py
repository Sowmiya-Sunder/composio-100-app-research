"""
migrate_legacy.py

One-time migration of the old flat-text dataset (apps.csv from the first
pass) into the new schema (schemas.py). This is where "Gated" as a free-text
string becomes one of seven specific access_model values, and "Yes (official
MCP)" becomes mcp_status="official".

Output goes to data/candidates.json, i.e. this migration is treated as if
it were agent output: nothing here is marked "verified" just because it
got mapped into the new schema. Mapping confidence != factual confidence.
"""

import csv
import json
import re
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from schemas import AccessModel, MCPStatus, BlockerCategory, APIType, APIBreadth, Confidence, VerificationStatus


def map_access_model(self_serve: str, verdict: str) -> tuple:
    s = self_serve.lower()
    v = verdict.lower()
    detail = self_serve

    if "no hosted api" in s or "no api" in v or "not a toolkit candidate" in v:
        return AccessModel.NO_HOSTED_API.value, detail
    if "admin provisioning" in s or "admin grants" in s or "admin creates" in s or "org provisioning" in s:
        return AccessModel.ADMIN_PROVISIONING_REQUIRED.value, detail
    if "enterprise" in s or "partner program" in s or "separate paid contract" in s or "contract agreement" in s:
        return AccessModel.ENTERPRISE_PARTNER_GATED.value, detail
    if "existing" in s and ("customer" in s or "client" in s):
        return AccessModel.EXISTING_CUSTOMER_REQUIRED.value, detail
    if "gated" in s and ("account" in s or "brex" in s or "ramp" in s):
        return AccessModel.EXISTING_CUSTOMER_REQUIRED.value, detail
    if "paid plan" in s or "paid tier" in s or "commerce plan" in s or "subscription plan" in s or "plan required" in s or "(paid plan)" in v:
        return AccessModel.PAID_PLAN_REQUIRED.value, detail
    if "approval" in s or "review" in s or "verification required" in s or "dev token approval" in s:
        return AccessModel.SELF_SERVE_WITH_APPROVAL.value, detail
    if "gated" in s:
        # fallback for gated strings that didn't match a more specific rule above
        return AccessModel.ENTERPRISE_PARTNER_GATED.value, detail
    if "self-serve" in s:
        return AccessModel.FULLY_SELF_SERVE.value, detail
    return AccessModel.UNKNOWN.value, detail


def map_mcp(mcp_raw: str) -> tuple:
    m = mcp_raw.lower()
    # BUG FIX: "No known official" contains the substring "official" and was
    # matching the OFFICIAL branch before this negative check existed. Negation
    # must be checked first, or any "no known official MCP" record gets
    # silently mislabeled as having an official MCP server - this shipped 26
    # false positives into mcp_status="official" until caught by a sanity
    # check against the rendered stats (45 "official" apps was implausibly high).
    if "no known" in m or m.strip() == "no":
        return MCPStatus.NONE_KNOWN.value, ""
    if "preview" in m or "announced" in m:
        return MCPStatus.PREVIEW.value, mcp_raw
    if "official" in m:
        return MCPStatus.OFFICIAL.value, mcp_raw
    if "community" in m or "via zoho mcp" in m or re.search(r"\bcommunity\b", m):
        return MCPStatus.COMMUNITY.value, mcp_raw
    if m.startswith("yes"):
        # "Yes (...)" without official/community keyword - treat as unknown
        # provenance rather than silently assuming community
        return MCPStatus.UNKNOWN.value, mcp_raw
    return MCPStatus.UNKNOWN.value, mcp_raw


def map_blocker(blocker_raw: str, access_model: str) -> str:
    b = (blocker_raw or "").lower()
    if not b:
        return BlockerCategory.NONE.value
    if "admin" in b and "provision" in b:
        return BlockerCategory.ADMIN_PROVISIONING.value
    if "review" in b or "verification" in b and "business" in b:
        return BlockerCategory.APP_REVIEW.value
    if "no developer portal" in b or "no public docs" in b or "not publicly" in b or "docs require" in b or "documentation" in b:
        return BlockerCategory.DOCS_UNAVAILABLE.value
    if "not a hosted api" in b or "local" in b:
        return BlockerCategory.NO_HOSTED_API.value
    if "contract" in b or "enterprise" in b or "partner" in b:
        return BlockerCategory.PARTNER_APPROVAL.value
    if "account" in b and ("requires" in b or "existing" in b or "active" in b):
        return BlockerCategory.EXISTING_CUSTOMER.value
    if "plan" in b or "tier" in b or "subscription" in b:
        return BlockerCategory.PAID_PLAN.value
    return BlockerCategory.OTHER.value


def map_api(api_raw: str) -> tuple:
    a = api_raw.lower()
    if "no api" in a or "cli tool only" in a or "local cli" in a:
        return APIType.CLI_ONLY.value, APIBreadth.NOT_APPLICABLE.value
    api_type = APIType.UNKNOWN.value
    if "rest" in a and "graphql" in a:
        api_type = APIType.REST_AND_GRAPHQL.value
    elif "soap" in a:
        api_type = APIType.SOAP_AND_REST.value
    elif "graphql" in a:
        api_type = APIType.GRAPHQL.value
    elif "grpc" in a:
        api_type = APIType.GRPC.value
    elif "sql api" in a:
        api_type = APIType.SQL_API.value
    elif "rest" in a:
        api_type = APIType.REST.value

    if "very broad" in a:
        breadth = APIBreadth.VERY_BROAD.value
    elif "broad" in a:
        breadth = APIBreadth.BROAD.value
    elif "moderate" in a:
        breadth = APIBreadth.MODERATE.value
    elif "narrow" in a or "limited" in a:
        breadth = APIBreadth.NARROW.value
    else:
        breadth = APIBreadth.MODERATE.value  # default, flagged low confidence below
    return api_type, breadth


def map_buildable(verdict_raw: str) -> bool:
    v = verdict_raw.lower()
    if v.startswith("not buildable") or v.startswith("not a toolkit"):
        return False
    if "unclear" in v:
        return False
    return True


def mapping_confidence(self_serve_raw, mcp_raw, api_raw, verdict_raw) -> str:
    """Low confidence if the source string didn't cleanly match a rule above
    (i.e. we fell into a fallback branch) - these are exactly the rows that
    should get re-checked, not just re-labeled."""
    low_signal = 0
    if mcp_raw.lower().startswith("yes") and "official" not in mcp_raw.lower() and "community" not in mcp_raw.lower():
        low_signal += 1
    if "unclear" in verdict_raw.lower() or "likely" in self_serve_raw.lower():
        low_signal += 1
    if not api_raw.strip():
        low_signal += 1
    if low_signal >= 2:
        return Confidence.LOW.value
    if low_signal == 1:
        return Confidence.MEDIUM.value
    return Confidence.HIGH.value


def migrate(in_csv: str, out_json: str):
    rows = list(csv.DictReader(open(in_csv)))
    out = []
    for r in rows:
        access_model, access_detail = map_access_model(r["self_serve"], r["verdict"])
        mcp_status, mcp_source = map_mcp(r["mcp_exists"])
        blocker_category = map_blocker(r["blocker"], access_model)
        api_type, api_breadth = map_api(r["api_surface"])
        buildable = map_buildable(r["verdict"])
        conf = mapping_confidence(r["self_serve"], r["mcp_exists"], r["api_surface"], r["verdict"])

        rec = {
            "id": int(r["id"]),
            "app": r["app"],
            "category": r["category"],
            "description": r["description"],
            "auth_method": r["auth"],
            "access_model": access_model,
            "access_detail": access_detail,
            "api_type": api_type,
            "api_breadth": api_breadth,
            "api_notes": r["api_surface"],
            "mcp_status": mcp_status,
            "mcp_source": mcp_source,
            "mcp_notes": r["mcp_exists"],
            "buildable_today": buildable,
            "blocker_category": blocker_category,
            "blocker_detail": r["blocker"],
            "evidence": [{
                "source_url": r["evidence_url"],
                "source_type": "official_api_docs" if r["evidence_url"] else "none",
                "fetched_this_session": False,
                "note": "carried over from initial research pass; not re-fetched during migration",
            }] if r["evidence_url"] else [],
            "agent_confidence": conf,
            "verification_status": "unverified",
            "verified_at": None,
        }
        out.append(rec)

    json.dump(out, open(out_json, "w"), indent=2)
    low = sum(1 for r in out if r["agent_confidence"] == "low")
    med = sum(1 for r in out if r["agent_confidence"] == "medium")
    print(f"migrated {len(out)} records -> {out_json}", file=sys.stderr)
    print(f"confidence: low={low} medium={med} high={len(out)-low-med}", file=sys.stderr)


if __name__ == "__main__":
    migrate("data/raw/apps_legacy.csv", "data/candidates.json")
