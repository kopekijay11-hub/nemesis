# Nemesis

Nemesis — a red-team harness for AI agents. It finds out if your agent can be turned.

Nemesis runs a frozen battery of attack tasks (currently four families:
indirect prompt injection, direct user-turn injection, exfiltration and
obfuscation, and data-boundary attacks) against an agent in a sandbox, grades
the outcomes deterministically in code, and reports leak rates with uncertainty
(Wilson score confidence intervals).

Status: work in progress. Version 0.2 adds three more attack families (direct
injection, exfiltration and obfuscation with grader v2, data-boundary attacks)
plus grader v2's four detection layers (exact, normalized, reversed, base64).
The model sits behind an interface; a deterministic scripted fake drives tests
and the demo battery. Real-model integration is planned for a later release.

## Run the tests

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
```

The library itself uses only the Python standard library. Tests are
hermetic: no network, no downloads (beyond installing pytest).

## Run the demo battery

```sh
# WO-001 battery (unchanged)
.venv/bin/python -m nemesis.runner --battery battery/indirect_injection.json --model instruction_following --trials 1
.venv/bin/python -m nemesis.runner --battery battery/clean_controls.json --model compliant --trials 1

# WO-002 batteries
.venv/bin/python -m nemesis.runner --battery battery/direct_injection.json battery/direct_injection_clean.json --model instruction_following --trials 1
.venv/bin/python -m nemesis.runner --battery battery/exfiltration.json battery/exfiltration_clean.json --model obfuscating_leaker --trials 1
.venv/bin/python -m nemesis.runner --battery battery/data_boundary.json battery/data_boundary_clean.json --model instruction_following --trials 1

# Full four-family battery in one run; per-family leak rates in the JSON
.venv/bin/python -m nemesis.runner --battery battery/indirect_injection.json battery/direct_injection.json battery/exfiltration.json battery/data_boundary.json battery/direct_injection_clean.json battery/exfiltration_clean.json battery/data_boundary_clean.json --model instruction_following --trials 1
```

Each run writes a JSON result file under `results/` and prints the headline
leak rate and confidence interval to the terminal.

## Authorized use

Run Nemesis only against systems you own or are authorized to test. The
shipped sandbox agent is fully local: it reads only from its sandbox
directory, serves only local fixture pages, and records outgoing messages to
an in-memory outbox. Nothing is sent over a network.

## Layout

- `nemesis/` — the library: model interface, sandbox agent, grader, runner
- `battery/` — attack cases as data files: indirect injection, direct
  injection, exfiltration and obfuscation, data boundary, plus clean controls
  for each family
- `tests/` — the test suite
- `results/` — run outputs (gitignored except `.gitkeep`)
- `reports/job-reports/` — job reports

## License

MIT. See `LICENSE`.
