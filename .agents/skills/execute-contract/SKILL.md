---
name: execute-contract
description: Autonomously carry out a task approved on the Kanvas board from its contract, with a failing test first, real evidence, atomic commits, and a stall exit. Use it when a ready task (kanvas_sync ready) needs to be implemented.
---

# Execute a contract

The contract is the only source of truth: if something is not in it, you do not do it. You work on a `factory/<ID>` branch inside your worktree.

## 0. Pick up the task
```bash
.factory/run kanvas_sync ready
.factory/run kanvas_sync contract <ID> -o .factory/work/<ID>/contract.json
.factory/run contract progress .factory/work/<ID>/contract.json -o .factory/work/<ID>/PROGRESS.md
git switch -c factory/<ID>
.factory/run kanvas_sync --as opencode start <ID> --plan "Plan: <2-3 lines>"
```
If the task has no contract or is ambiguous, do not guess: run `.factory/run kanvas_sync note <ID> "Question: ..."` and stop.

## 1. A contract with PASS/FAIL criteria
The `done_when` entries are your criteria. Every `cmd:` must exit 0; every `check:` needs observable evidence on the real surface (running the CLI, calling the API, opening the UI), not your opinion. Before changing code, run every `cmd:` and record the baseline in `PROGRESS.md`.

## 2. A failing test first
Write the test that demonstrates the requested behavior and check that it **fails for the right reason**. Commit it on its own only if the contract asks for that; otherwise it goes in with the fix.

## 3. The READ -> CHANGE -> RUN -> CLEAN loop
- Small changes. After each one, run the quick checks; when an increment is done, run the full `make check`.
- **Never edit, delete, skip, or weaken the test that judges your change** (no `skip`, no `# type: ignore`, no lowering coverage thresholds). The risk gate detects removed assertions and silencers and raises the tier. If you believe the test is wrong, stop and note it in Kanvas.
- One atomic commit per green increment: `git commit -m "<ID>: <what changes>"`. No co-author trailers.
- Use `rtk` to read long output; for the final verdict on a failure, use `rtk bypass <command>` so you do not miss any detail.

## 4. Stalling
Record every failed attempt in the `PROGRESS.md` table. **The same failure twice in a row means stop.** No blind third attempt:
```bash
.factory/run kanvas_sync --as opencode note <ID> "Blocked: <exact failure>. Tried: <A>, <B>. Need: <decision or information>."
python .agents/skills/kanvas/kanvas.py pause <ID> -m "Stalled, see note" --as opencode
```
Do the same if the contract requires something outside your permissions or outside its scope.

## 5. Wrap up
When every `done_when` passes with evidence, continue with the `verify-and-pr` skill. Do not move the task to review before the PR exists.
