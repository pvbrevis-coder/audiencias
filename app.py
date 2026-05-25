import pandas as pd
from datetime import datetime
import unicodedata
import numpy as np


def calcular_duracion_minutos(bloque):
    if not isinstance(bloque, str) or '-' not in bloque or len(bloque) < 11:
        return None
    try:
        inicio_str, fin_str = bloque.split('-')
        fmt = "%H:%M"
        inicio = datetime.strptime(inicio_str.strip(), fmt)
        fin = datetime.strptime(fin_str.strip(), fmt)
        return int((fin - inicio).seconds / 60)
    except Exception:
        return None


def limpiar_nombre_columna(nombre):
    if not isinstance(nombre, str):
        return nombre
    nombre_limpio = nombre.strip().replace('\n', '')
    nombre_limpio = ''.join(
        c for c in unicodedata.normalize('NFKD', nombre_limpio)
        if not unicodedata.combining(c)
    )
    return nombre_limpio


def normalizar_hora_serie(s):
    """Normaliza una Serie de horas a HH:MM. Invalidos quedan como NaN."""
    s = s.astype(str).str.strip().str[:5]
    s = s.str.replace(r"^(\d):(\d{2})$", r"0\1:\2", regex=True)
    valido = s.str.match(r"^\d{2}:\d{2}$", na=False)
    s = s.where(valido, other=np.nan)
    return s


TIME_START = "08:00"
TIME_END = "15:00"
KEY_COLS = ["FEC_AUD", "HORA_INICIO", "HORA_FIN", "SALA"]


def validar_registros(df):
    """
    Validacion vectorizada. Mismas reglas que la app Streamlit.
    Retorna (df_validos, df_descartados con MOTIVO_DESCARTE).
    """
    n = len(df)
    # Acumular motivos por fila
    motivos = pd.Series([""] * n, index=df.index)

    # --- Regla 1: Nulos o vacios en columnas clave ---
    for col in KEY_COLS:
        if col in df.columns:
            mask = df[col].isna() | (df[col].astype(str).str.strip() == "")
            motivos = motivos.where(
                ~mask,
                motivos + f"Nulo/vacio en {col} | "
            )

    # --- Regla 2: FEC_AUD no parseable ---
    if "FEC_AUD" in df.columns:
        fec = pd.to_datetime(df["FEC_AUD"], format="%d-%m-%Y", errors="coerce")
        mask_nat = fec.isna()
        if mask_nat.any():
            fec2 = pd.to_datetime(
                df.loc[mask_nat, "FEC_AUD"], dayfirst=True, errors="coerce"
            )
            fec[mask_nat] = fec2
            mask_nat = fec.isna()
        # Solo marcar si no fue ya marcado por regla 1
        mask_nueva = mask_nat & ~motivos.str.contains("FEC_AUD", na=False)
        motivos = motivos.where(
            ~mask_nueva,
            motivos + "FEC_AUD no es fecha valida | "
        )

    # --- Normalizar horas para reglas 3-5 ---
    hi_norm = normalizar_hora_serie(df["HORA_INICIO"]) if "HORA_INICIO" in df.columns else pd.Series(dtype=str)
    hf_norm = normalizar_hora_serie(df["HORA_FIN"]) if "HORA_FIN" in df.columns else pd.Series(dtype=str)

    # --- Regla 3: Formato de hora invalido ---
    if "HORA_INICIO" in df.columns:
        mask = hi_norm.isna() & ~motivos.str.contains("HORA_INICIO", na=False)
        motivos = motivos.where(~mask, motivos + "Formato invalido HORA_INICIO | ")
    if "HORA_FIN" in df.columns:
        mask = hf_norm.isna() & ~motivos.str.contains("HORA_FIN", na=False)
        motivos = motivos.where(~mask, motivos + "Formato invalido HORA_FIN | ")

    # --- Regla 4: HORA_INICIO > HORA_FIN (invertida, no incluye iguales) ---
    if "HORA_INICIO" in df.columns and "HORA_FIN" in df.columns:
        ambas_ok = hi_norm.notna() & hf_norm.notna()
        mask = ambas_ok & (hi_norm > hf_norm)
        motivos = motivos.where(
            ~mask,
            motivos + "HORA_INICIO > HORA_FIN (duracion negativa) | "
        )

    # --- Regla 5: Fuera de ventana (solo HORA_FIN <= 08:00) ---
    if "HORA_INICIO" in df.columns and "HORA_FIN" in df.columns:
        ambas_ok = hi_norm.notna() & hf_norm.notna() & (hi_norm <= hf_norm)
        mask_hf = ambas_ok & (hf_norm <= TIME_START)
        motivos = motivos.where(
            ~mask_hf,
            motivos + f"HORA_FIN <= {TIME_START} (fuera de ventana) | "
        )

    # Limpiar separador final
    motivos = motivos.str.rstrip(" | ")

    # Separar
    tiene_motivo = motivos != ""
    df_desc = df[tiene_motivo].copy()
    df_desc["MOTIVO_DESCARTE"] = motivos[tiene_motivo]
    df_validos = df[~tiene_motivo].copy()

    return df_validos, df_desc


def progreso(paso, total_pasos, descripcion):
    """Barra de progreso simple en consola."""
    import sys
    pct = int(paso / total_pasos * 100)
    lleno = int(30 * paso / total_pasos)
    barra = "=" * lleno + "-" * (30 - lleno)
    sys.stdout.write(f"\r[{barra}] {pct:3d}%  {descripcion:<40}")
    sys.stdout.flush()
    if paso == total_pasos:
        print()


def procesar_archivo():
    # 1. Solicitar nombre del archivo de entrada
    import os
    archivo = input("Nombre del archivo de entrada (ej: base_00.xlsx): ").strip()
    if not archivo:
        print("No se ingreso nombre de archivo.")
        return
    if not os.path.isfile(archivo):
        print(f"Archivo no encontrado: {archivo}")
        return

    PASOS = 7
    print()

    progreso(1, PASOS, "Leyendo archivo...")
    ext = os.path.splitext(archivo)[1].lower()
    if ext in ('.xlsx', '.xls'):
        df = pd.read_excel(archivo)
    elif ext == '.csv':
        df = pd.read_csv(archivo, sep=';', encoding='utf-8-sig', dtype=str)
    else:
        print(f"\nFormato no soportado: {ext} (usar .xlsx o .csv)")
        return

    progreso(2, PASOS, "Limpiando columnas...")
    df.columns = [limpiar_nombre_columna(col) for col in df.columns]
    df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)

    progreso(3, PASOS, "Formateando fechas...")
    columnas_fecha = ['FEC_ING_CAUS', 'FEC_PROGRAM_AUD', 'FEC_AUD']
    for col in columnas_fecha:
        col_real = next((c for c in df.columns if col in c), None)
        if col_real:
            df[col_real] = pd.to_datetime(
                df[col_real], format="mixed", dayfirst=True, errors='coerce'
            )
            df[col_real] = df[col_real].dt.strftime('%d-%m-%Y')

    progreso(4, PASOS, "Calculando duraciones...")
    if 'BLOQUE' in df.columns:
        df['DURACION_PROG'] = df['BLOQUE'].apply(calcular_duracion_minutos)
    if 'TRIBUNAL' not in df.columns:
        df['TRIBUNAL'] = ''

    progreso(5, PASOS, "Validando registros...")
    df_validos, df_descartados = validar_registros(df)

    progreso(6, PASOS, "Exportando base_work.csv...")
    df_validos.to_csv('base_work.csv', index=False, sep=';', encoding='utf-8')

    progreso(7, PASOS, "Exportando base_descartados.csv...")
    df_descartados.to_csv('base_descartados.csv', index=False, sep=';', encoding='utf-8')

    # 9. Resumen
    print()
    total = len(df)
    validos = len(df_validos)
    desc = len(df_descartados)
    print(f"Total registros:       {total:,}")
    print(f"Registros validos:     {validos:,} ({round(validos/total*100, 1)}%)")
    print(f"Registros descartados: {desc:,} ({round(desc/total*100, 1)}%)")
    print()

    if not df_descartados.empty:
        motivos = df_descartados["MOTIVO_DESCARTE"].str.split(r" \| ").explode()
        conteo = motivos.str.strip().value_counts()
        print("Detalle de motivos:")
        for r, c in conteo.items():
            print(f"  {r}: {c:,}")

    print()
    print(f"Archivos generados:")
    print(f"  base_work.csv         ({validos:,} registros)")
    print(f"  base_descartados.csv  ({desc:,} registros)")


if __name__ == "__main__":
    procesar_archivo()