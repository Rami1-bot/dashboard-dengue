"""Histórico: la serie completa, la comparación entre años y la estacionalidad."""
from __future__ import annotations

import streamlit as st

from .. import config, datos, graficos, ui
from .. import indicadores as ind
from ..texto import lista, n, pct

# etiqueta -> (columna, nombre en frases)
MEDIDAS = {"Casos": ("casos", "casos"), "Signos de alarma": ("con_alarma", "casos con signos de alarma"),
           "Graves": ("graves", "casos graves")}


def mostrar() -> None:
    f = ui.filtros()
    todo = ind.aplicar_ambito(datos.semanal(), f)
    if todo["casos"].sum() == 0:
        ui.encabezado("Histórico", f"No hay casos notificados en {ui.ambito(f)} desde 2000.")
        return
    primero, ultimo = int(todo["ano"].min()), int(todo["ano"].max())

    # ---- Lo elegido en los controles (se lee antes de dibujarlos, para que el titular lo refleje)
    medida = st.session_state.get("hist_medida") or "Casos"
    columna, frase = MEDIDAS[medida]
    rango = st.session_state.get("hist_anos", (primero, ultimo))
    rango = (max(primero, int(rango[0])), min(ultimo, int(rango[1])))
    disponibles = [a for a in range(rango[1], rango[0] - 1, -1) if a != f.ano]
    guardados = st.session_state.get("hist_comparar")
    comparar = ([a for a in guardados if a in disponibles] if guardados is not None
                else [a for a in (f.ano - 1,) if a in disponibles])
    st.session_state["hist_comparar"] = comparar
    resaltados = [f.ano, *comparar]
    logaritmica = bool(st.session_state.get("hist_log", False))
    color = "#0e3d7e" if columna == "casos" else config.COLOR_TEMA[columna]

    df = ind.con_medida(todo, columna)
    df = df[df["ano"].between(*rango)]
    anual = ind.casos_por_ano(df)
    if anual["casos"].sum() == 0:
        ui.encabezado("Histórico", f"No hay {frase} en {ui.ambito(f)} entre {rango[0]} y {rango[1]}.")
    else:
        mayor = anual.loc[anual["casos"].idxmax()]
        del_ano = int(anual.loc[anual["ano"] == f.ano, "casos"].sum())
        puesto = int((anual["casos"] > del_ano).sum()) + 1
        titular = (f"*{int(mayor['ano'])}* es el año con más {frase} entre {rango[0]} y {rango[1]}, con "
                   f"*{n(mayor['casos'])}*.")
        if del_ano and int(mayor["ano"]) != f.ano:
            titular += f" El año *{f.ano}* ocupa el puesto {puesto} de {len(anual)}, con {n(del_ano)} {frase}."
        cambios_h = anual.sort_values("ano").assign(var=lambda x: x["casos"].pct_change() * 100)
        v_h = cambios_h.loc[cambios_h["ano"] == f.ano, "var"]
        hechos = [f"Año con más {frase}: {int(mayor['ano'])}, con {n(mayor['casos'])}",
                  f"El año {f.ano} ocupa el puesto {puesto} de {len(anual)}",
                  f"{n(anual['casos'].sum())} {frase} entre {rango[0]} y {rango[1]}",
                  f"{pct(df.loc[df['semana'] <= 26, 'casos'].sum() / df['casos'].sum() * 100, 0)} en la primera mitad del año"]
        if len(v_h) and v_h.notna().iloc[0] and abs(v_h.iloc[0]) != float("inf"):
            hechos.append(f"{'▲' if v_h.iloc[0] > 0 else '▼'} {abs(v_h.iloc[0]):,.0f} % en {f.ano} frente a {f.ano - 1}")
        ui.encabezado("Histórico", titular, hechos=hechos)

    with ui.tarjeta("controles_hist"):
        total_h = int(anual["casos"].sum())
        ui.seccion("Explorar", f"{n(total_h)} {frase} entre {rango[0]} y {rango[1]} en {ui.ambito(f)}" if total_h
                   else f"Sin {frase} entre {rango[0]} y {rango[1]} en {ui.ambito(f)}",
                   "Estos selectores cambian todos los gráficos de la página.", "filtro")
        a, b = st.columns([3, 2], gap="medium")
        a.slider("Periodo", primero, ultimo, (primero, ultimo), key="hist_anos")
        b.segmented_control("Medida", list(MEDIDAS), default="Casos", key="hist_medida")
        a, b = st.columns([3, 2], gap="medium")
        a.multiselect(f"Comparar {f.ano} con", disponibles, key="hist_comparar", max_selections=3,
                      placeholder="Elegir hasta 3 años")
        b.toggle("Escala logarítmica en «Año por año»", key="hist_log",
                 help="Útil cuando un año epidémico aplasta al resto.")
    if anual["casos"].sum() == 0:
        return

    with ui.tarjeta("serie"):
        serie = df.groupby(["fecha_semana", "ano", "semana"], as_index=False)["casos"].sum()
        tope = serie.loc[serie["casos"].idxmax()]
        ui.seccion("Serie completa", f"La semana con más {frase} fue la semana {int(tope['semana'])} de "
                                     f"{int(tope['ano'])}, con {n(tope['casos'])}",
                   f"{frase.capitalize()} por semana, {rango[0]} a {rango[1]}. Resaltado, {f.ano}.", "tendencia")
        ui.figura(graficos.serie_historica(serie, f.ano, color))

    izquierda, derecha = st.columns(2, gap="medium")
    with izquierda, ui.tarjeta("anual"):
        ui.seccion("Año por año", f"{f.ano} ocupa el puesto {puesto} de {len(anual)} años" if del_ano
                   else f"{f.ano} no tiene {frase} en este ámbito o periodo",
                   "Escala logarítmica." if logaritmica else None, "calendario")
        ui.figura(graficos.anual(anual, f.ano, logaritmica, frase, color))
        ui.ver_datos(anual[["ano", "casos"]].rename(columns={"ano": "año", "casos": columna}), "por_ano")
    with derecha, ui.tarjeta("temporadas"):
        del_ano_sem = df[df["ano"] == f.ano].groupby("semana")["casos"].sum()
        ui.seccion("Temporadas", f"El pico de {f.ano} llegó en la semana {int(del_ano_sem.idxmax())}"
                   if len(del_ano_sem) and del_ano_sem.max() > 0 else "Curva semanal de cada año",
                   f"Resaltados: {lista(resaltados)}. El resto, en gris azulado.", "canal")
        ui.figura(graficos.temporadas(df, resaltados, frase))

    izquierda, derecha = st.columns(2, gap="medium")
    with izquierda, ui.tarjeta("acumulado"):
        previo = int(anual.loc[anual["ano"] == f.ano - 1, "casos"].sum())
        if del_ano and previo:
            titulo = (f"{f.ano} cerró con {n(abs(del_ano - previo))} {frase} "
                      f"{'más' if del_ano > previo else 'menos'} que {f.ano - 1}")
        elif del_ano:
            acum = df[df["ano"] == f.ano].groupby("semana")["casos"].sum().sort_index().cumsum()
            mitad = int((acum >= del_ano / 2).idxmax())
            titulo = f"{f.ano} acumuló {n(del_ano)} {frase}; la mitad, hasta la semana {mitad}"
        else:
            titulo = f"{f.ano} no acumuló {frase} en {ui.ambito(f)}"
        ui.seccion("Acumulado", titulo, f"Resaltados: {lista(resaltados)}.", "acumulado")
        ui.figura(graficos.acumulado(df, resaltados, frase))
    with derecha, ui.tarjeta("variacion"):
        cambios = anual.sort_values("ano").assign(var=lambda x: x["casos"].pct_change() * 100)
        del_ano_var = cambios.loc[cambios["ano"] == f.ano, "var"]
        if len(del_ano_var) and del_ano_var.notna().iloc[0] and abs(del_ano_var.iloc[0]) != float("inf"):
            v = float(del_ano_var.iloc[0])
            titulo = f"En {f.ano} hubo {abs(v):,.0f} % {'más' if v > 0 else 'menos'} {frase} que en {f.ano - 1}"
        else:
            validos = cambios[cambios["var"].notna() & (cambios["var"].abs() != float("inf"))]
            if len(validos):
                salto = validos.loc[validos["var"].idxmax()]
                titulo = (f"Sin año previo para comparar {f.ano}; el mayor salto fue en {int(salto['ano'])}, "
                          f"con +{salto['var']:,.0f} %")
            else:
                titulo = f"Sin años consecutivos con {frase} para comparar"
        ui.seccion("Variación interanual", titulo, "En rojo, los años en que subieron; en azul, los que bajaron.",
                   "variacion")
        ui.figura(graficos.variacion_anual(anual, f.ano))

    with ui.tarjeta("calor"):
        primer_semestre = df.loc[df["semana"] <= 26, "casos"].sum() / df["casos"].sum() * 100
        ui.seccion("Estacionalidad", f"El {pct(primer_semestre, 0)} de los {frase} se notifica en la primera mitad del año",
                   "Años en filas, semanas en columnas. Escala de color logarítmica, para que los años con pocos "
                   "casos también se distingan.", "calor")
        matriz = ind.matriz_ano_semana(df)
        ui.figura(graficos.calor(matriz))
        ui.ver_datos(matriz.rename(columns=lambda s: f"SE {s}").rename_axis("año").reset_index(),
                     "por_ano_y_semana")
