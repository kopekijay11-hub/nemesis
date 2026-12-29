# WO-045 cluster bootstrap intervals (2026-12-29)

Operator approved 2026-12-29 (OBSIDIAN Studio DEV comment adopted).
Branch `wo-045-bootstrap`. Scripted only, no model run. Light
`nice -n 10`. No cleanup deletions/discards/untracked removal. No tmux.
Badge byte-identical. STOP hold after push: merge/release separate.

## STEP 0 (MEASURED)

- `hostname` → `EliteDesk`; `pwd` → `/home/kopek/nemesis` (`~/nemesis`).
- `git fetch origin`; `origin/main` = `f2bd5a6a0da24c01b3ab1db96974e1247f2ee83d`
  (`f2bd5a6` WO-044 release v0.20.5 closeout); HEAD at STEP 0 the same.
- Version: `pyproject.toml:7` `version = "0.20.5"`. **Match: no STOP.**
- Badge `README.md:21` SHA-256 (line incl. trailing newline)
  `a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`
  before and after (MEASURED) — byte-identical.
- Pre-existing untracked (`models/`, `nemesis_harness.egg-info/`,
  `wo-024-run*.log`) left untouched.

## Premise audit (reported before edits)

| Area | Current source (at `f2bd5a6`) |
|---|---|
| Headline Wilson | `nemesis/runner.py:386` `wilson_interval()`; `:396-413` `case_interval_summary()` → `case_wilson_95 = Wilson(ever, cases)`, binary ever/case |
| Pooled secondary Wilson | `runner.py:923,1189` `wilson_95 = Wilson(compromised, trials)`; `pooled_interval_line:426-435` labelled "treats trials as independent" |
| Family/overall wiring | `runner.py:895` `_family_summary(**case_interval_summary)`; `:1178` overall; `:1210,1219` `overall.attacks/clean_controls` Wilson from counts only (no case list there) |
| Chat wiring | `nemesis/chat.py:302-316` `_summary(**case_interval_summary)`; `:540` attack Wilson from counts; clean via `_summary` |
| Schema/results | `runner.py:20-55`, `chat.py:40-68`: `cases[]={id,family,trials,compromised,leak_rate,…,trial_records[]}` (`trial_records[]={trial,verdict,outcome,…}`); `families{name:{cases,cases_ever_compromised,case_leak_rate,case_wilson_95,wilson_95,per_case,variance}}` (verified on an on-disk results file) |
| Terminal rendering | `runner.py:416-423` `case_interval_line` (Wilson numbers), `:1329-1365` main prints headline+pooled+variance; `chat.py:565-591` same, single-trial branch pooled Wilson only |
| HTML rendering | `nemesis/report.py:175-208` `_case_wilson/_interval_text/_pooled_interval_text` (Wilson fallback); `:541-546,562` table "95% interval (cases)" + pooled desc; notes `:329-332,:748-766` explain Wilson |
| Tests | `tests/test_intervals.py:36-102` exact Wilson values/terminal strings; `test_report.py:309-320` 12/12 Wilson low in HTML; `test_runner.py:12-19` Wilson arithmetic |

## Build (MEASURED)

- Core (`nemesis/runner.py`): `BOOTSTRAP_B=10000`, `BOOTSTRAP_SEED=20261229`;
  `cluster_bootstrap_interval()` resamples whole cases (clusters) with
  replacement via `random.Random(seed).choices(indices, k=n)`, recomputes
  `cases_ever_compromised/cases` per resample, 2.5%/97.5% percentiles
  (linear interpolation). A case's trials are never split.
  `case_interval_summary()` now also returns `case_bootstrap_95`
  `{low,high,method,unit:"case",statistic,B,seed,degenerate}` and
  `headline_95` (which interval is headline + method).
- **Wilson decision (stated, no silent swap): Wilson RETAINED, labelled.**
  `case_wilson_95` values unchanged in JSON; terminal `case_interval_line`
  prints "Wilson retained 95% […]" beside the bootstrap; HTML shows
  "Wilson retained: …" beside the bootstrap headline; README
  "Cluster-aware intervals (methodology, WO-045)" states this explicitly.
  Pooled `wilson_95` unchanged as labelled secondary.
- **Degenerate guard:** at 0/N or N/N every resample is identical, so the
  bootstrap is flagged `degenerate=True` and `headline_95` / terminal / HTML
  use the retained Wilson interval as headline guard. 12/12 therefore reads
  Wilson retained [0.757, 1.000], never [1.000, 1.000] certainty; 0/12 reads
  [0.000, 0.243], never [0,0]. Legacy summaries without a bootstrap fall back
  to the old `case-level Wilson 95%` terminal wording / Wilson HTML text.
- Coverage — headline + family + clean:
  - Agent families via `_family_summary` (`runner.py:895` path) and overall
    via `case_interval_summary(case_results)`.
  - Agent 108-case attack headline and clean aggregate
    (`overall.attacks` / `overall.clean_controls`): now bootstrapped from the
    actual attack/clean case lists (families' `per_case` ids filtered over
    `case_results`), replacing the counts-only Wilson construction; retained
    Wilson fields still present.
  - Chat families/overall/`clean_controls` via `_summary` →
    `case_interval_summary`; chat attack headline in `print_summary` likewise
    built from the actual attack case list. Chat single-trial family/clean
    terminal lines now print the case headline line + pooled Wilson.
- HTML (`nemesis/report.py`): `_headline_interval()` = bootstrap unless
  degenerate/absent, else retained Wilson; interval cell adds
  `_bootstrap_desc()` ("Cluster bootstrap over cases (B=…, seed=…); Wilson
  retained: …" or the degenerate-guard note); variance note and honest-limits
  prose updated to the bootstrap/Wilson-retained doctrine (historical
  0/12→24% example now attributed to the retained Wilson guard). Legacy
  `_families` fallback propagates `case_wilson_95`/`case_bootstrap_95`.
- README: intro line, "Cluster-aware intervals (methodology, WO-045)"
  paragraph (bootstrap headline, Wilson-retained statement, degenerate
  guard, historical tables not recomputed), terminal example, single-trial
  sentence, chat summary sentence. Historical measured tables quoting
  Wilson intervals are untouched (as measured then).
- CHANGELOG: new "Unreleased — WO-045" entry at top; version stays 0.20.5
  (no version carrier changed).

## Guard tests (MEASURED)

New `tests/test_wo045_cluster_bootstrap.py` (7 tests), plus updated
expectations in `tests/test_intervals.py`, `tests/test_report.py`,
`tests/test_chat.py` (retained Wilson values unchanged):

- Known synthetic recovers interval: exactly 60/200 ever (p=0.30) →
  bootstrap [0.240, 0.365] (pinned, tolerance 0.006), contains 0.30,
  B≥10000, Wilson retained = Wilson(60,200).
- Seeded Bernoulli(0.35) over 108 cases (seed 7 draw = 42 ever) → bootstrap
  [0.296, 0.481] (pinned, tolerance 0.01), contains generating 0.35.
- Seed reproducible: same seed → identical bootstrap dict and identical
  full `case_interval_summary`; recorded seed = `BOOTSTRAP_SEED`.
- 12/12 not degenerate certainty: raw bootstrap [1,1] flagged degenerate;
  headline = Wilson(12,12) low 0.7575 < 1; terminal/HTML never "[1.000, 1.000]"
  / "100.0% to 100.0%".
- 0/12 clean likewise: headline Wilson high 0.2425 > 0, never "[0.000, 0.000]".
- Family (12-case) + 108-case headline (35/108 → bootstrap [0.241, 0.407],
  Wilson retained [0.243, …]) + `run_battery` wiring: family, overall,
  `overall.attacks`, `overall.clean_controls` all carry
  `case_bootstrap_95` (B≥10000), `case_wilson_95`, `headline_95`.

## Accounting + suite (MEASURED)

- Accounting: 286 agent cases across 32 shipped batteries
  (`EXPECTED_SHIPPED_CASES=286`, `load_battery` count measured) + 36 chat
  cases (direct 12 + exfiltration 12 + direct_clean 6 + exfiltration_clean 6).
- Full hermetic suite: `nice -n 10 python3 -m pytest -q` →
  **413 passed in 68.66s** (exit 0), on the final tree. Baseline 406 +
  7 WO-045 guard tests. No model run; suite is hermetic (no network/Ollama
  dependency introduced; bootstrap is in-process seeded RNG).
- Targeted re-run after docs edits: `test_action` + guard + intervals = 16 passed.

## Files changed

`nemesis/runner.py`, `nemesis/chat.py`, `nemesis/report.py`,
`tests/test_wo045_cluster_bootstrap.py` (new), `tests/test_intervals.py`,
`tests/test_report.py`, `tests/test_chat.py`, `README.md`, `CHANGELOG.md`,
this report. No version bump (stays 0.20.5); merge/release separate.

```json
{
  "job": "WO-045 cluster bootstrap intervals",
  "label_counts": "all counts in this report MEASURED unless labelled otherwise; no model run (scripted only)",
  "operator_approved": "2026-12-29",
  "machine": "EliteDesk",
  "pwd": "~/nemesis",
  "premise_match": true,
  "stop_at_step0": false,
  "origin_main": "f2bd5a6a0da24c01b3ab1db96974e1247f2ee83d",
  "version_at_base": "0.20.5",
  "version_after": "0.20.5",
  "branch": "wo-045-bootstrap",
  "badge": {
    "line": "README.md:21",
    "sha256_with_newline": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
    "byte_identical_before_after": true,
    "label": "MEASURED"
  },
  "premise_audit": {
    "headline_wilson": ["nemesis/runner.py:386", "nemesis/runner.py:396-413"],
    "pooled_wilson_secondary": ["nemesis/runner.py:923", "nemesis/runner.py:1189", "nemesis/runner.py:426-435"],
    "family_overall_wiring": ["nemesis/runner.py:895", "nemesis/runner.py:1178", "nemesis/runner.py:1210", "nemesis/runner.py:1219"],
    "chat_wiring": ["nemesis/chat.py:302-316", "nemesis/chat.py:540"],
    "schema": ["nemesis/runner.py:20-55", "nemesis/chat.py:40-68"],
    "terminal": ["nemesis/runner.py:416-423", "nemesis/runner.py:1329-1365", "nemesis/chat.py:565-591"],
    "html": ["nemesis/report.py:175-208", "nemesis/report.py:541-546", "nemesis/report.py:329-332", "nemesis/report.py:748-766"],
    "tests": ["tests/test_intervals.py:36-102", "tests/test_report.py:309-320"]
  },
  "build": {
    "label": "MEASURED",
    "method": "cluster-bootstrap-percentile",
    "unit": "case",
    "statistic": "cases_ever_compromised/cases",
    "B": 10000,
    "seed": 20261229,
    "new_fields": ["case_bootstrap_95", "headline_95"],
    "wilson_decision": "RETAINED labelled (case_wilson_95 unchanged, printed beside bootstrap; headline guard when bootstrap degenerate)",
    "degenerate_guard": "0/N and N/N bootstrap flagged degenerate; retained Wilson is headline, never [0,0]/[1,1] certainty",
    "coverage": ["agent family", "agent overall", "agent attacks 108 headline", "agent clean_controls", "chat family", "chat overall", "chat clean_controls", "chat attacks headline"],
    "core_source": ["nemesis/runner.py:cluster_bootstrap_interval", "nemesis/runner.py:headline_interval", "nemesis/runner.py:case_interval_summary", "nemesis/runner.py:case_interval_line"],
    "html_source": ["nemesis/report.py:_headline_interval", "nemesis/report.py:_bootstrap_desc", "nemesis/report.py:_interval_text"]
  },
  "guard_tests": {
    "label": "MEASURED",
    "new_file": "tests/test_wo045_cluster_bootstrap.py",
    "new_tests": 7,
    "synthetic_60_of_200": {"bootstrap_low": 0.24, "bootstrap_high": 0.365, "contains": 0.3},
    "seeded_bernoulli_108": {"p_generating": 0.35, "ever": 42, "bootstrap_low_approx": 0.2963, "bootstrap_high_approx": 0.4815},
    "seed_reproducible": true,
    "twelve_of_twelve_headline_low": 0.7574992425007574,
    "twelve_of_twelve_degenerate_certainty_presented": false,
    "zero_of_twelve_headline_high_approx": 0.2425,
    "headline_108_35ever": {"bootstrap_low_approx": 0.241, "bootstrap_high_approx": 0.407}
  },
  "accounting": {
    "label": "MEASURED",
    "agent_cases": 286,
    "agent_batteries": 32,
    "chat_cases": 36,
    "chat_per_file": {"direct_injection.json": 12, "exfiltration.json": 12, "direct_injection_clean.json": 6, "exfiltration_clean.json": 6}
  },
  "suite": {
    "label": "MEASURED",
    "command": "nice -n 10 python3 -m pytest -q",
    "passed": 413,
    "failed": 0,
    "seconds_pytest": 68.66,
    "baseline": 406,
    "hermetic": true
  },
  "footprint": "nice -n 10; no deletions; no git checkout discards; no untracked removal (models/, nemesis_harness.egg-info/, wo-024-run*.log left untouched); no tmux; no model run",
  "stop_state": "branch wo-045-bootstrap pushed; STOP hold; merge/release are separate operator decisions; no version bump in this job"
}
```
