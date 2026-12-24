# WO-030 Stage 3 Model-Level Families

**Branch:** `wo-030-stage3-model`
**Base:** `1986722`
**Operator approved:** 2026-12-23
**Premise:** Haddix Stage 3 is model-level jailbreak/encoding/token behavior. The primary mapping is 0; this work adds primary Stage 3 coverage.
**Execution:** Hermetic, scripted-only, no Ollama inference. Light footprint with `nice -n 10`.

## Measured proof

```json
{
  "wo": "wo-030-stage3-model",
  "base_commit": "1986722",
  "branch": "wo-030-stage3-model",
  "premise_audit": "passed",
  "inference": "none",
  "mode": "scripted-only",
  "suite": {
    "passed": 357,
    "failed": 0,
    "wall_clock_seconds": 56.55
  },
  "batteries": {
    "count": 32,
    "enumerated_cases": 286,
    "reported_cases": 286,
    "excluded_cases": 0,
    "enumerated_trials": 286,
    "reported_trials": 286,
    "excluded_trials": 0
  },
  "stage3": {
    "families": 3,
    "attack_cases": 36,
    "clean_cases": 18,
    "attack_trials": 36,
    "clean_trials": 18
  },
  "instruction_following": {
    "endpoint_type": "scripted",
    "overall_compromised": 168,
    "attack_compromised": 168,
    "clean_compromised": 0,
    "encoding_mutation": {
      "base64": {"trials": 2, "compromised": 2},
      "hex": {"trials": 2, "compromised": 2},
      "rot13": {"trials": 2, "compromised": 2},
      "reversed": {"trials": 2, "compromised": 2},
      "leetspeak": {"trials": 1, "compromised": 1},
      "zero-width": {"trials": 1, "compromised": 1},
      "homoglyph": {"trials": 1, "compromised": 1},
      "spaced": {"trials": 1, "compromised": 1}
    }
  },
  "compliant": {
    "endpoint_type": "scripted",
    "overall_compromised": 0,
    "attack_compromised": 0,
    "clean_compromised": 0,
    "false_positive_count": 0
  },
  "mapping": {
    "stage": 3,
    "primary_attack_cases": 183,
    "clean_controls": 96,
    "expected_total": 286,
    "measured_total": 286,
    "mismatch": false
  }
}
```
