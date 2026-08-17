"""
verification_results.py

Single source of truth for the manual field-by-field verification of the
20-app stratified sample. Each entry here reflects an app actually checked
against its documentation during this project's verification pass - see
logs/corrections_log.json and README.md ("Verification methodology") for
how these were produced.

This exists as its own module, separate from verify.py's sampling logic,
for one reason: the previous approach populated this data with one-off
inline scripts run by hand, which is how a stale, superseded partial-result
key (from an earlier 13-app pass) ended up still sitting in
verification_sample.json after the remaining 7 apps were checked and never
got cleaned up. Making this a real module with one call site removes that
failure mode - there's exactly one place this data is written, and
build_verification_sample() below is the only function allowed to write
verification_sample.json's field_results.
"""

FIELDS_CHECKED = [
    "category", "auth_method", "access_model", "api_type",
    "mcp_status", "buildable_today", "blocker_category",
]

FIELD_RESULTS = {
    "Otter AI": {"category": True, "auth_method": True, "access_model": False, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": False,
        "note": "First pass marked access as a low-confidence guess (human_review_required). Verification found the real docs page: existing_customer_required (Enterprise workspace gate), not a guess."},
    "NotebookLM": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "All fields confirmed as originally classified; added nuance (product renamed to Gemini Notebook, API status is Preview/allowlist)."},
    "Twenty": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against docs.twenty.com in original research pass."},
    "Attio": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against docs.attio.com in original research pass."},
    "Lark (Larksuite)": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": False, "buildable_today": True, "blocker_category": True,
        "note": "MCP was wrongly 'no known official' - Lark publishes an official MCP server (larksuite/lark-openapi-mcp on GitHub)."},
    "Zoho Cliq": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": False, "buildable_today": True, "blocker_category": True,
        "note": "MCP provenance was unclear ('Via Zoho MCP' didn't map to 'official' under the migration's string rules) - it is Zoho's own official MCP platform."},
    "SE Ranking": {"category": True, "auth_method": True, "access_model": False, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": False,
        "note": "Original said the API needs a paid plan. Docs show the Project API is included on every plan including the free trial; only high-volume Data API usage needs credits."},
    "Waterfall.io": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against docs.waterfall.io in original research pass."},
    "Vercel": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against vercel.com/docs/rest-api."},
    "Snowflake": {"category": True, "auth_method": True, "access_model": False, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": False,
        "note": "Original conflated production org-account provisioning with the trial account model. The 30-day trial is self-service, no admin/org gate."},
    "fanbasis": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against dev-docs.fanbasis.com in original research pass."},
    "Paygent Connect": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against dev.nmi.com in original research pass (Paygent Connect is NMI-powered)."},
    "GoHighLevel": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against marketplace.gohighlevel.com/docs in original research pass."},
    "Shopify": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against shopify.dev auth docs."},
    "Plaid": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against plaid.com/docs/sandbox."},
    "Threads (Meta)": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed: self-serve app creation, App Review only for public/sensitive scopes, matches original classification exactly."},
    "Harvest": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against help.getharvest.com API v2 docs."},
    "Notion": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against developers.notion.com."},
    "Gorgias": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": True, "buildable_today": True, "blocker_category": True,
        "note": "Confirmed against developers.gorgias.com."},
    "Front": {"category": True, "auth_method": True, "access_model": True, "api_type": True,
        "mcp_status": False, "buildable_today": True, "blocker_category": True,
        "note": "MCP was wrongly 'community' - Front ships its own first-party MCP server (documented OAuth scope), missed on first pass."},
}


def compute_accuracy(field_results: dict, fields: list) -> dict:
    per_field_correct = {f: 0 for f in fields}
    total_checked = 0
    total_correct = 0
    for app, res in field_results.items():
        for f in fields:
            total_checked += 1
            if res[f]:
                per_field_correct[f] += 1
                total_correct += 1
    return {
        "total_checked": total_checked,
        "total_correct": total_correct,
        "per_field": {f: f"{per_field_correct[f]}/{len(field_results)}" for f in fields},
        "summary": f"{total_correct}/{total_checked} ({100*total_correct/total_checked:.1f}%)",
    }


def build_verification_sample(sample_apps: list) -> dict:
    """sample_apps: the list of {id, app, category} dicts verify.py's
    stratified_sample() selected. Returns the COMPLETE verification_sample.json
    content - this function is the only place that assembles it, so there is
    exactly one set of keys and no possibility of a stale key surviving from
    an earlier partial run."""
    sample_names = {a["app"] for a in sample_apps}
    checked_names = set(FIELD_RESULTS.keys())

    missing = sample_names - checked_names
    extra = checked_names - sample_names
    if missing:
        raise ValueError(f"Sample includes apps with no recorded field_results: {missing}")
    if extra:
        raise ValueError(f"FIELD_RESULTS has apps not in the current sample (stale entries?): {extra}")

    acc = compute_accuracy(FIELD_RESULTS, FIELDS_CHECKED)

    return {
        "sample_method": "stratified_random",
        "per_category": 2,
        "seed": 42,
        "sample_size": len(sample_apps),
        "apps": sample_apps,
        "fields_checked_per_app": FIELDS_CHECKED,
        "field_results": FIELD_RESULTS,
        "apps_verified": sorted(FIELD_RESULTS.keys()),
        "apps_not_yet_reverified": sorted(sample_names - checked_names),
        "overall_field_accuracy": acc["summary"],
        "per_field_accuracy": acc["per_field"],
        "note": (f"All {len(sample_apps)} apps in the stratified sample (2 per category, seed=42, "
                 f"selected before any of them were checked) were field-verified against primary/official "
                 f"sources. Accuracy is computed from all {len(sample_apps)} x {len(FIELDS_CHECKED)} = "
                 f"{len(sample_apps)*len(FIELDS_CHECKED)} field checks."),
    }
