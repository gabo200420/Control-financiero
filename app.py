import os
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from dotenv import load_dotenv
from database import SessionLocal
from models import Transaccion

load_dotenv()

st.set_page_config(
    page_title="Clever Finance",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Estilos visuales minimalistas (Fintech editorial)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    [data-testid="stDecoration"] {
        display: none;
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    .stApp {
        background-color: #F8F9FA !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        color: #111827 !important;
    }
    .block-container {
        max-width: 1200px;
        padding-top: 2rem !important;
        padding-bottom: 90px !important;
    }

    .clever-top {
        display: flex;
        align-items: baseline;
        gap: 12px;
        border-bottom: 1px solid #E6E8EC;
        padding-bottom: 16px;
        margin-bottom: 24px;
    }
    .clever-logo {
        font-size: 22px;
        font-weight: 700;
        color: #111827;
        letter-spacing: -0.03em;
    }
    .clever-subtitle {
        font-size: 13px;
        font-weight: 500;
        color: #6B7280;
    }

    /* Tarjetas de Métricas Principales */
    .kpi-container {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 16px;
        margin-bottom: 24px;
    }
    .kpi-card {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 20px 22px;
        border: 1px solid #E6E8EC;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
    }
    .kpi-card-subtle {
        background: #FAF9F7;
        border-radius: 10px;
        padding: 18px 20px;
        border: 1px solid #E6E8EC;
        box-shadow: none;
    }
    .kpi-label {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #6B7280;
        margin-bottom: 10px;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .kpi-val {
        font-size: 28px;
        font-weight: 600;
        letter-spacing: -0.02em;
        line-height: 1.15;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
        color: #111827;
    }
    .kpi-val-sub {
        font-size: 24px;
    }
    .kpi-sub {
        font-size: 12px;
        color: #6B7280;
        margin-top: 6px;
    }
    .kpi-val.ingreso { color: #15803D; }
    .kpi-val.gasto { color: #B91C1C; }
    .kpi-val.balance { color: #111827; }
    .num-tabular {
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }

    .status-dot {
        display: inline-block;
        width: 6px;
        height: 6px;
        border-radius: 50%;
        flex-shrink: 0;
    }
    .dot-pos { background-color: #15803D; }
    .dot-neg { background-color: #B91C1C; }
    .dot-muted { background-color: #9CA3AF; }

    /* Tarjetas de Sección */
    .clever-box {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 22px 24px;
        border: 1px solid #E6E8EC;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
        margin-bottom: 20px;
    }
    .section-header {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        flex-wrap: wrap;
        gap: 4px 12px;
        margin-bottom: 16px;
    }
    .section-title {
        font-size: 14px;
        font-weight: 600;
        color: #111827;
        letter-spacing: -0.01em;
    }
    .section-meta {
        font-size: 12px;
        font-weight: 500;
        color: #6B7280;
    }
    .section-eyebrow {
        font-size: 11px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #6B7280;
        margin-bottom: 12px;
    }
    .notice-box {
        background: #F9FAFB;
        border: 1px solid #E6E8EC;
        border-radius: 8px;
        padding: 14px 16px;
        color: #4B5563;
        font-size: 13px;
        line-height: 1.5;
    }

    /* Contenedor nativo de categorías */
    .st-key-categoria_box {
        background: #FFFFFF;
        border: 1px solid #E6E8EC !important;
        border-radius: 12px !important;
        padding: 22px 24px !important;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
    }

    /* Filas de categorías */
    .cat-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 9px 4px;
        border-bottom: 1px solid #F3F4F6;
        font-size: 13px;
        font-weight: 500;
    }
    .cat-row:last-child {
        border-bottom: none;
    }
    .cat-bullet {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        margin-right: 10px;
        flex-shrink: 0;
    }

    /* Insights Cards */
    .insight-card {
        background: #FFFFFF;
        border-radius: 12px;
        padding: 16px 18px;
        border: 1px solid #E6E8EC;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
        margin-bottom: 12px;
    }
    .insight-tag {
        font-size: 11px;
        font-weight: 600;
        color: #6B7280;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 6px;
    }
    .insight-desc {
        font-size: 14px;
        font-weight: 500;
        color: #111827;
        line-height: 1.45;
        font-variant-numeric: tabular-nums;
    }

    /* Filas de Pagos Fijos / Suscripciones */
    .sub-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        padding: 14px 16px;
        background: #FAF9F7;
        border-radius: 8px;
        border: 1px solid #E6E8EC;
    }
    .sub-name {
        font-weight: 600;
        font-size: 14px;
        color: #111827;
    }
    .sub-date {
        font-size: 12px;
        color: #6B7280;
        margin-top: 3px;
    }
    .sub-badge-paid {
        background-color: #ECFDF5;
        color: #15803D;
        border: 1px solid #D1FAE5;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    .sub-badge-pending {
        background-color: #F3F4F6;
        color: #4B5563;
        border: 1px solid #E5E7EB;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }

    /* Controles Streamlit */
    [data-testid="stSelectbox"] label p {
        font-size: 11px !important;
        font-weight: 600 !important;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #6B7280 !important;
    }
    [data-testid="stSelectbox"] > div > div,
    [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        border: 1px solid #E6E8EC !important;
        border-radius: 8px !important;
        font-size: 14px;
        color: #111827 !important;
    }
    [data-testid="stSelectbox"] div[data-baseweb="select"] span,
    [data-testid="stSelectbox"] div[data-baseweb="select"] input {
        color: #111827 !important;
    }
    [data-testid="stExpander"] {
        background-color: #FFFFFF;
        border: 1px solid #E6E8EC !important;
        border-radius: 12px !important;
        box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
        margin-bottom: 16px;
    }
    [data-testid="stExpander"] summary p {
        font-size: 13px !important;
        font-weight: 600 !important;
        color: #111827 !important;
    }
    [data-testid="stDataFrame"] {
        border: 1px solid #E6E8EC;
        border-radius: 12px;
        overflow: hidden;
        background-color: #FFFFFF;
        font-variant-numeric: tabular-nums;
    }
    .stButton > button[kind="primary"] {
        background-color: #FFFFFF !important;
        color: #B91C1C !important;
        border: 1px solid #FECACA !important;
        border-radius: 8px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        box-shadow: none !important;
    }
    .stButton > button[kind="primary"]:hover {
        background-color: #FEF2F2 !important;
        border-color: #FCA5A5 !important;
    }
    @media (max-width: 768px) {
        .block-container {
            padding-top: 1.25rem !important;
            padding-left: 1rem !important;
            padding-right: 1rem !important;
            padding-bottom: 90px !important;
        }
        .kpi-container {
            grid-template-columns: 1fr;
            gap: 12px;
        }
        .kpi-card,
        .kpi-card-subtle,
        .clever-box {
            padding: 16px 18px;
        }
        .kpi-val {
            font-size: 24px;
        }
        .kpi-val-sub {
            font-size: 22px;
        }
    }
</style>
""", unsafe_allow_html=True)

# 1. Función para eliminar transacciones
def eliminar_transaccion(transaccion_id: int):
    db = SessionLocal()
    try:
        registro = db.query(Transaccion).filter(Transaccion.id == transaccion_id).first()
        if registro:
            db.delete(registro)
            db.commit()
            st.success(f"Transacción #{transaccion_id} eliminada con éxito.")
            st.cache_data.clear()
            st.rerun()
        else:
            st.warning("No se encontró el registro seleccionado.")
    except Exception as e:
        st.error(f"Error al eliminar: {e}")
    finally:
        db.close()

# 2. Cargar datos
@st.cache_data(ttl=2)
def cargar_datos():
    db = SessionLocal()
    try:
        query = db.query(Transaccion).order_by(Transaccion.created_at.desc()).all()
        if not query:
            return pd.DataFrame()
        
        datos = [{
            "id": t.id,
            "monto": float(t.amount),
            "moneda": t.currency,
            "categoria": t.category,
            "tipo": t.transaction_type,
            "medio": t.payment_method,
            "descripcion": t.description,
            "fecha": t.created_at
        } for t in query]
        return pd.DataFrame(datos)
    finally:
        db.close()

df = cargar_datos()

# Encabezado
st.markdown("""
<div class="clever-top">
    <div class="clever-logo">Clever</div>
    <div class="clever-subtitle">Control Financiero</div>
</div>
""", unsafe_allow_html=True)

if df.empty:
    st.info("Aún no tienes transacciones registradas. Envía un mensaje o captura de pantalla por Telegram para comenzar.")
    st.stop()

# Manejo de meses
df["fecha"] = pd.to_datetime(df["fecha"])
df["mes_periodo"] = df["fecha"].dt.to_period("M")

MESES_ES = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}

def formatear_periodo_es(periodo: pd.Period) -> str:
    return f"{MESES_ES[periodo.month]} {periodo.year}"

meses_disponibles = sorted(df["mes_periodo"].unique(), reverse=True)
meses_nombres = {p: formatear_periodo_es(p) for p in meses_disponibles}

col_mes, _ = st.columns([3, 5])
with col_mes:
    mes_seleccionado = st.selectbox(
        "Periodo",
        options=meses_disponibles,
        format_func=lambda x: meses_nombres[x],
        index=0
    )

df_mes = df[df["mes_periodo"] == mes_seleccionado]
periodo_anterior = mes_seleccionado - 1
df_mes_ant = df[df["mes_periodo"] == periodo_anterior]

gastos_mes = df_mes[df_mes["tipo"] == "Gasto"]["monto"].sum()
ingresos_mes = df_mes[df_mes["tipo"] == "Ingreso"]["monto"].sum()
balance_neto = ingresos_mes - gastos_mes

gastos_mes_ant = df_mes_ant[df_mes_ant["tipo"] == "Gasto"]["monto"].sum() if not df_mes_ant.empty else 0.0

dif_gastos = 0.0
if gastos_mes_ant > 0:
    dif_gastos = ((gastos_mes - gastos_mes_ant) / gastos_mes_ant) * 100

dias_del_mes = max(df_mes["fecha"].dt.day.max(), 1)
gasto_diario_promedio = gastos_mes / dias_del_mes

# --- 1. TARJETAS DE INGRESOS, GASTOS Y BALANCE ---
color_balance = "#15803D" if balance_neto >= 0 else "#B91C1C"
dot_balance = "dot-pos" if balance_neto >= 0 else "dot-neg"

st.markdown(f"""
<div class="kpi-container">
<div class="kpi-card">
<div class="kpi-label"><span class="status-dot dot-pos"></span>Ingresos</div>
<div class="kpi-val ingreso">S/ {ingresos_mes:,.2f}</div>
<div class="kpi-sub">{meses_nombres[mes_seleccionado]}</div>
</div>
<div class="kpi-card">
<div class="kpi-label"><span class="status-dot dot-neg"></span>Gastos</div>
<div class="kpi-val gasto">S/ {gastos_mes:,.2f}</div>
<div class="kpi-sub">{meses_nombres[mes_seleccionado]}</div>
</div>
<div class="kpi-card">
<div class="kpi-label"><span class="status-dot {dot_balance}"></span>Balance Neto</div>
<div class="kpi-val balance" style="color: {color_balance};">S/ {balance_neto:,.2f}</div>
<div class="kpi-sub">{meses_nombres[mes_seleccionado]}</div>
</div>
</div>
""", unsafe_allow_html=True)

# --- 1.5. BALANCE GENERAL ACUMULADO (DESDE NOVIEMBRE 2026) ---
PERIODO_INICIO = pd.Period("2026-11", freq="M")

if mes_seleccionado < PERIODO_INICIO:
    st.markdown("""
<div class="clever-box">
<div class="section-header">
<div class="section-title">Balance General Acumulado</div>
<div class="section-meta">Desde Noviembre 2026</div>
</div>
<div class="notice-box">
El Balance General Acumulado comienza a calcularse a partir de <strong>Noviembre 2026</strong>. Los movimientos de meses anteriores no se incluyen en el balance general.
</div>
</div>
""", unsafe_allow_html=True)
else:
    df_acum_valido = df[df["mes_periodo"] >= PERIODO_INICIO]

    df_arrastrado = df_acum_valido[df_acum_valido["mes_periodo"] < mes_seleccionado]
    ingresos_arrastrado = df_arrastrado[df_arrastrado["tipo"] == "Ingreso"]["monto"].sum()
    gastos_arrastrado = df_arrastrado[df_arrastrado["tipo"] == "Gasto"]["monto"].sum()
    saldo_arrastrado = float(ingresos_arrastrado - gastos_arrastrado)
    if abs(saldo_arrastrado) < 1e-9:
        saldo_arrastrado = 0.0

    df_mes_acum = df_acum_valido[df_acum_valido["mes_periodo"] == mes_seleccionado]
    ingresos_mes_acum = df_mes_acum[df_mes_acum["tipo"] == "Ingreso"]["monto"].sum()
    gastos_mes_acum = df_mes_acum[df_mes_acum["tipo"] == "Gasto"]["monto"].sum()
    balance_mes_actual = float(ingresos_mes_acum - gastos_mes_acum)
    if abs(balance_mes_actual) < 1e-9:
        balance_mes_actual = 0.0

    balance_general_acumulado = float(saldo_arrastrado + balance_mes_actual)
    if abs(balance_general_acumulado) < 1e-9:
        balance_general_acumulado = 0.0

    color_arrastrado = "#15803D" if saldo_arrastrado >= 0 else "#B91C1C"
    color_mes_actual = "#15803D" if balance_mes_actual >= 0 else "#B91C1C"
    color_acumulado = "#15803D" if balance_general_acumulado >= 0 else "#B91C1C"

    subtitulo_arrastrado = (
        "Inicio del cálculo acumulado (Noviembre 2026)"
        if mes_seleccionado == PERIODO_INICIO
        else f"Saldo acumulado previo a {meses_nombres[mes_seleccionado]}"
    )

    st.markdown(f"""
<div class="clever-box" style="margin-bottom: 12px;">
<div class="section-header">
<div class="section-title">Balance General Acumulado</div>
<div class="section-meta">Desde Noviembre 2026</div>
</div>
<div class="kpi-container" style="margin-bottom: 0;">
<div class="kpi-card-subtle">
<div class="kpi-label">Saldo arrastrado del mes anterior</div>
<div class="kpi-val kpi-val-sub" style="color: {color_arrastrado};">S/ {saldo_arrastrado:,.2f}</div>
<div class="sub-date" style="margin-top: 6px;">{subtitulo_arrastrado}</div>
</div>
<div class="kpi-card-subtle">
<div class="kpi-label">Resultado neto del mes seleccionado</div>
<div class="kpi-val kpi-val-sub" style="color: {color_mes_actual};">S/ {balance_mes_actual:,.2f}</div>
<div class="sub-date" style="margin-top: 6px;">Ingresos menos gastos ({meses_nombres[mes_seleccionado]})</div>
</div>
<div class="kpi-card-subtle">
<div class="kpi-label">Balance general acumulado</div>
<div class="kpi-val kpi-val-sub" style="color: {color_acumulado};">S/ {balance_general_acumulado:,.2f}</div>
<div class="sub-date" style="margin-top: 6px;">Disponible acumulado hasta {meses_nombres[mes_seleccionado]}</div>
</div>
</div>
</div>
""", unsafe_allow_html=True)

    ultimo_mes_acum = df_acum_valido["mes_periodo"].max()
    periodos_evolucion = pd.period_range(start=PERIODO_INICIO, end=ultimo_mes_acum, freq="M")
    filas_evolucion = []
    saldo_corriente = 0.0

    for periodo_ev in periodos_evolucion:
        df_periodo_ev = df_acum_valido[df_acum_valido["mes_periodo"] == periodo_ev]
        ing_ev = float(df_periodo_ev[df_periodo_ev["tipo"] == "Ingreso"]["monto"].sum())
        gas_ev = float(df_periodo_ev[df_periodo_ev["tipo"] == "Gasto"]["monto"].sum())
        bal_ev = float(ing_ev - gas_ev)
        if abs(bal_ev) < 1e-9:
            bal_ev = 0.0
        acum_ev = float(saldo_corriente + bal_ev)
        if abs(acum_ev) < 1e-9:
            acum_ev = 0.0

        filas_evolucion.append({
            "Mes": formatear_periodo_es(periodo_ev),
            "Saldo Inicial": f"S/ {saldo_corriente:,.2f}",
            "Ingresos": f"S/ {ing_ev:,.2f}",
            "Gastos": f"S/ {gas_ev:,.2f}",
            "Balance del Mes": f"S/ {bal_ev:,.2f}",
            "Balance General Acumulado": f"S/ {acum_ev:,.2f}",
        })
        saldo_corriente = acum_ev

    df_evolucion = pd.DataFrame(filas_evolucion)
    with st.expander("Ver evolución acumulada mes a mes"):
        st.dataframe(df_evolucion, use_container_width=True, hide_index=True)

# --- 2. CATEGORÍAS & INSIGHTS ---
col_izq, col_der = st.columns([5, 4], gap="large")

with col_izq:
    with st.container(border=True, key="categoria_box"):
        st.markdown('<div class="section-header"><div class="section-title">Desglose de gastos por categoría</div></div>', unsafe_allow_html=True)

        df_gastos = df_mes[df_mes["tipo"] == "Gasto"]
        if not df_gastos.empty:
            cat_data = df_gastos.groupby("categoria")["monto"].sum().reset_index()
            cat_data["porcentaje"] = (cat_data["monto"] / gastos_mes) * 100 if gastos_mes > 0 else 0
            cat_data = cat_data.sort_values(by="monto", ascending=False).reset_index(drop=True)

            colores_hex = ["#0F5132", "#198754", "#3D9970", "#75B798", "#A3CFBB", "#D1E7DD"]

            c_chart, c_list = st.columns([5, 6])
            with c_chart:
                fig = px.pie(
                    cat_data,
                    values="monto",
                    names="categoria",
                    hole=0.72,
                    color_discrete_sequence=colores_hex
                )
                fig.update_traces(
                    textinfo='none',
                    hoverinfo='label+percent',
                    marker=dict(line=dict(color='#FFFFFF', width=2))
                )
                fig.update_layout(
                    showlegend=False,
                    margin=dict(t=4, b=4, l=4, r=4),
                    height=210,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    hoverlabel=dict(bgcolor="#111827", font_color="#FFFFFF", font_family="Inter")
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            with c_list:
                for i, row in cat_data.iterrows():
                    color_bullet = colores_hex[i % len(colores_hex)]
                    st.markdown(f"""
<div class="cat-row">
<div style="display:flex; align-items:center;">
<span class="cat-bullet" style="background-color: {color_bullet};"></span>
<span style="color: #374151;">{row['categoria']}</span>
</div>
<div style="text-align: right;" class="num-tabular">
<span style="color: #6B7280; font-size: 12px; margin-right: 10px;">{row['porcentaje']:.0f}%</span>
<span style="color: #111827; font-weight: 600;">S/ {row['monto']:,.2f}</span>
</div>
</div>
""", unsafe_allow_html=True)
        else:
            st.markdown('<div class="notice-box">No hay gastos registrados en este periodo.</div>', unsafe_allow_html=True)

with col_der:
    st.markdown('<div class="section-eyebrow">Indicadores del periodo</div>', unsafe_allow_html=True)

    st.markdown(f"""
<div class="insight-card">
<div class="insight-tag">Comparativa mensual</div>
<div class="insight-desc">{'Gastaste un ' + f"{abs(dif_gastos):.1f}% menos que el mes pasado." if dif_gastos <= 0 else 'Gastaste un ' + f"{dif_gastos:.1f}% más que el mes pasado."}</div>
</div>
""", unsafe_allow_html=True)

    if not df_gastos.empty:
        top_cat = df_gastos["categoria"].value_counts().index[0]
        conteo_top = df_gastos["categoria"].value_counts().iloc[0]
        st.markdown(f"""
<div class="insight-card">
<div class="insight-tag">Categoría más frecuente</div>
<div class="insight-desc">Has registrado {conteo_top} movimientos en <strong>{top_cat}</strong>.</div>
</div>
""", unsafe_allow_html=True)

    proyeccion = gasto_diario_promedio * 30
    st.markdown(f"""
<div class="insight-card">
<div class="insight-tag">Proyección de gasto mensual</div>
<div class="insight-desc">Estimación de <strong>S/ {proyeccion:,.2f}</strong> al cierre del mes.</div>
</div>
""", unsafe_allow_html=True)

# --- 3. DETECTOR DE PAGOS FIJOS / SUSCRIPCIONES (Estilo Clever) ---
SERVICIOS_FIJOS = [
    {
        "nombre": "Google One",
        "palabras": ["google one", "googleone", "google storage", "google"],
        "dia_estimado": 20,
        "monto_aprox": 19.00,
    }
]

filas_sub_html = []
for serv in SERVICIOS_FIJOS:
    pago_detectado = None
    for _, fila in df_mes.iterrows():
        desc = str(fila["descripcion"]).lower()
        if any(p in desc for p in serv["palabras"]):
            pago_detectado = fila
            break

    if pago_detectado is not None:
        dia_pago = pd.to_datetime(pago_detectado["fecha"]).strftime("%d/%m")
        filas_sub_html.append(
            f'<div class="sub-row">'
            f'<div><div class="sub-name">{serv["nombre"]}</div>'
            f'<div class="sub-date">Pagado el {dia_pago}</div></div>'
            f'<div style="text-align: right; display: flex; align-items: center; gap: 12px;" class="num-tabular">'
            f'<strong style="color: #111827; font-size: 14px;">S/ {pago_detectado["monto"]:,.2f}</strong>'
            f'<span class="sub-badge-paid"><span class="status-dot dot-pos"></span>Pagado</span>'
            f'</div></div>'
        )
    else:
        filas_sub_html.append(
            f'<div class="sub-row">'
            f'<div><div class="sub-name">{serv["nombre"]}</div>'
            f'<div class="sub-date">Día {serv["dia_estimado"]} de cada mes</div></div>'
            f'<div style="text-align: right; display: flex; align-items: center; gap: 12px;" class="num-tabular">'
            f'<span style="color: #6B7280; font-weight: 500; font-size: 14px;">S/ {serv["monto_aprox"]:,.2f}</span>'
            f'<span class="sub-badge-pending"><span class="status-dot dot-muted"></span>Pendiente</span>'
            f'</div></div>'
        )

st.markdown(f"""
<div class="clever-box">
<div class="section-header" style="margin-bottom: 14px;">
<div class="section-title">Pagos fijos y suscripciones del mes</div>
<div class="section-meta">Detección automática</div>
</div>
{''.join(filas_sub_html)}
</div>
""", unsafe_allow_html=True)

# --- 4. HISTORIAL DE MOVIMIENTOS ---
df_mostrar = df_mes[["id", "fecha", "descripcion", "categoria", "tipo", "medio", "monto", "moneda"]].copy()
# Restar 5 horas para convertir de UTC a hora local de Perú
df_mostrar["fecha"] = (pd.to_datetime(df_mostrar["fecha"]) - pd.Timedelta(hours=5)).dt.strftime("%d/%m/%Y %H:%M")

st.markdown(f"""
<div class="section-header" style="margin-top: 8px; margin-bottom: 12px;">
<div class="section-title" style="font-size: 15px;">Movimientos del mes</div>
<div class="section-meta num-tabular">{len(df_mostrar)} registros</div>
</div>
""", unsafe_allow_html=True)

st.dataframe(
    df_mostrar[["fecha", "descripcion", "monto", "tipo", "categoria", "medio", "id"]],
    use_container_width=True,
    hide_index=True,
    column_config={
        "fecha": st.column_config.TextColumn("Fecha"),
        "descripcion": st.column_config.TextColumn("Descripción"),
        "monto": st.column_config.NumberColumn("Monto", format="S/ %.2f"),
        "tipo": st.column_config.TextColumn("Tipo"),
        "categoria": st.column_config.TextColumn("Categoría"),
        "medio": st.column_config.TextColumn("Medio"),
        "id": st.column_config.NumberColumn("ID", format="%d"),
    },
)

# Sección para Eliminar Transacciones Erróneas
with st.expander("Eliminar un registro"):
    st.caption("Selecciona una transacción de la lista para eliminarla permanentemente de la base de datos.")

    opciones_dict = {
        f"ID #{row['id']} | {row['fecha']} | {row['tipo']}: {row['descripcion']} - S/ {row['monto']:,.2f}": row['id']
        for _, row in df_mostrar.iterrows()
    }

    if opciones_dict:
        seleccion_label = st.selectbox("Movimiento a eliminar", options=list(opciones_dict.keys()))
        col_btn1, col_btn2 = st.columns([2, 5])
        with col_btn1:
            if st.button("Eliminar registro", type="primary", use_container_width=True):
                id_seleccionado = opciones_dict[seleccion_label]
                eliminar_transaccion(id_seleccionado)
    else:
        st.caption("No hay movimientos registrados en este mes.")
