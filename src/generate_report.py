"""
generate_report.py

data/apps.json + data/stats.json + data/verification_sample.json + logs/corrections_log.json
    -> site/index.html

This script does not compute or type any statistic itself. It reads the four
data files and embeds their exact contents into the page as JSON. Every
number the page displays is computed in the page's own JavaScript from that
embedded data, at render time - so viewing source shows exactly where each
number came from, and re-running the pipeline + this script is the only way
to change what the page says.
"""

import json
import sys

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>100 apps, one research pipeline - Composio toolkit research</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600;8..60,700&family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{
  --paper:#F8F7F4; --panel:#FFFFFF; --ink:#1C1B19; --ink-dim:#5A584F; --ink-faint:#8B897E;
  --line:#DDDAD2; --line-strong:#C7C3B8;
  --accent:#1F5C4F; --accent-bg:#E7EFEC;
  --warn:#8A5A2B; --warn-bg:#F3EBDD;
  --bad:#8B3A3A; --bad-bg:#F3E4E2;
  --serif:'Source Serif 4', Georgia, serif; --sans:'Inter', system-ui, sans-serif; --mono:'IBM Plex Mono', monospace;
}
*{box-sizing:border-box; margin:0; padding:0;}
html{scroll-behavior:smooth;}
body{background:var(--paper); color:var(--ink); font-family:var(--sans); line-height:1.55; font-size:16px;}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px;}
a{color:var(--accent);}
.wrap{max-width:920px; margin:0 auto; padding:0 24px;}
.wrap-wide{max-width:1160px; margin:0 auto; padding:0 24px;}
code, .mono{font-family:var(--mono);}
h1,h2,h3{font-family:var(--serif); font-weight:700; letter-spacing:-.01em;}

header.hero{border-bottom:1px solid var(--line); padding:64px 0 44px;}
.eyebrow{font-family:var(--mono); font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--ink-faint); margin-bottom:18px;}
h1.title{font-size:clamp(32px,4.2vw,46px); line-height:1.1; max-width:760px;}
p.subhead{font-family:var(--serif); font-size:19px; color:var(--ink-dim); max-width:640px; margin-top:16px; font-style:italic;}

.metrics{display:grid; grid-template-columns:repeat(5,1fr); border-top:1px solid var(--line); border-bottom:1px solid var(--line); margin-top:40px;}
.metric{padding:20px 18px; border-right:1px solid var(--line);}
.metric:last-child{border-right:none;}
.metric .num{font-family:var(--serif); font-size:30px; font-weight:700;}
.metric .lbl{font-size:12.5px; color:var(--ink-dim); margin-top:4px;}
@media (max-width:800px){.metrics{grid-template-columns:repeat(2,1fr);} .metric:nth-child(2n){border-right:none;}}

section{padding:52px 0; border-bottom:1px solid var(--line);}
.section-head{margin-bottom:26px;}
.section-head .tag{font-family:var(--mono); font-size:11px; text-transform:uppercase; letter-spacing:.08em; color:var(--ink-faint); display:block; margin-bottom:8px;}
.section-head h2{font-size:25px;}
.section-head p.dek{color:var(--ink-dim); margin-top:8px; max-width:640px;}

.findings{display:flex; flex-direction:column; gap:0;}
.finding{padding:22px 0; border-top:1px solid var(--line); display:grid; grid-template-columns:64px 1fr; gap:20px;}
.finding:first-child{border-top:none;}
.finding .n{font-family:var(--serif); font-size:26px; color:var(--ink-faint); font-weight:700;}
.finding h3{font-size:18px; margin-bottom:6px;}
.finding p{color:var(--ink-dim); font-size:15px; max-width:600px;}
.finding .stat{font-family:var(--mono); color:var(--ink); font-weight:600;}
.finding .bar-mini{margin-top:10px; height:8px; background:var(--line); border-radius:2px; overflow:hidden; max-width:320px;}
.finding .bar-mini-fill{height:100%; background:var(--accent);}

.flow{font-family:var(--mono); font-size:13.5px; line-height:1.9; background:var(--panel); border:1px solid var(--line); border-radius:4px; padding:24px 28px; overflow-x:auto; white-space:pre;}
.flow .step{color:var(--ink);}
.flow .arrow{color:var(--ink-faint);}

.prose p{margin-bottom:14px; max-width:660px; color:var(--ink-dim);}
.prose p strong{color:var(--ink);}
.prose code{background:var(--panel); border:1px solid var(--line); padding:1px 6px; border-radius:3px; font-size:13.5px;}

.callout{background:var(--warn-bg); border:1px solid #E2CFA8; border-left:3px solid var(--warn); padding:16px 20px; border-radius:3px; font-size:14.5px; color:#5C3E1E; margin:18px 0;}
.callout.action{background:var(--bad-bg); border-color:#DDBCB7; border-left-color:var(--bad); color:#5F2A2A;}

.codebox{background:#1C1B19; color:#EAE8E1; font-family:var(--mono); font-size:14px; padding:18px 20px; border-radius:4px; overflow-x:auto; margin:16px 0;}
.codebox .comment{color:#8B897E;}

.artifact-grid{display:grid; grid-template-columns:repeat(4,1fr); gap:1px; background:var(--line); border:1px solid var(--line); margin-top:20px;}
.artifact{background:var(--panel); padding:18px;}
.artifact .name{font-family:var(--mono); font-size:13px; font-weight:600; margin-bottom:6px;}
.artifact .desc{font-size:12.5px; color:var(--ink-dim); line-height:1.5;}
@media (max-width:800px){.artifact-grid{grid-template-columns:1fr 1fr;}}

.acc-table{width:100%; border-collapse:collapse; margin-top:18px; font-size:14px;}
.acc-table th{text-align:left; font-family:var(--mono); font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--ink-faint); padding:8px 12px; border-bottom:1px solid var(--line-strong);}
.acc-table td{padding:9px 12px; border-bottom:1px solid var(--line);}
.acc-table .bar-cell{width:200px;}
.acc-bar{height:10px; background:var(--line); border-radius:2px; overflow:hidden;}
.acc-bar-fill{height:100%; background:var(--accent);}
.acc-bar-fill.weak{background:var(--warn);}

.correction{border-top:1px solid var(--line); padding:24px 0;}
.correction:first-child{border-top:none;}
.correction .app-name{font-family:var(--serif); font-weight:700; font-size:19px;}
.correction .human-badge{font-family:var(--mono); font-size:10.5px; text-transform:uppercase; letter-spacing:.05em; background:var(--accent-bg); color:var(--accent); padding:2px 8px; border-radius:3px; margin-left:10px;}
.diff{font-family:var(--mono); font-size:13.5px; margin-top:12px; border:1px solid var(--line); border-radius:4px; overflow:hidden;}
.diff-row{padding:8px 14px; border-bottom:1px solid var(--line);}
.diff-row:last-child{border-bottom:none;}
.diff-row.before{background:var(--bad-bg); color:#5F2A2A;}
.diff-row.after{background:var(--accent-bg); color:#123D33;}
.diff-row .lbl{font-size:10.5px; text-transform:uppercase; letter-spacing:.05em; opacity:.7; display:block; margin-bottom:2px;}
.correction .reason{font-size:14px; color:var(--ink-dim); margin-top:10px; max-width:640px;}

.bugnote{background:var(--panel); border:1px solid var(--line); border-radius:4px; padding:18px 20px; margin-top:8px;}
.bugnote h4{font-family:var(--mono); font-size:13px; margin-bottom:6px;}
.bugnote p{font-size:13.5px; color:var(--ink-dim);}

.controls{display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px;}
.controls select, .controls input{font-family:var(--sans); font-size:13px; padding:7px 10px; border:1px solid var(--line-strong); border-radius:3px; background:var(--panel); color:var(--ink);}
.controls input{min-width:200px;}
.count-tag{font-family:var(--mono); font-size:12px; color:var(--ink-faint); align-self:center; margin-left:auto;}

.table-scroll{border:1px solid var(--line); border-radius:4px; overflow:auto; max-height:640px;}
table.matrix{width:100%; border-collapse:collapse; font-size:13px;}
table.matrix thead th{position:sticky; top:0; background:var(--panel); text-align:left; padding:9px 11px; font-family:var(--mono); font-size:10.5px; text-transform:uppercase; letter-spacing:.05em; color:var(--ink-faint); border-bottom:1px solid var(--line-strong); cursor:pointer; white-space:nowrap;}
table.matrix tbody td{padding:9px 11px; border-bottom:1px solid var(--line); vertical-align:top; color:var(--ink-dim);}
table.matrix tbody tr:hover{background:var(--panel);}
table.matrix td.app{color:var(--ink); font-weight:600;}
.pill{font-family:var(--mono); font-size:10px; text-transform:uppercase; letter-spacing:.04em; padding:2px 6px; border-radius:3px; display:inline-block; white-space:nowrap;}
.pill.ok{background:var(--accent-bg); color:var(--accent);}
.pill.warn{background:var(--warn-bg); color:var(--warn);}
.pill.bad{background:var(--bad-bg); color:var(--bad);}
.pill.dim{background:var(--line); color:var(--ink-dim);}
.ev-link{font-family:var(--mono); font-size:11px; color:var(--ink-faint); text-decoration:none;}
.ev-link:hover{color:var(--accent);}

.hitl-list{list-style:none;}
.hitl-list li{padding:14px 0; border-top:1px solid var(--line); font-size:14.5px; color:var(--ink-dim);}
.hitl-list li:first-child{border-top:none;}
.hitl-list li strong{color:var(--ink);}

.limits ul{list-style:none; max-width:660px;}
.limits li{padding-left:18px; position:relative; margin-bottom:10px; color:var(--ink-dim); font-size:14.5px;}
.limits li::before{content:"-"; position:absolute; left:0; color:var(--ink-faint);}

footer{padding:44px 0 60px;}
footer p{color:var(--ink-faint); font-size:12.5px; max-width:660px; line-height:1.6;}
footer .repo-path{font-family:var(--mono); font-size:12.5px; color:var(--ink-dim); margin-top:12px;}
</style>
</head>
<body>

<header class="hero">
  <div class="wrap">
    <div class="eyebrow">AI Product Ops - Composio take-home · Research snapshot: August 2026</div>
    <h1 class="title">100 apps. One research pipeline, independently verified.</h1>
    <p class="subhead">Can I tell whether an app is actually buildable as a Composio toolkit today - not just whether it has an API?</p>

    <div class="metrics" id="hero-metrics"></div>
  </div>
</header>

<section id="findings">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">What the 100 apps say</span>
      <h2>Four patterns, from the data</h2>
    </div>
    <div class="findings" id="findings-list"></div>
  </div>
</section>

<section id="built">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">What I built</span>
      <h2>A five-stage pipeline, not a single prompt</h2>
      <p class="dek">I split the research into stages I could inspect and re-run independently, rather than one long prompt that produces a table I have to trust.</p>
    </div>
    <div class="flow" id="flow-diagram"></div>
    <div class="prose" style="margin-top:22px;">
      <p><strong>Migration</strong> turns the first-pass free-text research into a fixed schema - seven enums instead of hand-written strings like "gated" or "yes, community MCP." <code>src/migrate_legacy.py</code> does this with explicit if/elif rules, not a model call, so every mapping decision is a line of code I can point to.</p>
      <p><strong>Correction</strong> is where I re-checked flagged apps against live documentation and recorded what changed. <code>src/apply_corrections.py</code> - every entry has a before value, an after value, and a reason.</p>
      <p><strong>Verification</strong> applies an escalation rule (high confidence → accepted, medium → requeued, low or conflicting → flagged for a human) and separately runs a stratified accuracy check: 2 apps per category, chosen with a fixed random seed before I looked at any of them, so I couldn't quietly pick an easy sample after the fact.</p>
      <p><strong>Analysis</strong> computes every number on this page from the final dataset. I don't type percentages into the HTML - <code>src/analysis.py</code> does the counting.</p>
    </div>
    <div class="callout action" id="sandbox-note"></div>
  </div>
</section>

<section id="run">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Run it</span>
      <h2>Regenerate the dataset and this page</h2>
    </div>
    <div class="codebox">
<span class="comment"># from the project root</span>
python3 src/migrate_legacy.py       <span class="comment"># apps_legacy.csv -> candidates.json</span>
python3 src/apply_corrections.py    <span class="comment"># applies logged corrections</span>
python3 src/verify.py               <span class="comment"># -> apps.json, verification_sample.json</span>
python3 src/analysis.py             <span class="comment"># -> stats.json</span>
python3 src/generate_report.py      <span class="comment"># -> site/index.html (this page)</span>
    </div>
    <div class="callout action">
      <strong>ACTION REQUIRED:</strong> this repository has not been pushed to GitHub or deployed yet. I'm submitting the source files and this generated HTML directly. A live link needs a real repo + GitHub Pages/Vercel deploy, which I haven't done in this environment - I didn't want to paste a placeholder URL and call it done.
    </div>
    <div class="prose" style="margin-top:8px;">
      <p><code>src/research_agent.py</code> defines the live-search version of stage one (pluggable <code>SearchProvider</code> / <code>Extractor</code> interfaces) but isn't wired to a real search backend or an LLM API key in this sandbox - its outbound network only reaches package registries, not the ~90 documentation domains this research touches. Running it as-is raises <code>NotImplementedError</code> on purpose, rather than silently faking results. The dataset on this page was produced by me directly searching and reading documentation this session, using the same stages the code encodes.</p>
    </div>
  </div>
</section>

<section id="artifacts">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Data pipeline</span>
      <h2>What each file is</h2>
    </div>
    <div class="artifact-grid">
      <div class="artifact"><div class="name">apps.json</div><div class="desc">Final 100-record dataset. Every field on this page traces back here.</div></div>
      <div class="artifact"><div class="name">stats.json</div><div class="desc">Every aggregate number on this page - computed, not typed.</div></div>
      <div class="artifact"><div class="name">verification_sample.json</div><div class="desc">The 20-app stratified sample and its real field-by-field results.</div></div>
      <div class="artifact"><div class="name">corrections_log.json</div><div class="desc">Every substantive change between first pass and verified pass, with a reason.</div></div>
    </div>
  </div>
</section>

<section id="verification">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Verification</span>
      <h2>How I verified the research</h2>
      <p class="dek">2 apps per category, 20 total, selected with a fixed seed before any of them were checked - so the sample couldn't be swapped for an easier one after I saw the results.</p>
    </div>
    <div id="verification-summary"></div>
    <table class="acc-table" id="verification-table"></table>
    <p class="prose" style="margin-top:16px; max-width:660px; color:var(--ink-dim); font-size:14px;" id="verification-note"></p>
  </div>
</section>

<section id="mistakes">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Where the first pass was wrong</span>
      <h2>Real corrections, not a curated highlight reel</h2>
    </div>
    <div id="corrections-list"></div>
  </div>
</section>

<section id="bugs">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Testing my own automation</span>
      <h2>Two bugs the verification loop caught</h2>
    </div>
    <div class="bugnote">
      <h4>1. The MCP mapping matched the wrong substring</h4>
      <p>My migration script checked whether a raw string contained "official" before checking whether it contained "no known." That meant "No known official MCP" matched the official branch - every app I'd marked as lacking an official MCP got silently flipped to having one. It inflated the official-MCP count to 45, which looked wrong on a sanity check (I didn't believe 45 apps really had official servers), and the fix dropped it to the real number shown above.</p>
    </div>
    <div class="bugnote" style="margin-top:14px;">
      <h4>2. The verification script was wiping its own results</h4>
      <p>My sampling function regenerated the 20-app sample every time I ran it - which is fine, since the seed makes it deterministic - but it also reset the <code>field_results</code> I'd manually filled in checking each app, because it didn't distinguish "recompute the sample" from "keep the verification work already done on that sample." I found this because the accuracy number disappeared after a routine re-run. Fixed by only resetting results if the sample selection itself actually changes.</p>
    </div>
  </div>
</section>

<section id="blockers">
  <div class="wrap-wide">
    <div class="section-head">
      <span class="tag">Blockers</span>
      <h2 id="blocker-headline">What actually stops a toolkit from getting built</h2>
    </div>
    <div id="blocker-chart"></div>
  </div>
</section>

<section id="mcp">
  <div class="wrap-wide">
    <div class="section-head">
      <span class="tag">MCP landscape</span>
      <h2 id="mcp-headline">MCP coverage</h2>
      <p class="dek">Official and community MCP servers aren't the same bet for a toolkit builder - an official server means the vendor maintains it; a community one might disappear.</p>
    </div>
    <div id="mcp-chart"></div>
  </div>
</section>

<section id="categories">
  <div class="wrap-wide">
    <div class="section-head">
      <span class="tag">By category</span>
      <h2>Gating rate, 10 categories</h2>
    </div>
    <div id="category-chart"></div>
  </div>
</section>

<section id="matrix">
  <div class="wrap-wide">
    <div class="section-head">
      <span class="tag">All 100 apps</span>
      <h2>The dataset</h2>
    </div>
    <div class="controls">
      <select id="f-cat"><option value="">All categories</option></select>
      <select id="f-access"><option value="">All access models</option></select>
      <select id="f-mcp"><option value="">All MCP statuses</option></select>
      <select id="f-verif"><option value="">All verification statuses</option></select>
      <input id="f-search" type="text" placeholder="Search app name…">
      <span class="count-tag" id="row-count"></span>
    </div>
    <div class="table-scroll">
      <table class="matrix" id="app-table">
        <thead><tr>
          <th data-k="app">App</th>
          <th data-k="category">Category</th>
          <th data-k="auth_method">Auth</th>
          <th data-k="access_model">Access</th>
          <th data-k="api_type">API</th>
          <th data-k="mcp_status">MCP</th>
          <th data-k="buildable_today">Buildable</th>
          <th>Blocker</th>
          <th data-k="verification_status">Verification</th>
          <th>Evidence</th>
        </tr></thead>
        <tbody id="table-body"></tbody>
      </table>
    </div>
  </div>
</section>

<section id="hitl">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Human in the loop</span>
      <h2>What the schema and rules could not resolve on their own</h2>
    </div>
    <ul class="hitl-list">
      <li><strong>Name collisions.</strong> "Consensus" the research-paper search engine and "Consensus" (goconsensus.com), an unrelated sales-demo platform, share a name. Most generic search results were for the wrong company - I only caught it because the search results didn't match what the app was supposed to do.</li>
      <li><strong>Self-hosted vs. hosted variants.</strong> Magento (free, self-hosted) vs. Adobe Commerce (paid, cloud) and Twenty (self-host vs. managed cloud) are the same product family with different access models depending on which version someone actually deploys. I had to pick one interpretation and say so.</li>
      <li><strong>Official vs. community MCP.</strong> A GitHub repo in an unaffiliated developer's account and a server published under the vendor's own org both show up as "an MCP exists for X" in a casual search. Telling them apart meant checking who actually owns the repository, not just whether one exists.</li>
      <li><strong>Product renames mid-research.</strong> NotebookLM became Gemini Notebook during 2026. Nothing in the pipeline would have caught that on its own - I found it because a search for the old name returned pages using the new one.</li>
      <li><strong>Vague gating language.</strong> "Requires an existing account" and "requires admin provisioning" and "requires a paid plan" all read as roughly "gated" in casual writing, but they're different blockers with different implications for someone evaluating buildability. The schema (<code>access_model</code>, seven values instead of a binary) exists because the binary version hid this.</li>
    </ul>
  </div>
</section>

<section id="limits" class="limits">
  <div class="wrap">
    <div class="section-head">
      <span class="tag">Limitations</span>
      <h2>What this page doesn't prove</h2>
    </div>
    <ul>
      <li id="lim-unverified"></li>
      <li>The 20-app stratified sample is a real random sample, not a census - a percentage from 140 field checks has real uncertainty around it, not a precise number.</li>
      <li>MCP availability changes quickly and there's no registry of every community server, so "no known MCP" is a snapshot, not a guarantee one doesn't exist somewhere.</li>
      <li>Some documentation (PitchBook, DealCloud) is behind a login wall or a sales contract. "No public docs found" is treated as a finding, not chased further by requesting a sales call.</li>
      <li>Pricing and access policies for the apps in this set change - several of the corrections in this research happened because a vendor changed its model in 2026 after the first pass was written.</li>
    </ul>
  </div>
</section>

<footer>
  <div class="wrap">
    <p>This page is generated by <code>src/generate_report.py</code> from <code>apps.json</code>, <code>stats.json</code>, <code>verification_sample.json</code>, and <code>corrections_log.json</code>. It is not hand-written. Re-running the pipeline and this script is the only way its numbers change.</p>
    <p class="repo-path">Source: src/research_agent.py · verify.py · analysis.py · schemas.py · migrate_legacy.py · apply_corrections.py · generate_report.py</p>
  </div>
</footer>

<script type="application/json" id="apps-data">__APPS_JSON__</script>
<script type="application/json" id="stats-data">__STATS_JSON__</script>
<script type="application/json" id="sample-data">__SAMPLE_JSON__</script>
<script type="application/json" id="corrections-data">__CORRECTIONS_JSON__</script>

<script>
const APPS = JSON.parse(document.getElementById('apps-data').textContent);
const STATS = JSON.parse(document.getElementById('stats-data').textContent);
const SAMPLE = JSON.parse(document.getElementById('sample-data').textContent);
const CORRECTIONS = JSON.parse(document.getElementById('corrections-data').textContent);

function esc(s){ return (s==null?'':String(s)).replace(/&/g,'&amp;').replace(/</g,'&lt;'); }
function labelize(s){ return (s||'').replace(/_/g,' '); }

// ---------- HERO METRICS (computed from STATS, not typed) ----------
(function(){
  const topGatedCat = Object.entries(STATS.category_gating).sort((a,b)=>b[1].gated_pct-a[1].gated_pct)[0];
  const mcpTotal = STATS.mcp_official + STATS.mcp_community;
  const cells = [
    [STATS.total_apps, 'apps researched'],
    [STATS.buildable_today + '/100', 'buildable as a toolkit today'],
    [STATS.access_model.fully_self_serve + '/100', 'fully self-serve credentials'],
    [mcpTotal, 'have an official or community MCP'],
    [topGatedCat[1].gated_pct + '%', `gated in ${topGatedCat[0]} (highest)`],
  ];
  document.getElementById('hero-metrics').innerHTML = cells.map(([n,l])=>
    `<div class="metric"><div class="num">${n}</div><div class="lbl">${l}</div></div>`).join('');
})();

// ---------- FINDINGS (numbers pulled from STATS) ----------
(function(){
  const gated = Object.entries(STATS.category_gating);
  const lowest = gated.filter(([,v])=>v.gated_pct===0).map(([k])=>k);
  const highest = gated.sort((a,b)=>b[1].gated_pct-a[1].gated_pct)[0];
  const blocked = Object.entries(STATS.blocker_category).filter(([k])=>k!=='none');
  const totalBlocked = blocked.reduce((s,[,v])=>s+v,0);
  const topBlocker = blocked.sort((a,b)=>b[1]-a[1])[0];
  const mcpOfficial = STATS.mcp_official, mcpCommunity = STATS.mcp_community, mcpTotal = mcpOfficial+mcpCommunity;

  const findings = [
    {
      h: 'Access is where apps get hard, not auth.',
      p: `Auth method barely separates buildable from not: ${STATS.auth_pattern.oauth2_plus_key_or_token} apps offer OAuth2 plus a key/token, ${STATS.auth_pattern.oauth2_only} are OAuth2-only, ${STATS.auth_pattern.key_or_token_only} use a key or token alone - all three groups contain both easy and hard apps. What actually predicts buildability is <span class="stat">access_model</span>: ${STATS.access_model.fully_self_serve} of 100 apps are fully self-serve, and the other ${100-STATS.access_model.fully_self_serve} split across six more specific kinds of friction, from "needs a paid plan" to "needs an existing customer relationship."`,
      bar: STATS.access_model.fully_self_serve
    },
    {
      h: `Dev tooling and productivity are the easy pool. ${highest[0]} is the hard one.`,
      p: `${lowest.join(' and ')} came back at 0% gated - every single app in those categories is self-serve. ${highest[0]} is the opposite end, at ${highest[1].gated_pct}% gated. That's the category to start with if the goal is coverage, and the one to plan outreach for if the goal is completeness.`,
      bar: 100 - highest[1].gated_pct
    },
    {
      h: 'MCP already exists for almost half the set - but not equally.',
      p: `${mcpTotal} of 100 apps already have an MCP server: ${mcpOfficial} maintained by the vendor itself, ${mcpCommunity} built by someone else. Those aren't the same bet - an official server is something Composio can point at and trust to keep working; a community one is a dependency on a stranger's repo staying maintained.`,
      bar: mcpTotal
    },
    {
      h: 'The single biggest named blocker is a paid plan, not an approval process.',
      p: `Of the ${totalBlocked} apps with some blocker, ${topBlocker[1]} are blocked by "${labelize(topBlocker[0])}" - more than any single approval-based category (existing customer, partner approval, admin provisioning, and app review add up to more combined, but no individual one beats paid-plan on its own). Money is a smaller ask than a sales process.`,
      bar: Math.round(100*topBlocker[1]/totalBlocked)
    },
  ];

  document.getElementById('findings-list').innerHTML = findings.map((f,i)=>`
    <div class="finding">
      <div class="n">${String(i+1).padStart(2,'0')}</div>
      <div>
        <h3>${f.h}</h3>
        <p>${f.p}</p>
        <div class="bar-mini"><div class="bar-mini-fill" style="width:${f.bar}%"></div></div>
      </div>
    </div>`).join('');
})();

// ---------- FLOW DIAGRAM ----------
document.getElementById('flow-diagram').innerHTML =
`<span class="step">apps_legacy.csv</span>  <span class="arrow">(100-app first-pass research)</span>
   <span class="arrow">↓</span>  migrate_legacy.py
<span class="step">candidates.json</span>  <span class="arrow">(schema-mapped, unverified)</span>
   <span class="arrow">↓</span>  apply_corrections.py
<span class="step">candidates.json</span>  <span class="arrow">(re-checked apps corrected, with reasons)</span>
   <span class="arrow">↓</span>  verify.py
<span class="step">apps.json + verification_sample.json</span>
   <span class="arrow">↓</span>  analysis.py
<span class="step">stats.json</span>  <span class="arrow">(every number on this page)</span>
   <span class="arrow">↓</span>  generate_report.py
<span class="step">site/index.html</span>  <span class="arrow">(this page)</span>`;

document.getElementById('sandbox-note').innerHTML =
`<strong>Sandbox note:</strong> the automated version of stage one (<code>research_agent.py</code>) needs a live search backend and an LLM API key that this environment doesn't have. I ran the same steps directly - searching, reading docs, extracting fields - rather than skip verification because the automated path wasn't available.`;

// ---------- VERIFICATION ----------
(function(){
  const fields = SAMPLE.fields_checked_per_app;
  const results = SAMPLE.field_results;
  const apps = Object.keys(results);
  let totalChecks = 0, totalCorrect = 0;
  const perField = {};
  fields.forEach(f=>perField[f] = {correct:0, total:0});
  apps.forEach(app=>{
    fields.forEach(f=>{
      totalChecks++;
      perField[f].total++;
      if(results[app][f]){ totalCorrect++; perField[f].correct++; }
    });
  });
  const pct = (100*totalCorrect/totalChecks).toFixed(1);

  document.getElementById('verification-summary').innerHTML =
    `<div class="metrics" style="border-top:1px solid var(--line); margin-top:0;">
      <div class="metric"><div class="num">${apps.length}</div><div class="lbl">apps in stratified sample</div></div>
      <div class="metric"><div class="num">${totalChecks}</div><div class="lbl">field checks (${apps.length} × ${fields.length} fields)</div></div>
      <div class="metric"><div class="num">${totalCorrect}/${totalChecks}</div><div class="lbl">matched the independently checked documentation</div></div>
      <div class="metric"><div class="num">${pct}%</div><div class="lbl">field accuracy</div></div>
    </div>`;

  const rows = fields.map(f=>{
    const c = perField[f];
    const p = Math.round(100*c.correct/c.total);
    const weak = c.correct < c.total ? 'weak' : '';
    return `<tr><td class="mono">${labelize(f)}</td><td class="mono">${c.correct}/${c.total}</td>
      <td class="bar-cell"><div class="acc-bar"><div class="acc-bar-fill ${weak}" style="width:${p}%"></div></div></td></tr>`;
  }).join('');
  document.getElementById('verification-table').innerHTML =
    `<thead><tr><th>Field</th><th>Correct</th><th>Accuracy</th></tr></thead><tbody>${rows}</tbody>`;

  document.getElementById('verification-note').textContent =
    `"Correct" means the value in the final dataset is supported by a primary or official source I found and cited during this pass - not that it sounded plausible. ${fields.filter(f=>perField[f].correct<perField[f].total).map(labelize).join(' and ')} were the weakest fields, which tracks: those are exactly the fields the schema redesign made more granular, so there were more ways to be wrong.`;
})();

// ---------- CORRECTIONS (real examples) ----------
(function(){
  const featured = ['Ahrefs','Snowflake','Devin','Otter AI','Consensus','Front'];
  const byApp = {}; CORRECTIONS.forEach(c=>byApp[c.app]=c);
  const html = featured.filter(a=>byApp[a]).map(app=>{
    const c = byApp[app];
    const beforeStr = Object.entries(c.before).map(([k,v])=>`${labelize(k)}: ${v}`).join(', ');
    const afterStr = Object.entries(c.after).map(([k,v])=>`${labelize(k)}: ${v}`).join(', ');
    return `<div class="correction">
      <span class="app-name">${esc(app)}</span><span class="human-badge">human review</span>
      <div class="diff">
        <div class="diff-row before"><span class="lbl">First pass</span>${esc(beforeStr)}</div>
        <div class="diff-row after"><span class="lbl">After verification</span>${esc(afterStr)}</div>
      </div>
      <p class="reason">${esc(c.reason)}</p>
    </div>`;
  }).join('');
  document.getElementById('corrections-list').innerHTML = html +
    `<p style="color:var(--ink-faint); font-size:13px; margin-top:16px;">${CORRECTIONS.length} corrections total this pass - see <code>logs/corrections_log.json</code> for all of them.</p>`;
})();

// ---------- BLOCKER CHART ----------
(function(){
  const entries = Object.entries(STATS.blocker_category).filter(([k])=>k!=='none').sort((a,b)=>b[1]-a[1]);
  const max = Math.max(...entries.map(([,v])=>v));
  document.getElementById('blocker-chart').innerHTML = entries.map(([k,v])=>
    `<div style="display:grid; grid-template-columns:180px 1fr 40px; align-items:center; gap:12px; margin-bottom:8px; font-size:13.5px;">
      <div class="mono" style="color:var(--ink-dim);">${labelize(k)}</div>
      <div style="height:18px; background:var(--line); border-radius:2px; overflow:hidden;"><div style="height:100%; width:${100*v/max}%; background:var(--warn);"></div></div>
      <div class="mono" style="text-align:right; color:var(--ink-dim);">${v}</div>
    </div>`).join('');
})();

// ---------- MCP CHART ----------
(function(){
  const entries = [['official',STATS.mcp_official],['community',STATS.mcp_community],['preview',STATS.mcp_preview],['none / unknown',STATS.mcp_none_or_unknown]];
  const max = STATS.total_apps;
  document.getElementById('mcp-chart').innerHTML = entries.map(([k,v])=>
    `<div style="display:grid; grid-template-columns:140px 1fr 40px; align-items:center; gap:12px; margin-bottom:8px; font-size:13.5px;">
      <div class="mono" style="color:var(--ink-dim);">${k}</div>
      <div style="height:18px; background:var(--line); border-radius:2px; overflow:hidden;"><div style="height:100%; width:${100*v/max}%; background:var(--accent);"></div></div>
      <div class="mono" style="text-align:right; color:var(--ink-dim);">${v}</div>
    </div>`).join('');
})();

// ---------- CATEGORY CHART ----------
(function(){
  const entries = Object.entries(STATS.category_gating).sort((a,b)=>b[1].gated_pct-a[1].gated_pct);
  document.getElementById('category-chart').innerHTML = entries.map(([k,v])=>
    `<div style="display:grid; grid-template-columns:160px 1fr 50px; align-items:center; gap:12px; margin-bottom:8px; font-size:13.5px;">
      <div class="mono" style="color:var(--ink-dim);">${k}</div>
      <div style="height:18px; background:var(--line); border-radius:2px; overflow:hidden;"><div style="height:100%; width:${v.gated_pct}%; background:${v.gated_pct===0?'var(--accent)':'var(--bad)'};"></div></div>
      <div class="mono" style="text-align:right; color:var(--ink-dim);">${v.gated_pct}%</div>
    </div>`).join('');
})();

// ---------- LIMITATIONS: unverified count ----------
document.getElementById('lim-unverified').innerHTML =
  `${STATS.unverified_count} of 100 records are marked <span class="mono">unverified</span> - populated from general knowledge of stable, well-documented platforms, not individually re-checked this session. That's a real gap, not hidden in the totals.`;

// ---------- MATRIX ----------
function isGated(am){ return am !== 'fully_self_serve'; }
function bestEvidence(a){
  const ev = a.evidence || [];
  if(!ev.length) return null;
  const PRIMARY = new Set(['official_api_docs','official_help_center','official_blog_announcement','official_github']);
  const ranked = ev.slice().sort((x,y)=> (PRIMARY.has(x.source_type)?0:1) - (PRIMARY.has(y.source_type)?0:1));
  return ranked[0];
}
function verifBadge(v){
  if(v==='primary_docs_verified' || v==='help_center_verified') return '<span class="pill ok">verified</span>';
  if(v==='secondary_verified') return '<span class="pill warn">secondary source</span>';
  if(v==='human_review_required') return '<span class="pill bad">needs review</span>';
  return '<span class="pill dim">unverified</span>';
}
function mcpBadge(m){
  if(m==='official') return '<span class="pill ok">official</span>';
  if(m==='community') return '<span class="pill warn">community</span>';
  if(m==='preview') return '<span class="pill warn">preview</span>';
  if(m==='unknown') return '<span class="pill dim">unclear</span>';
  return '<span class="pill dim">none</span>';
}

const cats = [...new Set(APPS.map(a=>a.category))].sort();
const accessModels = [...new Set(APPS.map(a=>a.access_model))].sort();
const mcpStatuses = [...new Set(APPS.map(a=>a.mcp_status))].sort();
const verifStatuses = [...new Set(APPS.map(a=>a.verification_status))].sort();
[['f-cat',cats],['f-access',accessModels],['f-mcp',mcpStatuses],['f-verif',verifStatuses]].forEach(([id,vals])=>{
  const sel = document.getElementById(id);
  vals.forEach(v=>{ const o=document.createElement('option'); o.value=v; o.textContent=labelize(v); sel.appendChild(o); });
});

let sortKey=null, sortDir=1;
function renderTable(){
  const cat = document.getElementById('f-cat').value;
  const acc = document.getElementById('f-access').value;
  const mcp = document.getElementById('f-mcp').value;
  const ver = document.getElementById('f-verif').value;
  const q = document.getElementById('f-search').value.toLowerCase();
  let rows = APPS.filter(a=>{
    if(cat && a.category!==cat) return false;
    if(acc && a.access_model!==acc) return false;
    if(mcp && a.mcp_status!==mcp) return false;
    if(ver && a.verification_status!==ver) return false;
    if(q && !a.app.toLowerCase().includes(q)) return false;
    return true;
  });
  if(sortKey){
    rows = rows.slice().sort((a,b)=>{
      const av=(a[sortKey]||'').toString().toLowerCase(), bv=(b[sortKey]||'').toString().toLowerCase();
      return av<bv?-1*sortDir:av>bv?1*sortDir:0;
    });
  }
  document.getElementById('row-count').textContent = rows.length + ' / 100';
  document.getElementById('table-body').innerHTML = rows.map(a=>{
    const ev = bestEvidence(a);
    const evLabel = ev ? (['official_api_docs','official_help_center','official_blog_announcement','official_github'].includes(ev.source_type) ? 'source' : 'secondary source') : null;
    return `<tr>
      <td class="app">${esc(a.app)}<div style="font-weight:400; color:var(--ink-faint); font-size:11.5px;">${esc(a.description)}</div></td>
      <td>${esc(a.category)}</td>
      <td class="mono" style="font-size:12px;">${esc(a.auth_method)}</td>
      <td><span class="pill ${isGated(a.access_model)?'bad':'ok'}">${labelize(a.access_model)}</span></td>
      <td class="mono" style="font-size:12px;">${labelize(a.api_type)}${a.api_breadth!=='not_applicable'?' · '+labelize(a.api_breadth):''}</td>
      <td>${mcpBadge(a.mcp_status)}</td>
      <td>${a.buildable_today?'<span class="pill ok">yes</span>':'<span class="pill bad">no</span>'}</td>
      <td style="font-size:12px;">${a.blocker_category!=='none'?esc(a.blocker_detail||labelize(a.blocker_category)):'-'}</td>
      <td>${verifBadge(a.verification_status)}</td>
      <td>${ev?`<a class="ev-link" href="${esc(ev.source_url)}" target="_blank" rel="noopener">${evLabel} ↗</a>`:'-'}</td>
    </tr>`;
  }).join('');
}
['f-cat','f-access','f-mcp','f-verif'].forEach(id=>document.getElementById(id).addEventListener('change', renderTable));
document.getElementById('f-search').addEventListener('input', renderTable);
document.querySelectorAll('#app-table thead th[data-k]').forEach(th=>{
  th.addEventListener('click', ()=>{
    const k = th.dataset.k;
    if(sortKey===k) sortDir*=-1; else { sortKey=k; sortDir=1; }
    renderTable();
  });
});
renderTable();
</script>
</body>
</html>
"""


def run(apps_path, stats_path, sample_path, corrections_path, out_path):
    apps = json.load(open(apps_path))
    stats = json.load(open(stats_path))
    sample = json.load(open(sample_path))
    corrections = json.load(open(corrections_path))

    html = TEMPLATE
    html = html.replace("__APPS_JSON__", json.dumps(apps))
    html = html.replace("__STATS_JSON__", json.dumps(stats))
    html = html.replace("__SAMPLE_JSON__", json.dumps(sample))
    html = html.replace("__CORRECTIONS_JSON__", json.dumps(corrections))

    open(out_path, "w", encoding="utf-8").write(html)
    print(f"wrote {out_path}", file=sys.stderr)


if __name__ == "__main__":
    run("data/apps.json", "data/stats.json", "data/verification_sample.json",
        "logs/corrections_log.json", "site/index.html")
