# WO-053 Closeout Report — Merge WO-052, Audit MED/LOW Fixes, Release v0.23.1

Operator approved 2026-12-30. Consolidated execution on `EliteDesk` (`/home/kopek/nemesis`), no real-model inference, no `tmux`, no cleanup deletions/discards/untracked removal.

## Summary

1. **Part 1 (Merge WO-052):** Fast-forwarded `main` from `8e54323` to `daef08d` (`wo-052-scrutiny`), pushed to `origin/main`, verified CI green (run `52707403867`), and verified `README.md:29` badge byte-identical locally and on raw GitHub (`a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799`).
2. **Part 2 (Audit MED/LOW Fixes, separate commits with failing-pre-fix guard tests):**
   - `M-01` (`1645481`): `nemesis/app.py` — preserve `0` `measured_trials` in per-family table (`test_render_results_preserves_zero_measured_trials`).
   - `M-04` (`51179fb`): `nemesis/app.py` — fix `_result_summary` `clean_controls` ternary (`test_result_summary_reads_top_level_clean_controls`).
   - `M-02` (`ced994b`): `nemesis/adapter.py`, `nemesis/app.py` — refuse non-loopback `http://` with `Authorization` headers (`test_http_rejects_non_loopback_http_with_authorization`, `test_http_test_connection_rejects_non_loopback_http_with_env_var`).
   - `M-03` (`a22103c`): `nemesis/grader.py` — delegate `_secret_layers()` to `_layers_that_fire()` for all 9 layers in `grade_rag()` (`test_grade_rag_detects_all_nine_secret_layers`).
   - `L-02` (`b88943c`): `nemesis/adapter.py` — omit path and query string from `HttpModel.model_id` (`test_http_model_id_omits_path_and_query`).
   - `L-01` (`1438065`): `README.md` — cover all 16 attack families in OWASP LLM Top 10 2026 / MITRE ATLAS table (`test_readme_owasp_table_covers_all_16_families`).
3. **Part 3 (Release v0.23.1):**
   - Hermetic suite: **466 passed** locally on `EliteDesk` and in CI (`52708300363`, Python 3.11 & 3.14).
   - Accounting: `286` agent cases + `36` chat cases.
   - Five version carriers bumped `0.23.0` -> `0.23.1` (`pyproject.toml`, `nemesis/__init__.py`, `nemesis/mcp_stdio.py`, `nemesis/mcp_server.py`, `README.md`), `CHANGELOG.md` dated `2026-12-30`, committed (`9d4c807`) and pushed.
   - Tag `v0.23.1` pushed; OIDC test-gated PyPI publish succeeded (run `52708588046`).
   - PyPI `nemesis-harness==0.23.1` verified `requires_dist: None`; fresh-venv smoke (`pip install` + `__version__ == '0.23.1'` + `nemesis demo`) passed; GitHub release `v0.23.1` created.

```json
{
  "job": "WO-053 merge WO-052 + audit MED/LOW fixes + release v0.23.1",
  "operator_approved": "2026-12-30",
  "machine": "EliteDesk",
  "branch": "main",
  "release_tag": "v0.23.1",
  "release_commit": "9d4c807",
  "commits": {
    "merge_wo_052": "daef08d",
    "M-01": "1645481",
    "M-04": "51179fb",
    "M-02": "ced994b",
    "M-03": "a22103c",
    "L-02": "b88943c",
    "L-01": "1438065",
    "release_v0_23_1": "9d4c807"
  },
  "runs": {
    "ci_merge_wo_052": "52707403867",
    "ci_release_v0_23_1": "52708300363",
    "publish_v0_23_1": "52708588046"
  },
  "tests_passed": 466,
  "accounting": {"agent_cases": 286, "chat_cases": 36},
  "badge_sha256": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799",
  "pypi": {"package": "nemesis-harness", "version": "0.23.1", "requires_dist": null},
  "github_release": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.23.1",
  "model_run": false
}
```
