import streamlit as st
import pandas as pd
import gspread
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    ZONA_MX = ZoneInfo("America/Mexico_City")
except Exception:
    ZONA_MX = timezone(timedelta(hours=-6))

# =========================================================================
# 1. CONFIGURACIÓN DE BASES (2 HISTÓRICOS + HOJAS DE ASESORES)
# =========================================================================
BASES_HISTORICOS = {
    "CUAUTITLAN": {
        "id": "1eC5Uw2ZXntKGClvZYzUwLtFsY8IPBsFTSwToytWgzWo",
        "gid": 1831313400,
    },
    "TULTITLAN": {
        "id": "13gshvqWlDsl2jwnlD5z1PV2HUf8PV7kuj8-uTWmIIAs",
        "gid": 467760824,
    },
}

# Asesores eliminados al 100% (no se lee su hoja ni sus registros en históricos)
ASESORES_EXCLUIDOS = {
    "DIEGO CORTES",
    "DIEGO CORTÉS",
}

# Hojas individuales de cada asesor activo
HOJAS_ASESORES = {
    # --- CUAUTITLAN ---
    "GUILLERMO URIBE":  {"agencia": "CUAUTITLAN", "id": "1hSURRdqGrPhmJaYnKL_D8_QAcvupqxGA5xiRDO2FZ-Q"},
    "JAVIER HERNANDEZ": {"agencia": "CUAUTITLAN", "id": "1LnvTonTQpWIajhLDEF3S4okQgvxB9n_SnV3JCJcnC80"},
    "JOEL CASTILLO":    {"agencia": "CUAUTITLAN", "id": "14b_jY7oJIrrc4S0hsDxOamdp0SYMfcRRVm3WIbC5m8o"},
    "LAURA SANCHEZ":    {"agencia": "CUAUTITLAN", "id": "1IEmNudo6MZ6ijelaYbKSOE2leO_U7b5OEzdHL-AUtSw"},
    "MAYRA GOMEZ":      {"agencia": "CUAUTITLAN", "id": "1pyJb_U7IysUlqsRZ2fXcTBv7Jcw6_df_-_6gLurg2uo"},
    "OMAR GONZALEZ":    {"agencia": "CUAUTITLAN", "id": "16tehCRepOnxfAbMAOmyyS5fPkO3zK76THHsm6oNF1N8"},
    "PAMELA ECHANOVE":  {"agencia": "CUAUTITLAN", "id": "11rM-910TasuoGpYxbZ2ki9fEeo39zcImCqGzagI8Wbs"},
    "VICTOR LOPEZ":     {"agencia": "CUAUTITLAN", "id": "15KVbsq7bgATMizIALHq5R-iZnfl02si-uBBgiGEcsvU"},
    # --- TULTITLAN ---
    "AURORA GONZALEZ":  {"agencia": "TULTITLAN",  "id": "1e4BLDYERX4E7ILgQzaFviXCDHD9P3ayfaZteXYt8vzU"},
    "GRACIELA VELEZ":   {"agencia": "TULTITLAN",  "id": "1LP78iCEn7Na9iP_4DQaKVA_nNLhy8kdDBJnSgELN25Q"},
    "HILDA OROZCO":     {"agencia": "TULTITLAN",  "id": "1ObtW2sRdgGvyotTOvl0lEM4erASM4KyWvj1uoyOKiPk"},
    "LUIS MARTINEZ":    {"agencia": "TULTITLAN",  "id": "1A3C0ir2rwNqT557ZFKWUvknuZUJ8kwlybbsbmqAnTro"},
    "MAURICIO PEREZ":   {"agencia": "TULTITLAN",  "id": "1MP1a0KwzChKD51FQ6w_wgdbNdzAAvD8yRBstyNJXhqY"},
}

ALIAS_ASESORES = {
    "AURORA": "AURORA GONZALEZ",
    "GRACIELA": "GRACIELA VELEZ",
    "HILDA": "HILDA OROZCO",
    "MAURICIO": "MAURICIO PEREZ",
    "LUIS": "LUIS MARTINEZ",
}

COLUMNAS_ASESOR = [
    "NOMBRE CLIENTE",                                    # A (0)
    "TELEFONO CLIENTE",                                  # B (1)
    "CORREO CLIENTE",                                    # C (2)
    "COMENTARIO CLIENTE",                                # D (3)
    "UNIDAD DE INTERES",                                 # E (4)
    "ANUNCIO",                                           # F (5)
    "PLATAFORMA",                                        # G (6)
    "FECHA SOLICITUD",                                   # H (7)
    "HORA SOLICITUD",                                    # I (8)
    "FECHA PRIMER CONTACTO",                             # J (9)
    "HORA PRIMER CONTACTO",                              # K (10)
    "PRIMER FILTRO",                                     # L (11)
    "UNIDAD REAL DE INTERES",                            # M (12)
    "COMENTARIO DEL PROSPECTO (FASE DE ACERCAMIENTO)",   # N (13)
    "PROXIMA ACTIVIDAD PROPUESTA DE SEGUIMIENTO",        # O (14)
    "FECHA DE SEGUIMIENTO",                              # P (15)
    "HORA DE SEGUIMIENTO",                               # Q (16)
    "ESTATUS PROSPECTO",                                 # R (17)
    "MEDIO DE SEGUIMIENTO",                              # S (18)
    "COMENTARIO PROSPECTO (FASE DE SEGUIMIENTO)",        # T (19)
    "PROXIMA ACTIVIDAD PROPUESTA",                       # U (20)
    "FECHA LÍMITE PROXIMA ACTIVIDAD",                    # V (21)
    "DIAS SIN SEGUIMIENTO",                              # W (22)
]

COLUMNAS_HISTORICO = [
    "NOMBRE DEL ASESOR",   # A (0)
    "FECHA",               # B (1)
    "HORA",                # C (2)
    "ESTATUS ACTUAL",      # D (3)
] + COLUMNAS_ASESOR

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

ESTATUS_PERDIDOS = {
    "ERROR DE CAPTURA",
    "YA NO TIENE INTERES",
    "YA NO TIENE INTERÉS",
    "COMPRA CANCELADA",
    "VENTA PERDIDA",
}

ESTATUS_CERRADOS = ESTATUS_PERDIDOS | {"FACTURADO", "CIERRE DE VENTA"}


def hoy_mexico():
    """Devuelve la fecha de hoy en horario de México."""
    return datetime.now(ZONA_MX).date()


def _normalizar_telefono(serie: pd.Series) -> pd.Series:
    digitos = serie.astype(str).str.replace(r"\D", "", regex=True)
    return digitos.apply(lambda x: x[-10:] if len(x) >= 10 else x)


def _construir_lead_key(df: pd.DataFrame) -> pd.Series:
    """
    Llave única de lead:
    - En Históricos: Columnas E, F, G (NOMBRE CLIENTE, TELEFONO CLIENTE, CORREO CLIENTE)
    - En Vendedores: Columnas A, B, C (NOMBRE CLIENTE, TELEFONO CLIENTE, CORREO CLIENTE)
    Si un lead aparece en Históricos y en la hoja de un vendedor, se cuenta como UNO solo.
    """
    return (
        df["NOMBRE CLIENTE"].str.upper().str.replace(r"\s+", " ", regex=True).str.strip() + "|" +
        _normalizar_telefono(df["TELEFONO CLIENTE"]) + "|" +
        df["CORREO CLIENTE"].str.lower().str.strip()
    )


def _preparar_campos_base(df: pd.DataFrame) -> pd.DataFrame:
    for col in COLUMNAS_HISTORICO:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].astype(str).str.strip()

    df["NOMBRE DEL ASESOR"] = df["NOMBRE DEL ASESOR"].str.upper().replace(ALIAS_ASESORES)

    # Excluir 100% asesores dados de baja (DIEGO CORTES)
    df = df[~df["NOMBRE DEL ASESOR"].isin(ASESORES_EXCLUIDOS)].copy()

    df["ESTATUS ACTUAL"] = df["ESTATUS ACTUAL"].str.upper()
    df["PLATAFORMA"] = df["PLATAFORMA"].str.upper().replace("", "SIN DATO")
    df["UNIDAD DE INTERES"] = df["UNIDAD DE INTERES"].str.upper().replace("", "SIN DATO")
    df["ANUNCIO"] = df["ANUNCIO"].replace("", "SIN ANUNCIO")

    # Columna B (FECHA) del Histórico -> fecha real de registro del movimiento/cierre
    df["FECHA_MOV_FECHA_DT"] = pd.to_datetime(df["FECHA"], dayfirst=True, format="mixed", errors="coerce")
    ts_mov = (df["FECHA"] + " " + df["HORA"]).str.strip()
    df["FECHA_MOV_DT"] = pd.to_datetime(ts_mov, dayfirst=True, format="mixed", errors="coerce")

    # Columna L (Histórico) / Columna H (Vendedor) -> FECHA SOLICITUD (fecha de arribo)
    df["FECHA_SOL_DT"] = pd.to_datetime(df["FECHA SOLICITUD"], dayfirst=True, format="mixed", errors="coerce")

    # Columna Z (Histórico) / Columna V (Vendedor) -> FECHA LÍMITE PROXIMA ACTIVIDAD
    df["FECHA_LIM_DT"] = pd.to_datetime(df["FECHA LÍMITE PROXIMA ACTIVIDAD"], dayfirst=True, format="mixed", errors="coerce")

    # Año y Mes según Columna B (FECHA) -> para Ventas del Mes / Ventas Cerradas / Ventas Perdidas
    df["MOV_AÑO"] = df["FECHA_MOV_FECHA_DT"].dt.year.astype("Int64").astype(str).replace("<NA>", "")
    df["MOV_MES_NUM"] = df["FECHA_MOV_FECHA_DT"].dt.month
    df["MOV_MES"] = df["MOV_MES_NUM"].map(MESES_MAP).fillna("")

    # Año y Mes según FECHA SOLICITUD (Col L histórico / Col H vendedor) -> fecha de arribo
    df["SOL_AÑO"] = df["FECHA_SOL_DT"].dt.year.astype("Int64").astype(str).replace("<NA>", "")
    df["SOL_MES_NUM"] = df["FECHA_SOL_DT"].dt.month
    df["SOL_MES"] = df["SOL_MES_NUM"].map(MESES_MAP).fillna("")

    df["_LEAD_KEY"] = _construir_lead_key(df)
    return df


def cargar_bases_paso_a_paso(on_progress=None):
    """
    Descarga históricos + hojas de cada vendedor reportando avance paso a paso.
    Se ejecuta únicamente en la pantalla de carga inicial o al presionar 'Actualizar Datos'.
    """
    client = gspread.service_account_from_dict(st.secrets["gcp_service_account"])

    total_hist = len(BASES_HISTORICOS)
    total_as = len(HOJAS_ASESORES)
    total_pasos = total_hist + total_as + 1
    paso = 0
    advertencias = []

    # --- 1. BASES DE HISTÓRICOS ---
    lista_hist = []
    for agencia, cfg in BASES_HISTORICOS.items():
        paso += 1
        if on_progress:
            on_progress(paso / total_pasos, f"📚 Cargando base de históricos: **{agencia}** ({paso}/{total_hist})...")
        try:
            libro = client.open_by_key(cfg["id"])
            try:
                hoja = libro.get_worksheet_by_id(cfg["gid"])
            except Exception:
                hoja = libro.sheet1

            datos = hoja.get_all_values()
            if len(datos) > 2:
                filas = [(f[:27] + [""] * max(0, 27 - len(f))) for f in datos[2:]]
                df_ag = pd.DataFrame(filas, columns=COLUMNAS_HISTORICO)
                df_ag.insert(0, "AGENCIA", agencia)
                df_ag["FUENTE"] = "HISTORICO"
                df_ag["_ORDEN_FILA"] = range(len(df_ag))
                lista_hist.append(df_ag)
        except Exception as e:
            advertencias.append(f"Histórico {agencia}: {e}")

    df_hist = pd.concat(lista_hist, ignore_index=True) if lista_hist else pd.DataFrame()
    if not df_hist.empty:
        df_hist = _preparar_campos_base(df_hist)
        df_hist = df_hist[(df_hist["NOMBRE CLIENTE"] != "") | (df_hist["NOMBRE DEL ASESOR"] != "")].copy()

    # --- 2. HOJAS INDIVIDUALES DE CADA VENDEDOR ---
    lista_asesores = []
    for idx_as, (asesor, cfg) in enumerate(HOJAS_ASESORES.items(), start=1):
        paso += 1
        if on_progress:
            on_progress(paso / total_pasos, f"🧑‍💼 Cargando base de vendedor: **{asesor}** ({idx_as}/{total_as})...")
        try:
            hoja = client.open_by_key(cfg["id"]).sheet1
            datos = hoja.get_all_values()
            if len(datos) <= 2:
                continue

            idx_header = 1
            for i in range(min(10, len(datos))):
                fila_up = [str(c).strip().upper() for c in datos[i]]
                if "NOMBRE CLIENTE" in fila_up and "FECHA SOLICITUD" in fila_up:
                    idx_header = i
                    break

            filas_crudas = datos[idx_header + 1:]
            if not filas_crudas:
                continue

            if idx_header == 1:
                filas = [(f[:23] + [""] * max(0, 23 - len(f))) for f in filas_crudas]
                df_as = pd.DataFrame(filas, columns=COLUMNAS_ASESOR)
            else:
                headers_raw = [str(c).strip().upper() for c in datos[idx_header]]
                df_tmp = pd.DataFrame(filas_crudas, columns=headers_raw)
                df_tmp = df_tmp.loc[:, ~df_tmp.columns.duplicated()]
                df_as = pd.DataFrame()
                for col in COLUMNAS_ASESOR:
                    df_as[col] = df_tmp[col] if col in df_tmp.columns else ""

            df_as = df_as[df_as["NOMBRE CLIENTE"].astype(str).str.strip() != ""].copy()
            if df_as.empty:
                continue

            def _estatus_vivo(r):
                est_p = str(r["ESTATUS PROSPECTO"]).strip().upper()
                p_fil = str(r["PRIMER FILTRO"]).strip().upper()
                f_p1 = str(r["FECHA PRIMER CONTACTO"]).strip()
                if est_p != "":
                    return est_p
                if p_fil != "":
                    return p_fil
                if f_p1 != "":
                    return "PRIMER ACERCAMIENTO"
                return "SIN ATENDER"

            df_as.insert(0, "ESTATUS ACTUAL", df_as.apply(_estatus_vivo, axis=1))
            df_as.insert(0, "HORA", df_as["HORA DE SEGUIMIENTO"].where(df_as["HORA DE SEGUIMIENTO"].str.strip() != "", df_as["HORA PRIMER CONTACTO"]))
            df_as.insert(0, "FECHA", df_as["FECHA DE SEGUIMIENTO"].where(df_as["FECHA DE SEGUIMIENTO"].str.strip() != "", df_as["FECHA PRIMER CONTACTO"]))
            df_as.insert(0, "NOMBRE DEL ASESOR", asesor)
            df_as.insert(0, "AGENCIA", cfg["agencia"])
            df_as["FUENTE"] = "HOJA_ASESOR"
            df_as["_ORDEN_FILA"] = range(len(df_as))
            lista_asesores.append(df_as)
        except Exception as e:
            advertencias.append(f"Hoja {asesor}: {e}")

    df_asesores = pd.concat(lista_asesores, ignore_index=True) if lista_asesores else pd.DataFrame()
    if not df_asesores.empty:
        df_asesores = _preparar_campos_base(df_asesores)

    # --- 3. CONSOLIDACIÓN DE LEADS ÚNICOS (POR FECHA DE ARRIBO: COL L / COL H) ---
    paso += 1
    if on_progress:
        on_progress(1.0, "🧠 Consolidando leads únicos y preparando el tablero...")

    df_unicos = obtener_leads_unicos(df_hist, df_asesores)
    return df_hist, df_asesores, df_unicos, advertencias


def obtener_leads_unicos(df_hist: pd.DataFrame, df_asesores: pd.DataFrame) -> pd.DataFrame:
    """
    Une Históricos + Hojas vivas de asesores en LEADS ÚNICOS (sin duplicados):
    - Llave única: NOMBRE CLIENTE + TELEFONO CLIENTE + CORREO CLIENTE (E,F,G histórico / A,B,C vendedor).
    - Fecha de arribo estricta: FECHA SOLICITUD (Col L histórico / Col H vendedor).
    """
    partes = []
    if not df_hist.empty:
        d1 = df_hist.copy()
        d1["_PRIORIDAD"] = 1
        partes.append(d1)
    if not df_asesores.empty:
        d2 = df_asesores.copy()
        d2["_PRIORIDAD"] = 2
        partes.append(d2)

    if not partes:
        return pd.DataFrame()

    df = pd.concat(partes, ignore_index=True)

    df = df.sort_values(
        by=["_PRIORIDAD", "FECHA_MOV_DT", "_ORDEN_FILA"],
        ascending=[True, True, True],
        na_position="first",
    )

    for c in ["ANUNCIO", "PLATAFORMA", "UNIDAD DE INTERES", "FECHA SOLICITUD", "HORA SOLICITUD"]:
        df[c] = df[c].replace({"": pd.NA, "SIN DATO": pd.NA, "SIN ANUNCIO": pd.NA})

    df_unicos = df.groupby("_LEAD_KEY", sort=False, as_index=False).last()

    df_unicos["PLATAFORMA"] = df_unicos["PLATAFORMA"].fillna("SIN DATO")
    df_unicos["UNIDAD DE INTERES"] = df_unicos["UNIDAD DE INTERES"].fillna("SIN DATO")
    df_unicos["ANUNCIO"] = df_unicos["ANUNCIO"].fillna("SIN ANUNCIO")
    df_unicos["FECHA SOLICITUD"] = df_unicos["FECHA SOLICITUD"].fillna("")
    df_unicos["HORA SOLICITUD"] = df_unicos["HORA SOLICITUD"].fillna("")

    # Fecha estricta de llegada del lead (Col L histórico / Col H vendedor)
    df_unicos["FECHA_SOL_DT"] = pd.to_datetime(
        df_unicos["FECHA SOLICITUD"], dayfirst=True, format="mixed", errors="coerce"
    )
    df_unicos = df_unicos.dropna(subset=["FECHA_SOL_DT"]).copy()

    df_unicos["AÑO"] = df_unicos["FECHA_SOL_DT"].dt.year.astype(int).astype(str)
    df_unicos["MES_NUM"] = df_unicos["FECHA_SOL_DT"].dt.month.astype(int)
    df_unicos["MES"] = df_unicos["MES_NUM"].map(MESES_MAP)
    df_unicos["PERIODO_ORDEN"] = df_unicos["FECHA_SOL_DT"].dt.strftime("%Y-%m")
    df_unicos["PERIODO_LABEL"] = (
        df_unicos["MES_NUM"].map(MESES_CORTO) + " " + df_unicos["AÑO"]
    )

    return df_unicos
