"""Score the live model on the evaluation questions.

    GEMINI_API_KEY=... python evaluation/run_evaluation.py

A supported question is correct when the published table equals the one produced by
the reference interpretation. An unsupported question is correct when it is refused.
Quota or service failures are reported separately, never counted as refusals.
"""
import os
import statistics
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from consulta_segura import Engine  # noqa: E402
from consulta_segura.database import Database  # noqa: E402
from consulta_segura.interpreter import GeminiInterpreter  # noqa: E402
from evaluation.cases import CASES  # noqa: E402


def same(a: pd.DataFrame, b: pd.DataFrame, ordered: bool) -> bool:
    if set(a.columns) != set(b.columns):
        return False
    a = a[list(b.columns)]
    if not ordered:
        a, b = (t.sort_values(list(b.columns)).reset_index(drop=True) for t in (a, b))
    return a.equals(b)


def evaluate(interpreter, pause: float = 0) -> pd.DataFrame:
    database, rows = Database(), []
    for question, reference in CASES:
        result = Engine(interpreter, database).ask(question)
        if result.spec is None:
            outcome = "no response"
        elif reference is None:
            outcome = "correct" if result.status == "rejected" else "wrong"
        else:
            expected = Engine(lambda _q, r=reference: r, database).ask(question)
            ordered = bool(reference["orden"])
            outcome = "correct" if result.status == "ok" and same(result.table, expected.table, ordered) else "wrong"
        rows.append({"question": question, "type": "refuse" if reference is None else "answer", "outcome": outcome,
                     "seconds": result.seconds, "model": getattr(interpreter, "last_model", None), "spec": result.spec})
        print(f"{outcome:12} {result.seconds:6.2f}s  {question}")
        time.sleep(pause)
    return pd.DataFrame(rows)


def summarize(results: pd.DataFrame) -> str:
    lines = []
    for kind, label in (("answer", "Correct answers"), ("refuse", "Correct refusals")):
        part = results[results.type == kind]
        lines.append(f"| {label} | {(part.outcome == 'correct').sum()}/{len(part)} |")
    lines.append(f"| No response from the service | {(results.outcome == 'no response').sum()} |")
    lines.append(f"| Median response time | {statistics.median(results.seconds):.1f} s |")
    models = ", ".join(sorted(set(results.model.dropna()))) or "none"
    return "\n".join([f"Model: {models}. Date: {date.today()}.", "", "| Measure | Result |", "|---|---|", *lines])


if __name__ == "__main__":
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        sys.exit("Set GEMINI_API_KEY first.")
    table = evaluate(GeminiInterpreter(key), pause=5)
    table.to_csv(Path(__file__).with_name(f"results_{date.today()}.csv"), index=False, encoding="utf-8-sig")
    print("\n" + summarize(table))
