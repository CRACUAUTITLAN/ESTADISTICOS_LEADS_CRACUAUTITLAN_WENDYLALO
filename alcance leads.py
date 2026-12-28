import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datos import cargar_historicos, obtener_leads_unicos, ESTATUS_CERRADOS, MESES_CORTO

st.title("📈 ALCANCE LEADS")

with st.spinner("Cargando bases históricas..."):
    df_hist = cargar_historicos()
    df_unicos = obtener_leads_unicos(df_hist)

if df_unicos.empty:
    st.error("No se encontraron datos válidos en las bases de históricos.")
    st.stop()

# =========================================================================
# 1. FILTROS SUPERIORES (Agencia, Año, Mes)
# =========================================================================
f_col1, f_col2, f_col3 = st.columns(3)

with f_col1:
    agencias_disp = sorted(df_unicos["AGENCIA"].unique().tolist())
    agencias_sel = st.multiselect(
        "🏢 Agencia",
        options=agencias_disp,
        default=agencias_disp,
        key="alc_agencia",
    )

df_f1 = df_unicos[df_unicos["AGENCIA"].isin(agencias_sel)]

with f_col2:
    anios_disp = sorted(df_f1["AÑO"].unique().tolist(), reverse=True)
    anios_sel = st.multiselect(
        "📅 Año",
        options=anios_disp,
        default=anios_disp,
        key="alc_anio",
    )

df_f2 = df_f1[df_f1["AÑO"].isin(anios_sel)]

with f_col3:
    meses_orden = (
        df_f2[["MES_NUM", "MES"]]
        .drop_duplicates()
        .sort_values(by="MES_NUM", ascending=True)
    )
    meses_disp = meses_orden["MES"].tolist()
    meses_sel = st.multiselect(
        "📆 Mes",
        options=meses_disp,
        default=meses_disp,
        key="alc_mes",
    )

df_filtrado = df_f2[df_f2["MES"].isin(meses_sel)].copy()

# =========================================================================
# 2. FLASHCARDS (KPIs PRINCIPALES - LEADS ÚNICOS)
# =========================================================================
total_leads = len(df_filtrado)
prospectos_activos = len(df_filtrado[~df_filtrado["ESTATUS ACTUAL"].isin(ESTATUS_CERRADOS)])
ventas_cerradas = len(df_filtrado[df_filtrado["ESTATUS ACTUAL"] == "FACTURADO"])

st.markdown(
    """
    <style>
    .kpi-card {
        background: linear-gradient(145deg, #161b22, #1f2630);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 18px 22px;
        text-align: left;
    }
    .kpi-title {
        font-size: 0.85rem;
        color: #9ca3af;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 2.2rem;
        font-weight: 700;
        color: #f9fafb;
        margin: 0;
        line-height: 1.1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

k1, k2, k3 = st.columns(3)
with k1:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #3b82f6;">
            <div class="kpi-title">Total Leads Filtrados</div>
            <div class="kpi-value">{total_leads:,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #f59e0b;">
            <div class="kpi-title">Prospectos Activos</div>
            <div class="kpi-value">{prospectos_activos:,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #22c55e;">
            <div class="kpi-title">Ventas Cerradas</div>
            <div class="kpi-value">{ventas_cerradas:,}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("---")

# =========================================================================
# 3. GRÁFICO 1: ALCANCE LEADS (Estilo Bolsa — Independiente de filtros sup.)
# =========================================================================
st.subheader("ALCANCE LEADS")

g_ctrl_izq, g_ctrl_der = st.columns([3, 1.3])

with g_ctrl_der:
    agencia_trend = st.selectbox(
        "Agencia (gráfico tendencia)",
        options=["TODAS"] + sorted(df_unicos["AGENCIA"].unique().tolist()),
        index=0,
        key="trend_agencia",
    )
    periodo_trend = st.segmented_control(
        "Periodo",
        options=["1D", "5D", "1M", "6M", "YTD", "1Y", "Todo"],
        default="Todo",
        key="trend_periodo",
    )
    if not periodo_trend:
        periodo_trend = "Todo"

df_trend_base = df_unicos.copy()
if agencia_trend != "TODAS":
    df_trend_base = df_trend_base[df_trend_base["AGENCIA"] == agencia_trend]

if not df_trend_base.empty:
    fecha_max = df_trend_base["FECHA_SOL_DT"].max().normalize()

    if periodo_trend == "1D":
        # Granularidad por hora del último día con actividad
        df_sub = df_trend_base[df_trend_base["FECHA_SOL_DT"].dt.normalize() == fecha_max].copy()
        horas = pd.to_datetime(df_sub["HORA SOLICITUD"], format="%H:%M", errors="coerce").dt.hour.fillna(0).astype(int)
        df_sub["_BUCKET"] = horas
        conteo = df_sub.groupby("_BUCKET").size().reindex(range(24), fill_value=0).reset_index(name="LEADS")
        conteo["ETIQUETA"] = conteo["_BUCKET"].apply(lambda h: f"{h:02d}:00")
        subtitulo_periodo = f"Detalle por hora — {fecha_max.strftime('%d/%m/%Y')}"

    elif periodo_trend in ("5D", "1M"):
        dias = 5 if periodo_trend == "5D" else 30
        fecha_ini = fecha_max - pd.Timedelta(days=dias - 1)
        df_sub = df_trend_base[df_trend_base["FECHA_SOL_DT"].dt.normalize() >= fecha_ini].copy()
        df_sub["_DIA"] = df_sub["FECHA_SOL_DT"].dt.normalize()
        rango_dias = pd.date_range(start=fecha_ini, end=fecha_max, freq="D")
        conteo = df_sub.groupby("_DIA").size().reindex(rango_dias, fill_value=0).reset_index()
        conteo.columns = ["_DIA", "LEADS"]
        conteo["ETIQUETA"] = conteo["_DIA"].dt.strftime("%d/%m/%Y")
        subtitulo_periodo = f"Últimos {dias} días (al {fecha_max.strftime('%d/%m/%Y')})"

    else:
        # Granularidad mensual (Mes Año) para 6M, YTD, 1Y y Todo
        df_sub = df_trend_base.copy()
        if periodo_trend == "6M":
            corte = (fecha_max - pd.DateOffset(months=5)).replace(day=1)
            df_sub = df_sub[df_sub["FECHA_SOL_DT"] >= corte]
            subtitulo_periodo = "Últimos 6 meses"
        elif periodo_trend == "YTD":
            corte = pd.Timestamp(year=fecha_max.year, month=1, day=1)
            df_sub = df_sub[df_sub["FECHA_SOL_DT"] >= corte]
            subtitulo_periodo = f"Año en curso ({fecha_max.year})"
        elif periodo_trend == "1Y":
            corte = (fecha_max - pd.DateOffset(months=11)).replace(day=1)
            df_sub = df_sub[df_sub["FECHA_SOL_DT"] >= corte]
            subtitulo_periodo = "Últimos 12 meses"
        else:
            subtitulo_periodo = "Todo el periodo disponible"

        conteo = (
            df_sub.groupby(["PERIODO_ORDEN", "PERIODO_LABEL"], as_index=False)
            .size()
            .rename(columns={"size": "LEADS"})
            .sort_values("PERIODO_ORDEN")
            .rename(columns={"PERIODO_LABEL": "ETIQUETA"})
        )

    total_periodo = int(conteo["LEADS"].sum()) if not conteo.empty else 0
    val_inicio = int(conteo["LEADS"].iloc[0]) if len(conteo) > 0 else 0
    val_fin = int(conteo["LEADS"].iloc[-1]) if len(conteo) > 0 else 0
    delta_abs = val_fin - val_inicio

    if val_inicio > 0:
        delta_pct = (delta_abs / val_inicio) * 100
        pct_txt = f"{delta_pct:+.2f}%"
    elif val_fin > 0:
        pct_txt = "+100.00%"
    else:
        pct_txt = "0.00%"

    es_crecimiento = delta_abs >= 0
    color_linea = "#00C805" if es_crecimiento else "#FF3B30"
    color_fill = "rgba(0, 200, 5, 0.16)" if es_crecimiento else "rgba(255, 59, 48, 0.16)"
    signo_delta = "+" if delta_abs > 0 else ""

    with g_ctrl_izq:
        st.markdown(
            f"""
            <div style="margin-bottom: 4px;">
                <span style="font-size: 2.3rem; font-weight: 800; color: #ffffff;">{total_periodo:,}</span>
                <span style="font-size: 1rem; color: #9ca3af; margin-left: 6px;">leads únicos</span>
                <span style="font-size: 1.25rem; font-weight: 700; color: {color_linea}; margin-left: 14px;">
                    {signo_delta}{delta_abs:,} ({pct_txt})
                </span>
            </div>
            <div style="font-size: 0.85rem; color: #9ca3af;">
                {agencia_trend} · {subtitulo_periodo} · Inicio: {val_inicio} → Cierre: {val_fin}
            </div>
            """,
            unsafe_allow_html=True,
        )

        fig_trend = go.Figure()

        # Línea punteada horizontal de referencia (inicio del periodo)
        fig_trend.add_hline(
            y=val_inicio,
            line_dash="dot",
            line_color="rgba(255,255,255,0.35)",
            line_width=1,
        )

        # Curva principal + área sombreada tipo bolsa
        fig_trend.add_trace(
            go.Scatter(
                x=conteo["ETIQUETA"],
                y=conteo["LEADS"],
                mode="lines+markers",
                line=dict(color=color_linea, width=2.5),
                marker=dict(size=6, color=color_linea),
                fill="tozeroy",
                fillcolor=color_fill,
                hovertemplate="<b>%{x}</b><br>Leads únicos: <b>%{y}</b><extra></extra>",
                name="Leads",
            )
        )

        # Etiqueta flotante del último valor en el eje derecho
        if len(conteo) > 0:
            fig_trend.add_annotation(
                xref="paper",
                x=1.01,
                y=val_fin,
                text=f" {val_fin} ",
                showarrow=False,
                font=dict(color="white", size=12, family="Arial"),
                bgcolor=color_linea,
                borderpad=4,
                xanchor="left",
            )

        fig_trend.update_layout(
            height=340,
            margin=dict(l=10, r=55, t=15, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(
                showgrid=False,
                title="",
                tickfont=dict(color="#d1d5db"),
            ),
            yaxis=dict(
                side="right",
                showgrid=True,
                gridcolor="rgba(255,255,255,0.08)",
                title="",
                tickfont=dict(color="#d1d5db"),
                rangemode="tozero",
            ),
            showlegend=False,
            hovermode="x unified",
        )
        st.plotly_chart(fig_trend, use_container_width=True)
else:
    st.info("No hay datos disponibles para el gráfico de tendencia.")

st.markdown("---")

# =========================================================================
# 4. GRÁFICOS FILTRADOS (Plataforma, Anuncios, Unidad de Interés)
# =========================================================================
if df_filtrado.empty:
    st.warning("No hay leads únicos que coincidan con los filtros superiores seleccionados.")
    st.stop()

# Orden cronológico estricto de Mes Año (evita mezclar años o desordenar meses)
periodos_ordenados = (
    df_filtrado[["PERIODO_ORDEN", "PERIODO_LABEL"]]
    .drop_duplicates()
    .sort_values("PERIODO_ORDEN")["PERIODO_LABEL"]
    .tolist()
)

row1_col1, row1_col2 = st.columns([1, 2])

# --- GRÁFICO 2: PLATAFORMA MÁS UTILIZADA ---
with row1_col1:
    st.subheader("Plataforma Más Utilizada")
    conteo_plat = (
        df_filtrado.groupby("PLATAFORMA", as_index=False)
        .size()
        .rename(columns={"size": "LEADS"})
    )
    mapa_colores_plat = {
        "FB": "#1877F2",
        "FACEBOOK": "#1877F2",
        "IG": "#E1306C",
        "INSTAGRAM": "#E1306C",
        "TIK TOK": "#00D2D3",
        "TIKTOK": "#00D2D3",
        "SIN DATO": "#64748b",
    }
    fig_plat = px.pie(
        conteo_plat,
        values="LEADS",
        names="PLATAFORMA",
        hole=0.45,
        color="PLATAFORMA",
        color_discrete_map=mapa_colores_plat,
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig_plat.update_traces(textposition="inside", textinfo="percent+label")
    fig_plat.update_layout(
        margin=dict(l=10, r=10, t=20, b=10),
        legend_title="Plataforma",
    )
    st.plotly_chart(fig_plat, use_container_width=True)

# --- GRÁFICO 3: EVOLUCIÓN MENSUAL POR ANUNCIO ---
with row1_col2:
    st.subheader("Evolución Mensual por Anuncio")
    conteo_anuncio = (
        df_filtrado.groupby(["PERIODO_ORDEN", "PERIODO_LABEL", "ANUNCIO"], as_index=False)
        .size()
        .rename(columns={"size": "CANTIDAD"})
        .sort_values("PERIODO_ORDEN")
    )
    fig_ad = px.bar(
        conteo_anuncio,
        x="PERIODO_LABEL",
        y="CANTIDAD",
        color="ANUNCIO",
        barmode="group",
        category_orders={"PERIODO_LABEL": periodos_ordenados},
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig_ad.update_layout(
        xaxis_title="",
        yaxis_title="Cantidad de Leads Únicos",
        legend_title="ANUNCIO",
        margin=dict(l=10, r=10, t=20, b=10),
    )
    st.plotly_chart(fig_ad, use_container_width=True)

# --- GRÁFICO 4: CRECIMIENTO DE DEMANDA POR UNIDAD DE INTERÉS ---
st.subheader("Crecimiento de Demanda por Unidad de Interés")
conteo_unidad = (
    df_filtrado.groupby(["PERIODO_ORDEN", "PERIODO_LABEL", "UNIDAD DE INTERES"], as_index=False)
    .size()
    .rename(columns={"size": "COTIZACIONES"})
    .sort_values("PERIODO_ORDEN")
)
fig_unidad = px.bar(
    conteo_unidad,
    x="PERIODO_LABEL",
    y="COTIZACIONES",
    color="UNIDAD DE INTERES",
    barmode="stack",
    category_orders={"PERIODO_LABEL": periodos_ordenados},
    color_discrete_sequence=px.colors.qualitative.Bold,
)
fig_unidad.update_layout(
    xaxis_title="Mes y Año",
    yaxis_title="Cotizaciones / Interés (Leads Únicos)",
    legend_title="UNIDAD DE INTERES",
    margin=dict(l=10, r=10, t=20, b=10),
)
st.plotly_chart(fig_unidad, use_container_width=True)
