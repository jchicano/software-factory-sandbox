# Dummy service (pilot): map for agents

This file is a map, not a manual. Read only what your task needs.

Plan and track work on the Kanvas board; follow .agents/skills/kanvas/SKILL.md.
Software factory: tasks run as contracts; follow .agents/skills/execute-contract/SKILL.md and factory.policy.json.

## Where things are
- `kanvas.json`: the plan. Change it only with the Kanvas CLI or `.factory/run kanvas_sync`.
- `factory.policy.json`: which changes merge on their own and which need a second opinion or human sign-off.
- `.agents/skills/discover-opportunities/`: how to propose new work.
- `.agents/skills/execute-contract/`: how to carry out an approved task.
- `.agents/skills/verify-and-pr/`: how to verify and open the PR.
- `.factory/run <module>`: deterministic tools (`contract`, `risk_gate`, `kanvas_sync`, `architecture`, `ocr_gate`).

## Non-negotiable rules
- `make check` must be green before any PR. If it does not exist, create it before touching anything else.
- Never edit or weaken the test that judges your change; if the test is wrong, stop and note it in Kanvas.
- The same failure twice in a row: stop, leave a note on the task, and wait.
- No secrets in the repo, no `git push --force`, and no changes to `.github/` or `factory.policy.json` without an approved tier-3 task.
