"""Perfil: quiénes enferman (edad y sexo) y con qué gravedad."""
from __future__ import annotations

import streamlit as st

from .. import config, datos, graficos, ui
from .. import indicadores as ind
from ..texto import inicial_mayuscula, n, nombre_propio, pct

INDICADORES = ["Con signos de alarma o graves", "Solo graves"]
GRUPOS = [f"{a} a {a + 4}" for a in range(0, 80, 5)] + ["80 o más"]
ORDEN = ["Niño (0 a 11)", "Adolescente (12 a 17)", "Joven (18 a 29)", "Adulto (30 a 59)", "Adulto mayor (60 o más)"]


def mostrar() -> None:
    f = ui.filtros()
    d = datos.demografia()
    d = d[d["ano"] == f.ano]
    if f.cod_dep:
        d = d[d["cod_dep"] == f.cod_dep]
    if f.solo_confirmados:
        d = d[d["tipo_dx"] == "CONFIRMADO"]
    total = int(d["casos"].sum())
    if not total:
        ui.encabezado("Perfil de los casos", f"No hay casos notificados en {ui.ambito(f)} en {f.ano}.")
        return

    etapas = (d[d["curso_vida"] != "Sin dato"].groupby("curso_vida")[["casos", "con_alarma", "graves"]].sum()
              .reindex(ORDEN).fillna(0).astype(int))
    mayor = etapas["casos"].idxmax()
    mujeres = d.loc[d["sexo"] == "F", "casos"].sum() / total * 100
    grupo = f"{mayor.split(' (')[0].lower()}s de {mayor.split('(')[1].rstrip(')')} años"
    t = etapas.reset_index().rename(columns={"curso_vida": "etapa"})
    t["pct_total"] = t["casos"] / total * 100
    t["pct_alarma_grave"] = (t["con_alarma"] + t["graves"]) / t["casos"].where(t["casos"] > 0) * 100
    peor = t.loc[t["pct_alarma_grave"].idxmax()]
    ui.encabezado("Perfil de los casos",
                  f"Los {grupo} concentran el *{pct(etapas.loc[mayor, 'casos'] / total * 100, 0)}* de los casos. "
                  f"El *{pct(mujeres, 0)}* son mujeres.",
                  hechos=[f"{n(total)} casos con edad y sexo",
                          f"{pct(mujeres)} mujeres y {pct(100 - mujeres)} hombres",
                          f"Etapa con más casos: {mayor.split(' (')[0].lower()}, {pct(etapas.loc[mayor, 'casos'] / total * 100)}",
                          f"Más formas con alarma o graves: {peor['etapa'].split(' (')[0].lower()}, {pct(peor['pct_alarma_grave'])}"])
    if f.cod_prov:
        dep = nombre_propio(d["departamento"].iloc[0])
        ui.aviso(f"La edad y el sexo están disponibles por departamento. Se muestra {dep} completo.")

    with ui.tarjeta("personajes"):
        ui.seccion("Quiénes enferman", f"De cada 100 casos, {round(etapas.loc[mayor, 'casos'] / total * 100)} son "
                                       f"{grupo} y {round(mujeres)} son mujeres",
                   "Porcentaje de los casos en cada etapa de vida (según el MINSA) y por sexo.", "casos")
        altos, tipos = [84, 100, 114, 122, 114], ["nino", "adolescente", "joven", "adulto", "mayor"]
        ui.personajes([
            [{"nombre": e.split(" (")[0] + " · " + e.split("(")[1].rstrip(")"), "valor": pct(p_), "alto": alto,
              "color": "#0e7f8f" if e == mayor else config.COLOR_TEMA["territorio"], "destacado": e == mayor,
              "tipo": tipo, "orden": i}
             for i, (e, p_, alto, tipo) in enumerate(zip(t["etapa"], t["pct_total"], altos, tipos))],
            [{"nombre": "Mujeres", "valor": pct(mujeres), "alto": 122, "tipo": "mujer", "color": config.CATEGORIA_1,
              "orden": 1},
             {"nombre": "Hombres", "valor": pct(100 - mujeres), "alto": 122, "tipo": "hombre",
              "color": config.CATEGORIA_2, "orden": 2}],
        ])

    izquierda, derecha = st.columns([5, 6], gap="medium")
    with izquierda, ui.tarjeta("edad"):
        sin_dato = int(d.loc[d["curso_vida"] == "Sin dato", "casos"].sum())
        nota = f" {n(sin_dato)} casos sin edad válida." if sin_dato else ""
        p = datos.piramide()
        if p is not None:
            p = p[(p["ano"] == f.ano) & (p["grupo_edad"] != "Sin dato")]
            if f.cod_dep:
                p = p[p["cod_dep"] == f.cod_dep]
            if f.solo_confirmados:
                p = p[p["tipo_dx"] == "CONFIRMADO"]
            por_grupo = p.groupby("grupo_edad")["casos"].sum()
            ui.seccion("Pirámide de casos", f"El grupo con más casos es el de {por_grupo.idxmax()} años, con el "
                                            f"{pct(por_grupo.max() / por_grupo.sum() * 100)} del total"
                       if len(por_grupo) and por_grupo.sum() else f"Sin casos con edad válida en {f.ano}",
                       "Grupos quinquenales de edad. Mujeres a la izquierda, hombres a la derecha." + nota, "edad")
            with ui.controles("piramide"):
                modo = st.segmented_control("Mostrar", ["Casos", "% del total"], default="Casos", key="perfil_modo")
            ui.figura(graficos.piramide(p, GRUPOS, porcentaje=modo == "% del total"))
        else:
            ui.seccion("Edad y sexo", f"{n(total)} casos de {f.ano} por etapa de vida; la mayoría, {grupo}",
                       "Etapas de vida según el MINSA." + nota,
                       "edad")
            ui.figura(graficos.perfil(d[d["curso_vida"] != "Sin dato"], ORDEN))
    with derecha, ui.tarjeta("gravedad"):
        ui.seccion("Gravedad por etapa de vida", f"Mayor proporción de formas con alarma o graves: "
                                                 f"{peor['etapa'].lower()}, {pct(peor['pct_alarma_grave'])}"
                   if peor["pct_alarma_grave"] > 0 else "Ninguna etapa de vida registró formas con alarma o graves",
                   "Cada barra suma 100 %. Etapas de vida según el MINSA.", "formas")
        ui.figura(graficos.formas_por_etapa(t))
        ui.ver_datos(t[["etapa", "casos", "pct_total", "con_alarma", "graves", "pct_alarma_grave"]].round(1),
                     f"gravedad_por_etapa_{f.ano}")

    with ui.tarjeta("tendencia"):
        df = ind.aplicar_ambito(datos.semanal(), f)
        anual = ind.casos_por_ano(df)
        del_ano = anual[anual["ano"] == f.ano]
        solo_graves = (st.session_state.get("perfil_indicador") or INDICADORES[0]) == INDICADORES[1]
        if len(del_ano) and int(del_ano["casos"].iloc[0]):
            numerador = del_ano["graves"].iloc[0] + (0 if solo_graves else del_ano["con_alarma"].iloc[0])
            p = numerador / del_ano["casos"].iloc[0] * 100
            if not numerador:
                titulo = (f"En {f.ano} no se notificó ningún caso grave" if solo_graves
                          else f"En {f.ano} ningún caso tuvo signos de alarma ni fue grave")
            else:
                titulo = (f"En {f.ano}, el {pct(p, 2)} de los casos fue grave" if solo_graves
                          else f"En {f.ano}, el {pct(p)} de los casos tuvo signos de alarma o fue grave")
        else:
            titulo = f"Sin casos en {f.ano} para calcular la proporción"
        ui.seccion("Gravedad en el tiempo", titulo,
                   f"{inicial_mayuscula(ui.ambito(f))}. La clasificación cambió con las normas de cada época; "
                   "conviene comparar con cautela los años más antiguos.", "tendencia")
        with ui.controles("gravedad"):
            st.segmented_control("Indicador", INDICADORES, default=INDICADORES[0], key="perfil_indicador")
        ui.figura(graficos.gravedad_anual(anual, f.ano, solo_graves))
        ver = anual.assign(pct_alarma_grave=((anual["con_alarma"] + anual["graves"]) / anual["casos"] * 100).round(1))
        ui.ver_datos(ver.rename(columns={"ano": "año"}), "gravedad_por_ano")
