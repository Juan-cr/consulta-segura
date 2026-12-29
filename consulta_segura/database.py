"""Layers 2 and 3: parameterized SQL on a connection that can only read one table."""
import sqlite3
from pathlib import Path

import pandas as pd

from .validator import Query

CSV = Path(__file__).resolve().parents[1] / "data" / "synthetic_households.csv"
ALLOWED_FUNCTIONS = {"count", "avg", "sum"}


def build_sql(query: Query) -> tuple[str, list]:
    """Python writes the SQL. Names come from the dictionary; values travel as parameters."""
    where, params, metric_params = [], [], []

    def comparison(f, values: list) -> str:
        if isinstance(f.value, tuple):
            values.extend(f.value)
            return f'"{f.variable}" {f.operator.upper()} ({", ".join("?" * len(f.value))})'
        values.append(f.value)
        return f'"{f.variable}" {f.operator} ?'

    if query.entity == "hogares":
        where.append("es_jefe = 'Sí'")          # one row per household
    where += [comparison(f, params) for f in query.filters]
    where += [f'"{g}" IS NOT NULL' for g in query.groups]
    groups = [f'"{g}"' for g in query.groups]
    metrics = ["COUNT(*) AS n"]
    if query.measure:
        metrics = [f'COUNT("{query.measure}") AS n', f'AVG("{query.measure}") AS valor']
    if query.condition:
        # Among cases with a known answer, how many meet the condition?
        metrics.append(f"SUM({comparison(query.condition, metric_params)}) AS cumplen")
        where.append(f'"{query.condition.variable}" IS NOT NULL')
    sql = f"SELECT {', '.join(groups + metrics)} FROM encuesta"
    if where:
        sql += " WHERE " + " AND ".join(where)
    if groups:
        sql += f" GROUP BY {', '.join(groups)}"
    return sql, metric_params + params


def _authorize(action, arg1, _arg2, _database, _trigger):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and arg1 == "encuesta":
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and str(_arg2).lower() in ALLOWED_FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


class Database:
    def __init__(self, data: pd.DataFrame | Path = CSV):
        frame = data if isinstance(data, pd.DataFrame) else pd.read_csv(data)
        self._db = sqlite3.connect(":memory:", check_same_thread=False)
        frame.to_sql("encuesta", self._db, index=False)
        self._db.commit()
        self._db.set_authorizer(_authorize)     # from here on SQLite itself refuses anything but reads

    def run(self, sql: str, params: list) -> pd.DataFrame:
        cursor = self._db.execute(sql, params)
        return pd.DataFrame(cursor.fetchall(), columns=[c[0] for c in cursor.description])
