"""
analysis.py

apps.json -> stats.json

Every number that ends up in the case study is computed here from the final
dataset. Nothing downstream should hand-type a percentage - if the dataset
changes, re-running this script is what updates the headline.
"""

import json
import sys
from collections import Counter, defaultdict


def run(apps_path: str, out_path: str):
    apps = json.load(open(apps_path))
    n = len(apps)

    access_counts = Counter(a["access_model"] for a in apps)
    mcp_counts = Counter(a["mcp_status"] for a in apps)
    blocker_counts = Counter(a["blocker_category"] for a in apps)
    verification_counts = Counter(a["verification_status"] for a in apps)
    auth_counts = Counter(a["auth_method"] for a in apps)
    api_type_counts = Counter(a["api_type"] for a in apps)
    buildable_count = sum(1 for a in apps if a["buildable_today"])

    # gating rate by category (fully_self_serve counts as not-gated; everything
    # else that isn't a hard no-hosted-api case counts as some form of gate)
    NOT_GATED = {"fully_self_serve"}
    NO_API = {"no_hosted_api"}
    by_cat = defaultdict(lambda: {"total": 0, "gated": 0, "no_api": 0})
    for a in apps:
        c = by_cat[a["category"]]
        c["total"] += 1
        if a["access_model"] in NO_API:
            c["no_api"] += 1
        elif a["access_model"] not in NOT_GATED:
            c["gated"] += 1
    category_gating = {
        cat: {
            "total": v["total"],
            "gated": v["gated"],
            "gated_pct": round(100 * v["gated"] / v["total"]) if v["total"] else 0,
        }
        for cat, v in sorted(by_cat.items())
    }

    # OAuth2-hybrid detection from the free-text auth_method field
    oauth_and_key = sum(1 for a in apps if "oauth2" in a["auth_method"].lower()
                         and ("key" in a["auth_method"].lower() or "token" in a["auth_method"].lower()))
    oauth_only = sum(1 for a in apps if "oauth2" in a["auth_method"].lower()
                      and "key" not in a["auth_method"].lower() and "token" not in a["auth_method"].lower())
    key_only = sum(1 for a in apps if "oauth2" not in a["auth_method"].lower()
                    and ("key" in a["auth_method"].lower() or "token" in a["auth_method"].lower()))

    stats = {
        "total_apps": n,
        "buildable_today": buildable_count,
        "buildable_today_pct": round(100 * buildable_count / n),

        "access_model": dict(access_counts),
        "mcp_status": dict(mcp_counts),
        "blocker_category": dict(blocker_counts),
        "verification_status": dict(verification_counts),
        "api_type": dict(api_type_counts),

        "auth_pattern": {
            "oauth2_plus_key_or_token": oauth_and_key,
            "oauth2_only": oauth_only,
            "key_or_token_only": key_only,
        },

        "category_gating": category_gating,

        "mcp_official_or_community": mcp_counts.get("official", 0) + mcp_counts.get("community", 0) + mcp_counts.get("third_party", 0),
        "mcp_official": mcp_counts.get("official", 0),
        "mcp_community": mcp_counts.get("community", 0),
        "mcp_preview": mcp_counts.get("preview", 0),
        "mcp_none_or_unknown": mcp_counts.get("none_known", 0) + mcp_counts.get("unknown", 0),

        "verified_count": sum(v for k, v in verification_counts.items() if k != "unverified"),
        "unverified_count": verification_counts.get("unverified", 0),
    }

    json.dump(stats, open(out_path, "w"), indent=2)
    print(f"wrote stats to {out_path}", file=sys.stderr)
    return stats


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--apps", default="data/apps.json")
    p.add_argument("--out", default="data/stats.json")
    args = p.parse_args()
    stats = run(args.apps, args.out)
    print(json.dumps(stats, indent=2))
