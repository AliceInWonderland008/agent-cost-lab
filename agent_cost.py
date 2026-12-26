"""Compare AI workflows on the same tasks, including failures and human review."""

import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal, DecimalException, InvalidOperation
from pathlib import Path

COLUMNS = "workflow task_id attempts accepted model_usd tools_usd review_seconds".split()


def nonnegative(value):
    try:
        amount = Decimal(value)
    except (InvalidOperation, TypeError):
        raise ValueError(f"expected a number, got {value!r}") from None
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"expected a finite nonnegative number, got {value!r}")
    return amount


@dataclass(frozen=True)
class Task:
    attempts: int
    accepted: bool
    automated_cost: Decimal
    review_seconds: Decimal


def read_runs(source):
    """Parse a paired evaluation. A missing task can bias either workflow."""
    reader = csv.DictReader(source, strict=True)
    headers = reader.fieldnames or []
    if sorted(headers) != sorted(COLUMNS):
        raise ValueError("expected these columns exactly once: " + ", ".join(COLUMNS))

    runs = {}
    for row in reader:
        try:
            if None in row or any(not (value or "").strip() for value in row.values()):
                raise ValueError("empty field or wrong number of fields")
            workflow, task_id = row["workflow"].strip(), row["task_id"].strip()
            tasks = runs.setdefault(workflow, {})
            if task_id in tasks:
                raise ValueError(f"duplicate task {task_id} in {workflow}")
            if row["accepted"] not in ("0", "1"):
                raise ValueError("accepted must be 0 or 1")
            attempts = int(row["attempts"])
            if attempts < 1:
                raise ValueError("attempts must be positive")
            tasks[task_id] = Task(
                attempts,
                row["accepted"] == "1",
                nonnegative(row["model_usd"]) + nonnegative(row["tools_usd"]),
                nonnegative(row["review_seconds"]),
            )
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from None

    if not runs:
        raise ValueError("no tasks found")
    ids = next(iter(runs.values())).keys()
    if any(tasks.keys() != ids for tasks in runs.values()):
        raise ValueError("workflows must cover the same task IDs")
    return runs


def summarize(tasks, hourly):
    n = len(tasks)
    passes = sum(t.accepted for t in tasks)
    first = sum(t.accepted and t.attempts == 1 for t in tasks)
    auto = sum(t.automated_cost for t in tasks)
    seconds = sum(t.review_seconds for t in tasks)
    labor = seconds * hourly / 3600
    return {
        "tasks": n,
        "attempts": sum(t.attempts for t in tasks),
        "first_pass": f"{first / n:.1%}",
        "accepted": f"{passes / n:.1%}",
        "review_s": seconds,
        "ai+tools": f"${auto:.4f}",
        "labor": f"${labor:.4f}",
        "usd/pass": f"${(auto + labor) / passes:.4f}" if passes else "n/a",
    }


def report(runs, hourly):
    rows = [{"workflow": name, **summarize(tasks.values(), hourly)}
            for name, tasks in runs.items()]
    columns = list(rows[0])
    values = [columns] + [[str(row[k]) for k in columns] for row in rows]
    widths = [max(map(len, col)) for col in zip(*values)]
    return "\n".join("  ".join(s.rjust(w) for s, w in zip(row, widths))
                     for row in values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--hourly", required=True, help="Reviewer cost in USD per hour")
    args = parser.parse_args()
    try:
        hourly = nonnegative(args.hourly)
        with args.csv_file.open(encoding="utf-8-sig", newline="") as source:
            print(report(read_runs(source), hourly))
    except (OSError, ValueError, csv.Error, DecimalException) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
