"""
Página de Inicio - Sistema de Vigilancia Epidemiológica Dengue
EsSalud - OIIS
"""
import streamlit as st
import pandas as pd
from pathlib import Path
import sys
import math
import base64

# Configurar página
st.set_page_config(
    page_title="OIIS - Vigilancia Dengue | Inicio",
    page_icon="🦟",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Agregar ruta para importar módulos
sys.path.append(str(Path(__file__).parent.parent))

# Importar módulos
from modules.data_loader import load_data
from modules.utils import format_number

# Cargar CSS
def load_css():
    css_path = Path(__file__).parent.parent / "assets" / "style.css"
    if css_path.exists():
        with open(css_path, 'r', encoding='utf-8') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

load_css()

# Función para cargar imágenes como base64
def load_image_as_base64(image_path):
    """Carga una imagen y la convierte a base64"""
    try:
        if Path(image_path).exists():
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode()
                return encoded_string
        else:
            st.warning(f"Imagen no encontrada: {image_path}")
            return None
    except Exception as e:
        st.error(f"Error al cargar imagen: {e}")
        return None

# Cargar datos para estadísticas
@st.cache_data
def load_stats():
    df = load_data()
    return {
        'total_casos': len(df),
        'regiones': df['departamento'].nunique() if 'departamento' in df.columns else 0,
        'provincias': df['provincia'].nunique() if 'provincia' in df.columns else 0,
        'anos': sorted(df['ano'].unique()),
        'casos_graves': df['caso_grave'].sum() if 'caso_grave' in df.columns else 0,
        'mediana_duracion': math.ceil(df['duracion_semanas'].median()) if 'duracion_semanas' in df.columns else 0,
    }

stats = load_stats()

# ========================================
# HEADER PRINCIPAL CON LOGO CENTRADO
# ========================================

st.markdown("""
<style>
/* ========================================
   HEADER CON LOGO CENTRADO
   ======================================== */
.header-container {
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 15px 0 10px 0;
    margin-bottom: 10px;
    border-bottom: 2px solid rgba(79, 172, 254, 0.1);
}

.header-logo {
    display: flex;
    align-items: center;
    gap: 20px;
}

.header-logo img {
    height: 70px;
    width: auto;
    object-fit: contain;
}

.header-logo .divider {
    width: 2px;
    height: 50px;
    background: linear-gradient(to bottom, transparent, #4facfe, transparent);
}

.header-logo .title-group {
    text-align: center;
}

.header-logo .title-group h1 {
    font-size: 1.3rem;
    font-weight: 700;
    color: #1a1a2e;
    margin: 0;
    letter-spacing: 1px;
}

.header-logo .title-group h1 i {
    color: #4facfe;
    margin-right: 8px;
}

.header-logo .title-group .subtitle {
    font-size: 0.8rem;
    color: #6c757d;
    font-weight: 400;
    letter-spacing: 3px;
    margin-top: 2px;
}

/* ========================================
   HERO SECTION
   ======================================== */
.hero-section {
    background: linear-gradient(135deg, #0a1628 0%, #1a1a3e 50%, #0f3460 100%);
    padding: 40px 50px;
    border-radius: 16px;
    text-align: center;
    margin-bottom: 30px;
    border: 1px solid rgba(79, 172, 254, 0.15);
    position: relative;
    overflow: hidden;
}
.hero-section::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -20%;
    width: 400px;
    height: 400px;
    background: radial-gradient(circle, rgba(79, 172, 254, 0.08) 0%, transparent 70%);
    border-radius: 50%;
}
.hero-section::after {
    content: '';
    position: absolute;
    bottom: -40%;
    left: -10%;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(102, 126, 234, 0.06) 0%, transparent 70%);
    border-radius: 50%;
}
.hero-title {
    font-size: 3rem;
    font-weight: 700;
    color: white;
    margin-bottom: 10px;
    position: relative;
    z-index: 1;
}
.hero-title i {
    color: #4facfe;
    margin-right: 15px;
}
.hero-subtitle {
    font-size: 1.3rem;
    color: #a8d8ea;
    font-weight: 300;
    letter-spacing: 4px;
    position: relative;
    z-index: 1;
}
.hero-subtitle span {
    color: white;
    font-weight: 600;
}
.hero-description {
    font-size: 1.05rem;
    color: #c8d6e5;
    max-width: 700px;
    margin: 15px auto 0;
    line-height: 1.6;
    position: relative;
    z-index: 1;
}
.hero-badge {
    display: inline-block;
    background: rgba(79, 172, 254, 0.15);
    border: 1px solid rgba(79, 172, 254, 0.3);
    padding: 6px 20px;
    border-radius: 20px;
    color: #4facfe;
    font-size: 0.85rem;
    font-weight: 600;
    margin-bottom: 15px;
    position: relative;
    z-index: 1;
}

/* ========================================
   TARJETAS DE ESTADÍSTICAS COLORIDAS
   ======================================== */
.stats-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 15px;
    margin-bottom: 30px;
}

.stat-card {
    padding: 20px 15px;
    border-radius: 12px;
    text-align: center;
    box-shadow: 0 4px 15px rgba(0,0,0,0.08);
    border: none;
    transition: transform 0.3s ease, box-shadow 0.3s ease;
    position: relative;
    overflow: hidden;
    color: white;
}

.stat-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 25px rgba(0,0,0,0.15);
}

.stat-card::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle, rgba(255,255,255,0.1) 0%, transparent 70%);
    animation: rotate 10s linear infinite;
}

@keyframes rotate {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
}

/* Colores específicos para cada tarjeta */
.stat-card.card-1 {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.stat-card.card-2 {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-card.card-3 {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-card.card-4 {
    background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
}

.stat-card.card-5 {
    background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

.stat-icon {
    font-size: 2.5rem;
    margin-bottom: 10px;
    color: rgba(255, 255, 255, 0.9);
    position: relative;
    z-index: 1;
}

.stat-value {
    font-size: 1.8rem;
    font-weight: 700;
    color: white;
    position: relative;
    z-index: 1;
    text-shadow: 1px 1px 2px rgba(0,0,0,0.2);
}

.stat-label {
    font-size: 0.85rem;
    color: rgba(255, 255, 255, 0.9);
    font-weight: 500;
    position: relative;
    z-index: 1;
    text-transform: uppercase;
    letter-spacing: 1px;
}

/* ========================================
   SECCIÓN DE CARACTERÍSTICAS
   ======================================== */
.features-section {
    background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
    padding: 30px 35px;
    border-radius: 14px;
    margin-bottom: 30px;
}
.features-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
}
.feature-item {
    text-align: center;
    padding: 20px;
    background: white;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    transition: transform 0.3s ease;
}
.feature-item:hover {
    transform: translateY(-5px);
    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
}
.feature-icon {
    font-size: 2.5rem;
    color: #4facfe;
    margin-bottom: 10px;
}
.feature-title {
    font-weight: 600;
    color: #1a1a2e;
    font-size: 1rem;
}
.feature-desc {
    font-size: 0.85rem;
    color: #6c757d;
    margin-top: 5px;
}

/* ========================================
   BOTÓN PRINCIPAL
   ======================================== */
.stButton > button {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    color: white;
    padding: 16px 50px;
    border-radius: 50px;
    font-size: 1.2rem;
    font-weight: 600;
    border: none;
    cursor: pointer;
    box-shadow: 0 4px 20px rgba(79, 172, 254, 0.35);
    transition: transform 0.3s ease, box-shadow 0.3s ease;
}
.stButton > button:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 30px rgba(79, 172, 254, 0.45);
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    color: white;
}

/* ========================================
   INFORMACIÓN ADICIONAL
   ======================================== */
.info-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 20px;
}
.info-box {
    background: white;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #e9ecef;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.info-box h4 {
    color: #1a1a2e;
    font-weight: 600;
    margin-bottom: 10px;
}
.info-box h4 i {
    color: #4facfe;
    margin-right: 8px;
}
.info-box ul {
    list-style: none;
    padding: 0;
    margin: 0;
}
.info-box ul li {
    padding: 5px 0;
    color: #495057;
    font-size: 0.95rem;
    border-bottom: 1px solid #f1f3f5;
}
.info-box ul li:last-child {
    border-bottom: none;
}
.info-box ul li i {
    color: #4facfe;
    margin-right: 8px;
    width: 20px;
}

/* ========================================
   FOOTER CON LOGO OIIS
   ======================================== */
.footer-container {
    margin-top: 30px;
    padding: 25px 20px;
    text-align: center;
    border-top: 1px solid #e9ecef;
    background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%);
    border-radius: 12px;
}

.footer-content {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 30px;
    flex-wrap: wrap;
}

.footer-logo img {
    height: 45px;
    width: auto;
    object-fit: contain;
}

.footer-text {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
}

.footer-text p {
    margin: 0;
    color: #6c757d;
    font-size: 0.85rem;
}

.footer-text .highlight {
    color: #1a1a2e;
    font-weight: 600;
}

.footer-text .separator {
    color: #ced4da;
    margin: 0 8px;
}

.footer-text .small {
    color: #adb5bd;
    font-size: 0.75rem;
}

/* ========================================
   RESPONSIVE
   ======================================== */
@media (max-width: 768px) {
    .stats-grid { grid-template-columns: repeat(2, 1fr); }
    .features-grid { grid-template-columns: repeat(2, 1fr); }
    .info-grid { grid-template-columns: 1fr; }
    .hero-title { font-size: 1.8rem; }
    .header-logo img { height: 50px; }
    .header-logo .title-group h1 { font-size: 1rem; }
    .footer-content { gap: 15px; }
    .footer-logo img { height: 35px; }
}

@media (max-width: 480px) {
    .header-logo { flex-direction: column; gap: 8px; }
    .header-logo .divider { display: none; }
    .stats-grid { grid-template-columns: 1fr 1fr; }
    .features-grid { grid-template-columns: 1fr; }
}
</style>
""", unsafe_allow_html=True)

# ========================================
# HEADER CON LOGO CENTRADO
# ========================================

# Obtener rutas de logos
logo_essalud_path = Path(__file__).parent.parent / "assets" / "essalud_logo.png"
logo_oiis_path = Path(__file__).parent.parent / "assets" / "oiis_logo.png"

# Cargar logos como base64
logo_essalud_b64 = load_image_as_base64(logo_essalud_path)
logo_oiis_b64 = load_image_as_base64(logo_oiis_path)

# Crear header con logos centrados
if logo_essalud_b64 and logo_oiis_b64:
    st.markdown(f"""
    <div class="header-container">
        <div class="header-logo">
            <img src="data:image/png;base64,{logo_essalud_b64}" alt="EsSalud Logo" />
            <div class="divider"></div>
            <div class="title-group">
                <h1><i class="fas fa-shield-virus"></i> Vigilancia Dengue</h1>
                <div class="subtitle">SISTEMA DE VIGILANCIA EPIDEMIOLÓGICA</div>
            </div>
            <div class="divider"></div>
            <img src="data:image/png;base64,{logo_oiis_b64}" alt="OIIS Logo" />
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    # Fallback si no se encuentran las imágenes
    st.markdown("""
    <div class="header-container">
        <div class="header-logo">
            <div class="title-group">
                <h1><i class="fas fa-shield-virus"></i> Vigilancia Dengue</h1>
                <div class="subtitle">SISTEMA DE VIGILANCIA EPIDEMIOLÓGICA</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ========================================
# HERO SECTION - Título Principal
# ========================================

st.markdown("""
<div class="hero-section">
    <div class="hero-badge">
        <i class="fas fa-shield-virus"></i> Sistema de Vigilancia Epidemiológica
    </div>
    <div class="hero-title">
        <i class="fas fa-mosquito"></i>Dengue
    </div>
    <div class="hero-subtitle">
        <span>EsSalud</span> · <span>OIIS</span>
    </div>
    <div class="hero-description">
        Monitoreo integral de casos de dengue a nivel nacional.<br>
        Datos históricos, análisis geoespacial y tendencias epidemiológicas en tiempo real.
    </div>
</div>
""", unsafe_allow_html=True)

# ========================================
# ESTADÍSTICAS RÁPIDAS CON ICONOS FONT AWESOME
# ========================================

# Preparar datos para estadísticas
total_casos = stats['total_casos']
regiones = stats['regiones']
provincias = stats['provincias']
anos = stats['anos']
casos_graves = stats['casos_graves']
year_min = min(anos) if anos else "N/A"
year_max = max(anos) if anos else "N/A"
rango_anos = f"{year_min} - {year_max}"

st.markdown(f"""
<div class="stats-grid">
    <div class="stat-card card-1">
        <div class="stat-icon">
            <i class="fas fa-chart-bar"></i>
        </div>
        <div class="stat-value">{format_number(total_casos)}</div>
        <div class="stat-label">Casos Registrados</div>
    </div>
    <div class="stat-card card-2">
        <div class="stat-icon">
            <i class="fas fa-map-marked-alt"></i>
        </div>
        <div class="stat-value">{format_number(regiones)}</div>
        <div class="stat-label">Regiones</div>
    </div>
    <div class="stat-card card-3">
        <div class="stat-icon">
            <i class="fas fa-building"></i>
        </div>
        <div class="stat-value">{format_number(provincias)}</div>
        <div class="stat-label">Provincias</div>
    </div>
    <div class="stat-card card-4">
        <div class="stat-icon">
            <i class="fas fa-exclamation-triangle"></i>
        </div>
        <div class="stat-value">{format_number(casos_graves)}</div>
        <div class="stat-label">Casos Graves</div>
    </div>
    <div class="stat-card card-5">
        <div class="stat-icon">
            <i class="fas fa-calendar-alt"></i>
        </div>
        <div class="stat-value">{rango_anos}</div>
        <div class="stat-label">Período de Datos</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ========================================
# BOTÓN PARA IR AL DASHBOARD
# ========================================

col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
with col_btn2:
    if st.button("Acceder al Dashboard", use_container_width=True, key="btn_dashboard_home"):
        st.switch_page("app.py")
    
    st.markdown("""
    <p style="text-align: center; color: #6c757d; font-size: 0.85rem; margin-top: 8px;">
        <i class="fas fa-info-circle"></i> Análisis detallado, mapas interactivos y gráficos evolutivos
    </p>
    """, unsafe_allow_html=True)

# ========================================
# CARACTERÍSTICAS DEL SISTEMA CON ICONOS FONT AWESOME
# ========================================

st.markdown("""
<div class="features-section">
    <h3 style="text-align: center; color: #1a1a2e; margin-bottom: 20px; font-weight: 600;">
        <i class="fas fa-star" style="color: #4facfe;"></i> Características del Sistema
    </h3>
    <div class="features-grid">
        <div class="feature-item">
            <div class="feature-icon"><i class="fas fa-chart-line"></i></div>
            <div class="feature-title">Análisis Temporal</div>
            <div class="feature-desc">Evolución de casos por semana y año</div>
        </div>
        <div class="feature-item">
            <div class="feature-icon"><i class="fas fa-map-marked-alt"></i></div>
            <div class="feature-title">Mapas Interactivos</div>
            <div class="feature-desc">Visualización geoespacial por región</div>
        </div>
        <div class="feature-item">
            <div class="feature-icon"><i class="fas fa-chart-pie"></i></div>
            <div class="feature-title">KPIs Dinámicos</div>
            <div class="feature-desc">Métricas clave en tiempo real</div>
        </div>
        <div class="feature-item">
            <div class="feature-icon"><i class="fas fa-sliders-h"></i></div>
            <div class="feature-title">Filtros Avanzados</div>
            <div class="feature-desc">Segmentación por año, región y semana</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# ========================================
# INFORMACIÓN ADICIONAL CON ICONOS FONT AWESOME
# ========================================

st.markdown("""
<div class="info-grid">
    <div class="info-box">
        <h4><i class="fas fa-bullseye"></i> Objetivo</h4>
        <ul>
            <li><i class="fas fa-check-circle"></i> Monitorear tendencias de dengue</li>
            <li><i class="fas fa-check-circle"></i> Identificar zonas de riesgo</li>
            <li><i class="fas fa-check-circle"></i> Apoyar toma de decisiones</li>
        </ul>
    </div>
    <div class="info-box">
        <h4><i class="fas fa-database"></i> Fuentes de Datos</h4>
        <ul>
            <li><i class="fas fa-hospital"></i> Registros Epidemiológicos</li>
            <li><i class="fas fa-map"></i> Datos Geoespaciales</li>
            <li><i class="fas fa-calendar"></i> Series Históricas</li>
        </ul>
    </div>
    <div class="info-box">
        <h4><i class="fas fa-users"></i> Instituciones</h4>
        <ul>
            <li><i class="fas fa-building"></i> EsSalud</li>
            <li><i class="fas fa-brain"></i> OIIS</li>
            <li><i class="fas fa-hand-holding-heart"></i> Vigilancia Epidemiológica</li>
        </ul>
    </div>
</div>
""", unsafe_allow_html=True)

# ========================================
# FOOTER CON LOGO OIIS CENTRADO
# ========================================

# Crear footer con logo OIIS centrado
if logo_oiis_b64:
    st.markdown(f"""
    <div class="footer-container">
        <div class="footer-content">
            <div class="footer-logo">
                <img src="data:image/png;base64,{logo_oiis_b64}" alt="OIIS Logo" />
            </div>
            <div class="footer-text">
                <p>
                    <span class="highlight">Sistema de Vigilancia Epidemiológica - Dengue</span>
                    <span class="separator">|</span>
                    EsSalud · OIIS
                    <span class="separator">|</span>
                    <i class="far fa-copyright"></i> 2025
                </p>
                <p class="small">
                    <i class="fas fa-sync-alt"></i> Datos actualizados al {pd.Timestamp.now().strftime('%d/%m/%Y %H:%M')}
                </p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    # Fallback sin logo
    st.markdown(f"""
    <div class="footer-container">
        <div class="footer-content">
            <div class="footer-text">
                <p>
                    <span class="highlight">Sistema de Vigilancia Epidemiológica - Dengue</span>
                    <span class="separator">|</span>
                    EsSalud · OIIS
                    <span class="separator">|</span>
                    <i class="far fa-copyright"></i> 2025
                </p>
                <p class="small">
                    <i class="fas fa-sync-alt"></i> Datos actualizados al {pd.Timestamp.now().strftime('%d/%m/%Y %H:%M')}
                </p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ✅ FIN DEL ARCHIVO