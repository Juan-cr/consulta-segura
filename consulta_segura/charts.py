"""Charts are drawn from the released table only, never from the raw result."""
import plotly.graph_objects as go

from .dictionary import DICTIONARY
from .engine import Result

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
CATEGORICAL = ["#257de0", "#f47230", "#00b894", "#f2a600"]
ORDERED = ["#0f4c96", "#257de0", "#7fb3ee", "#c3dbf7"]      # one hue for categories that have an order
ORDINAL = {"nivel_condiciones"} | {v for v in DICTIONARY if v.startswith("dif_")}


def metric_title(query) -> str:
    return {"conteo": query.entity.capitalize(), "porcentaje": f"% del total de {query.entity}",
            "tasa": f"% de {query.entity}"}.get(query.operation) or f"{DICTIONARY[query.measure].label} (promedio)"


def draw(result: Result) -> go.Figure | None:
    query, table = result.query, result.table
    if result.status != "ok" or not query.groups or table.empty:
        return None
    measure = {"conteo": "n", "porcentaje": "porcentaje", "tasa": "tasa", "promedio": "promedio"}[query.operation]
    title = metric_title(query)
    suffix = "%" if query.operation in ("porcentaje", "tasa") else ""
    groups = sorted(query.groups, key=lambda g: -len(DICTIONARY[g].values))     # fewest categories get the colors
    axis, color = groups[0], groups[1] if len(groups) > 1 else None

    figure = go.Figure()
    series = [v for v in DICTIONARY[color].values if v in set(table[color])] if color else [None]
    palette = ORDERED if color in ORDINAL else CATEGORICAL
    for name in series:
        part = table if name is None else table[table[color] == name]
        hue = CATEGORICAL[0] if name is None else palette[DICTIONARY[color].values.index(name)]
        figure.add_bar(
            x=part[measure], y=part[axis], orientation="h", name=name or "", marker=dict(color=hue, cornerradius=4),
            text=[f"{v:,g}{suffix}" for v in part[measure]], textposition="outside", cliponaxis=False,
            textfont=dict(color=INK), hovertemplate="%{y}: %{text}<extra>" + (name or "") + "</extra>")
    rows = table[axis].drop_duplicates().tolist()
    figure.update_layout(
        title=dict(text=title, font=dict(size=15, color=INK), x=0), barmode="group", bargap=0.35, bargroupgap=0.08,
        height=130 + 40 * len(rows) * (1 if color is None else max(1, 0.55 * len(series))),
        showlegend=color is not None, legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"),
        margin=dict(l=8, r=56, t=56, b=16), plot_bgcolor="white", paper_bgcolor="white", font=dict(color=MUTED))
    figure.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=False, rangemode="tozero", showticklabels=False)
    figure.update_yaxes(categoryorder="array", categoryarray=rows[::-1], automargin=True,
                        tickfont=dict(color=INK, size=13), ticksuffix="  ")
    return figure
