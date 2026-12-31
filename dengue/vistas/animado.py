"""Mapa animado: el año elegido, semana a semana. Se genera desde los datos."""
from __future__ import annotations

import streamlit as st

from .. import config, datos, graficos, mapa, ui
from .. import indicadores as ind
from ..texto import n

MODOS = ["Casos de la semana", "Acumulado del año"]
VELOCIDADES = {"Lenta": 700, "Normal": 350, "Rápida": 140}      # milisegundos por semana


def mostrar() -> None:
    f = ui.filtros()
    pais = datos.semanal()
    desde, hasta = ind.periodo(f, ind.ultima_semana(pais, f.ano))
    ambito = ind.Filtros(f.ano, f.cod_dep, None, f.solo_confirmados)     # el mapa no baja a distrito
    df = ind.aplicar_ambito(pais, ambito)
    df = df[(df["ano"] == f.ano) & df["semana"].between(desde, hasta)]

    if df["casos"].sum() == 0:
        ui.encabezado("Mapa animado", f"No hay casos notificados en {ui.ambito(ambito)} en {f.ano}.")
        return

    clave = "cod_prov" if f.cod_dep else "cod_dep"
    territorios = "provincias" if f.cod_dep else "departamentos"
    semanal = (df.groupby(["semana", clave])["casos"].sum().unstack(fill_value=0)
               .reindex(range(desde, hasta + 1), fill_value=0))
    por_semana = semanal.sum(axis=1)
    pico = int(por_semana.idxmax())
    extension = (semanal > 0).sum(axis=1)
    ui.encabezado("Mapa animado",
                  f"El pico de {f.ano} llegó en la *semana {pico}*: *{n(por_semana.max())} casos* en "
                  f"{int(extension[pico])} {territorios}.",
                  hechos=[f"Semana pico: SE {pico} con {n(por_semana.max())} casos",
                          f"Hasta {int(extension.max())} {territorios} con casos a la vez",
                          f"{n(por_semana.sum())} casos en {len(por_semana)} semanas",
                          f"{int((por_semana > 0).sum())} semanas con al menos un caso"])

    izquierda, derecha = st.columns([3, 2], gap="medium")
    with izquierda, ui.tarjeta("animacion"):
        ui.seccion("Película del año", f"{f.ano}, semana a semana",
                   "«Reproducir» avanza una semana por cuadro; la barra permite ir a cualquier semana.", "pelicula")
        with ui.controles("animacion"):
            a, b = st.columns([3, 2])
            modo = a.segmented_control("Medida", MODOS, default=MODOS[0], key="anim_modo") or MODOS[0]
            velocidad = b.segmented_control("Velocidad", list(VELOCIDADES), default="Normal",
                                            key="anim_velocidad") or "Normal"
        acumulado = modo == MODOS[1]
        tabla = semanal.cumsum() if acumulado else semanal
        totales = tabla.sum(axis=1)
        sufijo = "casos acumulados" if acumulado else "casos en la semana"
        rotulos = {int(s): f"Semana {int(s)} de {f.ano} · {n(totales[s])} {sufijo}" for s in tabla.index}
        cortes, etiquetas = config.CLASES["anual" if acumulado else "semanal"]
        fig = mapa.animacion(datos.geo(territorios), {int(s): fila.to_dict() for s, fila in tabla.iterrows()},
                             cortes, etiquetas, prefijo=f.cod_dep, rotulos=rotulos,
                             titulo_leyenda="Casos acumulados" if acumulado else "Casos por semana",
                             ms=VELOCIDADES[velocidad])
        ui.figura(fig)
    with derecha:
        with ui.tarjeta("extension"):
            mayor = int(extension.idxmax())
            ui.seccion("Extensión", f"Hasta {int(extension.max())} {territorios} con casos a la vez (semana {mayor})",
                       "Territorios con al menos un caso en cada semana.", "extension")
            tabla_ver = por_semana.rename("casos").rename_axis("semana").reset_index()
            tabla_ver["territorios_con_casos"] = extension.to_numpy()
            ui.figura(graficos.barras(tabla_ver["semana"], tabla_ver["territorios_con_casos"],
                                      territorios.capitalize(), unidad=f"{territorios} con casos"))
            ui.ver_datos(tabla_ver, f"mapa_animado_{f.ano}")
        with ui.tarjeta("lectura"):
            ui.seccion("Cómo leerlo", "Un color significa lo mismo en cualquier semana y año", figura_="lectura")
            st.markdown(
                "- Semáforo: verde, pocos casos; amarillo y naranja, más; rojo, muchos. Gris, sin casos.\n"
                "- Las clases de color son fijas, así que las semanas y los años se pueden comparar.\n"
                "- El mapa se arma con los datos cargados: al actualizarlos, la animación cambia sola.\n"
                "- El lugar corresponde al sitio probable de infección.")
            st.caption(f"Límites: {config.FUENTE_LIMITES}.")
