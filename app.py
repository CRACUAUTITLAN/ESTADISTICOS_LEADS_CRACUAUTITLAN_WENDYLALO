import streamlit as st
from datetime import datetime
from datos import cargar_bases_paso_a_paso, ZONA_MX

st.set_page_config(
    page_title="CRM BI | Grupo Andrade",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================================================================
# 1. SISTEMA DE SEGURIDAD Y LOGIN
# =========================================================================
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False

if not st.session_state["autenticado"]:
    st.markdown(
        "<h2 style='text-align: center; color: #3b82f6;'>🔒 Acceso al Sistema BI - Grupo Andrade</h2>",
        unsafe_allow_html=True,
    )
    st.write("")
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        with st.form("login_form"):
            usuario = st.text_input("Usuario")
            password = st.text_input("Contraseña", type="password")
            submit = st.form_submit_button("Iniciar Sesión", use_container_width=True)

            if submit:
                if usuario == "CRA" and password == "CRA1234.":
                    st.session_state["autenticado"] = True
                    st.session_state["datos_cargados"] = False
                    st.rerun()
                else:
                    st.error("❌ Usuario o contraseña incorrectos")
    st.stop()

# =========================================================================
# 2. PANTALLA DE ESPERA Y CARGA ÚNICA (SIN RECARGAR AL CAMBIAR DE PESTAÑA)
# =========================================================================
if not st.session_state.get("datos_cargados", False):
    st.markdown(
        """
        <div style="max-width: 640px; margin: 70px auto 20px auto; text-align: center;">
            <h2 style="color: #f9fafb; margin-bottom: 8px;">⚙️ Cargando tu Panel CRM</h2>
            <p style="color: #9ca3af; font-size: 0.95rem;">
                Estamos sincronizando las bases de históricos y las hojas de cada vendedor una sola vez.<br>
                Al terminar entrarás al panel y podrás cambiar de pestaña al instante.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, c_mid, _ = st.columns([1, 2, 1])
    with c_mid:
        status_txt = st.empty()
        barra = st.progress(0)

        def _actualizar_progreso(pct, mensaje):
            barra.progress(min(max(pct, 0.0), 1.0))
            status_txt.markdown(
                f"<p style='text-align:center; color:#d1d5db;'>{mensaje}</p>",
                unsafe_allow_html=True,
            )

        df_hist, df_asesores, df_unicos, advertencias = cargar_bases_paso_a_paso(
            on_progress=_actualizar_progreso
        )

        st.session_state["df_hist"] = df_hist
        st.session_state["df_asesores"] = df_asesores
        st.session_state["df_unicos"] = df_unicos
        st.session_state["advertencias_carga"] = advertencias
        st.session_state["ultima_actualizacion"] = datetime.now(ZONA_MX).strftime("%d/%m/%Y %H:%M")
        st.session_state["datos_cargados"] = True

    st.rerun()

# =========================================================================
# 3. MENÚ DE NAVEGACIÓN LATERAL (5 PESTAÑAS)
# =========================================================================
paginas = [
    st.Page("inicio.py", title="INICIO", icon="🏠", default=True),
    st.Page("alcance leads.py", title="ALCANCE LEADS", icon="📈"),
    st.Page("estatus vendedores.py", title="ESTATUS VENDEDORES", icon="🧑‍💼"),
    st.Page("alertas leads.py", title="ALERTAS LEADS", icon="🚨"),
    st.Page("alertas.py", title="ALERTAS", icon="🔔"),
]

pg = st.navigation(paginas, position="sidebar")

with st.sidebar:
    st.markdown("---")
    ultima = st.session_state.get("ultima_actualizacion", "")
    if ultima:
        st.caption(f"🕒 Datos cargados: {ultima}")
    if st.session_state.get("advertencias_carga"):
        with st.expander("⚠️ Avisos de conexión", expanded=False):
            for adv in st.session_state["advertencias_carga"]:
                st.caption(adv)
    if st.button("🔄 Actualizar Datos", use_container_width=True):
        st.session_state["datos_cargados"] = False
        st.rerun()
    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        st.session_state["autenticado"] = False
        st.session_state["datos_cargados"] = False
        st.rerun()

pg.run()
