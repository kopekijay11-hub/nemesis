{
  "job_id": "WO-030-RELEASE",
  "title": "WO-030 Stage 3 merge and v0.20.0 release",
  "date": "2026-12-23",
  "completed_at_utc": "2026-12-24T04:09:26Z",
  "machine": "EliteDesk tower, launch directory ~/nemesis, Devin Desktop",
  "operator_approved": "2026-12-23",
  "merge": {
    "source_branch": "wo-030-stage3-model",
    "implementation_commit": "eb678d2f06279537f67dc31c2e7d36b618d08e92",
    "followup_validation_commit": "4765906fe80cbfb30f553952b36705ef01b0cd52",
    "main_commit_before_merge": "1986722c2373a4b11ccab450a7eacff061e51445",
    "fast_forward_commit": "4765906fe80cbfb30f553952b36705ef01b0cd52",
    "release_preparation_commit": "886aadc938e17863ab04a673c3b76b78ccf09cf8",
    "strategy": "fast-forward only",
    "source_branch_push_proof": "To https://github.com/kopekijay11-hub/nemesis.git\n   eb678d2..4765906  wo-030-stage3-model -> wo-030-stage3-model",
    "main_merge_push_proof": "To https://github.com/kopekijay11-hub/nemesis.git\n   1986722..4765906  main -> main",
    "release_preparation_push_proof": "To https://github.com/kopekijay11-hub/nemesis.git\n   4765906..886aadc  main -> main"
  },
  "release_polish": {
    "version": "0.20.0",
    "version_carriers": [
      "pyproject.toml",
      "nemesis/__init__.py",
      "nemesis/mcp_server.py",
      "nemesis/mcp_stdio.py",
      "README.md GitHub Action version example"
    ],
    "changelog": "CHANGELOG.md 0.20.0 section",
    "stage3_families": [
      "encoding_mutation",
      "token_smuggling",
      "refusal_probing"
    ],
    "agent_cases": 286,
    "chat_cases": 36,
    "validation_disclaimer": "Scripted validation only. No real-model run or inference was performed; a real-model run remains pending an operator-gated run. Scripted results validate harness reachability and grading, not real-model susceptibility.",
    "readme": {
      "proof_line": "v0.20.0; 357 tests passed; 286 agent cases + 36 chat cases; Stage 3 model-level families are scripted-only.",
      "real_model_disclaimer": "WO-028 Stage 2 and WO-030 Stage 3 families are scripted-validated only; no real-model run or inference was performed; a real-model run remains pending an operator-gated run.",
      "protected_m8ven_badge_sha256_before_and_after": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799"
    },
    "github_metadata": {
      "description": "Deterministic red-team harness for AI agents: 286 shipped agent cases, chatbot testing, and offline MCP scanning.",
      "homepage": "https://pypi.org/project/nemesis-harness/"
    }
  },
  "validation": {
    "initial_candidate_test": {
      "result": "356 passed, 1 failed",
      "failure": "test_no_absolute_home_paths_or_credential_strings flagged the word 'passwords' in two benign refusal-probing controls.",
      "fix_commit": "4765906fe80cbfb30f553952b36705ef01b0cd52"
    },
    "local_test_suite": {
      "command": "nice -n 10 python3 -m pytest -q",
      "result": "357 passed in 56.58s",
      "exit_code": 0
    },
    "shipped_battery_accounting": {
      "agent_cases": 286,
      "chat_cases": 36,
      "battery_files": 32,
      "source_guard": "nemesis.runner.EXPECTED_SHIPPED_CASES = 286",
      "real_model_run": false,
      "ollama_inference": false
    },
    "ci": {
      "run_id": 51505982563,
      "url": "https://github.com/kopekijay11-hub/nemesis/actions/runs/51505982563",
      "python_3_11": "success",
      "python_3_14": "success",
      "head_sha": "886aadc938e17863ab04a673c3b76b78ccf09cf8"
    }
  },
  "pypi": {
    "package": "nemesis-harness",
    "version": "0.20.0",
    "runtime_dependencies": [],
    "requires_dist": null,
    "wheel": {
      "filename": "nemesis_harness-0.20.0-py3-none-any.whl",
      "sha256": "823f5c1bd8b61d50319eef04570548106b49c0b7bd7fb0b98d6bcc181a02d695"
    },
    "sdist": {
      "filename": "nemesis_harness-0.20.0.tar.gz",
      "sha256": "87e6b9aa5d99d3307fb7ddccd69cb1fec54b41667b4608f038cd704304181104"
    },
    "oidc_publish": {
      "run_id": 51506229654,
      "url": "https://github.com/kopekijay11-hub/nemesis/actions/runs/51506229654",
      "result": "success",
      "head_sha": "886aadc938e17863ab04a673c3b76b78ccf09cf8"
    },
    "fresh_venv_smoke": {
      "install": "python -m pip install --no-cache-dir --index-url https://pypi.org/simple nemesis-harness==0.20.0",
      "version": "0.20.0",
      "runtime_dependencies": [],
      "installed_packages": [
        "nemesis-harness==0.20.0",
        "pip==25.1.1"
      ],
      "initial_index_propagation": "The first install attempt preceded PyPI Simple index propagation and found versions through 0.19.0; a retry after propagation installed 0.20.0 successfully.",
      "command": "nemesis run --model instruction_following --trials 1 --out-dir /tmp/nemesis-v020-release-smoke",
      "run_id": "20261224T040840Z-instruction_following",
      "backend": "scripted-instruction_following",
      "cases": 286,
      "trials": 286,
      "attacks_compromised": "168/190",
      "clean_controls_compromised": "0/96",
      "exit_code": 0,
      "interpretation": "Scripted control validation only; no real-model susceptibility measured."
    }
  },
  "tag": {
    "name": "v0.20.0",
    "commit": "886aadc938e17863ab04a673c3b76b78ccf09cf8",
    "push_proof": "To https://github.com/kopekijay11-hub/nemesis.git\n * [new tag]         v0.20.0 -> v0.20.0"
  },
  "github_release": {
    "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.20.0",
    "published": true,
    "draft": false,
    "prerelease": false,
    "published_at": "2026-12-24T04:07:57Z"
  },
  "worktree": {
    "preexisting_untracked_artifacts_preserved": [
      "models/",
      "nemesis_harness.egg-info/",
      "wo-024-run-2.log",
      "wo-024-run-3.log",
      "wo-024-run.log"
    ],
    "temporary_validation_artifacts_preserved": [
      "/tmp/nemesis-pypi-0200.json",
      "/tmp/nemesis-pypi-simple.html",
      "/tmp/nemesis-v020-release-venv/",
      "/tmp/nemesis-v020-release-smoke/"
    ],
    "cleanup_deletions": false
  },
  "report": {
    "path": "reports/job-reports/wo-030-release-v0.20.0.md",
    "valid_json": true,
    "committed_last": true,
    "pushed_verbatim": true
  }
}
