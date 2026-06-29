import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import google.generativeai as genai
import typing_extensions as typing
import pandas as pd
import json
import plotly.express as px
from datetime import datetime

# ==========================================
# 1. CONFIGURACIÓN DE PÁGINA Y DISEÑO
# ==========================================
st.set_page_config(
    page_title="Control Inteligente de Gastos", 
    page_icon="📊", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS personalizados para una interfaz premium y moderna
def apply_custom_styles():
    st.markdown("""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
            
            /* Tipografía Global */
            html, body, [class*="css"], .stApp {
                font-family: 'Outfit', sans-serif;
            }
            
            /* Tarjeta de métrica premium */
            .metric-card {
                background: linear-gradient(135deg, rgba(255, 255, 255, 0.05) 0%, rgba(255, 255, 255, 0.01) 100%);
                backdrop-filter: blur(10px);
                -webkit-backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 16px;
                padding: 24px;
                box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
                transition: transform 0.3s ease, border-color 0.3s ease;
                text-align: center;
                margin-bottom: 20px;
            }
            .metric-card:hover {
                transform: translateY(-3px);
                border-color: rgba(0, 229, 255, 0.4);
            }
            .metric-title {
                font-size: 14px;
                text-transform: uppercase;
                letter-spacing: 1.5px;
                color: #8892b0;
                margin-bottom: 8px;
                font-weight: 600;
            }
            .metric-amount {
                font-size: 36px;
                font-weight: 800;
                color: #ffffff;
                background: linear-gradient(45deg, #00f2fe 0%, #4facfe 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            
            /* Caja de entrada estilizada */
            .input-section {
                background: rgba(255, 255, 255, 0.02);
                border: 1px dashed rgba(255, 255, 255, 0.15);
                border-radius: 12px;
                padding: 20px;
                margin-top: 15px;
            }
            
            #MainMenu {visibility: hidden;}
            footer {visibility: hidden;}
        </style>
    """, unsafe_allow_html=True)

apply_custom_styles()

st.markdown("""
    <div style='text-align: center; padding: 10px 0 20px 0;'>
        <h1 style='font-size: 38px; margin-bottom: 5px;'>📊 Mi Dashboard Financiero</h1>
        <p style='color: #8892b0; font-size: 15px; font-weight: 300;'>Control Inteligente de Gastos impulsado por Inteligencia Artificial</p>
    </div>
""", unsafe_allow_html=True)

# Categorías estándar recomendadas para el usuario
CATEGORIAS_SUGERIDAS = ["ALIMENTACIÓN", "TRANSPORTE", "SERVICIOS", "HOGAR", "SALUD", "EDUCACIÓN", "ENTRETENIMIENTO", "OTROS"]

# Esquema estructurado de salida de Gemini
class GastoEsquema(typing.TypedDict):
    fecha: str       # Formato estricto DD/MM/YYYY
    categoria: str   # Categoría deducida
    monto: float     # Monto numérico
    quincena: str    # PRIMERA o SEGUNDA

# ==========================================
# 2. CONEXIÓN A GOOGLE SHEETS
# ==========================================
@st.cache_resource
def conectar_sheets():
    """Establece conexión con Google Sheets utilizando los secretos especificados."""
    try:
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        # Procesar la private key: remover comillas externas accidentales y corregir saltos de línea
        private_key_formatted = st.secrets["GOOGLE_PRIVATE_KEY"].strip("'\"").replace("\\n", "\n")
        
        credenciales = Credentials.from_service_account_info({
            "client_email": st.secrets["GOOGLE_SERVICE_ACCOUNT_EMAIL"],
            "private_key": private_key_formatted,
            "token_uri": "https://oauth2.googleapis.com/token",
        }, scopes=scopes)
        
        gc = gspread.authorize(credenciales)
        
        # Extraer el ID del sheet si el usuario pegó la URL completa
        sheet_id = st.secrets["GOOGLE_SHEET_ID"]
        if "docs.google.com/spreadsheets" in sheet_id:
            partes = sheet_id.split("/d/")
            if len(partes) > 1:
                sheet_id = partes[1].split("/")[0]
                
        return gc.open_by_key(sheet_id)
    except Exception as e:
        st.error(f"❌ Error de Conexión a Google Sheets: {e}")
        st.info("Revisa la configuración de tus secretos en `.streamlit/secrets.toml`.")
        return None

sheet_master = conectar_sheets()

# ==========================================
# 3. CONFIGURACIÓN DE GEMINI AI
# ==========================================
try:
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
    modelo_ia = genai.GenerativeModel('gemini-1.5-flash')
    api_ready = True
except Exception as e:
    st.error(f"❌ Error al configurar la API de Gemini: {e}")
    api_ready = False

# ==========================================
# 4. INTERFAZ - INGRESO DE GASTOS CON IA
# ==========================================
st.subheader("🤖 Ingreso Rápido con IA")

# Panel lateral informativo
with st.sidebar:
    st.markdown("### 🛠️ Estado del Sistema")
    if sheet_master:
        st.success("Google Sheets: Conectado ✅")
    else:
        st.error("Google Sheets: Sin Conexión ❌")
        
    if api_ready:
        st.success("Gemini API: Lista ✅")
    else:
        st.error("Gemini API: Error ❌")
        
    st.divider()
    st.markdown("### 💡 Ejemplos de Prompt")
    st.caption("• *'Ayer pagué 60 mil de internet para la primera quincena'*")
    st.caption("• *'Hoy gasté 15000 en almuerzo, ponlo en la segunda quincena'*")
    st.caption("• *'Debo 450000 de arriendo para la primera quincena'*")
    
    st.divider()
    st.markdown("### 📋 Categorías Recomendadas")
    for cat in CATEGORIAS_SUGERIDAS:
        st.caption(f"- {cat.capitalize()}")

st.markdown('<div class="input-section">', unsafe_allow_html=True)
with st.form(key="registro_form", clear_on_submit=True):
    texto_gasto = st.text_input(
        "¿Qué gastaste hoy?", 
        placeholder="Ej. 'Ayer pagué 60 mil de internet para la primera quincena'"
    )
    submit_btn = st.form_submit_button("🚀 Registrar Gasto con IA")
st.markdown('</div>', unsafe_allow_html=True)

if submit_btn:
    if not sheet_master:
        st.error("No se puede registrar. La conexión con Google Sheets falló.")
    elif not api_ready:
        st.error("No se puede registrar. La API de Gemini no está configurada correctamente.")
    elif not texto_gasto.strip():
        st.warning("⚠️ Por favor escribe una descripción del gasto.")
    else:
        with st.spinner("Analizando tu texto con Gemini..."):
            fecha_hoy = datetime.now().strftime("%d/%m/%Y")
            dia_semana = datetime.now().strftime("%A")
            
            # System instructions / Contexto inyectado en el prompt
            prompt_ia = f"""
            Actúa como un asistente financiero experto. Extrae la información del texto provisto por el usuario y devuélvela estrictamente en formato JSON.
            
            Información de referencia temporal:
            - La fecha de hoy es: {fecha_hoy} (Día: {dia_semana}).
            
            Instrucciones para campos:
            1. 'fecha': Convierte expresiones relativas (como "ayer", "hoy", "hace 2 días") a formato de fecha estricto DD/MM/YYYY. Si no se indica fecha, asume hoy.
            2. 'categoria': Clasifica en una categoría representativa, preferiblemente en mayúsculas (ej. SERVICIOS, ALIMENTACIÓN, TRANSPORTE, HOGAR, SALUD, ENTRETENIMIENTO).
            3. 'monto': Extrae el valor numérico entero o flotante. Si dice "60 mil", el monto es 60000.
            4. 'quincena': Debe ser estrictamente 'PRIMERA' o 'SEGUNDA' en base al texto, o calculada a partir de la fecha (días 1 al 15 es PRIMERA quincena, 16 en adelante es SEGUNDA).
            
            Texto del usuario: "{texto_gasto}"
            """
            
            try:
                # Llamada estructurada para asegurar que el output sea siempre JSON conforme al esquema
                respuesta = modelo_ia.generate_content(
                    prompt_ia,
                    generation_config=genai.GenerationConfig(
                        response_mime_type="application/json",
                        response_schema=GastoEsquema,
                        temperature=0.1
                    )
                )
                
                # Cargar el JSON devuelto
                datos_gasto = json.loads(respuesta.text)
                
                # Asegurar capitalización de categorías y quincena para homogeneizar la base de datos
                categoria_limpia = str(datos_gasto['categoria']).strip().upper()
                quincena_limpia = str(datos_gasto['quincena']).strip().upper()
                if quincena_limpia not in ["PRIMERA", "SEGUNDA"]:
                    # Recalcular quincena por seguridad basada en el día de la fecha
                    try:
                        dia = int(datos_gasto['fecha'].split("/")[0])
                        quincena_limpia = "PRIMERA" if dia <= 15 else "SEGUNDA"
                    except:
                        quincena_limpia = "PRIMERA"
                
                # Escribir en la pestaña 'GENERAL'
                hoja = sheet_master.worksheet("GENERAL")
                hoja.append_row([
                    datos_gasto['fecha'], 
                    categoria_limpia, 
                    datos_gasto['monto'], 
                    quincena_limpia
                ])
                
                st.balloons()
                st.success(f"✅ ¡Registrado con éxito en 'GENERAL'! → Categoría: **{categoria_limpia}** | Monto: **${datos_gasto['monto']:,.2f}** | Quincena: **{quincena_limpia}**")
                
                # Invalidar caché de datos para refrescar la visualización
                st.cache_data.clear()
                st.rerun()
                
            except gspread.exceptions.WorksheetNotFound:
                st.error("❌ La pestaña 'GENERAL' no existe en tu hoja de cálculo de Google. Por favor, crea una pestaña llamada 'GENERAL' e intenta de nuevo.")
            except Exception as e:
                st.error(f"❌ Error al procesar o escribir el registro: {e}")

# ==========================================
# 5. INTERFAZ - VISUALIZACIÓN Y GRÁFICOS
# ==========================================
st.divider()
st.subheader("📈 Resumen de Gastos")

@st.cache_data(ttl=60)
def cargar_datos():
    """Carga y limpia los datos de la pestaña GENERAL."""
    if not sheet_master:
        return pd.DataFrame()
    try:
        hoja = sheet_master.worksheet("GENERAL")
        datos = hoja.get_all_records()
        if not datos:
            return pd.DataFrame()
        
        df_temp = pd.DataFrame(datos)
        
        # Limpieza y estandarización de columnas
        rename_dict = {}
        for col in df_temp.columns:
            if col.lower() == 'fecha':
                rename_dict[col] = 'Fecha'
            elif col.lower() in ['categoría', 'categoria']:
                rename_dict[col] = 'Categoría'
            elif col.lower() == 'monto':
                rename_dict[col] = 'Monto'
            elif col.lower() == 'quincena':
                rename_dict[col] = 'Quincena'
                
        df_temp.rename(columns=rename_dict, inplace=True)
        
        # Conversión de Monto a numérico
        if 'Monto' in df_temp.columns:
            df_temp['Monto'] = pd.to_numeric(df_temp['Monto'], errors='coerce').fillna(0.0)
            
        return df_temp
    except Exception as e:
        st.error(f"Error al leer la hoja de cálculo: {e}")
        return pd.DataFrame()

try:
    df = cargar_datos()
    if not df.empty:
        columnas_actuales = df.columns.tolist()
        
        monto_col = 'Monto' if 'Monto' in columnas_actuales else None
        cat_col = 'Categoría' if 'Categoría' in columnas_actuales else ('Categoria' if 'Categoria' in columnas_actuales else None)
        
        total_gastos = df[monto_col].sum() if monto_col else 0.0
        
        # Diseño de KPIs y Gráficos
        col_kpi, col_chart = st.columns([1, 2])
        
        with col_kpi:
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-title">Total Gastos Registrados</div>
                    <div class="metric-amount">${total_gastos:,.2f}</div>
                </div>
            """, unsafe_allow_html=True)
            
            # Filtro simple para la tabla de transacciones
            st.markdown("#### Filtros")
            q_filter = st.selectbox("Filtrar por Quincena:", ["TODAS", "PRIMERA", "SEGUNDA"])
            
            df_table = df.copy()
            if q_filter != "TODAS" and 'Quincena' in df_table.columns:
                df_table = df_table[df_table['Quincena'].astype(str).str.upper() == q_filter]
            
            # Visualización de tabla
            st.markdown("#### 📝 Detalle de Transacciones")
            df_table_disp = df_table.copy()
            if not df_table_disp.empty:
                if monto_col:
                    df_table_disp[monto_col] = df_table_disp[monto_col].map("${:,.2f}".format)
                st.dataframe(df_table_disp, use_container_width=True, hide_index=True)
            else:
                st.info("No hay datos para esta selección.")
                
        with col_chart:
            st.markdown("#### 📊 Distribución de Gastos")
            if cat_col and monto_col:
                # Agrupación para el gráfico
                df_grouped = df.groupby(cat_col)[monto_col].sum().reset_index()
                df_grouped = df_grouped.sort_values(by=monto_col, ascending=False)
                
                # Gráfico interactivo premium con Plotly
                fig = px.bar(
                    df_grouped,
                    x=cat_col,
                    y=monto_col,
                    text_auto='.2s',
                    labels={monto_col: 'Monto ($)', cat_col: 'Categoría'},
                    template="plotly_dark",
                    color=monto_col,
                    color_continuous_scale=px.colors.sequential.Tealgrn
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(family="Outfit, sans-serif"),
                    xaxis=dict(showgrid=False),
                    yaxis=dict(gridcolor="rgba(255,255,255,0.05)")
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.warning("No se pudieron ubicar las columnas 'Categoría' y 'Monto' para graficar.")
    else:
        st.info("No hay datos en la pestaña 'GENERAL'. Agrega transacciones usando el asistente de IA arriba.")
except Exception as e:
    st.error(f"Error inesperado al cargar la UI: {e}")
    st.warning("⚠️ Asegúrate de que la primera fila de tu pestaña 'GENERAL' tenga los nombres de las columnas en el formato correcto (ej: Fecha, Categoría, Monto, Quincena).")