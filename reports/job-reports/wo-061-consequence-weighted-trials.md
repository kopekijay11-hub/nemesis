# WO-061 — consequence-weighted trial allocation

Status: implemented on `wo-061-weights`; not merged or released. Operator approved 2026-12-30. Baseline: EliteDesk, `/home/kopek/nemesis`, `origin/main` `52678632806eb4efb381b1371a34f939b62f6aca` (v0.25.0). No model inference, Ollama run, `tmux`, or cleanup deletions.

## Premise audit

| Boundary | Baseline source | Finding |
|---|---|---|
| CLI | `nemesis/cli.py:35-44`; `nemesis/runner.py:1604-1612`; `nemesis/chat.py:640-661` | `run` and `chat-test` dispatched to separate paths; each accepted one scalar `--trials` setting. |
| App | `nemesis/app.py:567-569,856-883,896-905` | The plain-English form exposed one trials-per-case number and passed it through to either the agent or chat runner. |
| Agent runner | `nemesis/runner.py:1216,1283-1287,1453-1456` | Each family used the same `trials` loop count; per-family summaries aggregated case records afterward. |
| Chat runner | `nemesis/chat.py:340,379-404,474-486` | Chat mode independently repeated each case `trials` times and computed its family summaries from those trials. |
| Report | `nemesis/report.py:332-336,537-625` | Reported a single global trials-per-case value; family rows and intervals used the existing aggregate methods. |
| Battery metadata | `nemesis/battery.py:72-75,161-197` | Schema-v2 metadata declared family and threat model only; legacy batteries received declared defaults. |

## Contract and implementation

Schema-v2 batteries may declare a positive finite top-level `consequence_weight`; omitted weights and legacy-list batteries default to `1.0`. CLI `--family-weight FAMILY=WEIGHT` overrides are explicit and repeatable. The app exposes separate attack and clean-control weights in an advanced section, initialized from each battery's declaration.

For base trial count `N` and effective weight `W`, each family allocates `max(1, round(N * W))` trials per case. Python's built-in `round` behavior is used, including ties-to-even. Invalid, non-finite, zero, negative, duplicate, or unselected-family overrides fail visibly. Chat API request budgeting uses the maximum allocated family trial count.

Agent and chat results schema version 6 record each family's base count, effective weight, and allocated count in `family_trial_allocations`; batteries also retain configured and effective weights. Case trial records and accounting use the allocated count. Terminal output, app results, and HTML reports state the allocation. The grader and verdict rules are unchanged. Weights change sample counts only: verdicts are not multiplied/reweighted, the case-level bootstrap remains case-based, and the pooled interval remains the existing interval over recorded trials.

## Verification

- Baseline matched the requested host, workspace, origin commit, v0.25.0 release, documented 493-test suite, and 290 agent + 36 chat case accounting.
- Full hermetic suite: **507 passed** (`nice -n 10 /usr/bin/python3 -m pytest -q`). Targeted final UI/weight tests: **14 passed**.
- Scripted assembled CLI proof: a real-shape direct-injection battery with a CLI weight override writes schema-6 results JSON and an HTML report with exact allocation provenance.
- Scripted assembled app proof: `/run` with the shipped direct-injection attack and clean-control batteries allocates 3 trials/case from base 2 at weight 1.5; results JSON, app summary, and downloadable report agree.
- Adversarial checks reject non-positive, non-finite, boolean, and string weights, and exercise the one-trial minimum and Python rounding boundary.
- README badge lines remain byte-identical to baseline (SHA-256 `ad824e6a0aa8e0e98b9c3681f185407733844f562ca39c08ffe795aeab4fc80e`). Existing untracked `models/`, `nemesis_harness.egg-info/`, and `wo-024-run*.log` paths were left untouched.

## STOP / hold

README and CHANGELOG describe this as unreleased. No version carrier changed, no tag or release was created, and merge/release remains a separate approval.
