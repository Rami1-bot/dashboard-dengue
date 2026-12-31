"""Mapas dibujados con polígonos de Plotly.

No usan mapa base ni servicios externos: funcionan sin conexión a internet.
"""
from __future__ import annotations

import math

import plotly.graph_objects as go

from .config import COLOR_SIN_CASOS, COLORES_CLASE, TINTA, TINTA_2
from .indicadores import clasificar
from .texto import nombre_propio

COLORES = [COLOR_SIN_CASOS] + COLORES_CLASE


def _contorno(geometria: dict) -> tuple[list, list]:
    """Anillos exteriores de un polígono o multipolígono, separados por None."""
    poligonos = [geometria["coordinates"]] if geometria["type"] == "Polygon" else geometria["coordinates"]
    xs, ys = [], []
    for poligono in poligonos:
        for x, y in poligono[0]:
            xs.append(x)
            ys.append(y)
        xs.append(None)
        ys.append(None)
    return xs, ys


def _features(geo: dict, prefijo: str | None) -> list[dict]:
    return [f for f in geo["features"] if not prefijo or f["id"].startswith(prefijo)]


def _texto(nombre: str, valor: float, unidad: str, decimales: int) -> str:
    nombre = nombre_propio(nombre)
    return f"<b>{nombre}</b><br>{valor:,.{decimales}f} {unidad}" if valor else f"<b>{nombre}</b><br>Sin casos"


def _base(features: list[dict], valores: dict, cortes: list, unidad: str, decimales: int,
          colores: list[str] = COLORES) -> list[go.Scatter]:
    trazas = []
    for f in features:
        xs, ys = _contorno(f["geometry"])
        v = valores.get(f["id"], 0)
        trazas.append(go.Scatter(
            x=xs, y=ys, mode="lines", fill="toself", fillcolor=colores[clasificar(v, cortes)],
            line=dict(color="#ffffff", width=1), hoveron="fills", hoverinfo="text",
            text=_texto(f["properties"]["nombre"], v, unidad, decimales),
            name=f["properties"]["nombre"], showlegend=False))
    return trazas


def _leyenda(etiquetas: list[str], colores: list[str] = COLORES) -> list[go.Scatter]:
    nombres = ["Sin casos"] + etiquetas
    return [go.Scatter(x=[None], y=[None], mode="markers", name=n, hoverinfo="skip",
                       marker=dict(size=11, symbol="square", color=c, line=dict(color="#d0d0d0", width=0.5)))
            for n, c in zip(nombres, colores)]


def _diseno(fig: go.Figure, features: list[dict], alto: int, titulo_leyenda: str) -> None:
    lats = [y for f in features for y in _contorno(f["geometry"])[1] if y is not None]
    lat_media = (min(lats) + max(lats)) / 2 if lats else -9.5
    fig.update_layout(
        height=alto, margin=dict(l=0, r=0, t=44, b=0), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#b9cbea", font=dict(color=TINTA, size=13), namelength=0),
        legend=dict(title=dict(text=titulo_leyenda + "  ", font=dict(size=12, color=TINTA_2)), orientation="h",
                    x=0.0, y=1.0, xanchor="left", yanchor="bottom", font=dict(size=12, color=TINTA),
                    itemclick=False, itemdoubleclick=False),
        dragmode=False,
    )
    fig.update_xaxes(visible=False, fixedrange=True)
    fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x",
                     scaleratio=1 / math.cos(math.radians(lat_media)))


def figura(geo: dict, valores: dict, cortes: list, etiquetas: list[str], *, prefijo: str | None = None,
           unidad: str = "casos", decimales: int = 0, titulo_leyenda: str = "Casos", alto: int = 520,
           rampa: list[str] | None = None) -> go.Figure:
    """Mapa de clases fijas. `valores` va de código de territorio a valor; `rampa`, los 4 colores de clase."""
    features = _features(geo, prefijo)
    colores = [COLOR_SIN_CASOS] + (rampa or COLORES_CLASE)
    fig = go.Figure(_base(features, valores, cortes, unidad, decimales, colores) + _leyenda(etiquetas, colores))
    _diseno(fig, features, alto, titulo_leyenda)
    return fig


def animacion(geo: dict, por_cuadro: dict[int, dict], cortes: list, etiquetas: list[str], *,
              prefijo: str | None = None, unidad: str = "casos", titulo_leyenda: str = "Casos",
              rotulos: dict[int, str] | None = None, alto: int = 560, ms: int = 350) -> go.Figure:
    """Mapa que avanza semana a semana. `por_cuadro` va de semana a {código: valor}."""
    features = _features(geo, prefijo)
    semanas = sorted(por_cuadro)
    indices = list(range(len(features)))
    rotulos = rotulos or {}

    def titulo(s: int) -> dict:
        return dict(text=rotulos.get(s, f"Semana {s}"), x=0.0, xanchor="left", y=1.0, yanchor="top",
                    yref="container", pad=dict(t=4), font=dict(size=15, color=TINTA))

    fig = go.Figure(_base(features, por_cuadro[semanas[0]], cortes, unidad, 0) + _leyenda(etiquetas))
    fig.frames = [
        go.Frame(name=str(s), traces=indices, layout=dict(title=titulo(s)),
                 data=[go.Scatter(fillcolor=COLORES[clasificar(por_cuadro[s].get(f["id"], 0), cortes)],
                                  text=_texto(f["properties"]["nombre"], por_cuadro[s].get(f["id"], 0), unidad, 0))
                       for f in features])
        for s in semanas
    ]
    _diseno(fig, features, alto, titulo_leyenda)
    cuadro = dict(frame=dict(duration=ms, redraw=True), transition=dict(duration=0), mode="immediate")
    fig.update_layout(
        title=titulo(semanas[0]), margin=dict(l=0, r=0, t=84, b=0),
        updatemenus=[dict(
            type="buttons", direction="left", x=0.0, y=-0.02, xanchor="left", yanchor="top",
            pad=dict(t=8, r=8), showactive=False, bgcolor="#e9f1fd", bordercolor="#9fc2f0",
            font=dict(size=13, color=TINTA),
            buttons=[dict(label="▶ Reproducir", method="animate",
                          args=[None, dict(**cuadro, fromcurrent=True)]),
                     dict(label="❚❚ Pausar", method="animate",
                          args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])])],
        sliders=[dict(
            active=0, x=0.24, len=0.76, y=-0.02, yanchor="top", pad=dict(t=8, b=4),
            currentvalue=dict(visible=False), font=dict(size=11, color=TINTA_2),
            bgcolor="#d5e1f2", activebgcolor="#1d6fe0", bordercolor="#ffffff", tickcolor="#b9cbea",
            steps=[dict(label=str(s), method="animate", args=[[str(s)], cuadro]) for s in semanas])],
    )
    return fig
