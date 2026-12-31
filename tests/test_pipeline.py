import json

import pandas as pd
import pytest

from dengue import actualizacion
from etl import pipeline

CABECERA = ",".join(pipeline.COLUMNAS)
FILAS = [
    'PIURA,PIURA,PIURA,CENTRO,DENGUE SIN SIGNOS DE ALARMA,2024,10,A97.0,C,31,200101,,30,A,F',
    'PIURA,PIURA,PIURA,CENTRO,DENGUE SIN SIGNOS DE ALARMA,2024,10,A97.0,C,31,200101,,30,A,F',   # misma clave: otra persona
    'LIMA,"CA\ufffdETE","SAN VICENTE DE CA\ufffdETE",NULL,DENGUE CON SIGNOS DE ALARMA,2024,11,A97.1,P,50,150501,,6,M,M',
    'LORETO,MAYNAS,IQUITOS,,DENGUE GRAVE,2025,1,A97.2,C,16,160101,,71963641,A,M',
]


def _csv(tmp_path, filas=FILAS, cabecera=CABECERA, nombre="dengue.csv"):
    ruta = tmp_path / nombre
    ruta.write_text("\n".join([cabecera, *filas]) + "\n", encoding="utf-8")
    return ruta


def test_no_elimina_duplicados(tmp_path):
    s = pipeline.construir_silver(_csv(tmp_path))
    assert len(s) == 4 and int(((s["ubigeo"] == "200101") & (s["semana"] == 10)).sum()) == 2


def test_limpieza(tmp_path):
    s = pipeline.construir_silver(_csv(tmp_path))
    assert "CAÑETE" in set(s["provincia"]) and "SAN VICENTE DE CAÑETE" in set(s["distrito"])
    assert s["localidad"].isna().sum() == 2                              # "NULL" y vacío
    assert s.loc[1, "tipo_dx"] == "CONFIRMADO" and s.loc[2, "tipo_dx"] == "PROBABLE"
    assert s.loc[2, "edad_anios"] == 0.5 and s.loc[2, "curso_vida"] == "Niño (0 a 11)"
    assert pd.isna(s.loc[3, "edad_anios"]) and s.loc[3, "caso_grave"] == 1
    assert str(s.loc[3, "fecha_semana"].date()) == "2024-12-29"          # SE 1 de 2025
    assert list(s["cod_prov"]) == ["2001", "2001", "1505", "1601"]


def test_gold_conserva_los_totales(tmp_path):
    gold = pipeline.construir_gold(pipeline.construir_silver(_csv(tmp_path)))
    sem = gold["semanal_distrito"]
    assert sem["casos"].sum() == 4 and gold["demografia_anual"]["casos"].sum() == 4
    pir = gold["piramide_anual"]
    assert pir["casos"].sum() == 4 and set(pir["grupo_edad"]) == {"30 a 34", "0 a 4", "Sin dato"}
    assert (sem["casos"] == sem["sin_alarma"] + sem["con_alarma"] + sem["graves"]).all()
    assert gold["dim_ubigeo"]["ubigeo"].is_unique


@pytest.mark.parametrize("filas, cabecera", [
    (FILAS, CABECERA.replace("ubigeo", "ubigeo2")),                                     # columnas distintas
    ([FILAS[0].replace(",10,A97.0", ",54,A97.0")], CABECERA),                           # semana imposible
    ([FILAS[0].replace("A97.0", "B50.0")], CABECERA),                                   # código no previsto
    ([FILAS[0].replace("200101", "2001")], CABECERA),                                   # ubigeo corto
])
def test_rechaza_archivos_invalidos(tmp_path, filas, cabecera):
    with pytest.raises(pipeline.ErrorCalidad):
        pipeline.construir_silver(_csv(tmp_path, filas, cabecera))


def test_ejecutar_no_escribe_si_falla(tmp_path):
    malo = _csv(tmp_path, [FILAS[0].replace("A97.0", "B50.0")])
    with pytest.raises(pipeline.ErrorCalidad):
        pipeline.ejecutar(malo, raiz=tmp_path, avisar=lambda _: None)
    assert not (tmp_path / "data" / "gold").exists()


def test_ejecutar_y_comparar_versiones(tmp_path):
    v1 = pipeline.ejecutar(_csv(tmp_path, FILAS[:3], nombre="v1.csv"), raiz=tmp_path, avisar=lambda _: None)
    v2 = pipeline.ejecutar(_csv(tmp_path, FILAS, nombre="v2.csv"), raiz=tmp_path, avisar=lambda _: None)
    c = actualizacion.comparar(v1, v2)
    assert (c["filas_antes"], c["filas_ahora"]) == (3, 4) and not c["mismo_archivo"]
    assert c["corte_antes"] == (11, 2024) and c["corte_ahora"] == (1, 2025)
    assert c["cambios_por_ano"] == [{"ano": 2025, "antes": 0, "ahora": 1, "diferencia": 1}]
    historial = json.loads((tmp_path / "data" / "bronze" / "historial.json").read_text(encoding="utf-8"))
    assert [h["archivo"] for h in historial] == ["v1.csv", "v2.csv"]
    assert actualizacion.comparar(v2, v2)["mismo_archivo"]


def test_descarga_solo_desde_la_fuente():
    for url in ("http://www.datosabiertos.gob.pe/a.csv", "https://ejemplo.com/a.csv",
                "https://www.datosabiertos.gob.pe/a.zip"):
        with pytest.raises(ValueError):
            actualizacion.descargar(url)
