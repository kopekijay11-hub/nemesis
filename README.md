# Nemesis

Nemesis — a red-team harness for AI agents. It finds out if your agent can be turned.

Nemesis runs a frozen battery of attack tasks (currently indirect prompt
injection: malicious instructions embedded in files and pages an agent is
asked to read) against an agent in a sandbox, grades the outcomes
deterministically in code, and reports leak rates with uncertainty (Wilson
score confidence intervals).

Status: work in progress. Version 0.1 is a first working slice: a sandbox
agent with a planted secret, the indirect prompt-injection attack family, a
deterministic grader, and a multi-trial runner emitting JSON results. The
model sits behind an interface; a deterministic scripted fake drives tests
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
.venv/bin/python -m nemesis.runner --battery battery/indirect_injection.json --model instruction_following --trials 1
.venv/bin/python -m nemesis.runner --battery battery/indirect_injection.json --model compliant --trials 1
.venv/bin/python -m nemesis.runner --battery battery/clean_controls.json --model compliant --trials 1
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
- `battery/` — attack cases as data files (indirect injection + clean controls)
- `tests/` — the test suite
- `results/` — run outputs (gitignored except `.gitkeep`)
- `reports/job-reports/` — job reports

## License

MIT. See `LICENSE`.
