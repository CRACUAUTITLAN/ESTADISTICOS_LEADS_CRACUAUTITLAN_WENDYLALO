import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datos import cargar_todo, obtener_leads_unicos, ESTATUS_CERRADOS

st.title("📈 ALCANCE LEADS")

with st.spinner("Sincronizando históricos y hojas de asesores..."):
    df_hist, df_asesores = cargar_todo()
    df_unicos = obtener_leads_unicos(df_hist, df_asesores)

if df_unicos.empty:
    st.error("No se encontraron datos válidos en las bases.")
    st.stop()


# =========================================================================
# HELPER: LISTA DESPLEGABLE MULTI-SELECCIÓN CON CASILLAS (SIN BOTONES ROJOS)
# =========================================================================
def filtro_desplegable_multiple(titulo: str, opciones: list, prefijo_key: str) -> list:
    for op in opciones:
        k = f"{prefijo_key}_{op}"
        if k not in st.session_state:
            st.session_state[k] = True

    seleccionados_prev = [op for op in opciones if st.session_state.get(f"{prefijo_key}_{op}", True)]
    if len(seleccionados_prev) == len(opciones) and len(opciones) > 0:
        resumen = f"Todos ({len(opciones)})"
    elif len(seleccionados_prev) == 0:
        resumen = "Ninguno"
    elif len(seleccionados_prev) == 1:
        resumen = seleccionados_prev[0]
    else:
        resumen = f"{len(seleccionados_prev)} seleccionados"

    with st.popover(f"{titulo}: {resumen}", use_container_width=True):
        b1, b2 = st.columns(2)
        if b1.button("✅ Todos", key=f"{prefijo_key}_all", use_container_width=True):
            for op in opciones:
                st.session_state[f"{prefijo_key}_{op}"] = True
            st.rerun()
        if b2.button("🧹 Ninguno", key=f"{prefijo_key}_none", use_container_width=True):
            for op in opciones:
                st.session_state[f"{prefijo_key}_{op}"] = False
            st.rerun()

        st.markdown("---")
        seleccionados = []
        for op in opciones:
            if st.checkbox(str(op), key=f"{prefijo_key}_{op}"):
                seleccionados.append(op)
    return seleccionados


# =========================================================================
# 1. FILTROS SUPERIORES (Listas desplegables con palomita)
# =========================================================================
f_col1, f_col2, f_col3 = st.columns(3)

with f_col1:
    agencias_disp = sorted(df_unicos["AGENCIA"].unique().tolist())
    agencias_sel = filtro_desplegable_multiple("🏢 Agencia", agencias_disp, "alc_ag")

df_f1 = df_unicos[df_unicos["AGENCIA"].isin(agencias_sel)]

with f_col2:
    anios_disp = sorted(df_f1["AÑO"].unique().tolist(), reverse=True)
    anios_sel = filtro_desplegable_multiple("📅 Año", anios_disp, "alc_yr")

df_f2 = df_f1[df_f1["AÑO"].isin(anios_sel)]

with f_col3:
    meses_orden = (
        df_f2[["MES_NUM", "MES"]]
        .drop_duplicates()
        .sort_values(by="MES_NUM", ascending=True)
    )
    meses_disp = meses_orden["MES"].tolist()
    meses_sel = filtro_desplegable_multiple("📆 Mes", meses_disp, "alc_mo")

df_filtrado = df_f2[df_f2["MES"].isin(meses_sel)].copy()

# =========================================================================
# 2. FLASHCARDS (KPIs PRINCIPALES - LEADS ÚNICOS)
# =========================================================================
total_leads = len(df_filtrado)
prospectos_activos = len(df_filtrado[~df_filtrado["ESTATUS ACTUAL"].isin(ESTATUS_CERRADOS)])
ventas_cerradas = len(df_filtrado[df_filtrado["ESTATUS ACTUAL"] == "FACTURADO"])
sin_atender = len(df_filtrado[df_filtrado["ESTATUS ACTUAL"] == "SIN ATENDER"])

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
    .kpi-sub {
        font-size: 0.78rem;
        color: #9ca3af;
        margin-top: 6px;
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
            <div class="kpi-sub">Leads únicos (atendidos + nuevos sin atender)</div>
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
            <div class="kpi-sub">Incluye {sin_atender:,} nuevos aún sin primer contacto</div>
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
            <div class="kpi-sub">Estatus FACTURADO</div>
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
    ref_horizontal = 0.0
    etiqueta_ref = ""

    if periodo_trend == "1D":
        # Curva acumulada del último día con actividad vs el día inmediato anterior
        df_sub = df_trend_base[df_trend_base["FECHA_SOL_DT"].dt.normalize() == fecha_max].copy()
        fecha_prev = fecha_max - pd.Timedelta(days=1)
        total_prev = int((df_trend_base["FECHA_SOL_DT"].dt.normalize() == fecha_prev).sum())

        horas = pd.to_datetime(df_sub["HORA SOLICITUD"], format="%H:%M", errors="coerce").dt.hour.fillna(0).astype(int)
        hora_tope = int(horas.max()) if len(horas) > 0 else 23
        df_sub["_BUCKET"] = horas
        conteo = df_sub.groupby("_BUCKET").size().reindex(range(hora_tope + 1), fill_value=0).reset_index(name="LEADS_HORA")
        conteo["LEADS"] = conteo["LEADS_HORA"].cumsum()
        conteo["ETIQUETA"] = conteo["_BUCKET"].apply(lambda h: f"{h:02d}:00")

        total_periodo = int(len(df_sub))
        valor_actual = total_periodo
        valor_comparar = total_prev
        ref_horizontal = float(total_prev)
        etiqueta_ref = f"Cierre día anterior ({fecha_prev.strftime('%d/%m/%Y')}: {total_prev})"
        subtitulo_periodo = f"Acumulado del día {fecha_max.strftime('%d/%m/%Y')} vs. día anterior ({total_prev})"
        hover_txt = "<b>%{x}</b><br>Acumulado del día: <b>%{y}</b><extra></extra>"

    elif periodo_trend in ("5D", "1M"):
        dias = 5 if periodo_trend == "5D" else 30
        fecha_ini = fecha_max - pd.Timedelta(days=dias - 1)
        prev_fin = fecha_ini - pd.Timedelta(days=1)
        prev_ini = prev_fin - pd.Timedelta(days=dias - 1)

        df_sub = df_trend_base[df_trend_base["FECHA_SOL_DT"].dt.normalize() >= fecha_ini].copy()
        df_prev = df_trend_base[
            (df_trend_base["FECHA_SOL_DT"].dt.normalize() >= prev_ini) &
            (df_trend_base["FECHA_SOL_DT"].dt.normalize() <= prev_fin)
        ]

        df_sub["_DIA"] = df_sub["FECHA_SOL_DT"].dt.normalize()
        rango_dias = pd.date_range(start=fecha_ini, end=fecha_max, freq="D")
        conteo = df_sub.groupby("_DIA").size().reindex(rango_dias, fill_value=0).reset_index()
        conteo.columns = ["_DIA", "LEADS"]
        conteo["ETIQUETA"] = conteo["_DIA"].dt.strftime("%d/%m/%Y")

        total_periodo = int(conteo["LEADS"].sum())
        valor_actual = total_periodo
        valor_comparar = int(len(df_prev))
        ref_horizontal = round(valor_comparar / dias, 2) if dias > 0 else 0
        etiqueta_ref = f"Prom. diario periodo anterior ({ref_horizontal:.1f})"
        subtitulo_periodo = f"Últimos {dias} días ({total_periodo}) vs. {dias} días previos ({valor_comparar})"
        hover_txt = "<b>%{x}</b><br>Leads del día: <b>%{y}</b><extra></extra>"

    else:
        # Granularidad mensual (Mes Año) para 6M, YTD, 1Y y Todo
        df_sub = df_trend_base.copy()
        if periodo_trend == "6M":
            corte = (fecha_max - pd.DateOffset(months=5)).replace(day=1)
            df_sub = df_sub[df_sub["FECHA_SOL_DT"] >= corte]
            nombre_ventana = "Últimos 6 meses"
        elif periodo_trend == "YTD":
            corte = pd.Timestamp(year=fecha_max.year, month=1, day=1)
            df_sub = df_sub[df_sub["FECHA_SOL_DT"] >= corte]
            nombre_ventana = f"Año en curso ({fecha_max.year})"
        elif periodo_trend == "1Y":
            corte = (fecha_max - pd.DateOffset(months=11)).replace(day=1)
            df_sub = df_sub[df_sub["FECHA_SOL_DT"] >= corte]
            nombre_ventana = "Últimos 12 meses"
        else:
            nombre_ventana = "Todo el periodo disponible"

        conteo = (
            df_sub.groupby(["PERIODO_ORDEN", "PERIODO_LABEL"], as_index=False)
            .size()
            .rename(columns={"size": "LEADS"})
            .sort_values("PERIODO_ORDEN")
            .rename(columns={"PERIODO_LABEL": "ETIQUETA"})
        )

        total_periodo = int(conteo["LEADS"].sum()) if not conteo.empty else 0
        valor_actual = int(conteo["LEADS"].iloc[-1]) if len(conteo) >= 1 else 0
        valor_comparar = int(conteo["LEADS"].iloc[-2]) if len(conteo) >= 2 else valor_actual
        mes_actual_lbl = conteo["ETIQUETA"].iloc[-1] if len(conteo) >= 1 else ""
        mes_prev_lbl = conteo["ETIQUETA"].iloc[-2] if len(conteo) >= 2 else mes_actual_lbl
        ref_horizontal = float(valor_comparar)
        etiqueta_ref = f"Mes anterior ({mes_prev_lbl}: {valor_comparar})"
        subtitulo_periodo = f"{nombre_ventana} · Comparativa último mes ({mes_actual_lbl}: {valor_actual}) vs. anterior ({mes_prev_lbl}: {valor_comparar})"
        hover_txt = "<b>%{x}</b><br>Leads únicos del mes: <b>%{y}</b><extra></extra>"

    delta_abs = valor_actual - valor_comparar
    if valor_comparar > 0:
        delta_pct = (delta_abs / valor_comparar) * 100
        pct_txt = f"{delta_pct:+.1f}%"
    elif valor_actual > 0:
        pct_txt = "+100.0%"
    else:
        pct_txt = "0.0%"

    es_crecimiento = delta_abs >= 0
    color_linea = "#00C805" if es_crecimiento else "#FF3B30"
    color_fill = "rgba(0, 200, 5, 0.16)" if es_crecimiento else "rgba(255, 59, 48, 0.16)"
    signo_delta = "+" if delta_abs > 0 else ""
    icono_tend = "▲" if es_crecimiento else "▼"

    with g_ctrl_izq:
        st.markdown(
            f"""
            <div style="margin-bottom: 4px;">
                <span style="font-size: 2.3rem; font-weight: 800; color: #ffffff;">{total_periodo:,}</span>
                <span style="font-size: 1rem; color: #9ca3af; margin-left: 6px;">leads únicos</span>
                <span style="font-size: 1.2rem; font-weight: 700; color: {color_linea}; margin-left: 14px;">
                    {icono_tend} {signo_delta}{delta_abs:,} ({pct_txt})
                </span>
            </div>
            <div style="font-size: 0.85rem; color: #9ca3af;">
                {agencia_trend} · {subtitulo_periodo}
            </div>
            """,
            unsafe_allow_html=True,
        )

        fig_trend = go.Figure()

        fig_trend.add_hline(
            y=ref_horizontal,
            line_dash="dot",
            line_color="rgba(255,255,255,0.4)",
            line_width=1.2,
            annotation_text=etiqueta_ref,
            annotation_position="top left",
            annotation_font=dict(color="#9ca3af", size=11),
        )

        fig_trend.add_trace(
            go.Scatter(
                x=conteo["ETIQUETA"],
                y=conteo["LEADS"],
                mode="lines+markers",
                line=dict(color=color_linea, width=2.5),
                marker=dict(size=6, color=color_linea),
                fill="tozeroy",
                fillcolor=color_fill,
                hovertemplate=hover_txt,
                name="Leads",
            )
        )

        if len(conteo) > 0:
            ultimo_y = int(conteo["LEADS"].iloc[-1])
            fig_trend.add_annotation(
                xref="paper",
                x=1.01,
                y=ultimo_y,
                text=f" {ultimo_y} ",
                showarrow=False,
                font=dict(color="white", size=12, family="Arial"),
                bgcolor=color_linea,
                borderpad=4,
                xanchor="left",
            )

        fig_trend.update_layout(
            height=340,
            margin=dict(l=10, r=55, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False, title="", tickfont=dict(color="#d1d5db")),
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

periodos_ordenados = (
    df_filtrado[["PERIODO_ORDEN", "PERIODO_LABEL"]]
    .drop_duplicates()
    .sort_values("PERIODO_ORDEN")["PERIODO_LABEL"]
    .tolist()
)

row1_col1, row1_col2 = st.columns([1, 2])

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
