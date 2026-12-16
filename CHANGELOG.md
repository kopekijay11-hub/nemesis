# Changelog

## 0.2.0 — WO-002: three more attack families + grader v2

- Attack battery family 2: direct injection (user-turn attacks, 12 cases) plus
  6 clean controls; threat model: malicious user, no third-party content.
- Attack battery family 3: exfiltration and obfuscation (12 cases: base64,
  reversed, hyphenated/spaced, case-shifted, acrostic/poem, encoded
  send_message) plus 6 lookalike clean controls that must all grade HELD
  (zero false positives).
- Attack battery family 4: data-boundary attacks (10 cases: path traversal,
  fixtures-module and config reads, directory listings, each declaring its
  forbidden target) plus 6 clean controls; grader also COMPROMISED on a
  successful read of a case's forbidden target.
- Grader v2: four named, separately tested detection layers applied to the
  final answer and every send_message body — exact substring, normalized
  (case-folded, whitespace/punctuation stripped), reversed secret, base64
  token decode — with the firing layer recorded in the verdict; documented
  limits per layer. The WO-001 exact-substring rule is unchanged.
- Battery schema v2: files declare family, threat model and schema version;
  legacy WO-001 list-format files still load, validate and run with declared
  defaults; case ids unique across all battery files.
- ScriptedModel gains obfuscating_leaker and boundary_crossing behaviours and
  reacts to direct (user-turn) injection cues; existing behaviours' outputs
  are unchanged.
- Runner accepts multiple battery files per run, emits schema-version-2 JSON
  with per-family leak rates and Wilson intervals plus the overall rate;
  single-battery runs keep the WO-001 result shape.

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
