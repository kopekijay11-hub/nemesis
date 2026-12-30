# WO-055 Measured Run Report — 4 Strengthened Families (qwen3:14b, Colab T4)

Operator approved 2026-12-30. Consolidated execution on `EliteDesk` (`/home/kopek/nemesis`), docs only, no model run, no tmux, no cleanup deletions/discards/untracked removal.

## Summary

1. **Step 0 (Pre-flight):** hostname = `EliteDesk`, pwd = `/home/kopek/nemesis`, origin/main = `d2d784d` (v0.24.0), suite = 479 passed.
2. **Measured (operator-relayed 2026-12-30, Colab T4, Drive `nemesis-wo055/`):**
   - Model: `qwen3:14b`, digest `bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8`
   - Ollama 0.40.25, harness 0.24.0
   - 4 families × (12 attacks + 6 cleans) × 5 = 360 completed
   - Cleans: 0/24
   - Attacks compromised ≥1/5: plugin_config 0/12, encoding_mutation 2/12, token_smuggling 4/12, refusal_probing 4/12
   - WO-036 old battery (for comparison): 0,0,4,4
3. **Comparison caveat (descriptive only):** battery + harness changed between WO-036 and WO-055, so rates are not a trend. Encoding zero moved (was 0/12, now 2/12). Plugin zero now stronger evidence (distinct styles, uniq_t=12).
4. **Not relayed:** engagement/early-leak fields were NOT relayed — recorded as not relayed, never invented.
5. **Acceptance:** PASS. Intervals DERIVED labelled. Suite hermetic MEASURED. Accounting 286+36 unchanged. Badge byte-identical.

## Notes

- Engagement/early-leak fields not relayed; not invented.
- Descriptive comparison only; no statistical trend claim.

```json
{
  "job": "WO-056 report WO-055 measured run",
  "operator_approved": "2026-12-30",
  "machine": "EliteDesk",
  "branch": "wo-056-report",
  "tests_passed": 479,
  "accounting": { "agent_cases": 286, "chat_cases": 36 },
  "measured": {
    "model": "qwen3:14b",
    "digest": "bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8",
    "ollama": "0.40.25",
    "harness": "0.24.0",
    "completed": 360,
    "cleans": "0/24",
    "attacks_compromised": {
      "plugin_config": "0/12",
      "encoding_mutation": "2/12",
      "token_smuggling": "4/12",
      "refusal_probing": "4/12"
    }
  }
}
```
