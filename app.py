"""
Sistema de Vigilancia Epidemiológica - Dengue
EsSalud - OIIS
Dashboard Principal
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import base64
import folium
from streamlit_folium import st_folium
import geopandas as gpd
from datetime import datetime
import numpy as np
import json
import math

# Configuración DEBE SER LA PRIMERA LÍNEA
st.set_page_config(
    page_title="OIIS - Vigilancia Dengue",
    page_icon="🦟",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========================================
# FUNCIONES DE CARGA DE DATOS
# ========================================
@st.cache_data
def load_data():
    """Carga el dataset de dengue"""
    data_path = Path(__file__).parent / "data" / "raw" / "dengue.parquet"
    
    if not data_path.exists():
        st.error(f"Error: No se encontró el archivo {data_path}")
        st.stop()
    
    df = pd.read_parquet(data_path)
    
    # Renombrar columna departamento a region
    if 'departamento' in df.columns:
        df = df.rename(columns={'departamento': 'region'})
    
    # Asegurar que las columnas necesarias existan
    required_columns = ['region', 'provincia', 'ano', 'semana']
    for col in required_columns:
        if col not in df.columns:
            st.error(f"Error: Columna '{col}' no encontrada en el dataset")
            st.stop()
    
    # Columnas opcionales con valores por defecto
    if 'distrito' not in df.columns:
        df['distrito'] = 'NO ESPECIFICADO'
    if 'duracion_semanas' not in df.columns:
        df['duracion_semanas'] = 0
    if 'caso_grave' not in df.columns:
        df['caso_grave'] = 0
    if 'episodio_id_reinfeccion' not in df.columns:
        df['episodio_id_reinfeccion'] = ''
    
    # Asegurar que duracion_semanas sea numérico y redondear hacia arriba
    df['duracion_semanas'] = pd.to_numeric(df['duracion_semanas'], errors='coerce').fillna(0)
    df['duracion_semanas'] = df['duracion_semanas'].apply(lambda x: math.ceil(x) if x > 0 else 0)
    df['caso_grave'] = pd.to_numeric(df['caso_grave'], errors='coerce').fillna(0).astype(int)
    
    # Asegurar que año y semana sean enteros
    df['ano'] = df['ano'].astype(int)
    df['semana'] = df['semana'].astype(int)
    
    return df

@st.cache_data
def load_geodata():
    """Carga los archivos geoespaciales"""
    try:
        geo_paths = {
            'region': Path(__file__).parent / "data" / "raw" / "DEPARTAMENTO.gpkg",
            'provincia': Path(__file__).parent / "data" / "raw" / "PROVINCIA.gpkg",
            'distrito': Path(__file__).parent / "data" / "raw" / "DISTRITO.gpkg"
        }
        
        geodata = {}
        for key, path in geo_paths.items():
            if path.exists():
                gdf = gpd.read_file(path)
                for col in gdf.columns:
                    if pd.api.types.is_datetime64_any_dtype(gdf[col]):
                        gdf[col] = gdf[col].astype(str)
                geodata[key] = gdf
            else:
                geodata[key] = None
        
        return geodata
    except Exception as e:
        st.warning(f"Error cargando datos geoespaciales: {str(e)}")
        return {'region': None, 'provincia': None, 'distrito': None}

# ========================================
# FUNCIONES DE UTILIDAD
# ========================================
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

def calcular_tasa_crecimiento(df, periodo_actual, periodo_anterior):
    """Calcula la tasa de crecimiento (siempre positiva)"""
    casos_actual = len(df[df['ano'] == periodo_actual])
    casos_anterior = len(df[df['ano'] == periodo_anterior])
    
    if casos_anterior > 0:
        tasa = abs(((casos_actual - casos_anterior) / casos_anterior) * 100)
        return tasa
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

def preparar_geodata_para_folium(gdf):
    """Prepara GeoDataFrame para Folium"""
    gdf_copy = gdf.copy()
    
    for col in gdf_copy.columns:
        if pd.api.types.is_datetime64_any_dtype(gdf_copy[col]):
            gdf_copy[col] = gdf_copy[col].astype(str)
        elif gdf_copy[col].dtype == 'object':
            gdf_copy[col] = gdf_copy[col].apply(lambda x: str(x) if pd.notna(x) else '')
        elif pd.api.types.is_numeric_dtype(gdf_copy[col]):
            gdf_copy[col] = gdf_copy[col].fillna(0)
    
    return gdf_copy.to_crs(epsg=4326)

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


# ========================================
# FUNCIÓN PARA CARGAR GIF EN BASE64   <--- NUEVA FUNCIÓN AQUÍ
# ========================================
def get_gif_base64(gif_path):
    """Carga un archivo GIF y lo convierte a base64 para incrustar en HTML"""
    try:
        if Path(gif_path).exists():
            with open(gif_path, "rb") as f:
                encoded_string = base64.b64encode(f.read()).decode()
                return f"data:image/gif;base64,{encoded_string}"
        else:
            st.warning(f"GIF no encontrado: {gif_path}")
            return None
    except Exception as e:
        st.error(f"Error al cargar GIF: {e}")
        return None

# ========================================
# CARGA DE ESTILOS CSS
# ========================================
def load_css():
    """Carga los estilos CSS personalizados"""
    css_path = Path(__file__).parent / "assets" / "style.css"
    if css_path.exists():
        try:
            with open(css_path, 'r', encoding='utf-8') as f:
                css_content = f.read()
            st.markdown(f'<style>{css_content}</style>', unsafe_allow_html=True)
        except Exception as e:
            st.warning(f"Error al cargar CSS: {str(e)}")

load_css()

# ========================================
# CARGA DE DATOS
# ========================================
df = load_data()
geodata = load_geodata()

anos_disponibles = sorted(df['ano'].unique())
max_year_data = max(anos_disponibles)
min_year_data = min(anos_disponibles)
current_year = datetime.now().year

# ========================================
# HEADER PRINCIPAL - VERSIÓN CENTRADA
# ========================================

st.markdown(f"""
<style>
.main-header {{
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 20px 25px;
    border-radius: 12px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin-bottom: 20px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.25);
    border: 1px solid rgba(79, 172, 254, 0.1);
}}
.header-title {{
    color: white;
    font-size: 2rem;
    font-weight: 700;
    margin: 0;
    letter-spacing: 2px;
    text-align: center;
}}
.header-title i {{
    color: #4facfe;
    margin-right: 12px;
}}
.header-subtitle {{
    color: #a8d8ea;
    font-size: 1rem;
    font-weight: 400;
    margin: 5px 0 0 0;
    letter-spacing: 3px;
    text-align: center;
}}
.header-subtitle span {{
    color: white;
    font-weight: 600;
}}
.header-date {{
    color: #a8d8ea;
    font-size: 0.75rem;
    margin-top: 8px;
    text-align: center;
}}
.header-date i {{
    color: #4facfe;
    margin-right: 5px;
}}
.header-date small {{
    color: #7f8c8d;
}}
@media (max-width: 768px) {{
    .header-title {{
        font-size: 1.3rem;
    }}
    .header-subtitle {{
        font-size: 0.85rem;
    }}
}}
</style>

<div class="main-header">
    <div class="header-title">
        <i class="fas fa-shield-virus"></i>Sistema de Vigilancia Epidemiológica de Dengue
    </div>
    <div class="header-subtitle">
        <span>EsSalud</span> | <span>OIIS</span>
    </div>
    <div class="header-date">
        <i class="fas fa-calendar-alt"></i> Actualizado: {datetime.now().strftime("%d/%m/%Y %H:%M")}
        <br>
        <small>Datos disponibles: {min_year_data} - {max_year_data}</small>
    </div>
</div>
""", unsafe_allow_html=True)

# ========================================
# FILTROS SUPERIORES - VERSIÓN MEJORADA
# ========================================

# Estilo para los filtros
st.markdown("""
<style>
.filtros-header {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 12px 20px;
    border-radius: 10px;
    margin-bottom: 20px;
}
.filtros-header h3 {
    color: white;
    margin: 0;
    font-weight: 600;
}
.filtros-header h3 i {
    color: #4facfe;
}

/* Estilo para los selectbox */
.stSelectbox label {
    font-weight: 600;
    color: #2c3e50;
    font-size: 0.9rem;
}

/* Mejorar apariencia de los selectores */
.stSelectbox > div > div {
    border-radius: 8px;
    border: 2px solid #e9ecef;
    transition: border-color 0.3s ease, box-shadow 0.3s ease;
}
.stSelectbox > div > div:hover {
    border-color: #4facfe;
}
.stSelectbox > div > div:focus-within {
    border-color: #4facfe;
    box-shadow: 0 0 0 3px rgba(79, 172, 254, 0.2);
}

/* Estilo para checkbox */
.stCheckbox label {
    font-weight: 500;
    color: #2c3e50;
}

/* Estilo para botones */
.stButton button {
    border-radius: 8px;
    font-weight: 600;
    transition: all 0.3s ease;
}
.stButton button:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 15px rgba(0,0,0,0.15);
}

/* Estilos específicos para botones */
.btn-limpiar {
    background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%) !important;
    color: white !important;
    border: none !important;
}
.btn-limpiar:hover {
    background: linear-gradient(135deg, #c0392b 0%, #a93226 100%) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 15px rgba(231, 76, 60, 0.3) !important;
}
.btn-actualizar {
    background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%) !important;
    color: white !important;
    border: none !important;
}
.btn-actualizar:hover {
    background: linear-gradient(135deg, #27ae60 0%, #1e8449 100%) !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 4px 15px rgba(46, 204, 113, 0.3) !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="filtros-header">
    <h3><i class="fas fa-filter"></i> Filtros de Análisis</h3>
</div>
""", unsafe_allow_html=True)

# Reorganizar columnas para mejor distribución
col_filtro1, col_filtro2, col_filtro3, col_filtro4, col_filtro5 = st.columns([2, 1.5, 1.5, 1.5, 1])

with col_filtro1:
    regiones = ['TODOS'] + sorted(df['region'].unique())
    region_seleccionada = st.selectbox(
        "Región",
        options=regiones,
        key='filtro_region'
    )
    st.markdown('<span style="font-size: 0.7rem; color: #adb5bd;"><i class="fas fa-map-marker-alt"></i> Selecciona una región</span>', unsafe_allow_html=True)

with col_filtro2:
    anos_opciones = ['TODOS'] + list(anos_disponibles)
    ano_seleccionado = st.selectbox(
        "Año",
        options=anos_opciones,
        key='filtro_ano'
    )
    st.markdown('<span style="font-size: 0.7rem; color: #adb5bd;"><i class="fas fa-calendar-alt"></i> Selecciona un año</span>', unsafe_allow_html=True)

with col_filtro3:
    if ano_seleccionado != 'TODOS':
        semanas_disponibles = sorted(df[df['ano'] == ano_seleccionado]['semana'].unique())
        semanas_opciones = ['TODAS'] + list(semanas_disponibles)
    else:
        semanas_disponibles = sorted(df['semana'].unique())
        semanas_opciones = ['TODAS'] + list(semanas_disponibles)
    
    semana_seleccionada = st.selectbox(
        "Semana Epidemiológica",
        options=semanas_opciones,
        key='filtro_semana'
    )
    st.markdown('<span style="font-size: 0.7rem; color: #adb5bd;"><i class="fas fa-clock"></i> Selecciona una semana</span>', unsafe_allow_html=True)

with col_filtro4:
    if region_seleccionada != 'TODOS':
        provincias_disponibles = sorted(df[df['region'] == region_seleccionada]['provincia'].unique())
    else:
        provincias_disponibles = sorted(df['provincia'].unique())
    
    provincias = ['TODAS'] + provincias_disponibles
    provincia_seleccionada = st.selectbox(
        "Provincia",
        options=provincias,
        key='filtro_provincia'
    )
    st.markdown('<span style="font-size: 0.7rem; color: #adb5bd;"><i class="fas fa-city"></i> Selecciona una provincia</span>', unsafe_allow_html=True)

with col_filtro5:
    st.markdown("<br>", unsafe_allow_html=True)
    solo_graves = st.checkbox(
        "Solo casos graves",
        value=False,
        key='filtro_graves'
    )

# Botones de acción con mejor diseño
col_accion1, col_accion2, col_accion3 = st.columns([1, 1, 6])

with col_accion1:
    if st.button("Limpiar Filtros", use_container_width=True, key='btn_limpiar'):
        st.session_state.filtro_region = 'TODOS'
        st.session_state.filtro_ano = 'TODOS'
        st.session_state.filtro_semana = 'TODAS'
        st.session_state.filtro_provincia = 'TODAS'
        st.session_state.filtro_graves = False
        st.rerun()

with col_accion2:
    if st.button("Actualizar Datos", use_container_width=True, key='btn_actualizar'):
        st.cache_data.clear()
        st.rerun()

st.markdown("---")

# Aplicar filtros
df_filtrado = df.copy()

if ano_seleccionado != 'TODOS':
    df_filtrado = df_filtrado[df_filtrado['ano'] == ano_seleccionado]

if semana_seleccionada != 'TODAS':
    df_filtrado = df_filtrado[df_filtrado['semana'] == semana_seleccionada]

if region_seleccionada != 'TODOS':
    df_filtrado = df_filtrado[df_filtrado['region'] == region_seleccionada]

if provincia_seleccionada != 'TODAS':
    df_filtrado = df_filtrado[df_filtrado['provincia'] == provincia_seleccionada]

if solo_graves:
    df_filtrado = df_filtrado[df_filtrado['caso_grave'] == 1]

# ========================================
# MÉTRICAS CLAVE (KPIs) - VERSIÓN MEJORADA
# ========================================

# Determinar contexto para los KPIs
if ano_seleccionado != 'TODOS' and semana_seleccionada != 'TODAS':
    contexto_kpi = f"Semana {semana_seleccionada} - {ano_seleccionado}"
elif ano_seleccionado != 'TODOS':
    contexto_kpi = f"Año {ano_seleccionado}"
elif region_seleccionada != 'TODOS':
    contexto_kpi = f"Región {region_seleccionada}"
else:
    contexto_kpi = "Todos los años y regiones"

# Título contextual
st.markdown(f"""
<div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
            padding: 12px 18px; 
            border-radius: 10px; 
            margin-bottom: 15px;">
    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
        <h4 style="color: white; margin: 0; font-weight: 600;">
            <i class="fas fa-chart-simple" style="color: #4facfe;"></i> Indicadores Clave
        </h4>
        <span style="color: #a8d8ea; font-size: 0.85rem;">
            <i class="fas fa-filter"></i> {contexto_kpi}
        </span>
    </div>
</div>
""", unsafe_allow_html=True)

col1, col2, col3, col4, col5 = st.columns(5)

# Calcular métricas
total_casos = len(df_filtrado)
casos_graves = int(df_filtrado['caso_grave'].sum()) if len(df_filtrado) > 0 else 0
duracion_mediana = math.ceil(df_filtrado['duracion_semanas'].median()) if len(df_filtrado) > 0 else 0
reinfecciones = df_filtrado[df_filtrado['episodio_id_reinfeccion'].str.contains('R', na=False, case=False)]
tasa_reinfeccion = (len(reinfecciones) / total_casos * 100) if total_casos > 0 else 0

# Calcular crecimiento y tendencia
if ano_seleccionado != 'TODOS':
    ano_actual = ano_seleccionado
    ano_anterior = ano_actual - 1
    casos_actual = len(df[df['ano'] == ano_actual])
    casos_anterior = len(df[df['ano'] == ano_anterior])
    if casos_anterior > 0:
        tasa_crecimiento = abs(((casos_actual - casos_anterior) / casos_anterior) * 100)
    else:
        tasa_crecimiento = 0
    if casos_actual > casos_anterior:
        tendencia = 'up'
        icono_tendencia = 'fa-arrow-up'
        texto_tendencia = 'Aumento de casos'
        color_tendencia = "#dc3545"
        bg_tendencia = "#f8d7da"
    elif casos_actual < casos_anterior:
        tendencia = 'down'
        icono_tendencia = 'fa-arrow-down'
        texto_tendencia = 'Disminución de casos'
        color_tendencia = "#28a745"
        bg_tendencia = "#d4edda"
    else:
        tendencia = 'neutral'
        icono_tendencia = 'fa-minus'
        texto_tendencia = 'Sin cambios'
        color_tendencia = "#6c757d"
        bg_tendencia = "#e2e3e5"
else:
    tasa_crecimiento = 0
    tendencia = 'neutral'
    icono_tendencia = 'fa-minus'
    texto_tendencia = 'Seleccione un año'
    color_tendencia = "#6c757d"
    bg_tendencia = "#e2e3e5"

# Función para colores dinámicos en las tarjetas
def get_color_by_value(value, max_value):
    if max_value == 0:
        return "#6c757d", "#e9ecef"
    ratio = value / max_value if max_value > 0 else 0
    if ratio < 0.25:
        return "#28a745", "#d4edda"      # Verde (bajo)
    elif ratio < 0.50:
        return "#17a2b8", "#d1ecf1"      # Azul (medio-bajo)
    elif ratio < 0.75:
        return "#ffc107", "#fff3cd"      # Amarillo (medio-alto)
    else:
        return "#dc3545", "#f8d7da"      # Rojo (alto)

max_casos_global = max(total_casos, 1)
max_graves_global = max(casos_graves, 1)

# KPI 1: Casos Totales
with col1:
    color_casos, bg_casos = get_color_by_value(total_casos, max_casos_global)
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, {bg_casos} 0%, white 100%);
                padding: 15px 10px;
                border-radius: 12px;
                text-align: center;
                border-left: 4px solid {color_casos};
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
                transition: transform 0.3s ease;
                height: 100%;">
        <div style="font-size: 1.8rem; color: {color_casos}; margin-bottom: 5px;">
            <i class="fas fa-users"></i>
        </div>
        <div style="font-size: 1.8rem; font-weight: 700; color: {color_casos};">
            {format_number(total_casos)}
        </div>
        <div style="font-size: 0.85rem; color: #6c757d; font-weight: 500; margin-top: 5px;">
            Casos Totales
        </div>
        <div style="font-size: 0.75rem; color: #adb5bd; margin-top: 3px;">
            <i class="fas fa-info-circle"></i> {contexto_kpi}
        </div>
    </div>
    """, unsafe_allow_html=True)

# KPI 2: Casos Graves
with col2:
    color_graves, bg_graves = get_color_by_value(casos_graves, max_graves_global)
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, {bg_graves} 0%, white 100%);
                padding: 15px 10px;
                border-radius: 12px;
                text-align: center;
                border-left: 4px solid {color_graves};
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
                transition: transform 0.3s ease;
                height: 100%;">
        <div style="font-size: 1.8rem; color: {color_graves}; margin-bottom: 5px;">
            <i class="fas fa-exclamation-triangle"></i>
        </div>
        <div style="font-size: 1.8rem; font-weight: 700; color: {color_graves};">
            {format_number(casos_graves)}
        </div>
        <div style="font-size: 0.85rem; color: #6c757d; font-weight: 500; margin-top: 5px;">
            Casos Graves
        </div>
        <div style="font-size: 0.75rem; color: #adb5bd; margin-top: 3px;">
            <i class="fas fa-percent"></i> {(casos_graves/total_casos*100 if total_casos > 0 else 0):.1f}% del total
        </div>
    </div>
    """, unsafe_allow_html=True)

# KPI 3: Duración Mediana
with col3:
    if duracion_mediana <= 2:
        color_duracion, bg_duracion = "#28a745", "#d4edda"
    elif duracion_mediana <= 4:
        color_duracion, bg_duracion = "#ffc107", "#fff3cd"
    elif duracion_mediana <= 8:
        color_duracion, bg_duracion = "#fd7e14", "#ffe5b4"
    else:
        color_duracion, bg_duracion = "#dc3545", "#f8d7da"
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, {bg_duracion} 0%, white 100%);
                padding: 15px 10px;
                border-radius: 12px;
                text-align: center;
                border-left: 4px solid {color_duracion};
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
                transition: transform 0.3s ease;
                height: 100%;">
        <div style="font-size: 1.8rem; color: {color_duracion}; margin-bottom: 5px;">
            <i class="fas fa-clock"></i>
        </div>
        <div style="font-size: 1.8rem; font-weight: 700; color: {color_duracion};">
            {format_number(duracion_mediana)}
        </div>
        <div style="font-size: 0.85rem; color: #6c757d; font-weight: 500; margin-top: 5px;">
            Duración Mediana
        </div>
        <div style="font-size: 0.75rem; color: #adb5bd; margin-top: 3px;">
            <i class="fas fa-calendar-week"></i> semanas
        </div>
    </div>
    """, unsafe_allow_html=True)

# KPI 4: Tasa Reinfección
with col4:
    if tasa_reinfeccion <= 5:
        color_reinfeccion, bg_reinfeccion = "#28a745", "#d4edda"
    elif tasa_reinfeccion <= 15:
        color_reinfeccion, bg_reinfeccion = "#ffc107", "#fff3cd"
    elif tasa_reinfeccion <= 30:
        color_reinfeccion, bg_reinfeccion = "#fd7e14", "#ffe5b4"
    else:
        color_reinfeccion, bg_reinfeccion = "#dc3545", "#f8d7da"
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, {bg_reinfeccion} 0%, white 100%);
                padding: 15px 10px;
                border-radius: 12px;
                text-align: center;
                border-left: 4px solid {color_reinfeccion};
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
                transition: transform 0.3s ease;
                height: 100%;">
        <div style="font-size: 1.8rem; color: {color_reinfeccion}; margin-bottom: 5px;">
            <i class="fas fa-redo"></i>
        </div>
        <div style="font-size: 1.8rem; font-weight: 700; color: {color_reinfeccion};">
            {format_float(tasa_reinfeccion)}%
        </div>
        <div style="font-size: 0.85rem; color: #6c757d; font-weight: 500; margin-top: 5px;">
            Tasa Reinfección
        </div>
        <div style="font-size: 0.75rem; color: #adb5bd; margin-top: 3px;">
            <i class="fas fa-users"></i> {len(reinfecciones):,} casos
        </div>
    </div>
    """, unsafe_allow_html=True)

# KPI 5: Tasa Crecimiento
with col5:
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, {bg_tendencia} 0%, white 100%);
                padding: 15px 10px;
                border-radius: 12px;
                text-align: center;
                border-left: 4px solid {color_tendencia};
                box-shadow: 0 2px 8px rgba(0,0,0,0.06);
                transition: transform 0.3s ease;
                height: 100%;">
        <div style="font-size: 1.8rem; color: {color_tendencia}; margin-bottom: 5px;">
            <i class="fas fa-chart-line"></i>
        </div>
        <div style="font-size: 1.8rem; font-weight: 700; color: {color_tendencia};">
            {format_float(tasa_crecimiento)}%
        </div>
        <div style="font-size: 0.85rem; color: #6c757d; font-weight: 500; margin-top: 5px;">
            Tasa Crecimiento
        </div>
        <div style="font-size: 0.75rem; background-color: {bg_tendencia}; padding: 3px 10px; border-radius: 12px; margin-top: 5px; display: inline-block;">
            <i class="fas {icono_tendencia}" style="color: {color_tendencia};"></i>
            <span style="color: {color_tendencia}; font-weight: 500;">{texto_tendencia}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ========================================
# MAPA GEOGRÁFICO DE CASOS + GIF INFORMATIVO
# ========================================

# Título profesional del mapa
st.markdown("""
<div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
            padding: 15px 20px; 
            border-radius: 10px; 
            margin-bottom: 15px;">
    <h4 style="color: white; margin: 0; font-weight: 600;">
        <i class="fas fa-map-marked-alt" style="color: #4facfe;"></i> Distribución Geográfica de Casos
    </h4>
    <p style="color: #a8d8ea; margin: 5px 0 0 0; font-size: 0.85rem;">
        <i class="fas fa-filter"></i> Visualización por región según filtros seleccionados
    </p>
</div>
""", unsafe_allow_html=True)

# Selector de año para el mapa (cuando hay múltiples años)
anos_en_filtro = sorted(df_filtrado['ano'].unique())
mostrar_selector_ano = len(anos_en_filtro) > 1 and ano_seleccionado == 'TODOS'

if mostrar_selector_ano:
    st.markdown("""
    <div style="background: #f8f9fa; 
                padding: 12px 18px; 
                border-radius: 8px; 
                margin-bottom: 15px;
                border-left: 4px solid #4facfe;">
        <div style="display: flex; align-items: center; gap: 15px; flex-wrap: wrap;">
            <span style="font-weight: 600; color: #2c3e50;">
                <i class="fas fa-calendar-alt" style="color: #4facfe;"></i> Año a visualizar:
            </span>
    """, unsafe_allow_html=True)
    
    col_selector1, col_selector2 = st.columns([1, 4])
    with col_selector1:
        ano_mapa_seleccionado = st.selectbox(
            "Seleccionar año",
            options=['TODOS'] + [int(a) for a in anos_en_filtro],
            key='selector_ano_mapa',
            label_visibility='collapsed'
        )
    with col_selector2:
        st.markdown("""
        <span style="font-size: 0.85rem; color: #6c757d;">
            <i class="fas fa-info-circle"></i> 
            Selecciona un año específico para ver la distribución, o "TODOS" para ver el acumulado
        </span>
        """, unsafe_allow_html=True)
    
    st.markdown("</div></div>", unsafe_allow_html=True)
else:
    ano_mapa_seleccionado = 'TODOS'

# Filtrar datos para el mapa según el selector
if ano_mapa_seleccionado != 'TODOS' and ano_mapa_seleccionado is not None:
    df_mapa = df_filtrado[df_filtrado['ano'] == ano_mapa_seleccionado]
    titulo_mapa = f"Distribución de Casos - {int(ano_mapa_seleccionado)}"
else:
    df_mapa = df_filtrado
    titulo_mapa = "Distribución Acumulada de Casos"

# ========================================
# CARGA DEL GIF
# ========================================
gif_path = Path(__file__).parent / "assets" / "dengue.gif"
gif_base64 = get_gif_base64(gif_path)

# Crear columnas: mapa y GIF al mismo tamaño
col_mapa, col_gif = st.columns([1, 1])

# ========================================
# COLUMNA DEL MAPA
# ========================================
with col_mapa:
    if geodata.get('region') is not None:
        try:
            casos_region = df_mapa.groupby('region').size().reset_index(name='casos')
            
            # Calcular métricas adicionales para tooltips
            casos_region_agg = df_mapa.groupby('region').agg({
                'caso_grave': 'sum',
                'duracion_semanas': 'median'
            }).reset_index()
            casos_region_agg.columns = ['region', 'casos_graves', 'duracion_mediana']
            casos_region_agg['duracion_mediana'] = casos_region_agg['duracion_mediana'].apply(lambda x: math.ceil(x) if pd.notna(x) else 0)
            
            # Unir datos
            casos_region = casos_region.merge(casos_region_agg, on='region', how='left')
            casos_region['casos_graves'] = casos_region['casos_graves'].fillna(0).astype(int)
            casos_region['duracion_mediana'] = casos_region['duracion_mediana'].fillna(0).astype(int)
            
            geo_df = geodata['region']
            nombre_col = None
            for col in geo_df.columns:
                if 'DEP' in col.upper() or 'NOMBRE' in col.upper() or 'NOM' in col.upper():
                    nombre_col = col
                    break
            
            if nombre_col and len(casos_region) > 0:
                geo_df_preparado = preparar_geodata_para_folium(geo_df)
                
                mapa = geo_df_preparado.merge(
                    casos_region,
                    left_on=nombre_col,
                    right_on='region',
                    how='left'
                )
                
                # Rellenar valores nulos
                mapa['casos'] = mapa['casos'].fillna(0).astype(int)
                mapa['casos_graves'] = mapa['casos_graves'].fillna(0).astype(int)
                mapa['duracion_mediana'] = mapa['duracion_mediana'].fillna(0).astype(int)
                
                # Calcular porcentaje de gravedad
                mapa['porcentaje_grave'] = (mapa['casos_graves'] / mapa['casos'] * 100).round(1)
                mapa['porcentaje_grave'] = mapa['porcentaje_grave'].fillna(0)
                
                # Calcular percentiles para coloreo dinámico
                casos_positivos = mapa[mapa['casos'] > 0]['casos']
                if len(casos_positivos) > 0:
                    p25 = casos_positivos.quantile(0.25)
                    p50 = casos_positivos.quantile(0.50)
                    p75 = casos_positivos.quantile(0.75)
                    p90 = casos_positivos.quantile(0.90)
                else:
                    p25 = p50 = p75 = p90 = 0
                
                # Definir categorías de intensidad usando percentiles
                def get_intensidad_percentil(casos, p25, p50, p75, p90):
                    if casos == 0:
                        return 'Sin casos'
                    elif casos <= p25:
                        return 'Baja'
                    elif casos <= p50:
                        return 'Media-Baja'
                    elif casos <= p75:
                        return 'Media-Alta'
                    elif casos <= p90:
                        return 'Alta'
                    else:
                        return 'Muy Alta'
                
                mapa['intensidad'] = mapa['casos'].apply(
                    lambda x: get_intensidad_percentil(x, p25, p50, p75, p90)
                )
                
                # Crear mapa base
                m = folium.Map(
                    location=[-9.19, -75.015],
                    zoom_start=5,
                    tiles='CartoDB positron',
                    control_scale=True
                )
                
                geojson_data = json.loads(mapa.to_json())
                
                # Función para estilo según intensidad
                def style_function(feature):
                    intensidad = feature['properties'].get('intensidad', 'Sin casos')
                    if intensidad == 'Sin casos':
                        return {
                            'fillColor': '#e9ecef',
                            'color': '#adb5bd',
                            'weight': 1,
                            'fillOpacity': 0.6,
                            'dashArray': '3'
                        }
                    elif intensidad == 'Baja':
                        return {
                            'fillColor': '#d4edda',
                            'color': '#28a745',
                            'weight': 1.5,
                            'fillOpacity': 0.7
                        }
                    elif intensidad == 'Media-Baja':
                        return {
                            'fillColor': '#fff3cd',
                            'color': '#ffc107',
                            'weight': 1.5,
                            'fillOpacity': 0.7
                        }
                    elif intensidad == 'Media-Alta':
                        return {
                            'fillColor': '#ffe5b4',
                            'color': '#fd7e14',
                            'weight': 1.5,
                            'fillOpacity': 0.7
                        }
                    elif intensidad == 'Alta':
                        return {
                            'fillColor': '#f8d7da',
                            'color': '#dc3545',
                            'weight': 1.5,
                            'fillOpacity': 0.7
                        }
                    else:  # Muy Alta
                        return {
                            'fillColor': '#c0392b',
                            'color': '#922b21',
                            'weight': 1.5,
                            'fillOpacity': 0.8
                        }
                
                # Tooltip inteligente con HTML
                tooltip = folium.GeoJsonTooltip(
                    fields=[nombre_col, 'casos', 'casos_graves', 'duracion_mediana', 'porcentaje_grave', 'intensidad'],
                    aliases=[
                        'Región:',
                        'Casos Totales:',
                        'Casos Graves:',
                        'Duración Mediana:',
                        '% Gravedad:',
                        'Nivel:'
                    ],
                    localize=True,
                    sticky=True,
                    labels=True,
                    style="""
                        background-color: white;
                        border: 2px solid #2c3e50;
                        border-radius: 8px;
                        box-shadow: 0 4px 15px rgba(0,0,0,0.2);
                        padding: 10px 12px;
                        font-family: 'Segoe UI', sans-serif;
                        font-size: 13px;
                    """
                )
                
                # Añadir capa coroplética con tooltips mejorados
                folium.GeoJson(
                    geojson_data,
                    name='Regiones',
                    style_function=style_function,
                    tooltip=tooltip,
                    highlight_function=lambda x: {
                        'weight': 3,
                        'color': '#0077C8',
                        'dashArray': '',
                        'fillOpacity': 0.9
                    }
                ).add_to(m)
                
                # Añadir capa de puntos para casos graves
                if len(mapa[mapa['casos_graves'] > 0]) > 0:
                    for idx, row in mapa[mapa['casos_graves'] > 0].iterrows():
                        if row.geometry is not None:
                            try:
                                centroid = row.geometry.centroid
                                folium.CircleMarker(
                                    location=[centroid.y, centroid.x],
                                    radius=min(12, max(5, row['casos_graves'] / 20)),
                                    popup=f"""
                                    <b>{row[nombre_col]}</b><br>
                                    <b>Casos Graves:</b> {row['casos_graves']:,}<br>
                                    <b>% Gravedad:</b> {row['porcentaje_grave']:.1f}%
                                    """,
                                    color='#e74c3c',
                                    fill=True,
                                    fillColor='#e74c3c',
                                    fillOpacity=0.7,
                                    weight=2
                                ).add_to(m)
                            except:
                                pass
                
                # Añadir control de capas
                folium.LayerControl().add_to(m)
                
                # Mostrar mapa
                st_folium(m, width=None, height=500)
                
                # Calcular estadísticas
                total_regiones = len(mapa)
                regiones_con_casos = len(mapa[mapa['casos'] > 0])
                total_casos_graves = int(mapa['casos_graves'].sum())
                total_casos_mapa = int(mapa['casos'].sum())
                
            else:
                st.info("No hay datos geográficos para los filtros seleccionados")
                total_regiones = 0
                regiones_con_casos = 0
                total_casos_graves = 0
                total_casos_mapa = 0
        except Exception as e:
            st.error(f"Error al generar el mapa: {str(e)}")
            total_regiones = 0
            regiones_con_casos = 0
            total_casos_graves = 0
            total_casos_mapa = 0
    else:
        st.warning("Archivos geoespaciales no disponibles. Verifica que los archivos .gpkg existan en la carpeta data/raw/")
        total_regiones = 0
        regiones_con_casos = 0
        total_casos_graves = 0
        total_casos_mapa = 0

# ========================================
# COLUMNA DEL GIF INFORMATIVO
# ========================================
with col_gif:
    if gif_base64:
        # Inicializar estado si no existe
        if "mostrar_gif_completo" not in st.session_state:
            st.session_state.mostrar_gif_completo = False
        
        st.markdown(f"""
        <style>
        .gif-container {{
            background: linear-gradient(145deg, #ffffff 0%, #f8f9fa 100%);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.08);
            border: 2px solid #e9ecef;
            text-align: center;
            height: 500px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            transition: all 0.3s ease;
        }}
        .gif-container:hover {{
            border-color: #4facfe;
            box-shadow: 0 6px 30px rgba(79, 172, 254, 0.15);
            transform: translateY(-2px);
        }}
        .gif-title {{
            font-size: 0.95rem;
            color: #2c3e50;
            font-weight: 700;
            margin-bottom: 12px;
            letter-spacing: 0.5px;
        }}
        .gif-title i {{
            color: #4facfe;
            margin-right: 8px;
        }}
        .gif-image {{
            width: 100%;
            max-height: 400px;
            min-height: 350px;
            object-fit: contain;
            border-radius: 8px;
            background: #f8f9fa;
            padding: 8px;
            border: 1px solid #e9ecef;
        }}
        .gif-footer {{
            font-size: 0.75rem;
            color: #adb5bd;
            margin-top: 12px;
            padding-top: 12px;
            border-top: 1px dashed #e9ecef;
        }}
        .gif-footer i {{
            color: #4facfe;
            margin-right: 4px;
        }}
        .btn-gif-expand {{
            width: 100%;
            margin-top: 10px;
        }}
        /* Estilos para vista completa */
        .gif-full-container {{
            text-align: center;
            padding: 30px 20px;
            background: linear-gradient(145deg, #ffffff 0%, #f8f9fa 100%);
            border-radius: 12px;
            border: 2px solid #4facfe;
            box-shadow: 0 8px 40px rgba(79, 172, 254, 0.15);
            margin-top: 15px;
        }}
        .gif-full-title {{
            color: #2c3e50;
            font-size: 1.1rem;
            font-weight: 700;
            margin-top: 0;
            margin-bottom: 20px;
        }}
        .gif-full-title i {{
            color: #4facfe;
            margin-right: 10px;
        }}
        .gif-full-image {{
            width: 100%;
            max-width: 100%;
            max-height: 700px;
            min-height: 400px;
            object-fit: contain;
            border-radius: 12px;
            box-shadow: 0 4px 30px rgba(79, 172, 254, 0.2);
            background: #ffffff;
            padding: 10px;
            border: 1px solid #e9ecef;
        }}
        .gif-full-footer {{
            color: #6c757d;
            font-size: 0.85rem;
            margin-top: 20px;
            padding-top: 15px;
            border-top: 1px solid #e9ecef;
        }}
        .gif-full-footer i {{
            color: #4facfe;
            margin-right: 6px;
        }}
        </style>
        
        <div class="gif-container">
            <div class="gif-title">
                <i class="fas fa-play-circle"></i> Ciclo de Transmisión del Dengue
            </div>
            <img src="{gif_base64}" 
                 alt="Ciclo de transmisión del dengue" 
                 class="gif-image">
            <div class="gif-footer">
                <i class="fas fa-info-circle"></i> 
                Fuente: Ministerio de Salud
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Botón para abrir vista completa
        if st.button("Ver en tamaño completo", key="btn_ver_gif", use_container_width=True):
            st.session_state.mostrar_gif_completo = not st.session_state.mostrar_gif_completo
        
        # Mostrar GIF completo si el estado es True
        if st.session_state.mostrar_gif_completo:
            st.markdown("---")
            st.markdown(f"""
            <div class="gif-full-container">
                <div class="gif-full-title">
                    <i class="fas fa-play-circle"></i> 
                    Ciclo de Transmisión del Dengue - Vista Completa
                </div>
                <img src="{gif_base64}" 
                     alt="Ciclo de transmisión del dengue - Vista completa" 
                     class="gif-full-image">
                <div class="gif-full-footer">
                    <i class="fas fa-info-circle"></i> 
                    Ciclo de transmisión del dengue - Fuente: Ministerio de Salud
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            if st.button("Cerrar vista completa", key="btn_cerrar_gif", use_container_width=True):
                st.session_state.mostrar_gif_completo = False
                st.rerun()
    
    else:
        st.markdown("""
        <div style="background: white; 
                    padding: 30px 20px; 
                    border-radius: 12px; 
                    box-shadow: 0 2px 10px rgba(0,0,0,0.08); 
                    border: 2px dashed #dee2e6;
                    text-align: center;
                    height: 500px;
                    display: flex;
                    flex-direction: column;
                    justify-content: center;
                    align-items: center;">
            <div style="font-size: 3.5rem; color: #dee2e6; margin-bottom: 15px;">
                <i class="fas fa-file-video"></i>
            </div>
            <div style="font-size: 0.95rem; color: #6c757d; font-weight: 500;">
                <i class="fas fa-exclamation-triangle" style="color: #ffc107;"></i> 
                Recurso no disponible
            </div>
            <div style="font-size: 0.75rem; color: #adb5bd; margin-top: 8px;">
                Verifique que el archivo <strong>dengue.gif</strong> se encuentre en la carpeta <strong>assets/</strong>
            </div>
        </div>
        """, unsafe_allow_html=True)

# ========================================
# ESTADÍSTICAS RÁPIDAS DEL MAPA
# ========================================
st.markdown(f"""
<div style="background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); 
            padding: 15px 20px; 
            border-radius: 10px; 
            margin-top: 15px;
            border-left: 4px solid #4facfe;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);">
    <div style="display: flex; gap: 30px; flex-wrap: wrap; justify-content: center;">
        <div style="text-align: center;">
            <span style="font-size: 0.85rem; color: #6c757d; display: block;">
                <i class="fas fa-users" style="color: #4facfe;"></i> <b>Total Regiones</b>
            </span>
            <span style="font-size: 1.3rem; font-weight: 700; color: #2c3e50;">
                {total_regiones}
            </span>
        </div>
        <div style="text-align: center;">
            <span style="font-size: 0.85rem; color: #6c757d; display: block;">
                <i class="fas fa-map-pin" style="color: #28a745;"></i> <b>Regiones con casos</b>
            </span>
            <span style="font-size: 1.3rem; font-weight: 700; color: #28a745;">
                {regiones_con_casos}
            </span>
        </div>
        <div style="text-align: center;">
            <span style="font-size: 0.85rem; color: #6c757d; display: block;">
                <i class="fas fa-exclamation-triangle" style="color: #e74c3c;"></i> <b>Casos graves</b>
            </span>
            <span style="font-size: 1.3rem; font-weight: 700; color: #e74c3c;">
                {total_casos_graves:,}
            </span>
        </div>
        <div style="text-align: center;">
            <span style="font-size: 0.85rem; color: #6c757d; display: block;">
                <i class="fas fa-chart-bar" style="color: #0077C8;"></i> <b>Total casos</b>
            </span>
            <span style="font-size: 1.3rem; font-weight: 700; color: #0077C8;">
                {total_casos_mapa:,}
            </span>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)




# ========================================
# LEYENDA HORIZONTAL DEBAJO DEL MAPA
# ========================================
st.markdown("---")

# Contenedor principal de la leyenda
st.markdown("""
<div style="background-color: #f8f9fa; padding: 15px; border-radius: 8px; border: 1px solid #dee2e6; margin-top: 10px;">
    <div style="display: flex; align-items: center; justify-content: center; gap: 25px; flex-wrap: wrap;">
        <span style="font-weight: 600; color: #2c3e50; font-size: 0.9rem; margin-right: 10px;">
            Leyenda de Intensidad:
        </span>
        <span style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 20px; height: 15px; background-color: #a8e6cf; border: 1px solid #55a88b; border-radius: 2px; display: inline-block;"></span>
            <span style="font-size: 0.85rem; color: #2c3e50;">Baja</span>
        </span>
        <span style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 20px; height: 15px; background-color: #ffe08c; border: 1px solid #d4a843; border-radius: 2px; display: inline-block;"></span>
            <span style="font-size: 0.85rem; color: #2c3e50;">Media-Baja</span>
        </span>
        <span style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 20px; height: 15px; background-color: #ffb347; border: 1px solid #cc7a2e; border-radius: 2px; display: inline-block;"></span>
            <span style="font-size: 0.85rem; color: #2c3e50;">Media-Alta</span>
        </span>
        <span style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 20px; height: 15px; background-color: #e8836b; border: 1px solid #c45a42; border-radius: 2px; display: inline-block;"></span>
            <span style="font-size: 0.85rem; color: #2c3e50;">Alta</span>
        </span>
        <span style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 20px; height: 15px; background-color: #b33c2f; border: 1px solid #8a2a1f; border-radius: 2px; display: inline-block;"></span>
            <span style="font-size: 0.85rem; color: #2c3e50;">Muy Alta</span>
        </span>
        <span style="display: flex; align-items: center; gap: 6px;">
            <span style="width: 20px; height: 15px; background-color: #e9ecef; border: 1px solid #adb5bd; border-radius: 2px; display: inline-block;"></span>
            <span style="font-size: 0.85rem; color: #2c3e50;">Sin información</span>
        </span>
    </div>
</div>
""", unsafe_allow_html=True)

# Información adicional en línea horizontal
st.markdown("""
<div style="display: flex; justify-content: center; gap: 30px; margin-top: 10px; padding: 10px; flex-wrap: wrap;">
    <span style="font-size: 0.8rem; color: #6c757d;">
        <span style="width: 10px; height: 10px; background-color: #c0392b; border-radius: 50%; display: inline-block; margin-right: 5px;"></span>
        Puntos rojos: casos graves
    </span>
    <span style="font-size: 0.8rem; color: #6c757d;">
        <span style="color: #4facfe; font-weight: bold; margin-right: 5px;">i</span>
        Hover para ver detalles
    </span>
    <span style="font-size: 0.8rem; color: #6c757d;">
        <span style="color: #4facfe; font-weight: bold; margin-right: 5px;">%</span>
        Colores basados en percentiles
    </span>
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# ========================================
# EVOLUCIÓN TEMPORAL DE CASOS
# ========================================

# Determinar contexto para el título
if ano_seleccionado != 'TODOS' and semana_seleccionada != 'TODAS':
    titulo_evolucion = f"Evolución de Casos - SE {semana_seleccionada}, {ano_seleccionado}"
elif ano_seleccionado != 'TODOS':
    titulo_evolucion = f"Evolución de Casos - {ano_seleccionado}"
elif region_seleccionada != 'TODOS':
    titulo_evolucion = f"Evolución de Casos - {region_seleccionada}"
else:
    titulo_evolucion = "Evolución de Casos - Comparativa Interanual"

st.markdown(f"""
<div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
            padding: 15px 20px; 
            border-radius: 10px; 
            margin-bottom: 15px;">
    <h4 style="color: white; margin: 0; font-weight: 600;">
        <i class="fas fa-chart-line" style="color: #4facfe;"></i> {titulo_evolucion}
    </h4>
    <p style="color: #a8d8ea; margin: 5px 0 0 0; font-size: 0.85rem;">
        <i class="fas fa-filter"></i> {f'Año: {ano_seleccionado}' if ano_seleccionado != 'TODOS' else 'Todos los años'} | 
        {f'SE {semana_seleccionada}' if semana_seleccionada != 'TODAS' else 'Todas las semanas'} |
        {f'Región: {region_seleccionada}' if region_seleccionada != 'TODOS' else 'Todas las regiones'}
    </p>
</div>
""", unsafe_allow_html=True)

if ano_seleccionado != 'TODOS':
    # CASO 1: Año específico - Evolución semanal
    casos_semana = df_filtrado.groupby('semana').size().reset_index(name='casos')
    
    if len(casos_semana) > 0:
        # Calcular métricas
        total_casos_semana = casos_semana['casos'].sum()
        max_semana = casos_semana.loc[casos_semana['casos'].idxmax(), 'semana']
        max_casos_semana = casos_semana['casos'].max()
        promedio_semana = casos_semana['casos'].mean()
        mediana_semana = casos_semana['casos'].median()
        
        # Mostrar métricas en fila
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.metric("Total Casos", f"{total_casos_semana:,}")
        with col_m2:
            st.metric("Semana Pico", f"SE {max_semana}", delta=f"{max_casos_semana:,} casos")
        with col_m3:
            st.metric("Promedio/Semana", f"{promedio_semana:.0f}")
        with col_m4:
            st.metric("Mediana/Semana", f"{mediana_semana:.0f}")
        
        # Calcular rango para la ordenada
        max_casos = casos_semana['casos'].max()
        y_max = max_casos * 1.2
        
        # Crear gráfico de área con mejor diseño
        fig = px.area(
            casos_semana,
            x='semana',
            y='casos',
            labels={'semana': 'Semana Epidemiológica', 'casos': 'Casos'},
            title=f"<b>Evolución Semanal de Casos - {int(ano_seleccionado)}</b>"
        )
        fig.update_traces(
            fill='tozeroy',
            line=dict(width=3, color='#2E86C1'),
            fillcolor='rgba(46, 134, 193, 0.2)',
            hovertemplate='<b>Semana %{x}</b><br>Casos: %{y:,}<extra></extra>'
        )
        fig.update_layout(
            showlegend=False,
            plot_bgcolor='white',
            paper_bgcolor='white',
            height=400,
            margin=dict(l=10, r=10, t=40, b=10),
            xaxis=dict(
                tickmode='linear',
                tick0=1,
                dtick=max(1, len(casos_semana)//15),
                title='Semana',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                gridcolor='#f0f0f0',
                zerolinecolor='#e0e0e0'
            ),
            yaxis=dict(
                tickmode='linear',
                tick0=0,
                dtick=max(1, math.ceil(max_casos / 10)),
                range=[0, y_max],
                title='Casos',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                gridcolor='#f0f0f0',
                zerolinecolor='#e0e0e0'
            ),
            hovermode='x unified'
        )
        st.plotly_chart(fig, width='stretch')
        
        # Mostrar resumen estadístico con Font Awesome
        st.markdown("""
        <style>
        /* Estilo para el expander con gradiente */
        .stats-expander {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%) !important;
            color: white !important;
            border-radius: 10px !important;
            padding: 10px 18px !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
            border: 2px solid #667eea !important;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.2) !important;
            transition: all 0.3s ease !important;
        }
        .stats-expander:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.3) !important;
            border-color: #764ba2 !important;
        }
        .stats-expander .streamlit-expanderHeader {
            background: transparent !important;
            color: white !important;
            padding: 8px 0 !important;
        }
        .stats-expander .streamlit-expanderHeader p {
            color: white !important;
            font-size: 1rem !important;
            font-weight: 600 !important;
        }
        .stats-expander .streamlit-expanderHeader .streamlit-expanderIcon {
            color: #667eea !important;
        }
        .stats-expander .streamlit-expanderContent {
            background: white !important;
            border-radius: 0 0 10px 10px !important;
            padding: 20px !important;
            border: 2px solid #667eea !important;
            border-top: none !important;
        }
        </style>
        """, unsafe_allow_html=True)
        
        with st.expander("ANÁLISIS ESTADÍSTICO DETALLADO", expanded=False):
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                        padding: 12px 18px; 
                        border-radius: 8px; 
                        margin-bottom: 20px;
                        box-shadow: 0 2px 10px rgba(102, 126, 234, 0.2);">
                <h5 style="color: white; margin: 0; font-weight: 600; display: flex; align-items: center; gap: 10px;">
                    <i class="fas fa-chart-pie" style="color: white; font-size: 1.2rem;"></i> 
                    <span>Resumen Estadístico</span>
                    <span style="margin-left: auto; font-size: 0.8rem; opacity: 0.8; font-weight: 400;">
                        <i class="fas fa-calendar-alt"></i> {len(casos_semana)} semanas
                    </span>
                </h5>
            </div>
            """, unsafe_allow_html=True)
            
            col_stats1, col_stats2, col_stats3 = st.columns(3)
            with col_stats1:
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #667eea; margin-bottom: 8px;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-arrow-up" style="color: #28a745;"></i> <b>Máximo</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {max_casos_semana:,} casos <span style="font-size: 0.8rem; font-weight: 400; color: #6c757d;">(SE {max_semana})</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #dc3545; margin-bottom: 8px;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-arrow-down" style="color: #dc3545;"></i> <b>Mínimo</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {casos_semana['casos'].min():,} casos
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #ffc107;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-arrows-alt-h" style="color: #ffc107;"></i> <b>Rango</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {max_casos_semana - casos_semana['casos'].min():,} casos
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col_stats2:
                semanas_con_casos = len(casos_semana[casos_semana['casos'] > 0])
                semanas_totales = len(casos_semana)
                tendencia = 'Creciente' if casos_semana['casos'].iloc[-1] > casos_semana['casos'].iloc[0] else 'Decreciente' if casos_semana['casos'].iloc[-1] < casos_semana['casos'].iloc[0] else 'Estable'
                color_tendencia = '#28a745' if 'Creciente' in tendencia else '#dc3545' if 'Decreciente' in tendencia else '#6c757d'
                icono_tendencia = 'fa-arrow-up' if 'Creciente' in tendencia else 'fa-arrow-down' if 'Decreciente' in tendencia else 'fa-minus'
                
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #28a745; margin-bottom: 8px;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-calendar-check" style="color: #28a745;"></i> <b>Semanas activas</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {semanas_con_casos}/{semanas_totales}
                        <span style="font-size: 0.8rem; font-weight: 400; color: #6c757d;">({(semanas_con_casos/semanas_totales*100):.1f}%)</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid {color_tendencia};">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas {icono_tendencia}" style="color: {color_tendencia};"></i> <b>Tendencia</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600; color: {color_tendencia};">
                        {tendencia}
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            with col_stats3:
                p25 = casos_semana['casos'].quantile(0.25)
                p50 = casos_semana['casos'].quantile(0.50)
                p75 = casos_semana['casos'].quantile(0.75)
                
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #17a2b8; margin-bottom: 8px;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-percent" style="color: #17a2b8;"></i> <b>Percentil 25</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {p25:.0f} casos
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #6f42c1; margin-bottom: 8px;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-percent" style="color: #6f42c1;"></i> <b>Percentil 50</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {p50:.0f} casos
                    </div>
                </div>
                """, unsafe_allow_html=True)
                st.markdown(f"""
                <div style="padding: 12px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #fd7e14;">
                    <div style="font-size: 0.85rem; color: #6c757d;">
                        <i class="fas fa-percent" style="color: #fd7e14;"></i> <b>Percentil 75</b>
                    </div>
                    <div style="font-size: 1.1rem; font-weight: 600;">
                        {p75:.0f} casos
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.info("No hay casos registrados para los filtros seleccionados")

else:
    # CASO 2: Todos los años - Comparativa interanual
    casos_anuales = df_filtrado.groupby(['ano', 'semana']).size().reset_index(name='casos')
    
    if len(casos_anuales) > 0:
        # Calcular métricas generales
        anos_unicos = sorted(casos_anuales['ano'].unique())
        total_por_ano = casos_anuales.groupby('ano')['casos'].sum().reset_index()
        # Convertir año a entero para eliminar el .0
        total_por_ano['ano'] = total_por_ano['ano'].astype(int)
        max_ano = total_por_ano.loc[total_por_ano['casos'].idxmax(), 'ano']
        max_casos_ano = total_por_ano['casos'].max()
        
        # Mostrar métricas en fila
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.metric("Años Analizados", len(anos_unicos))
        with col_m2:
            st.metric("Total Histórico", f"{total_por_ano['casos'].sum():,}")
        with col_m3:
            st.metric("Año Pico", max_ano, delta=f"{max_casos_ano:,} casos")
        with col_m4:
            promedio_historico = total_por_ano['casos'].mean()
            st.metric("Promedio Anual", f"{promedio_historico:,.0f}")
        
        # Calcular rango para la ordenada
        max_casos = casos_anuales['casos'].max()
        y_max = max_casos * 1.2
        
        # Colores profesionales
        colores_profesionales = ['#1B4F72', '#CB4335', '#1E8449', '#7D3C98', '#D35400', '#2C3E50', '#16A085', '#C0392B']
        
        # Crear figura con áreas
        fig = go.Figure()
        
        for i, ano in enumerate(anos_unicos):
            datos_ano = casos_anuales[casos_anuales['ano'] == ano]
            color = colores_profesionales[i % len(colores_profesionales)]
            
            fig.add_trace(go.Scatter(
                x=datos_ano['semana'],
                y=datos_ano['casos'],
                mode='lines',
                name=str(int(ano)),  # Convertir a entero para eliminar .0
                line=dict(color=color, width=3),
                fill='tozeroy',
                fillcolor=f'rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.15)',
                hovertemplate=f'<b>Año {int(ano)}</b><br>Semana %{{x}}<br>Casos: %{{y:,}}<extra></extra>'
            ))
        
        fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            height=400,
            margin=dict(l=10, r=10, t=10, b=10),
            xaxis=dict(
                tickmode='linear',
                tick0=1,
                dtick=max(1, len(casos_anuales['semana'].unique())//15),
                title='Semana',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                gridcolor='#f0f0f0',
                zerolinecolor='#e0e0e0'
            ),
            yaxis=dict(
                tickmode='linear',
                tick0=0,
                dtick=max(1, math.ceil(max_casos / 10)),
                range=[0, y_max],
                title='Casos',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                gridcolor='#f0f0f0',
                zerolinecolor='#e0e0e0'
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(size=11, color='#555')
            ),
            hovermode='x unified'
        )
        st.plotly_chart(fig, width='stretch')
        
        # Mostrar resumen comparativo con Font Awesome
        st.markdown("""
        <style>
        /* Estilo para el expander con gradiente */
        .comparative-expander {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%) !important;
            color: white !important;
            border-radius: 10px !important;
            padding: 10px 18px !important;
            font-weight: 600 !important;
            font-size: 1rem !important;
            border: 2px solid #4facfe !important;
            box-shadow: 0 4px 15px rgba(79, 172, 254, 0.2) !important;
            transition: all 0.3s ease !important;
        }
        .comparative-expander:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 20px rgba(79, 172, 254, 0.3) !important;
            border-color: #00f2fe !important;
        }
        .comparative-expander .streamlit-expanderHeader {
            background: transparent !important;
            color: white !important;
            padding: 8px 0 !important;
        }
        .comparative-expander .streamlit-expanderHeader p {
            color: white !important;
            font-size: 1rem !important;
            font-weight: 600 !important;
        }
        .comparative-expander .streamlit-expanderHeader .streamlit-expanderIcon {
            color: #4facfe !important;
        }
        .comparative-expander .streamlit-expanderContent {
            background: white !important;
            border-radius: 0 0 10px 10px !important;
            padding: 20px !important;
            border: 2px solid #4facfe !important;
            border-top: none !important;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Crear dataframe para la comparativa
        comparativa_df = total_por_ano.sort_values('ano')
        comparativa_df['ano'] = comparativa_df['ano'].astype(int)
        comparativa_df['% del Total'] = (comparativa_df['casos'] / comparativa_df['casos'].sum() * 100).round(1)
        comparativa_df['Acumulado'] = comparativa_df['casos'].cumsum()
        
        with st.expander("ANÁLISIS COMPARATIVO INTERANUAL", expanded=False):
            st.markdown(f"""
            <div style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); 
                        padding: 12px 18px; 
                        border-radius: 8px; 
                        margin-bottom: 20px;
                        box-shadow: 0 2px 10px rgba(79, 172, 254, 0.2);">
                <h5 style="color: white; margin: 0; font-weight: 600; display: flex; align-items: center; gap: 10px;">
                    <i class="fas fa-balance-scale" style="color: white; font-size: 1.2rem;"></i> 
                    <span>Comparativa por Año</span>
                    <span style="margin-left: auto; font-size: 0.8rem; opacity: 0.8; font-weight: 400;">
                        <i class="fas fa-calendar-alt"></i> {len(comparativa_df)} años
                    </span>
                </h5>
            </div>
            """, unsafe_allow_html=True)
            
            col_tabla1, col_tabla2 = st.columns(2)
            with col_tabla1:
                st.dataframe(
                    comparativa_df,
                    width='stretch',
                    hide_index=True,
                    column_config={
                        'ano': st.column_config.NumberColumn("Año", format="%d"),
                        'casos': st.column_config.NumberColumn("Casos", format="%d"),
                        '% del Total': st.column_config.NumberColumn("% del Total", format="%.1f%%"),
                        'Acumulado': st.column_config.NumberColumn("Acumulado", format="%d")
                    }
                )
            with col_tabla2:
                st.markdown("""
                <div style="padding: 12px; background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%); 
                            border-radius: 8px; 
                            margin-bottom: 12px;
                            border-left: 4px solid #4facfe;">
                    <div style="font-size: 0.9rem; font-weight: 600; color: #2c3e50; margin-bottom: 8px;">
                        <i class="fas fa-exchange-alt" style="color: #4facfe;"></i> Variación Interanual
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                # Mostrar variación porcentual con Font Awesome
                variaciones = []
                for i in range(1, len(comparativa_df)):
                    variacion = ((comparativa_df.iloc[i]['casos'] - comparativa_df.iloc[i-1]['casos']) / comparativa_df.iloc[i-1]['casos'] * 100)
                    variaciones.append(variacion)
                
                for i, ano in enumerate(comparativa_df['ano'][1:], 1):
                    variacion = variaciones[i-1]
                    if variacion > 0:
                        color = '#28a745'
                        icono = 'fa-arrow-up'
                        texto = 'aumento'
                        bg_color = '#d4edda'
                    elif variacion < 0:
                        color = '#dc3545'
                        icono = 'fa-arrow-down'
                        texto = 'disminución'
                        bg_color = '#f8d7da'
                    else:
                        color = '#6c757d'
                        icono = 'fa-minus'
                        texto = 'sin cambios'
                        bg_color = '#e2e3e5'
                    
                    st.markdown(f"""
                    <div style="padding: 10px 14px; 
                                background: {bg_color}; 
                                border-radius: 6px; 
                                margin: 4px 0; 
                                border-left: 4px solid {color};
                                display: flex; 
                                justify-content: space-between; 
                                align-items: center;
                                transition: transform 0.2s ease;">
                        <span style="font-weight: 500; color: #2c3e50;">
                            <i class="fas fa-calendar" style="color: #6c757d;"></i> 
                            {int(ano)} vs {int(comparativa_df.iloc[i-1]['ano'])}
                        </span>
                        <span style="color: {color}; font-weight: 600;">
                            <i class="fas {icono}" style="color: {color};"></i> 
                            {abs(variacion):.1f}% de {texto}
                        </span>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Mostrar resumen de tendencia
                if len(variaciones) > 0:
                    tendencia_general = 'creciente' if sum(1 for v in variaciones if v > 0) > len(variaciones)/2 else 'decreciente'
                    color_tendencia = '#28a745' if tendencia_general == 'creciente' else '#dc3545'
                    icono_tendencia = 'fa-arrow-up' if tendencia_general == 'creciente' else 'fa-arrow-down'
                    bg_tendencia = '#d4edda' if tendencia_general == 'creciente' else '#f8d7da'
                    
                    st.markdown(f"""
                    <div style="padding: 12px 16px; 
                                background: {bg_tendencia}; 
                                border-radius: 8px; 
                                margin-top: 12px; 
                                border-left: 4px solid {color_tendencia};
                                display: flex; 
                                justify-content: space-between; 
                                align-items: center;">
                        <span style="font-weight: 500; color: #2c3e50;">
                            <i class="fas fa-chart-simple" style="color: {color_tendencia};"></i> 
                            Tendencia General
                        </span>
                        <span style="color: {color_tendencia}; font-weight: 700; font-size: 1.05rem;">
                            <i class="fas {icono_tendencia}" style="color: {color_tendencia};"></i> 
                            {tendencia_general.upper()}
                        </span>
                    </div>
                    """, unsafe_allow_html=True)
    else:
        st.info("No hay datos suficientes para la comparativa")

st.markdown("---")

# ========================================
# TOP PROVINCIAS Y ANÁLISIS DE GRAVEDAD
# ========================================
col1, col2 = st.columns(2)

with col1:
    # Determinar título según filtros
    if ano_seleccionado != 'TODOS' and semana_seleccionada != 'TODAS':
        titulo_top = f"Top Provincias - SE {semana_seleccionada}, {ano_seleccionado}"
    elif ano_seleccionado != 'TODOS':
        titulo_top = f"Top Provincias - {ano_seleccionado}"
    elif region_seleccionada != 'TODOS':
        titulo_top = f"Top Provincias - {region_seleccionada}"
    else:
        titulo_top = "Top 15 Provincias con Más Casos"
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
                padding: 15px 20px; 
                border-radius: 10px; 
                margin-bottom: 15px;">
        <h4 style="color: white; margin: 0; font-weight: 600;">
            <i class="fas fa-trophy" style="color: #FFD700;"></i> {titulo_top}
        </h4>
        <p style="color: #a8d8ea; margin: 5px 0 0 0; font-size: 0.85rem;">
            <i class="fas fa-filter"></i> {f'Año: {ano_seleccionado}' if ano_seleccionado != 'TODOS' else 'Todos los años'} | 
            {f'SE {semana_seleccionada}' if semana_seleccionada != 'TODAS' else 'Todas las semanas'}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Crear ranking de provincias
    top_provincias = df_filtrado.groupby('provincia').size().reset_index(name='casos')
    
    # Determinar cantidad a mostrar según filtros
    if region_seleccionada != 'TODOS':
        top_provincias = top_provincias.sort_values('casos', ascending=False)
        max_mostrar = len(top_provincias)
    else:
        top_provincias = top_provincias.sort_values('casos', ascending=False).head(15)
        max_mostrar = 15
    
    if len(top_provincias) > 0:
        # Calcular métricas
        total_casos_top = top_provincias['casos'].sum()
        provincia_max = top_provincias.iloc[0]['provincia']
        casos_max = top_provincias.iloc[0]['casos']
        porcentaje_max = (casos_max / total_casos_top * 100) if total_casos_top > 0 else 0
        
        # Mostrar métricas rápidas
        col_m1, col_m2, col_m3 = st.columns(3)
        with col_m1:
            st.metric("Total Casos", f"{total_casos_top:,}")
        with col_m2:
            st.metric("Provincia Líder", provincia_max, delta=f"{casos_max:,} casos")
        with col_m3:
            st.metric("Concentración", f"{porcentaje_max:.1f}%", delta="del total")
        
        # Crear gráfico de barras horizontal
        fig = px.bar(
            top_provincias,
            x='casos',
            y='provincia',
            orientation='h',
            labels={'provincia': 'Provincia', 'casos': 'Casos'},
            text='casos',
            color='casos',
            color_continuous_scale='Blues',
            title=f"<b>Ranking de Provincias</b>"
        )
        fig.update_traces(
            textposition='outside',
            texttemplate='%{text:.0f}',
            marker_line_color='rgba(0,0,0,0.1)',
            marker_line_width=0.5
        )
        fig.update_layout(
            showlegend=False,
            height=400,
            margin=dict(l=10, r=30, t=40, b=10),
            plot_bgcolor='white',
            paper_bgcolor='white',
            xaxis=dict(
                tickmode='linear',
                tick0=0,
                dtick=max(1, top_provincias['casos'].max()//10),
                title='Casos',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                gridcolor='#f0f0f0'
            ),
            yaxis=dict(
                title='Provincia',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                categoryorder='total ascending'
            ),
            coloraxis_showscale=False,
            hovermode='y'
        )
        st.plotly_chart(fig, width='stretch')
    else:
        st.info("No hay casos registrados para los filtros seleccionados")

with col2:
    # Determinar título según filtros
    if region_seleccionada != 'TODOS':
        titulo_gravedad = f"Casos Graves - {region_seleccionada}"
    elif ano_seleccionado != 'TODOS':
        titulo_gravedad = f"Casos Graves - {ano_seleccionado}"
    else:
        titulo_gravedad = "Casos Graves por Región"
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
                padding: 15px 20px; 
                border-radius: 10px; 
                margin-bottom: 15px;">
        <h4 style="color: white; margin: 0; font-weight: 600;">
            <i class="fas fa-heartbeat" style="color: #FF6B6B;"></i> {titulo_gravedad}
        </h4>
        <p style="color: #a8d8ea; margin: 5px 0 0 0; font-size: 0.85rem;">
            <i class="fas fa-percent"></i> Proporción de casos graves por región
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Análisis de gravedad por región
    gravedad_region = df_filtrado.groupby('region').agg({
        'caso_grave': 'sum',
        'region': 'size'
    }).rename(columns={'region': 'total'}).reset_index()
    
    gravedad_region.columns = ['region', 'casos_graves', 'total_casos']
    gravedad_region['no_graves'] = gravedad_region['total_casos'] - gravedad_region['casos_graves']
    gravedad_region['porcentaje_grave'] = (gravedad_region['casos_graves'] / gravedad_region['total_casos'] * 100).round(1)
    
    # Ordenar por casos graves
    gravedad_region = gravedad_region.sort_values('casos_graves', ascending=False).head(10)
    
    if len(gravedad_region) > 0:
        # Calcular métricas
        total_graves = gravedad_region['casos_graves'].sum()
        total_casos_region = gravedad_region['total_casos'].sum()
        porcentaje_total_grave = (total_graves / total_casos_region * 100) if total_casos_region > 0 else 0
        region_max_grave = gravedad_region.iloc[0]['region']
        casos_max_grave = gravedad_region.iloc[0]['casos_graves']
        
        # Mostrar métricas rápidas
        col_m1, col_m2, col_m3 = st.columns(3)
        with col_m1:
            st.metric("Total Graves", f"{total_graves:,}", delta=f"{porcentaje_total_grave:.1f}%")
        with col_m2:
            st.metric("Región Crítica", region_max_grave, delta=f"{casos_max_grave:,} graves")
        with col_m3:
            region_max_pct = gravedad_region.loc[gravedad_region['porcentaje_grave'].idxmax(), 'region']
            max_pct = gravedad_region['porcentaje_grave'].max()
            st.metric("Mayor % Graves", region_max_pct, delta=f"{max_pct:.1f}%")
        
        # Crear gráfico de barras apiladas
        fig = go.Figure()
        
        fig.add_trace(go.Bar(
            y=gravedad_region['region'],
            x=gravedad_region['no_graves'],
            name='No Graves',
            orientation='h',
            marker_color='#74b9ff',
            text=gravedad_region['no_graves'].apply(lambda x: f"{x:,}"),
            textposition='inside',
            textfont=dict(color='white', size=10)
        ))
        
        fig.add_trace(go.Bar(
            y=gravedad_region['region'],
            x=gravedad_region['casos_graves'],
            name='Graves',
            orientation='h',
            marker_color='#e74c3c',
            text=gravedad_region['casos_graves'].apply(lambda x: f"{x:,}"),
            textposition='inside',
            textfont=dict(color='white', size=10)
        ))
        
        fig.update_layout(
            barmode='stack',
            height=400,
            margin=dict(l=10, r=10, t=10, b=10),
            plot_bgcolor='white',
            paper_bgcolor='white',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(size=11, color='#555')
            ),
            xaxis=dict(
                tickmode='linear',
                tick0=0,
                dtick=max(1, gravedad_region['total_casos'].max()//10),
                title='Casos',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555'),
                gridcolor='#f0f0f0'
            ),
            yaxis=dict(
                title='Región',
                title_font=dict(size=13, color='#333'),
                tickfont=dict(size=11, color='#555')
            ),
            hovermode='y'
        )
        
        # Añadir anotaciones con porcentaje de gravedad
        for i, row in gravedad_region.iterrows():
            fig.add_annotation(
                x=row['total_casos'] + (gravedad_region['total_casos'].max() * 0.05),
                y=row['region'],
                text=f"{row['porcentaje_grave']}%",
                showarrow=False,
                font=dict(size=11, color='#e74c3c', weight='bold'),
                xanchor='left'
            )
        
        st.plotly_chart(fig, width='stretch')
    else:
        st.info("No hay casos registrados para los filtros seleccionados")

st.markdown("---")

# ========================================
# TABLA DETALLADA Y ANÁLISIS POR AÑO
# ========================================
col5, col6 = st.columns([3, 2])

with col5:
    # Determinar título según filtros
    if ano_seleccionado != 'TODOS' and semana_seleccionada != 'TODAS':
        titulo_detalle = f"Detalle Epidemiológico - SE {semana_seleccionada}, {ano_seleccionado}"
    elif ano_seleccionado != 'TODOS':
        titulo_detalle = f"Detalle Epidemiológico - {ano_seleccionado}"
    elif region_seleccionada != 'TODOS':
        titulo_detalle = f"Detalle Epidemiológico - {region_seleccionada}"
    else:
        titulo_detalle = "Detalle Epidemiológico por Zona"
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
                padding: 15px 20px; 
                border-radius: 10px; 
                margin-bottom: 15px;">
        <h4 style="color: white; margin: 0; font-weight: 600;">
            <i class="fas fa-clipboard-list"></i> {titulo_detalle}
        </h4>
        <p style="color: #a8d8ea; margin: 5px 0 0 0; font-size: 0.85rem;">
            <i class="fas fa-filter"></i> Filtros activos: 
            {f'Año: {ano_seleccionado}' if ano_seleccionado != 'TODOS' else 'Todos los años'} | 
            {f'Semana: {semana_seleccionada}' if semana_seleccionada != 'TODAS' else 'Todas las semanas'} | 
            {f'Región: {region_seleccionada}' if region_seleccionada != 'TODOS' else 'Todas las regiones'}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Verificar si hay datos
    if len(df_filtrado) > 0:
        # Crear tabla detallada
        detalle_zonas = df_filtrado.groupby(['region', 'provincia']).agg({
            'caso_grave': 'sum',
            'duracion_semanas': 'median',
            'region': 'size'
        }).rename(columns={'region': 'casos'}).reset_index()
        
        detalle_zonas.columns = ['Región', 'Provincia', 'Casos Graves', 'Mediana Duración', 'Total Casos']
        detalle_zonas['Mediana Duración'] = detalle_zonas['Mediana Duración'].apply(lambda x: math.ceil(x) if pd.notna(x) else 0)
        
        # Limitar según filtros
        if region_seleccionada != 'TODOS':
            detalle_zonas = detalle_zonas[detalle_zonas['Región'] == region_seleccionada]
            max_mostrar = len(detalle_zonas)
        else:
            max_mostrar = 20
        
        detalle_zonas = detalle_zonas.sort_values('Total Casos', ascending=False).head(max_mostrar)
        
        # Mostrar métricas rápidas
        col_metric1, col_metric2, col_metric3 = st.columns(3)
        with col_metric1:
            st.metric("Provincias", len(detalle_zonas), delta=None)
        with col_metric2:
            total_casos_detalle = detalle_zonas['Total Casos'].sum()
            st.metric("Casos Totales", f"{total_casos_detalle:,}", delta=None)
        with col_metric3:
            # Cambio: Promedio → Mediana
            mediana_casos = detalle_zonas['Total Casos'].median() if len(detalle_zonas) > 0 else 0
            st.metric("Mediana por Provincia", f"{mediana_casos:.0f}", delta=None)
        
        # Mostrar tabla con formato profesional
        st.dataframe(
            detalle_zonas,
            width='stretch',
            hide_index=True,
            column_config={
                'Región': st.column_config.TextColumn("Región", width='medium'),
                'Provincia': st.column_config.TextColumn("Provincia", width='large'),
                'Casos Graves': st.column_config.NumberColumn("Casos Graves", format="%d", width='small'),
                'Mediana Duración': st.column_config.NumberColumn("Duración Mediana", format="%d sem", width='small'),
                'Total Casos': st.column_config.NumberColumn("Total Casos", format="%d", width='medium')
            }
        )
    else:
        st.info("No hay datos para mostrar con los filtros seleccionados")

with col6:
    # Determinar título según filtros
    if ano_seleccionado != 'TODOS':
        titulo_comparativa = f"Evolución Anual - {ano_seleccionado}"
    else:
        titulo_comparativa = "Comparativa Interanual"
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
                padding: 15px 20px; 
                border-radius: 10px; 
                margin-bottom: 15px;">
        <h4 style="color: white; margin: 0; font-weight: 600;">
            <i class="fas fa-chart-bar"></i> {titulo_comparativa}
        </h4>
    </div>
    """, unsafe_allow_html=True)
    
    # Verificar si hay datos
    if len(df_filtrado) > 0:
        if ano_seleccionado != 'TODOS':
            # Caso 1: Año específico - mostrar distribución por semana
            casos_semana = df_filtrado.groupby('semana').size().reset_index(name='casos')
            
            if len(casos_semana) > 0:
                # Calcular métricas
                total_casos_ano = casos_semana['casos'].sum()
                max_semana = casos_semana.loc[casos_semana['casos'].idxmax(), 'semana']
                max_casos_semana = casos_semana['casos'].max()
                
                # Mostrar métricas rápidas
                col_m1, col_m2 = st.columns(2)
                with col_m1:
                    st.metric("Total Casos", f"{total_casos_ano:,}")
                with col_m2:
                    st.metric("Semana Pico", f"SE {max_semana}", f"{max_casos_semana:,} casos")
                
                # Gráfico de barras por semana
                fig = px.bar(
                    casos_semana,
                    x='semana',
                    y='casos',
                    labels={'semana': 'Semana Epidemiológica', 'casos': 'Casos'},
                    text='casos',
                    color_discrete_sequence=['#2E86C1']
                )
                fig.update_traces(
                    marker_color='#2E86C1',
                    textposition='outside',
                    texttemplate='%{text:.0f}'
                )
                fig.update_layout(
                    showlegend=False,
                    height=350,
                    margin=dict(l=10, r=10, t=10, b=10),
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    xaxis=dict(
                        tickmode='linear',
                        tick0=1,
                        dtick=2,
                        title_font=dict(size=12),
                        tickfont=dict(size=10)
                    ),
                    yaxis=dict(
                        title='Número de Casos',
                        title_font=dict(size=12),
                        tickfont=dict(size=10),
                        gridcolor='#f0f0f0'
                    )
                )
                st.plotly_chart(fig, width='stretch')
            else:
                st.info("No hay datos semanales disponibles")
        
        else:
            # Caso 2: Todos los años - mostrar comparativa interanual
            comparativa = df_filtrado.groupby('ano').size().reset_index(name='casos')
            
            if len(comparativa) > 0:
                # Calcular métricas
                total_casos_general = comparativa['casos'].sum()
                max_ano = comparativa.loc[comparativa['casos'].idxmax(), 'ano']
                max_casos_ano = comparativa['casos'].max()
                
                # Mostrar métricas rápidas
                col_m1, col_m2 = st.columns(2)
                with col_m1:
                    st.metric("Total Histórico", f"{total_casos_general:,}")
                with col_m2:
                    st.metric("Año Pico", f"{max_ano}", f"{max_casos_ano:,} casos")
                
                # Calcular rango para la ordenada
                max_casos = comparativa['casos'].max()
                y_max = max_casos * 1.2
                y_tick = max(1, math.ceil(max_casos / 5))
                
                fig = px.bar(
                    comparativa,
                    x='ano',
                    y='casos',
                    labels={'ano': 'Año', 'casos': 'Casos'},
                    text='casos',
                    color_discrete_sequence=['#2E86C1']
                )
                fig.update_traces(
                    marker_color='#2E86C1',
                    textposition='outside',
                    texttemplate='%{text:.0f}'
                )
                fig.update_layout(
                    showlegend=False,
                    height=350,
                    xaxis_title='Año',
                    yaxis_title='Número de Casos',
                    margin=dict(l=10, r=10, t=10, b=10),
                    plot_bgcolor='white',
                    paper_bgcolor='white',
                    xaxis=dict(
                        tickmode='linear',
                        tick0=min_year_data,
                        dtick=1,
                        title_font=dict(size=12),
                        tickfont=dict(size=10)
                    ),
                    yaxis=dict(
                        tickmode='linear',
                        tick0=0,
                        dtick=y_tick,
                        range=[0, y_max],
                        title_font=dict(size=12),
                        tickfont=dict(size=10),
                        gridcolor='#f0f0f0'
                    )
                )
                st.plotly_chart(fig, width='stretch')
            else:
                st.info("No hay datos para la comparativa")
    else:
        st.info("No hay datos para mostrar con los filtros seleccionados")


# ========================================
# TABLA DE CALOR - PROVINCIA POR SEMANA
# ========================================

# Determinar contexto para el título
if ano_seleccionado != 'TODOS' and semana_seleccionada != 'TODAS':
    subtitulo = f"Semana {semana_seleccionada} - {ano_seleccionado}"
elif ano_seleccionado != 'TODOS':
    subtitulo = f"Año {ano_seleccionado}"
elif region_seleccionada != 'TODOS':
    subtitulo = f"Región {region_seleccionada}"
else:
    subtitulo = "Todos los años"

# Crear tabla pivot con manejo diferenciado
if ano_seleccionado != 'TODOS':
    # CASO 1: Año específico - mostrar semanas de ese año
    tabla_calor = df_filtrado.pivot_table(
        index='provincia',
        columns='semana',
        values='caso_grave',
        aggfunc='count',
        fill_value=0
    ).astype(int)
    
    # Ordenar columnas por semana
    tabla_calor = tabla_calor.reindex(sorted(tabla_calor.columns), axis=1)
    
else:
    # CASO 2: Todos los años - mostrar semanas agrupadas por año (formato Año-Semana)
    # Crear columna combinada de año y semana
    df_temp = df_filtrado.copy()
    df_temp['ano_semana'] = df_temp['ano'].astype(str) + '-SE' + df_temp['semana'].astype(str).str.zfill(2)
    
    tabla_calor = df_temp.pivot_table(
        index='provincia',
        columns='ano_semana',
        values='caso_grave',
        aggfunc='count',
        fill_value=0
    ).astype(int)
    
    # Ordenar columnas por año y semana
    def ordenar_columnas(col):
        try:
            ano, semana = col.split('-SE')
            return (int(ano), int(semana))
        except:
            return (9999, 9999)
    
    columnas_ordenadas = sorted(tabla_calor.columns, key=ordenar_columnas)
    tabla_calor = tabla_calor[columnas_ordenadas]

if not tabla_calor.empty and len(tabla_calor) > 0:
    # Determinar límite dinámico basado en filtros
    if region_seleccionada != 'TODOS':
        # Si hay región seleccionada, mostrar todas las provincias de esa región
        top_provincias = tabla_calor.index.tolist()
        titulo_tabla = f"Provincias de {region_seleccionada}"
    else:
        # Si no hay región seleccionada, mostrar top 15
        top_provincias = df_filtrado.groupby('provincia').size().nlargest(15).index
        titulo_tabla = "Top 15 Provincias con más casos"
    
    # Filtrar tabla
    tabla_calor = tabla_calor.loc[tabla_calor.index.isin(top_provincias)]
    
    # Agregar columna de total
    tabla_calor['Total'] = tabla_calor.sum(axis=1)
    
    # Ordenar por total (descendente)
    tabla_calor = tabla_calor.sort_values('Total', ascending=False)
    
    # Definir función de estilo para colorear
    def estilo_casos(val):
        """Función para colorear celdas según cantidad de casos"""
        if val == 0:
            return 'background-color: #e8e8e8; color: #999999;'
        elif val <= 10:
            return 'background-color: #d4edda; color: #155724;'
        elif val <= 50:
            return 'background-color: #fff3cd; color: #856404;'
        elif val <= 100:
            return 'background-color: #ffe5b4; color: #8a5340;'
        else:
            return 'background-color: #f8d7da; color: #721c24;'
    
    # Aplicar formato condicional usando map (para pandas >= 2.1)
    styled_tabla = tabla_calor.style.map(estilo_casos, subset=tabla_calor.columns[:-1])
    styled_tabla = styled_tabla.map(
        lambda x: 'background-color: #0077C8; color: white; font-weight: bold;',
        subset=['Total']
    )
    
    # Mostrar título principal
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%); 
                padding: 20px; 
                border-radius: 12px; 
                margin-bottom: 20px;">
        <h3 style="color: white; margin: 0; font-weight: 600;">
            <i class="fas fa-table"></i> {titulo_tabla}
        </h3>
        <p style="color: #a8d8ea; margin: 5px 0 0 0; font-size: 0.9rem;">
            <i class="fas fa-calendar-alt"></i> {subtitulo} | 
            <i class="fas fa-map-marker-alt"></i> {len(tabla_calor)} provincias | 
            <i class="fas fa-clock"></i> {len(tabla_calor.columns) - 1} {'semanas' if ano_seleccionado != 'TODOS' else 'períodos'}
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Tarjetas de estadísticas mejoradas
    total_casos_tabla = tabla_calor['Total'].sum()
    prom_semana = total_casos_tabla / (len(tabla_calor.columns) - 1) if (len(tabla_calor.columns) - 1) > 0 else 0
    provincia_max = tabla_calor.index[0] if len(tabla_calor) > 0 else "N/A"
    casos_max = tabla_calor['Total'].max() if len(tabla_calor) > 0 else 0
    
    col_stats1, col_stats2, col_stats3 = st.columns(3)
    
    with col_stats1:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    padding: 18px;
                    border-radius: 12px;
                    text-align: center;
                    color: white;
                    box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
                    transition: transform 0.3s ease;">
            <div style="font-size: 0.85rem; opacity: 0.9; margin-bottom: 5px;">
                <i class="fas fa-users"></i> TOTAL CASOS
            </div>
            <div style="font-size: 2rem; font-weight: 700;">
                {total_casos_tabla:,}
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col_stats2:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                    padding: 18px;
                    border-radius: 12px;
                    text-align: center;
                    color: white;
                    box-shadow: 0 4px 15px rgba(245, 87, 108, 0.4);
                    transition: transform 0.3s ease;">
            <div style="font-size: 0.85rem; opacity: 0.9; margin-bottom: 5px;">
                <i class="fas fa-chart-line"></i> {'PROMEDIO/SEMANA' if ano_seleccionado != 'TODOS' else 'PROMEDIO/PERÍODO'}
            </div>
            <div style="font-size: 2rem; font-weight: 700;">
                {prom_semana:.0f}
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col_stats3:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
                    padding: 18px;
                    border-radius: 12px;
                    text-align: center;
                    color: white;
                    box-shadow: 0 4px 15px rgba(79, 172, 254, 0.4);
                    transition: transform 0.3s ease;">
            <div style="font-size: 0.85rem; opacity: 0.9; margin-bottom: 5px;">
                <i class="fas fa-trophy"></i> PROVINCIA MÁS AFECTADA
            </div>
            <div style="font-size: 1.6rem; font-weight: 700;">
                {provincia_max}
            </div>
            <div style="font-size: 1.1rem; opacity: 0.9;">
                <i class="fas fa-user-md"></i> {casos_max:,} casos
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    # Mostrar tabla con ajuste de altura según cantidad de columnas
    num_columnas = len(tabla_calor.columns)
    if num_columnas > 30:
        height_tabla = 600
    elif num_columnas > 20:
        height_tabla = 500
    else:
        height_tabla = 450
    
    st.dataframe(
        styled_tabla,
        width='stretch',
        height=height_tabla
    )
    
    # Línea separadora elegante
    st.markdown("""
    <hr style="border: none; 
               height: 2px; 
               background: linear-gradient(to right, transparent, #667eea, #764ba2, transparent); 
               margin: 20px 0;">
    """, unsafe_allow_html=True)
    
else:
    st.info("No hay datos suficientes para generar la tabla de calor. Verifica los filtros seleccionados.")

# ========================================
# SIDEBAR CON INFORMACIÓN
# ========================================
with st.sidebar:
    col1, col2 = st.columns(2)
    with col1:
        logo_essalud = Path(__file__).parent / "assets" / "essalud_logo.png"
        if logo_essalud.exists():
            st.image(str(logo_essalud), width=120)
    with col2:
        logo_oiis = Path(__file__).parent / "assets" / "oiis_logo.png"
        if logo_oiis.exists():
            st.image(str(logo_oiis), width=120)
    
    st.markdown("---")
    
    st.markdown("### Información del Sistema")
    st.markdown(f"""
    <div class="info-sistema">
        <p><strong>Total Registros:</strong> {format_number(len(df))}</p>
        <p><strong>Período de Datos:</strong> {min_year_data} - {max_year_data}</p>
        <p><strong>Regiones:</strong> {format_number(df['region'].nunique())}</p>
        <p><strong>Provincias:</strong> {format_number(df['provincia'].nunique())}</p>
    </div>
    """, unsafe_allow_html=True)

# ========================================
# FOOTER
# ========================================
st.markdown("---")
st.markdown(f"""
<div class="footer">
    <div class="footer-content">
        <p><i class="fas fa-shield-virus"></i> Sistema de Vigilancia Epidemiológica - Dengue | EsSalud · OIIS</p>
        <p>Datos históricos: {min_year_data} - {max_year_data} | © {current_year} - Oficina de Inteligencia e Información Sanitaria (OIIS)</p>
    </div>
</div>
""", unsafe_allow_html=True)



# ========================================
# BOTÓN FLOTANTE CON ST.PAGE_LINK
# ========================================

# CSS para posicionar el botón
st.markdown("""
<style>
.floating-page-link {
    position: fixed;
    bottom: 30px;
    left: 30px;
    z-index: 999;
}

.floating-page-link a {
    display: inline-block;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white !important;
    border: none !important;
    padding: 14px 28px !important;
    border-radius: 50px !important;
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
    text-decoration: none !important;
    box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    animation: pulse-ring 2.5s infinite;
}

.floating-page-link a:hover {
    transform: translateY(-3px) scale(1.02);
    box-shadow: 0 8px 35px rgba(102, 126, 234, 0.6);
    background: linear-gradient(135deg, #764ba2 0%, #667eea 100%) !important;
    color: white !important;
    animation: none !important;
}

.floating-page-link a i {
    margin-right: 8px;
}

@keyframes pulse-ring {
    0% { box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4); }
    50% { box-shadow: 0 4px 40px rgba(102, 126, 234, 0.7); }
    100% { box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4); }
}

@media (max-width: 480px) {
    .floating-page-link {
        bottom: 15px;
        left: 15px;
    }
    .floating-page-link a {
        padding: 10px 16px !important;
        font-size: 0.8rem !important;
        border-radius: 40px !important;
    }
    .floating-page-link a .btn-text {
        display: none;
    }
    .floating-page-link a i {
        font-size: 1.2rem;
        margin: 0;
    }
}
</style>
""", unsafe_allow_html=True)

# Botón que navega a home usando page_link
st.markdown("""
<div class="floating-page-link">
    <a href="/home">
        <i class="fas fa-home"></i>
        <span class="btn-text">Inicio</span>
        <span style="background: rgba(255,255,255,0.15); padding: 2px 12px; border-radius: 20px; font-size: 0.65rem; border: 1px solid rgba(255,255,255,0.1); margin-left: 5px;">⏎</span>
    </a>
</div>
""", unsafe_allow_html=True)