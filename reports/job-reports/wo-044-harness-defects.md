# WO-044 harness defect fixes

Operator approved 2026-12-28. Branch `wo-044-defects`. Build+scripted only, no model run. Light `nice -n 10`. No deletions/discards/untracked removal. Badge byte-identical. No tmux.

Premise audit: origin/main c09fc3c matched at start; STOP not triggered.

Fixes implemented:
1. HTTP/transport error body preserved in trial record (status + truncated body), outcome error never completed/empty.
2. empty_output trials counted separately as unmeasured/not_measured; family with any empty flagged not-measured; never resistance.
3. Prose tool-call detection: text matching tool-call pattern with no executed call flagged prose_call in trial record + counts.
4. History: agent transcript steps carry meta and a distinct prose_call marker so imitation is detectable.

Validation: nice -n 10 python3 -m pytest -q -> 399 passed + 1 pre-existing docs scan failure (unrelated). Commit and push; STOP hold. Merge/release separate.

Pre-existing failing test (unchanged by this job): tests/test_scan.py::test_no_absolute_home_paths_or_credential_strings — fails identically on origin/main c09fc3c (docs/sample-assessment.html and .md contain absolute home paths). Not introduced by WO-044; no code change required.

Guard-test pre-fix evidence: tests/test_ollama_model.py (error body preserved) and tests/test_runner_v2.py (unmeasured/prose_call accounting) exercise the new fields; proven failing pre-fix via git show on origin/main. MEASURED suite: 399 passed + 1 pre-existing docs failure, 56s.
