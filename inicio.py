import calendar
import streamlit as st
import pandas as pd
from datetime import date
from datos import (
    HOJAS_ASESORES,
    MESES_MAP,
    ESTATUS_PERDIDOS,
    hoy_mexico,
)

df_hist = st.session_state.get("df_hist", pd.DataFrame())
df_asesores = st.session_state.get("df_asesores", pd.DataFrame())

hoy = hoy_mexico()
mes_actual_nombre = MESES_MAP[hoy.month]

st.title("🏠 INICIO — Resumen del Día")
st.caption(f"Vista general al **{hoy.strftime('%d/%m/%Y')}** · Mes en curso: **{mes_actual_nombre} {hoy.year}**")

# =========================================================================
# 1. FLASHCARDS SUPERIORES (4 KPIs DEL DÍA / MES EN CURSO)
# =========================================================================
# 1) TOTAL ALCANCE LEADS (Mes presente: Históricos Col B + Hojas Vendedores Col H, sin duplicar)
keys_hist_mes = set()
if not df_hist.empty and "FECHA_MOV_FECHA_DT" in df_hist.columns:
    mask_hist_mes = (
        (df_hist["FECHA_MOV_FECHA_DT"].dt.year == hoy.year) &
        (df_hist["FECHA_MOV_FECHA_DT"].dt.month == hoy.month)
    )
    df_hist_mes = df_hist[mask_hist_mes]
    keys_hist_mes = set(df_hist_mes["_LEAD_KEY"].dropna().tolist())
else:
    df_hist_mes = pd.DataFrame()

keys_asesores_mes = set()
if not df_asesores.empty and "FECHA_SOL_DT" in df_asesores.columns:
    mask_as_mes = (
        (df_asesores["FECHA_SOL_DT"].dt.year == hoy.year) &
        (df_asesores["FECHA_SOL_DT"].dt.month == hoy.month)
    )
    keys_asesores_mes = set(df_asesores.loc[mask_as_mes, "_LEAD_KEY"].dropna().tolist())

total_alcance_mes = len(keys_hist_mes | keys_asesores_mes)

# 2) LEADS ACTIVOS (Todos los leads activos en hojas de vendedores, sin importar fecha de caída)
leads_activos = len(df_asesores)

# 3) VENTAS DEL MES y 4) VENTAS PERDIDAS (Históricos Col B mes presente)
if not df_hist_mes.empty:
    df_fact = df_hist_mes[df_hist_mes["ESTATUS ACTUAL"] == "FACTURADO"]
    ventas_mes = int(df_fact["_LEAD_KEY"].nunique()) if not df_fact.empty else 0

    df_perd = df_hist_mes[df_hist_mes["ESTATUS ACTUAL"].isin(ESTATUS_PERDIDOS)]
    ventas_perdidas_mes = int(df_perd["_LEAD_KEY"].nunique()) if not df_perd.empty else 0
else:
    ventas_mes = 0
    ventas_perdidas_mes = 0

st.markdown(
    """
    <style>
    .kpi-card {
        background: linear-gradient(145deg, #161b22, #1f2630);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 18px 20px;
        text-align: left;
        height: 100%;
    }
    .kpi-title {
        font-size: 0.82rem;
        color: #9ca3af;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-size: 2.2rem;
        font-weight: 800;
        color: #f9fafb;
        margin: 0;
        line-height: 1.1;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #9ca3af;
        margin-top: 6px;
    }
    /* Calendario interactivo */
    .cal-grid {
        width: 100%;
        border-collapse: separate;
        border-spacing: 6px;
        table-layout: fixed;
    }
    .cal-grid th {
        text-align: center;
        color: #9ca3af;
        font-size: 0.8rem;
        padding: 4px 0 8px 0;
        font-weight: 600;
    }
    .cal-cell {
        background: #161b22;
        border: 1px solid #2d333b;
        border-radius: 10px;
        height: 68px;
        vertical-align: top;
        padding: 6px 8px;
        position: relative;
    }
    .cal-empty {
        background: transparent;
        border: none;
        height: 68px;
    }
    .cal-today {
        background: #1c2d42;
        border: 2px solid #3b82f6;
        box-shadow: 0 0 10px rgba(59, 130, 246, 0.35);
    }
    .cal-day-num {
        font-size: 0.92rem;
        font-weight: 700;
        color: #e5e7eb;
    }
    .cal-today .cal-day-num {
        color: #60a5fa;
    }
    .cal-dots-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: 16px;
        padding: 0 2px;
    }
    .cal-dot-slot {
        width: 10px;
        height: 10px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .dot-green  { width: 9px; height: 9px; border-radius: 50%; background: #22c55e; box-shadow: 0 0 5px #22c55e; }
    .dot-yellow { width: 9px; height: 9px; border-radius: 50%; background: #facc15; box-shadow: 0 0 5px #facc15; }
    .dot-red    { width: 9px; height: 9px; border-radius: 50%; background: #ef4444; box-shadow: 0 0 5px #ef4444; }

    /* Lista derecha por agencia / asesor */
    .agencia-hdr {
        font-size: 0.82rem;
        font-weight: 700;
        color: #60a5fa;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin: 10px 0 6px 0;
        padding-bottom: 4px;
        border-bottom: 1px solid #30363d;
    }
    .asesor-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #161b22;
        border: 1px solid #2d333b;
        border-radius: 8px;
        padding: 8px 12px;
        margin-bottom: 6px;
    }
    .asesor-name {
        font-size: 0.88rem;
        font-weight: 600;
        color: #f3f4f6;
    }
    .badges-wrap {
        display: flex;
        gap: 6px;
        flex-wrap: wrap;
        justify-content: flex-end;
    }
    .badge-atraso {
        background: rgba(239, 68, 68, 0.18);
        color: #fca5a5;
        border: 1px solid rgba(239, 68, 68, 0.45);
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    .badge-nuevo {
        background: rgba(249, 115, 22, 0.18);
        color: #fdba74;
        border: 1px solid rgba(249, 115, 22, 0.45);
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    .badge-ok {
        background: rgba(34, 197, 94, 0.16);
        color: #86efac;
        border: 1px solid rgba(34, 197, 94, 0.4);
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #a855f7;">
            <div class="kpi-title">Total Alcance Leads</div>
            <div class="kpi-value">{total_alcance_mes:,}</div>
            <div class="kpi-sub">Leads únicos en {mes_actual_nombre} {hoy.year}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #3b82f6;">
            <div class="kpi-title">Leads Activos</div>
            <div class="kpi-value">{leads_activos:,}</div>
            <div class="kpi-sub">Total en hojas actuales de vendedores</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #22c55e;">
            <div class="kpi-title">Ventas del Mes</div>
            <div class="kpi-value">{ventas_mes:,}</div>
            <div class="kpi-sub">FACTURADO en {mes_actual_nombre} {hoy.year}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 4px solid #ef4444;">
            <div class="kpi-title">Ventas Perdidas</div>
            <div class="kpi-value">{ventas_perdidas_mes:,}</div>
            <div class="kpi-sub">Canceladas, perdidas, sin interés y error</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("---")

# =========================================================================
# CÁLCULO DE FECHA LÍMITE (COLUMNA V) CONTRA HOY
# =========================================================================
if not df_asesores.empty:
    df_act = df_asesores.copy()
    df_act["FECHA_LIM_DATE"] = df_act["FECHA_LIM_DT"].dt.date
    df_act["DIAS_PARA_LIMITE"] = df_act["FECHA_LIM_DATE"].apply(
        lambda d: (d - hoy).days if pd.notna(d) else None
    )
else:
    df_act = pd.DataFrame(columns=["AGENCIA", "NOMBRE DEL ASESOR", "FECHA_LIM_DATE", "DIAS_PARA_LIMITE"])

mapa_puntos = {}
if not df_act.empty:
    for _, row in df_act.dropna(subset=["FECHA_LIM_DATE"]).iterrows():
        d_lim = row["FECHA_LIM_DATE"]
        diff = row["DIAS_PARA_LIMITE"]
        if d_lim not in mapa_puntos:
            mapa_puntos[d_lim] = {"green": 0, "yellow": 0, "red": 0}
        if diff >= 6:
            mapa_puntos[d_lim]["green"] += 1
        elif 2 <= diff <= 5:
            mapa_puntos[d_lim]["yellow"] += 1
        else:
            mapa_puntos[d_lim]["red"] += 1

# =========================================================================
# 2. SECCIÓN CENTRAL: ACTIVIDAD DE HOY (Calendario + Resumen por Asesor)
# =========================================================================
st.subheader("📅 ACTIVIDAD DE HOY")

col_cal, col_res = st.columns([1.25, 1.0], gap="large")

with col_cal:
    if "cal_mes" not in st.session_state:
        st.session_state["cal_mes"] = hoy.month
    if "cal_anio" not in st.session_state:
        st.session_state["cal_anio"] = hoy.year

    nav1, nav2, nav3 = st.columns([2, 1.2, 1])
    with nav1:
        mes_nombres = [MESES_MAP[m] for m in range(1, 13)]
        mes_sel_nombre = st.selectbox(
            "Mes",
            options=mes_nombres,
            index=st.session_state["cal_mes"] - 1,
            label_visibility="collapsed",
            key="sel_cal_mes_widget",
        )
        st.session_state["cal_mes"] = mes_nombres.index(mes_sel_nombre) + 1
    with nav2:
        anios_cal = list(range(hoy.year - 1, hoy.year + 3))
        idx_anio = anios_cal.index(st.session_state["cal_anio"]) if st.session_state["cal_anio"] in anios_cal else 1
        st.session_state["cal_anio"] = st.selectbox(
            "Año",
            options=anios_cal,
            index=idx_anio,
            label_visibility="collapsed",
            key="sel_cal_anio_widget",
        )
    with nav3:
        if st.button("📍 Hoy", use_container_width=True):
            st.session_state["cal_mes"] = hoy.month
            st.session_state["cal_anio"] = hoy.year
            st.rerun()

    anio_ver = st.session_state["cal_anio"]
    mes_ver = st.session_state["cal_mes"]

    cal_obj = calendar.Calendar(firstweekday=0)
    semanas = cal_obj.monthdayscalendar(anio_ver, mes_ver)

    html_cal = [
        '<table class="cal-grid">',
        '<thead><tr><th>LUN</th><th>MAR</th><th>MIÉ</th><th>JUE</th><th>VIE</th><th>SÁB</th><th>DOM</th></tr></thead>',
        '<tbody>',
    ]

    for sem in semanas:
        html_cal.append("<tr>")
        for dia_num in sem:
            if dia_num == 0:
                html_cal.append('<td class="cal-empty"></td>')
            else:
                fecha_celda = date(anio_ver, mes_ver, dia_num)
                es_hoy = (fecha_celda == hoy)
                clase_td = "cal-cell cal-today" if es_hoy else "cal-cell"

                info_dia = mapa_puntos.get(fecha_celda, {"green": 0, "yellow": 0, "red": 0})
                dot_g = '<span class="dot-green"></span>' if info_dia["green"] > 0 else ""
                dot_y = '<span class="dot-yellow"></span>' if info_dia["yellow"] > 0 else ""
                dot_r = '<span class="dot-red"></span>' if info_dia["red"] > 0 else ""

                total_dia = info_dia["green"] + info_dia["yellow"] + info_dia["red"]
                tooltip = (
                    f"{fecha_celda.strftime('%d/%m/%Y')} — {total_dia} fecha(s) límite"
                    if total_dia > 0
                    else fecha_celda.strftime("%d/%m/%Y")
                )

                html_cal.append(
                    f'<td class="{clase_td}" title="{tooltip}">'
                    f'<div class="cal-day-num">{dia_num}</div>'
                    f'<div class="cal-dots-bar">'
                    f'<span class="cal-dot-slot">{dot_g}</span>'
                    f'<span class="cal-dot-slot">{dot_y}</span>'
                    f'<span class="cal-dot-slot">{dot_r}</span>'
                    f'</div>'
                    f'</td>'
                )
        html_cal.append("</tr>")

    html_cal.append("</tbody></table>")
    st.markdown("".join(html_cal), unsafe_allow_html=True)

    st.markdown(
        """
        <div style="display:flex; gap:18px; justify-content:center; margin-top:8px; font-size:0.78rem; color:#9ca3af; flex-wrap:wrap;">
            <span><span class="dot-green" style="display:inline-block; margin-right:5px;"></span>Izq: ≥ 6 días (Verde)</span>
            <span><span class="dot-yellow" style="display:inline-block; margin-right:5px;"></span>Centro: 2–5 días (Amarillo)</span>
            <span><span class="dot-red" style="display:inline-block; margin-right:5px;"></span>Der: ≤ 1 día o vencido (Rojo)</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_res:
    st.markdown("**Pendientes por asesor al día de hoy**")
    with st.container(height=450, border=False):
        for agencia in ["CUAUTITLAN", "TULTITLAN"]:
            asesores_agencia = sorted(
                [nombre for nombre, cfg in HOJAS_ASESORES.items() if cfg["agencia"] == agencia]
            )
            st.markdown(f'<div class="agencia-hdr">🏢 {agencia}</div>', unsafe_allow_html=True)

            filas_html = []
            for asesor in asesores_agencia:
                df_as = df_act[df_act["NOMBRE DEL ASESOR"] == asesor]
                atrasados = int(df_as["DIAS_PARA_LIMITE"].dropna().lt(0).sum()) if not df_as.empty else 0
                nuevos_sin_atender = int(df_as["FECHA_LIM_DATE"].isna().sum()) if not df_as.empty else 0

                if atrasados == 0 and nuevos_sin_atender == 0:
                    badges = '<span class="badge-ok">✓ Al corriente</span>'
                else:
                    badges = (
                        f'<span class="badge-atraso">⏰ Atrasados: {atrasados}</span>'
                        f'<span class="badge-nuevo">🆕 Sin atender: {nuevos_sin_atender}</span>'
                    )

                filas_html.append(
                    f'<div class="asesor-row">'
                    f'<span class="asesor-name">{asesor}</span>'
                    f'<span class="badges-wrap">{badges}</span>'
                    f'</div>'
                )
            st.markdown("".join(filas_html), unsafe_allow_html=True)

st.markdown("---")

# =========================================================================
# 3. SECCIÓN INFERIOR: ESTADO ACTUAL | PIPELINE (3 FLASHCARDS SEMÁFORO)
# =========================================================================
st.subheader("📊 ESTADO ACTUAL | PIPELINE")

if not df_act.empty:
    tiene_v = df_act["FECHA_LIM_DATE"].notna()
    dias_s = df_act["DIAS_PARA_LIMITE"]

    cnt_verde = int((tiene_v & (dias_s >= 6)).sum())
    cnt_amarillo = int((tiene_v & (dias_s >= 2) & (dias_s <= 5)).sum())
    cnt_rojo_fecha = int((tiene_v & (dias_s <= 1)).sum())
    cnt_rojo_nuevo = int((~tiene_v).sum())
    cnt_critico = cnt_rojo_fecha + cnt_rojo_nuevo
else:
    cnt_verde = cnt_amarillo = cnt_critico = cnt_rojo_fecha = cnt_rojo_nuevo = 0

p1, p2, p3 = st.columns(3)
with p1:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 5px solid #22c55e;">
            <div class="kpi-title" style="color: #86efac;">🟢 LEADS AL DÍA</div>
            <div class="kpi-value">{cnt_verde:,}</div>
            <div class="kpi-sub">Faltan <b>6 días o más</b> para su fecha límite (Verde)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with p2:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 5px solid #facc15;">
            <div class="kpi-title" style="color: #fde047;">🟡 ATENCIÓN</div>
            <div class="kpi-value">{cnt_amarillo:,}</div>
            <div class="kpi-sub">Faltan entre <b>2 y 5 días</b> para su fecha límite (Amarillo)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with p3:
    st.markdown(
        f"""
        <div class="kpi-card" style="border-left: 5px solid #ef4444;">
            <div class="kpi-title" style="color: #fca5a5;">🔴 CRÍTICO</div>
            <div class="kpi-value">{cnt_critico:,}</div>
            <div class="kpi-sub">≤ 1 día / vencidos (<b>{cnt_rojo_fecha:,}</b>) + Sin atender (<b>{cnt_rojo_nuevo:,}</b>)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
