"""Layer 4: the release gate.

Every answer passes through `release` once, before any text, table or chart is
made. The interface never receives the raw result, so no view can show what
another one hides.

This is statistical disclosure control, not differential privacy: someone who
can ask unlimited questions may still learn something by comparing answers.
"""
from dataclasses import dataclass

import pandas as pd

from .dictionary import DICTIONARY
from .validator import Query, RejectedQuery

MIN_GROUP = 10      # nothing is published about fewer than 10 people or households
COUNT_BASE = 5      # published counts are rounded to the nearest 5


@dataclass(frozen=True)
class Release:
    table: pd.DataFrame     # safe to show anywhere
    hidden_groups: int


def round_to(value: float, base: float) -> float:
    return round(round(value / base) * base, 2)


def _too_small() -> RejectedQuery:
    return RejectedQuery(f"El resultado se basa en menos de {MIN_GROUP} casos (o en ninguno), así que no se muestra "
                         "para proteger la privacidad. Pruebe con una pregunta más general.")


def release(raw: pd.DataFrame, query: Query) -> Release:
    raw = raw.sort_values("n", kind="stable").reset_index(drop=True)
    small = int((raw["n"] < MIN_GROUP).sum())
    if small and query.groups and query.operation != "promedio":
        # Hiding one group is not enough: subtracting the rest from the total would reveal it.
        while small < len(raw) and (small < 2 or raw["n"].iloc[:small].sum() < MIN_GROUP):
            small += 1
    kept = raw.iloc[small:].copy()
    if kept.empty:
        raise _too_small()

    kept["n"] = [int(round_to(n, COUNT_BASE)) for n in kept["n"]]
    column = "n"
    if query.operation == "porcentaje":
        # Computed from rounded counts, so percentages cannot undo the rounding.
        total = kept["n"].sum() + round_to(raw["n"].iloc[:small].sum(), COUNT_BASE)
        kept["porcentaje"] = (100 * kept["n"] / total).round(1)
        column = "porcentaje"
    elif query.operation == "promedio":
        step = DICTIONARY[query.measure].round_to
        kept["promedio"] = [round_to(v, step) for v in kept["valor"]]
        column = "promedio"
        kept = kept.drop(columns="valor")

    groups = list(query.groups)
    if query.order:
        kept = kept.sort_values([column, *groups], ascending=[query.order == "asc"] + [True] * len(groups))
    elif groups:
        # natural category order (Muy bajo, Bajo, Medio, Alto), not alphabetical
        ranks = {g: {v: i for i, v in enumerate(DICTIONARY[g].values)} for g in groups}
        kept = kept.sort_values(groups, key=lambda s: s.map(ranks[s.name]))
    if query.limit and groups:
        kept = kept.head(query.limit)
    order = groups + (["n"] if column == "n" else [column, "n"])
    return Release(kept[order].reset_index(drop=True), small)
