import streamlit as st
import pandas as pd
import numpy as np
import json
import re
from datetime import datetime, timedelta

# ─── CONFIGURACIÓN DE LA PÁGINA ───────────────────────────────────────────────
st.set_page_config(page_title="Uso de Salas", layout="wide")

ANALYSIS_COLS = [
    "TRIBUNAL", "SALA", "FEC_AUD", "HORA_INICIO", "HORA_FIN",
    "TIPO_AUDIENCIA", "TIP_CAUSA", "ESTADO",
    "HORA_INI_PROG", "HORA_FIN_PROG",
]
KEY_COLS = ["FEC_AUD", "HORA_INICIO", "HORA_FIN", "SALA"]
TIME_START, TIME_END = "08:00", "15:01"
BLOCK_MIN = 1

# ─── PALETA CROMÁTICA CONTINUA ────────────────────────────────────────────────
C_DARK   = "#023e8a"
C_ACCENT = "#0466c8"
C_MID    = "#4895d2"
C_SOFT   = "#7bb3e0"
C_BORDER = "#B8D4EE"
C_PALE   = "#EBF3FF"
C_MUTED  = "#5580a8"
C_TEXT   = "#1b2a4a"

# Paleta de alto contraste para la leyenda del gráfico de dispersión
PALETTE_SCATTER = ['#023e8a', '#fb8500', '#2a9d8f', '#e76f51', '#e01e37', '#7209b7', '#4cc9f0', '#00f5d4']

def generate_slots():
    slots = []
    t = datetime.strptime(TIME_START, "%H:%M")
    end = datetime.strptime(TIME_END, "%H:%M")
    while t < end:
        slots.append(t.strftime("%H:%M"))
        t += timedelta(minutes=BLOCK_MIN)
    return slots

TIME_SLOTS = generate_slots()
N_SLOTS = len(TIME_SLOTS)

def natural_sort_key(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s)]

def fmt_int(n):
    return f"{int(n):,}".replace(",", ".")

def fmt_float(f):
    return f"{float(f):.1f}".replace(".", ",")

if "filter_reset_counter" not in st.session_state:
    st.session_state["filter_reset_counter"] = 0

# ─── ESTILOS CSS UNIFICADOS ───────────────────────────────────────────────────
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    html, body, [class*="st-"], .main-title, .section-title {{ 
        font-family: 'Inter', sans-serif !important; 
    }}
    [data-testid="stIconMaterial"], .stIconMaterial,
    [data-testid="collapsedControl"] * {{ font-family: 'Material Symbols Rounded' !important; }}

    [data-testid="stSidebar"] {{ background: {C_PALE} !important; border-right: 1px solid {C_BORDER} !important; }}
    
    /* Título 'Filtros' en fuente Inter y opciones de Dropdown ajustadas al tamaño del label */
    [data-testid="stSidebar"] h3 {{
        font-family: 'Inter', sans-serif !important;
        font-weight: 700 !important;
        color: {C_DARK} !important;
    }}
    [data-testid="stSidebar"] label {{ color: {C_DARK} !important; font-size: 0.85rem !important; }}
    
    div[data-baseweb="select"] span {{ font-size: 0.85rem !important; }}
    li[role="option"] {{ font-size: 0.85rem !important; font-family: 'Inter', sans-serif !important; }}

    /* Configuración de color institucional azul para los Sliders nativos de Streamlit */
    div.stSlider div[data-baseweb="slider"] div {{ border-color: {C_ACCENT} !important; }}
    div.stSlider div[data-baseweb="slider"] div[style*="background"] {{ background-color: {C_ACCENT} !important; }}
    div.stSlider div[data-baseweb="slider"] div[role="slider"] {{
        background-color: {C_ACCENT} !important; border-color: white !important;
        box-shadow: 0 0 4px rgba(4,102,200,0.4) !important;
    }}
    div.stSlider [data-testid="stTickBar"] > div {{ background-color: rgba(4,102,200,0.2) !important; }}

    div[data-baseweb="select"] > div {{ border-color: {C_BORDER} !important; }}
    div[data-baseweb="select"] > div:hover {{ border-color: {C_ACCENT} !important; }}
    span[data-baseweb="tag"] {{ background-color: {C_ACCENT} !important; border: 1px solid {C_BORDER} !important; color: white !important; }}
    span[data-baseweb="tag"] span {{ color: white !important; }}
    span[data-baseweb="tag"] svg {{ fill: white !important; }}

    .stButton > button {{ background-color: {C_PALE} !important; border: 1px solid {C_BORDER} !important; color: {C_DARK} !important; }}
    .stButton > button:hover {{ background-color: {C_BORDER} !important; border-color: {C_ACCENT} !important; }}

    div[data-testid="stFileUploader"] {{ max-width: 600px; margin: auto; }}
    div[data-testid="stFileUploaderDropzone"] {{ border-color: {C_BORDER} !important; background-color: {C_PALE} !important; }}
    div[data-testid="stFileUploaderDropzone"]:hover {{ border-color: {C_ACCENT} !important; }}

    div[data-testid="stExpander"] > details {{ border: 1px solid {C_BORDER} !important; border-radius: 8px; }}
    div[data-testid="stExpander"] > details > summary {{ color: {C_DARK} !important; font-weight: 500; }}
    div[data-testid="stExpander"] > details > summary:hover {{ color: {C_ACCENT} !important; }}

    button[data-baseweb="tab"] {{ color: {C_MUTED} !important; font-weight: 500; }}
    button[data-baseweb="tab"][aria-selected="true"] {{ color: {C_DARK} !important; font-weight: 700; }}
    div[data-baseweb="tab-highlight"] {{ background-color: {C_ACCENT} !important; }}

    header[data-testid="stHeader"] {{ height: 2rem !important; min-height: 2rem !important; }}
    .block-container {{ padding-top: 1rem !important; }}

    .main-title {{ font-size: 2.00rem !important; font-weight: 700 !important; color: {C_DARK} !important; margin: 0 0 4px 0; line-height: 1.2; }}
    .sub-title {{ font-size: 1.05rem; font-weight: 500; color: {C_MID}; margin: 0 0 12px 0; }}
    .section-title {{ font-size: 1.1rem; font-weight: 600; color: {C_DARK}; margin: 16px 0 8px 0; }}

    .metric-card {{ background: {C_PALE}; border-radius: 8px; padding: 10px 16px; border-left: 4px solid {C_ACCENT}; }}
    .metric-label {{ font-size: 0.72rem; color: {C_MUTED}; text-transform: uppercase; letter-spacing: 0.5px; font-weight: 600; }}
    .metric-value {{ font-size: 1.3rem; font-weight: 700; color: {C_DARK}; }}
    .note-card {{ background: {C_PALE}; border-radius: 8px; padding: 10px 16px; border-left: 4px solid {C_MID}; margin-top: 8px; }}
    .discard-card {{ background: rgba(2,62,138,0.04); border-radius: 8px; padding: 10px 16px; border-left: 4px solid {C_MUTED}; margin-top: 8px; }}

    .custom-table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; color: {C_TEXT}; }}
    .custom-table th {{ background-color: {C_PALE}; text-align: left; padding: 10px; border-bottom: 2px solid {C_ACCENT}; color: {C_DARK}; font-weight: 600; cursor: help; }}
    .custom-table td {{ padding: 10px; border-bottom: 1px solid {C_BORDER}; }}
    .custom-table th:nth-child(n+2), .custom-table td:nth-child(n+2) {{ text-align: right; }}
    .custom-table tr:last-child {{ font-weight: 700; background-color: {C_PALE} !important; border-top: 2px solid {C_ACCENT} !important; }}
    .custom-table tr:hover:not(:last-child) {{ background-color: rgba(4,102,200,0.04); }}

    hr {{ border: none; border-top: 1px solid {C_BORDER}; }}
    .stDataFrame, .stDataFrame * {{ font-family: 'Inter', sans-serif !important; }}

    @media (prefers-color-scheme: dark) {{
        .main-title {{ color: {C_PALE} !important; }}
    }}
</style>
""", unsafe_allow_html=True)


# ─── HELPERS ANALÍTICOS DE VALIDACIÓN ─────────────────────────────────────────
@st.cache_data
def load_csv(file) -> tuple:
    for enc in ("utf-8-sig", "latin-1", "cp1252"):
        try:
            file.seek(0)
            df = pd.read_csv(file, sep=";", encoding=enc, dtype=str)
            break
        except Exception: continue
    else: return None, "No se pudo leer el archivo CSV."
    df.columns = df.columns.str.strip()
    missing = [c for c in ANALYSIS_COLS if c not in df.columns]
    if missing: return None, f"Columnas faltantes: {', '.join(missing)}"
    return df, ""

def normalize_time(s: pd.Series) -> pd.Series:
    return s.str.strip().str.replace(r"^(\d):(\d{2})$", r"0\1:\2", regex=True).str[:5]

def clean_data(df: pd.DataFrame) -> tuple:
    total = len(df)
    for col in ["SALA", "HORA_INICIO", "HORA_FIN", "TRIBUNAL"]:
        if col in df.columns: df[col] = df[col].str.strip()
    reasons = {}
    mask_null = df[KEY_COLS].isnull().any(axis=1) | (df[KEY_COLS] == "").any(axis=1)
    reasons["Nulo o vacío en columna clave"] = int(mask_null.sum())
    df = df[~mask_null].copy()

    df["FEC_AUD"] = pd.to_datetime(df["FEC_AUD"], format="%d-%m-%Y", errors="coerce")
    mask_nat = df["FEC_AUD"].isna()
    if mask_nat.any():
        df.loc[mask_nat, "FEC_AUD"] = pd.to_datetime(df.loc[mask_nat, "FEC_AUD"], dayfirst=True, errors="coerce")
        mask_nat = df["FEC_AUD"].isna()
    reasons["Fecha de audiencia inválida"] = int(mask_nat.sum())
    df = df[~mask_nat].copy()

    df["HORA_INICIO"] = normalize_time(df["HORA_INICIO"])
    df["HORA_FIN"] = normalize_time(df["HORA_FIN"])
    valid_time = r"^\d{2}:\d{2}$"
    mask_bad = ~(df["HORA_INICIO"].str.match(valid_time, na=False) & df["HORA_FIN"].str.match(valid_time, na=False))
    reasons["Formato de hora inválido"] = int(mask_bad.sum())
    df = df[~mask_bad].copy()

    mask_inv = df["HORA_INICIO"] > df["HORA_FIN"]
    reasons["Hora de inicio mayor a hora de fin"] = int(mask_inv.sum())
    df = df[~mask_inv].copy()

    for col in ["DURACION", "DURACION_PROG"]:
        if col in df.columns: df[col] = pd.to_numeric(df[col], errors="coerce")

    # Normalizar horas programadas (no descartan, solo se limpian)
    for col in ["HORA_INI_PROG", "HORA_FIN_PROG"]:
        if col in df.columns:
            df[col] = normalize_time(df[col])

    reasons = {k: v for k, v in reasons.items() if v > 0}
    return df, total, sum(reasons.values()), reasons


# ─── AGGREGATED HEATMAP COMPUTATION (RESOLUCIÓN 1 MINUTO) ────────────────────
def compute_aggregated(df_filtered: pd.DataFrame, salas: list, n_days: int):
    grid, counts_grid, sala_avg = {}, {}, {}
    for sala in salas:
        df_s = df_filtered[df_filtered["SALA"] == sala]
        counts = np.zeros(N_SLOTS, dtype=np.float64)
        if not df_s.empty and n_days > 0:
            h_s = df_s["HORA_INICIO"].str[:2].astype(int).values
            m_s = df_s["HORA_INICIO"].str[3:5].astype(int).values
            min_s = (h_s * 60 + m_s) - 8 * 60
            h_e = df_s["HORA_FIN"].str[:2].astype(int).values
            m_e = df_s["HORA_FIN"].str[3:5].astype(int).values
            min_e = (h_e * 60 + m_e) - 8 * 60
            min_e = np.where(min_s == min_e, min_e + 1, min_e)
            i_starts = min_s.clip(0, N_SLOTS)
            i_ends = min_e.clip(0, N_SLOTS)
            day_dates = df_s["FEC_AUD"].dt.date.values
            slot_days = [set() for _ in range(N_SLOTS)]
            for s, e, d in zip(i_starts, i_ends, day_dates):
                for i in range(s, e): slot_days[i].add(d)
            counts = np.array([len(sd) for sd in slot_days], dtype=np.float64)
        pct = (counts / n_days * 100) if n_days > 0 else counts
        grid[sala] = np.round(pct, 1)
        counts_grid[sala] = counts.astype(int).tolist()
        sala_avg[sala] = round(float(pct.mean()), 1)
    global_avg = round(float(np.mean(list(sala_avg.values()))), 1) if sala_avg else 0.0
    return grid, counts_grid, sala_avg, global_avg


def build_heatmap_html(grid, counts_grid, salas, sala_avg, global_avg, n_days, chart_id="hm", title=None):
    data, all_vals = [], []
    for x, sala in enumerate(salas):
        pct_arr = grid[sala]
        cnt_arr = counts_grid[sala]
        for y in range(N_SLOTS):
            v = float(pct_arr[y])
            data.append([x, y, v, int(cnt_arr[y])])
            all_vals.append(v)

    max_val = max(all_vals) if all_vals else 1.0
    if max_val <= 0: max_val = 1.0

    y_labels = [s if i % 30 == 0 else "" for i, s in enumerate(TIME_SLOTS)]
    sala_labels = [s.replace("Sala ", "Sala\n") if len(s) > 10 else s for s in salas]

    global_avg_str = fmt_float(global_avg)
    n_days_str = fmt_int(n_days)

    n_salas = len(salas)
    col_w = max(70, min(140, 1050 // max(n_salas, 1)))
    chart_w = col_w * n_salas + 140
    chart_h = 480 
    g_top = 75 if title else 65

    title_block = ""
    if title:
        safe_title = title.replace("'", "\\'")
        title_block = f"""title: {{ text: '{safe_title}', left: 'center', top: 6, textStyle: {{ fontSize: 13, fontWeight: 600, fontFamily: 'Inter, sans-serif', color: '{C_DARK}' }} }},"""

    html_content = f"""
<div id="{chart_id}" style="width:100%;max-width:{chart_w}px;height:{chart_h}px;margin:0 auto 12px auto;"></div>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<script>
(function() {{
  var dom = document.getElementById('{chart_id}');
  if (!dom) return;
  var chart = echarts.init(dom);
  var slots = {json.dumps(TIME_SLOTS)};
  var xLabels = {json.dumps(sala_labels)};
  var salaNames = {json.dumps(salas)};
  var yLabels = {json.dumps(y_labels)};
  var rawData = {json.dumps(data)};
  var salaAvg = {json.dumps({str(i): sala_avg[s] for i, s in enumerate(salas)})};
  function fmt(v) {{ return v.toFixed(1).replace('.', ','); }}
  var option = {{
    {title_block}
    tooltip: {{
      backgroundColor: 'rgba(255,255,255,0.98)', borderColor: '{C_ACCENT}',
      textStyle: {{ color: '{C_TEXT}', fontFamily: 'Inter, sans-serif' }},
      position: function(pos,p,d,r,size) {{
        var l = pos[0]+15;
        if (l + size.contentSize[0] > size.viewSize[0]) l = pos[0] - size.contentSize[0] - 15;
        return [l, pos[1]-20];
      }},
      formatter: function(p) {{
        if (!p.data || p.data.length < 4) return '';
        var x=p.data[0], y=p.data[1], v=p.data[2], c=p.data[3];
        var sala=salaNames[x], slot=slots[y];
        var avg = salaAvg[String(x)] || 0;
        return '<div style="font-family:Inter,sans-serif;font-size:13px;line-height:1.7">' +
          '<b>'+sala+'</b><br/>Hora: <b>'+slot+'</b><br/>' +
          'Uso minuto: <b>'+fmt(v)+'%</b><br/>Audiencias: '+c+'/{n_days_str}<br/>' +
          '<hr style="margin:4px 0;border-color:{C_BORDER}"/>' +
          'Promedio SALA: <b>'+fmt(avg)+'%</b><br/>' +
          'Promedio TRIBUNAL: <b>{global_avg_str}%</b><br/>' +
          '<span style="color:{C_MUTED}">({n_days_str} días en rango)</span></div>';
      }}
    }},
    grid: {{ top: {g_top}, bottom: 50, left: 60, right: 20 }},
    xAxis: {{
      type: 'category', data: xLabels, position: 'top', z: 10,
      splitArea: {{ show: false }},
      splitLine: {{ show: true, lineStyle: {{ color: '#ffffff', width: 6 }} }},
      axisLabel: {{ fontSize: 11, fontWeight: 700, fontFamily: 'Inter, sans-serif', color: '{C_DARK}', interval: 0, rotate: 0 }},
      axisTick: {{ show: false }}, axisLine: {{ show: false }}
    }},
    yAxis: {{
      type: 'category', data: yLabels, inverse: true,
      axisLabel: {{ fontSize: 10, fontFamily: 'Inter, sans-serif', color: '{C_MUTED}', interval: 0 }},
      axisTick: {{ show: false }}, axisLine: {{ show: false }}, splitArea: {{ show: false }}
    }},
    visualMap: {{
      min: 0, max: {max_val}, dimension: 2,
      calculable: true, /* RESTAURADO: Permite el filtrado de datos mediante el slider */
      orient: 'horizontal', left: 'center', bottom: 0,
      itemWidth: 13, itemHeight: 140,
      text: ['Max ' + fmt({max_val}) + '%', '0%'],
      textStyle: {{ fontSize: 10, fontFamily: 'Inter, sans-serif', color: '{C_MUTED}' }},
      inRange: {{ color: ['#FFFFFF', '{C_BORDER}', '{C_MID}', '{C_ACCENT}', '{C_DARK}'] }}
    }},
    series: [{{
      type: 'heatmap', data: rawData,
      itemStyle: {{ borderColor: 'transparent', borderWidth: 0 }}
    }}]
  }};
  chart.setOption(option);
  window.addEventListener('resize', function() {{ chart.resize(); }});
}})();
</script>
"""
    return html_content, chart_h


def build_scatter_html(df_eff, chart_id="scatter_eff"):
    tipos = sorted(df_eff["TIPO_AUDIENCIA"].dropna().unique())
    series = []
    for i, tipo in enumerate(tipos):
        sub = df_eff[df_eff["TIPO_AUDIENCIA"] == tipo]
        pts = sub[["DURACION_PROG", "DURACION"]].dropna().values.tolist()
        if not pts: continue
        series.append({
            "name": tipo, "type": "scatter",
            "data": [[round(p, 1), round(r, 1)] for p, r in pts],
            "symbolSize": 6,
            "itemStyle": {"color": PALETTE_SCATTER[i % len(PALETTE_SCATTER)], "opacity": 0.75}
        })

    max_dur = max(df_eff["DURACION_PROG"].max() if not df_eff["DURACION_PROG"].isna().all() else 60,
                  df_eff["DURACION"].max() if not df_eff["DURACION"].isna().all() else 60)
    max_axis = min(float(np.ceil(max_dur / 30) * 30), 300)

    all_series = [{"type": "line", "data": [[0, 0], [max_axis, max_axis]], "symbol": "none", "lineStyle": {"color": "#bbb", "type": "dashed", "width": 1.5}, "tooltip": {"show": False}}] + series

    return f"""
<div id="{chart_id}" style="width:100%;max-width:1050px;height:450px;margin:0 auto;"></div>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<script>
(function() {{
  var dom = document.getElementById('{chart_id}');
  if (!dom) return;
  var chart = echarts.init(dom);
  var option = {{
    tooltip: {{
      backgroundColor: 'rgba(255,255,255,0.98)', borderColor: '{C_ACCENT}',
      textStyle: {{ color: '{C_TEXT}', fontFamily: 'Inter, sans-serif', fontSize: 12 }},
      formatter: function(p) {{
        if (!p.data || p.seriesType !== 'scatter') return '';
        return '<b>'+p.seriesName+'</b><br/>Programado: '+p.data[0]+' min<br/>Real: '+p.data[1]+' min';
      }}
    }},
    legend: {{ 
      type: 'scroll', orient: 'vertical', right: 10, top: 'center', bottom: 20,
      textStyle: {{ fontFamily: 'Inter, sans-serif', fontSize: 11, color: '{C_TEXT}' }} 
    }},
    grid: {{ top: 40, bottom: 50, left: 60, right: 320 }},
    xAxis: {{
      name: 'Duración programada (min)', nameLocation: 'middle', nameGap: 28,
      nameTextStyle: {{ fontFamily: 'Inter, sans-serif', fontSize: 12, color: '{C_MUTED}' }},
      type: 'value', min: 0, max: {max_axis}, 
      interval: 30,
      axisLabel: {{ fontFamily: 'Inter, sans-serif', color: '{C_MUTED}' }}
    }},
    yAxis: {{
      name: 'Duración real (min)', nameLocation: 'middle', nameGap: 38,
      nameTextStyle: {{ fontFamily: 'Inter, sans-serif', fontSize: 12, color: '{C_MUTED}' }},
      type: 'value', min: 0, max: {max_axis}, 
      interval: 30,
      axisLabel: {{ fontFamily: 'Inter, sans-serif', color: '{C_MUTED}' }}
    }},
    series: {json.dumps(all_series)}
  }};
  chart.setOption(option);
  window.addEventListener('resize', function() {{ chart.resize(); }});
}})();
</script>
"""

HORA_CIERRE = "14:00"
HORA_CIERRE_MINS = 14 * 60

MESES_ES = {1:"ene",2:"feb",3:"mar",4:"abr",5:"may",6:"jun",
            7:"jul",8:"ago",9:"sep",10:"oct",11:"nov",12:"dic"}

def build_daily_heatmap_html(df_sala, sala_name, dates, chart_id="hm_daily"):
    """Heatmap diario: X=fechas, Y=minutos 08:00-15:01. Una sala."""
    n_dates = len(dates)

    show_daily = n_dates <= 30
    x_labels = []
    for i, d in enumerate(dates):
        lbl = f"{d.day:02d}-{MESES_ES[d.month]}"
        x_labels.append(lbl if (show_daily or i % 7 == 0) else "")

    y_labels = [s if i % 30 == 0 else "" for i, s in enumerate(TIME_SLOTS)]

    data = []
    date_stats = {}

    for di, date_val in enumerate(dates):
        df_day = df_sala[df_sala["FEC_AUD"].dt.date == date_val]
        occupied = np.zeros(N_SLOTS, dtype=np.int32)

        if not df_day.empty:
            hs = df_day["HORA_INICIO"].str[:2].astype(int).values
            ms = df_day["HORA_INICIO"].str[3:5].astype(int).values
            mins_s = (hs * 60 + ms) - 480
            he = df_day["HORA_FIN"].str[:2].astype(int).values
            me = df_day["HORA_FIN"].str[3:5].astype(int).values
            mins_e = (he * 60 + me) - 480
            mins_e = np.where(mins_s == mins_e, mins_e + 1, mins_e)
            ist = mins_s.clip(0, N_SLOTS)
            ien = mins_e.clip(0, N_SLOTS)
            for s, e in zip(ist, ien):
                occupied[s:e] += 1

            # Hora inicio: min(HORA_INI_PROG) del día para esa sala/tribunal
            if "HORA_INI_PROG" in df_day.columns:
                hi_prog_valid = df_day["HORA_INI_PROG"].dropna()
                hi_prog_valid = hi_prog_valid[hi_prog_valid.str.match(r"^\d{2}:\d{2}$", na=False)]
                if not hi_prog_valid.empty:
                    hora_inicio_min = hi_prog_valid.min()
                else:
                    hora_inicio_min = df_day["HORA_INICIO"].min()
            else:
                hora_inicio_min = df_day["HORA_INICIO"].min()
            hi_mins = int(hora_inicio_min[:2]) * 60 + int(hora_inicio_min[3:5])
            total_min_uso = int((occupied > 0).sum())
            denom = max(HORA_CIERRE_MINS - hi_mins, 1)
            pct = round(total_min_uso / denom * 100, 1)

            date_stats[di] = {"hora_inicio": hora_inicio_min, "min_uso": total_min_uso, "pct": pct}
        else:
            date_stats[di] = None

        for yi in range(N_SLOTS):
            if occupied[yi] > 0:
                data.append([di, yi, int(occupied[yi])])

    max_val = max((d[2] for d in data), default=1)
    if max_val <= 0: max_val = 1

    col_w = max(6, min(25, 1200 // max(n_dates, 1)))
    chart_w = max(col_w * n_dates + 140, 600)
    chart_h = 560

    date_labels_full = [f"{d.day:02d}-{MESES_ES[d.month]}" for d in dates]

    return f"""
<div id="{chart_id}" style="width:100%;height:{chart_h}px;margin:0 0 12px 0;"></div>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
<script>
(function() {{
  var dom = document.getElementById('{chart_id}');
  if (!dom) return;
  var chart = echarts.init(dom);
  var slots = {json.dumps(TIME_SLOTS)};
  var xLabels = {json.dumps(x_labels)};
  var dateLabels = {json.dumps(date_labels_full)};
  var yLabels = {json.dumps(y_labels)};
  var rawData = {json.dumps(data)};
  var dateStats = {json.dumps({str(k): v for k, v in date_stats.items()})};
  var salaName = {json.dumps(sala_name)};
  function fmt(v) {{ return v.toFixed(1).replace('.', ','); }}
  chart.setOption({{
    tooltip: {{
      backgroundColor: 'rgba(255,255,255,0.98)', borderColor: '{C_ACCENT}',
      textStyle: {{ color: '{C_TEXT}', fontFamily: 'Inter, sans-serif' }},
      position: function(pos,p,d,r,size) {{
        var l = pos[0]+15;
        if (l + size.contentSize[0] > size.viewSize[0]) l = pos[0] - size.contentSize[0] - 15;
        return [l, pos[1]-20];
      }},
      formatter: function(p) {{
        if (!p.data || p.data.length < 3) return '';
        var di = p.data[0], yi = p.data[1];
        var dateLabel = dateLabels[di];
        var slot = slots[yi];
        var st = dateStats[String(di)];
        if (!st) return '<b>'+salaName+'</b><br/>'+dateLabel+'<br/>Sin actividad';
        return '<div style="font-family:Inter,sans-serif;font-size:13px;line-height:1.7">' +
          '<b>'+salaName+'</b> — '+dateLabel+'<br/>' +
          'Hora: <b>'+slot+'</b><br/>' +
          '<hr style="margin:4px 0;border-color:{C_BORDER}"/>' +
          'Hora inicio: <b>'+st.hora_inicio+'</b><br/>' +
          'Hora cierre: <b>{HORA_CIERRE}</b><br/>' +
          'Uso del día: <b>'+fmt(st.pct)+'%</b> ('+st.min_uso+' min)' +
          '</div>';
      }}
    }},
    grid: {{ top: 90, bottom: 50, left: 60, right: 20 }},
    xAxis: {{
      type: 'category', data: xLabels, position: 'top',
      axisLabel: {{ fontSize: 9, fontFamily: 'Inter, sans-serif', color: '{C_DARK}', interval: 0, rotate: 90 }},
      axisTick: {{ show: false }}, axisLine: {{ show: false }}, splitLine: {{ show: false }}
    }},
    yAxis: {{
      type: 'category', data: yLabels, inverse: true,
      axisLabel: {{ fontSize: 10, fontFamily: 'Inter, sans-serif', color: '{C_MUTED}', interval: 0 }},
      axisTick: {{ show: false }}, axisLine: {{ show: false }}, splitArea: {{ show: false }}
    }},
    visualMap: {{
      min: 0, max: {max_val}, dimension: 2,
      calculable: true, orient: 'horizontal', left: 'center', bottom: 0,
      itemWidth: 13, itemHeight: 140,
      text: ['Ocupado', 'Libre'],
      textStyle: {{ fontSize: 10, fontFamily: 'Inter, sans-serif', color: '{C_MUTED}' }},
      inRange: {{ color: ['#FFFFFF', '{C_BORDER}', '{C_MID}', '{C_ACCENT}', '{C_DARK}'] }}
    }},
    series: [{{
      type: 'heatmap', data: rawData,
      itemStyle: {{ borderColor: 'transparent', borderWidth: 0 }}
    }}]
  }});
  window.addEventListener('resize', function() {{ chart.resize(); }});
}})();
</script>
""", chart_h


# ─── CORE APP MAIN ────────────────────────────────────────────────────────────
def main():
    st.markdown('<h1 class="main-title">Uso de Salas: Análisis de Ocupación</h1>', unsafe_allow_html=True)

    if "df" not in st.session_state:
        st.markdown("---")
        uploaded = st.file_uploader("Cargar archivo CSV (delimitador ;)", type=["csv"])
        if uploaded is None:
            st.info("Sube un archivo CSV con las columnas requeridas para comenzar.")
            st.markdown(f"**Columnas mínimas:** `{'` | `'.join(ANALYSIS_COLS)}`")
            return
        df, err = load_csv(uploaded)
        if err: st.error(err); return
        df, total, nulls, reasons = clean_data(df)
        if df.empty: st.error("No quedan registros válidos tras el filtro inicial."); return
        st.session_state.update(df=df, total_records=total, null_records=nulls, discard_reasons=reasons)
        st.rerun()

    df = st.session_state["df"]
    total_records = st.session_state["total_records"]
    null_records = st.session_state["null_records"]
    discard_reasons = st.session_state.get("discard_reasons", {})

    # ── SIDEBAR CONTROLES ─────────────────────────────────────────────────────
    st.sidebar.markdown("### Filtros")
    
    tribunales = sorted(df["TRIBUNAL"].dropna().unique())
    tribunal_sel = st.sidebar.selectbox("Tribunal", tribunales, key=f"trib_{st.session_state['filter_reset_counter']}")
    df_trib = df[df["TRIBUNAL"] == tribunal_sel].copy()

    st.markdown(f'<p class="sub-title">{tribunal_sel}</p>', unsafe_allow_html=True)

    min_d, max_d = df_trib["FEC_AUD"].min().date(), df_trib["FEC_AUD"].max().date()
    col_d1, col_d2 = st.sidebar.columns(2)
    with col_d1:
        d_start = st.date_input("Fecha inicio", value=min_d, min_value=min_d, max_value=max_d, format="DD/MM/YYYY", key=f"d_start_{st.session_state['filter_reset_counter']}")
    with col_d2:
        d_end = st.date_input("Fecha fin", value=max_d, min_value=min_d, max_value=max_d, format="DD/MM/YYYY", key=f"d_end_{st.session_state['filter_reset_counter']}")
    if d_start > d_end:
        d_start, d_end = d_end, d_start
    df_trib = df_trib[(df_trib["FEC_AUD"].dt.date >= d_start) & (df_trib["FEC_AUD"].dt.date <= d_end)]

    # Se agregan los filtros de Tipo Audiencia y Tipo Causa requeridos
    tipos_disp_sidebar = sorted(df_trib["TIPO_AUDIENCIA"].dropna().unique())
    tipos_sel_sidebar = st.sidebar.multiselect("Tipo Audiencia", options=tipos_disp_sidebar, default=[], placeholder="Seleccionar tipos de audiencia", key=f"tipo_aud_{st.session_state['filter_reset_counter']}")
    if tipos_sel_sidebar:
        df_trib = df_trib[df_trib["TIPO_AUDIENCIA"].isin(tipos_sel_sidebar)]

    if "TIP_CAUSA" in df_trib.columns:
        tipos_causa_disp = sorted(df_trib["TIP_CAUSA"].dropna().unique())
        tipos_causa_sel = st.sidebar.multiselect("Tipo Causa", options=tipos_causa_disp, default=[], placeholder="Seleccionar tipos de causa", key=f"tipo_cau_{st.session_state['filter_reset_counter']}")
        if tipos_causa_sel:
            df_trib = df_trib[df_trib["TIP_CAUSA"].isin(tipos_causa_sel)]

    salas_disp = sorted(df_trib["SALA"].dropna().unique(), key=natural_sort_key)
    salas_sel = st.sidebar.multiselect("Salas a visualizar", options=salas_disp, default=[], placeholder="Seleccionar salas", key=f"salas_{st.session_state['filter_reset_counter']}")
    if salas_sel:
        df_trib = df_trib[df_trib["SALA"].isin(salas_sel)]

    if "ESTADO" in df_trib.columns:
        opts_est = ["Todos"] + sorted(df_trib["ESTADO"].dropna().unique().tolist())
        sel_est = st.sidebar.selectbox("Estado", opts_est, key=f"est_{st.session_state['filter_reset_counter']}")
        if sel_est != "Todos":
            df_trib = df_trib[df_trib["ESTADO"] == sel_est]

    # PANEL INFERIOR DE BOTONES EN SIDEBAR
    st.sidebar.markdown("---")
    col_b1, col_b2 = st.sidebar.columns(2)
    with col_b1:
        if st.button("Borrar filtros", use_container_width=True):
            st.session_state["filter_reset_counter"] += 1
            st.rerun()
    with col_b2:
        if st.button("Cargar otro archivo", use_container_width=True):
            for k in list(st.session_state.keys()): del st.session_state[k]
            st.rerun()

    if df_trib.empty:
        st.warning("No hay datos para los filtros seleccionados."); return

    # Variables analíticas comunes
    salas = sorted(df_trib["SALA"].dropna().unique(), key=natural_sort_key)
    dates_all = sorted(df_trib["FEC_AUD"].dt.date.unique())
    n_days = len(dates_all)
    n_aud = len(df_trib)
    n_post15 = int((df_trib["HORA_INICIO"] >= "15:00").sum())
    n_realizadas = int((df_trib["ESTADO"].astype(str).str.strip().str.upper() == "REALIZADA").sum())
    salas_usadas_freq = df_trib[df_trib["FEC_AUD"].notna()]["SALA"].nunique()

    txt_p15 = f"{fmt_float(n_post15 / n_realizadas * 100)}% del total de audiencias realizadas" if n_realizadas > 0 else "0%"

    df_hm = df_trib[(df_trib["HORA_INICIO"] < TIME_END) & (df_trib["HORA_FIN"] > TIME_START)].copy()
    df_hm["HORA_INICIO"] = df_hm["HORA_INICIO"].clip(lower=TIME_START)
    df_hm["HORA_FIN"] = df_hm["HORA_FIN"].clip(upper=TIME_END)

    grid, counts_grid, sala_avg, global_avg = compute_aggregated(df_hm, salas, n_days)

    sala_counts = df_trib["SALA"].value_counts().to_dict()
    dias_activos = df_trib.groupby("SALA")["FEC_AUD"].apply(lambda x: x.dt.date.nunique()).to_dict()

    def get_time_percentile(series, pctl):
        mins = series.str[:2].astype(int) * 60 + series.str[3:5].astype(int)
        val = int(np.percentile(mins.dropna(), pctl))
        return f"{val // 60:02d}:{val % 60:02d}"

    sala_inicio_hab, sala_fin_hab = {}, {}
    for sala in salas:
        ds = df_trib[df_trib["SALA"] == sala]
        if len(ds) >= 5:
            sala_inicio_hab[sala] = get_time_percentile(ds["HORA_INICIO"], 10)
            sala_fin_hab[sala] = get_time_percentile(ds["HORA_FIN"], 90)
        else:
            sala_inicio_hab[sala], sala_fin_hab[sala] = "-", "-"

    # PESTAÑAS DEL DASHBOARD
    tab1, tab2, tab3 = st.tabs(["Uso de Salas", "Uso diario de agenda", "Eficiencia de Programación"])
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        from streamlit.components.v1 import html as st_html

    # ══════════════════════════════════════════════════════════════════════════
    # TAB 1: Uso de Salas
    # ══════════════════════════════════════════════════════════════════════════
    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Días de funcionamiento</div><div class="metric-value">{fmt_int(n_days)}</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Total audiencias</div><div class="metric-value">{fmt_int(n_aud)}</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Promedio uso de salas</div><div class="metric-value">{fmt_float(global_avg)}%</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><div class="metric-label">Salas usadas frecuentemente</div><div class="metric-value">{fmt_int(salas_usadas_freq)}</div></div>', unsafe_allow_html=True)

        st.markdown("---")
        html_code, hm_h = build_heatmap_html(grid, counts_grid, salas, sala_avg, global_avg, n_days, "hm_main")
        st_html(html_code, height=hm_h + 20)

        if n_post15 > 0:
            st.markdown(f'<div class="note-card"><div style="font-size:0.85rem;color:{C_TEXT};"><b>{fmt_int(n_post15)}</b> audiencia{"s" if n_post15!=1 else ""} se iniciaron desde las 15:00 horas en adelante ({txt_p15}). Estos registros no se representan en el diagrama.</div></div>', unsafe_allow_html=True)

        with st.expander("Detalle por Sala"):
            rows = []
            for s in sorted(sala_avg.keys(), key=natural_sort_key):
                rows.append({
                    "Sala": s,
                    "Días de uso": f"{fmt_int(dias_activos.get(s,0))} / {fmt_int(n_days)}",
                    "Audiencias": fmt_int(sala_counts.get(s, 0)),
                    "Inicio habitual": sala_inicio_hab.get(s, "-"),
                    "Fin habitual": sala_fin_hab.get(s, "-"),
                    "Uso promedio": f"{fmt_float(sala_avg.get(s, 0.0))}%",
                })
            detail = pd.DataFrame(rows)
            total_aud = sum(sala_counts.get(s, 0) for s in sala_avg)
            detail.loc[len(detail)] = ["Total", fmt_int(n_days), fmt_int(total_aud), "", "", f"{fmt_float(global_avg)}%"]
            
            table_html = f"""
            <table class="custom-table">
                <thead>
                    <tr>
                        <th>Sala</th>
                        <th>Días de uso</th>
                        <th>Audiencias</th>
                        <th title="Percentil 10 de las horas de inicio: marca el momento en el que habitualmente ya ha comenzado la actividad matutina formal en la sala.">Inicio habitual</th>
                        <th title="Percentil 90 de las horas de término: representa el horario en el cual habitualmente concluye la jornada regular en la sala.">Fin habitual</th>
                        <th title="Promedio simple de ocupación de la sala considerando la densidad de uso minuto a minuto analizada entre las 08:00 y las 15:00.">Uso promedio</th>
                    </tr>
                </thead>
                <tbody>
                    {"".join([f"<tr>{''.join([f'<td>{val}</td>' for val in row])}</tr>" for row in detail.values])}
                </tbody>
            </table>
            """
            st.markdown(table_html, unsafe_allow_html=True)

        if null_records > 0 and discard_reasons:
            null_pct = round(null_records / total_records * 100, 1)
            rh = " | ".join([f"<span style='color:{C_MID}'>{m}:</span> <b>{fmt_int(c)}</b>" for m, c in sorted(discard_reasons.items(), key=lambda x: -x[1])])
            st.markdown(f'<div class="discard-card"><div style="font-size:0.85rem;color:{C_TEXT};"><b>Registros descartados en la limpieza inicial:</b> {fmt_int(null_records)} ({fmt_float(null_pct)}%)</div><div style="font-size:0.75rem;color:{C_MUTED};margin-top:4px;">{rh}</div></div>', unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════════════
    # ══════════════════════════════════════════════════════════════════════════
    # TAB 2: Uso diario de agenda
    # ══════════════════════════════════════════════════════════════════════════
    with tab2:
        sala_daily = salas[0] if salas else None
        if sala_daily is None:
            st.info("No hay salas disponibles para el rango seleccionado.")
        else:
            st.markdown(f'<p class="section-title" style="margin-bottom:4px">{sala_daily}</p>', unsafe_allow_html=True)
            df_sala_daily = df_hm[df_hm["SALA"] == sala_daily]
            if df_sala_daily.empty:
                st.info("No hay datos para la sala seleccionada en el rango de fechas.")
            else:
                html_daily, ch_daily = build_daily_heatmap_html(df_sala_daily, sala_daily, dates_all, "hm_daily")
                st_html(html_daily, height=ch_daily + 30)

    # ─── TAB 3: Eficiencia de Programación ────────────────────────────────────
    with tab3:
        if "DURACION" not in df_trib.columns or "DURACION_PROG" not in df_trib.columns:
            st.info("Las columnas DURACION y DURACION_PROG son necesarias para el análisis de eficiencia.")
        else:
            df_eff = df_trib.dropna(subset=["DURACION", "DURACION_PROG"]).copy()
            df_eff = df_eff[(df_eff["DURACION"] > 0) & (df_eff["DURACION_PROG"] > 0)]

            if df_eff.empty:
                st.info("No existen registros válidos con duraciones mayores a cero.")
            else:
                st.markdown(f'<p class="section-title">Comparación: Duración Programada vs Real</p>', unsafe_allow_html=True)
                
                scatter_html = build_scatter_html(df_eff, "scatter_main")
                st_html(scatter_html, height=500)

                st.markdown(f'<p class="section-title">Resumen por Tipo de Audiencia</p>', unsafe_allow_html=True)

                eff_rows = []
                for tipo in sorted(df_eff["TIPO_AUDIENCIA"].dropna().unique()):
                    sub = df_eff[df_eff["TIPO_AUDIENCIA"] == tipo]
                    med_prog = sub["DURACION_PROG"].median()
                    med_real = sub["DURACION"].median()
                    diff = med_real - med_prog
                    sum_real = sub["DURACION"].sum()
                    sum_prog = sub["DURACION_PROG"].sum()
                    eficiencia = (sum_real / sum_prog * 100) if sum_prog > 0 else 0

                    eff_rows.append({
                        "Tipo Audiencia": tipo,
                        "Cantidad": fmt_int(len(sub)),
                        "Dur. Prog. (med.)": fmt_float(med_prog),
                        "Dur. Real (med.)": fmt_float(med_real),
                        "Diferencia": f"{'+' if diff > 0 else ''}{fmt_float(diff)} min",
                        "Eficiencia": f"{fmt_float(eficiencia)}%",
                    })

                # Totales de la tabla de Eficiencia
                med_prog_t = df_eff["DURACION_PROG"].median()
                med_real_t = df_eff["DURACION"].median()
                diff_t = med_real_t - med_prog_t
                sum_real_t = df_eff["DURACION"].sum()
                sum_prog_t = df_eff["DURACION_PROG"].sum()
                efic_t = (sum_real_t / sum_prog_t * 100) if sum_prog_t > 0 else 0

                eff_rows.append({
                    "Tipo Audiencia": "Total",
                    "Cantidad": fmt_int(len(df_eff)),
                    "Dur. Prog. (med.)": fmt_float(med_prog_t),
                    "Dur. Real (med.)": fmt_float(med_real_t),
                    "Diferencia": f"{'+' if diff_t > 0 else ''}{fmt_float(diff_t)} min",
                    "Eficiencia": f"{fmt_float(efic_t)}%",
                })

                eff_df = pd.DataFrame(eff_rows)
                
                # Tabla estructurada, removiendo Rq y Error de los cálculos y explicaciones
                eff_table_html = f"""
                <table class="custom-table" style="max-width:1050px;">
                    <thead>
                        <tr>
                            <th>Tipo Audiencia</th>
                            <th>Cantidad</th>
                            <th title="Mediana de la duración teórica agendada.">Dur. Prog. (med.)</th>
                            <th title="Mediana de la duración efectiva registrada cronométricamente en sala.">Dur. Real (med.)</th>
                            <th title="Diferencia matemática neta en minutos entre la Mediana Real y la Mediana Programada. Valores positivos indican subestimación de agendas.">Diferencia</th>
                            <th title="Eficiencia de programación (%). Se calcula como (Σ tiempo real utilizado / Σ tiempo programado) × 100. 100% = programación exacta. Menor que 100% = se reserva más tiempo del necesario (subutilización). Mayor que 100% = la duración real excede lo programado (subestimación y riesgo operativo).">Eficiencia</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([f"<tr>{''.join([f'<td>{val}</td>' for val in row])}</tr>" for row in eff_df.values])}
                    </tbody>
                </table>
                """
                st.markdown(eff_table_html, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
