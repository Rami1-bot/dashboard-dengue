"""
Módulo de filtros para el Dashboard de Vigilancia Epidemiológica
"""
import streamlit as st
import pandas as pd

def apply_filters(df, ano_seleccionado=None, semana_seleccionada=None, 
                  departamento_seleccionado='TODOS', provincia_seleccionada='TODAS',
                  solo_graves=False):
    """
    Aplica filtros al DataFrame
    
    Args:
        df: DataFrame original
        ano_seleccionado: Año a filtrar
        semana_seleccionada: Semana epidemiológica a filtrar
        departamento_seleccionado: Departamento a filtrar
        provincia_seleccionada: Provincia a filtrar
        solo_graves: Filtrar solo casos graves
    
    Returns:
        DataFrame filtrado
    """
    df_filtrado = df.copy()
    
    if ano_seleccionado:
        df_filtrado = df_filtrado[df_filtrado['ano'] == ano_seleccionado]
    
    if semana_seleccionada:
        df_filtrado = df_filtrado[df_filtrado['semana'] == semana_seleccionada]
    
    if departamento_seleccionado != 'TODOS':
        df_filtrado = df_filtrado[df_filtrado['departamento'] == departamento_seleccionado]
    
    if provincia_seleccionada != 'TODAS':
        df_filtrado = df_filtrado[df_filtrado['provincia'] == provincia_seleccionada]
    
    if solo_graves:
        df_filtrado = df_filtrado[df_filtrado['caso_grave'] == 1]
    
    return df_filtrado

def create_year_filter(df, key='year_filter'):
    """
    Crea un selector de año
    
    Args:
        df: DataFrame con datos
        key: Clave única para el widget
    
    Returns:
        Año seleccionado
    """
    anos_disponibles = sorted(df['ano'].unique())
    if not anos_disponibles:
        st.warning("No hay años disponibles en los datos")
        return None
    
    ano_seleccionado = st.selectbox(
        "Año de Análisis",
        options=anos_disponibles,
        index=len(anos_disponibles)-1,
        key=key
    )
    
    return ano_seleccionado

def create_week_filter(df, ano_seleccionado, key='week_filter'):
    """
    Crea un selector de semana epidemiológica
    
    Args:
        df: DataFrame con datos
        ano_seleccionado: Año seleccionado
        key: Clave única para el widget
    
    Returns:
        Semana seleccionada
    """
    if ano_seleccionado:
        semanas_disponibles = sorted(df[df['ano'] == ano_seleccionado]['semana'].unique())
    else:
        semanas_disponibles = sorted(df['semana'].unique())
    
    if not semanas_disponibles:
        st.warning("No hay semanas disponibles para el año seleccionado")
        return None
    
    semana_seleccionada = st.selectbox(
        "Semana Epidemiológica",
        options=semanas_disponibles,
        index=len(semanas_disponibles)-1,
        key=key
    )
    
    return semana_seleccionada

def create_department_filter(df, key='dept_filter'):
    """
    Crea un selector de departamento
    
    Args:
        df: DataFrame con datos
        key: Clave única para el widget
    
    Returns:
        Departamento seleccionado
    """
    departamentos = ['TODOS'] + sorted(df['departamento'].unique())
    
    departamento_seleccionado = st.selectbox(
        "Departamento",
        options=departamentos,
        key=key
    )
    
    return departamento_seleccionado

def create_province_filter(df, departamento_seleccionado, key='prov_filter'):
    """
    Crea un selector de provincia dependiente del departamento
    
    Args:
        df: DataFrame con datos
        departamento_seleccionado: Departamento seleccionado
        key: Clave única para el widget
    
    Returns:
        Provincia seleccionada
    """
    if departamento_seleccionado != 'TODOS':
        provincias = ['TODAS'] + sorted(df[df['departamento'] == departamento_seleccionado]['provincia'].unique())
    else:
        provincias = ['TODAS'] + sorted(df['provincia'].unique())
    
    provincia_seleccionada = st.selectbox(
        "Provincia",
        options=provincias,
        key=key
    )
    
    return provincia_seleccionada

def create_district_filter(df, departamento_seleccionado, provincia_seleccionada, key='dist_filter'):
    """
    Crea un selector de distrito dependiente de la provincia
    
    Args:
        df: DataFrame con datos
        departamento_seleccionado: Departamento seleccionado
        provincia_seleccionada: Provincia seleccionada
        key: Clave única para el widget
    
    Returns:
        Distrito seleccionado
    """
    if 'distrito' not in df.columns:
        return 'TODOS'
    
    if departamento_seleccionado != 'TODOS' and provincia_seleccionada != 'TODAS':
        distritos = ['TODOS'] + sorted(df[
            (df['departamento'] == departamento_seleccionado) & 
            (df['provincia'] == provincia_seleccionada)
        ]['distrito'].unique())
    elif departamento_seleccionado != 'TODOS':
        distritos = ['TODOS'] + sorted(df[df['departamento'] == departamento_seleccionado]['distrito'].unique())
    else:
        distritos = ['TODOS'] + sorted(df['distrito'].unique())
    
    distrito_seleccionado = st.selectbox(
        "Distrito",
        options=distritos,
        key=key
    )
    
    return distrito_seleccionado

def create_multiselect_filter(df, column, label, key):
    """
    Crea un filtro de selección múltiple
    
    Args:
        df: DataFrame con datos
        column: Columna para filtrar
        label: Etiqueta del filtro
        key: Clave única para el widget
    
    Returns:
        Lista de valores seleccionados
    """
    options = sorted(df[column].unique())
    
    seleccionados = st.multiselect(
        label,
        options=options,
        default=[],
        key=key
    )
    
    return seleccionados

def create_date_range_filter(df, date_column, label, key):
    """
    Crea un filtro de rango de fechas
    
    Args:
        df: DataFrame con datos
        date_column: Columna de fecha
        label: Etiqueta del filtro
        key: Clave única para el widget
    
    Returns:
        Tupla con fecha inicial y final
    """
    if date_column not in df.columns:
        st.warning(f"Columna {date_column} no encontrada")
        return None, None
    
    fechas = pd.to_datetime(df[date_column])
    fecha_min = fechas.min()
    fecha_max = fechas.max()
    
    fecha_inicio, fecha_fin = st.date_input(
        label,
        value=(fecha_min, fecha_max),
        min_value=fecha_min,
        max_value=fecha_max,
        key=key
    )
    
    return fecha_inicio, fecha_fin

def create_alert_filter(key='alert_filter'):
    """
    Crea un filtro de nivel de alerta
    
    Args:
        key: Clave única para el widget
    
    Returns:
        Nivel de alerta seleccionado
    """
    niveles_alerta = ['TODOS', 'BAJO', 'MEDIO', 'ALTO', 'CRÍTICO']
    
    nivel_seleccionado = st.select_slider(
        "Nivel de Alerta",
        options=niveles_alerta,
        value='TODOS',
        key=key
    )
    
    return nivel_seleccionado

def reset_filters():
    """
    Resetea todos los filtros
    """
    for key in st.session_state.keys():
        if key.startswith('filter_') or key.endswith('_filter'):
            del st.session_state[key]