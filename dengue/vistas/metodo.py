"""Datos y método: de dónde salen las cifras, cómo se validan y cómo se calculan los indicadores."""
from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

from .. import config, datos, ui
from ..texto import n


def _estado() -> None:
    v = datos.validacion()
    b = v["bronze"]
    procesado = dt.datetime.fromisoformat(b["procesado_el"]).strftime("%d/%m/%Y %H:%M")
    ui.seccion("Trazabilidad", f"Datos de {v['primer_ano']} a la semana {v['ultima_semana']} de {v['ultimo_ano']}, "
                               f"cargados el {procesado.split()[0]}", figura_="datos")
    st.markdown(
        f"- **Fuente:** [{config.FUENTE_NOMBRE}]({config.FUENTE_URL})\n"
        f"- **Licencia:** {config.LICENCIA}\n"
        f"- **Archivo:** `{b['archivo']}` ({b['bytes'] / 1e6:,.0f} MB)\n"
        f"- **Huella SHA-256:** `{b['sha256'][:16]}…`\n"
        f"- **Casos:** {n(v['filas_bronze'])} (un registro por caso notificado)\n"
        f"- **Periodo:** {v['primer_ano']} a la semana {v['ultima_semana']} de {v['ultimo_ano']}\n"
        f"- **Procesado el:** {procesado}\n"
        f"- **Control de filas:** original {n(v['filas_bronze'])} = limpio {n(v['filas_silver'])} "
        f"= agregado {n(v['casos_en_gold'])}")



def _validacion() -> None:
    v = datos.validacion()
    ui.seccion("Validación", "Los totales coinciden con los del CDC-MINSA" if v["coincide_con_cdc"]
               else "Los totales difieren de las cifras de referencia del CDC-MINSA",
               "Referencias: presentación «Situación epidemiológica de dengue, SE 24-2025» y Sala situacional "
               "de dengue, SE 33-2026, ambas del CDC-MINSA.", "validacion")
    comp = pd.DataFrame(v["comparacion_con_cdc"])
    st.dataframe(comp, hide_index=True, width="stretch", column_config={
        "periodo": st.column_config.TextColumn("Periodo", width="medium"),
        "oficial_cdc": st.column_config.NumberColumn("Publicado por el CDC", format="%,d"),
        "este_proceso": st.column_config.NumberColumn("Este tablero", format="%,d"),
        "diferencia": st.column_config.NumberColumn("Diferencia", format="%,d")})


def _metodo() -> None:
    ui.seccion("Método", f"Canal endémico con {config.ANOS_CANAL} años de referencia y variación frente al año previo",
               "Cómo se calculan los indicadores.", "metodo")
    st.markdown(f"""
- **Caso.** Cada fila del archivo es un caso notificado al sistema de vigilancia, confirmado o probable. No se eliminan duplicados: dos filas iguales son dos personas.
- **Lugar.** Corresponde al lugar probable de infección, no al de atención. Se usa el código de ubigeo del INEI.
- **Semana epidemiológica.** Va de domingo a sábado; la semana 1 es la que contiene el 4 de enero. Corresponde al inicio de síntomas.
- **Forma clínica.** Sin signos de alarma (A97.0), con signos de alarma (A97.1) y grave (A97.2), según el código CIE-10 del archivo.
- **Variación.** Compara con las mismas semanas del año previo, para que un año incompleto no se compare contra uno completo.
- **Canal endémico.** Para cada semana se calculan los cuartiles de los casos de esa semana en {config.ANOS_CANAL} años de referencia. Hasta el cuartil 1, zona de éxito; hasta la mediana, seguridad; hasta el cuartil 3, alarma; por encima, epidemia. Los años de referencia son los {config.ANOS_CANAL} más recientes no epidémicos entre los {config.VENTANA_CANAL} previos; se considera epidémico el que supera {config.FACTOR_EPIDEMICO:g} veces la mediana anual de esa ventana. Se necesitan al menos {config.MIN_ANOS_CANAL} años. El criterio es de este tablero y se ajusta en `dengue/config.py`.
- **Mapas.** Usan clases fijas, de modo que un color significa lo mismo en cualquier año, semana y filtro.
""")


def _limites() -> None:
    vl = datos.validacion()
    ui.seccion("Límites", f"{n(vl['localidad_sin_dato'])} casos sin localidad y {n(vl['edades_sin_dato_o_imposibles'])} "
                          f"con edad imposible, de un total de {n(vl['filas_bronze'])}",
               "Qué no dicen estos datos.", "limites")
    tasas = ("" if datos.poblacion() is not None else
             "- **No hay tasas de incidencia.** Los mapas muestran casos, que dependen del tamaño de la población. "
             "Para ver tasas hay que agregar la población por departamento (ver README).\n")
    st.markdown(f"""
{tasas}- **Datos provisionales.** La fuente los revisa; las cifras de semanas recientes suelen subir por notificación tardía.
- **El canal endémico es una referencia simple.** Usa cuartiles sin suavizar; no reemplaza al canal oficial del CDC-MINSA.
- **No se puede seguir a una persona.** El archivo no trae identificador, así que no hay reinfecciones ni duración de la enfermedad.
- **Edad y sexo solo por departamento** en la página de perfil.
- En {n(datos.validacion()['edades_sin_dato_o_imposibles'])} casos la edad es imposible y se deja vacía.
""")


def _descargas() -> None:
    vd = datos.validacion()
    ui.seccion("Descargas", f"3 tablas con los {n(vd['casos_en_gold'])} casos, listas para reutilizar",
               figura_="descarga")
    tablas = [("semanal_distrito", "Casos por semana y distrito"), ("demografia_anual", "Casos por edad y sexo"),
              ("dim_ubigeo", "Catálogo de distritos")]
    for columna, (archivo, etiqueta) in zip(st.columns(3), tablas):
        ruta = config.DATOS / "gold" / f"{archivo}.parquet"
        columna.download_button(f"{etiqueta} (.parquet)", ruta.read_bytes(), file_name=ruta.name,
                                mime="application/octet-stream", key=f"dl_{archivo}", width="stretch")


def mostrar() -> None:
    v = datos.validacion()
    estado = ("Los totales por año *coinciden* con los que publica el CDC-MINSA." if v["coincide_con_cdc"]
              else "Los totales por año *difieren* de las cifras de referencia del CDC-MINSA.")
    ui.encabezado("Datos y método", f"*{n(v['filas_bronze'])} casos* de {v['primer_ano']} a la semana "
                                    f"{v['ultima_semana']} de {v['ultimo_ano']}. {estado}",
                  hechos=[f"{n(v['filas_bronze'])} casos en el archivo original",
                          "Bronze, silver y gold suman lo mismo",
                          f"Datos de {v['primer_ano']} a {v['ultimo_ano']}",
                          "Mapas y gráficos sin conexión a otros servidores",
                          "26 pruebas automáticas"])
    with ui.tarjeta("proceso"):
        ui.seccion("Proceso de datos",
                   f"Las tres capas suman {n(v['filas_bronze'])} casos: no se pierde ninguno"
                   if v["filas_bronze"] == v["filas_silver"] == v["casos_en_gold"]
                   else "Las capas no suman lo mismo: conviene volver a procesar el archivo",
                   "Las tres capas suman lo mismo; si una regla de calidad falla, no se publica nada.", "capas")
        ui.flujo([("descarga", "Fuente", f"{v['bronze']['bytes'] / 1e6:,.0f} MB", "CSV del CDC-MINSA en datos abiertos."),
                  ("datos", "Bronze", f"{n(v['filas_bronze'])} filas", "El archivo original, intacto y con huella."),
                  ("filtro", "Silver", f"{n(v['filas_silver'])} casos", "Un registro por caso, limpio y sin borrar duplicados."),
                  ("capas", "Gold", f"{n(v['casos_en_gold'])} casos", "Tablas agregadas que lee el tablero."),
                  ("validacion", "Validación", "0 de diferencia" if v["coincide_con_cdc"] else "Con diferencias",
                   "Totales por año frente a los del CDC.")])
    izquierda, derecha = st.columns(2, gap="medium")
    with izquierda, ui.tarjeta("estado"):
        _estado()
    with derecha, ui.tarjeta("validacion"):
        _validacion()
    izquierda, derecha = st.columns(2, gap="medium")
    with izquierda, ui.tarjeta("metodo"):
        _metodo()
    with derecha, ui.tarjeta("limites"):
        _limites()
    with ui.tarjeta("descargas"):
        _descargas()
