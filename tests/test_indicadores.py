import pandas as pd
import pytest

from dengue import indicadores as ind
from dengue.texto import cambio, lista, nombre_propio, titular


def _datos(filas):
    """filas: (ano, semana, ubigeo, tipo_dx, casos, con_alarma, graves)"""
    d = pd.DataFrame(filas, columns=["ano", "semana", "ubigeo", "tipo_dx", "casos", "con_alarma", "graves"])
    d["sin_alarma"] = d["casos"] - d["con_alarma"] - d["graves"]
    d["cod_dep"], d["cod_prov"] = d["ubigeo"].str[:2], d["ubigeo"].str[:4]
    d["departamento"], d["provincia"], d["distrito"] = "D" + d["cod_dep"], "P" + d["cod_prov"], "X" + d["ubigeo"]
    return d


@pytest.fixture
def df():
    filas = []
    for ano in range(2010, 2021):
        for semana in range(1, 53):
            filas.append((ano, semana, "200101", "CONFIRMADO", 10, 2, 1))
            filas.append((ano, semana, "160101", "PROBABLE", 5, 0, 0))
    return _datos(filas)


def test_zona_usa_los_cuartiles():
    assert ind.zona(0, 0, 0, 0) == "Éxito"
    assert ind.zona(5, 5, 10, 20) == "Éxito"
    assert ind.zona(6, 5, 10, 20) == "Seguridad"
    assert ind.zona(11, 5, 10, 20) == "Alarma"
    assert ind.zona(21, 5, 10, 20) == "Epidemia"


def test_serie_semanal_rellena_con_cero(df):
    solo = df[(df["semana"] != 3)]
    s = ind.serie_semanal(solo, 2020, 10)
    assert list(s.index) == list(range(1, 11)) and s[3] == 0 and s[4] == 15


def test_resumen_compara_el_mismo_periodo(df):
    r = ind.resumen(df, 2020, 20)
    assert r["casos"] == 20 * 15 and r["previo"] == 20 * 15 and r["variacion"] == 0
    assert r["graves"] == 20 and r["confirmados"] == 200 and r["distritos"] == 2


def test_variacion_sin_base_es_none():
    assert ind.variacion(10, 0) is None and ind.variacion(15, 10) == 50


def test_filtros_por_territorio_y_diagnostico(df):
    piura = ind.aplicar_ambito(df, ind.Filtros(2020, cod_dep="20"))
    assert set(piura["cod_dep"]) == {"20"}
    confirmados = ind.aplicar_ambito(df, ind.Filtros(2020, solo_confirmados=True))
    assert set(confirmados["tipo_dx"]) == {"CONFIRMADO"}
    assert ind.Filtros(2020).nivel == "departamento"
    assert ind.Filtros(2020, "20").nivel == "provincia"
    assert ind.Filtros(2020, "20", "2001").nivel == "distrito"


def test_canal_con_historia_constante(df):
    c = ind.canal_endemico(df, 2019, 52, n_anos=7, minimo=5)
    assert len(c) == 52 and (c["p25"] == 15).all() and (c["p75"] == 15).all()
    assert set(c["zona"]) == {"Éxito"}                      # iguala la historia: no la supera
    assert c.attrs["historia"] == list(range(2012, 2019))


def test_canal_detecta_epidemia(df):
    brote = df.copy()
    brote.loc[(brote["ano"] == 2020) & (brote["semana"] == 10), "casos"] = 500
    c = ind.canal_endemico(brote, 2020, 52)
    assert c.loc[c["semana"] == 10, "zona"].iloc[0] == "Epidemia"


def test_canal_excluye_anos_epidemicos(df):
    con_epidemia = df.copy()
    con_epidemia.loc[con_epidemia["ano"] == 2018, "casos"] *= 10
    c = ind.canal_endemico(con_epidemia, 2020, 52)
    assert 2018 not in c.attrs["historia"] and c.attrs["excluidos"] == [2018]
    assert (c["p75"] == 15).all()                           # el año epidémico no sube los umbrales
    sin_excluir = ind.canal_endemico(con_epidemia, 2020, 52, factor_epidemico=None)
    assert 2018 in sin_excluir.attrs["historia"]


def test_canal_necesita_historia(df):
    assert ind.canal_endemico(df, 2012, 52) is None


def test_canal_de_ano_con_53_semanas(df):
    c = ind.canal_endemico(df, 2020, 52)                    # 2020 tiene 53 semanas; la historia, 52
    assert len(c) == 53 and c["p50"].iloc[52] == 15 and pd.isna(c["casos"].iloc[52])


def test_tabla_geografica_suma_el_total(df):
    t = ind.tabla_geografica(df, 2020, 52, "departamento")
    assert t["casos"].sum() == 52 * 15 and round(t["pct_total"].sum(), 6) == 100
    assert t.iloc[0]["codigo"] == "20" and len(t.iloc[0]["tendencia"]) == 52


def test_clases_del_mapa():
    cortes = [1, 100, 1_000, 10_000]
    assert [ind.clasificar(v, cortes) for v in (0, 1, 99, 100, 9_999, 10_000)] == [0, 1, 1, 2, 3, 4]


def test_textos():
    assert nombre_propio("MADRE DE DIOS") == "Madre de Dios" and nombre_propio("JUNIN") == "Junín"
    assert cambio(12.34) == "12.3 % más" and cambio(-50) == "50.0 % menos" and cambio(None) == ""
    assert lista([2015, 2016, 2017]) == "2015, 2016 y 2017" and lista([2023], "ni") == "2023"
    frase = titular({"casos": 100, "variacion": -50.0}, 2025, 20, False, "todo el país", "Alarma")
    assert frase == ("Hasta la semana 20 de 2025 se notificaron 100 casos en todo el país, 50.0 % menos que en "
                     "el mismo periodo de 2024. La semana 20 cerró en zona de alarma.")
    assert titular({"casos": 0, "variacion": None}, 2025, 53, True, "el departamento de Tacna", None).startswith("No hay")
