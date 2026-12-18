"""Human feedback on the Kanvas board: what is ready to start, and what is ready to resume.

The human works only on the board. This module reads the board and the loop state and answers
two questions for the agent and for the watcher:

- which tasks are ready to start (approved, dependencies done), as `kanvas_sync ready`;
- which tasks are ready to resume because the human replied: a new human note on a task in
  progress, in review, or stopped by the loop (STALL, BUDGET, BLOCKED), or a task the human sent
  back from review to todo.

Kanvas 0.5 stores every note as `{"at", "by", "text"}`. Notes written in the board or the app
carry `"by": "human"`; notes written by agents carry the agent's name (`opencode`,
`factory`, ...). A human note is unread while no agent note follows it.

    .factory/run kanvas_sync actionable          # tasks to start or resume, with the unread notes
    .factory/run kanvas_sync actionable --json
    .factory/run kanvas_sync feedback QA-02      # the unread human notes of one task
    .factory/run kanvas_sync ack QA-02           # the agent has read them (usually automatic)
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from factory.kanvas_sync import load_board, ready_tasks, task_map, yolo_cover
from factory.loop_common import LoopError, board_path, check_task_id, project_root, read_json, state_dir, write_json

HUMAN = "human"
FEEDBACK_STATES = ("doing", "review", "todo")


def notes_of(task: dict[str, Any]) -> list[dict[str, Any]]:
    notes = task.get("notes")
    return [n for n in notes if isinstance(n, dict)] if isinstance(notes, list) else []


def is_human(note: dict[str, Any]) -> bool:
    return str(note.get("by", "")).strip().lower() == HUMAN


def unread_human_notes(task: dict[str, Any]) -> list[dict[str, Any]]:
    """Human notes after the last agent note: what the agent has not answered yet."""
    notes = notes_of(task)
    last_agent = max((i for i, n in enumerate(notes) if not is_human(n)), default=-1)
    return [n for n in notes[last_agent + 1 :] if is_human(n)]


def note_key(note: dict[str, Any]) -> str:
    return f"{note.get('at', '')}|{note.get('text', '')}"


def feedback_path(root: Path) -> Path:
    return state_dir(root) / "feedback.json"


def load_acked(root: Path) -> dict[str, list[str]]:
    data = read_json(feedback_path(root)) or {}
    tasks = data.get("tasks")
    return tasks if isinstance(tasks, dict) else {}


def pending_notes(root: Path, task: dict[str, Any]) -> list[dict[str, Any]]:
    """Unread human notes the agent has not acknowledged yet."""
    acked = set(load_acked(root).get(str(task.get("id", "")).upper(), []))
    return [n for n in unread_human_notes(task) if note_key(n) not in acked]


def ack(root: Path, task: dict[str, Any]) -> int:
    """Mark the task's unread human notes as read by the agent. Returns how many were new."""
    acked = load_acked(root)
    task_id = str(task.get("id", "")).upper()
    before = set(acked.get(task_id, []))
    current = {note_key(n) for n in unread_human_notes(task)}
    acked[task_id] = sorted(before | current)
    write_json(feedback_path(root), {"tasks": acked})
    return len(current - before)


def attempt_record(root: Path, task_id: str) -> dict[str, Any] | None:
    return read_json(state_dir(root) / "attempts" / f"{task_id.upper()}.json")


def stopped_decision(root: Path, task_id: str) -> str:
    record = attempt_record(root, task_id)
    stopped = record.get("stopped") if record else None
    return str(stopped.get("decision", "")) if isinstance(stopped, dict) else ""


def returned_from_review(root: Path, task: dict[str, Any]) -> bool:
    """The task is in todo and was in review before the human sent it back."""
    if task.get("state") != "todo":
        return False
    task_id = str(task.get("id", "")).upper()
    snapshot = read_json(state_dir(root) / "watcher.json") or {}
    seen = snapshot.get("tasks", {}).get(task_id, {})
    if isinstance(seen, dict) and seen.get("returned"):
        return True
    record = attempt_record(root, task_id)
    return bool(record and record.get("returned"))


def has_worked(root: Path, task_id: str) -> bool:
    """The loop already worked on this task, so a ready task is resumed rather than started."""
    record = attempt_record(root, task_id)
    return bool(record and record.get("attempts"))


def actionable(root: Path, board: Path) -> dict[str, list[dict[str, Any]]]:
    data = load_board(board)
    cover = yolo_cover(data)
    ready = ready_tasks(data)
    ready_ids = {str(t["id"]).upper() for t in ready}
    resume: list[dict[str, Any]] = []
    for task in data["tasks"]:
        task_id = str(task["id"]).upper()
        state = str(task.get("state", ""))
        if state not in FEEDBACK_STATES:
            continue
        notes = pending_notes(root, task)
        stopped = stopped_decision(root, task_id)
        returned = returned_from_review(root, task)
        worked = has_worked(root, task_id)
        if state == "todo":
            # A todo task is actionable only when it is ready; it is a resume when work exists.
            if task_id not in ready_ids or not (returned or notes or worked):
                continue
        elif not notes:
            continue
        if state == "review" and not notes:
            continue
        reasons = []
        if returned:
            reasons.append("returned from review")
        if stopped:
            reasons.append(f"stopped ({stopped})")
        if notes:
            reasons.append(f"{len(notes)} unread human note(s)")
        if not reasons:
            reasons.append("work already started on its branch")
        resume.append(
            {
                "id": task["id"],
                "title": task.get("title", ""),
                "state": state,
                "stopped": stopped or None,
                "returned": returned,
                "reason": ", ".join(reasons),
                "branch": f"factory/{task['id']}",
                "notes": [{"at": n.get("at"), "text": str(n.get("text", ""))} for n in notes],
            }
        )
    resume_ids = {str(r["id"]).upper() for r in resume}
    start = [
        {"id": t["id"], "title": t.get("title", ""), "state": t.get("state"), "yolo": cover.get(t["id"].upper())}
        for t in ready
        if str(t["id"]).upper() not in resume_ids
    ]
    return {"start": start, "resume": resume}


def render(result: dict[str, list[dict[str, Any]]]) -> str:
    lines: list[str] = []
    if result["resume"]:
        lines.append("Ready to resume (human feedback):")
        for item in result["resume"]:
            lines.append(f"  {item['id']}  [{item['state']}]  {item['title']}  - {item['reason']}")
            lines.append(f"    continue on branch {item['branch']}")
            for note in item["notes"]:
                text = str(note["text"]).strip().replace("\n", "\n      ")
                lines.append(f"    human ({note['at']}): {text}")
    if result["start"]:
        lines.append("Ready to start:")
        for item in result["start"]:
            yolo = f"  (YOLO via {item['yolo']})" if item.get("yolo") else ""
            lines.append(f"  {item['id']}  {item['title']}{yolo}")
    if not lines:
        lines.append("Nothing to start or resume.")
    return "\n".join(lines) + "\n"


def task_feedback(root: Path, board: Path, task_id: str) -> dict[str, Any]:
    task = task_map(load_board(board)).get(task_id.upper())
    if task is None:
        raise LoopError(f"task {task_id} does not exist")
    notes = pending_notes(root, task)
    return {
        "id": task["id"],
        "state": task.get("state"),
        "stopped": stopped_decision(root, task_id) or None,
        "notes": [{"at": n.get("at"), "text": str(n.get("text", ""))} for n in notes],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="factory.feedback", description="tasks ready to start or resume")
    parser.add_argument("--board", type=Path)
    parser.add_argument("cmd", choices=("actionable", "feedback", "ack"))
    parser.add_argument("id", nargs="?")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    board = board_path(args.board)
    if board is None or not board.is_file():
        print("error: no kanvas.json found", file=sys.stderr)
        return 2
    root = project_root(board)
    try:
        if args.cmd == "actionable":
            from factory.attempts import apply_human_feedback

            unblocked = apply_human_feedback(root, board)
            result = actionable(root, board)
            if args.json:
                print(json.dumps({**result, "unblocked": unblocked}, indent=2, ensure_ascii=False))
            else:
                sys.stdout.write(render(result))
            return 0
        if not args.id:
            parser.error(f"{args.cmd} needs a task id")
        task_id = check_task_id(args.id)
        if args.cmd == "feedback":
            info = task_feedback(root, board, task_id)
            if args.json:
                print(json.dumps(info, indent=2, ensure_ascii=False))
            elif not info["notes"]:
                print(f"{info['id']}: no unread human notes")
            else:
                for note in info["notes"]:
                    print(f"human ({note['at']}): {note['text']}")
            return 0
        from factory.attempts import human_unblock

        task = task_map(load_board(board)).get(task_id)
        if task is None:
            raise LoopError(f"task {task_id} does not exist")
        human_unblock(root, board, task_id)
        print(f"{task_id}: acknowledged {ack(root, task)} human note(s)")
        return 0
    except (LoopError, OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
