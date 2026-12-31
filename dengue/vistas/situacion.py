"""Situación: qué pasa en el periodo elegido, frente a lo esperado y por territorio."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import config, datos, graficos, mapa, ui
from .. import indicadores as ind
from ..semanas import semanas_del_ano
from ..texto import lista, n, nombre_propio, pct, titular

NIVEL_PLURAL = {"departamento": "departamentos", "provincia": "provincias", "distrito": "distritos"}
# Medidas que se pueden elegir: etiqueta -> (columna, nombre en frases, clases del mapa)
MEDIDAS = {"Casos": ("casos", "casos", "anual"),
           "Signos de alarma": ("con_alarma", "casos con signos de alarma", "anual"),
           "Graves": ("graves", "casos graves", "semanal")}
SIN_COMPARAR = "Ninguno"
TEMA = config.COLOR_TEMA


def _kpis(df: pd.DataFrame, r: dict, f: ind.Filtros, desde: int, hasta: int) -> None:
    base = r["casos"] or 1
    v = r["variacion"]
    curva = {m: ind.serie_semanal(df, f.ano, hasta, m, desde).tolist() for m in ("casos", "con_alarma", "graves")}
    del_ano = df[(df["ano"] == f.ano) & (df["casos"] > 0)]
    distritos = (del_ano.groupby("semana")["ubigeo"].nunique().reindex(range(desde, hasta + 1), fill_value=0).tolist())
    tarjetas = [
        {"rotulo": "Casos notificados", "valor": n(r["casos"]), "icono": "casos", "curva": curva["casos"],
         "nota": (f"{'▲' if v > 0 else '▼'} {abs(v):,.1f} % vs. {f.ano - 1}" if v is not None else None),
         "tono": None if v is None else ("sube" if v > 0 else "baja"),
         "ayuda": f"Comparación con las semanas {desde} a {hasta} de {f.ano - 1}: {n(r['previo'])} casos."},
        {"rotulo": "Signos de alarma", "valor": n(r["con_alarma"]), "icono": "alarma", "curva": curva["con_alarma"],
         "color": TEMA["con_alarma"],
         "nota": f"{pct(r['con_alarma'] / base * 100)} del total"},
        {"rotulo": "Graves", "valor": n(r["graves"]), "icono": "grave", "curva": curva["graves"],
         "color": TEMA["graves"],
         "nota": f"{pct(r['graves'] / base * 100, 2)} del total"},
    ]
    if f.solo_confirmados:
        tarjetas.append({"rotulo": "Sin signos de alarma", "valor": n(r["sin_alarma"]), "icono": "confirmado",
                         "color": TEMA["confirmados"],
                         "nota": f"{pct(r['sin_alarma'] / base * 100)} del total"})
    else:
        tarjetas.append({"rotulo": "Confirmados", "valor": pct(r["confirmados"] / base * 100), "icono": "confirmado",
                         "color": TEMA["confirmados"],
                         "nota": f"{n(r['confirmados'])} casos"})
    tarjetas.append({"rotulo": "Semana pico", "icono": "pico", "color": TEMA["tiempo"],
                     "valor": f"SE {r['semana_pico']}" if r["semana_pico"] else "—",
                     "nota": f"{n(r['casos_pico'])} casos" if r["semana_pico"] else None})
    tarjetas.append({"rotulo": "Distritos con casos", "valor": n(r["distritos"]), "icono": "distrito",
                     "color": TEMA["territorio"],
                     "curva": distritos, "nota": f"semanas {desde} a {hasta}" if desde > 1 else f"hasta la SE {hasta}"})
    ui.indicadores(tarjetas)


def _parametros_canal() -> tuple[int, bool]:
    """Años de referencia y exclusión de epidémicos elegidos en la sección del canal."""
    return int(st.session_state.get("canal_anos", config.ANOS_CANAL)), bool(st.session_state.get("canal_excluir", True))


def _calcular_canal(df: pd.DataFrame, pais: pd.DataFrame, f: ind.Filtros, hasta: int) -> pd.DataFrame | None:
    n_anos, excluir = _parametros_canal()
    return ind.canal_endemico(df, f.ano, hasta, n_anos, min(config.MIN_ANOS_CANAL, n_anos),
                              anos_con_datos=sorted(pais["ano"].unique()),
                              factor_epidemico=config.FACTOR_EPIDEMICO if excluir else None,
                              ventana=max(config.VENTANA_CANAL, n_anos + 3))


def _canal(df: pd.DataFrame, pais: pd.DataFrame, f: ind.Filtros, desde: int, hasta: int,
           c: pd.DataFrame | None) -> None:
    otros = [a for a in sorted(pais["ano"].unique(), reverse=True) if a != f.ano]
    if st.session_state.get("canal_comparar", SIN_COMPARAR) not in [SIN_COMPARAR, *otros]:
        st.session_state["canal_comparar"] = SIN_COMPARAR
    util = c is not None and c["p75"].max() >= config.MIN_CASOS_CANAL

    if util:
        vistas = c.dropna(subset=["casos"])
        vistas = vistas[vistas["semana"].between(desde, hasta)]
        epidemia = int((vistas["zona"] == "Epidemia").sum())
        alarma = int((vistas["zona"] == "Alarma").sum())
        if epidemia:
            titulo = f"{epidemia} de {len(vistas)} semanas en zona de epidemia"
        elif alarma:
            titulo = f"Ninguna semana en zona de epidemia; {alarma} en alarma"
        else:
            titulo = "Todo el periodo por debajo de la zona de alarma"
        h, fuera = c.attrs["historia"], c.attrs["excluidos"]
        nota = f"Cuartiles semanales de {len(h)} años entre {h[0]} y {h[-1]}."
        if fuera:
            nota += f" Sin {lista(fuera, 'ni')}, por {'epidémico' if len(fuera) == 1 else 'epidémicos'}."
        ui.seccion("Canal endémico", titulo, nota, "canal")
    else:
        curva = ind.serie_semanal(df, f.ano, hasta, desde=desde)
        if curva.sum():
            titulo = (f"La semana {int(curva.idxmax())} fue la de más casos en {f.ano}, con {n(curva.max())} de "
                      f"los {n(curva.sum())}")
        else:
            titulo = f"Sin casos entre las semanas {desde} y {hasta} de {f.ano}"
        ui.seccion("Curva del año", titulo,
                   "No hay suficientes años previos para calcular el canal endémico con esta configuración."
                   if c is None else
                   "Con tan pocos casos en los años de referencia, el canal endémico no es informativo.", "canal")

    with ui.controles("canal"):
        a, b, d = st.columns([1, 1, 1.3])
        a.selectbox("Años de referencia", [5, 7, 10], index=1, key="canal_anos",
                    help="Cuántos años previos forman el canal.")
        comparar = b.selectbox("Comparar con", [SIN_COMPARAR, *otros], key="canal_comparar",
                               help="Superpone la curva de otro año.")
        d.toggle("Sin años epidémicos", value=True, key="canal_excluir",
                 help="Deja fuera los años cuyo total supera 2 veces la mediana de los años previos.")

    otra = None
    if comparar != SIN_COMPARAR:
        tope = min(ind.ultima_semana(pais, int(comparar)), semanas_del_ano(f.ano))
        otra = (int(comparar), ind.serie_semanal(df, int(comparar), tope))
    if util:
        ui.figura(graficos.canal(c, f.ano, comparar=otra, rango=(desde, hasta)))
        ui.semaforo(c, (desde, hasta))
        tabla = c.dropna(subset=["casos"]).rename(columns={"p25": "umbral_seguridad", "p50": "umbral_alarma",
                                                           "p75": "umbral_epidemia"})
        ui.ver_datos(tabla[["semana", "casos", "zona", "umbral_seguridad", "umbral_alarma", "umbral_epidemia"]]
                     .round(0), "canal_endemico")
    else:
        serie = ind.serie_semanal(df, f.ano, hasta, desde=desde)
        ui.figura(graficos.semanal(serie, f.ano))
        ui.ver_datos(serie.rename("casos").rename_axis("semana").reset_index(), "casos_por_semana")


def _mapa(pais: pd.DataFrame, f: ind.Filtros, desde: int, hasta: int) -> None:
    f_mapa = ind.Filtros(f.ano, f.cod_dep, None, f.solo_confirmados)
    nivel = f_mapa.nivel
    t = ind.tabla_geografica(ind.aplicar_ambito(pais, f_mapa), f.ano, hasta, nivel, desde)

    opciones = list(MEDIDAS)
    pob = datos.poblacion()
    con_tasa = pob is not None and nivel == "departamento" and (pob["ano"] == f.ano).any()
    if con_tasa:
        opciones.append("Tasa por 100 mil hab.")
    elegida = st.session_state.get("medida_mapa") or "Casos"
    if elegida not in opciones:
        elegida = "Casos"

    if elegida == "Tasa por 100 mil hab.":
        p = pob[pob["ano"] == f.ano].set_index("cod_dep")["poblacion"]
        valores = {c: v / p[c] * 1e5 for c, v in zip(t["codigo"], t["casos"]) if c in p.index and p[c]}
        clave, unidad, decimales, leyenda, frase, columna = "tasa", "por 100 mil hab.", 1, elegida, "casos", "casos"
    else:
        columna, frase, clave = MEDIDAS[elegida]
        valores, unidad, decimales, leyenda = dict(zip(t["codigo"], t[columna])), frase, 0, elegida

    orden = t.sort_values(columna, ascending=False)
    total = orden[columna].sum()
    if len(orden) and total:
        titulo = (f"{nombre_propio(orden['nombre'].iloc[0])} concentra el "
                  f"{pct(orden[columna].iloc[0] / total * 100, 0)} de los {frase}")
    else:
        titulo = f"Sin {frase} por {nivel} en este periodo"
    ui.seccion("Mapa", titulo, f"Colores de semáforo, de verde (pocos) a rojo (muchos), con clases fijas para comparar años. "
                               f"Límites: {config.FUENTE_LIMITES}.", "mapa")
    with ui.controles("mapa"):
        st.segmented_control("Mostrar en el mapa", opciones, default="Casos", key="medida_mapa")

    cortes, etiquetas = config.CLASES[clave]
    geo = datos.geo("departamentos" if nivel == "departamento" else "provincias")
    ui.figura(mapa.figura(geo, valores, cortes, etiquetas, prefijo=f.cod_dep, unidad=unidad,
                          decimales=decimales, titulo_leyenda=leyenda, alto=500, rampa=config.RAMPAS[columna]))


def _ranking(df: pd.DataFrame, f: ind.Filtros, desde: int, hasta: int) -> None:
    nivel = f.nivel
    t = ind.tabla_geografica(df, f.ano, hasta, nivel, desde)
    if t.empty:
        ui.seccion(f"Ranking de {NIVEL_PLURAL[nivel]}", f"Sin casos en {ui.ambito(f)} para este periodo de {f.ano}",
                   figura_="ranking")
        return
    t["nombre"] = t["nombre"].map(nombre_propio)
    opciones = [*MEDIDAS, "Aumento"]
    criterio = st.session_state.get("ranking_criterio") or "Casos"
    cuantos = int(st.session_state.get("ranking_cuantos", 10))

    if criterio == "Aumento":
        orden = t[(t["previo"] >= 10) & t["variacion"].notna()].sort_values("variacion", ascending=False)
        if len(orden) and orden["variacion"].iloc[0] > 0:
            titulo = f"{orden['nombre'].iloc[0]} es donde más crecen los casos: +{orden['variacion'].iloc[0]:,.0f} %"
        else:
            titulo = f"Ningún territorio aumenta frente a {f.ano - 1}"
        nota = f"Variación frente a las mismas semanas de {f.ano - 1}. Solo territorios con 10 o más casos ese año."
        fig = (graficos.ranking(orden, cuantos, "variacion", f"frente a {f.ano - 1}", "+,.0f", " %", TEMA["tiempo"])
               if len(orden) else None)
    else:
        columna, frase, _ = MEDIDAS[criterio]
        orden = t[t[columna] > 0].sort_values(columna, ascending=False)
        total = orden[columna].sum()
        tres = min(3, len(orden))
        titulo = (f"Los {tres} primeros reúnen el {pct(orden[columna].head(tres).sum() / total * 100, 0)} de los {frase}"
                  if len(orden) > 3 else f"{len(orden)} {NIVEL_PLURAL[nivel]} con {frase}")
        nota = f"Los {min(cuantos, len(orden))} {NIVEL_PLURAL[nivel]} con más {frase}."
        fig = graficos.ranking(orden, cuantos, columna, frase, color=TEMA[columna]) if len(orden) else None

    ui.seccion(f"Ranking de {NIVEL_PLURAL[nivel]}", titulo, nota, "ranking")
    with ui.controles("ranking"):
        a, b = st.columns([4, 1])
        a.segmented_control("Ordenar por", opciones, default="Casos", key="ranking_criterio")
        b.selectbox("Mostrar", [5, 10, 15, 20], index=1, key="ranking_cuantos")
    if fig is None:
        st.caption("No hay territorios que cumplan el criterio.")
    else:
        ui.figura(fig)


def _formas(r: dict, f: ind.Filtros, previo: dict | None = None) -> None:
    if not r["casos"]:
        ui.seccion("Formas clínicas", f"Sin casos en {ui.ambito(f)} para este periodo de {f.ano}", figura_="formas")
        return
    serios = (r["con_alarma"] + r["graves"]) / r["casos"] * 100
    titulo = (f"El {pct(serios)} de los casos tuvo signos de alarma o fue grave" if serios
              else "Ningún caso tuvo signos de alarma ni fue grave")
    if previo and previo["casos"]:
        antes = (previo["con_alarma"] + previo["graves"]) / previo["casos"] * 100
        if not antes and serios:
            titulo += f"; en {f.ano - 1} no hubo ninguno"
        elif abs(serios - antes) < 0.05:
            titulo += f", igual que en {f.ano - 1}"
        else:
            titulo += f", {'más' if serios > antes else 'menos'} que en {f.ano - 1} ({pct(antes)})"
    ui.seccion("Formas clínicas", titulo,
               f"Clasificación según el código CIE-10 notificado. Se compara con las mismas semanas de {f.ano - 1}.",
               "formas")
    ui.barra_partes([(nombre, r[clave], color) for (nombre, color), clave in
                     zip(config.FORMAS, ("sin_alarma", "con_alarma", "graves"))])
    if not f.solo_confirmados:
        ui.barra_partes([("Confirmados", r["confirmados"], TEMA["confirmados"]),
                         ("Probables", r["casos"] - r["confirmados"], "#c9d3e0")])
    ui.pictograma([(nombre, r[clave], color) for (nombre, color), clave in
                   zip(config.FORMAS, ("sin_alarma", "con_alarma", "graves"))])


def _tabla(df: pd.DataFrame, f: ind.Filtros, desde: int, hasta: int) -> None:
    niveles = {"departamento": ["Departamento", "Provincia", "Distrito"], "provincia": ["Provincia", "Distrito"],
               "distrito": ["Distrito"]}[f.nivel]
    elegido = st.session_state.get("tabla_nivel")
    nivel = (elegido if elegido in niveles else niveles[0]).lower()
    buscar = (st.session_state.get("tabla_buscar") or "").strip()

    t = ind.tabla_geografica(df, f.ano, hasta, nivel, desde)
    if not t.empty:
        dim = df[["cod_dep", "cod_prov", "ubigeo", "departamento", "provincia"]].drop_duplicates()
        if nivel == "provincia":
            t["contexto"] = t["codigo"].map(dim.drop_duplicates("cod_prov").set_index("cod_prov")["departamento"])
        elif nivel == "distrito":
            d = dim.drop_duplicates("ubigeo").set_index("ubigeo")
            t["contexto"] = (t["codigo"].map(d["provincia"]).map(nombre_propio) + ", "
                             + t["codigo"].map(d["departamento"]).map(nombre_propio))
        t["nombre"] = t["nombre"].map(nombre_propio)
        if nivel == "provincia":
            t["contexto"] = t["contexto"].map(nombre_propio)
    total = len(t)
    if buscar and not t.empty:
        t = t[t["nombre"].str.contains(buscar, case=False, regex=False)]

    if not total:
        titulo = f"Sin casos en {ui.ambito(f)} para este periodo de {f.ano}"
    else:
        sube = t.dropna(subset=["variacion"]).sort_values("variacion", ascending=False)
        if buscar:
            titulo = f"{len(t)} de {total} {NIVEL_PLURAL[nivel]} coinciden con «{buscar}»"
        elif len(sube) and sube["variacion"].iloc[0] > 0:
            titulo = (f"{total} {NIVEL_PLURAL[nivel]} con casos; el mayor aumento es "
                      f"{sube['nombre'].iloc[0]} (+{sube['variacion'].iloc[0]:,.0f} %)")
        elif not len(sube):
            titulo = f"{total} {NIVEL_PLURAL[nivel]} con casos; sin datos de {f.ano - 1} para comparar"
        else:
            titulo = f"{total} {NIVEL_PLURAL[nivel]} con casos; ninguno aumenta respecto a {f.ano - 1}"
    ui.seccion(f"Detalle por {nivel}", titulo, f"Variación frente a las mismas semanas de {f.ano - 1}. "
                                               "Un clic en el encabezado de una columna la ordena.", "tabla")
    with ui.controles("tabla"):
        a, b = st.columns([2, 3])
        a.segmented_control("Ver por", niveles, default=niveles[0], key="tabla_nivel")
        b.text_input("Buscar", key="tabla_buscar", placeholder=f"Nombre del {nivel}…")
    if t.empty:
        st.caption("No hay filas para mostrar.")
        return

    columnas = ["nombre", "casos", "pct_total", "variacion", "con_alarma", "graves", "pct_alarma_grave", "tendencia"]
    if nivel != "departamento":
        columnas.insert(1, "contexto")
    st.dataframe(
        t[columnas], hide_index=True, width="stretch", height=min(35 * (len(t) + 1) + 3, 528),
        column_config={
            "nombre": st.column_config.TextColumn(nivel.capitalize(), width="medium"),
            "contexto": st.column_config.TextColumn("Departamento" if nivel == "provincia" else "Provincia, departamento"),
            "casos": st.column_config.NumberColumn("Casos", format="%,d"),
            "pct_total": st.column_config.NumberColumn("% del total", format="%.1f %%"),
            "variacion": st.column_config.NumberColumn(f"Variación vs. {f.ano - 1}", format="%+,.1f %%",
                                                       help="Mismas semanas del año previo. Vacío si no hubo casos."),
            "con_alarma": st.column_config.NumberColumn("Con signos de alarma", format="%,d"),
            "graves": st.column_config.NumberColumn("Graves", format="%,d"),
            "pct_alarma_grave": st.column_config.NumberColumn("% con alarma o graves", format="%.1f %%"),
            "tendencia": st.column_config.AreaChartColumn("Curva semanal", y_min=0, width="medium",
                                                          help="Casos por semana. Cada fila usa su propia escala."),
        })
    st.download_button("Descargar CSV", t.drop(columns=["tendencia"]).to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"dengue_{nivel}_{f.ano}.csv", mime="text/csv")


def _hechos(df: pd.DataFrame, r: dict, f: ind.Filtros, desde: int, hasta: int, c: pd.DataFrame | None) -> list[str]:
    """Frases cortas para la cinta de la cabecera, calculadas con los filtros vigentes."""
    if not r["casos"]:
        return []
    h = [f"Semana pico: SE {r['semana_pico']} con {n(r['casos_pico'])} casos"]
    t = ind.tabla_geografica(df, f.ano, hasta, f.nivel, desde)
    if len(t):
        h.append(f"{nombre_propio(t['nombre'].iloc[0])} concentra el {pct(t['pct_total'].iloc[0], 0)} de los casos")
        sube = t[(t["previo"] >= 10) & t["variacion"].notna()].sort_values("variacion", ascending=False)
        if len(sube) and sube["variacion"].iloc[0] > 0:
            h.append(f"Mayor aumento: {nombre_propio(sube['nombre'].iloc[0])}, +{sube['variacion'].iloc[0]:,.0f} %")
    if c is not None:
        vistas = c.dropna(subset=["casos"])
        vistas = vistas[vistas["semana"].between(desde, hasta)]
        h.append(f"{int((vistas['zona'] == 'Epidemia').sum())} de {len(vistas)} semanas en zona de epidemia")
    h.append(f"{pct((r['con_alarma'] + r['graves']) / r['casos'] * 100)} con signos de alarma o graves")
    h.append(f"{n(r['graves'])} casos graves")
    h.append(f"{n(r['distritos'])} distritos con casos")
    if r["variacion"] is not None:
        h.append(f"{'▲' if r['variacion'] > 0 else '▼'} {abs(r['variacion']):,.1f} % frente a {f.ano - 1}")
    return h


def mostrar() -> None:
    f = ui.filtros()
    pais = datos.semanal()
    df = ind.aplicar_ambito(pais, f)
    ultima = ind.ultima_semana(pais, f.ano)
    desde, hasta = ind.periodo(f, ultima)
    r = ind.resumen(df, f.ano, hasta, desde)
    c = _calcular_canal(df, pais, f, ultima)
    util = c is not None and c["p75"].max() >= config.MIN_CASOS_CANAL
    zona_ultima = None
    if util and r["casos"]:
        vistas = c.dropna(subset=["casos"])
        vistas = vistas[vistas["semana"] <= hasta]
        zona_ultima = vistas.iloc[-1]["zona"] if len(vistas) else None

    completo = desde == 1 and hasta >= semanas_del_ano(f.ano)
    frase = titular(r, f.ano, hasta, completo, ui.ambito(f), None, resaltar=True, desde=desde)
    ui.encabezado("Situación", frase, zona_ultima, _hechos(df, r, f, desde, hasta, c if util else None))
    antiguedad = ui.semanas_de_antiguedad()
    if f.ano == datos.validacion()["ultimo_ano"] and antiguedad > config.SEMANAS_AVISO:
        ui.aviso(f"Los datos publicados por la fuente llegan hasta la {ui.corte()}: tienen {antiguedad} semanas "
                 "de antigüedad. En «Actualizar datos» se puede cargar una versión más reciente.")
    _kpis(df, r, f, desde, hasta)

    izquierda, derecha = st.columns([3, 2], gap="medium")
    with izquierda, ui.tarjeta("canal"):
        _canal(df, pais, f, desde, hasta, c)
    with derecha, ui.tarjeta("mapa"):
        _mapa(pais, f, desde, hasta)
    izquierda, derecha = st.columns([3, 2], gap="medium")
    with izquierda, ui.tarjeta("ranking"):
        _ranking(df, f, desde, hasta)
    with derecha, ui.tarjeta("formas"):
        _formas(r, f, ind.resumen(df, f.ano - 1, hasta, desde))
    with ui.tarjeta("detalle"):
        _tabla(df, f, desde, hasta)
