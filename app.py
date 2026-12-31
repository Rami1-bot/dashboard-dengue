"""Dengue en el Perú: tablero de vigilancia con datos abiertos del CDC-MINSA.

Ejecutar con:  streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

from dengue import actualizacion, config, datos, ui
from dengue.iconos import icono, logo
from dengue.indicadores import Filtros
from dengue.texto import nombre_propio
from dengue.vistas import actualizar, animado, historico, metodo, perfil, situacion

st.set_page_config(page_title=config.TITULO, layout="wide", initial_sidebar_state="expanded")
st.html(f"<style>{(config.RAIZ / 'assets' / 'estilo.css').read_text(encoding='utf-8')}</style>")

TODO_PAIS, TODAS = "Todo el país", "Todas"
DIAGNOSTICOS = ["Confirmados y probables", "Solo confirmados"]
PAGINA_ACTUALIZAR = st.Page(actualizar.mostrar, title="Actualizar datos", url_path="actualizar")

if not datos.hay_datos():
    st.navigation([PAGINA_ACTUALIZAR], position="hidden").run()
    st.stop()

PAGINAS = [
    st.Page(situacion.mostrar, title="Situación", url_path="situacion", default=True),
    st.Page(animado.mostrar, title="Mapa animado", url_path="mapa-animado"),
    st.Page(historico.mostrar, title="Histórico", url_path="historico"),
    st.Page(perfil.mostrar, title="Perfil de los casos", url_path="perfil"),
    PAGINA_ACTUALIZAR,
    st.Page(metodo.mostrar, title="Datos y método", url_path="datos"),
]
# La navegación propia de Streamlit se oculta: la barra se dibuja dentro de la página (ver más abajo),
# así mide siempre lo mismo que el contenido, en cualquier navegador y servidor.
navegacion = st.navigation(PAGINAS, position="hidden")

semanal = datos.semanal()
anos = sorted(semanal["ano"].unique().tolist(), reverse=True)
departamentos = (semanal[["cod_dep", "departamento"]].drop_duplicates().sort_values("departamento"))
nombre_dep = {nombre_propio(n): c for c, n in zip(departamentos["cod_dep"], departamentos["departamento"])}

# ---- Estado de los filtros (vive en la sesión, así se conserva al cambiar de página)
PREDETERMINADOS = {"f_ano": anos[0], "f_dep": TODO_PAIS, "f_prov": TODAS, "f_dx": DIAGNOSTICOS[0],
                   "f_semanas": (1, 53)}
for clave, valor in PREDETERMINADOS.items():
    st.session_state.setdefault(clave, valor)
if st.session_state["f_ano"] not in anos:          # los datos se actualizaron y el año ya no existe
    st.session_state["f_ano"] = anos[0]
if st.session_state["f_dep"] not in nombre_dep and st.session_state["f_dep"] != TODO_PAIS:
    st.session_state.update(f_dep=TODO_PAIS, f_prov=TODAS)


def restablecer() -> None:
    st.session_state.update(PREDETERMINADOS)


def al_cambiar_departamento() -> None:
    st.session_state["f_prov"] = TODAS


with st.sidebar:
    st.html(f'<div class="marca-caja"><div class="marca">{logo(54)}'
            f'<div><div class="marca-titulo">{config.TITULO}</div>'
            f'<div class="marca-sub">Vigilancia epidemiológica</div></div></div></div>')

    st.html(f'<div class="lado-titulo">{icono("filtro", 14, "#8ec5ff")}Filtros</div>')
    ano = st.selectbox("Año", anos, key="f_ano")
    dep = st.selectbox("Departamento", [TODO_PAIS, *nombre_dep], key="f_dep", on_change=al_cambiar_departamento)
    cod_dep = nombre_dep.get(dep)
    provincias = (semanal.loc[semanal["cod_dep"] == cod_dep, ["cod_prov", "provincia"]].drop_duplicates()
                  .sort_values("provincia")) if cod_dep else None
    nombre_prov = ({nombre_propio(n): c for c, n in zip(provincias["cod_prov"], provincias["provincia"])}
                   if cod_dep else {})
    if st.session_state["f_prov"] not in nombre_prov:
        st.session_state["f_prov"] = TODAS
    prov = st.selectbox("Provincia", [TODAS, *nombre_prov], key="f_prov", disabled=not cod_dep,
                        help=None if cod_dep else "Primero se elige un departamento.")
    semanas = st.slider("Semanas epidemiológicas", 1, 53, key="f_semanas",
                        help="Limita todos los cálculos a este tramo del año. La comparación usa las mismas "
                             "semanas del año previo.")
    dx = st.radio("Diagnóstico", DIAGNOSTICOS, key="f_dx",
                  help="Los casos probables aún no tienen confirmación de laboratorio o nexo epidemiológico.")
    st.button("Restablecer filtros", on_click=restablecer, width="stretch", type="primary")

    # ---- Estado de los datos y acceso a la actualización
    antiguedad = ui.semanas_de_antiguedad()
    pendiente = actualizacion.estado()["pendiente"]
    estado = (f"Hay un archivo nuevo sin procesar." if pendiente
              else f"{antiguedad} semanas de antigüedad." if antiguedad > config.SEMANAS_AVISO else "Al día.")
    st.html(f'<div class="lado-titulo">{icono("datos", 14, "#8ec5ff")}Datos</div>'
            f'<div class="lado-estado"><div class="lado-corte">Hasta la {ui.corte()}</div>'
            f'<div class="lado-nota{" alerta" if pendiente or antiguedad > config.SEMANAS_AVISO else ""}">{estado}</div></div>')
    st.page_link(PAGINA_ACTUALIZAR, label="Subir o actualizar datos", width="stretch")

    pie = [f'Fuente: <a href="{config.FUENTE_URL}" target="_blank">{config.FUENTE_NOMBRE}</a>.',
           f"Límites: {config.FUENTE_LIMITES}."]
    if config.AUTOR:
        autor = (f'<a href="{config.ENLACE_AUTOR}" target="_blank">{config.AUTOR}</a>'
                 if config.ENLACE_AUTOR else config.AUTOR)
        pie.append(f"Elaboración: {autor}.")
    st.html('<div class="pie">' + "<br>".join(pie) + "</div>")

st.session_state["filtros"] = Filtros(ano=int(ano), cod_dep=cod_dep, cod_prov=nombre_prov.get(prov),
                                      solo_confirmados=dx == DIAGNOSTICOS[1],
                                      semana_ini=int(semanas[0]), semana_fin=int(semanas[1]))
with st.container(key="navbar", horizontal=True, horizontal_alignment="center", gap="small"):
    for i, pagina in enumerate(PAGINAS):
        activa = pagina.url_path == navegacion.url_path
        with st.container(key=f"nav_{'activa' if activa else 'otra'}_{i}", width="content"):
            st.page_link(pagina, label=pagina.title)

navegacion.run()
