"""Province map, drawn from the released table only.

Plain polygons instead of a tile service: no token, no external requests, and
nothing about the question leaves the app.
"""
import json
from functools import lru_cache
from math import cos, radians
from pathlib import Path

import plotly.graph_objects as go
from plotly.colors import sample_colorscale

from .charts import INK, MUTED, metric_title
from .engine import Result

GEOJSON = Path(__file__).resolve().parents[1] / "data" / "provinces.geojson"
SCALE = [[0, "#d6e6fa"], [0.5, "#5d9fe8"], [1, "#0b3a78"]]      # one hue, light to dark
NO_DATA = "#ececec"
SHRINK = cos(radians(18.9))                                     # keeps the country's real proportions
CAPITAL_LABEL = (-69.98, 18.12)                                 # Distrito Nacional is too small to hold a number


@lru_cache
def provinces() -> dict:
    shapes = {}
    for feature in json.loads(GEOJSON.read_text(encoding="utf-8"))["features"]:
        geometry, xs, ys = feature["geometry"], [], []
        parts = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
        for part in parts:
            xs += [x * SHRINK for x, _ in part[0]] + [None]
            ys += [y for _, y in part[0]] + [None]
        x, y = feature["properties"]["label"]
        shapes[feature["properties"]["name"]] = (xs[:-1], ys[:-1], x * SHRINK, y)
    return shapes


def _values(result: Result) -> dict[str, float] | None:
    query, table = result.query, result.table
    if result.status != "ok":
        return None
    column = {"conteo": "n"}.get(query.operation, query.operation)
    if query.groups == ("provincia",):
        return dict(zip(table["provincia"], table[column]))
    places = [f.value for f in query.filters if f.variable == "provincia" and f.operator == "="]
    if not query.groups and len(places) == 1:
        return {places[0]: table[column].iloc[0]}
    return None


def draw_map(result: Result) -> go.Figure | None:
    """A map when the answer is about provinces; None otherwise."""
    values = _values(result)
    if not values:
        return None
    query = result.query
    suffix = "%" if query.operation in ("porcentaje", "tasa") else ""
    low, high = min(values.values()), max(values.values())
    share = lambda v: (v - low) / (high - low) if high > low else 0.75

    figure = go.Figure()
    for name, (xs, ys, _x, _y) in provinces().items():
        value = values.get(name)
        color = NO_DATA if value is None else sample_colorscale(SCALE, [share(value)])[0]
        text = f"<b>{name}</b><br>" + ("Sin resultado publicado" if value is None else f"{value:,g}{suffix}")
        figure.add_scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=color, line=dict(color="white", width=1.2),
                           hoveron="fills", hoverinfo="text", text=text, name=name, showlegend=False)
    for name, value in values.items():
        _xs, _ys, x, y = provinces()[name]
        label = f"{value:,.0f}{suffix}" if suffix else f"{value:,g}"
        dark = share(value) > 0.45
        if name == "Distrito Nacional":
            figure.add_annotation(x=x, y=y, ax=CAPITAL_LABEL[0] * SHRINK, ay=CAPITAL_LABEL[1], axref="x", ayref="y",
                                  text=f"<b>{label}</b><br>D. N.", font=dict(size=12, color=INK), arrowcolor=MUTED,
                                  arrowwidth=1, arrowhead=0)
        else:
            figure.add_annotation(x=x, y=y, text=f"<b>{label}</b>", showarrow=False,
                                  font=dict(size=12, color="white" if dark else INK))
    if high > low:
        figure.add_scatter(x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip", marker=dict(
            color=[low, high], cmin=low, cmax=high, colorscale=SCALE, showscale=True,
            colorbar=dict(orientation="h", x=0.99, xanchor="right", y=0.97, yanchor="top", len=0.32, thickness=10,
                          tickvals=[low, high], ticktext=[f"{v:,g}{suffix}" for v in (low, high)], outlinewidth=0,
                          tickfont=dict(color=MUTED, size=12))))
    figure.add_annotation(xref="paper", yref="paper", x=0, y=0, xanchor="left", yanchor="bottom", showarrow=False,
                          align="left", font=dict(size=12, color="#9a3d00"),
                          text="<b>DATOS SINTÉTICOS</b><br>No son cifras reales de estas provincias")
    if len(values) < len(provinces()):
        figure.add_annotation(xref="paper", yref="paper", x=1, y=0, xanchor="right", yanchor="bottom", showarrow=False,
                              font=dict(size=12, color=MUTED), text='<span style="color:#c4c4c4">■</span> Sin resultado publicado')
    figure.update_layout(title=dict(text=metric_title(query), font=dict(size=15, color=INK), x=0), height=540,
                         margin=dict(l=0, r=0, t=40, b=0), plot_bgcolor="white", paper_bgcolor="white",
                         font=dict(color=MUTED), dragmode=False, hoverlabel=dict(bgcolor="white", font=dict(color=INK)))
    figure.update_xaxes(visible=False, fixedrange=True, range=[-72.1 * SHRINK, -68.2 * SHRINK])
    figure.update_yaxes(visible=False, fixedrange=True, range=[17.2, 20.05], scaleanchor="x", scaleratio=1)
    return figure
