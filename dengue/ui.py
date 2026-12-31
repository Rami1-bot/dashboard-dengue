"""Piezas de interfaz compartidas por las páginas."""
from __future__ import annotations

import datetime as dt
import html
from contextlib import contextmanager

import pandas as pd
import streamlit as st

from . import config, datos
from .iconos import chispa, cien_figuras, escena, figura_persona, icono
from .indicadores import Filtros
from .texto import inicial_mayuscula, nombre_propio


def filtros() -> Filtros:
    return st.session_state["filtros"]


def corte() -> str:
    v = datos.validacion()
    return f"semana {v['ultima_semana']} de {v['ultimo_ano']}"


def semanas_de_antiguedad(hoy: dt.date | None = None) -> int:
    """Semanas transcurridas desde el fin de la última semana con datos."""
    fin = dt.date.fromisoformat(datos.validacion()["ultima_fecha_semana"]) + dt.timedelta(days=6)
    return max(0, ((hoy or dt.date.today()) - fin).days // 7)


def ambito(f: Filtros) -> str:
    """'todo el país', 'el departamento de Piura' o 'la provincia de Sullana (Piura)'."""
    dim = datos.semanal()
    if f.cod_prov:
        fila = dim.loc[dim["cod_prov"] == f.cod_prov].iloc[0]
        return f"la provincia de {nombre_propio(fila['provincia'])} ({nombre_propio(fila['departamento'])})"
    if f.cod_dep:
        fila = dim.loc[dim["cod_dep"] == f.cod_dep].iloc[0]
        return f"el departamento de {nombre_propio(fila['departamento'])}"
    return "todo el país"


def lugar(f: Filtros) -> str:
    """Nombre corto del ámbito para las etiquetas: 'Perú', 'Piura' o 'Sullana, Piura'."""
    dim = datos.semanal()
    if f.cod_prov:
        fila = dim.loc[dim["cod_prov"] == f.cod_prov].iloc[0]
        return f"{nombre_propio(fila['provincia'])}, {nombre_propio(fila['departamento'])}"
    if f.cod_dep:
        return nombre_propio(dim.loc[dim["cod_dep"] == f.cod_dep, "departamento"].iloc[0])
    return "Perú"


ICONO_PAGINA = {"Situación": "situacion", "Mapa animado": "pelicula", "Histórico": "tendencia",
                "Perfil de los casos": "casos", "Datos y método": "datos", "Actualizar datos": "actualizar"}


def encabezado(pagina: str, titular: str, zona: str | None = None, hechos: list[str] | None = None) -> None:
    """Franja azul con el titular dinámico de la página, las etiquetas de contexto y una cinta de datos.

    En `titular`, lo que va entre asteriscos (*así*) se resalta. `hechos` son frases cortas, calculadas con
    los filtros vigentes, que pasan en una cinta animada al pie de la franja.
    """
    f = filtros()
    texto = html.escape(titular)
    partes = texto.split("*")
    texto = "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(partes)) if len(partes) % 2 else texto
    chips = []
    if zona:
        chips.append(f'<span class="chip chip-zona zona-{zona.lower().replace("é", "e")}">Zona de {zona.lower()}</span>')
    chips.append(f'<span class="chip">{html.escape(lugar(f))} · {f.ano}</span>')
    if f.semana_ini > 1 or f.semana_fin < 53:
        chips.append(f'<span class="chip chip-filtro">Semanas {f.semana_ini} a {f.semana_fin}</span>')
    chips += [f'<span class="chip">{"Solo confirmados" if f.solo_confirmados else "Confirmados y probables"}</span>',
              f'<span class="chip">Datos hasta la {corte()}</span>',
              f'<span class="chip">Fuente: <a href="{config.FUENTE_URL}" target="_blank">CDC-MINSA, datos abiertos</a></span>']
    cinta = ""
    if hechos:
        tramo = "".join(f'<span class="cinta-item"><span class="cinta-punto"></span>{html.escape(h)}</span>'
                        for h in hechos)
        cinta = (f'<div class="cinta" title="Datos calculados con los filtros vigentes">'
                 f'<div class="cinta-pista" style="animation-duration:{max(28, 7 * len(hechos))}s">{tramo}{tramo}</div></div>')
    st.html(f'<div class="hero{" con-cinta" if cinta else ""}">{escena()}'
            f'<div class="hero-kicker">{icono(ICONO_PAGINA.get(pagina, "situacion"), 15, "#8ec5ff")}'
            f'{html.escape(pagina)}</div>'
            f'<h1 class="hero-titulo">{texto}</h1><div class="hero-chips">{"".join(chips)}</div>{cinta}</div>')


def _suave(color: str, alfa: float = 0.13) -> str:
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alfa})"


def indicadores(tarjetas: list[dict], columnas: int | None = None) -> None:
    """Fila de indicadores.

    Cada tarjeta: rotulo, valor, nota (opcional), tono ('sube', 'baja' o None), ayuda, icono (opcional),
    color (el del tema que representa) y curva (valores por semana, opcional) que se dibuja como mini-gráfico.
    """
    bloques = []
    for i, t in enumerate(tarjetas):
        color = t.get("color", config.AZUL)
        principal = i == 0
        nota = (f'<div class="kpi-nota {t.get("tono") or ""}">{html.escape(t["nota"])}</div>' if t.get("nota") else "")
        figura_ = (f'<span class="kpi-icono">{icono(t["icono"], 20, "#ffffff" if principal else color)}</span>'
                   if t.get("icono") else "")
        curva = chispa(t["curva"], "#cfe5ff" if principal else color) if t.get("curva") else ""
        estilo = "" if principal else f' style="--acento:{color};--acento-suave:{_suave(color)}"'
        bloques.append(f'<div class="kpi{" kpi-principal" if principal else ""}"{estilo} '
                       f'title="{html.escape(t.get("ayuda", ""))}">'
                       f'<div class="kpi-rotulo">{html.escape(t["rotulo"])}</div>'
                       f'<div class="kpi-cabeza"><div class="kpi-valor">{html.escape(t["valor"])}</div>{figura_}</div>'
                       f'{nota}{curva}</div>')
    estilo = f' style="grid-template-columns: repeat({columnas}, minmax(0, 1fr))"' if columnas else ""
    st.html(f'<div class="kpis"{estilo}>{"".join(bloques)}</div>')


def aviso(texto: str) -> None:
    """Nota breve sobre los datos, en una franja azul claro."""
    st.html(f'<div class="aviso"><span class="aviso-punto"></span>{html.escape(texto)}</div>')


def seccion(etiqueta: str, titulo: str, nota: str | None = None, figura_: str | None = None) -> None:
    """Cabecera de una sección: icono y etiqueta fija, título con la conclusión y nota de método."""
    st.html(f'<div class="sec"><span class="sec-kicker">{icono(figura_, 14) if figura_ else ""}{html.escape(etiqueta)}</span>'
            f'<h3 class="sec-titulo">{html.escape(titulo)}</h3>'
            + (f'<p class="sec-nota">{html.escape(nota)}</p>' if nota else "") + "</div>")


def semaforo(canal: pd.DataFrame, rango: tuple[int, int] | None = None) -> None:
    """Una celda por semana, pintada con la zona del canal endémico en que cayó.

    Con `rango`, las semanas fuera del periodo elegido se atenúan y no entran en el conteo.
    """
    desde, hasta = rango or (1, len(canal))
    celdas = []
    for fila in canal.itertuples():
        fuera = " sem-fuera" if not desde <= fila.semana <= hasta else ""
        if fila.zona is None or fila.casos != fila.casos:
            celdas.append(f'<span class="sem sem-vacia{fuera}" title="Semana {fila.semana}: sin datos"></span>')
        else:
            clase = fila.zona.lower().replace("é", "e")
            celdas.append(f'<span class="sem zona-{clase}{fuera}" title="Semana {fila.semana}: {fila.casos:,.0f} casos, '
                          f'zona de {fila.zona.lower()}"></span>')
    vistas = canal.dropna(subset=["casos"])
    vistas = vistas[vistas["semana"].between(desde, hasta)]
    conteo = "".join(f'<span class="sem-item"><span class="sem-punto zona-{z.lower().replace("é", "e")}"></span>'
                     f'{z}: {int((vistas["zona"] == z).sum())}</span>' for z in config.ZONAS)
    st.html(f'<div class="semaforo"><div class="sem-titulo">Semana a semana</div>'
            f'<div class="sem-fila">{"".join(celdas)}</div>'
            f'<div class="sem-escala"><span>SE 1</span><span>SE {len(canal)}</span></div>'
            f'<div class="sem-leyenda">{conteo}</div></div>')


def barra_partes(partes: list[tuple[str, float, str]], unidad: str = "casos") -> None:
    """Un todo dividido en partes: barra segmentada y la lista con cada cifra. partes: (nombre, valor, color)."""
    total = sum(v for _, v, _ in partes) or 1
    tramos = "".join(f'<span class="seg" style="flex:{max(v / total, 0.006):.4f};background:{c}" '
                     f'title="{html.escape(nom)}: {v:,.0f} {unidad}"></span>' for nom, v, c in partes)
    filas = "".join(f'<div class="seg-fila"><span class="seg-punto" style="background:{c}"></span>'
                    f'<span class="seg-nombre">{html.escape(nom)}</span>'
                    f'<span class="seg-valor">{v:,.0f}</span><span class="seg-pct">{v / total * 100:.1f} %</span></div>'
                    for nom, v, c in partes)
    st.html(f'<div class="segmentos"><div class="seg-barra">{tramos}</div>{filas}</div>')


def pictograma(partes: list[tuple[str, float, str]], titulo: str = "De cada 100 casos") -> None:
    """Cien muñequitos coloreados según el peso de cada parte (nombre, valor, color)."""
    if not sum(v for _, v, _ in partes):
        return
    imagen, cuenta = cien_figuras(partes)
    leyenda = "".join(f'<span class="picto-item"><span class="seg-punto" style="background:{c}"></span>'
                      f'<b>{k}</b> {html.escape(nom.lower())}</span>' for (nom, _, c), k in zip(partes, cuenta))
    st.html(f'<div class="picto"><div class="picto-titulo">{html.escape(titulo)}</div>{imagen}'
            f'<div class="picto-leyenda">{leyenda}</div></div>')


def personajes(grupos: list[list[dict]]) -> None:
    """Fila de muñequitos con su cifra. Cada grupo es una lista de dict: nombre, valor, color, alto, tipo, destacado."""
    bloques = []
    for grupo in grupos:
        figuras = "".join(
            f'<div class="pj{" pj-top" if p.get("destacado") else ""}">'
            f'{figura_persona(p["color"], p.get("alto", 64), p.get("tipo", "adulto"), saluda=bool(p.get("destacado")), orden=p.get("orden", 0))}'
            f'<div class="pj-valor">{html.escape(p["valor"])}</div>'
            f'<div class="pj-nombre">{html.escape(p["nombre"])}</div></div>' for p in grupo)
        bloques.append(f'<div class="pj-grupo">{figuras}</div>')
    st.html(f'<div class="pj-fila">{"".join(bloques)}</div>')


COLORES_FLUJO = [config.COLOR_TEMA[k] for k in ("casos", "territorio", "tiempo", "con_alarma", "confirmados")]


def flujo(pasos: list[tuple[str, str, str, str]]) -> None:
    """Diagrama de pasos encadenados. pasos: (icono, nombre, cifra, descripción)."""
    cajas = []
    for i, (ico, nombre, cifra, descripcion) in enumerate(pasos):
        if i:
            cajas.append('<div class="flujo-flecha">→</div>')
        color = COLORES_FLUJO[i % len(COLORES_FLUJO)]
        cajas.append(f'<div class="flujo-paso" style="--acento:{color}">'
                     f'<div class="flujo-icono">{icono(ico, 22, "#ffffff")}</div>'
                     f'<div class="flujo-nombre">{html.escape(nombre)}</div>'
                     f'<div class="flujo-cifra">{html.escape(cifra)}</div>'
                     f'<div class="flujo-desc">{html.escape(descripcion)}</div></div>')
    st.html(f'<div class="flujo">{"".join(cajas)}</div>')


@contextmanager
def controles(clave: str):
    """Franja de selectores de una sección."""
    with st.container(key=f"controles_{clave}"):
        yield


@contextmanager
def tarjeta(clave: str):
    """Contenedor blanco con borde y sombra suave. En una fila de columnas, todas quedan de la misma altura."""
    with st.container(key=f"tarjeta_{clave}", height="stretch"):
        yield


def figura(fig, clave: str | None = None) -> None:
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=clave)


def ver_datos(tabla: pd.DataFrame, nombre: str, **kwargs) -> None:
    """Tabla detrás de un gráfico: todo valor se puede leer sin pasar el cursor."""
    with st.expander("Ver datos"):
        st.dataframe(tabla, hide_index=True, width="stretch", **kwargs)
        st.download_button("Descargar CSV", tabla.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"{nombre}.csv", mime="text/csv", key=f"dl_{nombre}")
