from html import escape

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .models import TYPES

COLORS = ["#307afa", "#00a38a", "#a46deb", "#f38a32", "#e55377",
          "#38afdb", "#ae943d", "#7385b8", "#e05ebd", "#70aa3b"]


def number(value, digits=8):
    if value is None:
        return "—"
    if 0 < abs(value) < 10 ** -digits:
        return f"{value:.5g}"
    return f"{value:.{digits}f}"


def equation(r):
    sign = "+" if r.b >= 0 else "−"
    return f"{number(r.a)} {sign} {number(abs(r.b))}·Q"


def diagram(results, pressure="", flow="", dark=False, compare=False):
    fig = make_subplots(rows=1 if compare else 2, cols=1, shared_xaxes=True,
                        row_heights=[1] if compare else [.73, .27],
                        vertical_spacing=.12)
    ink = "#d1def3" if dark else "#475e7c"
    grid = "rgba(133,155,185,0.22)"
    for i, r in enumerate(results):
        d = r.modes.sort_values("Q")
        color = COLORS[i % len(COLORS)]
        orange = color if compare else "#fa8828"
        label = escape(r.name)
        formula = f"ŷ = {equation(r)}   ·   R² = {number(r.r2, 6)}"
        fig.add_scatter(x=d.Q, y=d["ŷ"], mode="lines", line=dict(color=color, width=2.6),
                        name=f"{label}   ·   {formula}" if compare else "Прямая МНК",
                        legendgroup=str(i), hoverinfo="skip", row=1, col=1)
        if not compare:
            fig.add_annotation(text=formula, x=.01, y=1.035, xref="paper", yref="paper",
                               xanchor="left", yanchor="bottom", showarrow=False,
                               font=dict(size=14, color=ink))
            xs, ys, stems = [], [], []
            for x, y, pred, residual in zip(d.Q, d.y, d["ŷ"], d["ε"]):
                xs.extend([x, x, None])
                ys.extend([y, pred, None])
                stems.extend([0, residual, None])
            fig.add_scatter(x=xs, y=ys, mode="lines", line=dict(color="#e15b70", width=2),
                            name="Отклонения", hoverinfo="skip", row=1, col=1)
            fig.add_scatter(x=d.Q, y=d["ŷ"], mode="markers", name="Расчёт",
                            marker=dict(symbol="circle-open", color=color, size=17,
                                        line=dict(width=2)), hoverinfo="skip", row=1, col=1)
            fig.add_scatter(x=xs, y=stems, mode="lines", showlegend=False,
                            line=dict(color=color, width=2), hoverinfo="skip", row=2, col=1)
            fig.add_scatter(x=d.Q, y=d["ε"], mode="markers", showlegend=False,
                            marker=dict(color=orange, size=9),
                            hovertemplate="Q = %{x}<br>ε = %{y:.7g}<extra></extra>", row=2, col=1)
            fig.add_hline(y=0, line_color=ink, line_width=1, layer="below", row=2, col=1)
        fig.add_scatter(x=d.Q, y=d.y, name="Эксперимент", mode="markers",
                        legendgroup=str(i) if compare else "observed", showlegend=not compare,
                        marker=dict(color=orange, size=10),
                        customdata=d[["Режим", "Pпл", "Pзаб", "ŷ", "ε"]],
                        hovertemplate=("<b>Скважина " + label + " · режим %{customdata[0]}</b>"
                                       "<br>Q = %{x}<br>Pпл = %{customdata[1]}"
                                       "<br>Pзаб = %{customdata[2]}<br>y = %{y:.8g}"
                                       "<br>ŷ = %{customdata[3]:.8g}<br>ε = %{customdata[4]:.7g}"
                                       "<extra></extra>"), row=1, col=1)
    p, q = escape(pressure), escape(flow)
    yunit = f", {p}²/({q})" if p and q else ""
    fig.update_xaxes(gridcolor=grid, zeroline=False)
    fig.update_yaxes(gridcolor=grid, zeroline=False)
    kinds = {r.kind for r in results}
    difference = "P<sub>пл</sub>² − P<sub>заб</sub>²"
    if kinds == {TYPES[1]}:
        difference = "P<sub>заб</sub>² − P<sub>пл</sub>²"
    numerator = f"|{difference}|" if len(kinds) > 1 else f"({difference})"
    fig.update_yaxes(title_text=f"{numerator} / Q" + yunit, row=1, col=1)
    if not compare:
        fig.update_yaxes(title_text="Остаток ε" + yunit, row=2, col=1)
    fig.update_xaxes(title_text="Дебит Q" + (f", {q}" if q else ""),
                     row=1 if compare else 2, col=1)
    fig.update_layout(template="plotly_dark" if dark else "plotly_white",
                      height=440 + 32 * len(results) if compare else 525,
                      paper_bgcolor="#182438" if dark else "#ffffff", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=ink, size=13), margin=dict(l=12, r=20, t=48, b=5),
                      legend=dict(orientation="h", y=-.16, x=.5, xanchor="center",
                                  yanchor="top", bgcolor="rgba(0,0,0,0)"))
    return fig
