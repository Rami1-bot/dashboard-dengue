"""Ajustes del dashboard. Lo que se personaliza está aquí."""
from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"

# ---- Identidad (completar antes de publicar)
TITULO = "Dengue en el Perú"
SUBTITULO = "Casos notificados al sistema nacional de vigilancia epidemiológica"
AUTOR = ""            # nombre que aparece al pie, por ejemplo "Nombre Apellido"
ENLACE_AUTOR = ""     # perfil de GitHub o LinkedIn (opcional)

# ---- Fuente
FUENTE_NOMBRE = "CDC-MINSA, Plataforma Nacional de Datos Abiertos"
FUENTE_URL = "https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiológica-de-dengue"
LICENCIA = "Open Data Commons Attribution License"
FUENTE_LIMITES = "INEI"
# Enlace directo al CSV. Cambia cuando la fuente publica un archivo con otro nombre.
URL_CSV = "https://www.datosabiertos.gob.pe/sites/default/files/datos_abiertos_vigilancia_dengue_2000_2025_0.csv"
HOSTS_PERMITIDOS = {"www.datosabiertos.gob.pe", "datosabiertos.gob.pe"}

# ---- Método
ANOS_CANAL = 7              # años previos que forman el canal endémico
MIN_ANOS_CANAL = 5          # con menos historia no se dibuja el canal
MIN_CASOS_CANAL = 5         # si el umbral de epidemia nunca llega a esto, el canal no dice nada
VENTANA_CANAL = 10          # años previos entre los que se eligen los de referencia
FACTOR_EPIDEMICO = 2.0      # un año es epidémico si supera este múltiplo de la mediana; None = no excluir
SEMANAS_AVISO = 8           # antigüedad de los datos a partir de la cual se avisa

# ---- Color: un color, un significado
AZUL = "#1d6fe0"            # el año o la serie que se está leyendo
AZUL_OSCURO = "#0e3d7e"     # línea principal y primera categoría
AZUL_CLARO = "#5aa9f5"      # el año previo
CATEGORIA_1 = "#1757ac"     # par de categorías validado para daltonismo (mujeres / hombres)
CATEGORIA_2 = "#f47230"

# Un color por tema, el mismo en tarjetas, mapas y gráficos.
COLOR_TEMA = {
    "casos": "#1d6fe0",         # azul
    "con_alarma": "#e59a1f",    # ámbar
    "graves": "#c9463d",        # coral
    "confirmados": "#1f9d6b",   # verde
    "tiempo": "#7a5cd6",        # violeta
    "territorio": "#1596a8",    # turquesa
}
# Formas clínicas, de menor a mayor gravedad (trío validado para daltonismo).
FORMAS = [("Sin signos de alarma", "#5b9bd8"), ("Con signos de alarma", "#e9a23b"), ("Grave", "#c9463d")]
GRIS = "#c3d3ea"            # contexto: otros años (azul grisáceo)
GRIS_OSCURO = "#5f7fae"     # el año previo
TINTA = "#0f1f3d"
TINTA_2 = "#4a628a"
REGLA = "#d5e1f2"
ROJO = "#dc3c3d"            # alerta

# Zonas del canal endémico (colores convencionales del método)
ZONAS = ["Éxito", "Seguridad", "Alarma", "Epidemia"]
COLOR_ZONA = {"Éxito": "#0aac23", "Seguridad": "#fbb315", "Alarma": "#f18a59", "Epidemia": "#dc3c3d"}

# Clases fijas de los mapas: no cambian con los filtros, así los colores se pueden comparar.
# Semáforo: verde (pocos), amarillo, naranja y rojo (muchos). Los cuatro tonos se comprobaron par a par con
# el validador de paletas: se distinguen también con daltonismo rojo-verde, y la leyenda repite el rango.
COLOR_SIN_CASOS = "#e9edf3"
COLORES_CLASE = ["#58bf8f", "#f4d03f", "#e2691f", "#9e1b22"]
# El mismo semáforo para cualquier medida del mapa: el color indica el nivel, no la medida.
RAMPAS = {"casos": COLORES_CLASE, "con_alarma": COLORES_CLASE, "graves": COLORES_CLASE}
CLASES = {
    "anual": ([1, 100, 1_000, 10_000], ["1 a 99", "100 a 999", "1,000 a 9,999", "10,000 o más"]),
    "semanal": ([1, 10, 100, 1_000], ["1 a 9", "10 a 99", "100 a 999", "1,000 o más"]),
    "tasa": ([0.0001, 10, 100, 500], ["menos de 10", "10 a 99", "100 a 499", "500 o más"]),
}
