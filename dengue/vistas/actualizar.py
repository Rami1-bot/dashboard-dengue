"""Actualizar datos: subir o descargar el CSV de la fuente, validarlo y publicarlo."""
from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

from etl.pipeline import ErrorCalidad

from .. import actualizacion, config, datos, ui
from ..texto import n


def _publicar(obtener_csv) -> None:
    """Obtiene el CSV (subida o descarga), lo valida y lo publica. Deja el resultado en la sesión."""
    try:
        with st.status("Procesando el archivo…", expanded=True) as estado:
            csv = obtener_csv()
            resultado = actualizacion.procesar(csv, avisar=st.write)
            estado.update(label="Datos publicados", state="complete", expanded=False)
    except ErrorCalidad as e:
        st.error(f"El archivo no se publicó: {e}. Los datos anteriores siguen intactos.")
        return
    except Exception as e:  # enlace caído, archivo ilegible, etc.
        st.error(f"No se pudo completar la actualización: {e}. Los datos anteriores siguen intactos.")
        return
    datos.limpiar_cache()
    st.session_state["resultado_actualizacion"] = resultado["comparacion"]
    st.rerun()


def _resultado() -> None:
    c = st.session_state.pop("resultado_actualizacion", None)
    if not c:
        return
    if c["mismo_archivo"]:
        st.info("El archivo es el mismo que ya estaba publicado. No hubo cambios.")
        return
    semana, ano = c["corte_ahora"]
    st.success(f"Datos actualizados: {n(c['filas_antes'])} → {n(c['filas_ahora'])} casos. "
               f"Ahora llegan hasta la semana {semana} de {ano}.")
    if c["cambios_por_ano"]:
        st.caption("Años cuyas cifras cambiaron respecto a la versión anterior:")
        st.dataframe(pd.DataFrame(c["cambios_por_ano"]).rename(columns={"ano": "año"}), hide_index=True,
                     column_config={k: st.column_config.NumberColumn(format="%,d") for k in ("antes", "ahora")}
                     | {"diferencia": st.column_config.NumberColumn(format="%+,d")})
    if not c["coincide_con_cdc"]:
        st.warning("Los totales ya no coinciden con las cifras de referencia del CDC guardadas en "
                   "`etl/pipeline.py`. Es normal si la fuente revisó sus datos: conviene actualizar esas referencias.")


def _estado_actual() -> None:
    v = datos.validacion()
    b = v["bronze"]
    antiguedad = ui.semanas_de_antiguedad()
    procesado = dt.datetime.fromisoformat(b["procesado_el"])
    ui.indicadores([
        {"rotulo": "Datos hasta", "valor": f"SE {v['ultima_semana']} de {v['ultimo_ano']}", "icono": "calendario",
         "nota": f"{antiguedad} semanas de antigüedad" if antiguedad else "al día",
         "tono": "sube" if antiguedad > config.SEMANAS_AVISO else "baja"},
        {"rotulo": "Casos cargados", "valor": n(v["filas_bronze"]), "icono": "casos",
         "nota": f"desde {v['primer_ano']}"},
        {"rotulo": "Validación con el CDC", "valor": "Coincide" if v["coincide_con_cdc"] else "Difiere",
         "icono": "validacion", "nota": f"{len(v['comparacion_con_cdc'])} periodos comparados",
         "tono": "baja" if v["coincide_con_cdc"] else "sube"},
        {"rotulo": "Última carga", "valor": procesado.strftime("%d/%m/%Y"), "icono": "actualizar",
         "nota": f"{procesado.strftime('%H:%M')} · {b['bytes'] / 1e6:,.0f} MB"},
    ], columnas=4)


def _subir() -> None:
    if datos.hay_datos():
        v = datos.validacion()
        titulo = f"Subir un archivo posterior a la semana {v['ultima_semana']} de {v['ultimo_ano']}"
    else:
        titulo = "Subir el primer archivo"
    ui.seccion("Opción 1", titulo, "Para cuando el CSV ya se descargó de la fuente.", "descarga")
    st.markdown(f"1. Descargar el CSV desde la [página de la fuente]({config.FUENTE_URL}).\n"
                "2. Arrastrarlo aquí, sin modificarlo.\n"
                "3. Pulsar «Validar y publicar».")
    archivo = st.file_uploader("CSV de vigilancia de dengue", type=["csv"], label_visibility="collapsed")
    if st.button("Validar y publicar", type="primary", disabled=archivo is None, key="btn_subir", width="stretch"):
        _publicar(lambda: actualizacion.guardar_subida(archivo.name, archivo))


def _descargar() -> None:
    if datos.hay_datos() and ui.semanas_de_antiguedad() > config.SEMANAS_AVISO:
        titulo = f"Descargar de la fuente: los datos tienen {ui.semanas_de_antiguedad()} semanas de antigüedad"
    elif datos.hay_datos():
        titulo = "Descargar de la fuente: los datos están al día"
    else:
        titulo = "Descargar de la fuente"
    ui.seccion("Opción 2", titulo, "El tablero baja el archivo desde datosabiertos.gob.pe.", "actualizar")
    st.markdown("El enlace cambia cuando la fuente publica un archivo con otro nombre. Se puede corregir aquí "
                "o dejarlo fijo en `dengue/config.py`.")
    url = st.text_input("Enlace directo al CSV", value=config.URL_CSV)
    if st.button("Descargar y publicar", type="primary", key="btn_descargar", width="stretch"):
        barra = st.progress(0.0, text="Descargando…")

        def avance(leido: int, total: int) -> None:
            barra.progress(min(leido / total, 1.0) if total else 0.0, text=f"Descargando… {leido / 1e6:,.0f} MB")

        _publicar(lambda: actualizacion.descargar(url, avance))
    st.caption("Si el portal rechaza la conexión, queda la opción de subir el archivo.")


def _historial() -> None:
    historial = actualizacion.estado()["historial"]
    ui.seccion("Historial", f"{len(historial)} {'versión cargada' if len(historial) == 1 else 'versiones cargadas'}",
               "Cada carga queda registrada con su huella, para saber qué archivo produjo cada cifra.", "capas")
    if not historial:
        st.caption("Todavía no hay cargas registradas.")
        return
    h = pd.DataFrame(historial).iloc[::-1]
    h["procesado_el"] = pd.to_datetime(h["procesado_el"]).dt.strftime("%d/%m/%Y %H:%M")
    h["corte"] = "SE " + h["ultima_semana"].astype(str) + " de " + h["ultimo_ano"].astype(str)
    h["huella"] = h["sha256"].str[:12]
    st.dataframe(h[["procesado_el", "archivo", "filas", "corte", "huella"]], hide_index=True, width="stretch",
                 column_config={"procesado_el": "Cargado el", "archivo": "Archivo", "corte": "Datos hasta",
                                "huella": "Huella", "filas": st.column_config.NumberColumn("Casos", format="%,d")})


def mostrar() -> None:
    if not datos.hay_datos():
        st.markdown("## Actualizar datos")
        st.warning("Todavía no hay datos procesados. Hay que cargar el CSV de la fuente para empezar.")
        izquierda, derecha = st.columns(2, gap="medium")
        with izquierda, ui.tarjeta("subir"):
            _subir()
        with derecha, ui.tarjeta("descargar"):
            _descargar()
        return

    v = datos.validacion()
    antiguedad = ui.semanas_de_antiguedad()
    frase = f"Los datos llegan hasta la *semana {v['ultima_semana']} de {v['ultimo_ano']}*."
    frase += (f" Tienen *{antiguedad} semanas* de antigüedad: conviene buscar una versión más reciente."
              if antiguedad > config.SEMANAS_AVISO else " Están al día.")
    ui.encabezado("Actualizar datos", frase, hechos=[
        f"{n(v['filas_bronze'])} casos cargados", f"Datos de {v['primer_ano']} a {v['ultimo_ano']}",
        "Los totales coinciden con el CDC-MINSA" if v["coincide_con_cdc"] else "Los totales difieren del CDC-MINSA",
        (lambda k: f"{k} versión registrada" if k == 1 else f"{k} versiones registradas")(
            len(actualizacion.estado()["historial"]))])
    _resultado()
    _estado_actual()

    pendiente = actualizacion.estado()["pendiente"]
    if pendiente:
        with ui.tarjeta("pendiente"):
            ui.seccion("Archivo detectado", f"Hay un archivo nuevo sin procesar: {pendiente.name}",
                       "Se encontró en data/bronze/ y todavía no se publicó.", "alarma")
            if st.button(f"Procesar {pendiente.name}", type="primary"):
                _publicar(lambda: pendiente)

    izquierda, derecha = st.columns(2, gap="medium")
    with izquierda, ui.tarjeta("subir"):
        _subir()
    with derecha, ui.tarjeta("descargar"):
        _descargar()

    with ui.tarjeta("como"):
        iguales = v["filas_bronze"] == v["filas_silver"] == v["casos_en_gold"]
        ui.seccion("Qué pasa al cargar",
                   f"La carga vigente pasó los controles: {n(v['filas_bronze'])} casos en las tres capas" if iguales
                   else "La carga vigente tiene diferencias entre capas: conviene volver a cargar",
                   "Si falla un control, no se publica nada y los datos anteriores quedan intactos.", "validacion")
        ui.flujo([("descarga", "1. Recibir", "CSV de la fuente", "Subido o descargado; no se modifica."),
                  ("filtro", "2. Validar", "Columnas y códigos", "Semanas, ubigeos, diagnósticos y filas."),
                  ("capas", "3. Agregar", "Tablas del tablero", "Por semana y distrito, edad y sexo."),
                  ("validacion", "4. Comparar", "Totales del CDC", "Avisa si las cifras por año cambiaron."),
                  ("actualizar", "5. Publicar", "Todo se recalcula", "Gráficos, mapas y textos, sin tocar código.")])
        a, b = st.columns([1, 3])
        if a.button("Recargar el tablero", key="btn_recargar", width="stretch",
                    help="Vuelve a leer las tablas del disco. Útil si se ejecutó el proceso por fuera."):
            datos.limpiar_cache()
            st.rerun()
        b.caption("En un hosting sin disco persistente, lo cargado desde aquí dura hasta que la aplicación se "
                  "reinicia. Para que quede fijo, se actualiza en local y se suben las tablas `gold` al repositorio.")

    with ui.tarjeta("historial"):
        _historial()
