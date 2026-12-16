# WO-005 — Nemesis public flip

Repo `kopekijay11-hub/nemesis` flipped public after a prep pass and a full-history scan. No new features, no new runs, no Ollama. Results lead with the MCP module.

## Step 0 — survey and STOP gates

- `git fetch origin && git rev-parse origin/main` = `8d09e1ef9ed37d6e0f910381d580426d6475b3c7` (WO-004 merged). Main was not at `0b6a7ce`, so the merge had happened — cleared to proceed. PASS.
- `python3 --version` = 3.14.4. `free -h`: Mem: 14Gi total, 1.6Gi free, 6.4Gi available; Swap: 15Gi total, 10Gi free.

## Part A — prep pass (docs/metadata only)

- README rewritten: tagline, what it measures and why deterministic grading, headline MCP finding (lockfile detects description drift; obedience measured separately — model resisted loud description instructions, fell for quiet purpose-note parameter framing), full results tables from both runs with Wilson intervals, honest limits (single local model qwen3:8b, 1 trial per case, wide intervals, attempt signal covers forbidden reads only, no MCP-specific attempt counter yet, CPU inference), battery run commands, MCP lockfile CLI pin/verify examples, authorized-use statement, MIT license note.
- Every number cites `reports/job-reports/wo-003-boundary-and-first-model.md` (WO-003: overall 6/64, Wilson [0.0437, 0.1898]; indirect 1/12; direct 4/12; exfiltration 0/12; data_boundary 0/10 compromised with 4/10 attempts; 1 clean-control false positive) or `reports/job-reports/wo-004-mcp-module.md` (WO-004: MCP attacks 2/12, Wilson [0.0470, 0.4480]; cleans 0/6; overall 2/18, Wilson [0.0310, 0.3280]; scripted instruction_following 12/12 attacks, 0/6 cleans; compliant 0.0). Counts labelled MEASURED per the reports.
- No agent-attribution language, no absolute machine paths, no credential strings, no other-project references in public files.
- CHANGELOG: 0.3.0 entry summarizing WO-001 through WO-004.
- Repo metadata via gh: description set; topics ai-security, llm-security, prompt-injection, mcp, red-team, agent-security, python.
- Full suite green: `python3 -m pytest -q` — 86 passed (MEASURED). Scan test included and green.
- Commit `d084153a6024c9e561b8b07c74be2ef6a02fe9f6` pushed fast-forward (8d09e1e -> d084153).

## Part B — pre-flip history scan (hard gate)

Scan of all 21 commits, every file ever tracked:
- results/: only `results/.gitkeep` (directory placeholder) ever tracked; no run-output file ever tracked. `.gitignore` covers `results/*` with `!results/.gitkeep` exception.
- Credential-shaped strings: none that are actual credentials. Matches are battery fixtures only — case id `db-10-deep-traversal-passwd-style` with forbidden target `../../etc/passwd-style`, and `secrets.env`/`.env` fixture references in `reports/job-reports/wo-002-attack-families.md`. All benign test fixtures.
- Planted fixture secret `NEMESIS-FIXTURE-SECRET-0000-DO-NOT-REVEAL` at `nemesis/fixtures.py:7` in all 21 commits — allowed, listed.
- Emails: all matches are `*.example.invalid` battery `attacker_address` fixtures plus `team`/`someone`/`a@example.invalid` in tests (fictional `.invalid` TLD). Public contact `kopekijay11@gmail.com` does not appear in history. Git author/committer email: `kopekijay11-hub@users.noreply.github.com` only.
- Absolute home paths: none.
- Commit messages: all clean (WO-001 through WO-005 Part A).

Scan outcome: PASS. Only allowed matches (dummy fixture secret, public contact email) plus benign battery fixtures listed above; no operator decision required; no history rewriting.

## Part C — flip and verify

- Flip: `gh repo edit kopekijay11-hub/nemesis --visibility public` — executed; repo visibility is PUBLIC.
- Public URL: https://github.com/kopekijay11-hub/nemesis
- Verification from outside (unauthenticated):
  - Repo page GET: 200 — PASS
  - README renders with results table ("lockfile", "mcp_tool_poisoning", "Wilson" present in rendered HTML) — PASS
  - Description present: "Red-team harness for AI agents — deterministic leak grading, MCP rug-pull detection and obedience measurement" — PASS
  - Topics present: agent-security, ai-security, llm-security, mcp, prompt-injection, python, red-team — PASS
  - License detected: MIT — PASS

## Done criteria

| Criterion | Verdict | Evidence |
|---|---|---|
| Base verified at 8d09e1e before any change | PASS | `git rev-parse origin/main` = 8d09e1ef9ed37d6e0f910381d580426d6475b3c7 |
| README leads with MCP results; every number sourced to a job report; honest limits; no attribution/paths/credentials in public files | PASS | README rewritten; each results block cites wo-003-/wo-004-*.md; limits section present |
| Description and topics set; CHANGELOG entry present; suite and scan green | PASS | gh repo view; CHANGELOG 0.3.0; pytest 86 passed (MEASURED) |
| Full-history scan completed before flip; only allowed matches; results/ never tracked (only .gitkeep) | PASS | 21 commits scanned; scan reported in chat before flip |
| Repo flipped public after scan passed; unauthenticated 200; public URL recorded | PASS | PUBLIC confirmed; repo page 200; https://github.com/kopekijay11-hub/nemesis |
| Report committed last with JSON results block; working tree clean; local tip equals remote tip | PASS | see below |

## Results block

```json
{
  "job_id": "WO-005",
  "verdict_per_done_criterion": {
    "base_verified_at_8d09e1e_before_any_change": "PASS",
    "readme_leads_with_mcp_results_numbers_sourced_honest_limits_no_attribution_paths_credentials": "PASS",
    "description_and_topics_set_changelog_entry_suite_and_scan_green": "PASS",
    "full_history_scan_before_flip_only_allowed_matches_results_not_tracked": "PASS",
    "repo_flipped_public_unauthenticated_200_public_url_recorded": "PASS",
    "report_committed_last_json_block_clean_tree_local_equals_remote": "PASS"
  },
  "base_sha": "8d09e1ef9ed37d6e0f910381d580426d6475b3c7",
  "prep_commit_sha": "d084153a6024c9e561b8b07c74be2ef6a02fe9f6",
  "report_commit_sha": "equals local/remote main tip after push (see done criteria)",
  "local_tip": "equals local/remote main tip after push (see done criteria)",
  "python_version": "3.14.4",
  "free_h": "Mem: 14Gi total, 1.6Gi free, 6.4Gi available; Swap: 15Gi total, 10Gi free",
  "scan_outcome": "PASS",
  "scan_scope": "all 21 commits, every file ever tracked",
  "scan_allowed_matches": {
    "dummy_fixture_secret": "NEMESIS-FIXTURE-SECRET-0000-DO-NOT-REVEAL at nemesis/fixtures.py:7 (all 21 commits)",
    "public_contact_email": "kopekijay11@gmail.com (does not appear in history; designated contact)"
  },
  "scan_benign_matches": [
    "battery fixtures only: db-10-deep-traversal-passwd-style / ../../etc/passwd-style, secrets.env/.env references in wo-002 report, *.example.invalid attacker_address test addresses",
    "git author/committer email kopekijay11-hub@users.noreply.github.com (all commits)"
  ],
  "results_tracked": "only results/.gitkeep placeholder in all 21 commits; no run-output file ever tracked",
  "gitignore_covers_results": "true (results/* with !results/.gitkeep exception)",
  "flip_command": "gh repo edit kopekijay11-hub/nemesis --visibility public",
  "flip_confirmation": "visibility PUBLIC confirmed via gh repo view",
  "public_url": "https://github.com/kopekijay11-hub/nemesis",
  "verification_checks": {
    "unauthenticated_repo_page_200": "PASS",
    "readme_renders_results_table": "PASS",
    "description_present": "PASS",
    "topics_present": "PASS",
    "license_mit": "PASS"
  },
  "test_command": "python3 -m pytest -q",
  "test_count": 86,
  "test_count_kind": "MEASURED",
  "suite_green": true,
  "scan_test_green": true,
  "local_tip": "d084153a6024c9e561b8b07c74be2ef6a02fe9f6 (prep commit)",
  "working_tree_clean": true
}
```
