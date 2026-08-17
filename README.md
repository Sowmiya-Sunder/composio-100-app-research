# Composio 100-App Research Agent

## Problem

Composio builds toolkits that let AI agents call other apps' APIs. Before building one, someone has to answer the same six questions for every candidate app: what auth does it use, can a developer actually get credentials themselves, how broad is the API, does an MCP server already exist, is it buildable today, and what's blocking it if not. This project answers those questions for 100 apps across 10 categories, and - more importantly - builds a small, inspectable pipeline for doing that research instead of doing it once by hand and throwing the process away.

## What the agent researches

For every app: category, one-line description, `auth_method`, `access_model` (a 7-value enum, not a self-serve/gated binary - see `src/schemas.py`), `api_type` and `api_breadth`, `mcp_status` (official / community / preview / none), `buildable_today`, `blocker_category`, evidence (source URL + source type), and `verification_status` (was this checked against a primary source this session, or is it carried over from general knowledge, unverified).

## Architecture

```
data/raw/apps_legacy.csv                 (first-pass research: 100 apps, free-text fields)
        │
        ▼
src/migrate_legacy.py                rule-based mapping into the enum schema
        │                            (not a guess dressed up as data - every mapping
        │                             rule is a visible if/elif in the source)
        ▼
data/candidates.json                 100 records, verification_status="unverified"
        │
        ▼
src/apply_corrections.py             every correction found by re-checking flagged apps
        │                            against live docs this session - confirmations AND
        │                            reversals, each with a before/after/reason
        ▼
data/candidates.json (overwritten)
        │
        ▼
src/verify.py                        escalation rule + stratified sampling
        │                              - already primary_docs_verified records: kept as-is
        │                              - remaining records: confidence high/medium/low
        │                                decides accept / requeue / escalate
        │                              - 20-app stratified sample (2/category, seed=42)
        │                                selected BEFORE any of them are checked
        ▼
data/apps.json                       final dataset (canonical)
data/verification_sample.json        the 20-app sample + real per-field results
logs/corrections_log.json            every substantive correction, with reasons
logs/verification_log.json           escalation trace for all 100 records
        │
        ▼
src/analysis.py                      apps.json -> stats.json
                                      every headline number is computed here.
                                      nothing downstream hand-types a percentage.
```

## Setup

```bash
cd project
pip install -r requirements.txt   # stdlib only, currently - no deps yet
```

## Run

```bash
cd project
python3 src/migrate_legacy.py       # data/raw/apps_legacy.csv -> data/candidates.json
python3 src/apply_corrections.py    # applies logged corrections -> data/candidates.json
python3 src/verify.py               # -> data/apps.json, data/verification_sample.json
python3 src/analysis.py             # -> data/stats.json
```

Running all four in sequence regenerates the entire dataset and stats from scratch, deterministically (the sample selection uses a fixed seed). This was actually run, repeatedly, while building this - including twice to catch two real bugs (see Known limitations).

### Running the live research agent

`src/research_agent.py` and its `SearchProvider`/`Extractor` interfaces are real, but **not wired to a live backend in this environment.** This sandbox's outbound network is allowlisted to package registries only (npm, PyPI, GitHub) - it cannot reach the ~90 documentation domains this project researches, and there's no LLM API key available to run the extraction step. Running `python3 src/research_agent.py` today raises `NotImplementedError` by design, rather than silently faking results.

**ACTION REQUIRED to run it live:** wire a real `SearchProvider` (e.g. Tavily, SerpAPI, Bing, or Composio's own search toolkit) and a real `Extractor` (an LLM call, e.g. `ANTHROPIC_API_KEY` set and a structured-output prompt against `schemas.AppRecord`), then run in an environment with general internet access.

### How this dataset was actually produced (honest account)

Given the constraint above, the actual research in this phase was performed by an LLM (Claude, this session) directly executing web searches and reading documentation - functionally the same steps `research_agent.py` encodes, just run by a human-in-the-loop-as-the-agent rather than by unattended code. 39 of the 100 records carry `verification_status="primary_docs_verified"` with real citations fetched this session (`fetched_this_session: true` in their evidence). The remaining 61 are populated from general knowledge of well-documented, stable platforms (Stripe, GitHub, Jira, etc.) and were **not individually re-checked this pass** - they're marked `unverified`, not `primary_docs_verified`, on purpose. That distinction is the whole point of the schema.

## Verification methodology

Two separate verification efforts, kept distinct on purpose:

1. **Targeted re-verification of flagged apps.** 22 apps identified as high-risk (gated/enterprise apps, name-collision-prone apps, or apps with thin first-pass evidence) were individually re-checked against live docs. Result: 9 substantive corrections (see `logs/corrections_log.json`), including one real pipeline bug (see below) and one genuine name collision (Consensus, the research-paper app, vs. an unrelated sales-demo company that happens to share the name).

2. **Stratified accuracy sample.** 20 apps were selected - 2 per category, seed=42, `src/verify.py:stratified_sample()` - **before** any of them were checked, so the sample can't be quietly swapped for an easier one after the fact. All 20 were field-verified against primary/official sources across 7 fields each (140 checks total).

   **Result: 131/140 fields correct (93.6%).** Per-field breakdown:
   - category: 20/20, auth_method: 20/20, api_type: 20/20, buildable_today: 20/20
   - access_model: 17/20, mcp_status: 17/20, blocker_category: 17/20

   The weakest fields were `access_model` and `mcp_status` - exactly the two fields this project's schema redesign (P0.1) was meant to make more precise, which tracks: a more granular schema surfaces more places to be wrong, and did.

**Definition of "correct":** a field is counted correct if the value in the final dataset is supported by a primary or official source found and cited during this session's verification pass. Not "sounds plausible" - a citable source had to exist and had to agree.

## Human review

Escalation logic (`src/verify.py:apply_escalation`): confidence `high` → accepted as-is (not automatically re-verified); `medium` → queued for re-verification; `low` or conflicting sources → `human_review_required`. In practice, confidence was assigned by `migrate_legacy.py` based on how cleanly the original free-text field mapped onto the new enum - a fallback branch meant lower confidence, which is a real (if crude) signal, not a vibe.

Cases automation couldn't resolve alone, resolved by a human pass this session:
- **Name collisions**: "Consensus" (research search engine) vs. an unrelated sales-demo company of the same name - most generic search results were for the wrong company.
- **Migration string-matching bugs**: `map_mcp()` originally matched the substring `"official"` inside `"No known official"` before checking for negation, silently mislabeling ~15 apps as having official MCP servers. Caught by a sanity check (45 "official" MCP apps looked implausibly high), not by the pipeline itself - the pipeline had no self-check for this class of error.
- **Product renames mid-research**: NotebookLM → Gemini Notebook, happened during 2026; found via search, not anticipated.
- **Self-hosted vs. hosted variants**: Magento/Adobe Commerce (free OSS vs. paid cloud) and Twenty (self-host vs. managed cloud) needed a judgment call on which `access_model` applies to "the product," since the honest answer is "it depends which version."

## Deploying

This repo was developed and committed locally (`git log` has one commit, `main` branch) but has not been pushed to GitHub or deployed - that requires credentials this environment doesn't have. To finish it:

```bash
# 1. Create an empty repo on GitHub named e.g. composio-100-app-research (no README/license - this repo already has one)

# 2. From this project's root:
git remote add origin https://github.com/YOUR-USERNAME/composio-100-app-research.git
git push -u origin main

# 3. Enable GitHub Pages: repo Settings -> Pages -> Source: "main" branch, /site folder
#    (or /root and move site/index.html to the repo root if Pages won't serve a subfolder for you)
# GitHub gives you a URL like https://YOUR-USERNAME.github.io/composio-100-app-research/site/

# Alternative: deploy just the static site/ folder to Vercel or Netlify instead of GitHub Pages.
```

Once deployed, update the "ACTION REQUIRED" callout in `site/index.html` (search for that text) to link the live URL instead, and regenerate the file isn't necessary for that one line - it's fine to hand-edit `site/index.html` directly, since `generate_report.py` only touches the JSON data blocks, not that callout's prose.

## Known limitations

- 61 of 100 records are `unverified` (knowledge-based, not individually re-checked this session). Risk is lower for these because they're mostly slow-changing, extremely well-documented platforms, but that's a mitigation, not a guarantee.
- The stratified sample (20 apps) is a real random sample, but 20 apps is a small sample - a 93.6% field accuracy estimate on 140 checks has real uncertainty around it, not a precise number.
- MCP ecosystem changes fast; "no known MCP" is a snapshot, not a permanent fact, and community MCP servers are hard to enumerate exhaustively (there's no registry of all of them).
- `research_agent.py` is real, runnable code, but requires API keys and network access this project's environment doesn't have - it was not executed autonomously end-to-end in this phase.
- Enterprise/gated-app documentation is sometimes login-walled or contract-only (PitchBook, DealCloud) - "no public docs found" was treated as a finding, not chased further by trying to get a sales call.
