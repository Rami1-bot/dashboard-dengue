"""Carga y procesamiento de datos"""
import pandas as pd
from pathlib import Path
import streamlit as st
import geopandas as gpd

@st.cache_data
def load_data():
    """Carga el dataset de dengue"""
    data_path = Path(__file__).parent.parent / "data" / "raw" / "dengue.parquet"
    
    if not data_path.exists():
        st.error(f"Error: No se encontró el archivo {data_path}")
        st.stop()
    
    df = pd.read_parquet(data_path)
    
    # Asegurar que las columnas necesarias existan
    required_columns = ['departamento', 'provincia', 'ano', 'semana']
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
    
    return df

@st.cache_data
def load_geodata():
    """Carga los archivos geoespaciales"""
    try:
        geo_paths = {
            'departamento': Path(__file__).parent.parent / "data" / "raw" / "DEPARTAMENTO.gpkg",
            'provincia': Path(__file__).parent.parent / "data" / "raw" / "PROVINCIA.gpkg",
            'distrito': Path(__file__).parent.parent / "data" / "raw" / "DISTRITO.gpkg"
        }
        
        geodata = {}
        for key, path in geo_paths.items():
            if path.exists():
                geodata[key] = gpd.read_file(path)
            else:
                geodata[key] = None
        
        return geodata
    except Exception as e:
        st.warning(f"Error cargando datos geoespaciales: {str(e)}")
        return {'departamento': None, 'provincia': None, 'distrito': None}