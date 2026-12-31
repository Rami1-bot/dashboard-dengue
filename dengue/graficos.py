"""Gráficos de Plotly. Un color, un significado: azul = lo que se lee; gris = contexto."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .config import (AZUL, AZUL_CLARO, AZUL_OSCURO, CATEGORIA_1, CATEGORIA_2, COLOR_ZONA, FORMAS, GRIS, REGLA,
                     TINTA, TINTA_2, ZONAS)

REJILLA = "#e8eef8"
# Años resaltados en las comparaciones: orden fijo, validado para daltonismo.
COLORES_COMPARAR = ["#1757ac", "#f47230", "#1a9e85", "#8a5cd0"]
ESCALA_AZUL = [[0.0, "#f3f8fe"], [0.2, "#cce3fd"], [0.4, "#84b9f3"], [0.6, "#338ced"],
               [0.8, "#1b64be"], [1.0, "#0e3d7e"]]


def _rgba(hex_: str, alfa: float) -> str:
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alfa})"


def _estilo(fig: go.Figure, alto: int, *, leyenda: bool = False, hover: str = "x unified") -> go.Figure:
    fig.update_layout(
        height=alto, margin=dict(l=0, r=8, t=8 if not leyenda else 30, b=0),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", font=dict(color=TINTA, size=13),
        showlegend=leyenda, hovermode=hover, separators=".,",
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#b9cbea", font=dict(color=TINTA, size=13)),
        legend=dict(orientation="h", x=0, y=1.02, xanchor="left", yanchor="bottom",
                    font=dict(size=12, color=TINTA_2), title_text=""),
    )
    fig.update_xaxes(showgrid=False, showline=True, linecolor=REGLA, ticks="", zeroline=False,
                     tickfont=dict(color=TINTA_2, size=12), title_font=dict(color=TINTA_2, size=12))
    fig.update_yaxes(gridcolor=REJILLA, zeroline=False, showline=False, ticks="", rangemode="tozero",
                     tickformat=",d", tickfont=dict(color=TINTA_2, size=12),
                     title_font=dict(color=TINTA_2, size=12))
    return fig


def canal(c: pd.DataFrame, ano: int, comparar: tuple[int, pd.Series] | None = None,
          rango: tuple[int, int] | None = None) -> go.Figure:
    """Canal endémico: zonas por cuartiles de los años previos y casos del año.

    `comparar` superpone la curva de otro año (año, serie semanal). `rango` sombrea
    las semanas fuera del periodo elegido.
    """
    total = len(c)
    extra = float(comparar[1].max()) if comparar is not None and len(comparar[1]) else 0
    techo = max(np.nanmax(c["casos"].fillna(0)), c["p75"].max(), extra, 1) * 1.1
    fig = go.Figure()
    limites = [c["p25"], c["p50"], c["p75"], pd.Series([techo] * total)]
    for nombre, limite, alfa in zip(ZONAS, limites, (0.30, 0.34, 0.36, 0.20)):
        fig.add_trace(go.Scatter(
            x=c["semana"], y=limite, mode="lines", line=dict(width=0), name=nombre,
            fill="tozeroy" if nombre == ZONAS[0] else "tonexty",
            fillcolor=_rgba(COLOR_ZONA[nombre], alfa), hoverinfo="skip"))
    if comparar is not None and len(comparar[1]):
        fig.add_trace(go.Scatter(
            x=list(comparar[1].index), y=comparar[1].to_numpy(), mode="lines", name=f"Casos {comparar[0]}",
            line=dict(color=AZUL, width=1.8, dash="dot"),
            hovertemplate=f"{comparar[0]}: <b>%{{y:,.0f}} casos</b><extra></extra>"))
    datos = c.dropna(subset=["casos"])
    fig.add_trace(go.Scatter(
        x=datos["semana"], y=datos["casos"], mode="lines", name=f"Casos {ano}",
        line=dict(color=AZUL_OSCURO, width=2.6),
        customdata=np.stack([datos["p25"], datos["p50"], datos["p75"], datos["zona"]], axis=-1),
        hovertemplate=("<b>%{y:,.0f} casos</b> · zona de %{customdata[3]}<br>"
                       "Umbrales: %{customdata[0]:,.0f} / %{customdata[1]:,.0f} / %{customdata[2]:,.0f}"
                       "<extra></extra>")))
    if len(datos):
        ult = datos.iloc[-1]
        fig.add_trace(go.Scatter(
            x=[ult["semana"]], y=[ult["casos"]], mode="markers", showlegend=False, hoverinfo="skip",
            marker=dict(size=10, color=AZUL_OSCURO, line=dict(color="#ffffff", width=2))))
        fig.add_annotation(x=ult["semana"], y=ult["casos"], text=f"SE {int(ult['semana'])}: {ult['casos']:,.0f}",
                           showarrow=False, xanchor="right" if ult["semana"] > total * 0.8 else "left",
                           xshift=-10 if ult["semana"] > total * 0.8 else 10, yshift=12,
                           font=dict(size=12, color=TINTA), bgcolor="rgba(255,255,255,0.8)")
    _estilo(fig, 400, leyenda=True)
    fig.update_xaxes(title_text="Semana epidemiológica", dtick=4, tick0=1, range=[0.5, total + 0.5],
                     hoverformat="d")
    fig.update_yaxes(range=[0, techo], title_text="Casos por semana")
    fig.update_layout(legend=dict(traceorder="normal"))
    for t in fig.data:
        if t.name == f"Casos {ano}":
            t.update(xhoverformat="d")
    fig.update_xaxes(tickprefix="", unifiedhovertitle=dict(text="Semana %{x}"))
    if rango and (rango[0] > 1 or rango[1] < total):
        for x0, x1 in ((0.5, rango[0] - 0.5), (rango[1] + 0.5, total + 0.5)):
            if x1 > x0:
                fig.add_vrect(x0=x0, x1=x1, fillcolor="#ffffff", opacity=0.72, line_width=0, layer="above")
        for x in (rango[0] - 0.5, rango[1] + 0.5):
            if 0.5 < x < total + 0.5:
                fig.add_vline(x=x, line_color="#4a628a", line_width=1, line_dash="dash")
    return fig


def semanal(serie: pd.Series, ano: int) -> go.Figure:
    """Casos por semana, sin canal (cuando falta historia para calcularlo)."""
    fig = go.Figure(go.Bar(x=serie.index, y=serie.values, marker_color=AZUL, name=f"Casos {ano}",
                           hovertemplate="<b>%{y:,.0f} casos</b><extra></extra>"))
    _estilo(fig, 400)
    fig.update_layout(bargap=0.15)
    fig.update_xaxes(title_text="Semana epidemiológica", dtick=4, tick0=1,
                     unifiedhovertitle=dict(text="Semana %{x}"))
    fig.update_yaxes(title_text="Casos por semana")
    if serie.max() < 8:
        fig.update_yaxes(dtick=1, range=[0, max(int(serie.max()), 1) + 0.5])
    return fig


def barras(x, y, titulo_y: str, alto: int = 220, unidad: str = "") -> go.Figure:
    """Barras simples de una sola serie."""
    fig = go.Figure(go.Bar(x=list(x), y=list(y), marker_color=AZUL,
                           hovertemplate=f"<b>%{{y:,.0f}}</b> {unidad}<extra></extra>"))
    _estilo(fig, alto)
    fig.update_layout(bargap=0.18)
    fig.update_xaxes(title_text="Semana epidemiológica", dtick=4, tick0=1,
                     unifiedhovertitle=dict(text="Semana %{x}"))
    fig.update_yaxes(title_text=titulo_y)
    return fig


def serie_historica(s: pd.DataFrame, ano: int, color: str = AZUL_OSCURO) -> go.Figure:
    """Serie continua de casos por semana. `s` trae fecha_semana, ano, semana y casos."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=s["fecha_semana"], y=s["casos"], mode="lines", line=dict(color=AZUL_CLARO, width=1.3),
        fill="tozeroy", fillcolor=_rgba(AZUL_CLARO, 0.28), name="Casos",
        customdata=np.stack([s["semana"], s["ano"]], axis=-1),
        hovertemplate="Semana %{customdata[0]} de %{customdata[1]}<br><b>%{y:,.0f} casos</b><extra></extra>"))
    sel = s[s["ano"] == ano]
    fig.add_trace(go.Scatter(x=sel["fecha_semana"], y=sel["casos"], mode="lines", name=str(ano),
                             line=dict(color=color, width=2), fill="tozeroy",
                             fillcolor=_rgba(color, 0.55), hoverinfo="skip"))
    _estilo(fig, 300, hover="closest")
    fig.update_xaxes(dtick="M24", tickformat="%Y")
    fig.update_yaxes(title_text="Casos por semana")
    return fig


def anual(a: pd.DataFrame, ano: int, logaritmica: bool = False, unidad: str = "casos",
          color: str = AZUL_OSCURO) -> go.Figure:
    """Casos por año, con el año elegido resaltado."""
    colores = [color if x == ano else GRIS for x in a["ano"]]
    maximo = a.loc[a["casos"].idxmax(), "ano"]
    textos = [f"{c:,.0f}" if x in (ano, maximo) else "" for x, c in zip(a["ano"], a["casos"])]
    fig = go.Figure(go.Bar(x=a["ano"], y=a["casos"], marker_color=colores, text=textos, textposition="outside",
                           textfont=dict(size=12, color=TINTA), cliponaxis=False, textangle=0,
                           constraintext="none",
                           hovertemplate=f"<b>%{{y:,.0f}} {unidad}</b><extra></extra>"))
    _estilo(fig, 330)
    fig.update_layout(bargap=0.2, margin=dict(t=24, r=40))
    fig.update_xaxes(dtick=5 if len(a) > 12 else 1, tick0=2000, tickangle=0, unifiedhovertitle=dict(text="%{x}"))
    fig.update_yaxes(title_text=f"{unidad.capitalize()} por año")
    if logaritmica:
        fig.update_yaxes(type="log", rangemode="normal", tickformat=",d", dtick=1,
                         title_text=f"{unidad.capitalize()} por año (escala logarítmica)")
    return fig


def _curvas_por_ano(tabla: pd.DataFrame, resaltados: list[int], titulo_y: str, etiqueta_al_final: bool) -> go.Figure:
    """Una línea por año: los resaltados en color y con su nombre; el resto en gris azulado."""
    fig = go.Figure()
    for a in tabla.index:
        if a in resaltados:
            continue
        fig.add_trace(go.Scatter(x=tabla.columns, y=tabla.loc[a], mode="lines", name=str(a),
                                 line=dict(color=GRIS, width=1), opacity=0.7, showlegend=False,
                                 hovertemplate=f"{a} · semana %{{x}}: %{{y:,.0f}}<extra></extra>"))
    presentes = [a for a in resaltados if a in tabla.index]
    for i, a in enumerate(presentes):
        principal = i == 0
        y = tabla.loc[a]
        color = COLORES_COMPARAR[i % len(COLORES_COMPARAR)]
        fig.add_trace(go.Scatter(x=tabla.columns, y=y, mode="lines", name=str(a),
                                 line=dict(color=color, width=3.0 if principal else 2.2),
                                 hovertemplate=f"<b>{a}</b> · semana %{{x}}: <b>%{{y:,.0f}}</b><extra></extra>"))
        x_et = tabla.columns[-1] if etiqueta_al_final else int(y.idxmax())
        fig.add_annotation(x=x_et, y=y.loc[x_et], text=f"<b>{a}</b>", showarrow=False, yshift=11,
                           xanchor="right" if etiqueta_al_final else "center",
                           font=dict(size=12, color=TINTA), bgcolor="rgba(255,255,255,0.8)")
    _estilo(fig, 330, leyenda=len(presentes) > 1, hover="closest")
    fig.update_xaxes(title_text="Semana epidemiológica", dtick=4, tick0=1)
    fig.update_yaxes(title_text=titulo_y)
    return fig


def temporadas(df: pd.DataFrame, resaltados: list[int], unidad: str = "casos") -> go.Figure:
    """Curva semanal de cada año, con los años elegidos resaltados."""
    tabla = df.groupby(["ano", "semana"])["casos"].sum().unstack(fill_value=0)
    return _curvas_por_ano(tabla, resaltados, f"{unidad.capitalize()} por semana", etiqueta_al_final=False)


def calor(m: pd.DataFrame) -> go.Figure:
    """Años por semanas. El color sigue una escala logarítmica para que se vean también los años bajos."""
    z = np.log10(m.to_numpy(dtype=float) + 1)
    marcas = [0, 10, 100, 1_000, 10_000]
    marcas = [v for v in marcas if v <= np.nanmax(m.to_numpy(dtype=float)) * 1.5] or [0]
    fig = go.Figure(go.Heatmap(
        z=z, x=list(m.columns), y=[str(a) for a in m.index], customdata=m.to_numpy(dtype=float),
        colorscale=ESCALA_AZUL, xgap=1, ygap=1, hoverongaps=False, zmin=0,
        hovertemplate="%{y}, semana %{x}<br><b>%{customdata:,.0f} casos</b><extra></extra>",
        colorbar=dict(title=dict(text="Casos por semana", font=dict(size=12, color=TINTA_2)), thickness=10,
                      len=0.6, outlinewidth=0, tickvals=[np.log10(v + 1) for v in marcas],
                      ticktext=[f"{v:,}" for v in marcas], tickfont=dict(size=11, color=TINTA_2))))
    _estilo(fig, 22 * len(m) + 50, hover="closest")
    fig.update_xaxes(title_text="Semana epidemiológica", dtick=4, tick0=1, showline=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, type="category", tickformat=None, dtick=1)
    return fig


def perfil(d: pd.DataFrame, orden: list[str]) -> go.Figure:
    """Casos por etapa de vida y sexo. `d` trae curso_vida, sexo y casos."""
    tabla = d.pivot_table(index="curso_vida", columns="sexo", values="casos", aggfunc="sum", fill_value=0)
    tabla = tabla.reindex([o for o in orden if o in tabla.index])
    fig = go.Figure()
    for sexo, nombre, color in (("F", "Mujeres", CATEGORIA_1), ("M", "Hombres", CATEGORIA_2)):
        if sexo in tabla.columns:
            fig.add_trace(go.Bar(y=tabla.index, x=tabla[sexo], name=nombre, orientation="h", marker_color=color,
                                 text=[f"{v:,.0f}" for v in tabla[sexo]], textposition="outside",
                                 textfont=dict(size=12, color=TINTA), cliponaxis=False,
                                 hovertemplate=f"{nombre}: <b>%{{x:,.0f}}</b><extra></extra>"))
    _estilo(fig, 60 * len(tabla) + 70, leyenda=True, hover="y unified")
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.08, margin=dict(r=60))
    fig.update_xaxes(showgrid=True, gridcolor=REJILLA, showline=False, tickformat=",d", title_text="Casos",
                     rangemode="tozero")
    fig.update_yaxes(autorange="reversed", showgrid=False, tickformat=None, tickfont=dict(color=TINTA, size=13))
    return fig


def gravedad_anual(a: pd.DataFrame, ano: int, solo_graves: bool = False) -> go.Figure:
    """Porcentaje de casos con signos de alarma o graves (o solo graves), por año."""
    a = a[a["casos"] > 0].copy()
    a["pct"] = (a["graves"] if solo_graves else a["con_alarma"] + a["graves"]) / a["casos"] * 100
    fig = go.Figure(go.Scatter(
        x=a["ano"], y=a["pct"], mode="lines+markers", line=dict(color=AZUL, width=2.4),
        marker=dict(size=[13 if x == ano else 6 for x in a["ano"]],
                    color=[AZUL_OSCURO if x == ano else AZUL for x in a["ano"]],
                    line=dict(color="#ffffff", width=2)),
        customdata=a[["casos"]].to_numpy(),
        hovertemplate="<b>%{y:.1f} %</b> de %{customdata[0]:,.0f} casos<extra></extra>"))
    sel = a[a["ano"] == ano]
    if len(sel):
        fig.add_annotation(x=ano, y=float(sel["pct"].iloc[0]),
                           text=f"<b>{ano}: {sel['pct'].iloc[0]:.{2 if solo_graves else 1}f} %</b>",
                           showarrow=False, yshift=14, font=dict(size=12, color=TINTA),
                           bgcolor="rgba(255,255,255,0.8)")
    _estilo(fig, 300)
    fig.update_xaxes(dtick=2, tick0=int(a["ano"].min()) if len(a) else 2000,
                     unifiedhovertitle=dict(text="%{x}"))
    fig.update_yaxes(title_text="% de casos graves" if solo_graves else "% con signos de alarma o graves",
                     tickformat=".1f" if solo_graves else ".0f", ticksuffix=" %")
    if solo_graves:
        fig.update_traces(hovertemplate="<b>%{y:.2f} %</b> de %{customdata[0]:,.0f} casos<extra></extra>")
    return fig


def ranking(t: pd.DataFrame, cuantos: int = 10, columna: str = "casos", unidad: str = "casos",
            formato: str = ",.0f", sufijo: str = "", color: str = AZUL) -> go.Figure:
    """Los primeros territorios según `columna`, de mayor a menor. `t` ya viene ordenada."""
    top = t.head(cuantos).iloc[::-1]
    fig = go.Figure(go.Bar(
        y=top["nombre"], x=top[columna], orientation="h", marker_color=color,
        text=[f"{v:{formato}}{sufijo}" for v in top[columna]], textposition="outside", cliponaxis=False,
        textfont=dict(size=12, color=TINTA),
        hovertemplate=f"<b>%{{x:{formato}}}{sufijo}</b> {unidad}<extra></extra>"))
    _estilo(fig, 34 * len(top) + 40, hover="y unified")
    fig.update_layout(bargap=0.32, margin=dict(r=72, t=4))
    fig.update_xaxes(visible=False, rangemode="tozero")
    fig.update_yaxes(showgrid=False, tickformat=None, tickfont=dict(color=TINTA, size=13), type="category")
    return fig


def acumulado(df: pd.DataFrame, resaltados: list[int], unidad: str = "casos") -> go.Figure:
    """Casos acumulados a lo largo del año, con los años elegidos resaltados."""
    tabla = df.groupby(["ano", "semana"])["casos"].sum().unstack(fill_value=0).cumsum(axis=1)
    return _curvas_por_ano(tabla, resaltados, f"{unidad.capitalize()} acumulados", etiqueta_al_final=True)


def variacion_anual(a: pd.DataFrame, ano: int) -> go.Figure:
    """Cambio porcentual de cada año frente al anterior: rojo si sube, azul si baja."""
    a = a.sort_values("ano").copy()
    a["var"] = a["casos"].pct_change() * 100
    a = a.dropna(subset=["var"])
    a = a[np.isfinite(a["var"])]
    colores = ["#dc3c3d" if v > 0 else AZUL for v in a["var"]]
    opacidad = [1.0 if x == ano else 0.55 for x in a["ano"]]
    textos = [f"{v:+,.0f} %" if (x == ano or abs(v) == a["var"].abs().max()) else "" for x, v in zip(a["ano"], a["var"])]
    fig = go.Figure(go.Bar(x=a["ano"], y=a["var"], marker=dict(color=colores, opacity=opacidad), text=textos,
                           textposition="outside", textfont=dict(size=12, color=TINTA), cliponaxis=False,
                           textangle=0, constraintext="none",
                           hovertemplate="<b>%{y:+,.1f} %</b> frente al año previo<extra></extra>"))
    _estilo(fig, 330)
    fig.update_layout(bargap=0.25, margin=dict(t=24, r=40))
    fig.add_hline(y=0, line_color="#8fa6c9", line_width=1)
    fig.update_xaxes(dtick=5, tick0=2000, tickangle=0, unifiedhovertitle=dict(text="%{x}"))
    fig.update_yaxes(title_text="Variación anual", tickformat="+,.0f", ticksuffix=" %", rangemode="normal")
    return fig


def piramide(p: pd.DataFrame, orden: list[str], porcentaje: bool = False) -> go.Figure:
    """Pirámide de casos por grupo quinquenal de edad: mujeres a la izquierda, hombres a la derecha."""
    tabla = p.pivot_table(index="grupo_edad", columns="sexo", values="casos", aggfunc="sum", fill_value=0)
    tabla = tabla.reindex([o for o in orden if o in tabla.index]).fillna(0)
    for sexo in ("F", "M"):
        if sexo not in tabla.columns:
            tabla[sexo] = 0
    if porcentaje:
        tabla = tabla / max(float(tabla[["F", "M"]].to_numpy().sum()), 1) * 100
    fmt = ".1f" if porcentaje else ",.0f"
    sufijo = " %" if porcentaje else ""
    tope = max(tabla["F"].max(), tabla["M"].max(), 0.1 if porcentaje else 1)
    magnitud = 10 ** np.floor(np.log10(tope))
    tope = float(np.ceil(tope / magnitud * 2) / 2 * magnitud)      # límite redondo: 2,761 -> 3,000
    fig = go.Figure()
    fig.add_trace(go.Bar(y=tabla.index, x=-tabla["F"], orientation="h", name="Mujeres", marker_color=CATEGORIA_1,
                         customdata=tabla["F"], hovertemplate=f"Mujeres: <b>%{{customdata:{fmt}}}{sufijo}</b><extra></extra>"))
    fig.add_trace(go.Bar(y=tabla.index, x=tabla["M"], orientation="h", name="Hombres", marker_color=CATEGORIA_2,
                         customdata=tabla["M"], hovertemplate=f"Hombres: <b>%{{customdata:{fmt}}}{sufijo}</b><extra></extra>"))
    _estilo(fig, 24 * len(tabla) + 80, leyenda=True, hover="y unified")
    marcas = np.linspace(-tope, tope, 5)
    fig.update_layout(barmode="relative", bargap=0.14)
    fig.update_xaxes(showgrid=True, gridcolor=REJILLA, showline=False,
                     title_text="% del total de casos" if porcentaje else "Casos", range=[-tope * 1.08, tope * 1.08],
                     tickvals=marcas, ticktext=[f"{abs(v):{fmt}}{sufijo}" for v in marcas])
    fig.update_yaxes(showgrid=False, tickformat=None, type="category", title_text="Edad (años)",
                     tickfont=dict(color=TINTA, size=12))
    return fig


def formas_por_etapa(t: pd.DataFrame) -> go.Figure:
    """Composición por forma clínica en cada etapa de vida (cada barra suma 100 %)."""
    base = t["casos"].where(t["casos"] > 0)
    partes = [(FORMAS[0][0], (t["casos"] - t["con_alarma"] - t["graves"]) / base * 100, FORMAS[0][1]),
              (FORMAS[1][0], t["con_alarma"] / base * 100, FORMAS[1][1]),
              (FORMAS[2][0], t["graves"] / base * 100, FORMAS[2][1])]
    fig = go.Figure()
    for nombre, valores, color in partes:
        fig.add_trace(go.Bar(y=t["etapa"], x=valores, orientation="h", name=nombre,
                             marker=dict(color=color, line=dict(color="#ffffff", width=2)),
                             text=[f"{v:.0f} %" if v >= 7 else "" for v in valores.fillna(0)],
                             textposition="inside", insidetextanchor="middle",
                             textfont=dict(size=12, color="#ffffff"),
                             hovertemplate=f"{nombre}: <b>%{{x:.1f}} %</b><extra></extra>"))
    _estilo(fig, 40 * len(t) + 70, leyenda=True, hover="y unified")
    fig.update_layout(barmode="stack", bargap=0.3, legend=dict(traceorder="normal"))
    fig.update_xaxes(visible=False, range=[0, 100])
    fig.update_yaxes(autorange="reversed", showgrid=False, tickformat=None, type="category",
                     tickfont=dict(color=TINTA, size=13))
    return fig
