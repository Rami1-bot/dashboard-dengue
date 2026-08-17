"""Funciones auxiliares para el dashboard"""
import base64
from pathlib import Path
import pandas as pd
import math
import geopandas as gpd

def format_number(num):
    """Formatea números con manejo de NaN y negativos"""
    if pd.isna(num) or num is None:
        return "0"
    try:
        num = max(0, int(num))
        return f"{num:,}"
    except:
        return "0"

def format_float(num, decimals=1):
    """Formatea números decimales con manejo de NaN y negativos"""
    if pd.isna(num) or num is None:
        return "0.0"
    try:
        num = max(0.0, float(num))
        return f"{num:.{decimals}f}"
    except:
        return "0.0"

def get_image_base64(image_path):
    """Convierte una imagen a base64"""
    try:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except:
        return None

def get_icon_html(icon_name, size='20px', color='#0077C8'):
    """Genera HTML para iconos de Font Awesome"""
    return f'<i class="fas fa-{icon_name}" style="font-size: {size}; color: {color};"></i>'

def calcular_tasa_crecimiento(df, periodo_actual, periodo_anterior):
    """Calcula la tasa de crecimiento entre periodos"""
    casos_actual = len(df[df['ano'] == periodo_actual])
    casos_anterior = len(df[df['ano'] == periodo_anterior])
    
    if casos_anterior > 0:
        return ((casos_actual - casos_anterior) / casos_anterior) * 100
    return 0

def get_tendencia_info(df, periodo_actual, periodo_anterior):
    """Obtiene información de tendencia"""
    casos_actual = len(df[df['ano'] == periodo_actual])
    casos_anterior = len(df[df['ano'] == periodo_anterior])
    
    if casos_anterior == 0:
        return 'neutral', 'fa-minus', 'Sin datos previos'
    
    cambio = casos_actual - casos_anterior
    
    if cambio > 0:
        return 'up', 'fa-arrow-up', 'Aumento de casos'
    elif cambio < 0:
        return 'down', 'fa-arrow-down', 'Disminución de casos'
    else:
        return 'neutral', 'fa-equals', 'Sin cambios'

def get_color_by_value(valor, maximo):
    """Función para obtener colores según valor relativo"""
    if maximo == 0:
        return "#6c757d", "#e9ecef"
    ratio = float(valor) / float(maximo) if maximo > 0 else 0
    if ratio < 0.25:
        return "#28a745", "#d4edda"      # Verde (bajo)
    elif ratio < 0.50:
        return "#17a2b8", "#d1ecf1"      # Azul (medio-bajo)
    elif ratio < 0.75:
        return "#ffc107", "#fff3cd"      # Amarillo (medio-alto)
    else:
        return "#dc3545", "#f8d7da"      # Rojo (alto)

def color_casos(val):
    """Función para colorear celdas según cantidad de casos"""
    if val == 0:
        return 'background-color: #e8e8e8; color: #999;'
    elif val <= 10:
        return 'background-color: #d4edda; color: #155724;'
    elif val <= 50:
        return 'background-color: #fff3cd; color: #856404;'
    elif val <= 100:
        return 'background-color: #ffe5b4; color: #8a5340;'
    else:
        return 'background-color: #f8d7da; color: #721c24;'

def preparar_geodata_para_folium(gdf):
    """Prepara GeoDataFrame para Folium"""
    import geopandas as gpd
    gdf_copy = gdf.copy()
    
    for col in gdf_copy.columns:
        if pd.api.types.is_datetime64_any_dtype(gdf_copy[col]):
            gdf_copy[col] = gdf_copy[col].astype(str)
        elif gdf_copy[col].dtype == 'object':
            gdf_copy[col] = gdf_copy[col].apply(lambda x: str(x) if pd.notna(x) else '')
        elif pd.api.types.is_numeric_dtype(gdf_copy[col]):
            gdf_copy[col] = gdf_copy[col].fillna(0)
    
    return gdf_copy.to_crs(epsg=4326)

def generar_resumen_ejecutivo(df_filtrado):
    """Genera el texto del resumen ejecutivo dinámico"""
    if len(df_filtrado) == 0:
        return "No hay datos disponibles para los filtros seleccionados."
    
    # Obtener datos principales
    ultimo_ano = df_filtrado['ano'].max()
    ultima_semana = df_filtrado[df_filtrado['ano'] == ultimo_ano]['semana'].max()
    
    # Usar 'region' si existe, sino 'departamento'
    columna_region = 'region' if 'region' in df_filtrado.columns else 'departamento'
    
    # Top región/departamento
    top_region = df_filtrado.groupby(columna_region).size().sort_values(ascending=False)
    region_lider = top_region.index[0] if len(top_region) > 0 else "N/A"
    casos_lider = top_region.iloc[0] if len(top_region) > 0 else 0
    
    # Tasa de crecimiento
    tasa_crecimiento = calcular_tasa_crecimiento(df_filtrado, ultimo_ano, ultimo_ano - 1)
    
    # Casos graves
    casos_graves = df_filtrado['caso_grave'].sum() if 'caso_grave' in df_filtrado.columns else 0
    
    # Provincias en alerta
    provincias_alerta = df_filtrado.groupby('provincia').agg({
        'caso_grave': 'sum',
        columna_region: 'size'
    }).reset_index()
    provincias_alerta.columns = ['provincia', 'casos_graves', 'total_casos']
    provincias_alerta['tasa_gravedad'] = (provincias_alerta['casos_graves'] / provincias_alerta['total_casos'] * 100).round(2)
    provincias_criticas = provincias_alerta[provincias_alerta['tasa_gravedad'] > 5]
    num_criticas = len(provincias_criticas)
    
    # Construir resumen
    resumen = f"""
    <div class="banner-resumen">
        <h3><i class="fas fa-chart-line"></i> Resumen Ejecutivo</h3>
        <p>
            Semana Epidemiológica {ultima_semana} - {ultimo_ano}: 
            <strong>{region_lider}</strong> lidera con <strong>{format_number(casos_lider)}</strong> casos 
            ({tasa_crecimiento:+.1f}% vs año anterior).
            Se registran <strong>{format_number(casos_graves)}</strong> casos graves.
            <strong>{num_criticas} provincia(s)</strong> requieren intervención inmediata por alta tasa de gravedad.
        </p>
    </div>
    """
    return resumen