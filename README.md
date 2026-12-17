# dummy-service: factory pilot

An in-memory order service with real business rules (VAT rounded to the cent, order lifecycle, per-customer credit limit). It lets you watch the factory's full loop without risking a real project.

## What's inside
- `src/dummy_service/` in four layers: `money` -> `domain` -> `repository` -> `service`. A layer only imports lower layers (checked by `.factory/run architecture`).
- `make check`: ruff, format, strict mypy, architecture, a valid board, and tests with coverage >= 95%.
- `kanvas.json` with a sample graph across the three tiers:

| Task | State | Tier | Why it is there |
|---|---|---|---|
| QA-01 | done | tier-1 | Example of a finished, accepted task |
| QA-02 | todo, ready | tier-1 | First task the factory will run |
| QA-03 | todo, blocked, **YOLO** | tier-1 | YOLO test: QA-02 moves to done on its own and QA-03 reaches review |
| FT-01 | proposed | tier-2 | For you to approve on the board |
| FT-02 | todo, blocked by FT-01 | tier-2 | Depends on a proposal |
| DB-01 | proposed | tier-3 | Migration: never merges on its own |

- The factory installed with `factory.bootstrap`: `AGENTS.md`, `factory.policy.json` (with architecture rules), `opencode.json`, skills in `.agents/skills/`, the engine in `.factory/`, and workflows in `.github/workflows/` (they only run when this directory is the root of its own repo).

## Try it
Copy the pilot out of the factory repo so it becomes its own repo:
```bash
cp -R examples/dummy-service ~/code/dummy-service && cd ~/code/dummy-service
git init -b master && git add -A && git commit -m "Initial pilot"
python3 -m venv .venv && .venv/bin/pip install pytest pytest-cov ruff mypy
make check PY=.venv/bin/python
python3 .agents/skills/kanvas/kanvas.py serve      # the board in your browser
```
The rest (OpenCode, Orca, and GitHub) is in the factory's root README.
