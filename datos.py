import streamlit as st
import pandas as pd
import gspread

# =========================================================================
# CONFIGURACIÓN DE BASES DE HISTÓRICOS (27 COLUMNAS A:AA)
# =========================================================================
BASES_HISTORICOS = {
    "CRA CUAUTITLAN": {
        "id": "1eC5Uw2ZXntKGClvZYzUwLtFsY8IPBsFTSwToytWgzWo",
        "gid": 1831313400,
    },
    "CRA TULTITLAN": {
        "id": "13gshvqWlDsl2jwnlD5z1PV2HUf8PV7kuj8-uTWmIIAs",
        "gid": 467760824,
    },
}

COLUMNAS_HISTORICO = [
    "NOMBRE DEL ASESOR",                                 # A (0)
    "FECHA",                                             # B (1)
    "HORA",                                              # C (2)
    "ESTATUS ACTUAL",                                    # D (3)
    "NOMBRE CLIENTE",                                    # E (4)
    "TELEFONO CLIENTE",                                  # F (5)
    "CORREO CLIENTE",                                    # G (6)
    "COMENTARIO CLIENTE",                                # H (7)
    "UNIDAD DE INTERES",                                 # I (8)
    "ANUNCIO",                                           # J (9)
    "PLATAFORMA",                                        # K (10)
    "FECHA SOLICITUD",                                   # L (11)
    "HORA SOLICITUD",                                    # M (12)
    "FECHA PRIMER CONTACTO",                             # N (13)
    "HORA PRIMER CONTACTO",                              # O (14)
    "PRIMER FILTRO",                                     # P (15)
    "UNIDAD REAL DE INTERES",                            # Q (16)
    "COMENTARIO DEL PROSPECTO (FASE DE ACERCAMIENTO)",   # R (17)
    "PROXIMA ACTIVIDAD PROPUESTA DE SEGUIMIENTO",        # S (18)
    "FECHA DE SEGUIMIENTO",                              # T (19)
    "HORA DE SEGUIMIENTO",                               # U (20)
    "ESTATUS PROSPECTO",                                 # V (21)
    "MEDIO DE SEGUIMIENTO",                              # W (22)
    "COMENTARIO PROSPECTO (FASE DE SEGUIMIENTO)",        # X (23)
    "PROXIMA ACTIVIDAD PROPUESTA",                       # Y (24)
    "FECHA LÍMITE PROXIMA ACTIVIDAD",                    # Z (25)
    "DIAS SIN SEGUIMIENTO",                              # AA (26)
]

MESES_MAP = {
    1: "ENERO", 2: "FEBRERO", 3: "MARZO", 4: "ABRIL",
    5: "MAYO", 6: "JUNIO", 7: "JULIO", 8: "AGOSTO",
    9: "SEPTIEMBRE", 10: "OCTUBRE", 11: "NOVIEMBRE", 12: "DICIEMBRE",
}

MESES_CORTO = {
    1: "ENE", 2: "FEB", 3: "MAR", 4: "ABR",
    5: "MAY", 6: "JUN", 7: "JUL", 8: "AGO",
    9: "SEP", 10: "OCT", 11: "NOV", 12: "DIC",
}

# Estatus que eliminan/cierran un lead en la hoja del asesor
ESTATUS_CERRADOS = {
    "ERROR DE CAPTURA",
    "YA NO TIENE INTERES",
    "YA NO TIENE INTERÉS",
    "COMPRA CANCELADA",
    "VENTA PERDIDA",
    "FACTURADO",
    "CIERRE DE VENTA",
}


@st.cache_data(ttl=300, show_spinner=False)
def cargar_historicos():
    """Descarga y unifica los dos Google Sheets de Históricos (Fila 1 ignorada, Fila 2 encabezados)."""
    client = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
    lista_dfs = []

    for agencia, cfg in BASES_HISTORICOS.items():
        try:
            libro = client.open_by_key(cfg["id"])
            try:
                hoja = libro.get_worksheet_by_id(cfg["gid"])
            except Exception:
                hoja = libro.sheet1

            datos = hoja.get_all_values()
            # Fila 1 = clasificadores (índice 0), Fila 2 = encabezados (índice 1), Datos = desde índice 2
            if len(datos) > 2:
                filas_crudas = datos[2:]
                filas_norm = [
                    (f[:27] + [""] * max(0, 27 - len(f)))
                    for f in filas_crudas
                ]
                df_ag = pd.DataFrame(filas_norm, columns=COLUMNAS_HISTORICO)
                df_ag.insert(0, "AGENCIA", agencia)
                df_ag["_ORDEN_FILA"] = range(len(df_ag))
                lista_dfs.append(df_ag)
        except Exception as e:
            st.warning(f"No se pudo cargar el histórico de {agencia}: {e}")

    if not lista_dfs:
        return pd.DataFrame()

    df = pd.concat(lista_dfs, ignore_index=True)

    # Limpieza general de espacios
    for col in COLUMNAS_HISTORICO:
        df[col] = df[col].astype(str).str.strip()

    # Filtrar filas totalmente vacías (sin nombre de cliente ni asesor)
    df = df[(df["NOMBRE CLIENTE"] != "") | (df["NOMBRE DEL ASESOR"] != "")].copy()

    # Normalizar campos clave para análisis
    df["ESTATUS ACTUAL"] = df["ESTATUS ACTUAL"].str.upper()
    df["PLATAFORMA"] = df["PLATAFORMA"].str.upper().replace("", "SIN DATO")
    df["UNIDAD DE INTERES"] = df["UNIDAD DE INTERES"].str.upper().replace("", "SIN DATO")
    df["ANUNCIO"] = df["ANUNCIO"].replace("", "SIN ANUNCIO")

    # Parseo de fecha de movimiento (para ordenar cronológicamente el historial)
    ts_mov_txt = (df["FECHA"] + " " + df["HORA"]).str.strip()
    df["FECHA_MOV_DT"] = pd.to_datetime(ts_mov_txt, dayfirst=True, format="mixed", errors="coerce")

    # Parseo de FECHA SOLICITUD (con respaldo a FECHA si faltara en algún registro viejo)
    df["FECHA_SOL_DT"] = pd.to_datetime(df["FECHA SOLICITUD"], dayfirst=True, format="mixed", errors="coerce")
    df["FECHA_SOL_DT"] = df["FECHA_SOL_DT"].fillna(
        pd.to_datetime(df["FECHA"], dayfirst=True, format="mixed", errors="coerce")
    )

    return df


def obtener_leads_unicos(df_hist: pd.DataFrame) -> pd.DataFrame:
    """
    Consolida el histórico en LEADS ÚNICOS usando:
    NOMBRE DEL ASESOR + NOMBRE CLIENTE + TELEFONO CLIENTE + CORREO CLIENTE.
    Conserva el estatus más reciente de cada lead y rescata los metadatos no vacíos.
    """
    if df_hist.empty:
        return pd.DataFrame()

    df = df_hist.copy()

    # Llave de unicidad exacta solicitada (+ Agencia)
    df["_LEAD_KEY"] = (
        df["AGENCIA"].str.upper().str.strip() + "|" +
        df["NOMBRE DEL ASESOR"].str.upper().str.strip() + "|" +
        df["NOMBRE CLIENTE"].str.upper().str.strip() + "|" +
        df["TELEFONO CLIENTE"].str.strip() + "|" +
        df["CORREO CLIENTE"].str.lower().str.strip()
    )

    # Ordenar cronológicamente para que .last() tome siempre el movimiento más reciente
    df = df.sort_values(by=["FECHA_MOV_DT", "_ORDEN_FILA"], ascending=[True, True], na_position="first")

    # Tratar cadenas vacías y placeholders como NA temporalmente para no perder Anuncio/Unidad en movimientos posteriores
    cols_rescate = ["ANUNCIO", "PLATAFORMA", "UNIDAD DE INTERES"]
    for c in cols_rescate:
        df[c] = df[c].replace({"": pd.NA, "SIN DATO": pd.NA, "SIN ANUNCIO": pd.NA})

    df_unicos = df.groupby("_LEAD_KEY", sort=False, as_index=False).last()

    # Restaurar etiquetas limpias si nunca tuvo dato
    df_unicos["PLATAFORMA"] = df_unicos["PLATAFORMA"].fillna("SIN DATO")
    df_unicos["UNIDAD DE INTERES"] = df_unicos["UNIDAD DE INTERES"].fillna("SIN DATO")
    df_unicos["ANUNCIO"] = df_unicos["ANUNCIO"].fillna("SIN ANUNCIO")

    # Eliminar registros sin fecha válida
    df_unicos = df_unicos.dropna(subset=["FECHA_SOL_DT"]).copy()

    # Columnas auxiliares de calendario y orden cronológico
    df_unicos["AÑO"] = df_unicos["FECHA_SOL_DT"].dt.year.astype(int).astype(str)
    df_unicos["MES_NUM"] = df_unicos["FECHA_SOL_DT"].dt.month.astype(int)
    df_unicos["MES"] = df_unicos["MES_NUM"].map(MESES_MAP)
    df_unicos["PERIODO_ORDEN"] = df_unicos["FECHA_SOL_DT"].dt.strftime("%Y-%m")
    df_unicos["PERIODO_LABEL"] = (
        df_unicos["MES_NUM"].map(MESES_CORTO) + " " + df_unicos["AÑO"]
    )

    return df_unicos
