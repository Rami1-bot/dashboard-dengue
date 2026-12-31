import datetime as dt

from dengue.semanas import fecha_de_semana, inicio_semana_1, semana_de_fecha, semanas_del_ano


def test_la_semana_1_empieza_en_domingo():
    for ano in range(2000, 2031):
        assert inicio_semana_1(ano).weekday() == 6


def test_anos_de_53_semanas():
    assert [a for a in range(2000, 2027) if semanas_del_ano(a) == 53] == [2003, 2008, 2014, 2020, 2025]


def test_fechas_conocidas():
    assert inicio_semana_1(2025) == dt.date(2024, 12, 29)
    assert fecha_de_semana(2025, 53) == dt.date(2025, 12, 28)
    assert semana_de_fecha(dt.date(2026, 1, 3)) == (2025, 53)
    assert semana_de_fecha(dt.date(2026, 1, 4)) == (2026, 1)
