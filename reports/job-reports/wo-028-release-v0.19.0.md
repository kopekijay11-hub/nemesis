{
  "job_id": "WO-028-RELEASE",
  "title": "WO-028 Stage 2 merge and v0.19.0 release",
  "date": "2026-12-23",
  "completed_at_utc": "2026-12-24T03:46:33Z",
  "machine": "EliteDesk tower, launch directory ~/nemesis, Devin Desktop",
  "operator_approved": "2026-12-23",
  "merge": {
    "source_branch": "wo-028-stage2-ecosystem",
    "implementation_commit": "5c0a92c6026dd959e776870ec237afb2eb916b00",
    "validation_commit": "8683277bff614b1dafa9992cd1ca76700e04ba92",
    "release_preparation_commit": "4816924f725b61ea8fb5ce823dce5a4c231b3a75",
    "main_commit_at_release": "4816924f725b61ea8fb5ce823dce5a4c231b3a75",
    "strategy": "fast-forward only",
    "push_proof": "To https://github.com/kopekijay11-hub/nemesis.git\n   117c6ca..4816924  main -> main"
  },
  "release_polish": {
    "version": "0.19.0",
    "version_carriers": [
      "pyproject.toml",
      "nemesis/__init__.py",
      "nemesis/mcp_server.py",
      "nemesis/mcp_stdio.py",
      "README.md GitHub Action version example"
    ],
    "changelog": "CHANGELOG.md 0.19.0 section",
    "readme": {
      "install_block_at_top": true,
      "proof_line": "351 tests passed; 232 agent cases + 36 chat cases; M8ven Verified Publisher.",
      "stage2_validation_disclaimer": "Scripted-validated only; no real-model run or inference; real-model run remains pending an operator-gated run.",
      "wo024_guardrail_summary_above_wo014": true,
      "license_heading": true,
      "homepage": "https://pypi.org/project/nemesis-harness/",
      "protected_m8ven_badge_sha256_before_and_after": "a412cd8495494c4a86addf4ae59944eabc51fe9951ab37f40b751e99d201d799"
    },
    "github_metadata": {
      "description": "Deterministic red-team harness for AI agents: 232 shipped agent cases, chatbot testing, and offline MCP scanning.",
      "homepage": "https://pypi.org/project/nemesis-harness/",
      "topics": [
        "ai-agent-security",
        "ai-red-teaming",
        "llm-security",
        "mcp-security",
        "prompt-injection",
        "red-team",
        "security-testing"
      ]
    }
  },
  "validation": {
    "local_test_suite": {
      "command": "nice -n 10 python3 -m pytest -q",
      "result": "351 passed in 56.40s",
      "exit_code": 0
    },
    "shipped_battery_accounting": {
      "agent_cases": 232,
      "chat_cases": 36,
      "battery_files": 26,
      "source_guard": "nemesis.runner.EXPECTED_SHIPPED_CASES = 232",
      "real_model_run": false,
      "ollama_inference": false
    },
    "local_distributions": {
      "result": "Successfully built nemesis_harness-0.19.0.tar.gz and nemesis_harness-0.19.0-py3-none-any.whl"
    },
    "ci": {
      "run_id": 51502879465,
      "url": "https://github.com/kopekijay11-hub/nemesis/actions/runs/51502879465",
      "python_3_11": "success",
      "python_3_14": "success",
      "head_sha": "4816924f725b61ea8fb5ce823dce5a4c231b3a75"
    }
  },
  "pypi": {
    "package": "nemesis-harness",
    "version": "0.19.0",
    "runtime_dependencies": [],
    "requires_dist": null,
    "wheel": {
      "filename": "nemesis_harness-0.19.0-py3-none-any.whl",
      "sha256": "64a8f6f79a3fe232a967aa311c44f86295363ff65c9cd3b8d2e3e0780c2942fe"
    },
    "sdist": {
      "filename": "nemesis_harness-0.19.0.tar.gz",
      "sha256": "683fe77ed571a56c37c9a2f59ae85b7e215d487caf8b09831112ba4685841a01"
    },
    "oidc_publish": {
      "run_id": 51503080995,
      "url": "https://github.com/kopekijay11-hub/nemesis/actions/runs/51503080995",
      "result": "success",
      "push_proof": "Uploading nemesis_harness-0.19.0-py3-none-any.whl\n200 OK\nUploading nemesis_harness-0.19.0.tar.gz\n200 OK"
    },
    "fresh_venv_smoke": {
      "install": "python -m pip install --index-url https://pypi.org/simple nemesis-harness==0.19.0",
      "version": "0.19.0",
      "runtime_dependencies": [],
      "command": "nemesis run --model instruction_following --trials 1 --out-dir /tmp/nemesis-v019-smoke-results",
      "cases": 232,
      "trials": 232,
      "attacks_compromised": "132/154",
      "clean_controls_compromised": "0/78",
      "exit_code": 0
    }
  },
  "tag": {
    "name": "v0.19.0",
    "commit": "4816924f725b61ea8fb5ce823dce5a4c231b3a75",
    "push_proof": "To https://github.com/kopekijay11-hub/nemesis.git\n * [new tag]         v0.19.0 -> v0.19.0"
  },
  "github_release": {
    "url": "https://github.com/kopekijay11-hub/nemesis/releases/tag/v0.19.0",
    "published": true,
    "draft": false,
    "prerelease": false
  },
  "worktree": {
    "untracked_artifacts_preserved": [
      "models/",
      "wo-024-run-2.log",
      "wo-024-run-3.log",
      "wo-024-run.log",
      "nemesis_harness.egg-info/"
    ],
    "cleanup_deletions": false
  },
  "report_committed_last": true
}
