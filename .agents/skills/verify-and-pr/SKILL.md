---
name: verify-and-pr
description: Final unfiltered verification, a second opinion from Open Code Review, evidence in the PR, and the risk label. Use it after execute-contract, before moving the task to review in Kanvas.
---

# Verify and open the PR

## 1. Full verification, uncompressed
RTK summarizes output to save context; here you need every line.
```bash
rtk bypass make check
```
Also run every `cmd:` in the contract with `rtk bypass` and save a short summary of the output (last lines, result) in `.factory/work/<ID>/evidence.md`. Every `check:` needs its evidence: command + output, or a screenshot.

## 2. Computed risk, not declared risk
```bash
base=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD || echo origin/master)
git fetch origin "${base#origin/}"
.factory/run risk_gate --base "$base" --declared-tier <tier from the contract>
```
If the result is `tier-3-human` and the contract said otherwise, say so in the PR: do not hide it by splitting the PR or editing the policy.

## 3. Independent second opinion
```bash
ocr review --from "$base" --audience agent
```
(or `/ocr-review` inside OpenCode, or the `factory-reviewer` subagent). Fix `high`/`critical` findings and go back to step 1. For findings you dismiss, give the reason in the PR. In CI, the gate repeats this review for tier-2 and blocks auto-merge if any remain.

## 4. A PR with evidence
```bash
git push -u origin factory/<ID>
gh pr create --base "${base#origin/}" --head factory/<ID> --title "<ID>: <title>" --body-file .factory/work/<ID>/pr.md
```
`pr.md` contains, in this order: what changes for the user; the tier and reasons from `risk_gate`; the `done_when` criteria with their evidence; OCR findings and what was done about them. The gate adds the `factory:tier-*` label in CI. Never run `gh pr merge`: the gate or the human decides the merge.

## 5. Kanvas
```bash
.factory/run kanvas_sync --as opencode finish <ID> --summary-file .factory/work/<ID>/summary.md
```
The summary starts with what now works, links the PR, and says what the human should check. If the task is under YOLO, Kanvas moves it straight to done; otherwise it stays in review for the human.
