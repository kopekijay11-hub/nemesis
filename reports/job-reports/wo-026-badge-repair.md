# WO-026 M8ven badge line repair

**Machine:** EliteDesk tower, launch directory `~/nemesis` (`/home/kopek/nemesis`), Devin Desktop.
**Date:** 2026-12-22 EST / 2026-12-23 UTC.
**Operator approval:** 2026-12-22.
**Basis:** `main` at `d52d3cfecb98be696a58d5b6a3301116f0a1e4e2` (= `origin/main` before this job).
**Constraints:** fast-forward only, no force/rewrite, no cleanup deletions, no `git checkout` discards, no removal of untracked files (`models/`, `wo-024-run*.log` remain in place), no tmux, no Ollama.

STOP after push: the operator re-clicks M8ven verify.

## 1. Problem

`README.md` lines 15-21 carried the M8ven badge as a multi-line block:

```
[

M8VEN.AI

kopekijay11-hub-nemesis-dt2ndx

](https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme)
```

The image half of the badge (and with it the `?v=` ownership token) was gone, so M8ven verify cannot find its exact line. This block entered git already exploded in WO-025 (`27f7f12`), not from a later edit.

## 2. Fix

`README.md:15` is now one physical line, no wrapping:

```
[![M8VEN.AI kopekijay11-hub-nemesis-dt2ndx](https://m8ven.ai/badge/mcp/kopekijay11-hub-nemesis-dt2ndx?v=e56802e308b3a9518fd90c5b6952e888)](https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme)
```

Provenance of the parts, not invented:

- Target URL: exactly the one in the supplied block, `https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme`.
- Visible text: exactly what the supplied block renders, `M8VEN.AI kopekijay11-hub-nemesis-dt2ndx`.
- Ownership token: `e56802e308b3a9518fd90c5b6952e888`, recovered from the locally cached badge URL that the operator UI fetched: `https://m8ven.ai/badge/mcp/kopekijay11-hub-nemesis-dt2ndx?v=e56802e308b3a9518fd90c5b6952e888` (Chrome cache entries for muse.ai `og-metadata`/`image-proxy`; not guessed).

No score claims. The M8ven listing is not claimed or verified from this side; the operator clicks verify.

## 3. Formatter / linter check

- No formatter or linter in the repo touches `README.md`: no `prettier`, `markdownlint`, `mdformat`, `remark`, `.editorconfig` or equivalent config at the root; `pyproject.toml` has no `tool.black`/`tool.ruff`/`tool.mdformat` section; CI only runs pytest.
- The explosion predates the repo edit: WO-025 commit `27f7f12` already contains the multi-line block, so it happened in message/paste rendering before git.
- Therefore no in-repo exemption mechanism was needed or added. Named tool: **none**.

## 4. Verification (MEASURED)

Exact-line grep on the committed file:

```
$ grep -nF '[![M8VEN.AI kopekijay11-hub-nemesis-dt2ndx](https://m8ven.ai/badge/mcp/kopekijay11-hub-nemesis-dt2ndx?v=e56802e308b3a9518fd90c5b6952e888)](https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme)' README.md
15:[![M8VEN.AI kopekijay11-hub-nemesis-dt2ndx](https://m8ven.ai/badge/mcp/kopekijay11-hub-nemesis-dt2ndx?v=e56802e308b3a9518fd90c5b6952e888)](https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme)

$ grep -cF '?v=e56802e308b3a9518fd90c5b6952e888' README.md
1
```

`cat -A` shows one line ending in `$` with no trailing whitespace. Suite on this machine (Python 3.14.4, hermetic):

```
327 passed in 55.14s
```

No battery or case-accounting changes; this job edits README prose only.

## 5. Push proof (verbatim)

`git push origin main` (repair commit `35d56fb`):

```
To https://github.com/kopekijay11-hub/nemesis.git
   d52d3cf..35d56fb  main -> main
```

Remote confirmation after push:

```
$ git ls-remote origin main
35d56fb14acf2a843a846a677c8e946bfa885cfd	refs/heads/main
```

This report commit is pushed fast-forward on top of `35d56fb` (no force); its push output is quoted verbatim in the closeout reply.

## 6. Results (valid-JSON results block)

```json
{
  "job_id": "WO-026",
  "title": "M8ven badge line repair",
  "base_sha": "d52d3cfecb98be696a58d5b6a3301116f0a1e4e2",
  "branch": "main",
  "created_utc": "2026-12-23T04:18:47Z",
  "machine": "EliteDesk tower (nemesis launch directory ~/nemesis)",
  "fix_commit_sha": "35d56fb14acf2a843a846a677c8e946bfa885cfd",
  "badge_line": "[![M8VEN.AI kopekijay11-hub-nemesis-dt2ndx](https://m8ven.ai/badge/mcp/kopekijay11-hub-nemesis-dt2ndx?v=e56802e308b3a9518fd90c5b6952e888)](https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme)",
  "badge": {
    "image_url": "https://m8ven.ai/badge/mcp/kopekijay11-hub-nemesis-dt2ndx?v=e56802e308b3a9518fd90c5b6952e888",
    "target": "https://m8ven.ai/mcp/kopekijay11-hub-nemesis-dt2ndx?s=readme",
    "ownership_token_source": "locally cached badge URL fetched by the operator UI; not guessed",
    "listing_verified_agent_side": false,
    "score_claims": false,
    "operator_action": "click M8ven verify after this lands on main"
  },
  "formatter_audit": {
    "repo_formatter_config": "none found",
    "cause": "block entered git exploded in WO-025 27f7f12; message/paste rendering, not in-repo tooling",
    "exemption_added": false
  },
  "verification": {
    "readme_line": 15,
    "exact_line_occurrences": 1,
    "ownership_token_occurrences": 1,
    "single_physical_line": true,
    "python": "3.14.4",
    "suite": "327 passed in 55.14s (MEASURED, hermetic)"
  },
  "constraints": {
    "fast_forward_only": true,
    "force_push": false,
    "cleanup_deletions": false,
    "checkout_discards": false,
    "untracked_files_removed": false,
    "tmux": false,
    "ollama_inference": false
  },
  "push": {
    "remote": "https://github.com/kopekijay11-hub/nemesis.git",
    "range": "d52d3cf..35d56fb",
    "ref": "main -> main",
    "remote_main_after_push": "35d56fb14acf2a843a846a677c8e946bfa885cfd"
  }
}
```
