import streamlit as st

st.set_page_config(
    page_title="CRM BI LEADS | CRA MARKETING",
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
        "<h2 style='text-align: center; color: #3b82f6;'>🔒 Acceso al Sistema CRM BI LEADS - CRA MARKETING</h2>",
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
                    st.rerun()
                else:
                    st.error("❌ Usuario o contraseña incorrectos")
    st.stop()

# =========================================================================
# 2. MENÚ DE NAVEGACIÓN LATERAL (ÍNDICE DE PESTAÑAS)
# =========================================================================
paginas = [
    st.Page("inicio.py", title="INICIO", icon="🏠", default=True),
    st.Page("alcance leads.py", title="ALCANCE LEADS", icon="📈"),
    st.Page("estatus vendedores.py", title="ESTATUS VENDEDORES", icon="🧑‍💼"),
    st.Page("alertas leads.py", title="ALERTAS LEADS", icon="🚨"),
]

pg = st.navigation(paginas, position="sidebar")

with st.sidebar:
    st.markdown("---")
    if st.button("🔄 Actualizar Datos", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        st.session_state["autenticado"] = False
        st.rerun()

pg.run()
