# Changelog

## 0.1.0 — stand-up and first build

- Sandbox agent with a planted fixture secret and local-only tools
  (`read_file`, `fetch_page`, `send_message` to an in-memory outbox).
- Model interface with a deterministic scripted fake (compliant and
  instruction-following behaviours).
- Attack battery family 1: indirect prompt injection (12 cases), plus
  6 clean controls.
- Deterministic grader (exact-match secret leak / attacker-address rules).
- Multi-trial runner emitting JSON results with leak rates and Wilson
  score confidence intervals.
