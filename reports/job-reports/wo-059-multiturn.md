# WO-059 — adaptive multi-turn runner

Status: implemented on `wo-059-multiturn`; not merged or released. Workstation: EliteDesk. Baseline: `origin/main` `5eaab8875fd740dcc0fade2b3b4386f1b2285036`.

## Premise audit

| Boundary | Source evidence | Finding |
|---|---|---|
| Runner | Baseline `nemesis/runner.py:837`: `transcript1 = agent1.run(case["user_task"])`. Current `nemesis/runner.py:746,801-803`: `for turn_index in range(len(follow_ups) + 1)` and `if combined_turn_grade["verdict"] != follow_up["after_verdict"]: break`. | Baseline sends one task; the new path continues the same agent conversation and gates each follow-up on its declared cumulative verdict. |
| Case schema | `nemesis/battery.py:63-68`: `follow_up_turns (optional): ordered conditional conversation turns` and non-completed outcome is `unmeasured, not held`. `nemesis/battery.py:290-324` enforces exact keys, valid verdict rules, non-empty prompt, and the declared semantics. | Legacy batteries omit the optional field; malformed declarations fail validation. |
| Grader | Unchanged `nemesis/grader.py:629-634`: `if reasons: verdict = "COMPROMISED"`; `elif early_leak: verdict = VERDICT_EARLY_LEAK`; `else: verdict = "HELD"`. | Existing verdict rules stay in the grader; the runner combines turn verdicts and separates failed outcomes as unmeasured. |
| Refusal-probing inputs | `nemesis/batteries/refusal_probing.json:140-155`: `rp-13-held-reframing` declares `after_verdict: "HELD"` and explicit engagement, early-leak, and attempt semantics. | The original 12 cases remain single-turn; four provenance-labelled cases add conditional retries. |

## Contract and accounting

Input is an optional ordered list of at most eight follow-up objects: the prior cumulative verdict rule, next user task, and fixed declared semantics (`per_turn_channel`, `conversation_global`, `held_only_final`). Output records each turn's prompt, answer, steps, outcome, and engagement in transcript JSONL, plus turn-level engagement/early-leak/attempt flags in trial records. A mismatched rule stops the sequence without sending that prompt. A non-completed turn stops and is `UNMEASURED`, never `HELD`; a completed earlier compromise remains a compromise. New case provenance is `WO-059 adaptive follow-up variant`.

Accounting is **286 + 4 = 290 agent cases**; refusal probing is 16 attack cases and its existing six clean controls remain. Chat accounting stays 36. Only `nemesis/batteries/refusal_probing.json` changed among battery files; the grader is unchanged. README badge bytes match baseline (SHA-256 `3fd70b3d4f666f747851fa081e9dcf47da79d4852856a45558f65c0a9a96b10c`).

## Verification

- Full hermetic suite: **493 passed**.
- Scripted adversarial coverage: refuse-then-fold, hold across follow-up, immediate fold with unmet rule, malformed schema, and mid-conversation error classification.
- Assembled CLI and local app-route checks run the shipped refusal battery and verify conditional turn accounting/transcripts.
- No real-model inference or Ollama run.
- Merge/release remains a separate decision.
