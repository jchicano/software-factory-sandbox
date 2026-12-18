---
name: discover-opportunities
description: Scan the repository and propose small tasks on the Kanvas board, each with a contract and a risk tier. Use it when the factory (or the human) asks to discover work, improvements, bugs, or technical debt. It does not edit code.
---

# Discover opportunities

Your output is **proposals** on the Kanvas board, never code. The human approves them on the board; you do not carry out anything you propose in this session.

## 0. Model for planning
Planning uses the planner model configured in `factory.policy.json` (`models.planner`):
```bash
.factory/run model_routing select --role planner
```
When the session runs through OpenCode, it should use the `factory-planner` agent profile, which carries that model. If no planner model is configured, the OpenCode default model is used.

## 1. Read the current state before proposing
```bash
.factory/run kanvas_sync validate
python .agents/skills/kanvas/kanvas.py status
```
Do not propose anything already on the board (in any state) or anything a human rejected in the task notes.

Read the lessons (`.factory/run lessons list`). Do not propose work that an active lesson already rules out, and cite the lesson or decision a proposal relies on in its constraints, for example "Based on L-002". Then run `.factory/run lessons check-candidates`: each lesson listed there keeps coming back and should become a deterministic check, which is a good proposal.

## 2. Look for evidence, not ideas
Every proposal starts from something you can point to with a file:line or the output of a command:
- `make check` or its coverage report: untested branches, type or lint warnings.
- Reproducible bugs: a case that currently gives a wrong result (write down the command that shows it).
- Rules that keep coming up in reviews or in `AGENTS.md` but are not yet a deterministic check (these are the most valuable: they turn prose into CI).
- Duplication or coupling that breaks the layers in `factory.policy.json`.

Drop anything cosmetic and anything you cannot verify with a command.

## 3. Write one contract per task
One JSON file per proposal in `.factory/work/proposals/` (not committed):
```json
{
  "title": "Reject order lines with quantity 0",
  "goal": "Adding a line with quantity 0 fails with a clear domain error",
  "inputs": ["src/app/domain.py", "tests/test_domain.py"],
  "output": "Domain validation + regression test",
  "constraints": ["Do not change the public API", "Do not edit existing tests"],
  "done_when": ["cmd: make check", "check: the new test fails before the fix"],
  "reversibility_tier": "tier-1-auto"
}
```
Validate before proposing: `.factory/run contract validate .factory/work/proposals/*.json`

Choose the tier by how hard the change is to undo, not by how hard it is to make:
- `tier-1-auto`: a revert undoes it (docs, tests, local refactors).
- `tier-2-review`: undoing it takes cleanup (shared helpers, dependencies, internal APIs).
- `tier-3-human`: it cannot be undone, or it touches something sensitive (migrations, auth, security, money, deletions, CI).
When in doubt, pick the higher tier. The risk gate never lowers the tier you declare.

## 4. Propose everything at once and stop
```bash
.factory/run kanvas_sync --as opencode-discover propose .factory/work/proposals/*.json --group "Quality" --prefix QA
```
At most 5 proposals per session, ordered by value. If one depends on another, add the dependency with `python .agents/skills/kanvas/kanvas.py depend ID ON`. Finish with a one-line summary per proposal.
