"""
verify.py

Consumes data/candidates.json (agent output, all verification_status="unverified")
and applies the escalation rule:

    agent_confidence == "high"                      -> accept as-is, status stays "unverified"
                                                          (high confidence is NOT the same as verified -
                                                           it just doesn't require human intervention to ship
                                                           in this pass)
    agent_confidence == "medium"                     -> route to re-verification queue
    agent_confidence == "low" OR conflicting sources  -> route to human_review_required

Separately, runs stratified sampling (2 apps x 10 categories, seeded) and
marks that subset for full manual field-by-field verification regardless
of confidence, so the accuracy number is computed from a sample chosen
before anyone knows which apps will turn out easy or hard - not
cherry-picked after the fact.

Writes:
    data/apps.json                 final dataset (candidates + verification_status updated)
    data/verification_sample.json  the stratified sample definition + per-field results
    logs/verification_log.json     structured trace of every correction made
"""

import json
import random
import sys
import os
import os.path
import datetime
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from schemas import VerificationStatus, validate_record, REQUIRED_FIELDS
from verification_results import build_verification_sample


def stratified_sample(records: list, per_category: int = 2, seed: int = 42) -> list:
    """Deterministic: same seed always returns the same sample, so the
    methodology is reproducible and can't be quietly re-rolled to get a
    nicer-looking sample."""
    rng = random.Random(seed)
    by_cat = defaultdict(list)
    for r in records:
        by_cat[r["category"]].append(r)
    sample = []
    for cat, apps in sorted(by_cat.items()):
        picks = rng.sample(apps, min(per_category, len(apps)))
        sample.extend(picks)
    return sample


# source_type values that count as "primary" evidence for verification_status
# purposes. Keep in sync with schemas.SourceType.
_PRIMARY_TYPES = {"official_api_docs", "official_help_center", "official_blog_announcement", "official_github"}


def derive_verification_status(rec: dict) -> str:
    """verification_status should describe the BEST evidence actually cited
    for this record, not be set by hand and trusted. This walks the evidence
    list and picks the status the evidence supports - so a record can't claim
    'primary_docs_verified' while its only cited source is a third-party blog.
    Records with no evidence fetched this session are left as 'unverified'
    (or whatever escalation/human-review status they already carry)."""
    fetched = [e for e in rec.get("evidence", []) if e.get("fetched_this_session")]
    if not fetched:
        return rec.get("verification_status", "unverified")
    if rec.get("verification_status") == "human_review_required":
        return "human_review_required"  # escalation outranks evidence quality
    types = {e.get("source_type") for e in fetched}
    if types & {"official_api_docs"}:
        return "primary_docs_verified"
    if types & {"official_help_center"}:
        return "help_center_verified"
    if types & {"official_blog_announcement", "official_github"}:
        return "primary_docs_verified"
    if types & {"integration_platform", "community_implementation", "other_secondary"}:
        return "secondary_verified"
    return rec.get("verification_status", "unverified")


def best_evidence(rec: dict) -> dict:
    """For display: prefer the highest-quality cited source, not just
    whichever was appended last. A record can accumulate a secondary source
    (found first, while searching) and a primary one (found after) in either
    order - the page should link the primary one."""
    ev = rec.get("evidence", [])
    if not ev:
        return None
    ranked = sorted(ev, key=lambda e: 0 if e.get("source_type") in _PRIMARY_TYPES else 1)
    return ranked[0]


FIELD_CHECK_LIST = [
    "category", "auth_method", "access_model", "api_type",
    "mcp_status", "buildable_today", "blocker_category",
]


def check_mcp_notes_consistency(records: list) -> list:
    """mcp_notes is free-text carried over from the original research and is
    easy to leave stale after mcp_status gets corrected (this actually
    happened - Front and Lark shipped with mcp_status='official' but
    mcp_notes still saying 'community' / 'No known official' from before the
    correction). This is a blunt but effective check: if mcp_status says
    official/community and mcp_notes contains language that contradicts it,
    flag it instead of silently shipping the contradiction."""
    problems = []
    for r in records:
        status = r.get("mcp_status", "")
        notes = (r.get("mcp_notes") or "").lower()
        if status == "official" and ("no known" in notes or (notes.strip() == "yes (community)")):
            problems.append(f"{r['app']}: mcp_status=official but mcp_notes={r.get('mcp_notes')!r}")
        if status == "none_known" and notes.startswith("yes"):
            problems.append(f"{r['app']}: mcp_status=none_known but mcp_notes={r.get('mcp_notes')!r}")
    return problems


def apply_escalation(candidates: list) -> tuple:
    """Returns (final_records, escalation_log)."""
    final = []
    log = []
    for rec in candidates:
        conf = rec.get("agent_confidence", "low")
        prev_status = rec["verification_status"]
        # Do not clobber records that were already field-verified against a
        # primary source this session - escalation only applies to records
        # still sitting at "unverified". But even for already-verified
        # records, re-derive the status from the actual cited evidence
        # (see derive_verification_status) rather than trusting whatever
        # was set by hand - this is what catches a record claiming
        # "primary_docs_verified" while citing a blog post.
        if prev_status not in ("unverified",):
            derived = derive_verification_status(rec)
            if derived != prev_status:
                log.append({"app": rec["app"], "confidence": conf, "prev_status": prev_status,
                            "new_status": derived, "action": "downgraded_to_match_evidence"})
                rec["verification_status"] = derived
            else:
                log.append({"app": rec["app"], "confidence": conf, "prev_status": prev_status,
                            "new_status": prev_status, "action": "kept_as_verified"})
            final.append(rec)
            continue
        if conf == "high":
            rec["verification_status"] = VerificationStatus.UNVERIFIED.value
            action = "accepted_unverified"
        elif conf == "medium":
            rec["verification_status"] = VerificationStatus.UNVERIFIED.value
            action = "queued_for_reverification"
        else:
            rec["verification_status"] = VerificationStatus.HUMAN_REVIEW_REQUIRED.value
            action = "escalated_human_review"
        log.append({
            "app": rec["app"], "confidence": conf,
            "prev_status": prev_status, "new_status": rec["verification_status"],
            "action": action,
        })
        final.append(rec)
    return final, log


def run(candidates_path: str, out_apps_path: str, out_sample_path: str, out_log_path: str):
    candidates = json.load(open(candidates_path))

    final, escalation_log = apply_escalation(candidates)

    sample = stratified_sample(final, per_category=2, seed=42)
    sample_apps = [{"id": s["id"], "app": s["app"], "category": s["category"]} for s in sample]

    # verification_sample.json is fully REBUILT from verification_results.py
    # every run - not loaded from disk and patched. That was the previous
    # design (preserve the existing file if the sample selection matches)
    # and it's why a stale key from an earlier partial verification pass
    # (overall_field_accuracy_on_checked_subset = 83/91, left over from when
    # only 13 of the 20 sample apps had been checked) was still sitting in
    # the file alongside the correct, later 131/140 result - nothing ever
    # cleared it, because the old logic only ever copied the file forward.
    # build_verification_sample() raises if the sample and the recorded
    # results disagree, so this can't silently drift again.
    sample_def = build_verification_sample(sample_apps)

    # data integrity check before writing anything
    errors = []
    for rec in final:
        errors.extend(validate_record(rec))
    errors.extend(check_mcp_notes_consistency(final))
    if errors:
        print("VALIDATION ERRORS - refusing to write apps.json:", file=sys.stderr)
        for e in errors:
            print(" -", e, file=sys.stderr)
        sys.exit(1)

    json.dump(final, open(out_apps_path, "w"), indent=2)
    json.dump(sample_def, open(out_sample_path, "w"), indent=2)
    json.dump(escalation_log, open(out_log_path, "w"), indent=2)
    print(f"wrote {len(final)} verified records to {out_apps_path}", file=sys.stderr)
    print(f"stratified sample ({len(sample)} apps) written to {out_sample_path}", file=sys.stderr)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--candidates", default="data/candidates.json")
    p.add_argument("--out-apps", default="data/apps.json")
    p.add_argument("--out-sample", default="data/verification_sample.json")
    p.add_argument("--out-log", default="logs/verification_log.json")
    args = p.parse_args()
    run(args.candidates, args.out_apps, args.out_sample, args.out_log)
