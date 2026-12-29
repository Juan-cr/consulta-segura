"""Question -> interpretation -> validation -> SQL -> release gate -> answer."""
import time
from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from .database import Database, build_sql
from .dictionary import DICTIONARY
from .interpreter import check_question
from .privacy import release
from .validator import Query, RejectedQuery, validate


@dataclass
class Result:
    question: str
    status: str                         # "ok" or "rejected"
    answer: str
    table: pd.DataFrame | None = None   # already released; the raw result never leaves the engine
    query: Query | None = None
    spec: dict | None = None
    sql: str | None = None
    hidden_groups: int = 0
    seconds: float = 0.0


def _describe(filters) -> str:
    parts = []
    for f in filters:
        value = " o ".join(map(str, f.value)) if isinstance(f.value, tuple) else (
            f"{f.value:g}" if isinstance(f.value, float) else f.value)
        sign = {"=": ":", "in": ":", "!=": " distinto de", "not in": " distinto de"}.get(f.operator, f" {f.operator}")
        parts.append(f"{DICTIONARY[f.variable].label}{sign} {value}")
    return "; ".join(parts)


def _filters(query: Query) -> str:
    return f" ({_describe(query.filters)})" if query.filters else ""


def write_answer(query: Query, table: pd.DataFrame, hidden: int) -> str:
    """Templates, not the model, write the sentence."""
    if not query.groups:
        row = table.iloc[0]
        if query.operation == "conteo":
            return f"Aproximadamente **{int(row['n']):,} {query.entity}**{_filters(query)}."
        if query.operation == "tasa":
            return (f"El **{row['tasa']:g}%** de {query.entity}{_filters(query)} cumple: {_describe([query.condition])}. "
                    f"Calculado con unos {int(row['n']):,} casos.")
        return (f"{DICTIONARY[query.measure].label}, promedio: **{row['promedio']:,g}**{_filters(query)}. "
                f"Calculado con unos {int(row['n']):,} casos.")
    what = {"conteo": f"Cantidad de {query.entity}", "porcentaje": f"Porcentaje de {query.entity}",
            "tasa": f"Porcentaje de {query.entity} que cumple «{_describe([query.condition])}»" if query.condition else ""}.get(
        query.operation) or f"{DICTIONARY[query.measure].label}, promedio de {query.entity}"
    text = f"{what} según {' y '.join(f'«{DICTIONARY[g].label}»' for g in query.groups)}{_filters(query)}."
    if hidden:
        text += f" Se ocultaron {hidden} grupos para proteger la privacidad." if hidden > 1 else \
            " Se ocultó 1 grupo para proteger la privacidad."
    return text


class Engine:
    def __init__(self, interpreter: Callable[[str], dict], database: Database | None = None):
        self._interpret = interpreter
        self._database = database or Database()

    def ask(self, question: str) -> Result:
        start = time.perf_counter()
        result = Result(question, "rejected", "")
        try:
            result.spec = self._interpret(check_question(question))
            query = validate(result.spec)
            sql, params = build_sql(query)
            released = release(self._database.run(sql, params), query)
            result.query, result.sql, result.table = query, sql, released.table
            result.hidden_groups = released.hidden_groups
            result.answer = write_answer(query, released.table, released.hidden_groups)
            result.status = "ok"
        except RejectedQuery as reason:
            result.answer = str(reason)
        result.seconds = round(time.perf_counter() - start, 2)
        return result
