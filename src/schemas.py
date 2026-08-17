"""
Canonical schema for the Composio 100-app research dataset.

This module is the single source of truth for what values are legal in the
dataset. research_agent.py, verify.py, and analysis.py all import from here
instead of re-typing string literals, so a typo or an inconsistent label
fails validation instead of silently corrupting a stat.
"""

from dataclasses import dataclass, field, asdict
from typing import Optional
from enum import Enum


class AccessModel(str, Enum):
    """How a developer actually gets a working credential today."""
    FULLY_SELF_SERVE = "fully_self_serve"                      # signup -> key/OAuth app, no approval
    SELF_SERVE_WITH_APPROVAL = "self_serve_with_approval"       # signup is open, but production/full scopes need review (Google Ads dev token, Meta app review)
    PAID_PLAN_REQUIRED = "paid_plan_required"                   # API gated to a specific paid tier, but anyone can buy that tier
    EXISTING_CUSTOMER_REQUIRED = "existing_customer_required"   # must already be a paying customer of the base product (Brex, Ramp, Gladly)
    ENTERPRISE_PARTNER_GATED = "enterprise_partner_gated"       # sales contract / partner program, no self-serve path at all (PitchBook, LinkedIn Ads)
    ADMIN_PROVISIONING_REQUIRED = "admin_provisioning_required" # technically self-serve but an org admin must enable API access first (DealCloud)
    NO_HOSTED_API = "no_hosted_api"                             # local tool / CLI, nothing to authenticate against (Sherlock, Mermaid CLI)
    UNKNOWN = "unknown"


class MCPStatus(str, Enum):
    OFFICIAL = "official"           # published by the app vendor itself
    COMMUNITY = "community"         # third-party / community-maintained, unaffiliated with vendor
    PREVIEW = "preview"             # vendor has announced but not shipped (DealCloud, as of this research)
    THIRD_PARTY = "third_party"     # wraps the app via a platform (e.g. an integration platform's generic MCP), not app-specific
    NONE_KNOWN = "none_known"
    UNKNOWN = "unknown"


class BlockerCategory(str, Enum):
    EXISTING_CUSTOMER = "existing_customer"
    PAID_PLAN = "paid_plan"
    PARTNER_APPROVAL = "partner_approval"
    ADMIN_PROVISIONING = "admin_provisioning"
    APP_REVIEW = "app_review"           # OAuth app review / verification (Meta, WhatsApp Business)
    NO_PUBLIC_API = "no_public_api"     # API exists but isn't publicly documented/accessible
    NO_HOSTED_API = "no_hosted_api"     # not a hosted service at all
    DOCS_UNAVAILABLE = "docs_unavailable"
    NONE = "none"                       # no blocker, fully buildable
    OTHER = "other"


class VerificationStatus(str, Enum):
    PRIMARY_DOCS_VERIFIED = "primary_docs_verified"   # fetched official API/developer docs this session, claim matches
    HELP_CENTER_VERIFIED = "help_center_verified"      # fetched official help/support docs, claim matches
    SECONDARY_VERIFIED = "secondary_verified"          # verified via reputable third-party (integration platform, API directory), not vendor-first-party
    SPOT_CHECKED = "spot_checked"                      # part of the 20-app stratified sample, checked field-by-field
    CONFLICTING_EVIDENCE = "conflicting_evidence"       # sources disagree, needs human resolution
    UNVERIFIED = "unverified"                          # populated from training knowledge, not checked this session
    HUMAN_REVIEW_REQUIRED = "human_review_required"     # agent could not resolve confidently


class SourceType(str, Enum):
    OFFICIAL_API_DOCS = "official_api_docs"
    OFFICIAL_HELP_CENTER = "official_help_center"
    OFFICIAL_BLOG_ANNOUNCEMENT = "official_blog_announcement"
    OFFICIAL_GITHUB = "official_github"
    INTEGRATION_PLATFORM = "integration_platform"    # Apideck, Unified.to, Nango, Pipedream, etc.
    COMMUNITY_IMPLEMENTATION = "community_implementation"
    OTHER_SECONDARY = "other_secondary"
    NONE = "none"


class APIType(str, Enum):
    REST = "rest"
    GRAPHQL = "graphql"
    REST_AND_GRAPHQL = "rest_and_graphql"
    SOAP_AND_REST = "soap_and_rest"
    GRPC = "grpc"
    WEBSOCKET = "websocket"
    SQL_API = "sql_api"
    CLI_ONLY = "cli_only"           # no hosted API, local tool
    NONE_PUBLIC = "none_public"
    UNKNOWN = "unknown"


class APIBreadth(str, Enum):
    """Rough size of the documented surface, independent of API_TYPE."""
    NARROW = "narrow"          # a handful of endpoints, single-purpose
    MODERATE = "moderate"
    BROAD = "broad"
    VERY_BROAD = "very_broad"  # dozens+ of resource groups
    NOT_APPLICABLE = "not_applicable"


class Confidence(str, Enum):
    """Agent's self-reported confidence in the extracted classification, pre-verification."""
    HIGH = "high"       # >= 0.85 - single authoritative source, unambiguous
    MEDIUM = "medium"   # 0.60-0.84 - plausible but only from a secondary source, or some ambiguity
    LOW = "low"         # < 0.60 or conflicting sources - should route to human review


@dataclass
class Evidence:
    source_url: str
    source_type: str            # SourceType value
    fetched_this_session: bool  # True only if a search/fetch tool actually retrieved this URL in the current run
    note: str = ""


@dataclass
class AppRecord:
    id: int
    app: str
    category: str
    description: str

    auth_method: str                # free text, e.g. "OAuth2 + API key" - kept for readability
    access_model: str                # AccessModel enum value
    access_detail: str               # free text nuance, e.g. "dev token needed for production spend"

    api_type: str                    # APIType enum value
    api_breadth: str                 # APIBreadth enum value
    api_notes: str = ""

    mcp_status: str = MCPStatus.UNKNOWN.value
    mcp_source: str = ""             # name/URL of the MCP implementation if known
    mcp_notes: str = ""

    buildable_today: bool = False
    blocker_category: str = BlockerCategory.NONE.value
    blocker_detail: str = ""

    evidence: list = field(default_factory=list)   # list[Evidence]
    agent_confidence: str = Confidence.MEDIUM.value
    verification_status: str = VerificationStatus.UNVERIFIED.value
    verified_at: Optional[str] = None               # ISO date, set only when actually re-checked this project phase

    def to_dict(self):
        d = asdict(self)
        return d


REQUIRED_FIELDS = [
    "id", "app", "category", "description", "auth_method", "access_model",
    "api_type", "api_breadth", "mcp_status", "buildable_today",
    "blocker_category", "verification_status",
]

ENUM_FIELDS = {
    "access_model": [e.value for e in AccessModel],
    "mcp_status": [e.value for e in MCPStatus],
    "blocker_category": [e.value for e in BlockerCategory],
    "verification_status": [e.value for e in VerificationStatus],
    "api_type": [e.value for e in APIType],
    "api_breadth": [e.value for e in APIBreadth],
    "agent_confidence": [e.value for e in Confidence],
}


def validate_record(rec: dict) -> list:
    """Returns a list of validation error strings. Empty list = valid."""
    errors = []
    for f in REQUIRED_FIELDS:
        if f not in rec or rec[f] in (None, ""):
            errors.append(f"{rec.get('app','<unknown>')}: missing required field '{f}'")
    for f, allowed in ENUM_FIELDS.items():
        if f in rec and rec[f] not in allowed:
            errors.append(f"{rec.get('app','<unknown>')}: field '{f}' has illegal value '{rec[f]}' (allowed: {allowed})")
    return errors
