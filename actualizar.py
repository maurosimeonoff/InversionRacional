# actualizar.py — ÚNICA fuente del código. Genera la cartera global y la comparativa.
# GitHub Actions actualiza los datos al cierre; otro workflow publica cambios de interfaz usando la última extracción validada.
# Runtime soportado: GitHub Actions y la web publicada; Colab no forma parte del contrato operativo.
# Parámetros de ejecución: se respetan los valores configurados por el proceso; en otro caso, se usan estos predeterminados.
Peso_SPY = globals().get("Peso_SPY", 60)
Peso_QQQ = globals().get("Peso_QQQ", 25)
Peso_BRK = globals().get("Peso_BRK", 15)
Otro_activo = globals().get("Otro_activo", "")

# =====================================================================================================
# CRITERIOS DE DISEÑO (leer antes de modificar; vigentes para cualquier mejora futura)
# Objetivo: ponderación económica final de una cartera SPY + QQQ + BRK desarmando cada una en sus empresas (descomposición recursiva).
# Forma:    una sola celda oculta (formulario) y una sola salida; la salida es una página HTML autosuficiente (datos embebidos, Plotly por CDN).
# Idioma:   castellano rioplatense, cero anglicismos en tablas y gráficos ("Efectivo", "Privados", "Resto", "Símbolo"); mayúscula solo inicial.
# Números: miles con coma y decimales con punto (1,234.56); conservar decimales y cifras significativas justificadas por la fuente y el contexto; evitar redondeos que oculten información o precisión ficticia.
# Porcentajes: usar siempre "%", también para diferencias entre porcentajes y márgenes; evitar abreviaturas de puntos porcentuales en textos, gráficos, ejes o ayudas.
# Unidades: declarar base y unidad una sola vez; evitar sufijos redundantes (por ejemplo, "x" en múltiplos). Fechas visibles: dd/mm/aaaa; ISO queda para datos y trazabilidad.
# Valor:    no mostrar lo que no agrega valor ni repetir información (la fecha de consulta aparece una sola vez); sin títulos ni ejes redundantes.
# Selector: se fija SPY (QQQ y BRK se reparten el resto en su proporción); luego QQQ (solo se ajusta BRK; SPY no se toca); si se mueve BRK se ajustan
#           SPY y QQQ. Unidad mínima 1%. Siempre suma 100. Todo se recalcula en el navegador, sin volver a consultar las fuentes.
# Gráficos: Ponderación (posiciones principales configurables + resto, barras verticales y acumulado) y Consolidado.
#           Ponderación ordena todos los activos por exposición final; el selector permite ajustar cuántas posiciones se muestran. Colores: SPY #A100FF, QQQ #FF50A0, BRK #E6E6DC; Óptimo #BE82FF y Cartera #FFFFFF. Nada recortado en ningún ancho.
# Cálculo:  aporte = peso en la fuente × asignación de la fuente; BRK dentro de SPY se reemplaza por la composición de BRK (sin doble conteo);
#           doble clase por símbolo canónico; no se reescalan fuentes; diferencias netas de hasta 1% quedan como control interno y nunca como posición visible en Ponderación; "Privados" =
#           valor implícito de mercado: capitalización − posiciones públicas − efectivo neto; la deuda no se resta dos veces; futuros y colaterales de QQQ no son efectivo.
# Datos:    SPY y BRK no usan valores estáticos. La antigüedad de una fuente no invalida datos estructuralmente válidos; se conservan la fecha efectiva y los controles de integridad.
#           SPY: rutas regionales oficiales de State Street; se elige la fecha efectiva más reciente. QQQ: API, All Holdings y CSV de Invesco se comparan;; BRK: CNBC (se reabre la
#           página y se espera a que cargue la tabla). Las tres consultas son independientes: se informa la fecha de dato de cada una.
# Fechas:   acciones de BRK = cantidades del último 13F (más excepciones informadas por CNBC) valuadas a precio de mercado del último cierre
#           hábil de la consulta (si es fin de semana, el viernes); efectivo = último balance trimestral; se verifica contra el TOTAL de CNBC.
# Eficiencia: descargas en paralelo, un solo navegador, sin recálculo en Python al mover selectores, JSON mínimo, tabla completa solo al abrirla.
# Espaciado transversal: retícula de 12 px (≈3 mm) entre componentes independientes y dentro de cada panel; mismo criterio en futuras pantallas.
# Publicación: GitHub Pages desde /docs; captura diaria a las 18:45, reintento nocturno a la 01:07 y captura final a las 07:30 (Buenos Aires), según actualizar.yml. Objetivo de disponibilidad 08:00. Salida siempre en
#           modo nocturno de alto contraste (negro, grises, violeta corporativo y tipografía Inter),
#           legible en pantallas anchas y en celulares, con presentación cuidada para lectores no técnicos.
# Comparativa: SPY, QQQ, BRK (BRK-A en Yahoo: 1 A = 1.500 B; retorno % equivalente, más historia), Cartera global y uno más (catálogo).
#           Cartera = SPY/QQQ/BRK con los pesos elegidos y rebalanceo anual fijo; el Óptimo optimiza los pesos, no la frecuencia. Precios de retorno total.
#           Δ por defecto = Cartera menos Óptimo, pero se elige cualquier par o se desactiva. Incluye retornos, riesgos, correlación y valor negociado en M USD.
#           Rangos: 1 día, 1 semana, 1/3/6 meses, En el año, 1/3/5/10 años y Todo. Markowitz long-only optimiza SPY/QQQ/BRK y suma el activo Otro elegido;
#           porcentaje temporal de ajuste (70% por defecto), seleccionable de 0% a 90% en incrementos de 10%; con 0% no se optimiza por falta de muestra de entrenamiento.
#           funciona con una rueda y advierte que anualizar ventanas cortas amplifica el ruido.
#           Cartera: Óptimo, Cartera guardada y SPY/QQQ/BRK 100%; Establecer conserva el guardado secundario. Comparativa: Portafolio y Vacío.
#           Los precios se descargan en cada actualización diaria de datos y quedan embebidos; la publicación visual recompone la página desde el último caché validado.
#           (parámetro Otro_activo). Sin recorte de historia para los activos del catálogo. El selector y la comparativa guardan su estado con "Establecer".
# Interfaz: seis pantallas operativas; la metodología se presenta como ayuda contextual por pantalla, sin pestaña independiente. Gráficos de cartera sin zoom; comparativa y ganancias permiten explorar períodos.
# =====================================================================================================

import asyncio, glob, gzip, importlib.util, io, json, math, os, re, subprocess, sys, time, unicodedata, warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from html import escape, unescape
from zoneinfo import ZoneInfo
from io import StringIO
from urllib.parse import parse_qs, urljoin, urlparse
import numpy as np, pandas as pd, requests, xlrd
from inversion_racional.comunes.fechas import dmy, iso
from inversion_racional.comunes.formatos import fmt_mil_millones
import xml.etree.ElementTree as ET
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
try: from IPython.display import HTML, display, clear_output
except ImportError: HTML = display = clear_output = None   # fuera de Jupyter no se usan
# Las advertencias se conservan: pueden revelar cambios de proveedores o de librerías.

# ---------- constantes y utilidades ----------
UNIF = {"GOOGL": "GOOG", "GOOG": "GOOG", "FOXA": "FOX", "FOX": "FOX", "NWSA": "NWS", "NWS": "NWS",
        "BRKB": "BRK", "BRKA": "BRK", "BRK.B": "BRK", "BRK.A": "BRK"}
# CUSIP oficiales de las dos clases de Alphabet; ambas se consolidan luego en GOOG.
CUSIP_TICKER = {"02079K305": "GOOGL", "02079K107": "GOOG"}
CUSIP_EMPRESA = {"02079K305": "alphabetclassa", "02079K107": "alphabetclassc"}
EFEC = {"CASH_USD", "CASH", "USD", "CASH_GLOBAL"}
TOL_FUENTE = 1.0
TOL_TOTAL_BRK = 1.0
TOL_VALOR_BRK = 0.15  # diferencia máxima entre Holdings × Mkt. price y Value, por redondeo del precio
MIN_POSICIONES_BRK = 25
UMBRAL_DESCONOCIDO = 1.0
KT = ["ticker", "symbol", "securityticker", "securitysymbol"]
KP = ["percentageoftotalnetassets", "weight", "weightpct", "percentoffund", "percentage", "percent", "allocation"]
KN = ["issuername", "securityname", "companyname", "name", "company"]
KY = ["securitytypename", "securitytype", "assettype", "type"]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
# Invesco bloquea agentes de navegador con HTTP 406; identificar la aplicación.
UA_INVESCO = "Finanzas-portfolio-refresh/1.0 (+https://github.com/maurosimeonoff/Finanzas)"
BLOQ = ["doubleclick", "googlesyndication", "google-analytics", "googletagmanager", "adsafeprotected", "moatads", "scorecardresearch", "facebook.net", "adnxs", "amazon-adsystem", "criteo", "taboola", "outbrain", "chartbeat", "permutive"]
AHORA = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
FMT_ASOF = r"(\d{1,2}[ -][A-Za-z]{3,9}[ -]\d{2,4}|[A-Za-z]{3,9}\.? \d{1,2},? \d{4}|\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}-\d{2})"

def canon(x):
    t = str(x).upper().strip()
    if t in ("NAN", "NONE"):
        t = ""
    # CNBC informa las acciones japonesas como NNNN:TYO; Yahoo Finance usa NNNN.T.
    mercado_japones = re.fullmatch(r"(\d{4}):TYO", t)
    if mercado_japones:
        t = f"{mercado_japones.group(1)}.T"
    return "EFECTIVO" if t in EFEC else UNIF.get(t, t)

def fmt_variacion(porcentaje, desde):
    return f" · {porcentaje:+,.1f}% vs. {dmy(desde)}" if porcentaje is not None and desde else " · variación trimestral s/d"
def nk(x): return re.sub(r"[^a-z0-9]", "", str(x).lower())

def col(df, claves):
    m = {nk(c): c for c in df.columns}
    for k in claves:
        if k in m: return m[k]
    for c in df.columns:
        if any(k in nk(c) for k in claves): return c
    return None

def fjson(o):
    if isinstance(o, dict):
        for k, v in o.items():
            n = nk(k)
            if v and not isinstance(v, (dict, list)) and (("effective" in n and "date" in n) or "asofdate" in n or n in ("date", "holdingsdate", "valuationdate")): return str(v)
        for v in o.values():
            r = fjson(v)
            if r: return r
    elif isinstance(o, list):
        for v in o:
            r = fjson(v)
            if r: return r

def _pesos(serie, fuente):
    bruto = serie.astype(str).str.strip()
    limpio = bruto.str.replace(r"[%,]", "", regex=True)
    peso = pd.to_numeric(limpio, errors="coerce")
    invalidos = bruto.ne("") & ~bruto.str.lower().isin(("nan", "none")) & peso.isna()
    if invalidos.any():
        raise RuntimeError(f"{fuente}: hay pesos ilegibles en {int(invalidos.sum())} posiciones.")
    if peso.isna().any() or not np.isfinite(peso.to_numpy(dtype=float)).all():
        raise RuntimeError(f"{fuente}: hay pesos vacíos o no finitos.")
    if (peso < 0).any():
        raise RuntimeError(f"{fuente}: hay pesos negativos.")
    return peso.astype(float)

def _pesos_parciales(serie, fuente):
    bruto = serie.astype(str).str.strip()
    limpio = bruto.str.replace(r"[%,]", "", regex=True)
    peso = pd.to_numeric(limpio, errors="coerce")
    vacios = serie.isna() | bruto.eq("") | bruto.str.lower().isin(("nan", "none", "n/a", "--", "-"))
    invalidos = ~vacios & peso.isna()
    if invalidos.any():
        raise RuntimeError(f"{fuente}: hay pesos ilegibles en {int(invalidos.sum())} posiciones.")
    if not np.isfinite(peso.dropna().to_numpy(dtype=float)).all():
        raise RuntimeError(f"{fuente}: hay pesos no finitos.")
    return peso.astype(float)

def _pesos_spy(df, fuente, permitir_vacios=False):
    peso = _pesos_parciales(df["Weight"], fuente)
    if peso.isna().any() and not permitir_vacios:
        raise RuntimeError(f"{fuente}: hay pesos vacíos o no finitos.")
    nombre = df["Name"].fillna("").astype(str)
    contra = nombre.str.match(r"^\s*CONTRA\s+FUTURE\b", case=False, na=False)
    futuros = nombre.str.contains(r"\bFUTURES?\b", case=False, regex=True, na=False) & ~contra
    negativos = peso.lt(-1e-12).fillna(False)
    if (negativos & ~contra).any():
        raise RuntimeError(f"{fuente}: hay pesos negativos fuera de filas CONTRA FUTURE.")
    if (negativos & contra).any():
        if not (peso.gt(0) & futuros).any():
            raise RuntimeError(f"{fuente}: hay contra-futuros negativos sin futuro positivo.")
        neto = float(peso.loc[futuros | contra].sum())
        if neto < -1e-6:
            raise RuntimeError(
                f"{fuente}: la exposición acumulada de futuros/contra-futuros es negativa ({neto:+.8f}%)."
            )
    return peso.astype(float)


def _es_contra_futuro(nombre):
    texto = "" if pd.isna(nombre) else str(nombre)
    return bool(re.match(r"^\s*CONTRA\s+FUTURE\b", texto, re.I))


def _es_futuro(nombre, tipo=""):
    nombre_txt = "" if pd.isna(nombre) else str(nombre)
    tipo_txt = "" if pd.isna(tipo) else str(tipo)
    # El rótulo oficial "Future" identifica el instrumento aunque el campo
    # genérico Tipo lo clasifique como Currency. La fila se valida después
    # contra la API del mismo corte por identidad y peso.
    return (
        not _es_contra_futuro(nombre_txt)
        and (
            bool(re.search(r"\bINDEX\s+FUTURES?\b", nombre_txt, re.I))
            or bool(re.search(r"\bFUTURES?\b", tipo_txt, re.I))
        )
    )


def _pesos_qqq(df, fuente, permitir_vacios=False):
    peso = _pesos_parciales(df["Weight"], fuente)
    if peso.isna().any() and not permitir_vacios:
        raise RuntimeError(f"{fuente}: hay pesos vacíos.")

    tipo = df["Tipo"].fillna("").astype(str).str.strip().str.lower()
    nombre = df["Empresa"].fillna("").astype(str).str.strip()
    contra = nombre.str.match(r"^\s*CONTRA\s+FUTURE\b", case=False, na=False)
    # El rótulo explícito Future prevalece sobre la clasificación genérica Currency.
    futuros = (
        nombre.str.contains("INDEX FUTURE", case=False, regex=False, na=False)
        | tipo.str.contains("FUTURE", case=False, regex=False, na=False)
    ) & ~contra
    negativos = peso.lt(-1e-12).fillna(False)
    sin_contra = negativos & ~contra

    if sin_contra.any():
        i = sin_contra.index[sin_contra][0]
        vencimiento = iso(df.at[i, "Vencimiento"]) if "Vencimiento" in df else None
        detalle = (
            f"fila={i!r}, ticker={str(df.at[i, 'Ticker']).strip() if 'Ticker' in df else ''!r}, "
            f"empresa={str(df.at[i, 'Empresa']).strip() if 'Empresa' in df else ''!r}, "
            f"tipo={str(df.at[i, 'Tipo']).strip() if 'Tipo' in df else ''!r}, "
            f"peso={float(peso.loc[i]):.8f}%, vencimiento={vencimiento or 's/d'!r}"
        )
        raise RuntimeError(
            f"{fuente}: hay pesos negativos no identificados como contra-futuros; {detalle}."
        )

    contras_negativos = negativos & contra
    if contras_negativos.any():
        tipo_compatible = tipo.isin(("", "synthetic cash", "currency")) | tipo.str.contains(
            r"\bfutures?\b", regex=True, na=False
        )
        incompatibles = contras_negativos & ~tipo_compatible
        if incompatibles.any():
            i = incompatibles.index[incompatibles][0]
            raise RuntimeError(
                f"{fuente}: el contra-futuro tiene un tipo incompatible; "
                f"fila={i!r}, empresa={nombre.loc[i]!r}, tipo={tipo.loc[i]!r}."
            )
        if not (peso.gt(0) & futuros).any():
            raise RuntimeError(
                f"{fuente}: hay contra-futuros negativos sin ningún futuro positivo que los compense."
            )
        # Los contratos se netean por suma firmada. El nombre y vencimiento mensuales
        # pueden variar; la identidad de la fila se verifica por rol y peso en la API
        # oficial del mismo corte antes de aceptar la tabla visible.
        neto_futuros = float(peso.loc[futuros | contra].sum())
        if neto_futuros < -1e-6:
            raise RuntimeError(
                f"{fuente}: la exposición acumulada de futuros/contra-futuros es negativa "
                f"({neto_futuros:+.8f}%); no se puede representar en la cartera larga."
            )
    return peso


def _valor_mercado(serie, fuente):
    bruto = serie.astype(str).str.strip()
    limpio = bruto.str.replace(r"[$,]", "", regex=True)
    valores = pd.to_numeric(limpio, errors="coerce")
    vacios = serie.isna() | bruto.eq("") | bruto.str.lower().isin(("nan", "none", "n/a", "--", "-"))
    invalidos = ~vacios & valores.isna()
    if invalidos.any() or not np.isfinite(valores.dropna().to_numpy(dtype=float)).all():
        raise RuntimeError(f"{fuente}: hay valores de mercado ilegibles o no finitos.")
    return valores.astype(float)

def _es_efectivo_sin_peso(fila):
    ticker = str(fila.get("Ticker", "") or "").strip().upper()
    nombre = str(fila.get("Empresa", fila.get("Name", "")) or "").replace("&amp;", "&").strip().upper()
    tipo = str(fila.get("Tipo", "") or "").strip().lower()
    if re.fullmatch(
        r"(?:U\.?S\.?\s+)?DOLLARS?|USD|CASH|CASH\s*(?:AND|&)\s*EQUIVALENTS|"
        r"(?:CASH|CURRENCY)\s+COLLATERAL|SYNTHETIC\s+CASH",
        nombre,
    ):
        return True
    return ticker in EFEC and tipo in (
        "cash", "cash equivalent", "cash equivalents", "cash and equivalents",
        "cash collateral", "synthetic cash",
    )

def _es_pendiente_dividendos(fila):
    nombre = str(fila.get("Empresa", fila.get("Name", "")) or "").replace("&amp;", "&").strip().upper()
    return bool(re.search(r"\bPENDING\s+DIVIDENDS?\b", nombre))

def _completar_posicion_sin_tna(df, fuente, qqq=False, spy=False):
    validar = _pesos_qqq if qqq else (_pesos_spy if spy else None)
    peso = validar(df, fuente, permitir_vacios=True) if validar else _pesos_parciales(df["Weight"], fuente)
    faltan = peso.isna()
    if not faltan.any():
        return (validar(df, fuente) if validar else _pesos(df["Weight"], fuente)), 0.0
    conocidas = df.apply(lambda fila: _es_efectivo_sin_peso(fila) or _es_pendiente_dividendos(fila), axis=1)
    if (~conocidas[faltan]).any():
        raise RuntimeError(f"{fuente}: hay posiciones sin %TNA que no están identificadas como efectivo o dividendos pendientes.")
    cv = col(df, ["marketvaluebase", "marketvalue", "valormercado"])
    if not cv:
        raise RuntimeError(f"{fuente}: no se puede ponderar la posición sin %TNA; falta el valor de mercado.")
    mv = _valor_mercado(df[cv], fuente)
    if mv.isna().any() or (mv.loc[faltan] <= 0).any():
        raise RuntimeError(f"{fuente}: no se puede ponderar la posición sin %TNA; faltan valores de mercado positivos.")
    base_mv, sin_tna_mv = float(mv.loc[~faltan].sum()), float(mv.loc[faltan].sum())
    total_mv, suma_pesos = base_mv + sin_tna_mv, float(peso.loc[~faltan].sum())
    if base_mv <= 0 or sin_tna_mv <= 0 or total_mv <= 0:
        raise RuntimeError(f"{fuente}: valores de mercado incompatibles para ponderar la posición sin %TNA.")
    residual = 100.0 - suma_pesos
    if residual < -TOL_FUENTE or residual > 100.0:
        raise RuntimeError(f"{fuente}: las posiciones conocidas suman {suma_pesos:.4f}% y dejan una diferencia incompatible.")
    ajustado = peso.copy()
    if residual <= 1e-9 and sin_tna_mv > 0:
        if not qqq:
            faltantes = df.loc[faltan, [c for c in ("Ticker", "Empresa", "Tipo", cv) if c in df]].to_dict("records")
            peso_mercado = 100.0 * sin_tna_mv / total_mv if total_mv > 0 else None
            raise RuntimeError(
                f"{fuente}: una posición sin %TNA es material y los pesos conocidos ya cierran en 100%; "
                f"no se oculta la posición. Diagnóstico: peso por valor de mercado={peso_mercado:.8f}%; "
                f"posiciones sin %TNA={faltantes}"
            )
        # QQQ: el emisor puede redondear las posiciones informadas a 100%
        # y omitir el %TNA de USD Pending Dividends. Se deriva ese saldo por
        # valor de mercado y se reescala el resto de forma proporcional.
        residual = 100.0 * sin_tna_mv / total_mv
        if not (0 < residual <= 100.0) or suma_pesos <= 0:
            faltantes = df.loc[faltan, [c for c in ("Ticker", "Empresa", "Tipo", cv) if c in df]].to_dict("records")
            raise RuntimeError(
                f"{fuente}: no se puede derivar una ponderación coherente desde el valor de mercado; "
                f"posiciones sin %TNA={faltantes}"
            )
        ajustado.loc[~faltan] = peso.loc[~faltan] * ((100.0 - residual) / suma_pesos)
    else:
        ajustado.loc[~faltan] = peso.loc[~faltan]
    pct_derivado = residual
    ajustado.loc[faltan] = mv.loc[faltan] / sin_tna_mv * residual
    ajustado_df = df.assign(Weight=ajustado)
    resultado = validar(ajustado_df, fuente) if validar else _pesos(ajustado, fuente)
    if abs(float(resultado.sum()) - 100) > TOL_FUENTE:
        raise RuntimeError(f"{fuente}: las posiciones conocidas más las derivadas suman {resultado.sum():.4f}%, fuera de tolerancia.")
    return resultado, pct_derivado

def _duplicados(df, col_ticker, fuente, col_tipo=None):
    tk = df[col_ticker].fillna("").astype(str).str.strip().str.upper()
    identificados = tk.ne("")
    if col_tipo:
        tk = tk + "\0" + df[col_tipo].fillna("").astype(str).str.strip().str.upper()
    dups = identificados & tk.duplicated(keep=False)
    if dups.any():
        nombres = sorted(set(tk[dups].tolist()))
        raise RuntimeError(f"{fuente}: símbolos repetidos en la fuente: {', '.join(nombres[:8])}.")

def _clave_categoria(fuente, clase, etiqueta):
    slug = re.sub(r"[^A-Z0-9]+", "_", str(etiqueta).upper()).strip("_")[:32] or "SIN_DETALLE"
    return f"__{fuente}_{clase}_{slug}"

def _validar_tabla_qqq(df, fuente, minimo=50):
    if len(df) < minimo:
        raise RuntimeError(f"{fuente}: tabla incompleta ({len(df)} filas; se esperaban al menos {minimo}).")
    peso = _pesos(df["Weight"], fuente)
    if peso.sum() > 100 + 1e-6 or 100 - peso.sum() > TOL_FUENTE:
        raise RuntimeError(f"{fuente}: los pesos suman {peso.sum():.4f}%, fuera de tolerancia.")
    if 100 - peso.sum() < -1e-6:
        raise RuntimeError(f"{fuente}: los pesos superan 100% ({peso.sum():.4f}%).")
    return float(peso.sum())

def _validar_tabla_qqq_completa(df, fuente, minimo=50, tolerancia_redondeo=None):
    if len(df) < minimo:
        raise RuntimeError(f"{fuente}: tabla incompleta ({len(df)} filas; se esperaban al menos {minimo}).")
    peso = _pesos_qqq(df, fuente)
    suma = float(peso.sum())
    tolerancia = TOL_FUENTE if tolerancia_redondeo is None else float(tolerancia_redondeo)
    if abs(100.0 - suma) > tolerancia + 1e-6:
        raise RuntimeError(
            f"{fuente}: los pesos suman {suma:.4f}%, fuera de tolerancia "
            f"({tolerancia:.4f} puntos porcentuales)."
        )
    return suma

def _elegir_qqq(candidatos):
    validos = []
    for tabla, fecha in candidatos:
        try:
            suma = _validar_tabla_qqq(tabla, "QQQ")
        except RuntimeError:
            continue
        pesos = _pesos(tabla["Weight"], "QQQ")
        firma = tuple((str(t).strip().upper(), float(w)) for t, w in zip(tabla["Ticker"], pesos))
        if not any(f == firma for _, _, f in validos):
            validos.append((tabla, fecha, firma, abs(100 - suma)))
    if not validos:
        raise RuntimeError("QQQ: no se encontró una tabla oficial completa con pesos no negativos que cierren en 100%.")
    validos.sort(key=lambda x: x[3])
    if len(validos) > 1 and abs(validos[0][3] - validos[1][3]) < 1e-9:
        raise RuntimeError("QQQ: hay más de una tabla completa igualmente plausible; fuente ambigua.")
    return validos[0][0], validos[0][1]

# ---------- descargas (única parte con red) ----------
def extraer_top_holdings_spy(texto, tablas):
    """Lee fecha efectiva y pesos de los diez principales del fondo, no del índice."""
    m = re.search(
        r"Fund\s+Top\s+Holdings\s+as\s+of\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})",
        str(texto or ""), re.I,
    )
    if not m:
        raise RuntimeError("State Street: la página oficial no informa la fecha de Fund Top Holdings.")
    fecha = iso(m.group(1))
    pesos = None
    for html in tablas or []:
        try:
            candidatos = pd.read_html(StringIO(html))
        except (ValueError, ImportError):
            continue
        for df in candidatos:
            cw, cn = col(df, ["weight"]), col(df, ["name", "company"])
            if not cw or not cn:
                continue
            valores = []
            for bruto in df[cw].tolist():
                t = str(bruto).strip().replace("%", "").replace(" ", "")
                if "," in t and "." in t:
                    t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
                elif "," in t:
                    t = t.replace(",", ".")
                try:
                    v = float(t)
                except (TypeError, ValueError):
                    continue
                if np.isfinite(v) and 0 < v < 100:
                    valores.append(v)
            if len(valores) >= 10:
                pesos = sorted(valores, reverse=True)[:10]
                break
        if pesos:
            break
    if not pesos or len(pesos) != 10:
        raise RuntimeError("State Street: no se pudieron leer los diez pesos de Fund Top Holdings.")
    nav_match = re.search(
        r"\bNAV\b.{0,320}?\bas of\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})",
        str(texto or ""), re.I | re.S,
    )
    nav_fecha = iso(nav_match.group(1)) if nav_match else None
    return {"fecha": fecha, "pesos": pesos, "nav_fecha": nav_fecha}


def validar_top_holdings_spy(datos, pagina):
    """Exige misma fecha y pesos concordantes entre el XLSX completo y la web oficial."""
    if not isinstance(pagina, dict) or not pagina.get("fecha"):
        raise RuntimeError("SPY: falta el control de la página oficial de State Street.")
    if datos.get("fecha") != pagina["fecha"]:
        raise RuntimeError(
            f"SPY: el XLSX Daily informa {datos.get('fecha')} pero Fund Top Holdings "
            f"en la web informa {pagina['fecha']}; no se publica una cartera desfasada."
        )
    archivo = sorted((float(x) for x in datos.get("top_pesos", [])), reverse=True)[:10]
    web = sorted((float(x) for x in pagina.get("pesos", [])), reverse=True)[:10]
    if len(archivo) != 10 or len(web) != 10:
        raise RuntimeError("SPY: no hay diez posiciones comparables entre XLSX y página oficial.")
    diferencia = max(abs(a - b) for a, b in zip(archivo, web))
    if diferencia > 0.05:
        raise RuntimeError(
            f"SPY: los diez pesos principales del XLSX y la web no concilian "
            f"(diferencia máxima {diferencia:.3f} puntos porcentuales; límite 0.05)."
        )
    return diferencia


async def spy_pagina_oficial(nav):
    """Captura el Top Holdings del fondo para controlar fecha y pesos del XLSX Daily."""
    url = "https://www.ssga.com/ch/fr/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy"
    ctx = await contexto(nav)
    try:
        pg = await ctx.new_page()
        ultimo = ""
        for intento in range(3):
            if intento == 0:
                await pg.goto(url, wait_until="domcontentloaded", timeout=45000)
            else:
                await pg.reload(wait_until="domcontentloaded", timeout=45000)
            for _ in range(12):
                texto = await pg.locator("body").inner_text()
                if re.search(r"Fund\s+Top\s+Holdings\s+as\s+of", texto, re.I):
                    tablas = await pg.locator("table").evaluate_all("t => t.map(x => x.outerHTML)")
                    return extraer_top_holdings_spy(texto, tablas)
                ultimo = texto[-1200:]
                await pg.wait_for_timeout(500)
        raise RuntimeError(
            "State Street: no se encontró Fund Top Holdings en la página oficial. "
            + re.sub(r"\s+", " ", ultimo)[:300]
        )
    finally:
        await ctx.close()


def spy_bytes():
    # Se contrastan las rutas regionales oficiales de State Street. El archivo
    # elegido es el que declara la fecha efectiva más nueva, no el primero que responde.
    fin = "library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx"
    rutas = (
        ("https://www.ssga.com/library-content/products/fund-data/etfs/emea/holdings-daily-emea-en-spy.xlsx", "State Street EMEA · descarga Daily oficial"),
        ("https://www.ssga.com/us/en/intermediary/" + fin, "State Street EE.UU. · intermediario"),
        ("https://www.ssga.com/us/en/individual/" + fin, "State Street EE.UU. · individual"),
        ("https://www.ssga.com/uk/en_gb/intermediary/" + fin, "State Street Reino Unido"),
        ("https://www.ssga.com/us/en/institutional/etfs/" + fin, "State Street EE.UU. · institucional"),
        ("https://www.ssga.com/" + fin, "State Street · ruta raíz"),
    )
    referencia = ult_cierre()
    cabeceras = {
        "User-Agent": UA, "Accept": "*/*",
        "Referer": "https://www.ssga.com/us/en/intermediary/etfs/spdr-sp-500-etf-trust-spy",
        "Cache-Control": "no-cache, no-store, max-age=0", "Pragma": "no-cache",
    }

    def consultar(ruta):
        base, nombre = ruta
        sesion = requests.Session()
        sesion.mount("https://", HTTPAdapter(max_retries=Retry(
            total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504]
        )))
        try:
            url = base + ("&" if "?" in base else "?") + f"_ir_refresh={time.time_ns()}"
            respuesta = sesion.get(url, headers=cabeceras, timeout=25)
            if respuesta.status_code != 200 or len(respuesta.content) <= 10000 or respuesta.content[:2] != b"PK":
                return None, f"{nombre}: HTTP {respuesta.status_code} o archivo inválido"
            datos = proc_spy(respuesta.content)
            fecha = datos["fecha"]
            validar_vigencia_holdings(fecha, f"SPY · {nombre}")
            bruto = validar_cierre_spy(datos, f"SPY · {nombre}")
            return (fecha, respuesta.content, nombre, bruto), None
        except Exception as exc:
            return None, f"{nombre}: {type(exc).__name__}: {str(exc)[:180]}"

    with ThreadPoolExecutor(max_workers=len(rutas)) as pool:
        resultados = list(pool.map(consultar, rutas))
    validos = [resultado for resultado, error in resultados if resultado is not None]
    errores = [error for resultado, error in resultados if error]
    if not validos:
        detalle = "; ".join(errores[-8:])
        raise RuntimeError("State Street no entregó posiciones oficiales completas dentro de la vigencia admitida."
                           + (f" Detalle: {detalle}" if detalle else ""))

    fecha, contenido, fuente, peso_seleccionado = max(validos, key=lambda x: x[0])
    comparacion = ", ".join(f"{nombre}: {dia} ({bruto:.4f}%)" for dia, _, nombre, bruto in validos)
    print(f"SPY: se selecciona {fuente}, al {fecha}, con pesos por {peso_seleccionado:.4f}%; fuentes oficiales comparadas: {comparacion}.")
    if errores:
        print("SPY: rutas oficiales no disponibles o rechazadas: " + " | ".join(errores))
    if fecha < referencia:
        print(f"SPY: no se encontró una publicación más nueva que {fecha}; último cierre: {referencia}.")
    return contenido

def pw_listo():
    if importlib.util.find_spec("playwright") is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
    if not glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*")):
        subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True, capture_output=True)

async def contexto(nav):
    c = await nav.new_context(user_agent=UA)
    async def bloquear(route):
        r = route.request
        if r.resource_type in ("image", "media", "font") or any(d in r.url for d in BLOQ): return await route.abort()
        await route.continue_()
    await c.route("**/*", bloquear)
    return c

def fechas_qqq_publicadas(texto):
    """Devuelve por separado la fecha del texto principal y la del encabezado All Holdings."""
    texto = " ".join(str(texto or "").split())
    patron_fecha = r"(\d{1,2}/\d{1,2}/\d{2,4}|[A-Za-záéíóúñ]+\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})"
    patrones = {
        "landing": r"\bInvesco\s+QQQ\s+holdings\s+as\s+of\s*:?\s*" + patron_fecha,
        "tabla": r"\bAll\s+QQQ\s+holdings\s+as\s+of\s*:?\s*" + patron_fecha,
    }
    formatos = ("%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%B %d %Y",
                "%b %d, %Y", "%b %d %Y", "%Y-%m-%d")
    meses_es = {
        "enero": 1, "ene": 1,
        "febrero": 2, "feb": 2,
        "marzo": 3, "mar": 3,
        "abril": 4, "abr": 4,
        "mayo": 5, "may": 5,
        "junio": 6, "jun": 6,
        "julio": 7, "jul": 7,
        "agosto": 8, "ago": 8,
        "septiembre": 9, "setiembre": 9, "sep": 9, "set": 9,
        "octubre": 10, "oct": 10,
        "noviembre": 11, "nov": 11,
        "diciembre": 12, "dic": 12,
    }

    def parsear_fecha(valor):
        valor = str(valor or "").strip()
        for formato in formatos:
            try:
                return datetime.strptime(valor, formato).strftime("%Y-%m-%d")
            except ValueError:
                continue

        # La localización del navegador puede traducir el mes aunque la página sea /en/.
        m = re.fullmatch(r"([A-Za-záéíóúñ]+)\s+(\d{1,2}),?\s+(\d{4})", valor, re.I)
        if m:
            mes = meses_es.get(m.group(1).casefold().replace(".", ""))
            if mes:
                try:
                    return datetime(int(m.group(3)), mes, int(m.group(2))).strftime("%Y-%m-%d")
                except ValueError:
                    pass

        # Invesco US publica normalmente MM/DD/YYYY; aceptar DD/MM/YYYY solo
        # cuando el primer campo > 12 y el orden queda inequívoco.
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", valor)
        if m and int(m.group(1)) > 12:
            for formato in ("%d/%m/%Y", "%d/%m/%y"):
                try:
                    return datetime.strptime(valor, formato).strftime("%Y-%m-%d")
                except ValueError:
                    continue
        return None

    fechas = {}
    for nombre, patron in patrones.items():
        coincidencia = re.search(patron, texto, re.I)
        if coincidencia:
            fecha = parsear_fecha(coincidencia.group(1))
            if fecha:
                fechas[nombre] = fecha

    return fechas


def fecha_qqq_publicada(texto):
    """La fecha de All QQQ holdings gobierna la composición; la landing es solo respaldo."""
    fechas = fechas_qqq_publicadas(texto)
    # El resumen/Top 10 puede tener un corte distinto del listado completo.
    # No se bloquea la composición por esa diferencia: manda el encabezado
    # visible de All QQQ holdings, leído después de pulsar «See all holdings».
    return fechas.get("tabla") or fechas.get("landing")

def _tabla_qqq_visible(tablas_html, referencias=(), minimo=50):
    """Reconstruye posiciones desde All QQQ Holdings y valida el redondeo publicado."""
    from lxml import html as lxml_html

    mapa = {}
    for referencia in referencias or ():
        if not isinstance(referencia, pd.DataFrame):
            continue
        for _, fila in referencia.iterrows():
            empresa = str(fila.get("Empresa", "") or "").strip()
            if empresa:
                mapa[nk(empresa)] = {
                    "Ticker": str(fila.get("Ticker", "") or "").strip(),
                    "Tipo": str(fila.get("Tipo", "") or "").strip(),
                }

    patron_peso = re.compile(r"(?<![\w.])([+\-−–]?\d+(?:,\d{3})*(?:\.\d+)?)\s*%")
    candidatos = []
    for html_tabla in tablas_html or ():
        try:
            raiz = lxml_html.fromstring(str(html_tabla))
        except (TypeError, ValueError):
            continue
        filas = raiz.xpath(".//tr | .//*[@role='row']")
        posiciones, precisiones = [], []
        for fila in filas:
            celdas = fila.xpath("./th|./td|./*[@role='cell']|./*[@role='columnheader']")
            if len(celdas) < 2:
                continue
            textos = [" ".join(c.itertext()).strip() for c in celdas]
            empresa = textos[0] if textos else ""
            if not empresa or nk(empresa) in ("company", "companyname", "name", "holding", "ticker"):
                continue
            peso = None
            precision = None
            for texto_celda in textos[1:]:
                m = patron_peso.search(texto_celda)
                if m:
                    bruto = m.group(1).replace(",", "").replace("−", "-").replace("–", "-")
                    peso = float(bruto)
                    precision = len(bruto.rsplit(".", 1)[1]) if "." in bruto else 0
                    break
            if peso is None:
                continue

            referencia = mapa.get(nk(empresa), {})
            ticker = referencia.get("Ticker", "")
            tipo = referencia.get("Tipo", "")
            for elemento in [fila, *fila.iterdescendants()]:
                for atributo in ("data-ticker", "data-symbol", "data-instrument-ticker"):
                    valor = str(elemento.get(atributo, "") or "").strip()
                    if re.fullmatch(r"[A-Za-z][A-Za-z0-9.-]{0,14}", valor):
                        ticker = valor.upper()
                        break
                if ticker:
                    break
                href = str(elemento.get("href", "") or "")
                for patron in (r"[?&](?:symbol|ticker)=([A-Za-z0-9.-]+)",
                               r"/(?:quote|quotes|symbol)/([A-Za-z0-9.-]+)(?:/|$)"):
                    m = re.search(patron, href, re.I)
                    if m:
                        ticker = m.group(1).upper()
                        break
                if ticker:
                    break

            posiciones.append({
                "Ticker": ticker,
                "Empresa": empresa,
                "Tipo": tipo or ("Common Stock" if ticker else ""),
                "Weight": peso,
            })
            precisiones.append(precision)

        if len(posiciones) >= minimo:
            tabla = pd.DataFrame(posiciones, columns=["Ticker", "Empresa", "Tipo", "Weight"])
            # Cada Allocation está redondeada a la cantidad de decimales que
            # efectivamente muestra Invesco. La suma puede apartarse del 100%
            # hasta media unidad por fila sin que las ponderaciones originales
            # estén mal. Se tolera solo ese error máximo, no se reescala.
            tolerancia = sum(0.5 * (10.0 ** (-p)) for p in precisiones) + 1e-6
            try:
                _validar_tabla_qqq_completa(
                    tabla, "QQQ · tabla visible de Invesco",
                    minimo=minimo, tolerancia_redondeo=tolerancia
                )
            except RuntimeError as exc:
                candidatos.append(
                    f"{exc} Filas={len(tabla)}; tolerancia por redondeo={tolerancia:.4f}."
                )
                continue
            tabla.attrs["peso_sin_tna_derivado"] = 0.0
            tabla.attrs["tolerancia_redondeo_pct"] = float(tolerancia)
            tabla.attrs["suma_pesos_visibles"] = float(tabla["Weight"].sum())
            return tabla

    detalle = "; ".join(candidatos[-3:])
    raise RuntimeError(
        f"Invesco: no se pudo reconstruir una tabla visible completa "
        f"({minimo} posiciones como mínimo)." + (f" {detalle}" if detalle else "")
    )


def _clave_empresa_qqq(valor, sufijos_legales=False):
    # Invesco alterna "&" y "and" entre All Holdings y la API.
    texto = re.sub(r"&amp;", "&", str(valor or ""), flags=re.I).replace("&", " and ")
    clave = nk(texto)
    if sufijos_legales:
        # La API puede añadir la clase de instrumento al nombre del emisor.
        for sufijo in (
            "commonstock", "capitalstock", "ordinaryshares", "commonshares",
            "incorporated", "corporation", "limited", "company", "inc", "corp", "ltd", "plc",
        ):
            if clave.endswith(sufijo) and len(clave) - len(sufijo) >= 4:
                clave = clave[:-len(sufijo)]
                break
    return clave


def _normalizar_cusip(valor):
    if valor is None or pd.isna(valor):
        return ""
    return re.sub(r"[^0-9A-Z]", "", str(valor).upper())


def _ticker_desde_cusip(cusip, nombre="", ticker=""):
    """Identifica Alphabet por CUSIP y valida clase/nombre antes de consolidar."""
    clave = _normalizar_cusip(cusip)
    esperado = CUSIP_TICKER.get(clave)
    if not esperado:
        return str(ticker or "").strip().upper()
    nombre_clave = _clave_empresa_qqq(nombre, sufijos_legales=True)
    nombre_clave = nombre_clave.replace("alphabetinc", "alphabet", 1)
    # Invesco DNG a veces informa solo el emisor ("Alphabet Inc") aun cuando
    # CUSIP y ticker sí identifican la clase. Se acepta ese nombre genérico,
    # pero nunca una clase explícita distinta ni otro emisor.
    if nombre and nombre_clave not in ("alphabet", CUSIP_EMPRESA[clave]):
        raise RuntimeError(
            f"QQQ: CUSIP {clave} incompatible con la denominación oficial {nombre!r}."
        )
    ticker_actual = str(ticker or "").strip().upper()
    if ticker_actual and ticker_actual != esperado:
        raise RuntimeError(
            f"QQQ: CUSIP {clave} corresponde a {esperado}, no a {ticker_actual}."
        )
    return esperado


def _tipo_especial_qqq_por_nombre(nombre, tipo=""):
    """Clasifica rótulos oficiales de efectivo y derivados sin fijar el mes contractual."""
    clave = _clave_empresa_qqq(nombre)
    if clave == "cashandequivalents":
        return "Cash"
    if clave.startswith(("cashcollateral", "currencycollateral", "syntheticcash")):
        return "Cash"
    if clave.startswith("contrafuture"):
        return "Synthetic Cash"
    if _es_futuro(nombre, tipo):
        return "Index Future"
    return ""


def _tipo_api_compatible_con_especial_qqq(tipo_especial, tipo_api, nombre=""):
    if not tipo_api:
        return True
    tipo = nk(tipo_api)
    if tipo_especial == "Cash":
        return tipo in {
            "cash", "cashequivalent", "cashequivalents", "cashandequivalents",
            "currency", "collateral", "cashcollateral", "currencycollateral", "syntheticcash",
        }
    if tipo_especial == "Index Future":
        return "future" in tipo or _es_futuro(nombre, tipo_api)
    if tipo_especial == "Synthetic Cash":
        return "syntheticcash" in tipo or "future" in tipo or _es_contra_futuro(nombre)
    return False


def _identidad_clase_alphabet_qqq(nombre):
    """Resuelve solo las denominaciones explícitas Clase A/C a su CUSIP y ticker oficiales."""
    clave = _clave_empresa_qqq(nombre, sufijos_legales=True)
    coincidencia = re.fullmatch(r"alphabet(?:inc)?class([ac])", clave)
    if not coincidencia:
        return None
    nombre_clase = f"alphabetclass{coincidencia.group(1)}"
    for cusip, empresa in CUSIP_EMPRESA.items():
        if empresa == nombre_clase:
            return cusip, CUSIP_TICKER[cusip]
    return None


def reconciliar_metadatos_qqq_visible(tabla_visible, tabla_api):
    """Concilia All Holdings con la API del mismo corte sin perder ni reponderar posiciones."""
    if not isinstance(tabla_visible, pd.DataFrame) or not isinstance(tabla_api, pd.DataFrame):
        raise RuntimeError("QQQ: faltan tablas oficiales para conciliar identificadores.")
    requeridas = {"Ticker", "Empresa", "Tipo", "Weight"}
    if not requeridas.issubset(tabla_visible.columns) or not requeridas.issubset(tabla_api.columns):
        raise RuntimeError("QQQ: las tablas web/API no comparten las columnas normalizadas.")

    api = tabla_api.copy()
    visible = tabla_visible.copy()
    for tabla in (api, visible):
        for columna in ("Ticker", "Empresa", "Tipo"):
            tabla[columna] = tabla[columna].fillna("").astype(str).str.strip()
    api["Ticker"] = api["Ticker"].str.upper()
    for tabla in (api, visible):
        if "CUSIP" not in tabla.columns:
            tabla["CUSIP"] = ""
        tabla["CUSIP"] = tabla["CUSIP"].map(_normalizar_cusip)

    por_ticker, por_nombre, por_nombre_legal, por_cusip = {}, {}, {}, {}
    for indice, fila in api.iterrows():
        ticker, nombre = fila["Ticker"], fila["Empresa"]
        cusip = _normalizar_cusip(fila.get("CUSIP", ""))
        if ticker:
            por_ticker.setdefault(ticker, []).append(indice)
        if cusip:
            por_cusip.setdefault(cusip, []).append(indice)
        if nombre:
            por_nombre.setdefault(_clave_empresa_qqq(nombre), []).append(indice)
            por_nombre_legal.setdefault(
                _clave_empresa_qqq(nombre, sufijos_legales=True), []
            ).append(indice)

    salida = visible.copy()
    usados, faltantes = set(), []
    pesos_visibles_por_api = {}
    tipos_accion = {
        "equity", "stock", "commonstock", "commonshares", "ordinaryshares",
        "americandepositoryreceipt", "americandepositoryreceiptny",
    }
    conciliadas = 0
    peso_visible = pd.to_numeric(visible["Weight"], errors="coerce")
    peso_api = pd.to_numeric(api["Weight"], errors="coerce")
    if peso_visible.isna().any() or peso_api.isna().any():
        raise RuntimeError("QQQ: no se pueden conciliar pesos visibles/API no numéricos.")

    for indice, fila in visible.iterrows():
        ticker_visible, tipo_visible, nombre = (
            fila["Ticker"], fila["Tipo"], fila["Empresa"]
        )
        clave = _clave_empresa_qqq(nombre)
        cusip_visible = _normalizar_cusip(fila.get("CUSIP", ""))
        identidad_alphabet = None
        alias_rol = ""
        if cusip_visible and por_cusip:
            # Si ambas fuentes informan CUSIP, es el identificador primario:
            # no se acepta una coincidencia por nombre ante un CUSIP discordante.
            candidatos = por_cusip.get(cusip_visible, [])
        elif ticker_visible:
            candidatos = por_ticker.get(ticker_visible.upper(), [])
        else:
            identidad_alphabet = _identidad_clase_alphabet_qqq(nombre)
            if identidad_alphabet:
                cusip_esperado, ticker_esperado = identidad_alphabet
                # All Holdings publica la clase explícita, mientras la API puede
                # usar un nombre genérico para ambas. Solo se admite la identidad
                # oficial exacta por CUSIP o ticker; nunca por parecido de nombre.
                candidatos = por_cusip.get(cusip_esperado, [])
                if not candidatos:
                    candidatos = por_ticker.get(ticker_esperado, [])
                alias_rol = "alphabet-class"
            else:
                candidatos = por_nombre.get(clave, []) if clave else []
                if not candidatos and clave:
                    candidatos = por_nombre_legal.get(
                        _clave_empresa_qqq(nombre, sufijos_legales=True), []
                    )
        candidatos = [c for c in candidatos if c not in usados]
        if not candidatos and nombre:
            peso_fila = float(peso_visible.loc[indice])
            if _es_contra_futuro(nombre):
                comparables = [
                    c for c in api.index
                    if c not in usados
                    and _es_contra_futuro(api.at[c, "Empresa"])
                    and float(peso_api.loc[c]) < 0
                    and abs(float(peso_api.loc[c]) - peso_fila) <= 0.005001
                ]
                candidatos = comparables
                alias_rol = "contra-futuro" if len(comparables) == 1 else ""
            elif _es_futuro(nombre, tipo_visible):
                comparables = [
                    c for c in api.index
                    if c not in usados
                    and _es_futuro(api.at[c, "Empresa"], api.at[c, "Tipo"])
                    and float(peso_api.loc[c]) > 0
                    and abs(float(peso_api.loc[c]) - peso_fila) <= 0.005001
                ]
                candidatos = comparables
                alias_rol = "futuro" if len(comparables) == 1 else ""
        if len(candidatos) != 1:
            faltantes.append(
                f"{nombre or ticker_visible or f'fila {indice}'}: "
                f"coincidencias API={len(candidatos)}"
            )
            continue

        indice_api = candidatos[0]
        origen = api.loc[indice_api]
        ticker_api, tipo_api, nombre_api = (
            origen["Ticker"], origen["Tipo"], origen["Empresa"]
        )
        cusip_api = _normalizar_cusip(origen.get("CUSIP", ""))
        if alias_rol == "alphabet-class":
            cusip_esperado, ticker_esperado = identidad_alphabet
            if cusip_api and cusip_api != cusip_esperado:
                faltantes.append(
                    f"{nombre}: CUSIP API {cusip_api} ≠ clase oficial {cusip_esperado}"
                )
                continue
            if ticker_api and ticker_api != ticker_esperado:
                faltantes.append(
                    f"{nombre}: ticker API {ticker_api} ≠ clase oficial {ticker_esperado}"
                )
                continue
            if not cusip_api and not ticker_api:
                faltantes.append(
                    f"{nombre}: la API no aporta CUSIP ni ticker para validar la clase"
                )
                continue
            # Si la API aporta solo uno de los dos identificadores, el otro se
            # completa desde el mapa oficial y queda sujeto a la misma validación.
            cusip_api = cusip_api or cusip_esperado
            ticker_api = ticker_api or ticker_esperado
        if cusip_visible and cusip_api and cusip_visible != cusip_api:
            faltantes.append(
                f"{nombre}: CUSIP visible {cusip_visible} ≠ API {cusip_api}"
            )
            continue
        if nombre and nombre_api:
            coincide = _clave_empresa_qqq(nombre) == _clave_empresa_qqq(nombre_api)
            if not coincide:
                coincide = (
                    _clave_empresa_qqq(nombre, sufijos_legales=True)
                    == _clave_empresa_qqq(nombre_api, sufijos_legales=True)
                )
            if not coincide and not alias_rol:
                faltantes.append(
                    f"{nombre}: nombre no coincide con la API ({nombre_api})"
                )
                continue
        if ticker_visible and ticker_api and ticker_visible.upper() != ticker_api:
            faltantes.append(
                f"{nombre}: ticker visible {ticker_visible} ≠ API {ticker_api}"
            )
            continue
        tipo_compatible = (
            not tipo_visible
            or not tipo_api
            or nk(tipo_visible) == nk(tipo_api)
            or (nk(tipo_visible) in tipos_accion and nk(tipo_api) in tipos_accion)
            # Si ambos nombres identifican inequívocamente el mismo rol de futuro,
            # el campo Tipo genérico no debe convertirlo en acción o divisa.
            or (_es_futuro(nombre, tipo_visible) and _es_futuro(nombre_api, tipo_api))
            or (_es_contra_futuro(nombre) and _es_contra_futuro(nombre_api))
        )
        if not tipo_compatible:
            faltantes.append(
                f"{nombre}: tipo visible {tipo_visible} ≠ API {tipo_api}"
            )
            continue

        # La web muestra asignaciones redondeadas. La diferencia admisible por
        # fila es media unidad del último decimal visible (All Holdings: 2 decimales).
        diferencia_peso = abs(float(peso_visible.loc[indice]) - float(peso_api.loc[indice_api]))
        if diferencia_peso > 0.005001:
            faltantes.append(
                f"{nombre}: peso visible {float(peso_visible.loc[indice]):.6f}% "
                f"≠ API {float(peso_api.loc[indice_api]):.6f}%"
            )
            continue

        if not ticker_visible:
            nombre_para_cusip = nombre if alias_rol == "alphabet-class" else (nombre_api or nombre)
            salida.at[indice, "Ticker"] = _ticker_desde_cusip(
                cusip_api or cusip_visible, nombre_para_cusip, ticker_api
            )
        if not tipo_visible:
            salida.at[indice, "Tipo"] = tipo_api
        # El vencimiento permite conciliar cada contra-futuro negativo con
        # exactamente un futuro positivo del mismo contrato.
        if cusip_api and not salida.at[indice, "CUSIP"]:
            salida.at[indice, "CUSIP"] = cusip_api
        if "Vencimiento" in api.columns:
            if "Vencimiento" not in salida.columns:
                salida["Vencimiento"] = ""
            vencimiento_api = origen.get("Vencimiento")
            if pd.notna(vencimiento_api):
                salida.at[indice, "Vencimiento"] = vencimiento_api

        # Las posiciones especiales no son acciones negociables; su categoría
        # se deduce solo de un rótulo inequívoco y sigue conciliándose 1:1 por nombre/peso.
        tipo_especial = _tipo_especial_qqq_por_nombre(nombre, tipo_api or tipo_visible)
        if tipo_especial:
            tipo_referencia = tipo_api or tipo_visible
            if not _tipo_api_compatible_con_especial_qqq(tipo_especial, tipo_referencia, nombre):
                faltantes.append(
                    f"{nombre}: tipo API incompatible con la categoría explícita "
                    f"({tipo_referencia or 'vacío'} ≠ {tipo_especial})"
                )
                continue
            # La etiqueta oficial define la categoría económica normalizada.
            salida.at[indice, "Tipo"] = tipo_especial

        ticker_final = str(salida.at[indice, "Ticker"] or "").strip()
        tipo_final = str(salida.at[indice, "Tipo"] or "").strip()
        if not tipo_final or (not ticker_final and not tipo_especial):
            faltantes.append(f"{nombre}: la API no aporta ticker y tipo completos")
            continue
        usados.add(indice_api)
        pesos_visibles_por_api[indice_api] = float(peso_visible.loc[indice])
        if not ticker_visible or not tipo_visible:
            conciliadas += 1

    if faltantes:
        raise RuntimeError(
            "QQQ: conciliación estricta de All Holdings/API incompleta; "
            f"ejemplos no conciliados={faltantes[:8]}."
        )

    adicionales = [indice for indice in api.index if indice not in usados]
    if not adicionales:
        # Con recuentos iguales se conserva exactamente el peso publicado en la web.
        salida["Weight"] = visible["Weight"].to_numpy(copy=True)
        salida.attrs.update(visible.attrs)
        resultado = salida
    elif len(adicionales) == 1:
        # Única excepción admisible: el emisor puede no renderizar una línea de
        # dividendos pendientes cuyo peso sea menor a media centésima porcentual.
        indice_extra = adicionales[0]
        extra = api.loc[indice_extra]
        peso_extra = float(peso_api.loc[indice_extra])
        derivado = float(api.attrs.get("peso_sin_tna_derivado", 0.0) or 0.0)
        es_dividendo = (
            nk(extra["Empresa"]) == nk("USD Pending Dividends")
            and str(extra["Ticker"]).strip().upper() == "USDPDV"
        )
        tipo_divisa = nk(extra["Tipo"]) == "currency"
        if not (
            es_dividendo
            and tipo_divisa
            and 0 <= peso_extra < 0.005
            and 0 <= derivado < 0.005
            and abs(peso_extra - derivado) <= 1e-8
            and bool(extra["Ticker"])
            and bool(extra["Empresa"])
        ):
            raise RuntimeError(
                "QQQ: posición adicional de API no explicada por dividendos pendientes "
                "sub-centésima; no se puede omitir ni incorporar sin conciliación. "
                f"Ticker={extra['Ticker']!r}; empresa={extra['Empresa']!r}; "
                f"tipo={extra['Tipo']!r}; peso={peso_extra:.8f}%; "
                f"peso derivado={derivado:.8f}%."
            )
        # Usar la tabla API completa: es el mismo corte y se verificó cada uno
        # de sus 105 pesos visibles dentro del redondeo. No se descarta la línea
        # adicional ni se reescalan los pesos publicados por el emisor.
        resultado = api.copy()
        # La conciliación nunca sustituye los pesos visibles por pesos API
        # reescalados: restaura exactamente el valor publicado para cada una
        # de las 105 posiciones y conserva solo el residual derivado extra.
        for indice_api, peso_visible_fila in pesos_visibles_por_api.items():
            resultado.at[indice_api, "Weight"] = peso_visible_fila
        resultado.attrs.update(visible.attrs)
        resultado.attrs.update(api.attrs)
        resultado.attrs["posicion_adicional_api"] = "dividendos pendientes sub-centésima"
        resultado.attrs["pesos_visibles_preservados"] = True
        resultado.attrs["peso_posicion_adicional_api"] = peso_extra
    else:
        raise RuntimeError(
            "QQQ: la API contiene posiciones adicionales no visibles que no pueden "
            f"explicarse una a una ({len(adicionales)} filas)."
        )

    resultado.attrs["metadatos_api_mismo_corte"] = True
    resultado.attrs["filas_metadatos_conciliadas"] = conciliadas
    resultado.attrs["filas_web_conciliadas"] = len(usados)
    return resultado


async def qqq_web(nav):
    """Lee la fecha y las posiciones de All Holdings en la propia página oficial de Invesco."""
    ctx = await contexto(nav); hits = []; errores = []; pg = await ctx.new_page()
    async def on_resp(r):
        try:
            if not _es_api_qqq(r.url):
                return
            if r.status != 200:
                errores.append(f"holdings oficial: HTTP {r.status}")
                return
            hits.append(_tabla_qqq_oficial(await r.json()))
        except Exception as e:
            errores.append(f"holdings oficial: {type(e).__name__}: {e}")
    try:
        pg.on("response", on_resp)
        await pg.goto(LANDINGS[0], wait_until="domcontentloaded", timeout=45000)
        boton = pg.get_by_text(re.compile(r"^\s*See all holdings\s*>?\s*$", re.I)).last
        try:
            await boton.scroll_into_view_if_needed(timeout=10000)
            texto_boton = " ".join((await boton.inner_text()).split())
            await boton.click(timeout=15000)
            print(f"Invesco: se pulsó See all holdings; texto={texto_boton!r}.")
        except Exception as e:
            errores.append(f"No se pudo pulsar See all holdings: {type(e).__name__}: {e}")

        # Esperar el encabezado del panel completo; no confundir el Top 10 con All Holdings.
        try:
            await pg.wait_for_function(
                "() => /All\\s+QQQ\\s+holdings/i.test(document.body.innerText)",
                timeout=15000
            )
        except Exception:
            errores.append("La página no mostró el encabezado All QQQ holdings después del clic.")
        try:
            await pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        except Exception:
            pass

        fechas_diagnosticadas = False
        fecha_web = None
        for _ in range(40):
            texto = await pg.locator("body").inner_text()
            fechas = fechas_qqq_publicadas(texto)
            if not fechas_diagnosticadas and fechas:
                print(
                    "Invesco fechas visibles: "
                    f"landing={fechas.get('landing') or 's/d'}; "
                    f"All QQQ holdings={fechas.get('tabla') or 's/d'}."
                )
                fechas_diagnosticadas = True
            fecha_web = fecha_qqq_publicada(texto)
            try:
                tablas_html = await pg.locator(
                    "table, [role='table'], [role='grid']"
                ).evaluate_all("els => els.map(x => x.outerHTML)")
            except Exception as exc:
                tablas_html = []
                errores.append(f"tabla visible: {type(exc).__name__}: {exc}")

            if fecha_web:
                try:
                    tabla_visible = _tabla_qqq_visible(
                        tablas_html, referencias=[tabla for tabla, _ in hits]
                    )
                    tabla_visible.attrs["fecha_web"] = fecha_web
                    tabla_visible.attrs["fecha_api"] = next(
                        (fecha for _, fecha in hits if fecha == fecha_web), None
                    )
                    tabla_visible.attrs["tabla_visible_invesco"] = True
                    print(
                        f"Invesco All Holdings: {len(tabla_visible)} filas visibles; "
                        f"pesos={tabla_visible.attrs['suma_pesos_visibles']:.4f}%; "
                        f"tolerancia por redondeo={tabla_visible.attrs['tolerancia_redondeo_pct']:.4f} puntos."
                    )
                    return tabla_visible, fecha_web
                except Exception as exc:
                    errores.append(f"tabla visible: {type(exc).__name__}: {exc}")

                coincidentes = [(tabla, fecha) for tabla, fecha in hits if fecha == fecha_web]
                if coincidentes:
                    tabla, fecha_api = coincidentes[-1]
                    tabla.attrs["fecha_api"] = fecha_api
                    tabla.attrs["fecha_web"] = fecha_web
                    tabla.attrs["tabla_visible_invesco"] = False
                    return tabla, fecha_web
            await pg.wait_for_timeout(500)

        detalle = "; ".join(dict.fromkeys(errores[-10:]))
        fechas_api = ", ".join(fecha for _, fecha in hits[-5:])
        fechas = fechas_qqq_publicadas(await pg.locator("body").inner_text())
        raise RuntimeError(
            "Invesco no expuso una tabla visible completa con fecha efectiva verificable. "
            + (f"Fechas visibles: landing={fechas.get('landing') or 's/d'}, "
               f"All Holdings={fechas.get('tabla') or 's/d'}. " if fechas else "No se leyeron fechas visibles. ")
            + (f"Fechas API: {fechas_api}. " if fechas_api else "")
            + (f"Errores: {detalle}" if detalle else "")
        )
    finally:
        await ctx.close()


async def brk_web(nav):
    err = None
    ctx = await contexto(nav)
    try:
        pg = await ctx.new_page()
        for intento in range(4):                       # carga inicial y hasta tres recargas
            try:
                if intento == 0:
                    await pg.goto("https://www.cnbc.com/berkshire-hathaway-portfolio/",
                                  wait_until="domcontentloaded", timeout=45000)
                else:
                    await pg.reload(wait_until="domcontentloaded", timeout=45000)
                try:
                    await pg.locator("#onetrust-accept-btn-handler").click(timeout=3000)
                except Exception:
                    pass
                await pg.wait_for_selector("table", timeout=25000, state="attached")
                for _ in range(4):
                    await pg.mouse.wheel(0, 1200)
                    await pg.wait_for_timeout(600)

                async def leer():
                    tablas = await pg.locator("table").evaluate_all("t => t.map(x => x.outerHTML)")
                    cuerpo = await pg.locator("body").inner_text()
                    cuerpo += "\n" + (await pg.evaluate("document.body.textContent") or "")
                    return tablas, cuerpo

                # CNBC muestra primero un DOM parcial. La presencia de filas y de
                # alguna fila TOTAL no garantiza que todas las posiciones estén cargadas.
                # Se acepta únicamente cuando el parser completo concilia posiciones,
                # TOTAL, efectivo, capitalización y fechas; mientras tanto se espera
                # en la misma página para dar tiempo a que termine la carga asíncrona.
                for segundo in range(15):
                    tablas, cuerpo = await leer()
                    try:
                        proc_brk(tablas, cuerpo)
                        return tablas, cuerpo
                    except Exception as e:
                        err = e
                    if segundo < 14:
                        await pg.wait_for_timeout(1000)
            except Exception as e:
                err = e

            if intento < 3:
                print(f"CNBC: la tabla todavía no está completa; se recarga ({intento + 1}/3).")
                await pg.wait_for_timeout(1500)
    finally:
        await ctx.close()
    raise RuntimeError(f"CNBC no entregó una tabla válida tras 4 intentos y hasta 60 s de espera: {err}")

URL_SUBS = "https://www.berkshirehathaway.com/subs/sublinks.html"
SUBS_MIN_ENLACES = 20
SUBS_INTENTOS = 3
SUBS_ENLACES_GENERICOS = {
    "click here", "click here to find out more", "open a support ticket",
    "privacy policy", "terms of use", "terms and conditions",
}

# Destinos canónicos observados al auditar los enlaces publicados por Berkshire Hathaway.
# El resto conserva su dominio original y pasa a HTTPS.
SUBS_URLS_CANONICAS = {
    "www.brick.com": "https://brick.com/",
    "www.berkshirehathawayenergyco.com": "https://www.brkenergy.com/",
    "www.bhhc.com": "https://bhhc.com/",
    "www.bnsf.com": "https://bnsf.com/",
    "www.benjaminmoore.com": "https://www.benjaminmoore.com/en-us",
    "www.brooksrunning.com": "https://www.brooksrunning.com/en_us",
    "www.csi-omaha.com": "https://csi-omaha.com/",
    "www.dairyqueen.com": "https://www.dairyqueen.com/en-us/",
    "www.duracell.com": "https://duracell.com/",
    "www.genre.com": "https://www.genre.com/int",
    "www.hhbrown.com": "https://www.berkshirehathawayshoes.com/",
    "www.larsonjuhl.com": "https://www.larsonjuhl.com/en-US/",
    "www.louis-moto.com": "https://www.louis-moto.com/en-ww/startseite",
    "www.netjets.com": "https://www.netjets.com/en-us/",
    "pilotflyingj.com": "https://pilotcompany.com/",
    "www.shawinc.com": "https://shawinc.com/",
    "www.starfurniture.com": "https://starfurniture.com/",
    "www.tti.com": "https://www.tti.com/content/ttiinc/en.html",
}

def url_subsidiaria_canonica(url):
    url = unescape(str(url or "").strip())
    partes = urlparse(url)
    host = (partes.hostname or "").lower()
    if host in SUBS_URLS_CANONICAS:
        return SUBS_URLS_CANONICAS[host]
    if partes.scheme.lower() == "http":
        return partes._replace(scheme="https").geturl()
    return url

def clave_alfabetica_subs(nombre):
    import unicodedata
    normalizado = unicodedata.normalize("NFKD", str(nombre))
    return "".join(c for c in normalizado if not unicodedata.combining(c)).casefold()


def ordenar_subsidiarias_columnas(enlaces):
    # Las columnas originales forman una secuencia alfabética continua al concatenarlas:
    # la izquierda llega hasta IMC y la derecha continúa desde International. Ordenar
    # por nombre evita errores cuando Berkshire muestra celdas sin hipervínculo.
    return sorted(enlaces, key=lambda item: clave_alfabetica_subs(item["texto"]))


def extraer_subsidiarias(html, pagina=URL_SUBS):
    titulo = re.search(r"<title\b[^>]*>(.*?)</title\s*>", html, re.I | re.S)
    titulo = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", titulo.group(1)))).strip().casefold() if titulo else ""
    if "links to berkshire hathaway sub. companies" not in titulo:
        raise RuntimeError("El sitio oficial no entregó el directorio esperado de subsidiarias.")
    if not re.search(r"</body\s*>.*</html\s*>\s*$", html, re.I | re.S):
        raise RuntimeError("El directorio oficial está incompleto: faltan los cierres del documento HTML.")

    resultado, destinos = [], set()
    for atributos, contenido in re.findall(r"<a\b([^>]*)>(.*?)</a\s*>", html, re.I | re.S):
        href = re.search(r"\bhref\s*=\s*(['\"])(.*?)\1", atributos, re.I | re.S)
        nombre = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", contenido))).strip()
        if not href or not nombre or nombre.casefold() in SUBS_ENLACES_GENERICOS:
            continue
        url = urljoin(pagina, unescape(href.group(2).strip()))
        partes = urlparse(url)
        host = (partes.hostname or "").lower()
        if (partes.scheme not in ("http", "https") or not host
                or host == "berkshirehathaway.com" or host.endswith(".berkshirehathaway.com")):
            continue
        destino = url.split("#", 1)[0].rstrip("/")
        if destino in destinos:
            continue
        destinos.add(destino)
        resultado.append({"texto": nombre, "href": url})
    if len(resultado) < SUBS_MIN_ENLACES:
        raise RuntimeError(
            f"El directorio oficial parece incompleto: {len(resultado)} enlaces externos válidos "
            f"(mínimo {SUBS_MIN_ENLACES})."
        )
    return ordenar_subsidiarias_columnas(resultado)

def descargar_subsidiarias():
    ultimo_error = None
    for intento in range(SUBS_INTENTOS):
        try:
            respuesta = requests.get(URL_SUBS, headers={"User-Agent": UA}, timeout=30)
            respuesta.raise_for_status()
            destino = urlparse(respuesta.url)
            if destino.scheme != "https" or destino.hostname not in ("berkshirehathaway.com", "www.berkshirehathaway.com"):
                raise RuntimeError("El directorio de subsidiarias redirigió fuera del sitio oficial.")
            return extraer_subsidiarias(respuesta.text, respuesta.url)
        except (requests.RequestException, RuntimeError) as error:
            ultimo_error = error
            if intento + 1 < SUBS_INTENTOS:
                time.sleep(2 * (intento + 1))
    raise RuntimeError(
        f"No se pudo validar el directorio oficial tras {SUBS_INTENTOS} intentos: {ultimo_error}"
    ) from ultimo_error

async def subs_web(nav):
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(None, descargar_subsidiarias)
    except Exception as error_http:
        ctx = await nav.new_context(user_agent=UA)
        try:
            pg = await ctx.new_page()
            ultimo_error = error_http
            for intento in range(SUBS_INTENTOS):
                try:
                    respuesta = await pg.goto(URL_SUBS, wait_until="domcontentloaded", timeout=30000)
                    if respuesta is not None and respuesta.status >= 400:
                        raise RuntimeError(f"HTTP {respuesta.status}")
                    destino = urlparse(pg.url)
                    if destino.scheme != "https" or destino.hostname not in (
                        "berkshirehathaway.com", "www.berkshirehathaway.com"
                    ):
                        raise RuntimeError("El directorio de subsidiarias redirigió fuera del sitio oficial.")
                    return extraer_subsidiarias(await pg.content(), pg.url)
                except Exception as error:
                    ultimo_error = error
                    if intento + 1 < SUBS_INTENTOS:
                        await pg.wait_for_timeout(2000 * (intento + 1))
            raise RuntimeError(
                f"No se pudo validar el directorio oficial por HTTP ni navegador: {ultimo_error}"
            ) from ultimo_error
        finally:
            await ctx.close()

LANDINGS = ("https://www.invesco.com/qqq-etf/en/about.html",)

def hold_df(h):  # lista JSON de posiciones -> tabla estándar
    df = pd.json_normalize(h)
    ct, cp, cn, cy, cc = col(df, KT), col(df, KP), col(df, KN), col(df, KY), col(df, ["cusip"])
    if not (cp and (ct or cc)):
        faltan = [nombre for presente, nombre in ((ct or cc, "símbolo o CUSIP"), (cp, "peso")) if not presente]
        detalle = " y ".join(faltan)
        raise RuntimeError(f"JSON sin columna de {detalle}: {list(df.columns)}")
    out = pd.DataFrame({
        "Ticker": df[ct] if ct else "",
        "Empresa": df[cn] if cn else "",
        "Tipo": df[cy] if cy else "",
        "Weight": df[cp],
    })
    if cc:
        out["CUSIP"] = df[cc].map(_normalizar_cusip)
    cv, ce = col(df, ["marketvaluebase", "marketvalue"]), col(df, ["contractexpirydate"])
    if cv: out["Valor mercado"] = df[cv]
    if ce: out["Vencimiento"] = df[ce]
    return out

def _es_api_qqq(url):
    """Acepta endpoints DNG de cartera completa y rechaza el Top 10 inicial."""
    p = urlparse(url)
    q = parse_qs(p.query)
    if (
        p.scheme != "https"
        or p.hostname != "dng-api.invesco.com"
        or q.get("productType") != ["ETF"]
        or "initial" in q.get("loadType", [])
    ):
        return False
    base = "/cache/v1/accounts/en_US/shareclasses/"
    if p.path == base + "QQQ/holdings/fund":
        return q.get("idType") == ["ticker"] and q.get("interval") in (["monthly"], ["daily"])
    if p.path == base + "46090E103/holdings/fund":
        return q.get("idType") == ["cusip"]
    return False

def _tabla_qqq_oficial(data):
    if not isinstance(data, dict) or not isinstance(data.get("holdings"), list):
        raise RuntimeError("QQQ Invesco: la respuesta oficial no contiene la lista holdings.")
    filas = data["holdings"]
    total = data.get("totalNumberOfHoldings")
    if isinstance(total, bool) or not isinstance(total, (int, float)) or not float(total).is_integer() or int(total) != len(filas):
        raise RuntimeError(f"QQQ Invesco: recuento incompleto ({len(filas)} filas frente a totalNumberOfHoldings={total}).")
    fecha = iso(data.get("effectiveDate"))
    if not fecha:
        raise RuntimeError("QQQ Invesco: la respuesta oficial no informa effectiveDate.")
    if len(filas) < 50 or not all(isinstance(f, dict) for f in filas):
        raise RuntimeError(f"QQQ Invesco: tabla incompleta o inválida ({len(filas)} filas).")
    tabla = hold_df(filas)
    tabla["Ticker"] = tabla["Ticker"].fillna("").astype(str).str.strip()
    tabla["Empresa"] = tabla["Empresa"].fillna("").astype(str).str.strip()
    tabla["Tipo"] = tabla["Tipo"].fillna("").astype(str).str.strip()
    cusip_vacio = tabla["CUSIP"].eq("") if "CUSIP" in tabla.columns else True
    if (tabla["Ticker"].eq("") & tabla["Empresa"].eq("") & cusip_vacio).any():
        raise RuntimeError("QQQ Invesco: hay posiciones sin símbolo, CUSIP ni nombre.")
    pesos, derivado = _completar_posicion_sin_tna(tabla, "QQQ Invesco", qqq=True)
    tabla["Weight"] = pesos
    tolerancia_precision = max(0.0001, len(tabla) * 0.0000005)
    _validar_tabla_qqq_completa(
        tabla, "QQQ Invesco", tolerancia_redondeo=tolerancia_precision
    )
    tabla.attrs["peso_sin_tna_derivado"] = float(derivado)
    return tabla, fecha

def qqq_api():
    """Consulta primero el DNG mensual completo; diario y CUSIP son respaldos oficiales."""
    base = "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/"
    endpoints = (
        (
            "Invesco DNG mensual primario",
            base + "QQQ/holdings/fund",
            "idType=ticker&interval=monthly&productType=ETF",
            "dng_mensual",
        ),
        (
            "Invesco DNG diario respaldo",
            base + "QQQ/holdings/fund",
            "idType=ticker&interval=daily&productType=ETF",
            "dng_diario",
        ),
        (
            "Invesco DNG CUSIP respaldo",
            base + "46090E103/holdings/fund",
            "idType=cusip&productType=ETF",
            "dng_cusip",
        ),
    )
    errores = []
    for nombre, endpoint, parametros, identificador in endpoints:
        for intento, espera in enumerate((0, 2), start=1):
            if espera:
                time.sleep(espera)
            url = endpoint + f"?{parametros}&_ir_refresh={time.time_ns()}"
            try:
                r = requests.get(
                    url,
                    headers={
                        "User-Agent": UA_INVESCO, "Accept": "application/json",
                        "Cache-Control": "no-cache, no-store, max-age=0", "Pragma": "no-cache",
                    },
                    timeout=30,
                )
                if r.status_code != 200:
                    raise RuntimeError(f"HTTP {r.status_code}")
                if not _es_api_qqq(r.url):
                    raise RuntimeError(f"redirección fuera del endpoint DNG completo: {r.url}")
                tabla, fecha = _tabla_qqq_oficial(r.json())
                validar_vigencia_holdings(fecha, f"QQQ · {nombre}")
                tabla.attrs["endpoint_qqq"] = identificador
                tabla.attrs["fuente_qqq"] = nombre
                tabla.attrs["precision_qqq"] = "percentageOfTotalNetAssets"
                tabla.attrs["errores_endpoint_qqq"] = tuple(errores)
                if errores and identificador != "dng_mensual":
                    detalle = " | ".join(errores)
                    print(
                        f"QQQ: falló un endpoint DNG de mayor prioridad; se usa {nombre}. "
                        f"Detalle: {detalle}"
                    )
                print(
                    f"QQQ: {nombre} validado; {len(tabla)} posiciones, "
                    f"effectiveDate={fecha}, suma={float(tabla['Weight'].sum()):.6f}%."
                )
                return tabla, fecha
            except (requests.RequestException, RuntimeError, ValueError, TypeError) as exc:
                errores.append(f"{nombre}, intento {intento}: {type(exc).__name__}: {str(exc)[:180]}")
    raise RuntimeError(
        "API oficial de Invesco: DNG mensual primario, DNG diario y respaldo CUSIP no disponibles. "
        + " | ".join(errores)
    )

def qqq_csv():  # respaldo: descarga directa del CSV oficial de posiciones
    u = "https://www.invesco.com/us/financial-products/etfs/holdings/main/holdings/0?audienceType=Investor&action=download&ticker=QQQ"
    ultimo = None
    for intento, espera in enumerate((0, 2, 5), start=1):
        if espera: time.sleep(espera)
        try:
            url = u + f"&_ir_refresh={time.time_ns()}"
            r = requests.get(
                url,
                headers={
                    "User-Agent": UA_INVESCO, "Accept": "text/csv,*/*",
                    "Cache-Control": "no-cache, no-store, max-age=0", "Pragma": "no-cache",
                },
                timeout=20,
            )
            if r.status_code != 200 or len(r.content) < 2000:
                raise RuntimeError(f"HTTP {r.status_code} ({len(r.content)} bytes)")
            if not re.match(r"^https?://www\.invesco\.com/.*/holdings/", r.url, re.I):
                raise RuntimeError(f"El CSV de Invesco redirigió fuera del endpoint de posiciones: {r.url}")
            df = pd.read_csv(io.StringIO(r.text)); ct, cp, cn, cf, cc = col(df, ["holdingticker"] + KT), col(df, KP), col(df, ["name"] + KN), col(df, ["date", "asofdate"]), col(df, ["cusip"])
            cy, cv, ce = col(df, KY), col(df, ["marketvaluebase", "marketvalue"]), col(df, ["contractexpirydate"])
            if not (cp and (ct or cc) and (cn or cy)): raise RuntimeError("CSV oficial de Invesco sin columnas de símbolo/CUSIP, peso e identificación del instrumento")
            tk = df[ct].fillna("").astype(str).str.strip() if ct else ""
            out = pd.DataFrame({"Ticker": tk, "Empresa": df[cn].fillna("").astype(str) if cn else "",
                                "Tipo": df[cy].fillna("").astype(str) if cy else "", "Weight": df[cp]})
            if cc: out["CUSIP"] = df[cc].map(_normalizar_cusip)
            if cv: out["Valor mercado"] = df[cv]
            if ce: out["Vencimiento"] = df[ce]
            out = out[out[["Ticker", "Empresa", "Tipo", "Weight"]].astype(str).apply(lambda row: any(v.strip() for v in row), axis=1)].copy()
            out["Weight"], derivado = _completar_posicion_sin_tna(out, "CSV oficial de Invesco", qqq=True)
            _validar_tabla_qqq_completa(out, "CSV oficial de Invesco")
            fecha = iso(df[cf].iloc[0]) if cf else None
            if not fecha: raise RuntimeError("CSV oficial de Invesco sin fecha efectiva.")
            out.attrs["peso_sin_tna_derivado"] = float(derivado)
            return out, fecha
        except (requests.RequestException, RuntimeError, ValueError, UnicodeError) as e:
            ultimo = e
    raise RuntimeError(f"CSV oficial de Invesco: 3 intentos fallidos; último error: {ultimo}")

def chrome_listo():
    if importlib.util.find_spec("selenium") is None: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "selenium"], check=True)
    if not os.path.exists("/usr/bin/google-chrome"):
        subprocess.run(["bash", "-c", "wget -q -O /tmp/gc.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && apt-get update -qq && apt-get install -y -qq /tmp/gc.deb"], check=True, capture_output=True)

def qqq_selenium():  # último respaldo: navegador real y lectura de All Holdings
    chrome_listo()
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    o = Options(); o.binary_location = "/usr/bin/google-chrome"
    for a in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu",
              "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
              "--disable-extensions", "--window-size=1920,1080", "--lang=en-US",
              "--user-data-dir=/tmp/selenium-qqq-profile"):
        o.add_argument(a)
    o.set_capability("goog:loggingPrefs", {"performance": "ALL"})
    d = webdriver.Chrome(service=Service(), options=o); errores = []
    try:
        d.execute_cdp_cmd("Network.enable", {})
        d.get(LANDINGS[0])

        def localizar_see_all(driver):
            selectores = (
                "button, a, [role='button'], [role='link']"
            )
            candidatos = []
            for elemento in driver.find_elements(By.CSS_SELECTOR, selectores):
                try:
                    texto = " ".join(elemento.text.split())
                    if elemento.is_displayed() and re.search(r"^See all holdings\s*>?$", texto, re.I):
                        candidatos.append((len(texto), elemento))
                except Exception:
                    continue
            return min(candidatos, key=lambda x: x[0])[1] if candidatos else None

        boton = WebDriverWait(d, 35).until(localizar_see_all)
        d.execute_script("arguments[0].scrollIntoView({block:'center'});", boton)
        try:
            boton.click()
        except Exception:
            d.execute_script("arguments[0].click();", boton)
        time.sleep(4)

        referencias, respaldo_api, pendientes = [], [], {}
        for e in d.get_log("performance"):
            try:
                m = json.loads(e["message"])["message"]
            except Exception:
                continue
            metodo, p = m.get("method"), m.get("params", {})
            if metodo == "Network.responseReceived":
                response = p.get("response", {})
                if _es_api_qqq(response.get("url", "")):
                    if response.get("status") == 200:
                        pendientes[p["requestId"]] = response["url"]
                    else:
                        errores.append(f"holdings oficial HTTP {response.get('status')}")
            elif metodo == "Network.loadingFinished" and p.get("requestId") in pendientes:
                request_id = p["requestId"]
                try:
                    cuerpo = d.execute_cdp_cmd("Network.getResponseBody", {"requestId": request_id}).get("body", "")
                    tabla_api, fecha_api = _tabla_qqq_oficial(json.loads(cuerpo))
                    referencias.append(tabla_api)
                    respaldo_api.append((tabla_api, fecha_api))
                except Exception as e:
                    errores.append(f"respuesta oficial incompleta: {type(e).__name__}: {e}")
                finally:
                    pendientes.pop(request_id, None)

        texto = d.find_element(By.TAG_NAME, "body").text
        fechas = fechas_qqq_publicadas(texto)
        fecha_visible = fecha_qqq_publicada(texto)
        print(
            "Invesco Chrome fechas visibles: "
            f"landing={fechas.get('landing') or 's/d'}; "
            f"All QQQ holdings={fechas.get('tabla') or 's/d'}."
        )
        elementos = d.find_elements(By.XPATH, "//table | //*[@role='table'] | //*[@role='grid']")
        tablas_html = [el.get_attribute("outerHTML") for el in elementos if el.is_displayed()]
        if fecha_visible:
            try:
                tabla_visible = _tabla_qqq_visible(tablas_html, referencias=referencias)
                tabla_visible.attrs["fecha_web"] = fecha_visible
                tabla_visible.attrs["fecha_api"] = next(
                    (fecha for _, fecha in respaldo_api if fecha == fecha_visible), None
                )
                tabla_visible.attrs["tabla_visible_invesco"] = True
                return tabla_visible, fecha_visible
            except Exception as e:
                errores.append(f"tabla visible: {type(e).__name__}: {e}")

        coincidentes = [(tabla, fecha) for tabla, fecha in respaldo_api if fecha == fecha_visible]
        if coincidentes:
            return coincidentes[-1]
        raise RuntimeError(
            "Chrome no pudo leer una tabla visible completa que coincida con la fecha de Invesco. "
            + "; ".join(errores[-8:])
        )
    finally:
        d.quit()


async def qqq_total(nav, loop):
    # DNG mensual es la fuente primaria. Solo se consulta HTML/CSV si fallan
    # los tres endpoints DNG; effectiveDate se conserva tal como la informa Invesco.
    errores_dng = ()
    try:
        tabla_api, fecha_api = await loop.run_in_executor(None, qqq_api)
        validar_vigencia_holdings(fecha_api, "QQQ · API oficial directa")
        tabla_api.attrs["fecha_efectiva_qqq"] = fecha_api
        fuente_dng = tabla_api.attrs.get("fuente_qqq") or "Invesco DNG"
        print(
            f"QQQ: se selecciona {fuente_dng}, {len(tabla_api)} posiciones, "
            f"effectiveDate={fecha_api}; pesos originales con precisión completa."
        )
        observaciones_api = tabla_api.attrs.get("errores_endpoint_qqq") or ()
        if observaciones_api:
            print("QQQ: diagnóstico de endpoints DNG: " + " | ".join(observaciones_api))
        return tabla_api, fecha_api
    except Exception as exc:
        errores_dng = (
            f"API oficial directa: {type(exc).__name__}: {str(exc)[:1200]}",
        )
        print(
            "QQQ: fallaron los endpoints DNG; se activa el respaldo HTML/CSV. "
            + " | ".join(errores_dng)
        )

    # Las fuentes secundarias no se consultan cuando una respuesta DNG válida
    # ya determinó la composición seleccionada.
    tareas = (
        ("All Holdings · web oficial", qqq_web(nav)),
        ("CSV oficial", loop.run_in_executor(None, qqq_csv)),
    )
    respuestas = await asyncio.gather(*(tarea for _, tarea in tareas), return_exceptions=True)
    validos, errores, fechas_web = [], list(errores_dng), []
    for (nombre, _), respuesta in zip(tareas, respuestas):
        if isinstance(respuesta, Exception):
            errores.append(f"{nombre}: {type(respuesta).__name__}: {respuesta}")
            continue
        try:
            tabla, fecha = respuesta
            validar_vigencia_holdings(fecha, f"QQQ · {nombre}")
            if nombre == "All Holdings · web oficial" and tabla is None:
                fechas_web.append(fecha)
                continue
            validos.append((fecha, tabla, nombre))
        except Exception as exc:
            errores.append(f"{nombre}: {type(exc).__name__}: {exc}")

    if not validos:
        raise RuntimeError("No se pudo obtener una tabla QQQ oficial vigente. " + " | ".join(errores))

    web = next((x for x in validos if x[2] == "All Holdings · web oficial"), None)
    if web:
        fecha_web, tabla_web, _ = web
        # La tabla visible aporta pesos y fecha. Si omite ticker/tipo, completar
        # identificadores únicamente con otra fuente oficial del mismo corte:
        # primero API; si no concilia, CSV. La conciliación es 1:1 y no altera Weight.
        requiere_metadatos = (
            hasattr(tabla_web, "attrs")
            and tabla_web.attrs.get("tabla_visible_invesco") is True
            and (
                not {"Ticker", "Tipo"}.issubset(tabla_web.columns)
                or tabla_web["Ticker"].fillna("").astype(str).str.strip().eq("").any()
                or tabla_web["Tipo"].fillna("").astype(str).str.strip().eq("").any()
            )
        )
        if requiere_metadatos:
            api_mismo_corte = next(
                (x for x in validos if x[2] == "API oficial directa" and x[0] == fecha_web),
                None,
            )
            csv_mismo_corte = next(
                (x for x in validos if x[2] == "CSV oficial" and x[0] == fecha_web),
                None,
            )
            fuentes_metadatos = (
                ("API oficial directa", api_mismo_corte),
                ("CSV oficial", csv_mismo_corte),
            )
            conciliada = False
            for nombre_fuente, fuente_metadatos in fuentes_metadatos:
                if fuente_metadatos is None:
                    continue
                try:
                    tabla_web = reconciliar_metadatos_qqq_visible(
                        tabla_web, fuente_metadatos[1]
                    )
                    tabla_web.attrs["fuente_metadatos_mismo_corte"] = nombre_fuente
                    print(
                        f"QQQ: ticker/tipo conciliados 1:1 con {nombre_fuente} "
                        f"al {fecha_web}; pesos visibles preservados sin reescalar."
                    )
                    conciliada = True
                    break
                except Exception as exc:
                    errores.append(
                        f"{nombre_fuente}: no concilia metadatos del corte {fecha_web}: "
                        f"{type(exc).__name__}: {exc}"
                    )
            if not conciliada:
                if csv_mismo_corte is None:
                    errores.append(
                        f"CSV oficial: no se obtuvo una tabla validada al mismo corte {fecha_web}."
                    )
                raise RuntimeError(
                    "QQQ: All Holdings omitió identificadores y ninguna fuente oficial "
                    "del mismo corte permitió completarlos en forma 1:1. "
                    + " | ".join(errores[-4:])
                )
            validos = [
                (dia, tabla_web if nombre == "All Holdings · web oficial" else tabla, nombre)
                for dia, tabla, nombre in validos
            ]
        fecha_visible_web = tabla_web.attrs.get("fecha_web") if hasattr(tabla_web, "attrs") else None
        fecha_api_web = tabla_web.attrs.get("fecha_api") if hasattr(tabla_web, "attrs") else None
        if not fecha_visible_web:
            errores.append("All Holdings web devolvió una tabla sin fecha visible verificable.")
            fecha_objetivo = None
        else:
            fecha_objetivo = fecha_visible_web
            if fecha_api_web != fecha_visible_web:
                errores.append(
                    f"All Holdings web: fecha visible {fecha_visible_web}, API asociada {fecha_api_web}; "
                    "la tabla visible prevalece."
                )
    elif fechas_web:
        fecha_objetivo = max(fechas_web)
    else:
        fecha_objetivo = None

    # Si Playwright no pudo leer la fecha visible, abrir Chrome real como respaldo.
    # Esto evita rechazar la actualización antes de intentar la segunda lectura del mismo sitio.
    tabla_chrome = None
    fecha_chrome = None
    if fecha_objetivo is None:
        try:
            tabla_chrome, fecha_chrome = await loop.run_in_executor(None, qqq_selenium)
            validar_vigencia_holdings(fecha_chrome, "QQQ · Chrome de respaldo")
            fecha_objetivo = fecha_chrome
            validos.append((fecha_chrome, tabla_chrome, "Chrome · respaldo con fecha visible"))
        except Exception as exc:
            errores.append(f"Chrome no pudo confirmar la fecha visible de Invesco: {type(exc).__name__}: {exc}")
            raise RuntimeError(
                "No se pudo leer una fecha visible verificable en Invesco ni en el respaldo Chrome; "
                "no se usa la fecha de API/CSV como sustituto. " + " | ".join(errores[-8:])
            )

    coincidentes = [
        x for x in validos
        if x[0] == fecha_objetivo
        and (x[2] != "All Holdings · web oficial"
             or (hasattr(x[1], "attrs")
                 and x[1].attrs.get("fecha_web") == fecha_objetivo
                 and (x[1].attrs.get("tabla_visible_invesco") is True
                      or x[1].attrs.get("fecha_api") == fecha_objetivo)))
    ]

    # Si la web mostró la fecha pero no la tabla completa, Chrome intenta leer
    # las filas HTML visibles y no se limita a devolver los metadatos de la API.
    if not coincidentes and tabla_chrome is None:
        try:
            tabla_chrome, fecha_chrome = await loop.run_in_executor(None, qqq_selenium)
            validar_vigencia_holdings(fecha_chrome, "QQQ · Chrome de respaldo")
            if fecha_chrome == fecha_objetivo:
                coincidentes.append((fecha_chrome, tabla_chrome, "Chrome · respaldo con fecha coincidente"))
            else:
                errores.append(
                    f"Chrome: tabla completa al {fecha_chrome}, pero Invesco informa {fecha_objetivo}."
                )
        except Exception as exc:
            errores.append(f"Chrome tras discrepancia de fecha: {type(exc).__name__}: {exc}")

    if not coincidentes:
        fuentes_fecha = ", ".join(f"{nombre}={dia}" for dia, _, nombre in validos)
        raise RuntimeError(
            f"Invesco muestra holdings al {fecha_objetivo}, pero no se obtuvo una tabla completa "
            f"con esa misma fecha. Se rechaza mezclar fechas. "
            f"Fuentes: {fuentes_fecha or 'ninguna'}. " + " | ".join(errores[-8:])
        )

    coincidentes.sort(key=lambda x: (
        0 if x[2] == "All Holdings · web oficial"
             and getattr(x[1], "attrs", {}).get("tabla_visible_invesco") is True else
        1 if x[2] == "Chrome · respaldo con fecha visible"
             and getattr(x[1], "attrs", {}).get("tabla_visible_invesco") is True else
        2 if x[2] == "All Holdings · web oficial" else
        3 if x[2] == "API oficial directa" else
        4 if x[2] == "CSV oficial" else 5
    ))
    fecha, tabla, fuente = coincidentes[0]
    if fecha != fecha_objetivo:
        raise RuntimeError("Invesco: error interno al seleccionar fecha efectiva no coincidente.")
    fuente_respaldo = fuente
    if not tabla.attrs.get("fuente_qqq"):
        tabla.attrs["fuente_qqq"] = {
            "All Holdings · web oficial": "Invesco All QQQ Holdings (HTML)",
            "CSV oficial": "Invesco CSV oficial",
            "Chrome · respaldo con fecha visible": "Invesco All QQQ Holdings (Chrome)",
            "Chrome · respaldo con fecha coincidente": "Invesco All QQQ Holdings (Chrome)",
        }.get(fuente_respaldo, f"Invesco {fuente_respaldo}")
    if not tabla.attrs.get("precision_qqq"):
        tabla.attrs["precision_qqq"] = {
            "All Holdings · web oficial": "Allocation (All QQQ Holdings)",
            "CSV oficial": "columna oficial de ponderación (CSV Invesco)",
            "Chrome · respaldo con fecha visible": "Allocation (All QQQ Holdings)",
            "Chrome · respaldo con fecha coincidente": "ponderación oficial conciliada (Chrome)",
        }.get(fuente_respaldo, "ponderación oficial de fuente secundaria")
    if errores_dng:
        previos = tuple(tabla.attrs.get("errores_endpoint_qqq") or ())
        tabla.attrs["errores_endpoint_qqq"] = tuple(dict.fromkeys((*previos, *errores_dng)))
    fuente = f"{fuente} · fecha efectiva coincidente con la web"
    comparacion = ", ".join(f"{nombre}: {dia}" for dia, _, nombre in validos)
    if fechas_web:
        comparacion += ", fecha visible Invesco: " + ", ".join(fechas_web)
    print(f"QQQ: se selecciona {fuente}, al {fecha}; fuentes oficiales comparadas: {comparacion}.")
    if errores:
        print("QQQ: fuentes oficiales no disponibles o rechazadas: " + " | ".join(errores))
    return tabla, fecha
def bajar_resultados_brk():
    informes = "https://www.berkshirehathaway.com/reports.html"
    sesion = requests.Session()
    sesion.mount("https://", HTTPAdapter(max_retries=Retry(
        total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504]
    )))
    cabeceras = {"User-Agent": UA, "Accept": "text/html,application/pdf,*/*"}

    def es_oficial(url):
        partes = urlparse(url)
        return partes.scheme == "https" and partes.hostname == "www.berkshirehathaway.com"

    def obtener(url):
        if not es_oficial(url):
            raise RuntimeError("Berkshire: se rechazó un enlace fuera del sitio oficial.")
        respuesta = sesion.get(url, headers=cabeceras, timeout=30)
        if not es_oficial(respuesta.url):
            raise RuntimeError("Berkshire: la descarga redirigió fuera del sitio oficial.")
        respuesta.raise_for_status()
        return respuesta

    # El índice oficial define el último trimestre publicado; no se infiere por calendario.
    try:
        pagina = obtener(informes).text
    except requests.RequestException as e:
        raise RuntimeError(f"Berkshire: no se pudo consultar el índice oficial; no se usa un trimestre supuesto. {e}") from e

    candidatos = []
    for href in re.findall(r"""href\s*=\s*["']([^"']+)["']""", pagina, re.I):
        m = re.search(r"links(1st|2nd|3rd)qtr(\d{2})\.html", href, re.I)
        if not m:
            continue
        trimestre = {"1st": 1, "2nd": 2, "3rd": 3}[m.group(1).lower()]
        dos_digitos = int(m.group(2))
        anio = 1900 + dos_digitos if dos_digitos >= 80 else 2000 + dos_digitos
        url = urljoin(informes, href)
        if es_oficial(url):
            candidatos.append((anio, trimestre, url))

    if not candidatos:
        raise RuntimeError("Berkshire: el índice oficial no contiene informes trimestrales identificables; no se infiere uno por calendario.")

    anio, trimestre, pagina_trimestral = max(candidatos)
    try:
        html = obtener(pagina_trimestral).text
        pdfs = [urljoin(pagina_trimestral, href) for href in
                re.findall(r"""href\s*=\s*["']([^"']+\.pdf(?:\?[^"']*)?)["']""", html, re.I)]
        if len(pdfs) != 1:
            raise RuntimeError(
                f"Berkshire Q{trimestre} {anio}: el último informe listado debe enlazar un único PDF oficial; se encontraron {len(pdfs)}."
            )
        fuente_pdf = pdfs[0]
        respuesta = obtener(fuente_pdf)
    except requests.RequestException as e:
        raise RuntimeError(
            f"Berkshire Q{trimestre} {anio}: no se pudo descargar el último informe listado; no se reemplazó por uno anterior. {e}"
        ) from e

    if len(respuesta.content) > 20_000_000 or not respuesta.content.startswith(b"%PDF"):
        raise RuntimeError("Berkshire: el último informe trimestral descargado no es un PDF válido.")
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise RuntimeError("Berkshire: falta pypdf para leer el informe trimestral oficial.") from e
    lector = PdfReader(io.BytesIO(respuesta.content))
    texto = "\n".join(p.extract_text() or "" for p in lector.pages)
    resultado = procesar_resultados_brk(texto, trimestre, anio, fuente_pdf)
    resultado["balance"] = procesar_balance_brk(texto, trimestre, anio, fuente_pdf)
    validar_balance_brk(resultado["balance"])
    return resultado

async def traer():
    pw_listo()
    from playwright.async_api import async_playwright
    loop = asyncio.get_running_loop()
    async with async_playwright() as p:
        nav = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        try:
            r = await asyncio.gather(
                loop.run_in_executor(None, spy_bytes),
                qqq_total(nav, loop),
                brk_web(nav),
                subs_web(nav),
                loop.run_in_executor(None, descargar_sectores_spdr),
                spy_pagina_oficial(nav),
                return_exceptions=True,
            )
        finally:
            await nav.close()
    brk, brk_err = r[2], ""
    if isinstance(brk, Exception):
        brk_err, brk = str(brk), None
        print(f"BRK (CNBC): captura no disponible; se intentará conservar el último paquete validado: {brk_err}")
    errores_spy = []
    if isinstance(r[0], Exception):
        errores_spy.append(f"SPY · archivo Daily: {r[0]}")
    if isinstance(r[5], Exception):
        errores_spy.append(f"SPY · página oficial: {r[5]}")
    if errores_spy:
        print("SPY: captura actual no disponible; se intentará recuperar el último corte validado: " + " | ".join(errores_spy))
    qqq, qqq_err = r[1], ""
    if isinstance(qqq, Exception):
        qqq_err, qqq = str(qqq), None
        print(f"QQQ (Invesco): no hubo una tabla completa con la fecha visible; se rechaza la publicación: {qqq_err}")
    sector_map = {} if isinstance(r[4], Exception) else r[4]
    if isinstance(r[4], Exception): print(f"Select Sector SPDR no disponible; se usa fuente secundaria: {r[4]}")
    return dict(
        spy=None if isinstance(r[0], Exception) else r[0],
        spy_web=None if isinstance(r[5], Exception) else r[5],
        spy_err=" | ".join(errores_spy),
        qqq=qqq, qqq_err=qqq_err, brk=brk, brk_err=brk_err,
        subs=None if isinstance(r[3], Exception) else r[3],
        subs_err=str(r[3]) if isinstance(r[3], Exception) else "",
        sector_map=sector_map,
    )

# ---------- procesamiento puro (sin red) ----------
SECTORES_SPDR = {
    "XLE": "Energía", "XLB": "Materiales", "XLI": "Industrial",
    "XLY": "Consumo discrecional", "XLP": "Consumo básico", "XLV": "Salud",
    "XLF": "Finanzas", "XLK": "Tecnología",
    "XLC": "Comunicación", "XLU": "Servicios públicos", "XLRE": "Inmobiliario",
}

def descargar_sectores_spdr():
    # Precarga el motor antes de abrir hilos: evita carreras de importación de openpyxl en la primera lectura.
    import openpyxl
    # Cada Select Sector SPDR replica un sector GICS; sus posiciones identifican el sector oficial de cada acción.
    def descargar(item):
        ticker, sector = item
        fin = f"library-content/products/fund-data/etfs/us/holdings-daily-us-en-{ticker.lower()}.xlsx"
        base = "https://www.ssga.com/us/en/"
        cab = {"User-Agent": UA, "Accept": "*/*", "Referer": f"https://www.ssga.com/us/en/intermediary/etfs/state-street-select-sector-spdr-etf-{ticker.lower()}"}
        for url in (base+"intermediary/"+fin, base+"individual/"+fin, base+"institutional/etfs/"+fin, "https://www.ssga.com/"+fin):
            try:
                resp = requests.get(url, headers=cab, timeout=25)
                if resp.status_code == 200 and len(resp.content)>5000 and resp.content[:2]==b"PK":
                    raw = pd.read_excel(io.BytesIO(resp.content), header=None)
                    h = next((i for i in range(min(20,len(raw))) if "Ticker" in set(raw.iloc[i].astype(str).str.strip())), None)
                    if h is None: raise RuntimeError(f"{ticker}: no se encontró columna Ticker.")
                    df = raw.iloc[h+1:].copy(); df.columns = raw.iloc[h].astype(str).str.strip()
                    ct = col(df, ["ticker"])
                    if not ct: raise RuntimeError(f"{ticker}: falta columna Ticker.")
                    valores = df[ct].fillna("").astype(str).str.strip().str.upper()
                    return sector, [canon(t) for t in valores if t and t not in ("NAN","NONE","-","CASH","USD")]
            except requests.RequestException:
                continue
        raise RuntimeError(f"{ticker}: State Street no entregó posiciones válidas.")
    resultado = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for sector, tickers in pool.map(descargar, SECTORES_SPDR.items()):
            for ticker in tickers:
                previo = resultado.get(ticker)
                if previo and previo != sector:
                    raise RuntimeError(f"{ticker}: aparece en dos sectores SPDR ({previo} y {sector}).")
                resultado[ticker] = sector
    if len(resultado) < 450:
        raise RuntimeError(f"Mapa sectorial SPDR incompleto: {len(resultado)} acciones.")
    return resultado

def normalizar_sector_gics(valor):
    if not valor or pd.isna(valor): return None
    clave = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(valor).casefold()).encode("ascii", "ignore").decode("ascii"))
    sectores = {
        "energy": "Energía", "energia": "Energía",
        "materials": "Materiales", "basicmaterials": "Materiales", "materiales": "Materiales",
        "industrials": "Industrial", "industrial": "Industrial",
        "consumerdiscretionary": "Discrecional", "consumercyclical": "Discrecional",
        "consumodiscrecional": "Discrecional", "discrecional": "Discrecional",
        "consumerstaples": "Básico", "consumerdefensive": "Básico",
        "consumobasico": "Básico", "basico": "Básico",
        "healthcare": "Salud", "salud": "Salud",
        "financials": "Finanzas", "financialservices": "Finanzas", "finanzas": "Finanzas",
        "informationtechnology": "Tecnología", "technology": "Tecnología", "tecnologia": "Tecnología",
        "communicationservices": "Comunicación", "communications": "Comunicación", "comunicacion": "Comunicación",
        "utilities": "Utilidades", "serviciospublicos": "Utilidades", "utilidades": "Utilidades",
        "realestate": "Inmobiliario", "inmobiliario": "Inmobiliario",
    }
    return sectores.get(clave)

def resolver_sectores(S, Q, B, sector_map=None):
    # Select Sector SPDR es la fuente primaria; Yahoo completa cualquier acción nueva o fuera del S&P 500.
    resultado = {t: normalizar_sector_gics(v) for t, v in (sector_map or {}).items() if normalizar_sector_gics(v)}
    resultado.update(S.get("sectores", {}))
    tickers = set(S["w"].index) | set(Q["w"].index) | set(B["w"].index)
    faltantes = sorted(t for t in tickers if t and t != "EFECTIVO" and t not in EFEC and not str(t).startswith("__") and t not in resultado)
    if faltantes:
        import yfinance as yf
        alias_yahoo = {"FISV": "FI", "BRK": "BRK-B"}
        def ticker_yahoo(ticker):
            if ticker in alias_yahoo: return alias_yahoo[ticker]
            # No convertir el sufijo de Tokio .T en -T: Yahoo usa NNNN.T.
            if re.fullmatch(r"\d{4}(?::TYO|\.T)", ticker): return ticker.replace(":TYO", ".T")
            return ticker.replace(".", "-")
        def consultar(ticker):
            simbolo = ticker_yahoo(ticker)
            try:
                info = yf.Ticker(simbolo).info
                sector = normalizar_sector_gics(info.get("sector"))
                if not sector:
                    sector = normalizar_sector_gics(info.get("sectorDisp"))
                return ticker, sector
            except Exception:
                return ticker, None
        with ThreadPoolExecutor(max_workers=6) as pool:
            for ticker, sector in pool.map(consultar, faltantes):
                if sector: resultado[ticker] = sector
    sin_clasificar = sorted(t for t in tickers if t and t != "EFECTIVO" and t not in EFEC and not str(t).startswith("__") and t not in resultado)
    if sin_clasificar:
        raise RuntimeError("Actualización cancelada: no se pudo verificar el sector GICS de: " + ", ".join(sin_clasificar))
    print(f"Clasificación GICS verificada: {len(resultado)} símbolos empresariales; 11 sectores posibles.")
    return resultado


def normalizar_industria_yahoo(valor):
    if not valor or pd.isna(valor): return None
    bruto = str(valor).replace("&amp;", "&").strip()
    clave = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", bruto.casefold()).encode("ascii", "ignore").decode("ascii"))
    traducciones = {
        "communicationequipment": "Equipos de comunicación",
        "computerhardware": "Equipos y componentes de computación",
        "consumerelectronics": "Electrónica de consumo",
        "electroniccomponents": "Componentes electrónicos",
        "electronicscomputerdist": "Distribución de electrónica y equipos informáticos",
        "informationtechnologyservices": "Servicios de tecnología de la información",
        "scientifictechnicalinstruments": "Instrumentos científicos y técnicos",
        "semiconductorequipmentmaterials": "Equipamiento y materiales para semiconductores",
        "semiconductors": "Semiconductores",
        "softwareapplication": "Programas de aplicación",
        "softwareinfrastructure": "Programas de infraestructura",
        "softwareeinfraestructura": "Programas de infraestructura",
        "softwaredeaplicaciones": "Programas de aplicación",
        "contenidoeinformaciondeinternet": "Contenidos e información en internet",
        "productosdelhogarycuidadopersonal": "Productos para el hogar y cuidado personal",
        "solar": "Energía solar",
        "advertisingagencies": "Agencias de publicidad",
        "broadcasting": "Radiodifusión",
        "electronicgamingmultimedia": "Videojuegos y contenidos multimedia",
        "entertainment": "Entretenimiento",
        "internetcontentinformation": "Contenidos e información en internet",
        "publishing": "Editoriales",
        "telecomservices": "Servicios de telecomunicaciones",
        "apparelmanufacturing": "Fabricación de indumentaria",
        "apparelretail": "Venta minorista de indumentaria",
        "autotruckdealerships": "Concesionarios de automóviles y camiones",
        "automanufacturers": "Fabricantes de automóviles",
        "automakers": "Fabricantes de automóviles",
        "autoparts": "Autopartes",
        "departmentstores": "Tiendas departamentales",
        "footwearaccessories": "Calzado y accesorios",
        "furnishingsfixturesappliances": "Muebles, equipamiento y electrodomésticos",
        "gambling": "Juegos de azar",
        "homeimprovementretail": "Venta minorista de artículos para el hogar y refacción",
        "internetretail": "Comercio minorista por internet",
        "leisure": "Ocio y recreación",
        "lodging": "Alojamiento",
        "luxurygoods": "Artículos de lujo",
        "packagingcontainers": "Envases y embalajes",
        "personalservices": "Servicios personales",
        "recreationalvehicles": "Vehículos recreativos",
        "residentialconstruction": "Construcción residencial",
        "resortscasinos": "Centros turísticos y casinos",
        "restaurants": "Restaurantes",
        "specialtyretail": "Comercio minorista especializado",
        "textilemanufacturing": "Fabricación textil",
        "travelservices": "Servicios turísticos",
        "beveragesbrewers": "Cerveceras",
        "beveragesnonalcoholic": "Bebidas sin alcohol",
        "beverageswineriesdistilleries": "Bodegas y destilerías",
        "confectioners": "Fabricantes de golosinas",
        "discountstores": "Tiendas de descuento",
        "educationtrainingservices": "Servicios educativos y de capacitación",
        "farmproducts": "Productos agropecuarios",
        "fooddistribution": "Distribución de alimentos",
        "grocerystores": "Supermercados y almacenes",
        "householdpersonalproducts": "Productos para el hogar y cuidado personal",
        "packagedfoods": "Alimentos envasados",
        "tobacco": "Tabaco",
        "oilgasdrilling": "Perforación de petróleo y gas",
        "oilgasep": "Exploración y producción de petróleo y gas",
        "oilgasequipmentservices": "Equipos y servicios para petróleo y gas",
        "oilgasintegrated": "Petróleo y gas integrados",
        "oilgasmidstream": "Transporte y almacenamiento de petróleo y gas",
        "oilgasrefiningmarketing": "Refinación y comercialización de petróleo y gas",
        "thermalcoal": "Carbón térmico",
        "uranium": "Uranio",
        "assetmanagement": "Gestión de activos",
        "banksdiversified": "Bancos diversificados",
        "banksregional": "Bancos regionales",
        "capitalmarkets": "Mercados de capitales",
        "creditservices": "Servicios crediticios",
        "financialconglomerates": "Conglomerados financieros",
        "financialdatastockexchanges": "Datos financieros y bolsas de valores",
        "insurancebrokers": "Corredores de seguros",
        "insurancediversified": "Seguros diversificados",
        "insurancelife": "Seguros de vida",
        "insurancepropertycasualty": "Seguros patrimoniales y contra accidentes",
        "insurancereinsurance": "Reaseguros",
        "insurancespecialty": "Seguros especializados",
        "mortgagefinance": "Financiación hipotecaria",
        "shellcompanies": "Sociedades instrumentales",
        "biotechnology": "Biotecnología",
        "diagnosticsresearch": "Diagnóstico e investigación",
        "drugmanufacturersgeneral": "Fabricantes de medicamentos",
        "drugmanufacturersspecialtygeneric": "Fabricantes de medicamentos especializados y genéricos",
        "healthinformationservices": "Servicios de información sanitaria",
        "healthcareplans": "Planes de salud",
        "medicalcarefacilities": "Centros de atención médica",
        "medicaldevices": "Dispositivos médicos",
        "medicaldistribution": "Distribución de productos médicos",
        "medicalinstrumentsandsupplies": "Instrumental y suministros médicos",
        "pharmaceuticalretailers": "Farmacias minoristas",
        "aerospacedefense": "Aeroespacial y defensa",
        "airlines": "Aerolíneas",
        "airportsairservices": "Aeropuertos y servicios aeroportuarios",
        "buildingproductsequipment": "Materiales y equipos de construcción",
        "businessequipmentsupplies": "Equipos y suministros comerciales",
        "conglomerates": "Conglomerados",
        "consultingservices": "Servicios de consultoría",
        "electricalequipmentparts": "Equipos y componentes eléctricos",
        "engineeringconstruction": "Ingeniería y construcción",
        "farmheavyconstructionmachinery": "Maquinaria agrícola y de construcción pesada",
        "industrialdistribution": "Distribución industrial",
        "infrastructureoperations": "Operación de infraestructura",
        "integratedfreightlogistics": "Transporte de cargas y logística integrada",
        "marineshipping": "Transporte marítimo",
        "metalfabrication": "Fabricación metalúrgica",
        "pollutiontreatmentcontrols": "Control y tratamiento de la contaminación",
        "railroads": "Ferrocarriles",
        "rentalleasingservices": "Alquiler y arrendamiento",
        "securityprotectionservices": "Servicios de seguridad y protección",
        "specialtybusinessservices": "Servicios empresariales especializados",
        "specialtyindustrialmachinery": "Maquinaria industrial especializada",
        "staffingemploymentservices": "Servicios de empleo y selección de personal",
        "toolsaccessories": "Herramientas y accesorios",
        "trucking": "Transporte por camión",
        "wastemanagement": "Gestión de residuos",
        "agriculturalinputs": "Insumos agrícolas",
        "aluminum": "Aluminio",
        "buildingmaterials": "Materiales de construcción",
        "chemicals": "Productos químicos",
        "cokingcoal": "Carbón de coque",
        "copper": "Cobre",
        "gold": "Oro",
        "lumberwoodproduction": "Madera y productos forestales",
        "otherindustrialmetalsmining": "Otros metales industriales y minería",
        "otherpreciousmetalsmining": "Otros metales preciosos y minería",
        "paperpaperproducts": "Papel y productos de papel",
        "silver": "Plata",
        "specialtychemicals": "Productos químicos especializados",
        "steel": "Acero",
        "realestatedevelopment": "Desarrollo inmobiliario",
        "realestatediversified": "Inmobiliarias diversificadas",
        "realestateservices": "Servicios inmobiliarios",
        "reitdiversified": "Fondos inmobiliarios diversificados",
        "reithealthcarefacilities": "Fondos inmobiliarios de centros de salud",
        "reithotelmotel": "Fondos inmobiliarios de hoteles y moteles",
        "reitindustrial": "Fondos inmobiliarios industriales",
        "reitmortgage": "Fondos inmobiliarios hipotecarios",
        "reitoffice": "Fondos inmobiliarios de oficinas",
        "reitresidential": "Fondos inmobiliarios residenciales",
        "reitretail": "Fondos inmobiliarios minoristas",
        "reitspecialty": "Fondos inmobiliarios especializados",
        "utilitiesdiversified": "Servicios públicos diversificados",
        "utilitiesindependentpowerproducers": "Productores independientes de energía",
        "utilitiesregulatedelectric": "Servicios eléctricos regulados",
        "utilitiesregulatedgas": "Servicios de gas regulados",
        "utilitiesregulatedwater": "Servicios de agua regulados",
        "utilitiesrenewable": "Servicios de energía renovable",
    }
    if bruto in traducciones.values(): return bruto
    return traducciones.get(clave, "Otra industria")


def resolver_industrias(tickers, existentes=None):
    """Completa la industria desde Yahoo Finance; conserva el caché y no bloquea la publicación."""
    placeholders = {"", "—", "-", "n/a", "na", "none", "null"}
    resultado = {
        str(t): str(v).strip()
        for t, v in (existentes or {}).items()
        if v is not None and str(v).strip().casefold() not in placeholders
    }
    # Reprocesa también los nombres del caché: evita conservar etiquetas inglesas de versiones anteriores.
    resultado = {ticker: normalizar_industria_yahoo(industria) or industria for ticker, industria in resultado.items()}
    alias_yahoo = {"FISV": "FI", "BRK": "BRK-B"}
    def ticker_yahoo(ticker):
        if ticker in alias_yahoo: return alias_yahoo[ticker]
        if re.match(r"^\d{4}:TYO$", ticker): return ticker.replace(":TYO", ".T")
        return ticker.replace(".", "-")
    pendientes = sorted({
        str(t).strip().upper() for t in tickers
        if t and str(t).strip().upper() not in resultado
        and str(t).strip().upper() not in EFEC
        and not str(t).strip().upper().startswith("__")
    })
    if pendientes:
        try:
            import yfinance as yf
            def consultar(ticker):
                try:
                    info = yf.Ticker(ticker_yahoo(ticker)).info
                    industria = normalizar_industria_yahoo(info.get("industryDisp") or info.get("industry") or info.get("industryKey"))
                    return ticker, industria or "—", None
                except Exception as exc:
                    return ticker, "—", f"{type(exc).__name__}: {str(exc)[:150]}"
            with ThreadPoolExecutor(max_workers=8) as pool:
                consultas = list(pool.map(consultar, pendientes))
            resultado.update({ticker: industria for ticker, industria, _ in consultas})
            errores = [f"{ticker}: {error}" for ticker, industria, error in consultas if error]
            verificadas = sum(industria != "—" for _, industria, _ in consultas)
            print(f"Industrias Yahoo Finance: {verificadas}/{len(consultas)} verificadas.")
            if errores:
                print("Diagnóstico de industria (muestra): " + " | ".join(errores[:3]))
        except Exception as exc:
            resultado.update({ticker: "—" for ticker in pendientes})
            print(f"No se pudo consultar Yahoo Finance para industrias: {type(exc).__name__}: {str(exc)[:180]}")
    for ticker in tickers:
        if ticker and not str(ticker).startswith("__") and str(ticker).upper() not in EFEC:
            resultado.setdefault(str(ticker).upper(), "—")
    return resultado


def _verificar_enlace_ir(url):
    """Confirma HTTPS y que el destino final sea realmente una página de IR."""
    valor = str(url or "").strip()
    if not valor:
        return None, True
    if not urlparse(valor).scheme:
        valor = "https://" + valor.lstrip("/")
    partes = urlparse(valor)
    if partes.scheme.lower() not in ("http", "https") or not partes.netloc:
        return None, True

    respuesta = None
    try:
        respuesta = requests.get(
            valor,
            headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*"},
            timeout=(4, 8), allow_redirects=True, stream=True
        )
        estado = respuesta.status_code
        destino = str(getattr(respuesta, "url", valor) or valor)
        if estado in (401, 403, 408, 425, 429) or estado >= 500:
            return None, False
        if not 200 <= estado < 400:
            return None, True

        final = urlparse(destino)
        if final.scheme.lower() != "https" or not final.netloc:
            return None, True

        # Un dominio o una ruta de IR identifican el destino sin descargar toda la página.
        ubicacion = final.netloc + final.path
        tiene_marca_ir = bool(re.search(
            r"(?:^|[./_-])(?:investors?|ir|shareholders?|stockholders?)(?=$|[./_-])",
            ubicacion, re.I
        )) or bool(re.search(r"\binvrel\b", final.query, re.I))
        portal_gpc = (
            final.netloc.lower().endswith("genpt.com")
            and final.path.rstrip("/").lower() == "/overview"
        )
        if tiene_marca_ir or portal_gpc:
            return destino, True

        # Para dominios corporativos genéricos, comprobar el título y el contenido.
        contenido = bytearray()
        for bloque in respuesta.iter_content(chunk_size=32768):
            if bloque:
                contenido.extend(bloque)
                if len(contenido) >= 180_000:
                    break
        if not contenido:
            return None, False

        from html import unescape
        documento = bytes(contenido).decode(
            getattr(respuesta, "encoding", None) or "utf-8", errors="ignore"
        )
        coincidencia_titulo = re.search(
            r"<title[^>]*>(.*?)</title>", documento, re.I | re.S
        )
        titulo = unescape(re.sub(
            r"<[^>]+>", " ", coincidencia_titulo.group(1) if coincidencia_titulo else ""
        ))
        texto = unescape(re.sub(r"<[^>]+>", " ", documento))
        titulo = re.sub(r"\s+", " ", titulo).strip()
        texto = re.sub(r"\s+", " ", texto).strip().lower()

        if re.search(r"\b(?:page not found|404 not found|site not found)\b", titulo, re.I):
            return None, True
        if re.search(
            r"\binvestor(?:s)? relations\b|\binvestor center\b|\binvestors\b|"
            r"\bshareholder relations\b|\bstockholder relations\b",
            titulo, re.I
        ):
            return destino, True

        indicadores = (
            "quarterly results", "financial results", "annual reports",
            "financial reports", "stock information", "shareholder services",
            "sec filings", "investor contacts", "events & presentations"
        )
        presentes = sum(indicador in texto for indicador in indicadores)
        if "investor relations" in texto and presentes >= 2:
            return destino, True
        return None, True
    except requests.RequestException:
        return None, False
    except Exception:
        return None, False
    finally:
        if respuesta is not None:
            try:
                respuesta.close()
            except Exception:
                pass


def _enlace_ir_desde_homepage(homepage):
    """Busca un enlace IR explícito dentro del sitio corporativo informado por el emisor."""
    valor = str(homepage or "").strip()
    if not valor:
        return None, True
    if not urlparse(valor).scheme:
        valor = "https://" + valor.lstrip("/")
    try:
        respuesta = requests.get(
            valor,
            headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,*/*"},
            timeout=(4, 10), allow_redirects=True, stream=True
        )
        estado, destino = respuesta.status_code, respuesta.url
        if estado == 429 or estado >= 500:
            respuesta.close()
            return None, False
        if not 200 <= estado < 400:
            respuesta.close()
            return None, True
        contenido = bytearray()
        for bloque in respuesta.iter_content(chunk_size=65536):
            if bloque:
                contenido.extend(bloque)
                if len(contenido) >= 1_500_000:
                    break
        respuesta.close()
        from lxml import html
        documento = html.fromstring(bytes(contenido), base_url=destino)
        candidatos = []
        patron = re.compile(r"\binvestor(?:s)?(?:\s+relations?)?\b|\bshareholders?(?:\s+information|\s+center)?\b", re.I)
        for enlace in documento.xpath("//a[@href]"):
            etiqueta = re.sub(r"\s+", " ", " ".join(enlace.itertext()) or enlace.get("aria-label") or enlace.get("title") or "").strip()
            if not patron.search(etiqueta):
                continue
            href = str(enlace.get("href") or "").strip()
            if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
                continue
            destino_ir = urljoin(str(destino), href)
            clave = etiqueta.casefold()
            prioridad = 0 if "investor relations" in clave else 1 if "investors" in clave else 2
            candidatos.append((prioridad, destino_ir))
        if candidatos:
            candidatos.sort(key=lambda x: x[0])
            return candidatos[0][1], True
        return None, True
    except requests.RequestException:
        return None, False
    except Exception:
        return None, True


# Directorio central de destinos oficiales de Relaciones con Inversores.
# Se aplica a símbolos nuevos o sin URL; los demás se descubren dinámicamente desde Yahoo Finance.
IR_OFICIALES = {
    "AAPL": "https://investor.apple.com/investor-relations/",
    "GOOG": "https://abc.xyz/investor/",
    "NVDA": "https://investor.nvidia.com/",
    "AMZN": "https://ir.aboutamazon.com/",
    "META": "https://investor.atmeta.com/home/default.aspx",
    "AVGO": "https://investors.broadcom.com/",
    "TSLA": "https://ir.tesla.com/",
    "MU": "https://investors.micron.com/overview/",
    "WMT": "https://stock.walmart.com/",
    "LLY": "https://investor.lilly.com/investor-relations",
    "COST": "https://investor.costco.com/",
    "CSCO": "https://investor.cisco.com/",
    "PLTR": "https://investors.palantir.com/",
    "PANW": "https://investors.paloaltonetworks.com/",
    "V": "https://investor.visa.com/",
    "XOM": "https://investor.exxonmobil.com/",
    "JNJ": "https://investor.jnj.com/",
    "CRWD": "https://ir.crowdstrike.com/",
    "AMGN": "https://investors.amgen.com/",
    "TXN": "https://investor.ti.com/",
    "AMAT": "https://ir.appliedmaterials.com/",
    "NFLX": "https://ir.netflix.net/",
    "MA": "https://investor.mastercard.com/",
    "ABBV": "https://investors.abbvie.com/",
    "GILD": "https://investors.gilead.com/",
    "GPC": "https://www.genpt.com/overview",
    "QCOM": "https://investor.qualcomm.com/",
    "HD": "https://ir.homedepot.com/",
    "VRTX": "https://investors.vrtx.com/",
    "CB": "https://investors.chubb.com/",
    "MRVL": "https://investor.marvell.com/",
    "ADP": "https://investors.adp.com/",
    "SBUX": "https://investor.starbucks.com/",
    "RTX": "https://investors.rtx.com/",
    "STX": "https://investors.seagate.com/",
    "FTNT": "https://investor.fortinet.com/",
    "CAT": "https://investors.caterpillar.com/",
    "TMO": "https://ir.thermofisher.com/",
    "WDC": "https://investor.wdc.com/",
    "BKNG": "https://ir.bookingholdings.com/",
    "APP": "https://investors.applovin.com/",
    "MCO": "https://ir.moodys.com/",
    "OXY": "https://www.oxy.com/investors/",
    "DIS": "https://thewaltdisneycompany.com/investor-relations/",
    "MRNA": "https://investors.modernatx.com/",
    "CSX": "https://investors.csx.com/",
    "ANET": "https://investors.arista.com/",
    "APH": "https://investor.amphenol.com/",
    "ORCL": "https://investor.oracle.com/",
    "CEG": "https://investors.constellationenergy.com/",
    "MDLZ": "https://ir.mondelezinternational.com/",
    "CDNS": "https://investor.cadence.com/",
    "ABT": "https://www.abbottinvestor.com/",
    "UNP": "https://investor.unionpacific.com/",
    "SNPS": "https://investor.synopsys.com/",
    "MNST": "https://investors.monsterbevcorp.com/",
    "DE": "https://investor.deere.com/",
    "BLK": "https://ir.blackrock.com/",
    "PFE": "https://investors.pfizer.com/",
    "ASML": "https://www.asml.com/en/investors",
    "NXPI": "https://investors.nxp.com/",
    "DASH": "https://ir.doordash.com/",
    "CRM": "https://investor.salesforce.com/",
    "ROST": "https://investors.rossstores.com/",
    "SPGI": "https://investor.spglobal.com/",
    "DDOG": "https://investors.datadoghq.com/",
    "FAST": "https://investor.fastenal.com/",
    "PCAR": "https://investors.paccar.com/",
    "PGR": "https://investor.progressive.com/",
    "ETN": "https://www.eaton.com/us/en-us/company/investor-relations.html",
    "UBER": "https://investor.uber.com/",
    "MCK": "https://investor.mckesson.com/",
    "PLD": "https://ir.prologis.com/",
    "DAL": "https://ir.delta.com/",
    "NEM": "https://investors.newmont.com/",
    "PH": "https://investors.parker.com/",
    "CME": "https://investor.cmegroup.com/",
    "XEL": "https://investors.xcelenergy.com/",
    "COF": "https://investor.capitalone.com/",
    "SYK": "https://investors.stryker.com/",
    "PYPL": "https://investor.pypl.com/",
    # Directorio ampliado: emisores con página oficial de Relaciones con Inversores.
    "8001.T": "https://www.itochu.co.jp/en/ir/",
    "8002.T": "https://www.marubeni.com/en/ir/",
    "8031.T": "https://www.mitsui.com/jp/en/ir/",
    "8053.T": "https://www.sumitomocorp.com/en/jp/ir/",
    "8058.T": "https://www.mitsubishicorp.com/jp/en/ir/",
    "8766.T": "https://www.tokiomarinehd.com/en/ir/",
    "8053:TYO": "https://www.sumitomocorp.com/en/jp/ir/",
    "SPCX": "https://ir.spacex.com/investors/",
    "8058:TYO": "https://www.mitsubishicorp.com/jp/en/ir/",
    "8766:TYO": "https://www.tokiomarinehd.com/en/ir/",
    "ACGL": "https://ir.archgroup.com/overview/",
    "ARES": "https://www.ir.ares.com/",
    "ERIE": "https://www.erieinsurance.com/investors",
    "EXC": "https://investors.exeloncorp.com/",
    "NWS": "https://investors.newscorp.com/",
    "SCHW": "https://www.aboutschwab.com/investor-relations",
    "BA": "https://investors.boeing.com/investors/overview/",
    "DHI": "https://investor.drhorton.com/",
    "RMD": "https://investor.resmed.com/",
    "TFC": "https://ir.truist.com/",
    "TTWO": "https://www.take2games.com/ir",
    "A": "https://www.investor.agilent.com/overview/default.aspx",
    "ABNB": "https://investors.airbnb.com/home/default.aspx",
    "ADBE": "https://www.adobe.com/investor-relations.html",
    "ADI": "https://investor.analog.com/",
    "ADSK": "https://investors.autodesk.com/",
    "AFL": "https://investors.aflac.com/home/default.aspx",
    "AKAM": "https://www.akamai.com/company/investor-relations",
    "ALAB": "https://ir.asteralabs.com/",
    "ALGN": "https://investor.aligntech.com/",
    "ALL": "https://www.allstateinvestors.com/",
    "AME": "https://investors.ametek.com/",
    "AMP": "https://ir.ameriprise.com/overview/default.aspx",
    "AMT": "https://americantower.gcs-web.com/",
    "AOS": "https://investor.aosmith.com/",
    "APA": "https://investor.apacorp.com/",
    "APD": "https://investors.airproducts.com/",
    "ARM": "https://investors.arm.com/",
    "AWK": "https://ir.amwater.com/",
    "AXON": "https://investor.axon.com/",
    "AZO": "https://about.autozone.com/investor-overview",
    "BDX": "https://investors.bd.com/",
    "BEN": "https://investors.franklintempleton.com/investor-relations/investor-home/default.aspx",
    "BIIB": "https://investors.biogen.com/",
    "BKR": "https://investors.bakerhughes.com/",
    "BRO": "https://investor.bbrown.com/",
    "BXP": "https://investors.bxp.com/",
    "CASY": "https://investor.caseys.com/",
    "CCEP": "https://ir.cocacolaep.com/",
    "CCI": "https://investor.crowncastle.com/",
    "CDW": "https://investor.cdw.com/overview/default.aspx",
    "CFG": "https://investor.citizensbank.com/",
    "CHTR": "https://ir.charter.com/",
    "CINF": "https://investors.cinfin.com/",
    "CL": "https://investor.colgatepalmolive.com/",
    "CMCSA": "https://www.cmcsa.com/investors",
    "CNP": "https://investors.centerpointenergy.com/",
    "COHR": "https://investor.coherent.com/",
    "COO": "https://investor.coopercos.com/",
    "CPAY": "https://investor.corpay.com/",
    "CPRT": "https://investor.copart.com/",
    "CRL": "https://ir.criver.com/",
    "CSGP": "https://investors.costargroup.com/",
    "CVNA": "https://investors.carvana.com/",
    "DELL": "https://investors.delltechnologies.com/",
    "DLR": "https://investor.digitalrealty.com/",
    "DOV": "https://investors.dovercorporation.com/",
    "DOW": "https://investors.dow.com/",
    "DPZ": "https://ir.dominos.com/",
    "DRI": "https://investor.darden.com/",
    "EBAY": "https://investors.ebayinc.com/",
    "ECHO": "https://ir.echostar.com/",
    "ELV": "https://ir.elevancehealth.com/",
    "ERIE": "https://www.erieinsurance.com/investors",
    "ES": "https://investors.eversource.com/",
    "ESS": "https://investors.essex.com/",
    "EVRG": "https://investors.evergy.com/",
    "EXC": "https://investors.exeloncorp.com/",
    "EXE": "https://investors.expandenergy.com/",
    "EXR": "https://investor.extraspace.com/",
    "F": "https://shareholder.ford.com/",
    "FANG": "https://ir.diamondbackenergy.com/",
    "FDS": "https://investor.factset.com/",
    "FDX": "https://investors.fedex.com/",
    "FDXF": "https://ir.fedexfreight.com/",
    "FIS": "https://investor.fisglobal.com/",
    "FISV": "https://investors.fiserv.com/",
    "FITB": "https://ir.53.com/",
    "FIX": "https://investors.comfortsystemsusa.com/",
    "FLEX": "https://investors.flex.com/",
    "GDDY": "https://investors.godaddy.net/",
    "GEHC": "https://investor.gehealthcare.com/",
    "GLW": "https://investor.corning.com/",
    "GM": "https://investor.gm.com/",
    "GNRC": "https://investors.generac.com/",
    "GPN": "https://investors.globalpayments.com/",
    "GWW": "https://invest.grainger.com/",
    "HAL": "https://investor.halliburton.com/",
    "HAS": "https://investor.hasbro.com/",
    "HBAN": "https://ir.huntington.com/",
    "HCA": "https://investor.hcahealthcare.com/",
    "HLT": "https://ir.hilton.com/",
    "HOOD": "https://investors.robinhood.com/",
    "HPE": "https://investors.hpe.com/",
    "HPQ": "https://investor.hp.com/",
    "HST": "https://www.hosthotels.com/investors/",
    "HUM": "https://investors.humana.com/",
    "IFF": "https://investor.iff.com/",
    "ILMN": "https://investor.illumina.com/",
    "INCY": "https://investor.incyte.com/",
    "IR": "https://investors.irco.com/",
    "IRM": "https://investors.ironmountain.com/",
    "ISRG": "https://isrg.intuitive.com/",
    "IT": "https://investor.gartner.com/",
    "JKHY": "https://investors.jackhenry.com/",
    "KEY": "https://investor.key.com/",
    "KEYS": "https://investor.keysight.com/",
    "KIM": "https://investors.kimcorealty.com/",
    "KMB": "https://investors.kimberly-clark.com/",
    "KMI": "https://ir.kindermorgan.com/",
    "LDOS": "https://investors.leidos.com/",
    "LH": "https://investor.labcorp.com/",
    "LHX": "https://investors.l3harris.com/",
    "LII": "https://investor.lennox.com/",
    "LMT": "https://investors.lockheedmartin.com/",
    "LRCX": "https://investor.lamresearch.com/",
    "LUV": "https://ir.southwest.com/",
    "LVS": "https://investor.sands.com/",
    "LYV": "https://investors.livenationentertainment.com/",
    "MAR": "https://marriott.gcs-web.com/investor-relations",
    "MCD": "https://corporate.mcdonalds.com/corpmcd/investors.html",
    "MCHP": "https://investor.microchip.com/",
    "MDT": "https://investor.medtronic.com/",
    "MELI": "https://investor.mercadolibre.com/",
    "MET": "https://investor.metlife.com/",
    "MGM": "https://investors.mgmresorts.com/",
    "MKC": "https://ir.mccormick.com/",
    "MMM": "https://investors.3m.com/",
    "MOS": "https://investors.mosaicco.com/",
    "MPC": "https://ir.marathonpetroleum.com/",
    "MSCI": "https://ir.msci.com/",
    "MSTR": "https://www.strategy.com/investor-relations",
    "MTB": "https://ir.mtb.com/",
    "MTD": "https://ir.mt.com/",
    "NDAQ": "https://ir.nasdaq.com/",
    "NDSN": "https://investors.nordson.com/",
    "NOC": "https://investor.northropgrumman.com/",
    "NOW": "https://investors.servicenow.com/",
    "NRG": "https://investors.nrg.com/",
    "NVR": "https://investor.nvrinc.com/",
    "NWS": "https://investors.newscorp.com/",
    "ON": "https://investor.onsemi.com/",
    "ORLY": "https://investor.oreillyauto.com/",
    "OTIS": "https://investors.otis.com/",
    "PDD": "https://investor.pddholdings.com/",
    "PFG": "https://investors.principal.com/",
    "PKG": "https://investors.packagingcorp.com/",
    "PNC": "https://investor.pnc.com/",
    "PNR": "https://investors.pentair.com/",
    "PSX": "https://investor.phillips66.com/",
    "REG": "https://investors.regencycenters.com/",
    "REGN": "https://investor.regeneron.com/",
    "RJF": "https://ir.raymondjames.com/",
    "RKLB": "https://investors.rocketlabcorp.com/",
    "RKT": "https://ir.rocketcompanies.com/",
    "RL": "https://investor.ralphlauren.com/",
    "ROK": "https://investors.rockwellautomation.com/",
    "ROL": "https://investors.rollins.com/",
    "ROP": "https://investors.ropertech.com/",
    "RSG": "https://investor.republicservices.com/",
    "RVTY": "https://investors.revvity.com/",
    "SCHW": "https://www.aboutschwab.com/investor-relations",
    "SJM": "https://investors.jmsmucker.com/",
    "SKYD": "https://ir.skydance.com/",
    "SLB": "https://investor.slb.com/",
    "SN": "https://ir.sharkninja.com/",
    "SNDK": "https://investor.sandisk.com/",
    "SPG": "https://investors.simon.com/",
    "STE": "https://investors.steris.com/",
    "STT": "https://investors.statestreet.com/",
    "SWK": "https://ir.stanleyblackanddecker.com/",
    "TDG": "https://investor.transdigm.com/",
    "TDY": "https://investor.teledyne.com/",
    "TEL": "https://investors.te.com/",
    "TER": "https://investor.teradyne.com/",
    "TJX": "https://investors.tjx.com/",
    "TPR": "https://investors.tapestry.com/",
    "TRGP": "https://ir.targaresources.com/",
    "TRI": "https://ir.thomsonreuters.com/",
    "TRMB": "https://investor.trimble.com/",
    "TROW": "https://investors.troweprice.com/",
    "TSCO": "https://ir.tractorsupply.com/",
    "TWLO": "https://investors.twilio.com/",
    "UAL": "https://ir.united.com/",
    "UHS": "https://ir.uhs.com/investor-overview",
    "USB": "https://ir.usbank.com/",
    "VICI": "https://investors.viciproperties.com/",
    "VRSK": "https://ir.verisk.com/",
    "VRSN": "https://investor.verisign.com/",
    "VTRS": "https://investor.viatris.com/",
    "WAB": "https://ir.wabteccorp.com/",
    "WAT": "https://investor.waters.com/",
    "WEC": "https://investor.wecenergygroup.com/",
    "WM": "https://investors.wm.com/",
    "WMB": "https://investor.williams.com/",
    "WRB": "https://ir.berkley.com/",
    "WST": "https://investor.westpharma.com/",
    "WTW": "https://ir.wtwco.com/",
    "WY": "https://investor.weyerhaeuser.com/",
    "WYNN": "https://investors.wynnresorts.com/",
    "HONA": "https://investor.honeywellaerospace.com/",
    "VMRK": "https://investors.vivmarkresidential.com/",
    "VYLR": "https://www.vylor.com/en/investors/",

}


def resolver_enlaces_ir(tickers, existentes=None, reintentar_sin_ir=False):
    """Obtiene y conserva destinos oficiales de IR; permite reintentar cachés negativos."""
    universo = list(dict.fromkeys(str(t).strip().upper() for t in tickers if t))
    if isinstance(existentes, dict):
        cache_normalizado = {str(k).strip().upper(): v for k, v in existentes.items()}
    elif isinstance(existentes, list):
        cache_normalizado = {str(t).strip().upper(): v for t, v in zip(tickers, existentes)}
    else:
        cache_normalizado = {}
    # El caché se limita al universo vigente: no conserva emisores retirados.
    resultado = {ticker: cache_normalizado[ticker] for ticker in universo if ticker in cache_normalizado}
    alias_yahoo = {"FISV": "FI", "BRK": "BRK-B"}

    def ticker_yahoo(ticker):
        if ticker in alias_yahoo:
            return alias_yahoo[ticker]
        if re.match(r"^[0-9]{4}:TYO$", ticker):
            return ticker.replace(":TYO", ".T")
        return ticker.replace(".", "-")

    negativos_previos = {ticker for ticker in universo if resultado.get(ticker) == "__SIN_IR__"}
    # El directorio del código prevalece sobre URLs antiguas del caché.
    for ticker in universo:
        if ticker in IR_OFICIALES:
            resultado[ticker] = IR_OFICIALES[ticker]

    # Revalidar también los enlaces ya existentes: el caché no vuelve confiable una URL obsoleta.
    enlaces = [
        (ticker, url) for ticker, url in resultado.items()
        if isinstance(url, str) and url.lower().startswith(("http://", "https://"))
    ]
    descartados, inconclusos = [], []

    def comprobar_enlace(item):
        ticker, url = item
        try:
            validada, completa = _verificar_enlace_ir(url)
            return ticker, url, validada, completa
        except Exception:
            return ticker, url, None, False

    if enlaces:
        with ThreadPoolExecutor(max_workers=12) as pool:
            comprobaciones = list(pool.map(comprobar_enlace, enlaces))
        for ticker, url, validada, completa in comprobaciones:
            if validada:
                resultado[ticker] = validada
            elif completa:
                resultado[ticker] = None
                descartados.append(ticker)
            else:
                # Una denegación temporal o un bloqueo automático no justifica borrar el enlace.
                resultado[ticker] = url
                inconclusos.append(ticker)
        print(
            f"Auditoría IR: {len(enlaces)} destinos revisados; "
            f"{len(enlaces) - len(descartados) - len(inconclusos)} confirmados, "
            f"{len(descartados)} descartados y {len(inconclusos)} sin respuesta concluyente."
        )
        if descartados:
            print("Símbolos con destino IR descartado: " + ", ".join(descartados[:30]))
        if inconclusos:
            print("Símbolos con verificación IR pendiente por bloqueo o error temporal: "
                  + ", ".join(inconclusos[:30]))

    pendientes = [
        ticker for ticker in universo
        if (
            ticker not in EFEC and not ticker.startswith("__")
            and (
                ticker not in resultado or resultado[ticker] is None
                or (reintentar_sin_ir and resultado[ticker] == "__SIN_IR__")
            )
        )
    ]
    if not pendientes:
        sin_ir_actuales = [
            ticker for ticker in universo
            if ticker not in EFEC and not ticker.startswith("__")
            and not (isinstance(resultado.get(ticker), str) and resultado[ticker].startswith("https://"))
        ]
        if sin_ir_actuales:
            print("Símbolos sin página IR identificada: " + ", ".join(sin_ir_actuales[:40]))
        return resultado

    try:
        import yfinance as yf

        def consultar(ticker):
            max_intentos = 1 if ticker in negativos_previos else 3
            for intento in range(max_intentos):
                try:
                    info = yf.Ticker(ticker_yahoo(ticker)).info
                    url = info.get("irWebsite") if isinstance(info, dict) else None
                    if url:
                        validada, completa = _verificar_enlace_ir(url)
                        if validada:
                            return ticker, validada, True
                        if not completa:
                            raise RuntimeError("No se pudo comprobar irWebsite")
                    homepage = info.get("website") if isinstance(info, dict) else None
                    enlace, completa = _enlace_ir_desde_homepage(homepage)
                    if not completa:
                        raise RuntimeError("No se pudo consultar el sitio corporativo")
                    if not enlace:
                        return ticker, None, True
                    validada, completa = _verificar_enlace_ir(enlace)
                    return ticker, validada, completa
                except Exception:
                    if intento == max_intentos - 1:
                        return ticker, None, False
                    time.sleep(1.5 * (intento + 1))

        # Menos concurrencia y reintentos para evitar bloqueos transitorios del perfil de Yahoo.
        with ThreadPoolExecutor(max_workers=4) as pool:
            consultas = list(pool.map(consultar, pendientes))
        for ticker, url, completa in consultas:
            if completa:
                resultado[ticker] = url if url else "__SIN_IR__"
        verificados = sum(isinstance(url, str) and url.startswith("https://") for url in resultado.values())
        errores = [ticker for ticker, _, completa in consultas if not completa]
        sin_ir_tickers = [
            ticker for ticker in universo
            if ticker not in EFEC and not ticker.startswith("__")
            and not (isinstance(resultado.get(ticker), str) and resultado[ticker].startswith("https://"))
        ]
        print(
            f"Relaciones con inversores: {verificados} enlaces oficiales registrados; "
            f"{len(sin_ir_tickers)} emisores sin URL IR; {len(errores)} consultas pendientes "
            f"de reintento de {len(pendientes)} símbolos."
        )
        if sin_ir_tickers:
            print("Símbolos sin página IR identificada: " + ", ".join(sin_ir_tickers[:40]))
        if errores:
            print("Perfiles IR pendientes por error de consulta: " + ", ".join(errores[:8]))
    except Exception as exc:
        print(f"No se pudieron consultar enlaces IR: {type(exc).__name__}: {str(exc)[:160]}")
    return resultado


def proc_spy(b):
    raw = pd.read_excel(io.BytesIO(b), header=None)
    fecha = next((iso(m.group(1)) for v in raw.head(12).to_numpy().ravel() for m in [re.search(r"As\s+of\s+(\d{1,2}-[A-Za-z]{3}-\d{2,4})", str(v), re.I)] if m), None)
    if not fecha: raise RuntimeError("SPY: el archivo de State Street no informa una fecha de posiciones.")
    h = next((i for i in range(min(20, len(raw))) if "Ticker" in set(raw.iloc[i].astype(str).str.strip())), None)
    if h is None: raise RuntimeError("SPY: no se encontró el encabezado oficial de posiciones.")
    df = raw.iloc[h + 1:].copy()
    df.columns = raw.iloc[h].astype(str).str.strip()
    requeridas = {"Ticker", "Name", "Weight"}
    if not requeridas.issubset(df.columns): raise RuntimeError(f"SPY: faltan columnas oficiales: {sorted(requeridas - set(df.columns))}.")
    filas_vacias = df.apply(lambda c: c.isna() | c.astype(str).str.strip().eq("")).all(axis=1)
    if filas_vacias.any():
        df = df.iloc[:int(np.flatnonzero(filas_vacias.to_numpy())[0])].copy()
    cv, cs = col(df, ["marketvaluebase", "marketvalue"]), col(df, ["sector"])
    columnas = ["Ticker", "Name", "Weight"] + ([cv] if cv else []) + ([cs] if cs and cs not in ("Ticker", "Name", "Weight", cv) else [])
    df = df[columnas].copy()
    if cv: df = df.rename(columns={cv: "Valor mercado"})
    if cs: df = df.rename(columns={cs: "Sector fuente"})
    df["Ticker"] = df["Ticker"].fillna("").astype(str).str.strip().str.upper()
    df.loc[df["Ticker"].isin(("NAN", "NONE", "N/A")), "Ticker"] = ""
    df["Name"] = df["Name"].fillna("").astype(str).str.strip()
    tiene_peso = df["Weight"].fillna("").astype(str).str.strip().ne("")
    presentes = df["Ticker"].ne("") | df["Name"].ne("") | tiene_peso
    df = df[presentes].copy()
    if df.empty: raise RuntimeError("SPY: la tabla no contiene posiciones.")
    df["Weight"], peso_sin_tna = _completar_posicion_sin_tna(df, "SPY", spy=True)
    nombre = df["Name"].str.upper().str.replace("&AMP;", "&", regex=False)
    dividendos = nombre.str.contains(r"\bPENDING\s+DIVIDENDS?\b", regex=True)
    dividendos_retenidos = dividendos & pd.to_numeric(df["Weight"], errors="coerce").abs().gt(1e-12)
    dividendos_pendientes = dividendos & ~dividendos_retenidos
    contra_futuro = nombre.str.match(r"^\s*CONTRA\s+FUTURE\b", na=False)
    futuros = nombre.str.contains(r"\bFUTURES?\b", regex=True, na=False)
    pesos_numericos = pd.to_numeric(df["Weight"], errors="coerce")
    negativos = pesos_numericos.lt(-1e-12)
    if (negativos & ~contra_futuro).any():
        filas = df.loc[negativos & ~contra_futuro, ["Ticker", "Name", "Weight"]].head(5).to_dict("records")
        raise RuntimeError(f"SPY: hay pesos negativos fuera de filas CONTRA FUTURE identificadas: {filas}.")
    if (negativos & contra_futuro).any():
        futuros_positivos = futuros & ~contra_futuro & pesos_numericos.gt(0)
        if not futuros_positivos.any():
            raise RuntimeError("SPY: hay contra-futuros negativos sin ningún futuro positivo que los compense.")
        neto_futuros = float(pesos_numericos.loc[futuros].sum())
        if neto_futuros < -1e-6:
            raise RuntimeError(
                f"SPY: la exposición acumulada de futuros/contra-futuros es negativa "
                f"({neto_futuros:+.8f}%); no se puede representar en la cartera larga."
            )
    efectivo_auxiliar = nombre.str.match(
        r"^(?:(?:CASH|CURRENCY)\s+COLLATERAL|SYNTHETIC\s+CASH)\b", na=False
    )
    cash = (
        nombre.isin(("US DOLLAR", "USD", "CASH", "CASH & EQUIVALENTS"))
        | efectivo_auxiliar | df["Ticker"].isin(EFEC) | dividendos_retenidos
    ) & ~dividendos_pendientes
    df.loc[cash, "Ticker"] = ""
    _duplicados(df, "Ticker", "SPY")
    especial = ~cash & ~dividendos & ~futuros & (
        df["Ticker"].eq("")
        | df["Ticker"].str.match(r"^(?:\d+$|-)")
        | nombre.str.match(r"^CONTRA\b", na=False)
    )
    emp = df[~cash & ~especial & ~futuros].copy()
    emp = emp[~dividendos.loc[emp.index]]
    emp["T"] = emp["Ticker"].map(canon)
    w, n = emp.groupby("T")["Weight"].sum(), emp.groupby("T")["Name"].first()
    if futuros.any():
        w.loc["__SPY_FUTUROS"] = float(pesos_numericos.loc[futuros].sum())
        n.loc["__SPY_FUTUROS"] = "SPY · futuros netos"
    sectores = (emp.groupby("T")["Sector fuente"].first().map(normalizar_sector_gics).dropna().to_dict()
                if "Sector fuente" in emp else {})
    if dividendos_pendientes.any():
        clave = "__SPY_DIVIDENDOS_PENDIENTES"
        w.loc[clave] = float(df.loc[dividendos_pendientes, "Weight"].sum())
        n.loc[clave] = "SPY · dividendos pendientes"
    esp = df[especial].copy()
    for _, row in esp.iterrows():
        detalle = row["Ticker"] or row["Name"] or "sin símbolo ni nombre"
        clave = _clave_categoria("SPY", "ESPECIAL", detalle)
        w.loc[clave] = float(w.get(clave, 0.0)) + float(row["Weight"])
        n.loc[clave] = f"SPY · posición especial ({detalle})"
    raro = float(esp["Weight"].sum())
    if raro > UMBRAL_DESCONOCIDO:
        raise RuntimeError(f"SPY: {raro:.2f}% está en posiciones especiales o sin clasificar; revisión requerida.")
    peso_efectivo = float(df.loc[cash, "Weight"].sum())
    peso_dividendos = float(df.loc[dividendos_pendientes, "Weight"].sum())
    peso_posiciones = float(df.loc[~cash & ~dividendos & ~especial & ~futuros, "Weight"].sum())
    bruto = float(df["Weight"].sum())
    ajuste_neto = 100.0 - bruto
    # Se conservan los pesos oficiales. Una diferencia pequeña se identifica como
    # ajuste neto no desglosado, con signo; nunca se prorratean las posiciones.
    if ajuste_neto < -1e-6 and abs(ajuste_neto) <= TOL_FUENTE + 1e-6:
        clave_ajuste = "__SPY_AJUSTE_NETO_NO_DESGLOSADO"
        if clave_ajuste in w.index:
            raise RuntimeError("SPY: la clave reservada para el ajuste neto ya existe en las posiciones.")
        w.loc[clave_ajuste] = ajuste_neto
        n.loc[clave_ajuste] = "SPY · ajuste neto no desglosado"
    diagnostico = {
        "posiciones": peso_posiciones,
        "efectivo": peso_efectivo,
        "dividendos": peso_dividendos,
        "especiales": raro,
        "futuros": float(pesos_numericos.loc[futuros].sum()),
        "ajuste_neto": ajuste_neto,
        "filas_control": df.loc[cash | dividendos | especial | futuros, ["Ticker", "Name", "Weight"]].to_dict("records"),
    }
    top_pesos = sorted((float(x) for x in emp["Weight"].tolist()), reverse=True)[:10]
    return dict(w=w, n=n, sectores=sectores, ef=peso_efectivo, raro=raro,
                peso_sin_tna_derivado=peso_sin_tna, bruto=bruto,
                ajuste_neto_no_desglosado=ajuste_neto,
                diagnostico=diagnostico, fecha=fecha, lineas=len(df),
                top_pesos=top_pesos)


def validar_cierre_spy(datos, fuente):
    """Acepta desvíos menores explícitos; nunca reescala los pesos oficiales."""
    bruto = float(datos.get("bruto", np.nan))
    if not np.isfinite(bruto):
        raise RuntimeError(f"{fuente}: falta una suma de pesos SPY finita.")
    faltante = 100.0 - bruto
    if abs(faltante) > TOL_FUENTE + 1e-6:
        detalle = datos.get("diagnostico", {})
        resumen = (
            f"posiciones={float(detalle.get('posiciones', 0)):.4f}%, "
            f"efectivo={float(detalle.get('efectivo', 0)):.4f}%, "
            f"dividendos={float(detalle.get('dividendos', 0)):.4f}%, "
            f"especiales={float(detalle.get('especiales', 0)):.4f}%, "
            f"ajuste neto requerido={faltante:+.4f}%"
        )
        filas = detalle.get("filas_control", [])
        raise RuntimeError(
            f"{fuente}: los pesos SPY suman {bruto:.4f}%; el desvío de {faltante:+.4f}% "
            f"supera la tolerancia absoluta de {TOL_FUENTE:.1f}%; no se reescalan. "
            f"Desglose: {resumen}. Filas de efectivo, dividendos y especiales: {filas[:12]}"
        )
    return bruto

def proc_qqq(df, fecha):
    requeridas = {"Ticker", "Empresa", "Tipo", "Weight"}
    if not requeridas.issubset(df.columns): raise RuntimeError(f"QQQ: faltan columnas de posiciones: {sorted(requeridas - set(df.columns))}.")
    df = df.copy()
    peso_sin_tna_fuente = float(df.attrs.get("peso_sin_tna_derivado", 0.0))
    fuente_qqq = str(df.attrs.get("fuente_qqq") or "")
    precision_qqq = str(df.attrs.get("precision_qqq") or "")
    endpoint_qqq = str(df.attrs.get("endpoint_qqq") or "")
    errores_endpoint_qqq = tuple(str(x) for x in (df.attrs.get("errores_endpoint_qqq") or ()))
    for c in ("Ticker", "Empresa", "Tipo"): df[c] = df[c].fillna("").astype(str).str.strip()
    df["Ticker"] = df["Ticker"].str.upper()
    df.loc[df["Ticker"].isin(("NAN", "NONE", "N/A", "-")), "Ticker"] = ""
    if "CUSIP" in df.columns:
        df["CUSIP"] = df["CUSIP"].map(_normalizar_cusip)
        for indice, fila in df.iterrows():
            cusip = fila["CUSIP"]
            if cusip in CUSIP_TICKER:
                df.at[indice, "Ticker"] = _ticker_desde_cusip(
                    cusip, fila["Empresa"], fila["Ticker"]
                )
    tiene_peso = df["Weight"].fillna("").astype(str).str.strip().ne("")
    identificada = df[["Ticker", "Empresa", "Tipo"]].ne("").any(axis=1)
    if "CUSIP" in df.columns:
        identificada |= df["CUSIP"].ne("")
    presentes = identificada | tiene_peso
    df = df[presentes].copy()
    if df.empty: raise RuntimeError("QQQ: la tabla no contiene posiciones.")
    df["Weight"], peso_sin_tna = _completar_posicion_sin_tna(df, "QQQ", qqq=True)
    peso_sin_tna = max(peso_sin_tna, peso_sin_tna_fuente)
    if not fecha: raise RuntimeError("QQQ: la fuente no informa fecha efectiva de posiciones.")
    tipo = df["Tipo"].str.strip().str.lower()
    nombre = df["Empresa"].str.strip().str.upper().str.replace("&AMP;", "&", regex=False)
    contra_futuro = nombre.str.match(r"^\s*CONTRA\s+FUTURE\b", na=False)
    # El nombre oficial identifica el futuro aunque Tipo lo rotule como Currency.
    futuros = (
        nombre.str.contains("INDEX FUTURE", case=False, regex=False, na=False)
        | tipo.str.contains("FUTURE", case=False, regex=False, na=False)
    ) & ~contra_futuro
    efectivo_nombre = nombre.str.match(
        r"^(?:(?:U\.?S\.?\s+)?DOLLARS?|CASH(?:\s*(?:AND|&)\s*EQUIVALENTS)?|USD|"
        r"(?:CASH|CURRENCY)\s+COLLATERAL|SYNTHETIC\s+CASH)$"
    )
    efectivo_tipo = tipo.isin((
        "cash", "cash equivalent", "cash equivalents", "cash and equivalents", "cash collateral",
        "currency collateral"
    ))
    efectivo_sintetico = tipo.eq("synthetic cash") & ~contra_futuro
    dividendos = df.apply(_es_pendiente_dividendos, axis=1)
    dividendos_retenidos = dividendos & pd.to_numeric(df["Weight"], errors="coerce").abs().gt(1e-12)
    dividendos_pendientes = dividendos & ~dividendos_retenidos
    efectivo = (efectivo_nombre | efectivo_tipo | efectivo_sintetico | dividendos_retenidos) & ~contra_futuro
    tipo_no_efectivo = (
        futuros | contra_futuro
        | tipo.str.contains("guarantee", regex=False)
        | (tipo.str.contains("collateral", regex=False) & ~efectivo)
        | (tipo.eq("currency") & ~efectivo)
    )
    especial = pd.Series("", index=df.index, dtype=object)
    especial[futuros | contra_futuro] = "FUTUROS"
    especial[tipo.str.contains("guarantee", regex=False)] = "GARANTIAS"
    especial[tipo.str.contains("collateral", regex=False) & ~efectivo] = "COLATERALES"
    especial[tipo.eq("currency") & ~efectivo & ~futuros & ~contra_futuro] = "DIVISA"
    especial[dividendos_pendientes] = "DIVIDENDOS_PENDIENTES"
    df.loc[efectivo, "Ticker"] = ""
    _duplicados(df, "Ticker", "QQQ", "Tipo")
    tipo_accion = tipo.isin(("equity", "stock", "common stock", "common shares", "ordinary shares",
                             "american depository receipt", "american depository receipt - ny"))
    tipo_desconocido = ~tipo_no_efectivo & ~efectivo_tipo & ~tipo_accion
    no_clasificado = ~efectivo & especial.eq("") & (
        tipo_desconocido | df["Ticker"].eq("") | df["Ticker"].str.match(r"^(?:\d+$|-)")
    )
    otros = ~efectivo & especial.eq("") & ~no_clasificado
    w, n = pd.Series(dtype=float), pd.Series(dtype=object)
    emp = df[otros].copy(); emp["T"] = emp["Ticker"].map(canon)
    if not emp.empty:
        w = emp.groupby("T")["Weight"].sum()
        n = emp.groupby("T")["Empresa"].first()
    for clase in sorted(set(especial[especial.ne("")])):
        m = especial.eq(clase)
        clave = f"__QQQ_{clase}"
        w.loc[clave] = float(df.loc[m, "Weight"].sum())
        n.loc[clave] = "QQQ · " + {"FUTUROS": "futuros", "GARANTIAS": "garantías", "COLATERALES": "colaterales",
                                    "EFECTIVO_SINTETICO": "efectivo sintético", "DIVISA": "instrumentos en divisa",
                                    "DIVIDENDOS_PENDIENTES": "dividendos pendientes"}.get(clase, clase.lower())
    for _, row in df[no_clasificado].iterrows():
        detalle = row["Ticker"] or row["Empresa"] or row["Tipo"] or "sin detalle"
        clave = _clave_categoria("QQQ", "SIN_CLASIFICAR", detalle)
        w.loc[clave] = float(w.get(clave, 0.0)) + float(row["Weight"])
        n.loc[clave] = f"QQQ · sin clasificar ({detalle})"
    desconocido = float(df.loc[no_clasificado, "Weight"].sum())
    if desconocido > UMBRAL_DESCONOCIDO:
        # Incluir evidencia de la fuente en el error de CI: permite distinguir
        # un cambio de nomenclatura del emisor de una pérdida de símbolos.
        tipos = (
            df.loc[no_clasificado, "Tipo"].replace("", "(vacío)")
            .value_counts().head(8).to_dict()
        )
        muestra = df.loc[
            no_clasificado, ["Ticker", "Empresa", "Tipo", "Weight"]
        ].head(8).fillna("").to_dict("records")
        raise RuntimeError(
            f"QQQ: {desconocido:.2f}% está en posiciones sin clasificar; revisión requerida. "
            f"Tipos={tipos}; muestra={muestra}"
        )
    return dict(w=w, n=n, ef=float(df.loc[efectivo, "Weight"].sum()), bruto=float(df["Weight"].sum()),
                desconocido=desconocido, peso_sin_tna_derivado=peso_sin_tna, fecha=fecha, lineas=len(df),
                fuente=fuente_qqq, precision=precision_qqq, endpoint=endpoint_qqq,
                errores_endpoint=errores_endpoint_qqq)

def proc_brk(htmls, cuerpo, balance=None):
    dfs = []
    for h in htmls:
        try: dfs.extend(pd.read_html(StringIO(h)))
        except ValueError: continue
    if not dfs: raise RuntimeError("tablas de CNBC ilegibles")

    def monto(valor):
        if pd.isna(valor): return np.nan
        s = str(valor).strip().replace(",", "").replace("$", "").replace("%", "").strip()
        negativo = s.startswith("(") and s.endswith(")")
        s = s.strip("() ")
        m = re.fullmatch(r"([-+]?\d+(?:\.\d+)?)\s*(trillion|billion|million|[TBMK])?", s, re.I)
        if not m: return pd.to_numeric(s, errors="coerce")
        u = (m.group(2) or "").lower()
        mult = {"trillion": 1e12, "t": 1e12, "billion": 1e9, "b": 1e9,
                "million": 1e6, "m": 1e6, "k": 1e3}.get(u, 1)
        n = float(m.group(1)) * mult
        return -n if negativo else n

    tablas, errores, descuadres, observadas = [], [], [], []
    for numero, tabla in enumerate(dfs, start=1):
        tabla = tabla.copy()
        tabla.columns = [str(c).strip() for c in tabla.columns]
        if not {"Company", "Symbol", "Value"} <= set(tabla.columns):
            muestra = tabla.head(3).fillna("").astype(str).to_dict("records")
            observadas.append(
                f"tabla #{numero}: filas={len(tabla)}; columnas={list(tabla.columns)[:12]}; muestra={muestra}"
            )
            continue
        tabla["Company"] = tabla["Company"].fillna("").astype(str).str.strip()
        tabla["Symbol"] = tabla["Symbol"].fillna("").astype(str).str.strip()
        tabla.loc[tabla["Symbol"].str.lower().isin(("nan", "none", "n/a", "-")), "Symbol"] = ""
        tabla["Value"] = tabla["Value"].map(monto)
        tr = tabla[tabla["Company"].str.upper().eq("TOTAL")]

        # CNBC cambió el diseño: la fila TOTAL ahora aparece arriba y sin importe.
        # La tabla incorpora Holdings, Stake, Mkt. price, Value y un Pct of portfolio
        # defectuoso. En ese formato no se usa ese porcentaje ni se inventa un TOTAL:
        # se valida cada registro mediante cantidad × precio = valor.
        if {"Holdings", "Mkt. price"} <= set(tabla.columns):
            if len(tr) != 1:
                observadas.append(
                    f"tabla #{numero}: formato CNBC nuevo con {len(tr)} filas TOTAL; "
                    f"columnas={list(tabla.columns)[:12]}"
                )
                continue

            tabla["_holdings_num"] = tabla["Holdings"].map(monto)
            tabla["_precio_num"] = tabla["Mkt. price"].map(monto)
            tabla["_stake_num"] = tabla["Stake"].map(monto) if "Stake" in tabla.columns else np.nan

            empresa = tabla["Company"].ne("") & ~tabla["Company"].str.upper().eq("TOTAL")
            con_datos = tabla["_holdings_num"].notna() | tabla["_precio_num"].notna() | tabla["Value"].notna()
            sin_nombre = tabla["Company"].eq("") & (
                tabla["_holdings_num"].notna() | tabla["_precio_num"].notna()
            )
            if sin_nombre.any():
                errores.append(f"CNBC: {int(sin_nombre.sum())} posiciones con cantidad/precio y sin nombre.")
                continue

            posiciones = tabla.loc[empresa & con_datos].copy()
            if len(posiciones) < MIN_POSICIONES_BRK:
                observadas.append(
                    f"tabla #{numero}: solo {len(posiciones)} posiciones detectadas; "
                    f"se exigen al menos {MIN_POSICIONES_BRK} para descartar el top 10 parcial."
                )
                continue

            columnas_numericas = ["_holdings_num", "_precio_num", "Value"]
            if posiciones[columnas_numericas].isna().any().any():
                faltantes = posiciones.loc[
                    posiciones[columnas_numericas].isna().any(axis=1),
                    ["Company", "Symbol", "Holdings", "Mkt. price", "Value"]
                ].head(5).fillna("").to_dict("records")
                errores.append(f"CNBC: posiciones incompletas (faltan cantidad, precio o valor): {faltantes}")
                continue
            if (posiciones[columnas_numericas] <= 0).any().any():
                errores.append("CNBC: cantidad, precio y valor de las posiciones deben ser positivos.")
                continue
            if "Stake" in posiciones.columns:
                stake = posiciones["_stake_num"]
                if stake.isna().any() or (stake < 0).any() or (stake > 100).any():
                    errores.append("CNBC: hay participaciones (%) faltantes o fuera de 0–100.")
                    continue

            try:
                _duplicados(posiciones, "Symbol", "BRK · CNBC")
            except RuntimeError as e:
                errores.append(str(e))
                continue

            calculado = posiciones["_holdings_num"] * posiciones["_precio_num"]
            error_valor = (posiciones["Value"] - calculado).abs() / posiciones["Value"] * 100
            max_error_valor = float(error_valor.max())
            if max_error_valor > TOL_VALOR_BRK:
                muestra = posiciones.loc[
                    error_valor > TOL_VALOR_BRK,
                    ["Company", "Symbol", "Holdings", "Mkt. price", "Value"]
                ].head(6).copy()
                muestra["diferencia_pct"] = error_valor[error_valor > TOL_VALOR_BRK].head(6)
                errores.append(
                    f"CNBC: Holdings × Mkt. price no concilia con Value "
                    f"(máximo {max_error_valor:.3f}%; tolerancia {TOL_VALOR_BRK:.2f}%); "
                    f"muestra={muestra.fillna('').to_dict('records')}"
                )
                continue

            # La valoración diaria se recalcula con cantidades vigentes (13F y excepciones)
            # × precio de mercado de CNBC. Su columna Value queda como control, no como fuente.
            posiciones["Value"] = calculado
            pub = float(calculado.sum())
            valor_total = tr["Value"].iloc[0]
            if pd.notna(valor_total) and float(valor_total) > 0:
                total_cnbc = float(valor_total)
                dif = abs(pub / total_cnbc - 1) * 100
                if dif > TOL_TOTAL_BRK:
                    descuadres.append(
                        f"CNBC: {len(posiciones)} posiciones; suma={pub:,.0f}; "
                        f"TOTAL={total_cnbc:,.0f}; diferencia={dif:.2f}%."
                    )
                    continue
                tipo_control = "total_cnbc"
            else:
                total_cnbc = None
                dif = None
                tipo_control = "holdings_x_price"

            tablas.append((tabla, posiciones, total_cnbc, pub, dif, tipo_control, max_error_valor))
            continue

        # Compatibilidad con la tabla anterior, que publicaba TOTAL numérico debajo
        # de las posiciones y no incluía las columnas Holdings / Mkt. price.
        if len(tr) != 1 or pd.isna(tr["Value"].iloc[0]) or float(tr["Value"].iloc[0]) <= 0:
            muestra = pd.concat([tabla.head(2), tr, tabla.tail(4)]).drop_duplicates()
            filas_muestra = muestra.fillna("").astype(str).to_dict("records")
            valor_total = tr["Value"].tolist() if not tr.empty else []
            observadas.append(
                f"tabla #{numero}: filas={len(tabla)}; TOTAL filas={len(tr)}; "
                f"valor TOTAL={valor_total}; columnas={list(tabla.columns)[:12]}; "
                f"muestra encabezado/cola={filas_muestra}"
            )
            continue
        pos_total = tabla.index.get_loc(tr.index[0])
        holdings = tabla.iloc[:pos_total].copy()
        if (holdings["Company"].eq("") & (holdings["Symbol"].ne("") | holdings["Value"].notna())).any():
            errores.append("CNBC: hay filas con valor o símbolo y sin nombre de posición.")
            continue
        holdings = holdings[holdings["Company"].ne("")].copy()
        if holdings.empty or holdings["Value"].isna().any() or (holdings["Value"] < 0).any():
            continue
        try:
            _duplicados(holdings, "Symbol", "BRK · CNBC")
        except RuntimeError as e:
            errores.append(str(e))
            continue
        total_cnbc = float(tr["Value"].iloc[0])
        pub = float(holdings["Value"].sum())
        dif = abs(pub / total_cnbc - 1) * 100
        if dif > TOL_TOTAL_BRK:
            muestra = [
                {"empresa": str(f.Company)[:48], "ticker": str(f.Symbol)[:16],
                 "valor": round(float(f.Value), 2)}
                for f in pd.concat([holdings.head(3), holdings.tail(3)]).drop_duplicates().itertuples()
            ]
            descuadres.append(
                f"CNBC: {len(holdings)} posiciones; suma={pub:,.0f}; TOTAL={total_cnbc:,.0f}; "
                f"diferencia={dif:.2f}%; muestra={muestra}"
            )
            continue
        tablas.append((tabla, holdings, total_cnbc, pub, dif, "total_cnbc", None))
    if not tablas:
        detalle_items = errores + descuadres + observadas
        detalle = " " + " ".join(detalle_items) if detalle_items else ""
        raise RuntimeError(f"CNBC: tabla incompleta o posiciones fuera de tolerancia frente a TOTAL (máximo {TOL_TOTAL_BRK:.1f}%).{detalle}")
    firmas = {tuple((r["Company"], r["Symbol"], float(r["Value"])) for _, r in h.iterrows()) for _, h, *_ in tablas}
    if len(firmas) > 1:
        raise RuntimeError("CNBC: se encontraron varias tablas completas de posiciones; la fuente es ambigua.")
    df, emp, total_cnbc, pub, dif_total, tipo_control, max_error_valor = tablas[0]
    UN = r"(trillion|billion|million|[TBM])(?![A-Za-z])"; esc = {"trillion": 1e12, "t": 1e12, "billion": 1e9, "b": 1e9, "million": 1e6, "m": 1e6}
    def diag():
        ls = [l.strip()[:140] for l in cuerpo.splitlines() if re.search(r"cash|capitali", l, re.I) and l.strip()][:8]
        return " Líneas halladas en la página: " + (" || ".join(ls) if ls else "ninguna con 'cash' o 'capitalization'") + "."
    # Esta pasada preliminar valida la tabla completa de CNBC mientras el balance
    # oficial se descarga en paralelo. No se usa el efectivo publicado por CNBC.
    m2 = re.search(r"Berkshire Market Capitali[sz]ation:?[^\$]{0,40}\$\s*([\d,]+(?:\.\d+)?)\s*(?:" + UN + r")?", cuerpo, re.I)
    if not m2: raise RuntimeError("no se pudo leer la capitalización de mercado de Berkshire en CNBC." + diag())
    cap = float(m2.group(1).replace(",", "")) * esc[(m2.group(2) or "").lower()] if m2.group(2) else float(m2.group(1).replace(",", ""))
    # fechas de las posiciones: 13F base y excepciones con fecha propia, tal como las informa CNBC
    mh = re.search(r"Holdings are as of\s+([A-Za-z]+ \d{1,2}, \d{4}).{0,200}?13F filing on\s+([A-Za-z]+ \d{1,2}, \d{4})", cuerpo, re.I | re.S)
    f13, f13p = (iso(mh.group(1)), iso(mh.group(2))) if mh else (None, None)
    if not f13 or not f13p: raise RuntimeError("CNBC: faltan las fechas de posiciones y presentación del 13F.")
    seg = re.search(r"except for:(.*?)For more on", cuerpo, re.I | re.S); seg = seg.group(1) if seg else cuerpo
    exc = [(n.strip(), iso(d)) for n, d in re.findall(r"([A-Z][\w’'&.\- ]{1,30}?)\s*(?:and [^,\n]+?)?\s*,\s*which (?:is|are)(?: [^,]*?)? as of\s+([A-Za-z]+ \d{1,2}, \d{4})", seg)]
    simbolo = emp["Symbol"].str.upper()
    valido = simbolo.str.match(r"^[A-Z0-9][A-Z0-9.:\-/]{0,20}$") & simbolo.ne("")
    emp["T"] = ""
    emp.loc[valido, "T"] = simbolo[valido].map(canon)
    for i in emp.index[~valido]:
        emp.loc[i, "T"] = _clave_categoria("BRK", "SIN_TICKER", emp.loc[i, "Company"])
    emp["P"] = emp["Value"] / cap * 100
    if (emp["T"] == "BRK").any():
        raise RuntimeError("CNBC incluye Berkshire como posición propia; no puede descomponerse recursivamente sin doble conteo.")
    if balance is None:
        return dict(
            validacion_cnbc=True, lineas=len(emp), cap=cap, pub=pub,
            f13=f13, f13p=f13p, exc=exc, total_cnbc=total_cnbc,
            dif_total=dif_total, tipo_control=tipo_control,
            max_error_valor=max_error_valor
        )
    balance = validar_balance_brk(balance)
    cash = float(balance["cash_bruto"])
    cash_neto = float(balance["cash_neto"])
    fc = str(balance["fecha"])
    cash_cambio = cash_cambio_desde = cash_neto_cambio = cash_neto_cambio_desde = None
    if cap < pub + cash_neto:
        raise RuntimeError(
            f"inconsistencia: capitalización {cap:,.0f} < acciones {pub:,.0f} + efectivo neto {cash_neto:,.0f}"
        )
    return dict(w=emp.groupby("T")["P"].sum(), n=emp.groupby("T")["Company"].first(),
                ef=cash_neto / cap * 100, pv=(cap - pub - cash_neto) / cap * 100,
                fecha_efectivo=fc, f13=f13, f13p=f13p, exc=exc, cap=cap, pub=pub, cash=cash, cash_neto=cash_neto,
                cash_cambio=cash_cambio, cash_cambio_desde=cash_cambio_desde,
                cash_neto_cambio=cash_neto_cambio, cash_neto_cambio_desde=cash_neto_cambio_desde,
                balance=balance,
                total_cnbc=total_cnbc, dif_total=dif_total, tipo_control=tipo_control,
                max_error_valor=max_error_valor, lineas=len(emp),
                tickers_cnbc=emp["T"].astype(str).tolist(), pub_cnbc=pub,
                pv_cnbc=(cap - pub - cash_neto) / cap * 100)


BRK_JAPON_ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "brk_japon.json")
BRK_JAPON_TICKERS = ("8058.T", "8001.T", "8031.T", "8002.T", "8053.T", "8766.T")


def cargar_posiciones_brk_japon():
    """Lee el catálogo de cantidades oficiales verificadas; no completa datos faltantes."""
    try:
        with open(BRK_JAPON_ARCHIVO, encoding="utf-8") as archivo:
            catalogo = json.load(archivo)
    except (OSError, json.JSONDecodeError) as e:
        raise RuntimeError(f"BRK Japón: no se pudo leer {BRK_JAPON_ARCHIVO}: {e}") from e
    posiciones = catalogo.get("posiciones")
    if catalogo.get("schema") != 1 or not isinstance(posiciones, list):
        raise RuntimeError("BRK Japón: catálogo inexistente o con esquema inválido.")
    tickers = [str(x.get("ticker", "")).upper() for x in posiciones if isinstance(x, dict)]
    if len(tickers) != len(BRK_JAPON_TICKERS) or set(tickers) != set(BRK_JAPON_TICKERS):
        raise RuntimeError("BRK Japón: el catálogo debe contener una única entrada para cada uno de los seis tickers.")
    return posiciones


def descargar_cotizaciones_brk_japon(posiciones):
    """Obtiene un cierre JPY común y USD/JPY del mismo día calendario."""
    yf = _yf()
    tickers = [str(x["ticker_yahoo"]) for x in posiciones]
    datos = yf.download(
        tickers, period="15d", interval="1d", auto_adjust=False, actions=False,
        group_by="ticker", progress=False, threads=True,
    )
    cambio = yf.download(
        "JPY=X", period="15d", interval="1d", auto_adjust=False, actions=False,
        progress=False, threads=False,
    )

    japon_ahora = AHORA.astimezone(ZoneInfo("Asia/Tokyo"))
    fecha_ultimo_cierre = japon_ahora.date()
    # Antes de las 16:00 JST la rueda japonesa del día aún puede estar abierta.
    if (japon_ahora.hour, japon_ahora.minute) < (16, 0):
        fecha_ultimo_cierre -= timedelta(days=1)
    limite_cierre = fecha_ultimo_cierre.isoformat()

    def cierre_diario(tabla, ticker):
        if tabla is None or tabla.empty:
            raise RuntimeError(f"Yahoo Finance no entregó cierres para {ticker}.")
        if isinstance(tabla.columns, pd.MultiIndex):
            niveles = [tabla.columns.get_level_values(i) for i in range(tabla.columns.nlevels)]
            if ticker in niveles[0]:
                parte = tabla[ticker]
            elif ticker in niveles[-1]:
                parte = tabla.xs(ticker, axis=1, level=tabla.columns.nlevels - 1)
            else:
                raise RuntimeError(f"Yahoo Finance no incluyó {ticker}.")
        else:
            parte = tabla
        if not isinstance(parte, pd.DataFrame) or "Close" not in parte.columns:
            raise RuntimeError(f"Yahoo Finance no informó Close para {ticker}.")
        serie = pd.to_numeric(parte["Close"], errors="coerce").dropna()
        fechas = pd.to_datetime(serie.index, errors="coerce")
        validas = ~fechas.isna()
        serie = serie.loc[validas].copy()
        fechas = fechas[validas]
        if getattr(fechas, "tz", None) is not None:
            fechas = fechas.tz_localize(None)
        serie.index = fechas.strftime("%Y-%m-%d")
        serie = serie[~serie.index.duplicated(keep="last")]
        # Descarta la vela diaria de Tokio mientras el mercado sigue abierto.
        serie = serie[serie.index <= limite_cierre]
        return serie[serie > 0]

    series = {ticker: cierre_diario(datos, ticker) for ticker in tickers}
    usd_jpy = cierre_diario(cambio, "JPY=X")
    comunes = set(usd_jpy.index)
    for serie in series.values():
        comunes.intersection_update(serie.index)
    if not comunes:
        raise RuntimeError("BRK Japón: no existe una fecha común de cierre para los seis activos y USD/JPY.")
    fecha = max(comunes)
    precios = {ticker: float(serie.loc[fecha]) for ticker, serie in series.items()}
    fx = float(usd_jpy.loc[fecha])
    if not np.isfinite(fx) or fx <= 0 or any(not np.isfinite(x) or x <= 0 for x in precios.values()):
        raise RuntimeError("BRK Japón: Yahoo Finance devolvió precios o tipo de cambio inválidos.")
    return {"fecha": fecha, "fecha_fx": fecha, "fx": fx, "precios": precios, "fuente_fx": "JPY=X"}


def _fecha_cnbc_japon(datos_brk, posicion):
    """Devuelve la fecha específica CNBC de la empresa o el corte general del 13F."""
    def normalizar(texto):
        return unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode("ascii").lower()

    alias = [normalizar(x) for x in posicion.get("aliases_cnbc", [])]
    coincidencias = {
        fecha for nombre, fecha in datos_brk.get("exc", [])
        if fecha and any(a and a in normalizar(nombre) for a in alias)
    }
    if len(coincidencias) > 1:
        raise RuntimeError(f"BRK Japón {posicion['ticker']}: CNBC informa fechas específicas ambiguas: {sorted(coincidencias)}.")
    fecha = next(iter(coincidencias), datos_brk.get("f13"))
    if not fecha:
        raise RuntimeError(f"BRK Japón {posicion['ticker']}: no se pudo determinar la fecha de la cantidad CNBC.")
    return fecha


def integrar_posiciones_brk_japon(datos_brk, posiciones, cotizaciones):
    """Sustituye CNBC solo con cantidad oficial igual o más reciente y diferencia no material."""
    esperados = set(BRK_JAPON_TICKERS)
    tickers_cnbc = [str(x).upper() for x in datos_brk.get("tickers_cnbc", [])]
    conteo = {ticker: tickers_cnbc.count(ticker) for ticker in esperados}
    faltantes = sorted(t for t, cantidad in conteo.items() if cantidad == 0)
    duplicados = sorted(t for t, cantidad in conteo.items() if cantidad > 1)
    if faltantes or duplicados:
        raise RuntimeError(
            "BRK Japón: CNBC debe incluir exactamente una fila para cada posición. "
            f"Faltantes={faltantes or 'ninguno'}; duplicados={duplicados or 'ninguno'}. "
            "No se permite que una omisión aumente silenciosamente el residual."
        )

    if not isinstance(cotizaciones, dict):
        raise RuntimeError("BRK Japón: cotizaciones ausentes.")
    fecha_precio, fecha_fx = cotizaciones.get("fecha"), cotizaciones.get("fecha_fx")
    fx = float(cotizaciones.get("fx", 0) or 0)
    precios = cotizaciones.get("precios", {})
    if not fecha_precio or fecha_precio != fecha_fx:
        raise RuntimeError("BRK Japón: el cierre de acciones y USD/JPY debe corresponder a la misma fecha.")
    if not np.isfinite(fx) or fx <= 0 or not isinstance(precios, dict):
        raise RuntimeError("BRK Japón: tipo de cambio o precios inválidos.")
    if set(str(k).upper() for k in precios) != esperados:
        raise RuntimeError("BRK Japón: falta al menos una cotización de los seis tickers.")

    pesos = datos_brk["w"].astype(float).copy()
    cap = float(datos_brk["cap"])
    pub_cnbc = float(datos_brk["pub"])
    efectivo_neto = datos_brk.get("cash_neto")
    if efectivo_neto is None:
        raise RuntimeError("BRK Japón: falta el efectivo neto; no se usa el efectivo bruto como sustituto.")
    efectivo = float(efectivo_neto)
    if cap <= 0 or pub_cnbc < 0 or not np.isfinite(efectivo) or efectivo <= 0:
        raise RuntimeError("BRK Japón: capitalización, cotizadas o efectivo neto incompatibles.")

    auditoria, alertas = [], []
    delta_publicas = 0.0
    por_ticker = {str(x["ticker"]).upper(): x for x in posiciones}
    for ticker in BRK_JAPON_TICKERS:
        posicion = por_ticker[ticker]
        fecha_oficial = str(posicion.get("fecha_cantidad", ""))
        fecha_cnbc = _fecha_cnbc_japon(datos_brk, posicion)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha_oficial) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha_cnbc):
            raise RuntimeError(f"BRK Japón {ticker}: fecha de cantidad oficial o CNBC inválida.")
        acciones = float(posicion.get("acciones", 0))
        factor = float(posicion.get("factor_split", 1))
        fecha_split = posicion.get("fecha_split_efectiva")
        if fecha_split and fecha_split > AHORA.strftime("%Y-%m-%d"):
            factor = 1.0
        if not np.isfinite(acciones) or acciones <= 0 or not np.isfinite(factor) or factor <= 0:
            raise RuntimeError(f"BRK Japón {ticker}: cantidad o factor de split inválido.")
        acciones_ajustadas = acciones * factor
        precio_jpy = float(precios[ticker])
        valor_oficial = acciones_ajustadas * precio_jpy / fx
        valor_cnbc = float(pesos.loc[ticker]) * cap / 100
        if valor_oficial <= 0 or valor_cnbc <= 0:
            raise RuntimeError(f"BRK Japón {ticker}: valor oficial o valor CNBC no positivo.")
        diferencia = (valor_oficial / valor_cnbc - 1) * 100

        decision = "CNBC más reciente"
        if fecha_oficial >= fecha_cnbc:
            if abs(diferencia) > 5.0:
                decision = "revisión manual; se conserva CNBC"
                alertas.append(
                    f"{ticker}: diferencia de {diferencia:+.2f}% frente a CNBC; se conserva CNBC hasta revisar la discrepancia."
                )
            else:
                decision = "reemplaza CNBC"
                nuevo_peso = valor_oficial / cap * 100
                delta_publicas += valor_oficial - valor_cnbc
                pesos.loc[ticker] = nuevo_peso

        auditoria.append({
            "ticker": ticker,
            "nombre": posicion.get("nombre", ticker),
            "acciones_informadas": acciones,
            "factor_split": factor,
            "acciones_ajustadas": acciones_ajustadas,
            "fecha_oficial": fecha_oficial,
            "fecha_cnbc": fecha_cnbc,
            "fecha_precio": fecha_precio,
            "fecha_fx": fecha_fx,
            "precio_jpy": precio_jpy,
            "usd_jpy": fx,
            "valor_oficial_usd": valor_oficial,
            "valor_cnbc_usd": valor_cnbc,
            "diferencia_pct": diferencia,
            "decision": decision,
            "fuente": posicion.get("url"),
            "calidad_fuente": posicion.get("calidad_fuente", ""),
        })

    publicas = pub_cnbc + delta_publicas
    residual = (cap - publicas - efectivo) / cap * 100
    if residual < -1e-8:
        raise RuntimeError("BRK Japón: las sustituciones dejan un residual negativo; se rechaza la actualización.")
    if abs(float(pesos.sum()) * cap / 100 - publicas) > max(1.0, cap * 1e-9):
        raise RuntimeError("BRK Japón: las ponderaciones no concilian con el valor público consolidado.")
    efectivo_pct = efectivo / cap * 100
    if abs(float(pesos.sum()) + efectivo_pct + residual - 100) > 1e-6:
        raise RuntimeError("BRK Japón: cotizadas + efectivo neto + residual no cierran en 100%.")

    datos_brk = dict(datos_brk)
    datos_brk.update(
        w=pesos,
        pub_cnbc=pub_cnbc,
        pv_cnbc=float(datos_brk.get("pv_cnbc", (cap - pub_cnbc - efectivo) / cap * 100)),
        pub=publicas,
        pv=residual,
        ef=efectivo_pct,
        japon=auditoria,
        japon_alertas=alertas,
        japon_fecha=fecha_precio,
        japon_fecha_fx=fecha_fx,
        japon_reemplazos=sum(x["decision"] == "reemplaza CNBC" for x in auditoria),
    )

    print("\nBRK Japón · comparación CNBC vs. fuente oficial")
    print("Ticker | CNBC al | Oficial al | Acciones ajustadas | Precio JPY | USD/JPY | Valor oficial USD | Valor CNBC USD | Dif. | Decisión")
    for x in auditoria:
        print(
            f"{x['ticker']} | {x['fecha_cnbc']} | {x['fecha_oficial']} | "
            f"{x['acciones_ajustadas']:,.0f} | {x['precio_jpy']:,.3f} | {x['usd_jpy']:,.4f} | "
            f"{x['valor_oficial_usd']:,.0f} | {x['valor_cnbc_usd']:,.0f} | "
            f"{x['diferencia_pct']:+.2f}% | {x['decision']}"
        )
    print(
        f"BRK residual: {datos_brk.get('pv_cnbc', 0):.2f}% CNBC → {residual:.2f}% "
        f"con {datos_brk['japon_reemplazos']} reemplazos oficiales."
    )
    return datos_brk

BRK_SEGMENTOS = ("BNSF", "Energía (BHE)", "Manufactura", "Servicios y comercio minorista", "Pilot",
                 "McLane", "Seguros, corporativo y otros")
BRK_FILAS_RESULTADOS = {
    "ingresos": ("Total revenues",),
    "ganancias_inversion": ("Investment gains", "Investment gains (losses)"),
    "gastos": ("Total costs and expenses",),
    "antes_equity": ("Earnings before income taxes and equity method earnings",),
    "equity": ("Equity method earnings (losses)", "Equity method earnings"),
    "antes_impuestos": ("Earnings before income taxes",),
    "impuestos": ("Income tax expense", "Income taxes"),
    "neto": ("Net earnings",),
    "no_controlantes": ("Earnings attributable to noncontrolling interests",),
    "atribuible": ("Net earnings attributable to Berkshire shareholders",
                   "Net earnings attributable to Berkshire Hathaway shareholders"),
}

def _numero_pdf(token):
    s = str(token).strip().replace(",", "").replace("\u2212", "-")
    if s in ("-", "\u2013", "\u2014"):
        return 0.0
    negativo = s.startswith("(") and s.endswith(")")
    s = s.strip("()")
    valor = float(s)
    return -valor if negativo else valor

def _fila_pdf_resultados(texto, alternativas):
    todas = [etiqueta for grupo in BRK_FILAS_RESULTADOS.values() for etiqueta in grupo]
    for linea in texto.splitlines():
        linea = " ".join(linea.split())
        for etiqueta in alternativas:
            if (linea.casefold().startswith(etiqueta.casefold())
                    and not any(len(otra) > len(etiqueta)
                                and otra.casefold().startswith(etiqueta.casefold())
                                and linea.casefold().startswith(otra.casefold())
                                for otra in todas)):
                valores = re.findall(r"\(?-?[\d,]+(?:\.\d+)?\)?|[\u2013\u2014-]", linea[len(etiqueta):])
                if len(valores) >= 4:
                    return [_numero_pdf(v) for v in valores[:4]]
    raise RuntimeError(f"Berkshire: el estado trimestral no contiene la fila «{alternativas[0]}».")

def _bloque_segmentos(texto, anio):
    inicio = re.search(r"Note 23\.\s*Revenues from contracts with customers", texto, re.I)
    if not inicio:
        raise RuntimeError("Berkshire: falta la nota oficial de ingresos por segmento (nota 23).")
    fin = re.search(r"Note 24\.\s*Business segment data", texto[inicio.end():], re.I)
    if not fin:
        raise RuntimeError("Berkshire: falta el límite de la nota de ingresos por segmento.")
    nota = texto[inicio.end():inicio.end() + fin.start()]
    periodo = re.search(
        rf"Three months ended\s+(?:March|June|September)\s+\d{{1,2}},?\s+{anio}\b(.*?)"
        r"(?=(?:(?:First\s+)?(?:six|nine)\s+months ended)|Three months ended|$)",
        nota, re.I | re.S,
    )
    if not periodo:
        raise RuntimeError(f"Berkshire: falta el desglose de ingresos del mismo trimestre de {anio}.")
    patron = r"\$\s*(\(?-?[\d,]+(?:\.\d+)?\)?|[\u2013\u2014-])"
    encontrados = list(re.finditer(patron, periodo.group(1)))
    filas = []
    for i in range(len(encontrados) - 7):
        grupo = encontrados[i:i + 8]
        tramo = periodo.group(1)[grupo[0].start():grupo[-1].end()]
        if tramo.count("$") == 8 and len(tramo) < 500:
            filas.append([_numero_pdf(m.group(1)) for m in grupo])
    if not filas:
        raise RuntimeError(f"Berkshire: no se pudo leer la fila total de ingresos por segmento de {anio}.")
    valores = filas[-1]
    return valores[:7], valores[7]

def procesar_resultados_brk(texto, trimestre, anio, fuente):
    inicio = re.search(r"^CONSOLIDATED STATEMENTS OF EARNINGS\s*$", texto, re.M)
    if not inicio:
        raise RuntimeError("Berkshire: falta el estado consolidado de resultados.")
    fin = re.search(r"^CONSOLIDATED STATEMENTS OF COMPREHENSIVE INCOME\s*$", texto[inicio.end():], re.M)
    if not fin:
        raise RuntimeError("Berkshire: el estado consolidado de resultados está incompleto.")
    estado = texto[inicio.end():inicio.end() + fin.start()]
    filas = {k: _fila_pdf_resultados(estado, etiquetas) for k, etiquetas in BRK_FILAS_RESULTADOS.items()}
    actuales, anteriores = {}, {}
    for clave, valores in filas.items():
        actuales[clave], anteriores[clave] = valores[0], valores[1]
    actual_segmentos, total_segmentos = _bloque_segmentos(texto, anio)
    previo_segmentos, total_previo_segmentos = _bloque_segmentos(texto, anio - 1)

    def reconciliar(datos, segmentos, total_segmentos, periodo):
        checks = (
            (sum(segmentos), datos["ingresos"], "segmentos contra ingresos"),
            (datos["ingresos"] - datos["gastos"] + datos["ganancias_inversion"], datos["antes_equity"], "resultado antes de equity"),
            (datos["antes_equity"] + datos["equity"], datos["antes_impuestos"], "resultado antes de impuestos"),
            (datos["antes_impuestos"] - datos["impuestos"], datos["neto"], "ganancia neta"),
            (datos["neto"] - datos["no_controlantes"], datos["atribuible"], "ganancia atribuible"),
            (total_segmentos, datos["ingresos"], "total de la tabla de segmentos"),
        )
        for observado, esperado, nombre in checks:
            if not np.isclose(observado, esperado, atol=1.0, rtol=0):
                raise RuntimeError(
                    f"Berkshire {periodo}: no reconcilia {nombre} "
                    f"({observado:,.0f} frente a {esperado:,.0f} millones)."
                )

    reconciliar(actuales, actual_segmentos, total_segmentos, f"Q{trimestre} {anio}")
    reconciliar(anteriores, previo_segmentos, total_previo_segmentos, f"Q{trimestre} {anio - 1}")
    operativo = actuales["ingresos"] - actuales["gastos"]
    segmentos_no_negativos = all(valor >= 0 for valor in actual_segmentos)
    puente_completo = all(actuales[k] >= 0 for k in (
        "ingresos", "gastos", "antes_equity",
        "ganancias_inversion", "equity", "antes_impuestos", "impuestos", "neto",
        "no_controlantes", "atribuible",
    )) and operativo >= 0 and segmentos_no_negativos
    mes, dia = {1: (3, 31), 2: (6, 30), 3: (9, 30)}[trimestre]
    return {
        "periodo": f"Q{trimestre} {anio}",
        "comparacion": f"Q{trimestre} {anio - 1}",
        "corte": f"{anio}-{mes:02d}-{dia:02d}",
        "unidad": "US$ millones",
        "fuente": fuente,
        "segmentos": [
            {"nombre": nombre, "actual": valor, "anterior": previo}
            for nombre, valor, previo in zip(BRK_SEGMENTOS, actual_segmentos, previo_segmentos)
        ],
        "actual": actuales,
        "anterior": anteriores,
        "operativo": operativo,
        "segmentos_no_negativos": segmentos_no_negativos,
        "puente_completo": puente_completo,
    }


def procesar_balance_brk(texto, trimestre, anio, fuente):
    """Obtiene caja y T-Bills del balance oficial; excluye Rail y netea compras pendientes."""
    candidatos=list(re.finditer(r"CONSOLIDATED\s+BALANCE\s+SHEETS",texto,re.I))
    if not candidatos:
        raise RuntimeError("Berkshire: el informe oficial no contiene Consolidated Balance Sheets.")
    bloque=None
    patron_earnings=re.compile(r"CONSOLIDATED\s+STATEMENTS\s+OF\s+EARNINGS",re.I)
    patron_cash=r"Cash\s+and\s+cash\s+equivalents\s*\*?\s*\$?\s*([\d,]+)\s*\$?\s*([\d,]+)"
    patron_tbills=r"Short[- ]term\s+investments\s+in\s+U\.\s*S\.\s+Treasury\s+Bills\s*\*?\*?\s*\$?\s*([\d,]+)"
    patron_payable=r"Payable\s+for\s+purchases\s+of\s+U\.\s*S\.\s+Treasury\s+Bills\s*\$?\s*([\d,]+)"
    for inicio in candidatos:
        fin=patron_earnings.search(texto,inicio.end())
        if not fin:
            continue
        prueba=texto[inicio.end():fin.start()]
        cash_rows=list(re.finditer(patron_cash,prueba,re.I))
        tbills=re.search(patron_tbills,prueba,re.I)
        payable=re.search(patron_payable,prueba,re.I)
        if len(cash_rows)>=2 and tbills and payable:
            bloque=prueba
            break
    if bloque is None:
        raise RuntimeError("Berkshire: el balance oficial no permite identificar caja de Insurance and Other, caja de Rail, T-Bills y compras pendientes.")
    cash_rows=list(re.finditer(patron_cash,bloque,re.I))
    tbills=re.search(patron_tbills,bloque,re.I)
    payable=re.search(patron_payable,bloque,re.I)
    a_millones=lambda token: float(token.replace(",",""))*1_000_000
    efectivo_insurance=a_millones(cash_rows[0].group(1))
    efectivo_rail=a_millones(cash_rows[1].group(1))
    tbills_us=a_millones(tbills.group(1))
    compras_pendientes=a_millones(payable.group(1))
    efectivo_bruto=efectivo_insurance+tbills_us+efectivo_rail
    efectivo_neto=efectivo_insurance+tbills_us-compras_pendientes
    if (not np.isfinite([efectivo_insurance,efectivo_rail,tbills_us,compras_pendientes,efectivo_bruto,efectivo_neto]).all()
            or min(efectivo_insurance,efectivo_rail,tbills_us,compras_pendientes)<0
            or efectivo_neto<=0 or efectivo_neto>efectivo_bruto):
        raise RuntimeError("Berkshire: los importes de caja del balance oficial son inválidos.")
    mes,dia={1:(3,31),2:(6,30),3:(9,30)}[trimestre]
    fecha=f"{anio}-{mes:02d}-{dia:02d}"
    acciones = extraer_acciones_brk(texto)
    return {
        "fecha":fecha,"efectivo_insurance":efectivo_insurance,"efectivo_rail":efectivo_rail,
        "tbills":tbills_us,"tbills_pendientes":compras_pendientes,
        "cash_bruto":efectivo_bruto,"cash_neto":efectivo_neto,
        "unidad":"US$","fuente":fuente, **acciones,
    }


def extraer_acciones_brk(texto):
    """Lee las acciones A y B del último 10-Q oficial y su fecha explícita."""
    m = re.search(
        r"Number\s+of\s+shares\s+of\s+common\s+stock\s+outstanding\s+as\s+of\s+"
        r"([A-Za-z]+\s+\d{1,2},\s+\d{4})\s*:?(.{0,700})",
        str(texto or ""), re.I | re.S,
    )
    if not m:
        raise RuntimeError("Berkshire: el 10-Q no informa la fecha y cantidad de acciones A y B.")
    bloque = m.group(2)
    ma = re.search(r"Class\s+A(?:\s+common\s+stock)?\s*(?:[|—–-]\s*)?([\d,]+)\s+shares", bloque, re.I)
    mb = re.search(r"Class\s+B(?:\s+common\s+stock)?\s*(?:[|—–-]\s*)?([\d,]+)\s+shares", bloque, re.I)
    if not ma or not mb:
        raise RuntimeError("Berkshire: no se pudieron leer las cantidades en circulación de Clase A y B.")
    acciones_a = int(ma.group(1).replace(",", ""))
    acciones_b = int(mb.group(1).replace(",", ""))
    if acciones_a <= 0 or acciones_b <= 0:
        raise RuntimeError("Berkshire: las cantidades de acciones A y B deben ser positivas.")
    return {
        "fecha_acciones": iso(m.group(1)),
        "acciones_clase_a": acciones_a,
        "acciones_clase_b": acciones_b,
    }


def validar_balance_brk(balance):
    if not isinstance(balance,dict):
        raise RuntimeError("BRK: falta el balance oficial; CNBC no se utiliza como fuente de efectivo.")
    requeridos=("fecha","efectivo_insurance","efectivo_rail","tbills","tbills_pendientes","cash_bruto","cash_neto","fuente")
    if any(k not in balance for k in requeridos):
        raise RuntimeError("BRK: el balance oficial está incompleto.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",str(balance.get("fecha",""))):
        raise RuntimeError("BRK: fecha del balance oficial inválida.")
    numeros=[float(balance[k]) for k in requeridos[1:7]]
    if not np.isfinite(numeros).all() or min(numeros)<0:
        raise RuntimeError("BRK: importes del balance oficial no finitos o negativos.")
    esperado_bruto=float(balance["efectivo_insurance"])+float(balance["tbills"])+float(balance["efectivo_rail"])
    esperado_neto=float(balance["efectivo_insurance"])+float(balance["tbills"])-float(balance["tbills_pendientes"])
    if (not np.isclose(float(balance["cash_bruto"]),esperado_bruto,atol=1,rtol=0)
            or not np.isclose(float(balance["cash_neto"]),esperado_neto,atol=1,rtol=0)
            or esperado_neto<=0 or esperado_neto>esperado_bruto
            or not str(balance.get("fuente","")).startswith("https://www.berkshirehathaway.com/")):
        raise RuntimeError("BRK: los importes o la fuente del balance oficial no concilian.")
    return balance


def validar_acciones_brk(balance):
    """Exige la cantidad A/B del 10-Q para el control de capitalización, no para parsear CNBC."""
    if not isinstance(balance, dict):
        raise RuntimeError("BRK: falta el balance oficial para validar acciones A/B.")
    requeridos=("fecha_acciones","acciones_clase_a","acciones_clase_b")
    if any(k not in balance for k in requeridos):
        raise RuntimeError("BRK: el 10-Q oficial no contiene fecha y acciones Clase A/B.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",str(balance["fecha_acciones"])):
        raise RuntimeError("BRK: fecha de acciones A/B inválida.")
    if int(balance["acciones_clase_a"]) <= 0 or int(balance["acciones_clase_b"]) <= 0:
        raise RuntimeError("BRK: cantidad de acciones A/B inválida.")
    if datetime.strptime(balance["fecha_acciones"], "%Y-%m-%d").date() > AHORA.date():
        raise RuntimeError("BRK: la fecha de acciones informada es futura.")
    return balance



def controlar_capitalizacion_brk(balance, precio_a, precio_b, fecha_a, fecha_b, fecha_cierre, cap_cnbc, tolerancia=0.5):
    """Contrasta capitalización CNBC con acciones Clase A + B × sus cierres independientes."""
    balance = validar_acciones_brk(validar_balance_brk(balance))
    referencia = ult_cierre()
    if not (fecha_a == fecha_b == fecha_cierre == referencia):
        raise RuntimeError(
            f"BRK: los cierres A/B ({fecha_a}/{fecha_b}) no coinciden con el último cierre "
            f"NYSE ({referencia})."
        )
    valores = [float(precio_a), float(precio_b), float(cap_cnbc)]
    if not np.isfinite(valores).all() or min(valores) <= 0:
        raise RuntimeError("BRK: precios A/B o capitalización CNBC inválidos.")
    cap_ab = int(balance["acciones_clase_a"]) * valores[0] + int(balance["acciones_clase_b"]) * valores[1]
    diferencia = abs(cap_ab / valores[2] - 1) * 100
    if diferencia > tolerancia:
        raise RuntimeError(
            f"BRK: capitalización no concilia. CNBC={valores[2]:,.0f}; "
            f"acciones A+B × cierres={cap_ab:,.0f}; diferencia={diferencia:.3f}% "
            f"(máximo {tolerancia:.2f}%)."
        )
    return {
        "fecha_cierre": fecha_cierre,
        "fecha_acciones": balance["fecha_acciones"],
        "acciones_clase_a": int(balance["acciones_clase_a"]),
        "acciones_clase_b": int(balance["acciones_clase_b"]),
        "precio_clase_a": valores[0],
        "precio_clase_b": valores[1],
        "capitalizacion_cnbc": valores[2],
        "capitalizacion_acciones_ab": cap_ab,
        "diferencia_pct": diferencia,
        "tolerancia_pct": tolerancia,
        "estado": "conciliado",
    }


def bajar_control_capitalizacion_brk(balance, cap_cnbc):
    """Descarga cierres BRK-A y BRK-B del último día NYSE y valida ambos contra CNBC."""
    yf = _yf()
    cierre = ult_cierre()
    datos = yf.download(
        ["BRK-A", "BRK-B"], period="15d", interval="1d",
        auto_adjust=False, actions=False, group_by="ticker",
        progress=False, threads=False,
    )
    if datos is None or datos.empty or not isinstance(datos.columns, pd.MultiIndex):
        raise RuntimeError("BRK: Yahoo Finance no entregó cierres separados de Clase A y B.")
    tickers = set(datos.columns.get_level_values(0))
    precios, fechas = {}, {}
    for ticker in ("BRK-A", "BRK-B"):
        if ticker not in tickers:
            raise RuntimeError(f"BRK: falta la cotización {ticker} para el control de capitalización.")
        serie = pd.to_numeric(datos[ticker]["Close"], errors="coerce").dropna()
        idx = pd.to_datetime(serie.index, errors="coerce")
        validos = ~idx.isna()
        serie = serie.loc[validos].copy()
        idx = idx[validos]
        if getattr(idx, "tz", None) is not None:
            idx = idx.tz_localize(None)
        serie.index = idx.strftime("%Y-%m-%d")
        serie = serie[~serie.index.duplicated(keep="last")]
        serie = serie[serie.index <= cierre]
        if serie.empty:
            raise RuntimeError(f"BRK: no hay cierre verificable para {ticker}.")
        precios[ticker] = float(serie.iloc[-1])
        fechas[ticker] = str(serie.index[-1])
    return controlar_capitalizacion_brk(
        balance, precios["BRK-A"], precios["BRK-B"],
        fechas["BRK-A"], fechas["BRK-B"], cierre, cap_cnbc,
    )


def armar(S, Q, B, subs, subs_err, sectores=None):
    def fuente(datos, clave):
        w = datos["w"].astype(float).copy()
        ef = float(datos["ef"])
        ajuste_spy = "__SPY_AJUSTE_NETO_NO_DESGLOSADO"
        negativos = w[w < -1e-10]
        invalidos = [ticker for ticker in negativos.index if ticker != ajuste_spy]
        ajuste_valor = float(w.get(ajuste_spy, 0.0))
        if (not np.isfinite(w.to_numpy()).all() or not np.isfinite(ef) or ef < 0
                or invalidos or (clave != "SPY" and abs(ajuste_valor) > 1e-10)
                or ajuste_valor > 1e-10 or abs(ajuste_valor) > TOL_FUENTE + 1e-6):
            raise RuntimeError(f"{clave}: pesos no finitos, negativos no autorizados o ajuste neto fuera de tolerancia.")
        bruto = float(w.sum() + ef)
        if bruto > 100 + 1e-6:
            raise RuntimeError(f"{clave}: los pesos suman {bruto:.4f}%, más de 100%; no se reescalan.")
        faltante = 100 - bruto
        if faltante > TOL_FUENTE + 1e-6:
            raise RuntimeError(f"{clave}: faltan {faltante:.2f}% para completar la fuente (tolerancia {TOL_FUENTE:.1f}%).")
        n = datos["n"].copy()
        if faltante > 1e-6:
            k = f"__{clave}_NO_ASIGNADO"
            w.loc[k] = faltante
            n.loc[k] = f"{clave} · brecha de fuente sin asignar"
        return w, n, ef, faltante

    sw, sn, sef, gap_s = fuente(S, "SPY")
    qw, qn, qef, gap_q = fuente(Q, "QQQ")
    bs = float(sw.get("BRK", 0.0)); sw = sw.drop("BRK", errors="ignore")       # BRK dentro de SPY se reemplaza por su composición
    bw = B["w"].drop("BRK", errors="ignore")
    T = sorted(set(sw.index) | set(qw.index) | set(bw.index))
    nom = {}
    for n in (sn, B["n"], qn): nom.update(n.to_dict())
    if "GOOG" in nom:
        nom["GOOG"] = "Alphabet"
    r6 = lambda x: round(float(x), 7)
    sectores = sectores or S.get("sectores", {})
    D = dict(t=T, n=[str(nom.get(t, t)) for t in T],
             sector=[sectores.get(t, "No aplica" if str(t).startswith("__") else "Sin clasificar") for t in T],
             s=[r6(sw.get(t, 0)) for t in T], q=[r6(qw.get(t, 0)) for t in T], b=[r6(bw.get(t, 0)) for t in T],
             bs=r6(bs), cs=r6(sef), cq=r6(qef), cb=r6(B["ef"]), bp=r6(B["pv"]))
    vistos, lst = set(), []
    for e in subs or []:
        n, h = (e["texto"] or "").strip(), e["href"]; dom = re.sub(r"^https?://(www\.)?", "", h).split("/")[0].lower()
        url = h.split("#", 1)[0].rstrip("/")
        if n and "berkshirehathaway.com" not in dom and url not in vistos: vistos.add(url); lst.append([n, h])
    gap = dict(S=gap_s, Q=gap_q, raro=S.get("raro", 0.0), desconocido=Q.get("desconocido", 0.0),
               ajuste_neto_S=S.get("ajuste_neto_no_desglosado", 0.0),
               sin_tna_S=S.get("peso_sin_tna_derivado", 0.0), sin_tna_Q=Q.get("peso_sin_tna_derivado", 0.0))
    return D, lst, gap

def contar_negocios(subs):
    return len({re.sub(r"\s+", " ", str(nombre)).strip().casefold()
                for nombre, _ in subs if str(nombre).strip()})

GITHUB_OWNER, GITHUB_REPO = "maurosimeonoff", "InversionRacional"
URL_WEB = f"https://{GITHUB_OWNER}.github.io/{GITHUB_REPO}/"

def _nth_weekday(anio, mes, weekday, n):
    primero = date(anio, mes, 1)
    return primero + timedelta(days=(weekday - primero.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(anio, mes, weekday):
    siguiente = date(anio + (mes == 12), 1 if mes == 12 else mes + 1, 1)
    ultimo = siguiente - timedelta(days=1)
    return ultimo - timedelta(days=(ultimo.weekday() - weekday) % 7)


def _domingo_pascua(anio):
    # Algoritmo gregoriano de Meeus/Jones/Butcher.
    a = anio % 19
    b, c = divmod(anio, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(anio, mes, dia)


def _observado(fecha):
    if fecha.weekday() == 5:
        return fecha - timedelta(days=1)
    if fecha.weekday() == 6:
        return fecha + timedelta(days=1)
    return fecha


def feriados_bursatiles_eeuu(anio):
    """Feriados recurrentes de NYSE; el 1 de enero sábado no se observa."""
    primero = date(anio, 1, 1)
    feriados = set()
    if primero.weekday() != 5:
        feriados.add(_observado(primero))
    feriados.update({
        _nth_weekday(anio, 1, 0, 3),       # Martin Luther King Jr.
        _nth_weekday(anio, 2, 0, 3),       # Washington's Birthday
        _domingo_pascua(anio) - timedelta(days=2),  # Good Friday
        _last_weekday(anio, 5, 0),         # Memorial Day
        _observado(date(anio, 6, 19)),     # Juneteenth
        _observado(date(anio, 7, 4)),      # Independence Day
        _nth_weekday(anio, 9, 0, 1),       # Labor Day
        _nth_weekday(anio, 11, 3, 4),      # Thanksgiving
        _observado(date(anio, 12, 25)),    # Christmas
    })
    return feriados


def _cierre_anticipado(fecha):
    # NYSE: 13:00 ET el día posterior a Thanksgiving, en Christmas Eve
    # y en la víspera hábil de Independence Day cuando cae martes a viernes.
    thanksgiving = _nth_weekday(fecha.year, 11, 3, 4)
    if fecha == thanksgiving + timedelta(days=1):
        return True
    if fecha == date(fecha.year, 12, 24) and fecha.weekday() < 5:
        return True
    independencia = date(fecha.year, 7, 4)
    return independencia.weekday() in (1, 2, 3, 4) and fecha == independencia - timedelta(days=1)


def ult_cierre():
    # Usa el calendario NYSE y un margen de 15 minutos tras el cierre ordinario o anticipado.
    ny = AHORA.astimezone(ZoneInfo("America/New_York"))
    d = ny.date()
    while True:
        if d.weekday() >= 5 or d in feriados_bursatiles_eeuu(d.year):
            d -= timedelta(days=1)
            continue
        cierre = 13 * 60 + 15 if _cierre_anticipado(d) else 16 * 60 + 15
        if d == ny.date() and ny.hour * 60 + ny.minute < cierre:
            d -= timedelta(days=1)
            continue
        return d.strftime("%Y-%m-%d")

def validar_vigencia_holdings(fecha, fuente):
    """Valida la fecha efectiva; la antigüedad se informa, pero nunca invalida por sí sola."""
    try:
        dato = datetime.strptime(str(fecha), "%Y-%m-%d").date()
        referencia = datetime.strptime(ult_cierre(), "%Y-%m-%d").date()
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"{fuente}: fecha efectiva inválida ({fecha!r}).") from exc
    # Algunos proveedores sellan el archivo con fecha calendario posterior al cierre
    # (por ejemplo, QQQ el sábado 19 y SPY el viernes 18). Se acepta cada fecha
    # independiente hasta hoy; una fecha realmente futura sigue siendo inválida.
    if dato > AHORA.date():
        raise RuntimeError(f"{fuente}: fecha efectiva {dato:%d/%m/%Y} posterior a hoy {AHORA:%d/%m/%Y}.")
    sesiones = 0
    cursor = dato + timedelta(days=1)
    while cursor <= referencia:
        if cursor.weekday() < 5 and cursor not in feriados_bursatiles_eeuu(cursor.year):
            sesiones += 1
        cursor += timedelta(days=1)
    # Se devuelve la antigüedad en ruedas para diagnóstico; no existe un máximo de vigencia.
    return sesiones

def ant(dato, umbral=None):
    if not dato: return ""
    n = (AHORA.date() - datetime.strptime(dato, "%Y-%m-%d").date()).days
    clase = "w data-age" if umbral else "data-age"
    aviso = ": verificar" if umbral and n > umbral else ""
    return f' <span class="{clase}" data-date="{dato}" data-threshold="{umbral or ""}">· {n} d{aviso}</span>'

def enteros(v):  # reparte 100 en enteros (método del mayor resto)
    v = np.array(v, float); v = v / v.sum() * 100; f = np.floor(v)
    for i in np.argsort(-(v - f))[:int(round(100 - f.sum()))]: f[i] += 1
    return [int(x) for x in f]

def pagina(frag):  # envoltorio para publicar como página web independiente
    return ('<!doctype html><html lang="es-AR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="description" content="Tablero independiente de análisis, exposición y comparación histórica de SPY, QQQ y Berkshire Hathaway.">'
            '<meta property="og:type" content="website">'
            '<meta property="og:title" content="Inversión Racional · Finanzas">'
            '<meta property="og:description" content="Análisis de exposición, rendimiento y riesgo de SPY, QQQ y Berkshire Hathaway.">'
            '<meta property="og:url" content="https://maurosimeonoff.github.io/InversionRacional/">'
            '<meta name="theme-color" content="#000000">'
            '<meta name="application-name" content="Inversión Racional">'
            '<link rel="icon" type="image/svg+xml" href="favicon.svg?v=20261205">'
            '<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,500;1,8..60,400;1,8..60,500&display=swap" rel="stylesheet">'
            '<title>Inversión Racional · Finanzas</title>'
            """<style>html,body{height:100%;margin:0;overflow:hidden;background:#09080F;color:#F5F1FA;color-scheme:dark}body{padding:0}
/* Tokens visuales Accenture sobre tema oscuro */
#w{--bg:#08070D;--sf:#15111E;--bd:#30283E;--tx:#FFFFFF;--t2:#D4CCDE;--t3:#A2A2A0;--ac:#A100FF;--active:#A100FF;--spy:#A100FF;--qqq:#FF50A0;--brk:#E6E6DC;--optimal:#BE82FF;--portfolio:#FFFFFF;--gray-dark:#202020;--gray-mid:#616160;--gray-light:#A2A2A0;font:16px/1.5 Inter,ui-sans-serif,system-ui,sans-serif;grid-template-columns:158px minmax(0,1fr);gap:12px;padding:12px}
#w .nav{padding:13px 8px}#w .brand{font-size:22px;padding:4px 8px 15px}#w .nav-heading{font-size:10px;line-height:1.25}#w .nav-heading-link{display:block;color:inherit;text-decoration:none;cursor:pointer}#w .nav-heading-link:hover{color:#D5A9FF}
#w .nav-bottom{margin-top:7px;padding-top:0;border:0}#w .nav-bottom button{justify-content:flex-start;text-align:left}
#w .nav-bottom .music-toggle{display:flex;align-items:center;gap:9px;width:100%;min-height:40px;border:1px solid rgba(166,157,180,.2);border-radius:8px;background:#15111E;color:#D4CCDE;padding:9px 10px;font:600 12px Inter,ui-sans-serif,system-ui,sans-serif;transition:background .08s,border-color .08s,color .08s}
#w .nav-bottom .music-toggle .nav-icon{width:16px;height:16px;flex:0 0 16px}
#w .nav-bottom .music-toggle[aria-pressed="true"]{border-color:rgba(190,130,255,.62);background:#21152D;color:#E9D7FF}
#w .nav-bottom .music-toggle:focus-visible{outline:2px solid #BE82FF;outline-offset:3px}
#w .nav button{font-size:13.5px;padding:11px 9px}#w .pages{padding:8px 10px 5px}
#w .view>h1{display:inline-block;vertical-align:baseline;margin:0 12px 7px 0}#w .view>.sub{display:inline-block;vertical-align:baseline;margin:0 0 9px;color:#A2A2A0;font-size:14px;line-height:1.45}
#w h2{font-size:14px}#w .ctl .it,#w .ctl input[type=number],#w .ctl select{font-size:14px}#w .ctl button{font-size:13px}
#w table{font-size:14px}#w th{font-size:13px}#w td{font-size:14px}#w .cmp #ct th,#w .cmp #ct td{font-size:12.5px;line-height:1.3}
#w .date-controls{gap:12px}#w .date-field{gap:6px;flex:0 0 auto}#w .date-controls .date-text{width:78px;min-width:78px;flex:0 0 78px;font-size:11.5px}#w .calendar-button{flex:0 0 28px;width:28px;height:28px}
#w .method-grid{grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:10px;height:calc(100% - 46px)}
#w .mt{padding:12px 13px;overflow:auto;font-size:14px;line-height:1.45}#w .mt h4{font-size:12.5px;margin-bottom:8px}#w .mt li{margin:4px 0}#w .mt table,#w .mt td,#w .mt th{font-size:13px!important;line-height:1.35}
#w #objectiveText li{font-size:13px;line-height:1.4;margin:5px 0}
#w #p4{display:flex;flex-direction:column}#w #p4>.section-head{flex:0 0 auto}#w #p4 .sb{flex:1 1 0;height:auto;min-height:0;overflow:auto;columns:3;font-size:14px;line-height:1.45}
#w #p5{display:flex;flex-direction:column;min-height:0}#w #brkSummary{flex:0 0 auto;margin:0 0 7px;grid-template-columns:minmax(240px,1fr)}
#w #brkSummary>div{font-size:14px;line-height:1.45;padding:9px 12px}#w #brkSummary b{font-size:15px}#w #brkSummary strong{display:inline-block;font-size:17px;color:#FFFFFF;margin-right:14px}#w #brkSummary div div{display:inline-block;margin-right:16px}
#w #brkFlow{height:auto!important;min-height:0;flex:1 1 auto}#w .S{color:var(--spy)!important}#w .Q{color:var(--qqq)!important}#w .B{color:var(--brk)!important}
#w .chip{font-size:13px}#w .range-controls button{font-size:11.5px}#w .flow-note,#w #brkFinNote{font-size:12.5px}
@media(max-width:1250px){#w{grid-template-columns:150px minmax(0,1fr)}#w .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr))}#w #p4 .sb{columns:2}}
@media(max-width:960px){#w{grid-template-columns:138px minmax(0,1fr)}#w .nav-heading{font-size:10px}#w .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto;height:auto}#w .mt{min-height:180px}}
@media(max-width:760px){#w .view>h1,#w .view>.sub{display:block;margin-right:0}#w .view>.sub{font-size:13px;margin-bottom:8px}#w .method-grid{grid-template-columns:repeat(2,minmax(0,1fr))}#w .mt{min-height:0}#w #p4 .sb{height:auto;columns:2}#w #brkSummary>div{display:block}#w #brkSummary strong,#w #brkSummary div div{display:block;margin:3px 0}#w #brkFlow{height:620px!important;min-height:620px}}
@media(max-width:460px){#w .method-grid{grid-template-columns:1fr}#w .mt{min-height:0}#w #p4 .sb{columns:1}#w .date-controls{flex-wrap:wrap;gap:8px}#w .date-controls .date-text{width:78px;min-width:78px;flex-basis:78px}}
@media(prefers-reduced-motion:reduce){#w .gr>div,#w .nav button,#w button{transition:none!important}}


/* Metodología: sección independiente, anclada al pie de la navegación. */
#w .nav-bottom{
  display:block!important;
  flex:0 0 auto;
  width:100%;
  margin: auto 0 0!important;
  padding:12px 0 0!important;
  border-top:1px solid rgba(166,157,180,.24)!important;
}
#w .nav-bottom button{
  width:100%;
  justify-content:flex-start;
  text-align:left;
}
@media(max-width:760px){
  #w .nav-bottom{
    display:block!important;
    flex:0 0 100%;
    width:100%;
    margin:5px 0 0!important;
    padding:7px 0 0!important;
    border-top:1px solid rgba(166,157,180,.24)!important;
  }
  #w .nav-bottom button{
    flex:0 0 100%;
    width:100%;
    justify-content:flex-start;
    text-align:left;
  }
}


/* Metodología: lectura continua, sin tarjetas con scroll independiente. */
#w #p3{overflow-y:auto;overscroll-behavior:contain}
#w #p3 .method-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:none;grid-auto-rows:auto;align-content:start;height:auto;gap:12px;padding-bottom:18px}
#w #p3 .method-grid>.mt:first-child{grid-column:1/-1}
#w #p3 .mt{overflow:visible;min-height:0;padding:16px 18px;font-size:14.5px;line-height:1.55}
#w #p3 .mt h4{font-size:14px;line-height:1.35;margin:0 0 10px}
#w #p3 .mt li{margin:7px 0}
#w #p3 .mt table,#w #p3 .mt td,#w #p3 .mt th{font-size:13.5px!important;line-height:1.45}
#w #p3 #objectiveText li{font-size:14px;line-height:1.5;margin:6px 0}
@media(max-width:460px){#w #p3 .method-grid{grid-template-columns:1fr}#w #p3 .method-grid>.mt:first-child{grid-column:auto}}
/* Navegación: vistas estables; la transición se activa por selección explícita, nunca por scroll. */
#w .view.view-enter{animation:ir-view-enter .28s cubic-bezier(.2,.75,.25,1) both}
@keyframes ir-view-enter{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}
#w .archive-sources{margin-top:8px;padding-top:7px;border-top:1px solid rgba(166,157,180,.22);color:#BFB4CC;font-size:11.5px;line-height:1.55}
#w .archive-sources .archive-label{display:block;margin-bottom:3px;color:#E8D7F5;font-weight:750;letter-spacing:.025em}
#w .archive-note{margin:5px 0 0;color:#A99EB4;font-size:10.5px;line-height:1.4}
#w .archive-sources a{color:#D5A9FF;text-decoration:none;border-bottom:1px solid rgba(213,169,255,.25)}
#w .archive-sources a:hover{color:#FFFFFF;border-color:#A100FF}
/* Metodología: 1 bloque introductorio + 6 módulos, sin filas implícitas. */
#w #p3 .method-grid{grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr));height:calc(100% - 42px);gap:9px}
#w #p3 .method-grid>.mt:first-child{grid-column:1/-1}
#w #p3 .mt{min-height:0;overflow:auto;padding:10px 11px;font-size:12.5px;line-height:1.34}
#w #p3 .mt h4{font-size:12px;line-height:1.3;margin:0 0 6px}
#w #p3 .mt li{margin:3px 0}
#w #p3 .archive-sources details{margin-top:5px}
#w #p3 .archive-sources summary{color:#D5A9FF;font-size:11.5px;font-weight:700;cursor:pointer}
#w #p3 .archive-sources p{margin:5px 0 0}
@media(max-width:1250px){#w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(4,minmax(0,1fr))}}
@media(max-width:760px){
 #w .nav{position:sticky;top:0;z-index:100}
 #w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:none;height:auto}
 #w #p3 .mt{overflow:visible}
}
@media(max-width:460px){#w #p3 .method-grid{grid-template-columns:1fr}}
@media(max-width:1450px),(max-height:850px){
 #w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(4,minmax(0,1fr));height:calc(100% - 42px)}
}
@media(prefers-reduced-motion:reduce){#w .view.view-enter{animation:none!important}}
/* La bienvenida ocupa una pantalla fija: sin scroll y sin mostrar la app detrás mientras se prepara la cita. */
#w .fin-splash{overflow:hidden}
#w.app-preparing>.nav,#w.app-preparing>.pages{visibility:hidden}

/* Evita que las reglas responsive de Comparativa muestren una pestaña inactiva. */
#w #p2[style*="display: none"]{display:none!important}


/* Volatilidad: análisis separado, con los mismos tokens, escalas y tipografía del tablero. */
#w #p8{height:100%;min-height:0;display:flex!important;flex-direction:column;gap:6px;overflow:hidden!important;padding:0 0 2px}
#w #p8 .section-head{flex:0 0 auto;margin:0}
#w #p8 .section-head h1{margin:0}
#w #p8 .vol-toolbar{flex:0 0 auto;display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:7px 9px;background:#15111E;border:1px solid #30283E;border-radius:8px;color:#D8CEE1;font-size:12px}
#w #p8 .vol-toolbar label{display:inline-flex;align-items:center;gap:5px;font-weight:650}
#w #p8 .vol-toolbar select,#w #p8 .vol-toolbar input[type=number]{background:#171321;color:#EEE;border:1px solid #493653;border-radius:5px;padding:4px 6px;font:600 12px Inter,system-ui,sans-serif}
#w #p8 #volThreshold{width:54px}
#w #p8 #volThresholdShare{color:#D5B5F2;font-size:11px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
#w #p8 #volThresholdRange{width:clamp(85px,11vw,150px);accent-color:#BE82FF}
#w #p8 .vol-toolbar button{border:1px solid #493653;background:#21182B;color:#E9D8FA;border-radius:6px;padding:5px 9px;font:650 11px Inter,system-ui,sans-serif;cursor:pointer}
#w #p8 .vol-toolbar button:disabled{opacity:.4;cursor:not-allowed}
#w #p8 .vol-toolbar button.on{border-color:#BE82FF;background:#39234B;color:#FFFFFF;box-shadow:inset 0 0 0 1px rgba(190,130,255,.18)}
#w #p8 .vol-check input{accent-color:#BE82FF}
#w #p8 #volLatest{margin-left:auto;color:#BEB5CA;font-variant-numeric:tabular-nums}
#w #p8 .vol-top-grid,#w #p8 .vol-bottom-grid{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(280px,.75fr);gap:8px;min-width:0}
#w #p8 .vol-card{display:flex;flex-direction:column;min-width:0;min-height:0;padding:7px 9px;border:1px solid #34243F;border-radius:8px;background:rgba(21,17,27,.72);overflow:hidden}
#w #p8 .vol-card>header{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 3px;color:#EEE;font-size:12px}
#w #p8 .vol-card>header span{color:#A2A2A0;font-size:10px;font-weight:500}
#w #p8 .vol-horizon{display:flex;align-items:center;gap:6px;margin-top:3px;color:#BEB5CA;font-size:11px}
#w #p8 .vol-horizon select{background:#171321;color:#EEE;border:1px solid #493653;border-radius:5px;padding:3px 5px;font:600 10px Inter,system-ui,sans-serif}
#w #p8 #volChart,#w #p8 #volDiffChart{height:clamp(175px,29vh,245px);width:100%}
#w #p8 .vol-main-card{flex:0 0 auto}
#w #p8 .vol-bucket-toolbar{display:flex;align-items:center;gap:7px;flex-wrap:wrap;color:#BEB5CA;font-size:11px}
#w #p8 .vol-bucket-toolbar label{display:inline-flex;align-items:center;gap:4px}
#w #p8 .vol-bucket-toolbar select{background:#171321;color:#EEE;border:1px solid #493653;border-radius:5px;padding:3px 5px;font:600 11px Inter,system-ui,sans-serif}
#w #p8 .vol-table-scroll{max-height:none;min-height:0;overflow:visible;overscroll-behavior:contain}
#w #p8 #volMainTable thead th{position:sticky;top:0;z-index:2}
#w #p8 #volMainTable small{font-size:10px}
#w #p8 #volMainTable th,#w #p8 #volMainTable td{padding:2px 4px;line-height:1.15;font-size:11px}
#w #p8 #volMainTable th:nth-child(2),#w #p8 #volMainTable td:nth-child(2){width:56px;max-width:56px;overflow:hidden;text-overflow:clip}
#w #p8 #volMainTable .vol-horizon-active{background:rgba(190,130,255,.13);box-shadow:inset 0 1px 0 rgba(190,130,255,.35),inset 0 -1px 0 rgba(190,130,255,.35)}
#w #p8 #volMainTable .vol-row-threshold td{border-top:1px solid rgba(105,80,120,.65)}
#w #p8 #volMainTable .vol-row-threshold td:first-child{color:#D8C5E9}
@media(max-height:740px) and (min-width:1051px){
 #w #p8 #volChart,#w #p8 #volDiffChart{height:200px!important}
 #w #p8 .vol-table-scroll{max-height:260px}
}
#w #p8 .vol-table-scroll{max-width:100%;overflow-x:auto;overscroll-behavior-x:contain}
#w #p8 table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:10px}
#w #p8 th,#w #p8 td{padding:5px 6px;border-bottom:1px solid rgba(90,75,103,.42);text-align:right;white-space:nowrap;font-size:11px}
#w #p8 th{color:#BEB5CA;font-size:11px;font-weight:700;background:#171321}
#w #p8 th:first-child,#w #p8 td:first-child{text-align:left;position:sticky;left:0;background:#171321;z-index:1}
#w #p8 td:first-child{color:#EEE;font-weight:650}
#w #p8 .vol-positive{color:var(--positive)}
#w #p8 .vol-negative{color:var(--negative)}
#w #p8 .vol-neutral{color:#A2A2A0}
#w #p8 .vol-row-diff td{border-top:1px solid #695078;font-weight:750}
#w #p8 .vol-footnote{display:none}
#w #p8 .vol-error{color:var(--negative);font-size:11px}
/* En 14 pulgadas se compacta la tabla completa; todos los horizontes deben quedar visibles sin scroll lateral. */
@media (min-width:761px) and (max-width:1400px){
 #w #p8 .vol-table-scroll{overflow-x:hidden!important}
 #w #p8 #volMainTable{width:100%!important;max-width:100%!important;min-width:0!important;table-layout:fixed!important;border-collapse:collapse!important;border-spacing:0!important}
 #w #p8 #volMainTable col:nth-child(1){width:175px!important}
 #w #p8 #volMainTable col:nth-child(2){width:65px!important}
 #w #p8 #volMainTable col:nth-child(3){width:48px!important}
 #w #p8 #volMainTable col:nth-child(4){width:50px!important}
 #w #p8 #volMainTable col:nth-child(5){width:50px!important}
 #w #p8 #volMainTable col:nth-child(n+6){width:5.5%!important}
 #w #p8 #volMainTable th,#w #p8 #volMainTable td{
  box-sizing:border-box!important;min-width:0!important;padding:1px 1px!important;font-size:11px!important;line-height:1.12!important;
 }
 #w #p8 #volMainTable th:nth-child(n+6),#w #p8 #volMainTable td:nth-child(n+6){
  padding:1px 1px!important;font-size:11px!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;text-align:center!important;
 }
 #w #p8 #volMainTable td:nth-child(n+6) small{font-size:10px!important}
 #w #p8 #volMainTable td:first-child{overflow-wrap:anywhere!important}
}
@media(max-width:1050px){#w #p8 .vol-top-grid,#w #p8 .vol-bottom-grid{grid-template-columns:1fr}#w #p8 #volChart,#w #p8 #volDiffChart{height:250px}}
@media(max-width:760px){#w #p8 .vol-toolbar{gap:6px;padding:6px}#w #p8 #volLatest{width:100%;margin-left:0}#w #p8 #volThresholdRange{width:95px}#w #p8 .vol-card{padding:6px}#w #p8 .vol-top-grid,#w #p8 .vol-bottom-grid{grid-template-columns:minmax(0,1fr)}#w #p8 #volChart,#w #p8 #volDiffChart{height:280px}#w #p8 table{min-width:700px}}

</style></head><body>"""
            + frag + '</body></html>')


BASE = ["SPY", "QQQ", "BRK-A", "BRK-B"]
# Universo permitido en «Otro». BTC-USD es una referencia spot, no un ETF.
ETFS_EXTRA = [
    "BND", "CWB", "DBC", "EEM", "EFA", "EMB", "GBTC", "GLD",
    "HYG", "IWD", "IWF", "IWM", "LQD", "MDY", "PFF", "RSP", "TIP", "TLT",
    "VNQ", "VWO",
]
NOMBRES_ETF = {
    "SPY": "State Street SPDR S&P 500 ETF Trust",
    "QQQ": "Invesco QQQ Trust, Series 1",
    "BRK-A": "Berkshire Hathaway Inc. (Clase A)",
    "BRK-B": "Berkshire Hathaway Inc. (Clase B)",
    "BND": "Vanguard Total Bond Market ETF",
    "BTC-USD": "Bitcoin · precio spot (referencia, no ETF)",
    "CWB": "SPDR Bloomberg Convertible Securities ETF",
    "DBC": "Invesco DB Commodity Index Tracking Fund",
    "EEM": "iShares MSCI Emerging Markets ETF",
    "EFA": "iShares MSCI EAFE ETF",
    "EMB": "iShares J.P. Morgan USD Emerging Markets Bond ETF",
    "GBTC": "Grayscale Bitcoin Trust ETF",
    "GLD": "SPDR Gold Shares",
    "HYG": "iShares iBoxx $ High Yield Corporate Bond ETF",
    "IWD": "iShares Russell 1000 Value ETF",
    "IWF": "iShares Russell 1000 Growth ETF",
    "IWM": "iShares Russell 2000 ETF",
    "LQD": "iShares iBoxx $ Investment Grade Corporate Bond ETF",
    "MDY": "SPDR S&P MidCap 400 ETF Trust",
    "PFF": "iShares Preferred and Income Securities ETF",
    "RSP": "Invesco S&P 500 Equal Weight ETF",
    "TIP": "iShares TIPS Bond ETF",
    "TLT": "iShares 20+ Year Treasury Bond ETF",
    "VNQ": "Vanguard Real Estate ETF",
    "VWO": "Vanguard FTSE Emerging Markets ETF",
}


def pagina_404():
    # GitHub Pages sirve este archivo al abrir o refrescar una ruta interna.
    return """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Abriendo sección…</title></head><body><script>
(function(){var destino='/InversionRacional/?__ruta='+encodeURIComponent(location.pathname+location.search+location.hash);location.replace(destino);})();
</script></body></html>"""


def _yf():  # usa yfinance si está instalado y es reciente; si no, lo instala/actualiza una sola vez
    try:
        import yfinance as yf
        v = tuple(int(x) for x in yf.__version__.split(".")[:3] if x.isdigit())
        if v < (0, 2, 50): raise ImportError
    except Exception:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "yfinance"], check=True)
        import importlib, yfinance as yf
        importlib.reload(yf)
    return yf

def leer_extras():  # símbolo adicional opcional: parámetro Otro_activo (Colab)
    ex = []
    if (Otro_activo or "").strip(): ex.append(Otro_activo.strip().upper())
    return list(dict.fromkeys(ex))



VIX_HISTORICO_URL = "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"


def _parsear_historico_volatilidad(contenido):
    """Normaliza el CSV oficial de VIX publicado por Cboe."""
    import csv
    lineas = str(contenido).lstrip("\ufeff").splitlines()
    fila_encabezado = None
    for i, linea in enumerate(lineas[:20]):
        try:
            encabezados = [re.sub(r"[^a-z0-9]+", " ", x.strip().lower().lstrip("\ufeff")).strip()
                           for x in next(csv.reader([linea]))]
        except (csv.Error, StopIteration):
            continue
        if any(x == "date" or x == "fecha" for x in encabezados) and any(
            x in ("close", "vix close") for x in encabezados
        ):
            fila_encabezado = i
            break
    if fila_encabezado is None:
        raise ValueError("VIX: no se encontró encabezado fecha/cierre en CSV Cboe.")
    tabla = pd.read_csv(io.StringIO("\n".join(lineas[fila_encabezado:])), dtype=str)
    columnas = {re.sub(r"[^a-z0-9]+", " ", str(col).strip().lower().lstrip("\ufeff")).strip(): col
                for col in tabla.columns}
    fecha_col = next((columnas[k] for k in ("date", "fecha") if k in columnas), None)
    valor_col = next((columnas[k] for k in ("close", "vix close") if k in columnas), None)
    if fecha_col is None or valor_col is None:
        raise ValueError(f"VIX: encabezados de fecha/cierre no reconocidos: {list(columnas)}.")
    fechas = pd.to_datetime(tabla[fecha_col].astype(str).str.strip(),
                            format="%m/%d/%Y", errors="coerce")
    valores = pd.to_numeric(tabla[valor_col].astype(str).str.strip().str.replace(",", "", regex=False),
                            errors="coerce")
    datos = pd.DataFrame({"fecha": fechas, "valor": valores}).dropna()
    datos = datos[(datos["valor"] > 0) & np.isfinite(datos["valor"])]
    if datos.empty:
        raise ValueError("VIX: la fuente no devolvió cierres válidos.")
    if datos["fecha"].duplicated().any():
        raise ValueError("VIX: la fuente contiene fechas duplicadas.")
    datos = datos.sort_values("fecha").reset_index(drop=True)
    if len(datos) < 100 or datos["fecha"].min() > pd.Timestamp("1990-01-09"):
        raise ValueError("VIX: el CSV Cboe no contiene la cobertura histórica esperada desde 1990.")
    return [{"date": f.strftime("%Y-%m-%d"), "value": float(v)}
            for f, v in zip(datos["fecha"], datos["valor"])]


def actualizar_historico_volatilidad(anterior=None, refrescar=True):
    """Actualiza exclusivamente el histórico diario de VIX desde Cboe."""
    anterior = anterior if isinstance(anterior, dict) else {}
    previas = anterior.get("series", {}) if isinstance(anterior.get("series"), dict) else {}
    fuentes_previas = anterior.get("sources", {}) if isinstance(anterior.get("sources"), dict) else {}
    unicos = {}
    previo = previas.get("vix", [])
    if isinstance(previo, list):
        for fila in previo:
            try:
                fecha, valor = str(fila["date"]), float(fila["value"])
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha) and np.isfinite(valor) and valor > 0:
                    unicos[fecha] = valor
            except (KeyError, TypeError, ValueError):
                continue
    errores_fuente = []
    if refrescar:
        try:
            respuesta = requests.get(VIX_HISTORICO_URL,
                                     headers={"User-Agent": UA, "Referer": VIX_HISTORICO_URL},
                                     timeout=(10, 60))
            respuesta.raise_for_status()
            for fila in _parsear_historico_volatilidad(respuesta.text):
                unicos[fila["date"]] = fila["value"]
        except Exception as exc:
            detalle = f"{type(exc).__name__}: {str(exc)[:220]}"
            errores_fuente.append(detalle)
    filas = [{"date": fecha, "value": unicos[fecha]} for fecha in sorted(unicos)]
    prev_meta = fuentes_previas.get("vix", {}) if isinstance(fuentes_previas.get("vix"), dict) else {}
    ahora = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).isoformat(timespec="seconds")
    fuente = {
        "name": "Cboe · VIX", "attribution": "Cboe", "url": VIX_HISTORICO_URL,
        "from": filas[0]["date"] if filas else prev_meta.get("from"),
        "latest": filas[-1]["date"] if filas else prev_meta.get("latest"),
        "count": len(filas), "checked_at": ahora if refrescar else prev_meta.get("checked_at"),
        "error": " | ".join(errores_fuente) if errores_fuente else None,
    }
    if errores_fuente:
        print("VIX: falló la fuente histórica: " + " | ".join(errores_fuente))
    print(f"VIX: histórico reconciliado, {len(filas)} cierres; desde {fuente['from']} hasta {fuente['latest']}.")
    return {
        "version": 1, "series": {"vix": filas}, "sources": {"vix": fuente},
        "updated_at": ahora if refrescar else anterior.get("updated_at"),
        "errors": ["VIX: " + error for error in errores_fuente],
    }


RETENCION_DIVIDENDOS = 0.35
FRACCION_DIVIDENDO_NETA = 1.0 - RETENCION_DIVIDENDOS

def indice_retorno_total_neto(cierre, dividendos, ganancias_capital=None, fraccion_neta=FRACCION_DIVIDENDO_NETA):
    """Índice de retorno total: Close (splits) + distribuciones netas reinvertidas en fecha ex."""
    if not 0 <= float(fraccion_neta) <= 1:
        raise ValueError("La fracción neta de distribuciones debe estar entre 0 y 1.")
    c = cierre.copy() if isinstance(cierre, pd.Series) else pd.Series(cierre)
    d = dividendos.copy() if isinstance(dividendos, pd.Series) else pd.Series(dividendos, index=c.index)
    g = (ganancias_capital.copy() if isinstance(ganancias_capital, pd.Series)
         else pd.Series(ganancias_capital if ganancias_capital is not None else 0.0, index=c.index))
    c = c[~c.index.duplicated(keep="last")]
    d = d.groupby(level=0).sum()
    g = g.groupby(level=0).sum()
    indices = c.index.union(d.index).union(g.index).sort_values()
    c = pd.to_numeric(c.reindex(indices), errors="coerce").ffill()
    d = pd.to_numeric(d.reindex(indices), errors="coerce").fillna(0.0)
    g = pd.to_numeric(g.reindex(indices), errors="coerce").fillna(0.0)
    valido = c.notna() & np.isfinite(c.to_numpy(dtype=float)) & c.gt(0)
    c, distribuciones = c.loc[valido], (d + g).loc[valido]
    if c.empty:
        return pd.Series(dtype=float)
    if not np.isfinite(distribuciones.to_numpy(dtype=float)).all() or (distribuciones < -1e-9).any():
        raise RuntimeError("Yahoo Finance informó distribuciones no válidas.")
    factores = (c + distribuciones * float(fraccion_neta)) / c.shift(1)
    factores.iloc[0] = 1.0
    if not np.isfinite(factores.to_numpy(dtype=float)).all() or (factores <= 0).any():
        raise RuntimeError("No se pudo construir un índice de retorno total coherente.")
    return c.iloc[0] * factores.cumprod()


def migrar_px_a_retorno_neto(px):
    """Migra el caché histórico desde Adj Close bruto usando Close y distribuciones guardadas."""
    if not isinstance(px, dict) or not isinstance(px.get("a"), dict) or not px["a"]:
        return False
    actual = px.get("retencion_dividendos")
    try:
        if actual is not None and abs(float(actual) - RETENCION_DIVIDENDOS) <= 1e-12:
            return False
    except (TypeError, ValueError):
        pass
    for ticker, activo in px["a"].items():
        cierre, dividendos = activo.get("c"), activo.get("d")
        if not isinstance(cierre, list) or not isinstance(dividendos, list) or len(cierre) != len(dividendos) or not cierre:
            raise RuntimeError(f"{ticker}: el caché no contiene Close y dividendos completos; no se puede aplicar la retención neta.")
        ganancias = activo.get("cg", [0.0] * len(cierre))
        if not isinstance(ganancias, list) or len(ganancias) != len(cierre):
            raise RuntimeError(f"{ticker}: la serie de ganancias de capital no coincide con Close.")
        indice = indice_retorno_total_neto(pd.Series(cierre), pd.Series(dividendos), pd.Series(ganancias))
        if len(indice) != len(cierre):
            raise RuntimeError(f"{ticker}: el índice neto no conserva la longitud de la serie original.")
        activo["v"] = np.round(indice.to_numpy(dtype=float), 8).tolist()
        activo["cg"] = [float(x or 0.0) for x in ganancias]
    px["retencion_dividendos"] = RETENCION_DIVIDENDOS
    return True

def bajar_precios(tks, nombres, extras):  # Close ajustado por splits + distribuciones netas, alineados al calendario de SPY
    yf = _yf()
    df = yf.download(tks, period="max", interval="1d", auto_adjust=False, actions=True,
                     group_by="ticker", progress=False, threads=True)
    cols = set(df.columns.get_level_values(0))
    if "SPY" not in cols: raise RuntimeError("Yahoo Finance no entregó datos de SPY")
    # Yahoo puede incluir la vela de la sesión aún abierta. Solo se publican ruedas
    # completas según el calendario NYSE, con margen para cierres ordinarios y anticipados.
    limite_cierre = pd.Timestamp(ult_cierre())
    def serie(t):
        x = df[t]
        c = x["Close"].dropna()
        d = x["Dividends"] if "Dividends" in x.columns else pd.Series(0.0, index=c.index)
        cg = x["Capital Gains"] if "Capital Gains" in x.columns else pd.Series(0.0, index=c.index)
        for s in (c, d, cg):
            s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
        c = c[c.index <= limite_cierre]
        d = d[d.index <= limite_cierre]
        cg = cg[cg.index <= limite_cierre]
        c = c[~c.index.duplicated(keep="last")]
        d = d.groupby(level=0).sum()
        cg = cg.groupby(level=0).sum()
        p = indice_retorno_total_neto(c, d, cg)
        return x, p[p > 0], c[c > 0], pd.to_numeric(d, errors="coerce").fillna(0), pd.to_numeric(cg, errors="coerce").fillna(0)
    cal = serie("SPY")[1].index
    A, M, DV = {}, {}, {}
    for t in tks:
        if t not in cols: continue
        x, p, c, d, cg = serie(t)
        if len(p) < 30: continue
        calendario = p.index.union(cal)
        pcal = p.reindex(calendario).ffill().reindex(cal)
        ccal = c.reindex(calendario).ffill().reindex(cal)
        dcal = d.reindex(calendario).fillna(0).reindex(cal).fillna(0)
        cgcal = cg.reindex(calendario).fillna(0).reindex(cal).fillna(0)
        valid = pcal.notna() & ccal.notna()
        indices = np.flatnonzero(valid.to_numpy())
        if not len(indices): continue
        i0 = int(indices[0])
        v = pcal.iloc[i0:].to_numpy()
        cierre = ccal.iloc[i0:].to_numpy()
        dividendos = dcal.iloc[i0:].to_numpy()
        ganancias_capital = cgcal.iloc[i0:].to_numpy()
        if "Volume" in x:
            volumen = (x["Close"] * x["Volume"]).dropna()
            volumen.index = pd.to_datetime(volumen.index).tz_localize(None).normalize()
            volumen = volumen[volumen.index <= limite_cierre]
            dv = volumen.tail(60).mean() / 1e6 if not volumen.empty else np.nan
        else:
            dv = np.nan
        DV[t] = float(dv) if np.isfinite(dv) else None
        nom, mon = nombres.get(t), "USD"
        if t in extras:                                           # los símbolos personalizados deben cotizar en USD
            try:
                tk = yf.Ticker(t); mon = tk.fast_info["currency"] or "s/d"; nom = nom or tk.info.get("longName") or tk.info.get("shortName")
            except Exception: mon = "s/d"
            if str(mon).upper() != "USD":
                continue                                             # excluye activos en otra moneda o sin moneda verificable
        if t != "BRK-B" or t in extras:                           # BRK-B puede ser auxiliar para sumar el volumen de BRK-A
            A[t] = {
                "s": i0,
                "v": np.round(v, 8).tolist(),                     # índice de retorno total con 65% de distribuciones reinvertidas
                "c": np.round(cierre, 6).tolist(),                # Close, con ajustes por splits
                "d": np.round(dividendos, 8).tolist(),            # dividendos por acción en fecha ex
                "cg": np.round(ganancias_capital, 8).tolist(),    # distribuciones de ganancias de capital, si Yahoo las informa
            }
        M[t] = {"n": nom or t, "c": mon, "v": None if not np.isfinite(dv) else round(float(dv), 0), "w": "índice de precios: no incluye dividendos" if t.startswith("^") else ""}
    if "BRK-A" in M:
        va, vb = DV.get("BRK-A"), DV.get("BRK-B")
        M["BRK-A"]["v"] = round(va + vb, 0) if va is not None and vb is not None else None
    return {"f": [d.strftime("%Y-%m-%d") for d in cal], "a": A, "m": M,
            "retencion_dividendos": RETENCION_DIVIDENDOS}
# ---------- salida ----------
HTML_T = r'''
<style>
#w{--bg:#FFFFFF;--sf:#FFFFFF;--bd:#E5E5E5;--tx:#f3f7f8;--t2:#202020;--t3:#666666;--ac:#A100FF;--active:#80e28e;color-scheme:dark;font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;font-size:14px;color:var(--tx);background:var(--bg);padding:8px;box-sizing:border-box;width:100%;height:100vh;min-height:0;overflow:hidden;margin:0;display:grid;grid-template-columns:148px minmax(0,1fr);gap:8px}
#w *{box-sizing:border-box}
#w .nav{position:sticky;top:8px;align-self:start;height:calc(100vh - 16px);display:flex;flex-direction:column;gap:5px;padding:8px;background:var(--sf);border:1px solid var(--bd);border-radius:12px}
#w .brand{font:600 20px/1.2 Inter,ui-sans-serif,system-ui,sans-serif;padding:5px 8px 14px;color:var(--tx)}
#w .nav button{width:100%;padding:11px 9px;border:1px solid transparent;border-radius:8px;background:transparent;color:var(--t2);font:600 14px Inter,ui-sans-serif,system-ui,sans-serif;text-align:left;cursor:pointer}
#w .nav button:hover{border-color:var(--bd);color:var(--tx)}
#w .nav button.on{background:var(--active);color:#08120d;border-color:var(--active)}
#w .pages{min-width:0;height:calc(100vh - 16px);min-height:0;overflow:hidden}
#w .view{min-width:0;height:100%;overflow-x:hidden;overflow-y:auto}
#w #p1{display:flex;flex-direction:column;min-height:0;overflow:hidden}
#w #p1>.section-head,#w #p1>.ctl,#w #p1>.gr,#w #p1>#tableTitle{flex:0 0 auto}
#w #p1>#tableTitle{margin:8px 0 5px}
#w #p1>.sc{flex:1 1 auto;min-height:0;max-height:none;overflow:auto}
#w h1{font:550 30px/1.15 Inter,ui-sans-serif,system-ui,sans-serif;margin:0 0 4px;letter-spacing:-.35px;color:var(--tx)!important}
#w h2{font-size:13px;margin:18px 0 7px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--t3)!important}
#w .sub{font-size:14px;color:var(--t2);margin-bottom:10px;line-height:1.35}
.ctl{display:flex;gap:7px;align-items:center;flex-wrap:wrap;background:var(--sf);border:1px solid var(--bd);border-radius:12px;padding:6px 8px}
.ctl .it{display:flex;align-items:center;gap:8px;font-size:14px;font-weight:650}
.ctl input[type=range]{width:120px;accent-color:var(--ac)}
.ctl .S input[type=range],.ctl .Q input[type=range],.ctl .B input[type=range]{accent-color:currentColor}
.ctl input[type=number]{width:58px;padding:4px 6px;border:1px solid var(--bd);border-radius:7px;font-size:14px;background:#FFFFFF!important;color:var(--tx)!important}
.ctl button{font-size:13px;border:1px solid var(--bd);background:var(--bg)!important;color:var(--t2)!important;border-radius:7px;padding:5px 11px;cursor:pointer}
.ctl button:hover{border-color:var(--ac);color:var(--tx)!important}
.ctl button:disabled{opacity:.42;cursor:not-allowed;transform:none}
.gr{display:grid;grid-template-columns:minmax(160px,.8fr) minmax(280px,1.4fr) minmax(220px,1fr);gap:6px;margin-top:8px;background:var(--sf);border:1px solid var(--bd);border-radius:12px;padding:7px 6px 4px}
.gr h3{font:600 17px/1.2 Inter,ui-sans-serif,system-ui,sans-serif;margin:0;text-align:center;color:var(--tx)!important}
.gr p{font-size:13px;color:var(--t2);margin:2px 0 0;text-align:center}
.g2{display:grid;grid-template-columns:1fr 1.4fr;gap:26px}@media(max-width:980px){.g2{grid-template-columns:1fr}}
#w table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums;background:transparent;color:var(--tx)}
#w th{text-align:right;padding:5px 7px;border-bottom:1px solid var(--ac);background:var(--bg);position:sticky;top:0;font-weight:700;color:var(--tx)}
#w td{text-align:right;padding:4px 7px;border-bottom:1px solid var(--bd);color:var(--t2)}
#w .tf th:nth-child(-n+3),#w .tf td:nth-child(-n+3),#w .kp td:first-child,#w .kp th:first-child{text-align:left}
#w .kp td:first-child{white-space:nowrap;color:var(--tx)}#w .kp td:nth-child(2),#w .kp td:nth-child(3){text-align:left}#w .kp.n td:nth-child(2){text-align:right}
#w .tf td b{color:var(--tx)}
.sc{max-height:440px;overflow:auto;border:1px solid var(--bd);border-radius:10px}
.sb{columns:3 230px;column-gap:24px;font-size:13px;line-height:1.5;color:var(--t2)}.sb div{break-inside:avoid}.sb a{color:var(--ac);text-decoration:none}.sb a:hover{text-decoration:underline}
.w{color:var(--negative)}.nt{font-size:12px;color:var(--t3);line-height:1.4;margin-top:14px;border-top:1px solid var(--bd);padding-top:8px}
.S{color:#6FA3DB}.Q{color:#F5973A}.B{color:#6CBF6A}.S,.Q,.B{font-weight:650}

.ctl select{background:#FFFFFF!important;color:var(--tx)!important;border:1px solid var(--bd);border-radius:7px;padding:4px 6px;font-size:13px;max-width:190px}
.ctl label.it{font-weight:600;color:var(--t2)}
/* Comparativa: etiquetas y texto auxiliar con contraste alto; los desplegables conservan texto oscuro sobre fondo blanco. */
#w .ctl label.it{color:#FFFFFF!important}
#w .ctl label.it select{color:#202020!important;background:#FFFFFF!important}
#w .ctl label.it input[type=checkbox]{accent-color:#A100FF}
.chip{display:inline-flex;align-items:center;gap:6px;font-size:13px;font-weight:650;padding:4px 9px;border:1px solid var(--bd);border-radius:999px;cursor:pointer;margin-right:5px}
.delta-col{font-weight:750!important;border-left:1px solid rgba(229,185,64,.35);background:rgba(229,185,64,.035)}
#trainPctValue{display:inline-flex;align-items:center;justify-content:center;min-width:38px;padding:4px 7px;border:1px solid var(--bd);border-radius:6px;background:#171320;color:#FFFFFF;font:650 13px/1 var(--font-ui),sans-serif;font-variant-numeric:tabular-nums}
.cmp-train-stepper{display:inline-flex;align-items:center;gap:3px}
.cmp-train-arrows{display:inline-flex;flex-direction:column;gap:2px}
.cmp-train-arrows button{display:flex;align-items:center;justify-content:center;width:13px;height:9px;padding:0;border:1px solid #59416A;border-radius:2px;background:#171320;color:#E8DDF2;font:700 7px/1 var(--font-ui),sans-serif;cursor:pointer}
.cmp-train-arrows button:hover{border-color:#C58AFF;color:#FFFFFF}
.cmp-train-arrows button:active{background:#382247;transform:scale(.96)}
.cmp-train-arrows button:focus-visible{outline:2px solid #C58AFF;outline-offset:1px}
.chip input{accent-color:var(--ac)}
.cmp{display:grid;grid-template-columns:minmax(500px,1.08fr) minmax(0,1fr);gap:10px;margin-top:8px;height:calc(100vh - 205px);min-height:0}
.cmp>div{min-width:0;min-height:0;background:var(--sf);border:1px solid var(--bd);border-radius:10px;padding:7px 8px;overflow:hidden}
.cmp>div:first-child{display:flex;flex-direction:column;overflow:hidden}
.cmp>div:first-child>h2{flex:0 0 auto;margin:2px 0 5px!important}
#ct{flex:0 0 auto;table-layout:fixed;width:100%;border-collapse:collapse}
#ct th:first-child,#ct td:first-child{width:28%;white-space:nowrap;text-align:left;overflow-wrap:normal}
#ct th:nth-child(2),#ct td:nth-child(2){width:18%}
#ct th:nth-child(3),#ct td:nth-child(3){width:18%}
#ct th:nth-child(4),#ct td:nth-child(4){width:18%}
#ct th:nth-child(5),#ct td:nth-child(5){width:18%}
#ct th:not(:first-child),#ct td:not(:first-child){text-align:center;white-space:nowrap}
#ct th,#ct td{padding:3px 2px!important;font-size:10.3px!important;line-height:1.2}
#ct tr.metric-first td{border-top:2px solid var(--bd)}
#w .cmp h2{margin-bottom:4px}#w #cd{font-size:11px;line-height:1.25;color:var(--t2)}
#opt{width:100%;height:0;min-height:220px;flex:1 1 auto;min-width:0}
#cch{width:100%}
#cf .rebalance-note{font-size:11.5px;line-height:1.3;color:var(--t2);margin-bottom:3px}
.method-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.mt{min-width:0;border:1px solid var(--bd);border-radius:10px;padding:8px 10px;background:var(--sf);font-size:13px;line-height:1.35;color:var(--t2)}.mt p{margin:0}
.mt h4{margin:0 0 5px;font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:var(--ac);font-weight:700}
.mt ol,.mt ul{margin:0;padding-left:17px}.mt li{margin:2px 0}.mt b{color:var(--tx)}
.mt td,.mt th{padding:3px 5px!important;font-size:12px}#w .mt th{position:static}

#brkSummary{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:7px;margin-top:8px}
#brkSummary>div{background:var(--sf);border:1px solid var(--bd);border-radius:8px;padding:8px 10px;color:var(--t2);font-size:12px;line-height:1.35}
#brkSummary b{display:block;color:var(--tx);font-size:14px;margin-bottom:3px}
.flow-note{font-size:12px;color:var(--t3);line-height:1.4;margin-top:6px}
@media(max-width:900px){#brkSummary>div{padding:5px 7px;font-size:11px}#brkSummary b{font-size:12px;margin-bottom:1px}}
@media(max-width:900px){.cmp{grid-template-columns:1fr;height:auto}.cmp>div{overflow:visible}.cmp>div:last-child{min-height:520px}}
@media(max-width:1180px){.gr{grid-template-columns:minmax(160px,.8fr) minmax(0,1.4fr)}.gr>div:nth-child(3){grid-column:1/-1}}
@media(max-width:900px){#w{grid-template-columns:120px minmax(0,1fr);gap:6px;padding:6px}.method-grid{grid-template-columns:1fr}}
@media(max-width:680px){#w{grid-template-columns:104px minmax(0,1fr);gap:6px;padding:6px}#w .nav{padding:6px;gap:4px}#w .brand{font-size:17px;padding:5px 4px 10px}#w .nav button{font-size:12px;padding:8px 6px}.gr{grid-template-columns:1fr}.gr>div:nth-child(3){grid-column:auto}.ctl{gap:7px;padding:8px}.ctl input[type=range]{width:90px}}
@media(max-width:680px){#w #p1>.ctl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px;padding:5px}#w #p1>.ctl .it{min-width:0;gap:3px;font-size:12px}#w #p1>.ctl input[type=range]{width:55px}#w #p1>.ctl input[type=number]{width:42px;padding:3px 4px}#w #p1>.ctl>button{font-size:11px;padding:4px 6px}}

/* Identidad visual: terminal financiero independiente, con jerarquía y contraste más claros */
#w{
  --bg:#09131c;--sf:#111e29;--bd:#2a3d4d;--tx:#202020;--t2:#cbd7e1;--t3:#94a8b8;
  --ac:#A100FF;--active:#b7e58c;--glow:rgba(239,189,78,.10);
  font-size:15px;grid-template-columns:168px minmax(0,1fr);gap:10px;padding:10px;
  background:radial-gradient(ellipse at 85% 0%,rgba(47,81,104,.18),transparent 38%),var(--bg)
}
#w .nav{
  top:10px;height:calc(100vh - 20px);padding:10px 8px;gap:6px;border-radius:14px;
  background:linear-gradient(180deg,#142431 0%,#101c26 100%);
  border-color:#2c4252;box-shadow:0 12px 34px rgba(0,0,0,.22),inset 0 1px rgba(255,255,255,.025)
}
#w .brand{display:block;padding:9px 8px 17px;color:#202020;font-size:22px;font-weight:750;letter-spacing:-.5px}
#w .brand-mark{display:grid;place-items:center;width:30px;height:30px;border-radius:9px;background:linear-gradient(145deg,#f2c861,#c08b2a);color:#101923;font:800 17px/1 Inter,system-ui,sans-serif;box-shadow:0 4px 14px rgba(239,189,78,.18)}
#w .brand small{display:block;margin-top:3px;color:var(--t3);font:700 9px/1.1 Inter,system-ui,sans-serif;letter-spacing:.16em}
#w .nav button{position:relative;padding:11px 10px 11px 13px;border:1px solid transparent;border-radius:9px;font-size:14px;letter-spacing:.01em;transition:background .16s,border-color .16s,color .16s,transform .16s}
#w .nav button:hover{background:rgba(255,255,255,.035);border-color:#344b5c;transform:translateX(2px)}
#w .nav button.on{color:#fff;background:linear-gradient(90deg,rgba(239,189,78,.17),rgba(239,189,78,.045));border-color:rgba(239,189,78,.36);box-shadow:inset 3px 0 var(--ac)}
#w .nav button.on::after{content:"";position:absolute;right:10px;top:50%;width:5px;height:5px;border-radius:50%;background:var(--ac);transform:translateY(-50%);box-shadow:0 0 10px rgba(239,189,78,.7)}
#w .pages{height:calc(100vh - 20px)}
#w .view{scrollbar-color:#3d5364 #0b151e;scrollbar-width:thin}
#w .view::-webkit-scrollbar{width:8px}
#w .view::-webkit-scrollbar-thumb{background:#344b5b;border:2px solid #0b151e;border-radius:8px}
#w h1{font-size:31px;line-height:1.12;font-weight:620;letter-spacing:-.6px;margin:2px 0 5px}
#w h2{font-size:15px;letter-spacing:.055em;margin:13px 0 7px;color:#b8c7d2!important}
#w .sub{font-size:14px;line-height:1.4;color:#b9c8d4;margin-bottom:9px}
.ctl{gap:9px;padding:8px 10px;border-radius:11px;background:linear-gradient(135deg,rgba(24,40,52,.98),rgba(16,29,39,.98));border-color:#2a4051;box-shadow:0 8px 22px rgba(0,0,0,.12)}
.ctl .it{font-size:14px}
.ctl input[type=number],.ctl select{font-size:14px;border-radius:8px}
.ctl button{font-size:13px;font-weight:650;border-radius:8px;padding:6px 12px;transition:all .15s}
.ctl button:hover{transform:translateY(-1px);box-shadow:0 4px 12px rgba(0,0,0,.2)}
.ctl button.preset-selected{border-color:var(--ac)!important;color:#ffe4a3!important;background:rgba(239,189,78,.16)!important;box-shadow:inset 0 0 0 1px rgba(239,189,78,.28),0 0 0 1px rgba(239,189,78,.08)!important}
.ctl button.preset-selected.save-preset{opacity:1}
.gr{display:grid;grid-template-columns:minmax(170px,.82fr) minmax(300px,1.45fr) minmax(230px,1fr);gap:9px;margin-top:10px;background:transparent;border:0;padding:0}
.gr>div{min-width:0;padding:10px 10px 6px;border:1px solid #2b4152;border-radius:13px;background:linear-gradient(150deg,rgba(22,38,50,.98),rgba(14,26,36,.98));box-shadow:0 10px 26px rgba(0,0,0,.15);transition:border-color .18s,transform .18s,box-shadow .18s}
.gr>div:hover{border-color:#476174;transform:translateY(-2px);box-shadow:0 14px 30px rgba(0,0,0,.22)}
.gr h3{font-size:16px;font-weight:700;letter-spacing:.01em}
.gr p{font-size:13px;color:#666666;margin:4px 0 0}
#w table{font-size:14px}
#w th{font-size:13px;padding:7px 8px;background:#13212c;border-bottom-color:var(--ac)}
#w td{font-size:13.5px;padding:6px 8px}
#w .tf tbody tr:hover td{background:rgba(255,255,255,.025)}
.sc{border-color:#2d4354;border-radius:11px;background:rgba(13,25,35,.55)}
.sb{font-size:14px;line-height:1.55;column-gap:26px}
.sb div{padding:3px 7px;border-bottom:1px solid rgba(47,68,84,.55);border-radius:4px;transition:background .14s}
.sb div:hover{background:rgba(255,255,255,.035)}
.sb a{font-weight:550}
.nt{font-size:12px;line-height:1.4;color:#9eafbd}
.method-grid{gap:10px}
.mt{padding:12px 14px;border-color:#2b4050;border-radius:12px;background:linear-gradient(150deg,#152430,#111d27);font-size:14px;line-height:1.48;box-shadow:0 8px 24px rgba(0,0,0,.12)}
.mt h4{font-size:13px;letter-spacing:.07em;margin-bottom:7px}
.mt li{margin:4px 0}
.mt b{color:#f0f4f7}
#p3 h1,#p4 h1,#p5 h1{margin-bottom:8px}
#p3 .method-grid{padding-bottom:10px}
.cmp{grid-template-columns:minmax(345px,.92fr) minmax(0,1.4fr);gap:10px;margin-top:8px}
.cmp>div{padding:9px 10px;border-radius:12px;border-color:#E5E5E5;background:linear-gradient(150deg,#14232e,#101c26);box-shadow:0 9px 24px rgba(0,0,0,.16)}
.cmp>div:first-child>h2{font-size:14px;letter-spacing:.07em;color:#d2dde5!important}
#ct th,#ct td{font-size:12.5px;line-height:1.25;padding:4px 3px}
#ct th:first-child,#ct td:first-child{width:32%;white-space:nowrap;overflow-wrap:normal}
#ct th:not(:first-child){text-align:center}
#w .cmp th,#w .cmp td{font-size:12.5px;line-height:1.28;padding:3px 3px}


#optNote{font-size:11.5px;line-height:1.3;color:#666666}
#p2{display:flex;flex-direction:column;overflow:hidden}
#p2>h1,#p2>.sub,#p2>.ctl{flex:0 0 auto}
#p2>.sub{margin-bottom:6px}
#p2>.ctl{padding:6px 8px;gap:7px}
#p2 .cmp{flex:1 1 auto;height:auto;min-height:0}

.cmp>div:last-child{display:flex;flex-direction:column;min-height:0}
.range-controls{display:flex;flex:0 0 auto;justify-content:flex-end;align-items:center;gap:4px;overflow-x:auto;white-space:nowrap;padding:0 0 7px;scrollbar-width:none}
.range-controls::-webkit-scrollbar{display:none}
.range-controls button{flex:0 0 auto;border:1px solid #BDBDBD;border-radius:6px;background:#FFFFFF;color:#adbdca;font:650 11.5px/1.2 Inter,ui-sans-serif,system-ui,sans-serif;padding:5px 7px;cursor:pointer;transition:all .14s}
.range-controls button:hover{border-color:#6c8192;color:#f1f5f8;transform:translateY(-1px)}
.range-controls button.active{border-color:var(--ac);color:#ffe4a3;background:rgba(239,189,78,.12);box-shadow:0 0 0 1px rgba(239,189,78,.08)}
.chart-wrap{position:relative;display:flex;flex:1 1 auto;min-height:0;width:100%;overflow:hidden}
#cch{width:100%;height:100%;min-height:0;flex:1 1 auto}
.opt-weights-overlay{position:absolute;top:10px;left:10px;z-index:8;width:min(270px,48%);max-height:calc(100% - 20px);overflow:auto;padding:8px 10px;border:1px solid rgba(181,191,204,.24);border-radius:9px;background:rgba(13,25,35,.91);box-shadow:0 8px 22px rgba(0,0,0,.2);backdrop-filter:blur(7px);color:#E8E0EF;font:11px/1.35 Inter,ui-sans-serif,system-ui,sans-serif}
.opt-weights-overlay[hidden]{display:none}
.opt-w-title{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin-bottom:5px;color:#F2E9FF;font-size:11px}
.opt-w-title span,.opt-w-foot{color:#AEB8C5;font-size:10px}
.opt-w-grid{display:grid;grid-template-columns:1fr 1fr;column-gap:14px;row-gap:2px}
.opt-w-item{display:flex;justify-content:space-between;gap:8px;white-space:nowrap}
.opt-w-item b{font-variant-numeric:tabular-nums;color:#F0D9FF}
.opt-w-metrics{margin-top:6px;padding-top:5px;border-top:1px solid rgba(181,191,204,.18);font-variant-numeric:tabular-nums}
.opt-w-foot{margin-top:4px;line-height:1.35}
@media(max-width:900px){.opt-weights-overlay{width:min(310px,72%);max-height:48%;font-size:10px}}
#opt{width:100%;height:0;min-height:120px;flex:1 1 auto;min-width:0}
#opt{width:100%;height:0;min-height:120px;flex:1 1 auto;min-width:0}
#optNote{flex:0 0 auto;min-height:26px;max-height:none;overflow:visible;white-space:normal}
#brkFinSub{font-size:14px;color:#c4d2dd}
#brkFinNote{font-size:13px;line-height:1.45;color:#666666;margin:5px 0 9px}

#brkFinNote.brk-stale{color:#f2bf5e;font-weight:600}
#p5>.sub{margin-bottom:8px}






#brkFinNote{margin:0 0 9px;padding:9px 12px;border:1px solid #293f50;border-left:3px solid #647f92;border-radius:9px;background:rgba(17,30,41,.82);font-size:12px;line-height:1.45;color:#666666}
#brkFinNote a{color:#efc65b;font-weight:700;text-decoration:none}
#brkFinNote a:hover{text-decoration:underline}
#p5{padding-bottom:14px}
#p5 .flow-note a{color:var(--ac);font-weight:650}
@keyframes finanzas-enter{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
#w .view[style*="display:"]{animation:finanzas-enter .22s ease-out}
@media(max-width:1180px){
  #w{grid-template-columns:150px minmax(0,1fr);gap:8px}
  .gr{grid-template-columns:minmax(150px,.8fr) minmax(260px,1.4fr)}
  .gr>div:nth-child(3){grid-column:1/-1}
  .range-controls{justify-content:flex-start}
  .range-controls button{padding:5px 6px}
}
@media(max-width:900px){
  #w{grid-template-columns:132px minmax(0,1fr);gap:7px}
  #w h1{font-size:27px}
  .cmp{grid-template-columns:1fr;height:auto}
  #p2{overflow-y:auto}
  #p2 .cmp{flex:0 0 auto;height:auto}
  #p2 .cmp>div:first-child{overflow:visible}
  #p2 .cmp>div:last-child{min-height:470px}
  #p2 #cch{height:420px;min-height:420px;flex:0 0 auto}
  #opt{height:260px;min-height:260px;flex:0 0 auto}
  #p2>.nt{max-height:none}
  
}
@media(max-width:680px){
  #w{grid-template-columns:105px minmax(0,1fr);gap:6px;padding:6px}
  #w .nav{height:calc(100vh - 12px);top:6px;padding:6px 4px;gap:4px}
  #w .brand{font-size:14px;gap:5px;padding:5px 2px 12px}
  #w .brand-mark{width:25px;height:25px;font-size:14px}
  #w .brand small{font-size:10px;letter-spacing:.1em}
  #w .nav button{font-size:11px;padding:9px 6px}
  #w .nav button.on::after{right:5px}
  #w .pages{height:calc(100vh - 12px)}
  #w h1{font-size:24px}
  #w .sub{font-size:12.5px}
  .gr{grid-template-columns:1fr}
  .gr>div:nth-child(3){grid-column:auto}
  .ctl{gap:6px;padding:7px}
  .ctl input[type=range]{width:75px}
  #ct th,#ct td{font-size:11.5px}
  .range-controls{justify-content:flex-start}
  .range-controls button{font-size:10.5px;padding:5px 6px}
  #brkSummary{grid-template-columns:repeat(2,minmax(0,1fr))}
  
  
}


.nav-group{display:flex;flex-direction:column;gap:3px;margin-top:5px}
.nav-heading{padding:8px 10px 3px;color:#8ea5b6;font-size:10px;font-weight:800;letter-spacing:.14em;text-transform:uppercase}
.nav-heading-link{display:block;color:inherit;text-decoration:none;line-height:1.45}.nav-heading-link:hover{color:#FFFFFF;text-decoration:underline;text-underline-offset:3px}
.nav-group button{padding-left:19px!important}
.save-preset{opacity:.72;font-size:10px!important;padding:5px 8px!important}
.nav-bottom{margin-top:auto;padding-top:10px;border-top:1px solid rgba(142,165,182,.18)}



.chart-tools{display:flex;justify-content:space-between;align-items:center;gap:5px;flex-wrap:nowrap;padding:0 0 7px;min-width:0}
.date-controls{display:flex;align-items:center;gap:14px;white-space:nowrap;flex:0 0 auto}
.date-controls label{display:flex;align-items:center;gap:6px;color:#666666;font-size:10px;font-weight:650}
.date-field{position:relative;display:inline-flex;align-items:center;gap:5px}
.date-controls .date-text{box-sizing:border-box;width:91px;min-width:91px;padding:5px 7px;border:1px solid #BDBDBD;border-radius:6px;background:#FFFFFF;color:#eaf0f4;font:600 10.5px Inter,system-ui,sans-serif;letter-spacing:.02em}
.date-controls .date-text::placeholder{color:#748b9b;opacity:1}
.calendar-button{display:inline-flex;align-items:center;justify-content:center;flex:0 0 27px;width:27px;height:27px;padding:0;border:1px solid #BDBDBD;border-radius:6px;background:#F5F5F5;color:#c8d5de;cursor:pointer}
.calendar-button:hover{border-color:#A100FF;color:#A100FF}
.calendar-button:focus-visible{outline:2px solid #A100FF;outline-offset:2px}
.date-native{position:absolute!important;right:0;top:0;left:auto;width:27px!important;min-width:27px!important;height:27px!important;padding:0!important;border:0!important;opacity:0;pointer-events:none;color-scheme:dark}
#fee{width:64px;max-width:64px!important;padding:3px 4px}#drift{width:42px;max-width:42px!important;padding:3px 4px}#rebalance{max-width:132px!important}
#optControls{display:flex;align-items:center;justify-content:flex-end;flex-wrap:wrap;gap:5px;padding:4px 6px;margin:0 0 4px;box-shadow:none}
#optControls .it{font-size:10.5px!important;gap:3px}
#optControls select{max-width:132px!important;font-size:10.5px;padding:3px 4px}
#optControls input{font-size:10.5px}
#optControls label{white-space:nowrap}
.range-controls{display:flex;flex:1 1 auto;min-width:0;justify-content:flex-end;align-items:center;gap:2px;overflow:hidden;white-space:nowrap;padding:0;scrollbar-width:none}
.range-controls button{flex:0 0 auto;border:1px solid #BDBDBD;border-radius:6px;background:#FFFFFF;color:#adbdca;font:650 10.5px/1.2 Inter,ui-sans-serif,system-ui,sans-serif;padding:4px 5px;cursor:pointer;transition:all .14s}
#optNote{flex:0 0 auto;min-height:30px;max-height:none;overflow:visible;white-space:normal;font-size:10.8px;line-height:1.28;margin:4px 0 0;color:#666666}
.opt-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:5px}
.opt-head>h2{margin:2px 0 4px!important}
@media(max-width:1180px){.chart-tools{gap:5px}.date-controls{gap:11px}.date-controls .date-text{width:78px;min-width:78px}.range-controls button{padding:4px 4px;font-size:10px}}
@media(max-width:900px){.chart-tools{overflow-x:auto;justify-content:flex-start}.range-controls{flex:0 0 auto;overflow:visible}.date-controls{flex:0 0 auto}}

@media(max-width:900px){
  
  
  
}
@media(max-width:680px){
  
  
  
  
}
.brk-fallback{height:100%;overflow:auto;border:1px solid #E5E5E5;border-radius:12px;background:rgba(13,25,35,.55);padding:12px}
.brk-fallback table{width:100%;border-collapse:collapse}
.brk-fallback th,.brk-fallback td{padding:7px 9px;border-bottom:1px solid #2a3d4d;text-align:right}
.brk-fallback th:first-child,.brk-fallback td:first-child{text-align:left}
.brk-fallback td strong{color:#202020}
#p3 .method-grid .mt{border-left:2px solid rgba(239,189,78,.38);position:relative}
#p3 .method-grid .mt:hover{border-left-color:var(--ac);box-shadow:0 10px 26px rgba(0,0,0,.18)}
.gr>div:hover{transform:none!important}
.gr>div{transition:border-color .18s,box-shadow .18s}
.gr .color-load{animation:cartera-color-load .72s ease-out both}
@keyframes cartera-color-load{0%{filter:saturate(.08);opacity:.58}65%{filter:saturate(.72);opacity:.9}100%{filter:saturate(1);opacity:1}}
@media(max-width:680px){#w .brand{font-size:18px;padding:6px 3px 12px}.nav-heading{font-size:10px;letter-spacing:.06em;padding:7px 4px 2px}.date-controls{width:100%;justify-content:flex-start;gap:14px}.date-controls .date-text{width:78px;min-width:78px}}

#brkFinSub{font-size:14px;color:#c4d2dd}
#p5>.brk-fin-meta{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin:0 0 8px}
#brkFinNote{display:inline;margin:0;padding:0;border:0;background:none;box-shadow:none;font-size:12px;line-height:1.4;color:#666666}
#brkFinNote.brk-stale{color:#f2bf5e;font-weight:600}
#brkFinNote a{color:#efc65b;font-weight:700;text-decoration:none}
#brkFinNote a:hover{text-decoration:underline}
#brkFlow{width:100%;height:calc(100vh - 220px);min-height:420px;border:1px solid #E5E5E5;border-radius:13px;background:linear-gradient(145deg,#13232e,#FFFFFF);box-shadow:0 10px 28px rgba(0,0,0,.16);overflow:hidden}
#p5{padding-bottom:14px}
/* Identidad editorial inspirada en consultoría global: negro, blanco y violeta. */
:root{--acn-black:#000000;--acn-white:#FFFFFF;--acn-violet:#A100FF;--acn-purple:#7500C0;--acn-indigo:#460073;--accent:#A100FF;--ink:#202020;--muted:#666666;--line:#E5E5E5;--paper:#FFFFFF;--surface:#F5F5F5;--font-display:"Source Serif 4",Georgia,serif;--font-ui:"Inter","Helvetica Neue",Arial,sans-serif}
html{scroll-behavior:smooth}
#w{--bg:#FFFFFF;--sf:#FFFFFF;--bd:#E5E5E5;--tx:#202020;--t2:#444444;--t3:#666666;--ac:#A100FF;--active:#A100FF;--glow:rgba(161,0,255,.08);display:flex;flex-direction:column;gap:0;width:100%;height:100vh;min-height:0;overflow:hidden;padding:0;background:#FFFFFF;color:#202020;color-scheme:light;font:14px/1.5 var(--font-ui),sans-serif}
#w *{box-sizing:border-box}
#w .skip-link{position:absolute;z-index:1000;left:12px;top:-60px;padding:10px 14px;background:#A100FF;color:#FFFFFF;font-weight:700;text-decoration:none}
#w .skip-link:focus{top:12px}
#w .nav{position:relative;top:auto;align-self:stretch;display:flex;flex:0 0 auto;flex-direction:row;align-items:center;gap:22px;width:100%;height:auto;min-height:72px;padding:10px clamp(18px,3vw,48px);border:0;border-bottom:1px solid #333;border-radius:0;background:#000000;color:#FFFFFF;box-shadow:none}
#w .brand{display:block;flex:0 0 auto;padding:0 20px 0 0;color:#FFFFFF;font:500 25px/1.1 var(--font-display),Georgia,serif;letter-spacing:-.02em}
#w .brand-mark{display:none}
#w .brand small{display:block;margin-top:4px;color:#C7C7C7;font:600 9px/1 var(--font-ui),sans-serif;letter-spacing:.15em}
#w .nav-group{display:flex;flex-direction:row;align-items:center;gap:5px;margin:0}
#w .nav-heading{padding:0 8px 0 0;color:#AFAFAF;font:600 9px/1.2 var(--font-ui),sans-serif;letter-spacing:.12em;text-transform:uppercase;white-space:nowrap}
#w .nav button,#w .nav-group button,#w .nav-bottom button{position:relative;width:auto;min-width:0;padding:15px 11px 14px;border:0;border-radius:0;background:transparent;color:#FFFFFF;font:600 12px/1.2 var(--font-ui),sans-serif;text-align:left;white-space:nowrap;cursor:pointer;transition:color .18s ease,background .18s ease}
#w .nav button:hover{transform:none;border-color:transparent;background:rgba(255,255,255,.08);color:#FFFFFF}
#w .nav button.on{border:0;border-radius:0;background:transparent;color:#FFFFFF;box-shadow:none}
#w .nav button.on::after{content:"";position:absolute;left:10px;right:10px;bottom:0;top:auto;width:auto;height:3px;border-radius:0;background:#A100FF;transform:none;box-shadow:none}
#w .nav-bottom{margin:0 0 0 auto;padding:0;border:0}
#w .nav-bottom button{padding-right:0}
#w .pages{flex:1 1 auto;min-width:0;width:100%;max-width:1680px;height:auto;min-height:0;margin:0 auto;padding:24px clamp(18px,3vw,48px);overflow:hidden}
#w .view{width:100%;height:100%;min-width:0;overflow-x:hidden;overflow-y:auto;scrollbar-color:#A100FF #F5F5F5;scrollbar-width:thin}
#w .view::-webkit-scrollbar{width:8px}
#w .view::-webkit-scrollbar-thumb{background:#BFA0D0;border:2px solid #FFFFFF;border-radius:0}
#w h1{margin:0 0 7px;color:#000000!important;font:400 clamp(32px,4vw,52px)/1.08 var(--font-display),Georgia,serif;letter-spacing:-.025em}
#w h2{margin:20px 0 9px;color:#202020!important;font:600 13px/1.3 var(--font-ui),sans-serif;letter-spacing:.06em;text-transform:uppercase}
#w .sub{margin-bottom:14px;color:#666666;font-size:14px;line-height:1.5}
#w .ctl{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:10px 0;border:0;border-top:1px solid #E5E5E5;border-bottom:1px solid #E5E5E5;border-radius:0;background:#FFFFFF;box-shadow:none}
#w .ctl .it{gap:7px;color:#202020;font-size:13px;font-weight:600}
#w .ctl input[type=range]{accent-color:#A100FF}
#w .ctl input[type=number],#w .ctl select{padding:6px 8px;border:1px solid #BDBDBD;border-radius:0;background:#FFFFFF!important;color:#202020!important;font:13px var(--font-ui),sans-serif}
#w .ctl button,#w button:not(.calendar-button){border:1px solid #202020;border-radius:0;background:#FFFFFF!important;color:#202020!important;font:600 12px/1.2 var(--font-ui),sans-serif;transition:background .18s ease,color .18s ease,border-color .18s ease}
#w .ctl button{padding:8px 12px}
#w .ctl button:hover,#w button:not(.calendar-button):hover{border-color:#A100FF;background:#A100FF!important;color:#FFFFFF!important;transform:none;box-shadow:none}
#w .ctl button.preset-selected{border-color:#A100FF!important;background:#A100FF!important;color:#FFFFFF!important;box-shadow:none!important;opacity:1}
#w .nav button:not(.on){background:transparent!important;border-color:transparent!important;color:#C9C1D3!important;box-shadow:none!important}
#w .nav button:hover:not(.on){transform:translateX(3px)!important;border-color:rgba(161,0,255,.52)!important;background:rgba(161,0,255,.14)!important;color:#FFFFFF!important;box-shadow:0 5px 16px rgba(161,0,255,.12)!important}
#w .nav button.on{border-color:#E7D3F7!important;background:linear-gradient(110deg,#FFFFFF,#F5EBFF)!important;color:#542078!important;box-shadow:0 5px 20px rgba(161,0,255,.19),inset 3px 0 #A100FF!important}
#w .gr{display:grid;grid-template-columns:minmax(170px,.82fr) minmax(290px,1.45fr) minmax(230px,1fr);gap:14px;margin-top:15px;padding:0;border:0;border-radius:0;background:transparent}
#w .gr>div{min-width:0;padding:14px 12px 9px;border:1px solid #E5E5E5;border-radius:0;background:#FFFFFF;box-shadow:none;transition:border-color .18s ease,background .18s ease}
#w .gr>div:hover{border-color:#A100FF;background:#FFFFFF;transform:none;box-shadow:none}
#w .gr h3{color:#202020!important;font:600 15px/1.3 var(--font-ui),sans-serif}
#w .gr p{color:#666666;font-size:12px}
#w table{width:100%;border-collapse:collapse;background:#FFFFFF;color:#202020;font:13px/1.4 var(--font-ui),sans-serif;font-variant-numeric:tabular-nums}
#w th{position:sticky;top:0;padding:8px 9px;border:0;border-bottom:2px solid #A100FF;background:#000000;color:#FFFFFF;font-size:11px;font-weight:600}
#w td{padding:7px 9px;border:0;border-bottom:1px solid #E5E5E5;color:#333333}
#w .tf tbody tr:hover td{background:#F5F5F5}
#w .tf td b,#w .kp td b{color:#000000}
#w .sc{max-height:440px;overflow:auto;border:0;border-top:1px solid #E5E5E5;border-radius:0;background:#FFFFFF}
#w .sb{columns:2;column-gap:42px;column-fill:balance;margin:12px 0;padding:0 0 0 30px;color:#202020;font:13px/1.5 var(--font-ui),sans-serif}
#w .sb li{break-inside:avoid;padding:5px 7px;border-bottom:1px solid #E5E5E5}
#w .sb li::marker{color:#A100FF;font-weight:700}
#w .sb a{color:#202020;text-decoration:none;font-weight:500}
#w .sb a:hover{color:#7500C0;text-decoration:underline;text-underline-offset:3px}
#w .w{color:var(--negative)}
#w .nt{margin-top:14px;padding-top:9px;border-top:1px solid #E5E5E5;color:#666666;font-size:12px;line-height:1.45}
#w .S{color:#3974B9}.Q{color:#BB6500}.B{color:#31804A}
#w .ctl select{max-width:190px;background:#FFFFFF!important;color:#202020!important;border:1px solid #BDBDBD;border-radius:0}
#w .ctl label.it{color:#333333}
#w .chip{border:1px solid #BDBDBD;border-radius:0;background:#FFFFFF;color:#202020}
#w .chip input{accent-color:#A100FF}
#w .delta-col{border-left:1px solid #A100FF;background:rgba(161,0,255,.045);font-weight:700!important}
#w .cmp{grid-template-columns:minmax(345px,.92fr) minmax(0,1.4fr);gap:14px;margin-top:14px}
#w .cmp>div{min-width:0;padding:13px;border:1px solid #E5E5E5;border-radius:0;background:#FFFFFF;box-shadow:none}
#w .cmp>div:first-child>h2{color:#202020!important}
#w #ct th,#w #ct td{font-size:11.5px;line-height:1.3;padding:5px 4px}
#w #ct tr.metric-first td{border-top:2px solid #A100FF}
#w #cd{color:#666666}
#w #cf .rebalance-note,#w #optNote{color:#666666}
#w .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
#w .mt{min-width:0;padding:15px 16px;border:1px solid #E5E5E5;border-left:2px solid #E5E5E5;border-radius:0;background:#FFFFFF;color:#444444;box-shadow:none;font:13px/1.55 var(--font-ui),sans-serif}
#w .mt:hover,#w #p3 .method-grid .mt:hover{border-color:#A100FF;border-left-color:#A100FF;background:#FFFFFF;box-shadow:none}
#w .mt h4{margin:0 0 9px;color:#7500C0;font:700 11px/1.3 var(--font-ui),sans-serif;letter-spacing:.1em}
#w .mt p{margin:0}
#w .mt li{margin:4px 0}
#w .mt b{color:#202020}
#w .method-intro{list-style:none;margin-left:-17px;margin-bottom:8px;font-weight:700;color:#202020}
#w .method-reference a{color:#7500C0;text-decoration:underline;text-underline-offset:3px}
#w #brkSummary>div{padding:12px 14px;border:1px solid #E5E5E5;border-radius:0;background:#FFFFFF;color:#444444;font-size:12px;box-shadow:none}
#w #brkSummary b{color:#202020;font-size:15px}
#w .flow-note,#w #brkFinSub{color:#666666}
#w #brkFinNote{padding:0;border:0;border-radius:0;background:transparent;color:#666666}
#w #brkFinNote a,#w #p5 .flow-note a{color:#7500C0}
#w #brkFlow{border:1px solid #E5E5E5;border-radius:0;background:#FFFFFF;box-shadow:none}
#w .brk-fallback{border:1px solid #E5E5E5;border-radius:0;background:#FFFFFF;color:#202020}
#w .brk-fallback th{background:#000000;color:#FFFFFF}
#w .date-controls label{color:#444444}
#w .date-controls .date-text{border:1px solid #BDBDBD;border-radius:0;background:#FFFFFF;color:#202020;font:600 11px var(--font-ui),sans-serif}
#w .calendar-button{border:1px solid #BDBDBD;border-radius:0;background:#FFFFFF;color:#202020}
#w .calendar-button:hover,#w .calendar-button:focus-visible{border-color:#A100FF;color:#7500C0;outline-color:#A100FF}
#w .range-controls button{border:1px solid #BDBDBD;border-radius:0;background:#FFFFFF;color:#202020;font:600 11px/1.2 var(--font-ui),sans-serif}
#w .range-controls button:hover,#w .range-controls button.active{border-color:#A100FF;background:#A100FF;color:#FFFFFF}
#w .site-footer{flex:0 0 auto;padding:8px clamp(18px,3vw,48px);border-top:1px solid #333;background:#000000;color:#BDBDBD;font:11px/1.4 var(--font-ui),sans-serif}
#w ::selection{background:#A100FF;color:#FFFFFF}
#w :focus-visible{outline:2px solid #A100FF;outline-offset:3px}
@media(max-width:1180px){#w .nav{gap:10px;padding-inline:18px}#w .nav-heading{display:none}#w .gr{grid-template-columns:minmax(150px,.8fr) minmax(260px,1.4fr)}#w .gr>div:nth-child(3){grid-column:1/-1}}
@media(max-width:900px){#w .nav{min-height:62px;gap:8px;padding:8px 12px}#w .brand{font-size:22px;padding-right:6px}#w .nav button{font-size:11px;padding:13px 7px}#w .nav-group{gap:0}#w .pages{padding:18px 16px}#w h1{font-size:36px}#w .method-grid{grid-template-columns:1fr}#w .cmp{grid-template-columns:1fr}}
@media(max-width:680px){#w .nav{flex-wrap:wrap;gap:3px;padding:8px 10px}#w .brand{flex:0 0 100%;padding:2px 4px 5px;font-size:21px}#w .nav-group{display:contents}#w .nav-heading{display:none}#w .nav button,#w .nav-bottom button{flex:1 1 18%;min-width:0;padding:10px 3px;font-size:10.5px;text-align:center}#w .nav-bottom{display:contents}#w .nav button.on::after{left:4px;right:4px;height:2px}#w .pages{padding:14px 12px}#w h1{font-size:29px}#w .sub{font-size:12.5px}#w .gr{grid-template-columns:1fr}#w .gr>div:nth-child(3){grid-column:auto}#w .ctl{gap:6px;padding:7px 0}#w .ctl input[type=range]{width:70px}#w #ct th,#w #ct td{font-size:10.5px;padding:4px 2px}#w .range-controls{justify-content:flex-start;overflow-x:auto}#w .chart-tools{flex-wrap:wrap;overflow:visible}#w .date-controls{width:100%;justify-content:flex-start;gap:10px}#w .sb{columns:2;column-gap:20px;font-size:11px}#w .site-footer{padding:8px 12px}}
@media(prefers-reduced-motion:reduce){#w *,#w *::before,#w *::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}

/* Tema nocturno y navegación lateral. */
:root{--acn-black:#08070D;--acn-white:#FFFFFF;--acn-violet:#A100FF;--acn-purple:#7500C0;--accent:#A100FF;--ink:#F5F1FA;--muted:#A69DB4;--line:#30283E;--paper:#09080F;--surface:#15111E;--font-display:"Inter",Arial,sans-serif;--font-ui:"Inter","Helvetica Neue",Arial,sans-serif}
html,body{height:100%;margin:0;overflow:hidden;background:#09080F;color:#F5F1FA;color-scheme:dark}
#w{--bg:#09080F;--sf:#12101B;--bd:#30283E;--tx:#F5F1FA;--t2:#CEC6D9;--t3:#9A91A7;--ac:#A100FF;--active:#FFFFFF;display:grid!important;grid-template-columns:188px minmax(0,1fr);grid-template-rows:minmax(0,1fr);gap:12px;width:100%;height:100vh;height:100dvh;min-height:0;overflow:hidden;padding:12px;background:radial-gradient(ellipse at 82% 0%,rgba(92,25,131,.16),transparent 38%),var(--bg);color:var(--tx);color-scheme:dark;font:14px/1.45 var(--font-ui),sans-serif}
#w *{box-sizing:border-box}
#w .nav{grid-column:1;grid-row:1;position:relative;top:auto;align-self:stretch;display:flex;flex-direction:column;align-items:stretch;width:100%;height:100%;min-height:0;gap:7px;padding:16px 10px 18px;border:1px solid #30263D;border-radius:16px;background:linear-gradient(165deg,#171121,#100D17 68%,#0D0A13);box-shadow:0 14px 42px rgba(0,0,0,.28)}
#w .brand{display:block;flex:0 0 auto;padding:4px 10px 22px;color:#FFFFFF;font:750 23px/1.1 var(--font-ui),sans-serif;letter-spacing:-.7px}
#w .brand-mark{display:none}
#w .nav-group{display:flex;flex-direction:column;align-items:stretch;gap:4px;margin:8px 0 0}
#w .nav-heading{padding:7px 10px 5px;color:#92869F;font:750 9px/1.2 var(--font-ui),sans-serif;letter-spacing:.16em;text-transform:uppercase}
#w .nav button,#w .nav-group button,#w .nav-bottom button{position:relative;display:flex;align-items:center;width:100%;min-width:0;padding:11px;border:1px solid transparent;border-radius:9px;background:transparent;color:#C9C1D3;font:650 13px/1.25 var(--font-ui),sans-serif;text-align:left;white-space:normal;cursor:pointer;transition:background .18s,color .18s,border-color .18s,transform .18s,box-shadow .18s}
#w .nav-group button{padding-left:14px}
#w .nav button:hover{transform:translateX(3px);border-color:rgba(161,0,255,.42);background:rgba(161,0,255,.13);color:#FFFFFF}
#w .nav button.on{border-color:#D8DDE2;background:linear-gradient(110deg,#FFFFFF,#F5F6F7);color:#303943;box-shadow:0 3px 12px rgba(0,0,0,.07),inset 3px 0 #AEB6BF}
#w .nav button.on::after{content:none}
#w .nav-icon{display:block;flex:0 0 17px;width:17px;height:17px;margin-right:10px;fill:none;stroke:#89939E;stroke-width:1.55;stroke-linecap:round;stroke-linejoin:round;opacity:.78}
#w .nav button.on .nav-icon{stroke:#68737E;opacity:.95}
#w .nav button span{min-width:0}
#w .nav-bottom{margin-top:auto;padding-top:10px;border-top:1px solid rgba(166,157,180,.18)}
#w .pages{grid-column:2;grid-row:1;min-width:0;width:100%;max-width:none;height:100%;min-height:0;margin:0;padding:9px 10px 5px;overflow:hidden}
#w .view{width:100%;height:100%;min-width:0;min-height:0;overflow:hidden;scrollbar-width:none}
#w .view::-webkit-scrollbar{display:none}
#w h1{margin:0 0 5px;color:#FFFFFF!important;font:700 clamp(25px,2.2vw,34px)/1.12 var(--font-ui),sans-serif;letter-spacing:-.7px}
#w h2{margin:13px 0 7px;color:#D9D0E5!important;font:750 12px/1.3 var(--font-ui),sans-serif;letter-spacing:.09em;text-transform:uppercase}
#w .sub{margin:0 0 8px;color:#AAA1B7;font-size:12.5px;line-height:1.35}
#w a{color:#D5A9FF}#w a:hover{color:#FFFFFF}
#w .ctl{display:flex;gap:7px;align-items:center;flex-wrap:wrap;padding:7px 9px;border:1px solid #30283E;border-radius:11px;background:linear-gradient(130deg,#171321,#110E18);box-shadow:0 8px 24px rgba(0,0,0,.16)}
#w .ctl .it{gap:7px;color:#E8E1EF;font-size:12.5px;font-weight:700}
#w .ctl input[type=range],#w .chip input{accent-color:#A100FF}
#w .ctl input[type=number],#w .ctl select{padding:5px 7px;border:1px solid #463650;border-radius:7px;background:#0E0B14!important;color:#F5F1FA!important;font:650 12px var(--font-ui),sans-serif}
#w .ctl button,#w button:not(.calendar-button){padding:6px 10px;border:1px solid #493653;border-radius:8px;background:#1A1422!important;color:#EDE6F4!important;font:650 11.5px/1.2 var(--font-ui),sans-serif;transition:all .18s}
#w .ctl button:hover,#w button:not(.calendar-button):hover{transform:translateY(-1px);border-color:#FFFFFF;background:#FFFFFF!important;color:#542078!important;box-shadow:0 5px 16px rgba(161,0,255,.18)}
#w .ctl button.preset-selected{border-color:#E9D8F7!important;background:#FFFFFF!important;color:#542078!important;box-shadow:0 0 0 1px rgba(161,0,255,.18),0 5px 16px rgba(161,0,255,.17)!important;opacity:1}
#w .gr{display:grid;grid-template-columns:minmax(150px,.82fr) minmax(270px,1.45fr) minmax(205px,1fr);gap:9px;margin-top:9px;padding:0;border:0;background:transparent}
#w .gr>div{min-width:0;min-height:0;padding:9px;border:1px solid #30283E;border-radius:12px;background:linear-gradient(150deg,#171321,#100D17);box-shadow:0 8px 22px rgba(0,0,0,.16);transition:border-color .18s,transform .18s}
#w .gr>div:hover{transform:translateY(-1px);border-color:#76518B;background:linear-gradient(150deg,#1D1729,#130F1C)}
#w .gr h3{color:#F5F1FA!important;font:700 14px/1.25 var(--font-ui),sans-serif}
#w .gr p{color:#A69DB4;font-size:11.5px;margin:3px 0 0}
#w table{width:100%;border-collapse:collapse;background:transparent;color:#F1ECF6;font:12px/1.3 var(--font-ui),sans-serif;font-variant-numeric:tabular-nums}
#w th{position:sticky;top:0;padding:6px 7px;border:0;border-bottom:1px solid #A100FF;background:#20172A;color:#F8F3FC;font-size:10.5px;font-weight:750}
#w td{padding:4px 7px;border:0;border-bottom:1px solid rgba(153,133,171,.18);color:#D4CCDE}
#w .tf tbody tr:hover td{background:rgba(255,255,255,.045)}
#w .tf td b,#w .kp td b{color:#FFFFFF}
#w .sc{flex:1 1 auto;min-height:0;max-height:none;overflow:auto;border:1px solid #30283E;border-radius:10px;background:#100D17}
#w .sb{columns:4;column-gap:22px;column-fill:balance;height:calc(100% - 66px);overflow:hidden;margin:8px 0 0;padding:0 0 0 23px;color:#E7E0ED;font:12px/1.32 var(--font-ui),sans-serif}
#w .sb li{break-inside:avoid;padding:3px 5px;border-bottom:1px solid rgba(153,133,171,.17)}
#w .sb li::marker{color:#C58AFF;font-weight:800}
#w .sb a{color:#E9D8F7;text-decoration:none;font-weight:550}
#w .sb a:hover{color:#FFFFFF;text-decoration:underline;text-decoration-color:#A100FF;text-underline-offset:3px}
#w .w{color:var(--negative)}
#w .nt{margin-top:5px;padding-top:5px;border-top:1px solid #30283E;color:#A69DB4;font-size:10.5px;line-height:1.3}
#w .S{color:var(--spy)!important}#w .Q{color:var(--qqq)!important}#w .B{color:var(--brk)!important}
#w .chip{border:1px solid #493653;border-radius:8px;background:#171321;color:#EDE6F4}
#w .delta-col{border-left:1px solid #B56AF0!important;background:rgba(161,0,255,.18)!important;color:#FFFFFF!important;font-weight:750!important}
#w .delta-col b{color:#FFFFFF}
#w #ct th.delta-col{background:#5A267B!important;border-bottom:1px solid #D7A5FF;color:#FFFFFF!important}
#w .cmp{display:grid;grid-template-columns:minmax(340px,.92fr) minmax(0,1.35fr);gap:9px;margin-top:8px;min-height:0}
#w .cmp>div{min-width:0;min-height:0;padding:8px 9px;border:1px solid #30283E;border-radius:11px;background:linear-gradient(150deg,#171321,#100D17);box-shadow:0 7px 20px rgba(0,0,0,.16);overflow:hidden}
#w .cmp>div:first-child{display:flex;flex-direction:column}
#w .cmp>div:first-child>h2{margin:1px 0 5px;color:#D9D0E5!important}
#w #ct{flex:0 0 auto;table-layout:fixed;width:100%;background:transparent}
#w #ct th,#w #ct td{font-size:10.5px;line-height:1.2;padding:3px}
#w #ct th:first-child,#w #ct td:first-child{width:32%;white-space:nowrap;text-align:left}
#w #ct th:not(:first-child),#w #ct td:not(:first-child){text-align:center}
#w #ct th{background:#20172A}
#w #ct tr.metric-first td{border-top:1px solid #594365}
#w #ct tr.metric-highlight td{font-weight:700}
#w #cd{color:#C9C0D3}
#w #cf .rebalance-note,#w #optNote{color:#A69DB4}
#w #p2{display:flex;flex-direction:column;overflow:hidden}
#w #p2>h1,#w #p2>.sub,#w #p2>.ctl{flex:0 0 auto}
#w #p2>.sub{margin-bottom:5px}
#w #p2>.ctl{padding:5px 7px;gap:6px}
#w #p2 .cmp{flex:1 1 auto;height:auto;min-height:0}
#w #p2 .chart-wrap{height:0;flex:1 1 0;min-height:0}
#w #p2 .cmp>div:last-child{height:100%;min-height:0}
#w #p2 #cch{height:100%;min-height:0;flex:1 1 0}

#w .cmp>div:last-child{display:flex;flex-direction:column;min-height:0}
#w .chart-tools{display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:nowrap;padding:0 0 5px;min-width:0}
#w .date-controls{display:flex;align-items:center;gap:9px;white-space:nowrap;flex:0 0 auto}
#w .date-controls label{display:flex;align-items:center;gap:5px;color:#BEB5CA;font-size:10px;font-weight:650}
#w .date-controls .date-text{width:85px;min-width:85px;padding:4px 6px;border:1px solid #493653;border-radius:7px;background:#0E0B14;color:#F1ECF6;font:600 10px var(--font-ui),sans-serif}
#w .date-controls .date-text::placeholder{color:#81758D}
#w .calendar-button{display:inline-flex;align-items:center;justify-content:center;flex:0 0 25px;width:25px;height:25px;padding:0;border:1px solid #493653;border-radius:7px;background:#171321;color:#E6DBEF;cursor:pointer}
#w .calendar-button:hover,#w .calendar-button:focus-visible{border-color:#D9B4F5;background:#FFFFFF;color:#542078;outline-color:#A100FF}
#w .date-native{color-scheme:dark}
#w .range-controls{display:flex;flex:1 1 auto;min-width:0;justify-content:flex-end;align-items:center;gap:3px;overflow:hidden;white-space:nowrap;padding:0}
#w .range-controls button{flex:0 0 auto;padding:4px 6px;border:1px solid #493653;border-radius:7px;background:#171321;color:#D6CDDF;font:650 10px/1.2 var(--font-ui),sans-serif}
#w .range-controls button:hover,#w .range-controls button.active{border-color:#FFFFFF;background:#FFFFFF;color:#542078}
#w #cch{width:100%;height:0;min-height:0;flex:1 1 0}
#w #opt{width:100%;height:0;min-height:130px;flex:1 1 auto;min-width:0}
#w .opt-head>h2{margin:1px 0 3px!important}
#w #optNote{flex:0 0 auto;min-height:22px;max-height:34px;overflow:hidden;white-space:normal;font-size:10px;line-height:1.25}
#w .method-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:9px;height:calc(100% - 46px);min-height:0}
#w .mt{min-width:0;min-height:0;overflow:hidden;padding:10px 11px;border:1px solid #30283E;border-left:2px solid #68427B;border-radius:10px;background:linear-gradient(145deg,#171321,#100D17);color:#D4CCDE;box-shadow:0 7px 18px rgba(0,0,0,.14);font:12px/1.32 var(--font-ui),sans-serif}
#w .mt:hover,#w #p3 .method-grid .mt:hover{border-color:#8F5CAE;border-left-color:#A100FF;background:linear-gradient(145deg,#1C1627,#120E1A)}
#w .mt h4{margin:0 0 6px;color:#D4A9F5;font:800 10px/1.3 var(--font-ui),sans-serif;letter-spacing:.1em}
#w .mt p{margin:0 0 5px}
#w .mt ul,#w .mt ol{margin:0;padding-left:16px}
#w .mt li{margin:2px 0}
#w .mt b{color:#FFFFFF}
#w .mt table{font-size:10px;line-height:1.2}
#w .mt th,#w .mt td{padding:3px 4px!important;font-size:10px!important}
#w .mt th{position:static;background:#21182B}
#w .mt td{color:#D4CCDE}
#w #objectiveText li{font-size:11.5px;line-height:1.28}
#w #p4>.sub{margin-bottom:5px}
#w #p5{display:flex;flex-direction:column;overflow:hidden}
#w #p5>.sub{margin-bottom:7px}
#w #brkFinSub{color:#D2C8DD;font-size:12px}
#w #brkFinNote{padding:0;border:0;border-radius:0;background:transparent;color:#BDB2CA;font-size:11px}
#w #brkFinNote.brk-stale{color:#FFCC77;font-weight:700}
#w #brkFinNote a,#w #p5 .flow-note a{color:#D5A9FF}
#w .flow-note{color:#A69DB4}
#w #brkSummary>div{padding:9px 11px;border:1px solid #30283E;border-radius:10px;background:#15111E;color:#CFC6D9;font-size:11px}
#w #brkSummary b{color:#FFFFFF;font-size:14px}
#w #brkFlow{flex:1 1 auto;width:100%;height:0;min-height:0;border:1px solid #30283E;border-radius:11px;background:#12101B;box-shadow:none;overflow:hidden}
#w .brk-fallback{border:1px solid #30283E;border-radius:10px;background:#12101B;color:#E7E0ED}
#w .brk-fallback th{background:#21182B;color:#FFFFFF}
#w ::selection{background:#A100FF;color:#FFFFFF}
#w :focus-visible{outline:2px solid #C98AFF;outline-offset:2px}
@media(max-width:1250px){#w{grid-template-columns:166px minmax(0,1fr);gap:10px;padding:10px}#w .pages{padding:7px}#w .gr{grid-template-columns:minmax(145px,.8fr) minmax(250px,1.4fr)}#w .gr>div:nth-child(3){grid-column:1/-1}#w .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr))}#w .sb{columns:3}}
@media(max-width:960px){#w{grid-template-columns:142px minmax(0,1fr);gap:8px;padding:8px}#w .nav{padding:12px 7px}#w .brand{font-size:20px;padding:4px 7px 17px}#w .nav button{font-size:12px;padding:10px 8px}#w h1{font-size:25px}#w .cmp{grid-template-columns:minmax(310px,.95fr) minmax(0,1.05fr)}#w .cmp>div{padding:6px}#w .sb{columns:3}}
@media(max-width:760px){html,body{height:auto;min-height:100%;overflow:auto}#w{display:flex!important;flex-direction:column;height:auto;min-height:100vh;overflow:visible;padding:7px;gap:7px}#w .nav{position:relative;display:flex;flex-direction:row;align-items:center;flex-wrap:wrap;gap:3px;width:100%;height:auto;min-height:0;padding:7px;border-radius:11px}#w .brand{flex:0 0 100%;padding:2px 5px 5px;font-size:19px}#w .nav-group{display:contents}#w .nav-heading{display:none}#w .nav button,#w .nav-bottom button{flex:1 1 17%;width:auto;min-width:0;padding:9px 4px;font-size:10px;text-align:center;justify-content:center}
#w .nav-icon{flex-basis:15px;width:15px;height:15px;margin-right:5px}#w .nav-bottom{display:contents}#w .pages{height:auto;min-height:calc(100vh - 115px);padding:7px 4px;overflow:visible}#w .view{height:auto;min-height:calc(100vh - 125px);overflow:visible}#w #p1,#w #p2,#w #p3,#w #p4,#w #p5{overflow:visible}#w .gr{grid-template-columns:1fr 1fr}#w .gr>div:nth-child(3){grid-column:1/-1}#w .method-grid{height:auto;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto}#w .mt{overflow:visible}#w .sb{height:auto;overflow:visible;columns:2}#w .cmp{grid-template-columns:1fr;height:auto}#w .cmp>div:last-child{min-height:470px}#w #cch{height:410px;min-height:410px;flex:0 0 auto}#w #opt{height:260px;min-height:260px;flex:0 0 auto}#w .chart-tools{flex-wrap:wrap;overflow:visible}#w .date-controls{width:100%;justify-content:flex-start}#w .range-controls{justify-content:flex-start;overflow-x:auto}}
@media(max-width:460px){#w .gr{grid-template-columns:1fr}#w .gr>div:nth-child(3){grid-column:auto}#w .method-grid{grid-template-columns:1fr}#w .sb{columns:1}#w .ctl{gap:5px}#w .ctl input[type=range]{width:55px}#w #ct th,#w #ct td{font-size:10px;padding:3px 1px}}
@media(prefers-reduced-motion:reduce){#w *,#w *::before,#w *::after{scroll-behavior:auto!important;animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}

/* Ajustes finales de navegación y proporciones del área de trabajo. */
#w{grid-template-columns:158px minmax(0,1fr)!important}
#w .nav-heading{max-width:95px;white-space:normal;line-height:1.25}
#w .nav-bottom{margin:7px 0 0;padding:0;border:0}
#w .nav-bottom button{padding-right:11px;justify-content:flex-start;text-align:left}
@media(max-width:1250px){#w{grid-template-columns:150px minmax(0,1fr)!important}}
@media(max-width:960px){#w{grid-template-columns:138px minmax(0,1fr)!important}}

/* Escalas, paleta y distribuciones finales. */
#w{
  --spy:#A100FF;--qqq:#FF50A0;--brk:#E6E6DC;--optimal:#BE82FF;--portfolio:#FFFFFF;
  --gray-dark:#202020;--gray-mid:#616160;--gray-light:#A2A2A0;
  --accent-deep:#7500C0;--accent-soft:#C9A6E8;--neutral-mid:#8A8790;--neutral-soft:#D6D3CC;
  --positive:#45C17A;--negative:#E7838D;--neutral:#D7C2E8;--cash:#BFA7D5;
  font:16px/1.5 var(--font-ui),sans-serif
}
#w .nav button,#w .nav-group button,#w .nav-bottom button{font-size:13.5px}
#w h2{font-size:14px}
#w .sub{font-size:14px;line-height:1.45}
#w .ctl .it{font-size:14px}
#w .ctl input[type=number],#w .ctl select{font-size:14px}
#w .ctl button,#w button:not(.calendar-button){font-size:13px}
#w table{font-size:14px;line-height:1.4}
#w th{font-size:13px}
#w td{font-size:14px}
#w .gr>div{padding:12px 11px 10px}
#w .gr h3{display:inline-block;margin:0 8px 0 0;font-size:16px}
#w .gr p{display:inline-block;margin:0;color:#AAA1B7;font-size:13.5px;line-height:1.35}
#w .sb{columns:3;column-gap:28px;height:calc(100% - 66px);overflow:auto;font:14px/1.45 var(--font-ui),sans-serif}
#w .sb li{padding:5px 7px}
#w .mt{overflow:auto;font:14px/1.42 var(--font-ui),sans-serif}
#w .mt h4{font-size:13px;margin-bottom:7px}
#w .mt table,#w .mt td,#w .mt th{font-size:13px!important;line-height:1.32}
#w .mt td,#w .mt th{padding:4px 5px!important}
#w .mt details{margin-top:3px}
#w .mt details summary{color:#D5A9FF;font-size:12.5px;font-weight:700;cursor:pointer}
#w .mt details small{display:block;margin-top:5px;color:#D4CCDE;font-size:12.5px;line-height:1.4}
#w #objectiveText li{font-size:13.5px;line-height:1.38;margin:5px 0}
#w .date-controls{gap:11px}
#w .date-field{gap:6px}
#w .date-controls .date-text{width:78px;min-width:78px;flex:0 0 78px;padding:6px 7px;font-size:13px}
#w .calendar-button{flex:0 0 30px;width:30px;height:30px}
#w #ct th,#w #ct td{font-size:13px;line-height:1.28;padding:4px 3px}
#w #brkSummary>div{font-size:14px;line-height:1.45}
#w #brkSummary b{font-size:15px}
#w .flow-note,#w #brkFinNote{font-size:13px;line-height:1.4}
#w #p3 .method-grid{grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:12px;height:calc(100% - 42px)}
#w #p3 .mt{min-height:0}
@media(max-width:1250px){
  #w .sb{columns:2}
  #w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr))}
}
@media(max-width:760px){
  #w .gr h3,#w .gr p{display:block}
  #w .gr p{margin-top:2px}
  #w .sb{height:auto;columns:2;overflow:visible}
  #w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto;height:auto}
  #w #p3 .mt{overflow:visible}
  #w .date-controls .date-text{width:96px;min-width:96px;flex-basis:96px}
}
@media(max-width:460px){
  #w .sb{columns:1}
  #w #p3 .method-grid{grid-template-columns:1fr}
  #w .date-controls{flex-wrap:wrap;gap:8px}
  #w .date-controls .date-text{width:78px;min-width:78px;flex-basis:78px;font-size:12.5px}
  #w .calendar-button{width:28px;flex-basis:28px;height:28px}
}

/* Ajustes de experiencia y responsive — 02/12/2026 */
#w{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
#w h1,#w h2,#w h3,#w h4,#w button,#w input,#w select,#w table{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
#w .pages{max-width:2400px;margin:0 auto}
#w .section-head{display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:nowrap;min-width:0;min-height:37px;margin:0 0 5px}
#w .section-head h1{flex:0 0 auto;margin:0;font-family:Inter,ui-sans-serif,system-ui,sans-serif;font-size:clamp(24px,2vw,31px);line-height:1.12;letter-spacing:-.55px;white-space:nowrap}
#w .section-head>.sub{flex:1 1 auto;min-width:0;max-width:none;margin:0 0 3px auto;color:#AAA1B7;font-size:11.5px;line-height:1.25;text-align:right}
#w .cmp-meta{display:flex;flex-direction:row;align-items:baseline;justify-content:space-between;gap:9px;flex-wrap:wrap;white-space:normal;overflow:visible;min-width:0}
#w .cmp-panel-head{min-height:20px;margin:1px 0 5px;justify-content:flex-start;gap:8px;flex-wrap:nowrap}
#w .cmp-panel-head h2,#w .opt-head h2{flex:0 0 auto;margin:0!important}
#w #p2 .opt-head{justify-content:flex-start;gap:8px;flex-wrap:nowrap}
#w .cmp-panel-meta{display:flex;flex:1 1 auto;align-items:baseline;justify-content:flex-start;gap:6px;min-width:0;color:#AAA1B7;font-size:10.5px;line-height:1.25;text-align:left}
#w #cs{display:block;overflow:visible;white-space:normal;text-overflow:clip}
#w #cf{max-width:none;overflow:visible;white-space:normal;font-size:10.5px;line-height:1.25;color:#AAA1B7;flex-direction:row;flex-wrap:wrap;align-items:baseline;justify-content:flex-start;gap:3px 7px}
#w #cf .rebalance-note{display:block;flex:0 1 auto;min-width:0;min-height:0;overflow:visible;text-overflow:clip;white-space:normal;font-size:10.5px;line-height:1.25;color:inherit;text-align:left;margin:0}
#w #cf .w{flex:1 1 100%;font-size:10.5px;line-height:1.25;white-space:normal;overflow:visible;text-align:left;margin:0}
#w .kp .source-link{color:#D5A9FF;text-decoration:none;font-weight:700}
#w .kp .source-link:hover{text-decoration:underline;text-underline-offset:2px}
#w .date-controls .date-text{width:78px;min-width:78px;flex-basis:78px}
#w .section-head .header-alloc{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;font-size:12.5px;font-weight:700}
#w .section-head .header-plus,#w .section-head .header-sep{color:#776A83}
#w .section-head .header-meta{color:#AAA1B7;font-size:11.5px;font-weight:500;white-space:nowrap}
#w #p5{display:flex;flex-direction:column;min-height:0;overflow:hidden}
#w #p5 .section-head{flex:0 0 auto}
#w #p5 .brk-fin-meta{display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:baseline;gap:3px 12px;margin:0;text-align:right}
#w #brkFinSub{color:#AAA1B7;font-size:12.5px}
#w #brkFinNote{flex:1 1 100%;margin:0;padding:0;border:0;background:transparent;color:#AAA1B7;font-size:11px;line-height:1.25}
#w #p5 #brkSummary{display:block;flex:0 0 auto;margin:2px 0 8px}
#w #brkSummary>.brk-operating-summary{display:grid;grid-template-columns:minmax(0,1fr);gap:2px;padding:7px 11px;border:1px solid #30283E;border-radius:9px;background:linear-gradient(135deg,#171321,#110E18);color:#CEC6D9;font-size:12px;line-height:1.3}
#w #brkSummary .brk-summary-heading b{display:block;margin:0;color:#F5F1FA;font-size:13px}
#w #brkSummary .brk-summary-amount strong{display:block;color:#FFFFFF;font-size:17px;line-height:1.2}
#w #brkSummary .brk-summary-change,#w #brkSummary .brk-summary-margin,#w #brkSummary .brk-summary-margin-change{font-size:12px;color:#CEC6D9}
#w #brkSummary .brk-summary-spacer{height:6px}
#w #p5 #brkFlow{flex:1 1 auto;min-height:0;max-height:calc(100vh - 170px);margin:0}
#w #p4 .sb{font-size:15px;line-height:1.48;padding-left:40px}
#w #p3{display:flex;flex-direction:column;min-height:0;overflow:hidden}
#w #p3 .method-grid{flex:1 1 auto;min-height:0;height:auto;grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr));gap:12px;padding-bottom:0}
#w #p3 .mt{min-width:0;min-height:0;overflow:hidden;padding:12px 14px;font-size:14px;line-height:1.38}
#w #p3 .mt h4{font-size:13px;margin-bottom:7px}
#w #p3 .mt li{margin:3px 0}
#w #p3 .mt:nth-child(3){font-size:13px;line-height:1.3}
#w #p3 .mt table,#w #p3 .mt td,#w #p3 .mt th{font-size:12.5px!important;line-height:1.28}
#w #p3 .mt td,#w #p3 .mt th{padding:3px 5px!important}
#w #ct th:not(:first-child),#w #ct td:not(:first-child){text-align:right!important}
#w #ct th:first-child,#w #ct td:first-child{text-align:left!important}
#w .opt-head{margin:16px 0 0!important}
#w #opt{min-height:0;flex:1 1 auto}
#w .cmp>div:last-child{position:relative;min-height:0}
#w #p2 .cmp{height:auto;min-height:0;flex:1 1 auto}
#w #p2 .cmp>div:last-child{min-height:0}
#w #p2 #cch{height:0;min-height:0;flex:1 1 0}
#w #p2>.nt{flex:0 0 auto;max-height:28px;margin-top:4px}
/* Comparativa: el panel de valor base 100 ocupa toda la altura útil disponible. */
#w #p2 .cmp>div:last-child{min-height:0;display:flex;flex-direction:column}
#w #p2 .cmp>div:last-child .chart-wrap{height:auto;min-height:0;flex:1 1 0}
#w #p2 .cmp>div:last-child #cch{height:100%;min-height:0;flex:1 1 0}

#w .gr>div,#w .gr>div:hover{transform:none;transition:none;box-shadow:0 8px 22px rgba(0,0,0,.13)}
#w .gr>div:hover{border-color:#3B2F4A}
#w .range-controls button:hover{transform:none}
#w .fin-splash{position:fixed;inset:0;z-index:99999;display:grid;grid-template-rows:auto minmax(0,1fr) auto auto;align-items:stretch;justify-items:center;gap:0;overflow:hidden;padding:0 clamp(12px,2.4vw,34px) clamp(2px,.35vh,6px);background:#08070D url("media/finance-welcome-bg.svg?v=20261208") center/cover no-repeat;pointer-events:auto;opacity:1;visibility:visible;transition:opacity .38s ease}
#w .fin-splash.is-hidden{opacity:0;visibility:hidden;pointer-events:none}
#w .fin-splash-content{display:contents}
#w .fin-splash-brand-column{grid-row:1;display:flex;align-items:center;justify-content:center;width:100%;min-width:0;text-align:center}
#w .fin-splash-brand{position:relative;color:#FFFFFF;font:700 10px/1.15 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.28em;text-align:center}
#w .fin-splash-brand::after{content:"";position:absolute;left:50%;bottom:-8px;width:28px;height:1px;transform:translateX(-50%);background:#C77DFF;opacity:.7;pointer-events:none}
#w .fin-splash-main{grid-row:2;align-self:stretch;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:0;width:100%;min-width:0;min-height:0}
#w .fin-splash-portrait-column{position:relative;isolation:isolate;display:flex;flex-direction:column;align-items:center;justify-content:center;min-width:0;width:auto}
#w .fin-splash-portrait{position:relative;isolation:isolate;display:block;flex:0 0 auto;width:clamp(190px,36vh,380px);aspect-ratio:346/360}
#w .fin-splash-portrait::before{content:"";position:absolute;z-index:-1;inset:-14%;border-radius:50%;background:radial-gradient(closest-side,rgba(161,0,255,.25),rgba(255,80,160,.09) 55%,transparent 74%);filter:blur(12px);pointer-events:none}
#w .fin-splash-portrait::after{content:"";position:absolute;z-index:2;inset:-6% -8%;border:1px solid rgba(197,169,227,.16);border-radius:50%;pointer-events:none}
#w .fin-splash-figure{display:block;width:100%;height:100%;max-width:100%;max-height:none;object-fit:contain;object-position:center;border-radius:0;box-shadow:none;-webkit-mask-image:linear-gradient(#000 78%,transparent);mask-image:linear-gradient(#000 78%,transparent)}
#w .fin-splash-copy{display:flex;flex-direction:column;align-items:center;justify-content:flex-start;gap:0;width:min(100%,26em);min-width:0;font-size:clamp(22px,min(2.3vw,3.7vh),36px);text-align:center}
#w .fin-splash-kicker{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;width:100%;margin:0;color:#C5A9E3;font:600 9px/1.1 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;text-align:center}
#w .fin-splash-quote-count{display:inline-flex;align-items:center;gap:7px;margin:0;color:#A89DB5;font:500 10px/1.1 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:0;text-transform:none;font-variant-numeric:tabular-nums}
#w .fin-splash-quote-count::before{content:"·";color:#A89DB5}
#w .fin-splash-quote{position:relative;display:block;width:min(100%,26em);max-width:26em;min-width:0;min-height:max(4.2lh,min(160px,18vh));height:auto;margin:0;color:#FFFFFF;font:italic 500 clamp(22px,min(2.3vw,3.7vh),36px)/1.08 "Source Serif 4",Georgia,serif;text-align:center;text-wrap:balance;overflow-wrap:normal}
#w .fin-splash-quote.is-loading{color:transparent}
#w .fin-splash-loader{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;align-items:center;gap:clamp(7px,.8vh,10px);width:100%;height:100%;pointer-events:none;opacity:1;transition:opacity .18s ease}
#w .fin-splash-loader.is-hiding{opacity:0}
#w .fin-splash-loader svg{display:block;flex:0 0 auto;width:clamp(76px,8vw,108px);height:auto;overflow:visible}
#w .fin-splash-loader-glasses{fill:none;stroke:url(#finSplashLoaderGradient);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;opacity:.94}
#w .fin-splash-loader-track-base{fill:none;stroke:rgba(197,169,227,.25);stroke-width:1.2;stroke-linecap:round;stroke-linejoin:round}
#w .fin-splash-loader-track-pulse{fill:none;stroke:url(#finSplashLoaderGradient);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:19 160;animation:fin-splash-track 1.4s linear infinite}
#w .fin-splash-loader-dot{fill:#FF50A0;transform-box:fill-box;transform-origin:center;animation:fin-splash-dot 1.4s ease-in-out infinite}
#w .fin-splash-loader-label{color:#B5AABE;font:500 10px/1.2 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.035em;text-align:center}
@keyframes fin-splash-track{to{stroke-dashoffset:-179}}
@keyframes fin-splash-dot{0%,100%{opacity:.45;transform:scale(.8)}50%{opacity:1;transform:scale(1.25)}}
#w .fin-splash-quote-text{display:inline;opacity:0;animation:fin-splash-quote-in .18s ease forwards}
@keyframes fin-splash-quote-in{to{opacity:1}}
#w .fin-splash-source{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;width:100%;max-width:100%;height:1.1em;min-height:1.1em;max-height:1.1em;margin:0;color:#B5AABE;font:500 10.5px/1.1 Inter,ui-sans-serif,system-ui,sans-serif;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#w .fin-splash-source a{color:inherit;text-decoration:none;border-bottom:1px solid rgba(197,169,227,.35)}
#w .fin-splash-source a:hover{color:#FFFFFF;border-color:#A100FF}
#w .fin-splash-controls{grid-row:3;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;flex-shrink:0;gap:2px;width:min(320px,100%);margin:0}
#w .fin-splash-pause{display:flex;align-items:center;justify-content:center;gap:9px;width:max-content;min-width:0;height:44px;min-height:44px;box-sizing:border-box;padding:7px 14px 7px 8px;border:1px solid #49395B;border-radius:999px;background:#15111E;color:#FFFFFF;cursor:pointer;font:500 11px/1 Inter,ui-sans-serif,system-ui,sans-serif;transition:border-color .2s ease}
#w .fin-splash-pause:hover{border-color:#C77DFF}
#w .fin-splash-pause:focus-visible{outline:2px solid #C77DFF;outline-offset:4px}
#w #finSplashPauseLabel{display:inline-block;flex:0 1 auto;min-width:0;max-width:190px;text-align:center;white-space:normal}
#w .fin-splash-count{display:grid;place-items:center;flex:0 0 28px;width:28px;height:28px;border-radius:50%;background:conic-gradient(#C77DFF var(--progress,100%),#40344C 0);color:#FFFFFF;font:700 11px/1 Inter,ui-sans-serif,system-ui,sans-serif;position:relative}
#w .fin-splash-count::before{content:"";position:absolute;inset:3px;border-radius:50%;background:#15111E}
#w .fin-splash-count span{position:relative;z-index:1;letter-spacing:0;font:700 11px/1 Inter,ui-sans-serif,system-ui,sans-serif}
#w .fin-splash-status{display:block;width:min(100%,320px);height:12px;min-height:12px;max-height:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:center;color:#B5AABE;font:500 11px/12px Inter,ui-sans-serif,system-ui,sans-serif}
#w .fin-splash-enter{min-width:0;max-width:100%}
#w .fin-splash-legal{grid-row:4;max-width:760px;margin:clamp(4px,.8vh,10px) auto 0;padding:0 5px;color:#9A90A6;font:10.5px/1.4 Inter,ui-sans-serif,system-ui,sans-serif;text-align:center;letter-spacing:.005em}
#w .fin-splash.is-finishing .fin-splash-brand-column,#w .fin-splash.is-finishing .fin-splash-copy,#w .fin-splash.is-finishing .fin-splash-status,#w .fin-splash.is-finishing .fin-splash-legal,#w .fin-splash.is-entering .fin-splash-brand-column,#w .fin-splash.is-entering .fin-splash-copy,#w .fin-splash.is-entering .fin-splash-status,#w .fin-splash.is-entering .fin-splash-legal{opacity:0;pointer-events:none}
#w .fin-splash.is-entering .fin-splash-count{display:none}
#w .fin-splash.is-entering .fin-splash-controls{visibility:hidden;pointer-events:none}
#w .fin-splash.is-entering .fin-splash-pause{justify-content:center;min-height:44px}
#w .fin-splash.is-entering #finSplashPauseLabel{flex:0 1 auto;text-align:center}
@media(max-height:620px){#w .fin-splash-legal{display:none}}
@media(prefers-reduced-motion:reduce){#w .fin-splash-loader-track-pulse,#w .fin-splash-loader-dot{animation:none}#w .fin-splash-portrait::before{filter:none;opacity:.25;background:radial-gradient(closest-side,rgba(161,0,255,.12),rgba(255,80,160,.04) 55%,transparent 74%)}#w .fin-splash-quote-text{animation:none;opacity:1}#w .fin-splash-loader,#w .fin-splash-pause,#w .fin-splash-quote,#w .fin-splash{transition:none}}
/* Horizontal (aspect >= 5:4): 3 columnas simétricas. Retrato fijo al centro; escala única --k (1 = 1600x900) */
@media (min-aspect-ratio: 5/4){
/* Escala proporcional: k=1 en 1600x900; crece también en pantallas 4K. */
#w .fin-splash{--k:max(.7px,min(.0625vw,.111111vh));grid-template-rows:minmax(0,1fr);padding:calc(var(--k)*24) calc(var(--k)*40) calc(var(--k)*16)}
#w .fin-splash-content{display:grid;width:min(100%,calc(var(--k)*1400));height:100%;min-height:0;grid-template-columns:minmax(0,1fr);grid-template-rows:auto minmax(0,1fr) auto auto;row-gap:0}
#w .fin-splash-brand-column{grid-column:1;grid-row:1;align-self:center;justify-self:center;width:100%;padding-top:max(16px,env(safe-area-inset-top),calc(var(--k)*26));padding-bottom:calc(var(--k)*6);text-align:center}
#w .fin-splash-brand{font-size:max(12px,calc(var(--k)*17));letter-spacing:.28em;text-align:center}
#w .fin-splash-brand::after{left:50%;right:auto;bottom:calc(var(--k)*-9px);transform:translateX(-50%);width:calc(var(--k)*42)}
#w .fin-splash-main{grid-column:1;grid-row:2;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:0;width:100%;min-width:0;min-height:0}
#w .fin-splash-portrait-column{display:flex;flex-direction:column;align-items:center;justify-content:center;width:100%;min-width:0}
#w .fin-splash-portrait{width:calc(var(--k)*340);align-self:center}
#w .fin-splash-copy{align-items:center;justify-content:flex-start;width:min(100%,calc(var(--k)*980));margin-top:calc(var(--k)*22);font-size:max(20px,calc(var(--k)*30));text-align:center}
#w .fin-splash-kicker{justify-content:center;gap:.65em;margin-bottom:calc(var(--k)*12);font-size:max(11px,calc(var(--k)*12.5));text-align:center}
#w .fin-splash-quote-count{font-size:max(11px,calc(var(--k)*12.5))}
#w .fin-splash-quote{display:grid;align-content:center;width:100%;max-width:100%;min-height:3.2lh;height:auto;overflow:visible;font:italic 500 1em/1.2 "Source Serif 4",Georgia,serif;text-align:center;text-wrap:balance}
#w .fin-splash-loader svg{width:calc(var(--k)*94);max-width:100%}
#w .fin-splash-source{justify-content:center;gap:.5em;height:1.7em;min-height:1.7em;max-height:1.7em;line-height:1.7;overflow:visible;margin-top:calc(var(--k)*8);font-size:max(11px,calc(var(--k)*12.5))}
#w .fin-splash-controls{grid-column:1;grid-row:3;justify-self:center;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:calc(var(--k)*4);width:100%;max-width:100%;margin:calc(var(--k)*4) 0 0}
#w .fin-splash-pause{height:max(44px,calc(var(--k)*48));min-height:max(44px,calc(var(--k)*48));font-size:max(11px,calc(var(--k)*12.5));gap:calc(var(--k)*9)}
#w .fin-splash-count{flex-basis:max(28px,calc(var(--k)*32));width:max(28px,calc(var(--k)*32));height:max(28px,calc(var(--k)*32))}
#w .fin-splash-status{width:100%;height:max(12px,calc(var(--k)*12.5));min-height:max(12px,calc(var(--k)*12.5));max-height:max(12px,calc(var(--k)*12.5));line-height:max(12px,calc(var(--k)*12.5));text-align:center;font-size:max(11px,calc(var(--k)*12.5))}
#w .fin-splash-legal{display:block;grid-column:1;grid-row:4;max-width:calc(var(--k)*900);margin:calc(var(--k)*6) auto 0;font-size:max(10px,calc(var(--k)*10));line-height:1.3}
#w .fin-splash-pause:focus-visible{outline:2px solid #C77DFF;outline-offset:4px}
}
@media(max-height:520px) and (min-aspect-ratio:5/4){
#w .fin-splash-portrait{width:calc(var(--k)*310)}
#w .fin-splash-copy{margin-top:calc(var(--k)*10)}
#w .fin-splash-kicker{margin-bottom:calc(var(--k)*6)}
}
@media(max-height:500px) and (min-aspect-ratio:5/4){
#w .fin-splash-legal{display:none}
}
@media(max-height:420px) and (min-aspect-ratio:5/4){
#w .fin-splash-portrait{width:calc(var(--k)*185)}
#w .fin-splash-copy{margin-top:calc(var(--k)*4)}
#w .fin-splash-kicker{margin-bottom:calc(var(--k)*3)}
}

/* Ajustes de estabilidad visual de bienvenida. */
#w .fin-splash-brand::after{display:none}
#w .fin-splash-main{position:relative}
#w .fin-splash-portrait-column{flex:0 0 auto;transform:none;transition:none}
#w .fin-splash-kicker{flex-wrap:nowrap;white-space:nowrap;gap:.3em}
#w .fin-splash-quote-count{flex:0 0 auto;min-width:0;justify-content:flex-start}
#w .fin-splash-quote-count:empty{flex:0 0 6.5em;min-width:6.5em;visibility:hidden}
#w .fin-splash-quote-text{animation-delay:.12s}
#w .fin-splash-pause{width:240px;min-width:240px;max-width:240px}
#w #finSplashPauseLabel{flex:0 0 132px;white-space:nowrap}
#w .fin-splash-status{visibility:hidden}
#w .fin-splash.is-finishing .fin-splash-portrait-column,
#w .fin-splash.is-entering .fin-splash-portrait-column{transform:none;transition:none}
/* El renglón permanece reservado, pero sin texto visible durante la pausa. */
#w .fin-splash.is-paused .fin-splash-status{visibility:hidden}
@media(max-width:1450px),(max-height:850px){
  #w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(3,minmax(0,1fr))}
  #w #p3 .mt{padding:9px 11px;font-size:13px;line-height:1.3}
  #w #p3 .mt:nth-child(3){font-size:12.5px}
  #w #p3 .mt h4{font-size:12.5px;margin-bottom:5px}
  #w .section-head>.sub{max-width:72%}
}
@media(max-width:960px){
  #w #p5 #brkFlow{max-height:calc(100vh - 150px)}
  #w #p4 .sb{font-size:14px}
}
@media(max-width:760px){
  #w .section-head{flex-direction:column;align-items:flex-start;gap:2px;min-height:0;margin-bottom:8px}
  #w .section-head h1{white-space:normal}
  #w .section-head>.sub{max-width:100%;width:100%;margin:0;text-align:left}
  #w .section-head .header-meta{white-space:normal}
  #w #p2 .cmp-meta{align-items:flex-start;gap:3px 8px}
  #w #p2 .cmp-panel-meta{font-size:10.5px;line-height:1.3}
  #w #p2 #cf .rebalance-note{font-size:10.5px}
  #w #p5 .brk-fin-meta{justify-content:flex-start;text-align:left}
  #w #p5 #brkFlow{max-height:none;flex:0 0 auto}
  #w #p3 .method-grid{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto;height:auto;flex:0 0 auto}
  #w #p3 .mt{overflow:visible}
  #w #p2 .cmp{height:auto;flex:0 0 auto}
  #w #p2 .chart-wrap{height:410px;min-height:410px;flex:0 0 410px}
  #w #p2 #cch{height:410px;min-height:410px;flex:0 0 auto}
}
@media(max-width:460px){
  #w #p3 .method-grid{grid-template-columns:1fr;grid-template-rows:auto}
}
@media(prefers-reduced-motion:reduce){
  #w .fin-splash,#w .fin-splash-content{animation-duration:.01ms!important;animation-delay:0ms!important}
  #w .fin-splash-content::before{filter:none}
}
/* Marca principal: isotipo degradado a la izquierda y título blanco, centrados como conjunto. */
#w .nav button.brand{
  display:flex;align-items:center;justify-content:center;gap:11px;
  width:100%;min-width:0;min-height:66px;margin:0;padding:10px 9px;
  border:1px solid transparent;border-radius:9px;background:transparent;
  color:#FFFFFF;font:750 16px/1.15 var(--font-ui),sans-serif;letter-spacing:-.35px;
  text-align:left;white-space:normal;cursor:pointer;
  transition:color .18s ease,background .18s ease,border-color .18s ease;
}
#w .nav button.brand img{
  display:block;flex:0 0 42px;width:42px;height:42px;object-fit:contain;
  filter:drop-shadow(0 0 7px rgba(161,0,255,.28)) drop-shadow(0 0 15px rgba(255,80,160,.16));
}
#w .nav button.brand span{display:block;flex:0 1 auto;min-width:0;max-width:145px;text-align:left}
#w .nav button.brand:hover{
  transform:none;border-color:rgba(161,0,255,.35);
  background:rgba(161,0,255,.08);color:#FFFFFF;
}
#w .nav button.brand:active{background:rgba(161,0,255,.16)}
@media(max-width:960px){
  #w .nav button.brand{min-height:60px;gap:8px;padding:8px 6px;font-size:15px}
  #w .nav button.brand img{flex-basis:38px;width:38px;height:38px}
  #w .nav button.brand span{max-width:125px}
}
@media(max-width:760px){
  #w .nav button.brand{flex:0 0 100%;width:100%;min-height:54px;padding:6px 5px;font-size:17px}
  #w .nav button.brand img{flex-basis:36px;width:36px;height:36px}
  #w .nav button.brand span{max-width:none}
}

/* Berkshire: metadatos compactos en una sola línea y Sankey limitado al espacio disponible. */
#w #p5 .section-head h1 .brk-ir-link{color:inherit;text-decoration:none}#w #p5 .section-head h1 .brk-ir-link:hover{text-decoration:underline;text-underline-offset:3px}#w #p5 .section-head h1 .brk-ir-label{display:inline;margin-left:7px;font-size:.43em;font-weight:650;letter-spacing:.02em;color:#A100FF;vertical-align:middle;white-space:nowrap}#w #p5 .section-head h1 .brk-title-margin{display:inline;font-size:clamp(10px,.68vw,12px);font-weight:500;letter-spacing:0;color:#776A83;white-space:nowrap}
#w #p5 .brk-fin-meta{display:flex;flex-wrap:nowrap;align-items:baseline;justify-content:flex-end;gap:.45em;min-width:0;max-width:100%;overflow:hidden;white-space:nowrap}
#w #p5 .brk-fin-brand{flex:0 0 auto;color:#AAA1B7;font-size:11.5px;font-weight:500;letter-spacing:0;white-space:nowrap}
#w #p5 #brkFinSub,#w #p5 #brkFinNote{flex:0 1 auto;min-width:0;margin:0;white-space:nowrap;font-size:clamp(10px,.55vw,10.5px);line-height:1.25}
#w #p5 #brkFinNote{overflow:hidden;text-overflow:ellipsis}
#w #p5 #brkFinSub .brk-delta-neg{color:var(--negative);font-weight:750}
#w #p5 #brkFinSub .brk-delta-pos{color:var(--positive);font-weight:750}
#w #p5 #brkFinNote a{color:#7500C0;white-space:nowrap}
#w #p5 #brkFlow{display:block;flex:1 1 auto;width:100%;height:auto!important;min-height:360px;max-height:calc(100vh - 120px);margin:0;overflow:hidden}
@media(max-width:760px){
  #w #p5 .brk-fin-meta{width:100%;justify-content:flex-start;overflow:hidden}
  #w #p5 #brkFinSub,#w #p5 #brkFinNote{font-size:10px}
  #w #p5 #brkFlow{height:clamp(360px,calc(100vh - 210px),520px)!important;min-height:360px!important;max-height:none;flex:0 0 auto}
}

/* Ponderación: selector compacto y encabezado alineado; barras verticales y acumulado en eje secundario. */
#w .weight-head{display:flex;align-items:center;justify-content:space-between;gap:8px;min-width:0;margin:0 0 5px}
#w .weight-head>div{flex:1 1 auto;min-width:0}
#w .gr .weight-head h3{display:block;margin:0!important}
#w .gr .weight-head p{display:block;margin:2px 0 0!important;color:#A69DB4;font-size:11.5px;line-height:1.3;white-space:normal}
#w .weight-head label{display:flex;align-items:center;gap:5px;flex:0 0 auto;color:#A69DB4;font-size:10.5px;font-weight:650;white-space:nowrap}
#w .weight-head input[type=number]{width:52px;min-width:0;padding:4px 5px;border:1px solid #493653;border-radius:7px;background:#0E0B14;color:#F5F1FA;font:650 12px var(--font-ui),sans-serif;text-align:center;font-variant-numeric:tabular-nums}
#w .weight-head input[type=number]:focus{border-color:#C58AFF;outline:1px solid #A100FF}
#w .weight-head-side{flex-basis:190px}
#w .positions-control{display:grid;grid-template-columns:auto 43px minmax(58px,1fr);align-items:center;gap:5px;min-width:0;color:#A69DB4;font:600 10.5px var(--font-ui),sans-serif}
#w .positions-control label{white-space:nowrap}
#w .positions-control input[type=number]{width:43px;min-width:0;padding:3px 4px;text-align:center}
#w .positions-control input[type=range]{width:100%;min-width:0;height:12px;accent-color:#D7B8FF;cursor:pointer}
#w .weight-head-side .coverage-control{display:grid;grid-template-columns:auto 43px minmax(48px,1fr);align-items:center;gap:4px;min-width:0}
#w .coverage-adjust{display:flex;align-items:center;gap:4px;grid-column:1/-1;min-width:0}
#w .coverage-adjust input[type=range]{flex:1 1 auto;min-width:36px;width:100%;height:12px;accent-color:#D7B8FF;cursor:pointer}
#w .coverage-adjust button{flex:0 0 22px;width:22px;height:22px;padding:0;border:1px solid #59416A;border-radius:6px;background:#171320;color:#E8DDF2;font:700 15px/1 var(--font-ui),sans-serif;cursor:pointer;touch-action: none}
#w .coverage-adjust button:hover{border-color:#C58AFF;color:#FFFFFF}
#w .coverage-adjust button:active{background:#382247;transform:scale(.96)}
#w .coverage-control output{font-variant-numeric:tabular-nums;color:#F5F1FA}
#w .graph-head{display:flex;align-items:flex-start;justify-content:space-between;gap:7px;min-width:0;margin:0 0 3px}
#w .graph-head>div{min-width:0}
#w .graph-head h3,#w .graph-head p{display:block!important;margin:0!important;text-align:left!important}
#w .graph-head p{margin-top:2px!important}
#w #p1>.gr>div:nth-child(2)>.graph-head{height:42px;min-height:42px;max-height:42px;align-items:center;overflow:hidden}
#w #p1>.gr>div:nth-child(2)>.graph-head>div{display:flex;flex-direction:column;justify-content:center;min-width:0;max-height:100%}
#w #p1>.gr>div:nth-child(2)>.graph-head p{display:-webkit-box!important;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;max-height:2.3em;line-height:1.15}
#w .graph-head .drill-back{flex:0 0 27px;width:27px;height:27px;margin:0}
#w #p1 #g3{opacity:1;transition:opacity .32s ease}
#w #p1 #g3.consolidado-fade-out{opacity:0}
@media(prefers-reduced-motion:reduce){#w #p1 #g3{transition:none}}
#w .tf{table-layout:fixed}
#w .tf th{text-align:center!important}
#w .tf td:first-child{vertical-align:middle!important;text-align:center!important}
#w .tf th .th-filter{align-items:center;text-align:center}
#w .tf th:nth-child(1),#w .tf td:nth-child(1){width:6%}
#w .tf th:nth-child(2),#w .tf td:nth-child(2){width:7%}
#w .tf th:nth-child(3),#w .tf td:nth-child(3){width:16%}
#w .tf th:nth-child(4),#w .tf td:nth-child(4){width:7%}
#w .tf th:nth-child(5),#w .tf td:nth-child(5){width:20%}
#w .tf th:nth-child(6),#w .tf th:nth-child(7),#w .tf th:nth-child(8),#w .tf th:nth-child(9),#w .tf td:nth-child(6),#w .tf td:nth-child(7),#w .tf td:nth-child(8),#w .tf td:nth-child(9){width:7%}
#w .tf th:nth-child(10),#w .tf td:nth-child(10){width:14%}
#w .tf tbody tr{height:31px}
#w .tf tbody td{box-sizing:border-box;height:31px;padding:5px 5px!important;line-height:1.2;vertical-align:middle;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#w .tf td:nth-child(4),#w .tf td:nth-child(5){text-align:left}
#w .tf td:nth-child(2) .ticker-ir{color:#D5A9FF;font-weight:700;text-decoration:underline;text-decoration-color:rgba(213,169,255,.42);text-underline-offset:2px}
#w .tf td:nth-child(2) .ticker-ir:hover{color:#FFFFFF;text-decoration-color:#A100FF}
@media(max-width:460px){#w .weight-head-side{flex-basis:145px}#w .positions-control{grid-template-columns:auto 38px minmax(42px,1fr);gap:3px}#w .positions-control input[type=number]{width:38px}}

@media(max-width:460px){#w .weight-head{gap:6px}#w .weight-head label{font-size:10px}#w .weight-head input[type=number]{width:48px}}

#w .weight-head-side{display:flex;flex:0 0 142px;flex-direction:column;align-items:stretch;justify-content:center;gap:3px;min-width:0}
#w .weight-head-side>label{display:flex;align-items:center;justify-content:space-between;gap:5px;width:100%;font-size:10.5px}
#w .weight-head-side .coverage-control{display:grid;grid-template-columns:auto auto minmax(42px,1fr);align-items:center;gap:5px;margin:0}
#w .weight-head-side .coverage-control input{width:100%;min-width:38px;height:12px}
#w .weight-head-side .coverage-control output{min-width:34px;text-align:right}
#w .drill-back{flex:0 0 30px;width:30px;height:30px;margin-left:4px;padding:0!important;border:1px solid #684A83!important;border-radius:50%!important;background:#1C1426!important;color:#E3C7FF!important;font:700 19px/1 Inter,sans-serif!important;cursor:pointer}
#w .drill-back:hover{background:#332044!important;border-color:#C58AFF!important}
#w .drill-back:focus-visible{outline:2px solid #BE82FF;outline-offset:2px}
#w #p1>#tableTitle{display:flex;align-items:baseline;justify-content:space-between;gap:10px}
#w #p1>#tableTitle small{color:#A69DB4;font:500 10px var(--font-ui),sans-serif;letter-spacing:0;text-transform:none;white-space:nowrap}
#w .tf th{vertical-align:top;padding:4px 5px;white-space:normal}
#w .tf .th-filter{display:flex;min-width:0;flex-direction:column;align-items:stretch;gap:3px}
#w .tf .table-filter{box-sizing:border-box;width:100%;max-width:125px;min-width:0;height:23px;padding:3px 5px;border:1px solid #493653;border-radius:5px;background:#0E0B14;color:#F5F1FA;font:500 10px var(--font-ui),sans-serif}
#w .tf th:nth-child(2) .table-filter,#w .tf th:nth-child(3) .table-filter{max-width:96px}
#w .tf th:nth-child(6) .table-filter,#w .tf th:nth-child(7) .table-filter,#w .tf th:nth-child(8) .table-filter,#w .tf th:nth-child(9) .table-filter{width:100%;min-width:68px;max-width:72px;padding-right:4px;padding-left:4px}
#w .tf .table-filter:focus{border-color:#C58AFF;outline:1px solid #A100FF}
@media(max-width:460px){#w .weight-head-side{flex-basis:132px}}



/* Cartera: más área útil para el detalle y controles exploratorios compactos. */
#w .gr h3,#w .gr p{text-align:left!important}
#w .coverage-control{display:flex;align-items:center;gap:9px;margin:2px 2px 0;color:#A69DB4;font:600 10.5px var(--font-ui),sans-serif}
#w .coverage-control label{display:flex;align-items:center;gap:5px;white-space:nowrap}
#w .coverage-control output{color:#F5F1FA;font-variant-numeric:tabular-nums}
#w .coverage-control input{flex:1;min-width:0;width:100%;height:12px;accent-color:#BE82FF;cursor:pointer}
#w .table-tools{display:flex;align-items:end;gap:7px;flex-wrap:wrap;margin:0 0 5px;padding:6px 8px;border:1px solid #30283E;border-radius:9px;background:#100D17}
#w .table-tools label{display:flex;flex-direction:column;gap:2px;min-width:0;color:#A69DB4;font:650 10px/1.2 var(--font-ui),sans-serif}
#w .table-tools label:first-child{flex:1 1 190px}
#w .table-tools input,#w .table-tools select{height:27px;min-width:0;padding:4px 7px;border:1px solid #493653;border-radius:6px;background:#0E0B14;color:#F5F1FA;font:500 11px var(--font-ui),sans-serif}
#w .table-tools select{width:100%;max-width:none}
#w .table-tools label:not(:first-child){flex:1 1 125px}
#w #detailCount{margin:0 0 6px auto;color:#A69DB4;font:500 10px var(--font-ui),sans-serif;white-space:nowrap}
#w .table-sort{padding:0!important;border:0!important;background:transparent!important;color:inherit!important;font:inherit!important;cursor:pointer}
#w .table-sort:hover{color:#D5A9FF!important;text-decoration:underline;text-underline-offset:3px}
#w .tf th:nth-child(6),#w .tf th:nth-child(7),#w .tf th:nth-child(8),#w .tf th:nth-child(9){text-align:right}
#w .tf td:nth-child(4),#w .tf td:nth-child(5){text-align:left}
#w .sc{overscroll-behavior:contain}
@media(max-width:760px){
  #w .table-tools{gap:5px;padding:6px}
  #w .table-tools label:first-child{flex-basis:100%}
  #w .table-tools label:not(:first-child){flex:1 1 42%}
  #w #detailCount{flex:1 1 100%;margin:2px 0 0;text-align:right}
}


/* Controles de cartera en una sola línea también en pantallas de notebook. */
@media(min-width:761px){
  #w #p1>.ctl{
    flex-wrap:nowrap;gap:clamp(3px,.32vw,6px);padding:5px 6px;
  }
  #w #p1>.ctl .it{
    flex:0 1 auto;min-width:0;gap:4px;white-space:nowrap;
    font-size:clamp(10px,.72vw,12px);
  }
  #w #p1>.ctl .S input[type=range],
  #w #p1>.ctl .Q input[type=range],
  #w #p1>.ctl .B input[type=range]{
    flex:1 1 auto;width:clamp(40px,5.2vw,88px);min-width:38px;
  }
  #w #p1>.ctl .S input[type=number],
  #w #p1>.ctl .Q input[type=number],
  #w #p1>.ctl .B input[type=number]{
    flex:0 0 auto;width:clamp(35px,2.8vw,44px);padding:4px 3px;
    font-size:clamp(10px,.7vw,11px);text-align:center;
  }
  #w #p1>.ctl button{
    flex:0 0 auto;padding:5px clamp(5px,.42vw,8px);
    font-size:clamp(10px,.72vw,11.5px);white-space:nowrap;
  }
}
@media(min-width:761px) and (max-width:980px){
  #w #p1>.ctl{gap:3px;padding-inline:4px}
  #w #p1>.ctl .it{gap:3px;font-size:10px}
  #w #p1>.ctl .S input[type=range],
  #w #p1>.ctl .Q input[type=range],
  #w #p1>.ctl .B input[type=range]{width:38px;min-width:34px}
  #w #p1>.ctl .S input[type=number],
  #w #p1>.ctl .Q input[type=number],
  #w #p1>.ctl .B input[type=number]{width:34px;font-size:10px}
  #w #p1>.ctl button{padding:4px 3px;font-size:10px}
}

/* Comparativa: usar todo el alto real del área de trabajo, sin depender de alturas intrínsecas. */
#w #p2{
  display:flex;flex-direction:column!important;
  height:100%!important;min-height:0!important;overflow:hidden!important;
}
#w #p2>.section-head,#w #p2>#cc{flex:0 0 auto!important}
#w #p2>.cmp{
  display:grid!important;
  grid-template-columns:minmax(340px,.92fr) minmax(0,1.35fr)!important;
  grid-template-rows:minmax(0,1fr)!important;
  flex:1 1 0!important;height:0!important;min-height:0!important;
  max-height:none!important;overflow:hidden!important;
}
#w #p2>.cmp>div{height:100%!important;min-height:0!important;overflow:hidden!important}
#w #p2>.cmp>div:last-child{
  display:grid!important;grid-template-columns:minmax(0,1fr)!important;
  grid-template-rows:auto minmax(0,1fr)!important;
  align-self:stretch!important;min-height:0!important;height:100%!important;
  overflow:hidden!important;
}
#w #p2 .chart-tools{grid-row:1;min-width:0;min-height:0}
#w #p2 .chart-wrap{
  grid-row:2;display:block!important;position:relative!important;
  width:100%!important;height:100%!important;min-height:0!important;
  max-height:none!important;flex:none!important;overflow:hidden!important;
}
#w #p2 #cch{
  display:block!important;width:100%!important;height:100%!important;
  min-height:0!important;max-height:none!important;flex:none!important;
}
@media(max-width:960px) and (min-width:761px){
  #w #p2>.cmp{grid-template-columns:minmax(0,.95fr) minmax(0,1.05fr)!important}
}
@media(max-width:760px){
  #w #p2{height:auto!important;min-height:calc(100vh - 120px)!important;overflow:visible!important}
  #w #p2>.cmp{
    grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:auto auto!important;
    flex:0 0 auto!important;height:auto!important;overflow:visible!important;
  }
  #w #p2>.cmp>div:last-child{height:470px!important;min-height:470px!important;grid-template-rows:auto minmax(0,1fr)!important}
  #w #p2 .chart-wrap{height:100%!important;min-height:0!important}
  #w #p2 #cch{height:100%!important;min-height:0!important}
}
#w #p6{height:100%;min-height:0;display:flex!important;flex-direction:column;overflow:hidden;padding:0;gap:3px}
#w #p6 .section-head{flex:0 0 auto;min-width:0;margin:0}
#w #p6 .section-head h1{margin:0}
#w #p6 .spx-card{flex:0 0 auto;display:flex;flex-direction:column;gap:6px;padding:8px 10px;border:1px solid #34243F;border-radius:9px;background:rgba(21,17,27,.72);box-shadow:0 4px 14px rgba(0,0,0,.12)}
#w #p6 .spx-intro{flex:0 0 auto;display:flex;align-items:center;min-width:0;margin:0;color:#E8E0EE;font-size:12px;line-height:1.25}
#w #p6 .spx-intro #spxSummary{font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#w #p6 .spx-error{flex:0 0 auto;margin:0;padding:2px 0;border:0;border-radius:0;color:#A2A2A0;background:transparent;font-size:11px}
#w #p6 .spx-error[hidden]{display:none!important}
#w #p6 .spx-controls{flex:0 0 auto;display:flex;align-items:center;gap:6px 10px;flex-wrap:wrap;min-width:0;margin:0}
#w #p6 .spx-date-controls{display:flex;align-items:center;gap:7px;flex:0 0 auto}
#w #p6 .spx-date-controls label{display:flex;align-items:center;gap:4px;color:#BEB5CA;font-size:11.5px;font-weight:650;white-space:nowrap}
#w #p6 .spx-date-controls .date-text{width:92px;min-width:92px;flex:0 0 92px;padding:4px 6px;font-size:11px}
#w #p6 .spx-date-controls .calendar-button{width:22px;height:22px;flex-basis:22px}
#w #p6 #spxRangeControls{display:flex;align-items:center;justify-content:flex-start;flex:1 1 380px;gap:4px;min-width:0;overflow:hidden;white-space:nowrap}
#w #p6 #spxRangeControls button{flex:0 1 auto;min-width:24px;height:26px;padding:4px 6px;border:1px solid #493653;border-radius:6px;background:#171321;color:#D6CDDF;font:650 10.5px/1.1 var(--font-ui),sans-serif;white-space:nowrap}
#w #p6 #spxRangeControls button:hover,#w #p6 #spxRangeControls button.active{border-color:#A100FF;background:#A100FF;color:#FFF}
#w #p6 .spx-signals{display:flex;align-items:center;gap:6px;flex:0 1 auto;flex-wrap:wrap;min-width:0}
#w #p6 .spx-signals label{display:inline-flex;align-items:center;gap:4px;color:#D6CDDF;font-size:11.5px;white-space:nowrap}
#w #p6 .spx-signals input,#w #p6 .spx-signals select{height:26px;min-width:0;padding:3px 6px;border:1px solid #493653;border-radius:5px;background:#15111B;color:#F0EAF5;font:600 11px var(--font-ui),sans-serif}
#w #p6 .spx-signals input[type=number]{width:58px;min-width:58px;font-variant-numeric:tabular-nums}
#w #p6 .spx-signals #spxSellThreshold{width:72px;min-width:72px}
#w #p6 .spx-signals select{width:max-content;min-width:max-content;max-width:100%;flex:0 0 auto}
#w #p6 .spx-signals button{height:26px;padding:4px 8px;border:1px solid #493653;border-radius:6px;background:#15111B;color:#C9C0D3;font:600 11.5px var(--font-ui),sans-serif;cursor:pointer;white-space:nowrap}
#w #p6 .spx-signals button.on,#w #p6 .spx-signals button.dirty{border-color:#A100FF;background:#321647;color:#FFF}
#w #p6 .spx-signals button:disabled{opacity:.52;cursor:default}
#w #p6 .spx-signals #spxRollingN{width:60px;min-width:60px}
#w #p6 .spx-fixed-setting{height:26px;display:inline-flex;align-items:center;padding:0 8px;border:1px solid #493653;border-radius:5px;background:#15111B;color:#D6CDDF;font:600 11px var(--font-ui),sans-serif;white-space:nowrap}
#w #p6 #spxCombined{flex:1 1 0%;width:100%;max-width:100%;min-width:0;margin:0;height:100%;min-height:0}
@media(max-height:730px) and (min-width:761px){#w #p6{gap:3px}#w #p6 .spx-controls{gap:3px 7px}#w #p6 .spx-intro{font-size:12px}#w #p6 .spx-revision{font-size:10px}}
@media(max-width:760px){
 #w #p6{height:auto;min-height:calc(100vh - 120px);overflow:visible;padding:0}
 #w #p6 .section-head{display:block}
 #w #p6 .spx-card{padding:7px}
 #w #p6 .spx-intro{display:block;white-space:normal}
 #w #p6 .spx-intro #spxSummary{white-space:normal}
 #w #p6 .spx-controls{align-items:flex-start;flex-wrap:wrap}
 #w #p6 .spx-date-controls{width:100%;justify-content:flex-start;flex-wrap:wrap}
 #w #p6 #spxRangeControls{flex:1 1 100%;justify-content:flex-start;gap:3px;overflow-x:auto}
 #w #p6 .spx-signals{width:100%;justify-content:flex-start}
 #w #p6 #spxUpdated{margin-left:auto}
 #w #p6 #spxCombined{width:100%;margin:0;height:clamp(260px,48dvh,480px);min-height:260px;flex:1 0 auto}
}
@media(max-width:460px){
 #w #p6 .spx-date-controls{gap:4px}
 #w #p6 .spx-date-controls .date-text{width:88px;min-width:88px;flex-basis:88px}
 #w #p6 #spxRangeControls{gap:2px}
 #w #p6 #spxRangeControls button{min-width:21px;padding:3px 3px;font-size:10px}
}

/* Metodología: cuatro módulos legibles en una sola pantalla. */
#w #p3{display:flex!important;flex-direction:column;gap:7px;min-height:0;height:100%;overflow:hidden!important;padding-bottom:0}
#w #p3 .method-head{display:flex;flex:0 0 auto;flex-direction:row;align-items:baseline;justify-content:space-between;gap:12px;min-height:0;margin:0 0 5px}
#w #p3 .method-head h1{margin:0;white-space:nowrap}
#w #p3 .method-head .sub{max-width:76%;margin:0;text-align:right;font-size:12px;line-height:1.3}
#w #p3 .method-grid{display:grid!important;flex:1 1 auto;min-height:0;height:auto!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-template-rows:repeat(2,minmax(0,1fr))!important;align-content:stretch;gap:9px;overflow:hidden;padding:0!important}
#w #p3 .mt{min-width:0;min-height:0;overflow:hidden!important;padding:11px 13px!important;font:12.5px/1.34 var(--font-ui),sans-serif}
#w #p3 .mt h4{margin:0 0 7px;font-size:11.5px;line-height:1.25;letter-spacing:.075em}
#w #p3 .mt p{margin:0 0 6px;line-height:1.34}
#w #p3 .mt ul{display:grid;gap:4px;margin:0;padding:0 0 0 16px}
#w #p3 .mt li{margin:0;line-height:1.32}
#w #p3 .mt table{width:100%;table-layout:auto;margin:0 0 6px}
#w #p3 .mt th,#w #p3 .mt td{padding:3px 5px!important;font-size:10.5px!important;line-height:1.22}
#w #p3 .method-sources td{overflow-wrap:anywhere}
#w #p3 .method-exposure #kp td:first-child{width:66%}
#w #p3 .method-exposure #kp td:last-child{text-align:right;white-space:nowrap}
#w #p3 .method-note{margin:5px 0 0;color:#A69DB4;font-size:10.5px;line-height:1.3}
#w #p3 .method-quality ul+ul{margin-top:5px;padding-top:5px;border-top:1px solid rgba(166,157,180,.2)}
/* Bloquear cualquier desplazamiento mientras se muestra la bienvenida. */
html:has(#w.app-preparing),body:has(#w.app-preparing),
html:has(#w .fin-splash:not(.is-hidden)),body:has(#w .fin-splash:not(.is-hidden)){
 height:100%!important;min-height:0!important;overflow:hidden!important;overscroll-behavior:none!important
}
#w.app-preparing{height:100vh!important;min-height:0!important;overflow:hidden!important}
#w .fin-splash{overflow:hidden!important;overscroll-behavior:none!important;touch-action:none}
@media(max-height:850px) and (min-width:761px){
 #w #p3{gap:5px}
 #w #p3 .method-head{margin-bottom:2px}
 #w #p3 .method-head h1{font-size:27px}
 #w #p3 .method-head .sub{font-size:11px}
 #w #p3 .method-grid{gap:7px}
 #w #p3 .mt{padding:8px 10px!important;font-size:11.5px;line-height:1.28}
 #w #p3 .mt h4{margin-bottom:5px;font-size:11px}
 #w #p3 .mt ul{gap:3px}
 #w #p3 .mt li{line-height:1.27}
 #w #p3 .mt th,#w #p3 .mt td{padding:2px 4px!important;font-size:10px!important}
}
@media(max-height:650px) and (min-width:761px){
 #w #p3 .method-head .sub{display:none}
 #w #p3 .mt{padding:6px 8px!important;font-size:10.5px;line-height:1.22}
 #w #p3 .mt li{line-height:1.2}
}
@media(max-width:760px){
 #w #p3{height:100%;overflow-y:auto!important;overscroll-behavior:contain}
 #w #p3 .method-head{flex-wrap:wrap;align-items:flex-start}
 #w #p3 .method-head .sub{max-width:100%;text-align:left}
 #w #p3 .method-grid{flex:0 0 auto;height:auto!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:auto!important;overflow:visible;padding-bottom:8px!important}
 #w #p3 .mt{overflow:visible!important}
}

/* Metodología: cuatro módulos compactos, sin solapamiento y adaptables. */
#w #p3{display:flex!important;flex-direction:column;gap:6px;min-height:0;height:100%;overflow:hidden!important;padding:0 2px 0 0}
#w #p3 .method-head{display:flex;flex:0 0 auto;align-items:baseline;justify-content:space-between;gap:12px;min-height:0;margin:0 0 2px}
#w #p3 .method-head h1{margin:0;white-space:nowrap;font-size:clamp(22px,1.9vw,28px)}
#w #p3 .method-head .sub{max-width:78%;margin:0;text-align:right;font-size:11px;line-height:1.25}
#w #p3 .method-grid{display:grid!important;flex:1 1 auto;min-height:0;height:auto!important;grid-template-columns:repeat(2,minmax(0,1fr))!important;grid-template-rows:repeat(2,minmax(0,1fr))!important;align-content:stretch;gap:8px;overflow:hidden;padding:0!important}
#w #p3 .mt{box-sizing:border-box;min-width:0;min-height:0;overflow:hidden!important;padding:9px 11px!important;font:11.5px/1.3 var(--font-ui),sans-serif}
#w #p3 .mt h4{margin:0 0 5px;font-size:11px;line-height:1.2;letter-spacing:.07em}
#w #p3 .mt p{margin:0 0 4px;line-height:1.26}
#w #p3 .mt ul{display:grid;gap:2px;margin:0;padding:0 0 0 14px}
#w #p3 .mt li{margin:0;line-height:1.25;overflow-wrap:anywhere}
#w #p3 .mt table{width:100%;table-layout:fixed;margin:0 0 4px;border-collapse:collapse}
#w #p3 .mt th,#w #p3 .mt td{padding:2px 4px!important;font-size:10px!important;line-height:1.18;vertical-align:top}
#w #p3 .method-sources td{overflow-wrap:anywhere}
#w #p3 .method-sources td:nth-child(1){width:25%}
#w #p3 .method-sources td:nth-child(2){width:27%;font-variant-numeric:tabular-nums}
#w #p3 .method-sources td:nth-child(3){width:48%}
#w #p3 .method-exposure #kp td:first-child{width:65%}
#w #p3 .method-exposure #kp td:last-child{text-align:right;white-space:nowrap}
#w #p3 .method-note{margin:3px 0 0;color:#A69DB4;font-size:10px;line-height:1.2}
#w #p3 .method-quality ul+ul{margin-top:4px;padding-top:4px;border-top:1px solid rgba(166,157,180,.2)}
@media(max-height:850px) and (min-width:761px){
 #w #p3{gap:4px}
 #w #p3 .method-head .sub{font-size:10px}
 #w #p3 .method-grid{gap:6px}
 #w #p3 .mt{padding:7px 9px!important;font-size:10.8px;line-height:1.24}
 #w #p3 .mt h4{margin-bottom:4px;font-size:10.5px}
 #w #p3 .mt li{line-height:1.2}
 #w #p3 .mt th,#w #p3 .mt td{padding:1px 3px!important;font-size:10px!important}
}
@media(max-height:650px) and (min-width:761px){
 #w #p3 .method-head .sub{display:none}
 #w #p3 .mt{padding:5px 7px!important;font-size:10px;line-height:1.18}
 #w #p3 .mt li{line-height:1.16}
 #w #p3 .method-note{font-size:10px}
}
@media(max-width:760px){
 #w #p3{height:auto!important;min-height:calc(100vh - 120px);overflow:visible!important}
 #w #p3 .method-head{flex-wrap:wrap;align-items:flex-start}
 #w #p3 .method-head .sub{max-width:100%;text-align:left}
 #w #p3 .method-grid{flex:0 0 auto;height:auto!important;grid-template-columns:minmax(0,1fr)!important;grid-template-rows:auto!important;overflow:visible;padding-bottom:8px!important}
 #w #p3 .mt{overflow:visible!important}
 #w #p3 .method-sources table{table-layout:auto}
 #w #p3 .method-sources td{overflow-wrap:anywhere}
}

/* Ayuda contextual: modal superpuesto con cuatro secciones de altura flexible. */
#w .pages{position:relative}
.screen-help-button{
 position:absolute;top:7px;right:10px;z-index:140;
 display:grid;place-items:center;width:32px;height:32px;
 border:1px solid #62447C;border-radius:50%;
 background:rgba(21,17,30,.94);color:#E7C9FF;
 font:700 17px/1 Inter,ui-sans-serif,system-ui,sans-serif;
 cursor:pointer;box-shadow:0 3px 12px rgba(0,0,0,.24);
}
.screen-help-button:hover{border-color:#C58AFF;background:#271A35;color:#FFF}
.screen-help-button:focus-visible{outline:2px solid #C58AFF;outline-offset:3px}
.screen-help-tooltip{
 position:absolute;top:calc(100% + 8px);right:0;z-index:150;
 width:max-content;max-width:min(260px,80vw);padding:7px 10px;
 border:1px solid #493653;border-radius:7px;background:#15111E;
 color:#F5F1FA;font:500 11px/1.3 Inter,ui-sans-serif,system-ui,sans-serif;
 white-space:normal;text-align:right;box-shadow:0 6px 20px rgba(0,0,0,.3);
 opacity:0;visibility:hidden;pointer-events:none;transform:translateY(-3px);
 transition:opacity .14s ease,transform .14s ease,visibility .14s ease;
}
.screen-help-button:hover .screen-help-tooltip,
.screen-help-button:focus-visible .screen-help-tooltip{
 opacity:1;visibility:visible;transform:translateY(0)
}
#w .section-head{padding-right:43px}
.screen-help-backdrop{
 position:fixed;inset:0;z-index:100000;display:grid;place-items:center;
 padding:clamp(10px,1.5vw,20px);background:rgba(5,3,9,.78);
 -webkit-backdrop-filter:blur(9px);backdrop-filter:blur(9px);
}
.screen-help-backdrop[hidden]{display:none!important}
.screen-help-dialog{
 box-sizing:border-box;position:relative;display:flex;flex-direction:column;
 width:min(1280px,calc(100vw - 32px));
 height:min(880px,calc(100dvh - 32px));min-width:0;min-height:0;overflow:hidden;
 padding:clamp(12px,1.2vw,19px);
 border:1px solid #493653;border-radius:15px;
 background:linear-gradient(145deg,#191421 0%,#0C0A11 100%);
 color:#F5F1FA;box-shadow:0 24px 90px rgba(0,0,0,.62);
}
.screen-help-header{
 display:flex;flex:0 0 auto;align-items:flex-start;justify-content:space-between;
 gap:18px;min-width:0;padding:0 47px 10px 0;
 border-bottom:1px solid rgba(197,138,255,.22);
}
.screen-help-heading{min-width:0}
.screen-help-kicker{
 display:block;margin:0 0 4px;color:#C58AFF;
 font:750 9px/1.25 Inter,ui-sans-serif,system-ui,sans-serif;letter-spacing:.18em;
}
.screen-help-header h2{
 margin:0;color:#FFF;font:650 clamp(19px,1.7vw,24px)/1.15 Inter,ui-sans-serif,system-ui,sans-serif;
 letter-spacing:-.025em;text-transform:none;
}
.screen-help-header p{
 margin:5px 0 0;color:#BFB4CC;
 font:400 clamp(11px,.85vw,12px)/1.3 Inter,ui-sans-serif,system-ui,sans-serif;
}
.screen-help-close{
 position:absolute;top:11px;right:12px;z-index:2;
 display:grid;place-items:center;width:32px;height:32px;padding:0;
 border:1px solid #62447C;border-radius:50%;background:#21192B;color:#FFF;
 font:400 24px/1 Inter,ui-sans-serif,system-ui,sans-serif;cursor:pointer;
}
.screen-help-close:hover{background:#A100FF;border-color:#C58AFF}
.screen-help-grid{
 display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:repeat(4,max-content);
 gap:clamp(4px,.55vh,7px);align-content:start;
 flex:1 1 auto;min-height:0;padding-top:clamp(8px,1vh,12px);overflow:visible;
}
.screen-help-card{
 display:grid;grid-template-columns:minmax(145px,190px) minmax(0,1fr);
 align-items:start;gap:clamp(12px,1.3vw,18px);
 min-width:0;min-height:0;overflow:visible;padding:9px clamp(10px,1.1vw,15px);
 border:1px solid #34283F;border-left:2px solid #754A91;border-radius:9px;
 background:rgba(24,19,31,.86);
}
.screen-help-card h3{
 align-self:start;margin:2px 0 0;color:#D5A9FF;
 font:750 clamp(12px,.95vw,13.5px)/1.28 Inter,ui-sans-serif,system-ui,sans-serif;
 letter-spacing:.025em;text-transform:none;
}
.screen-help-card-body{min-width:0;color:#DED7E6}
.screen-help-card-body p,
.screen-help-card-body li{
 margin:0;color:#DED7E6;
 font:400 clamp(12px,1vw,13.5px)/1.38 Inter,ui-sans-serif,system-ui,sans-serif;
 overflow-wrap:anywhere;
}
.screen-help-card-body p{margin-top:5px}
.screen-help-card-body p:first-child{margin-top:0}
.screen-help-card-body ul{display:grid;gap:2px;margin:0;padding:0 0 0 16px}
.screen-help-card-body li{padding-left:1px}
.screen-help-card-body li::marker{color:#A98BC4}
.screen-help-card-body b{color:#FFF;font-weight:750}
.screen-help-card-body a{color:#D5A9FF;text-decoration:none;border-bottom:1px solid rgba(213,169,255,.35)}
.screen-help-card-body a:hover{color:#FFF;border-color:#FFF}
@media(max-height:780px) and (min-width:761px){
 .screen-help-dialog{height:calc(100dvh - 24px);padding:10px 12px}
 .screen-help-header{padding-bottom:7px}
 .screen-help-header h2{font-size:19px}
 .screen-help-header p{font-size:10.5px}
 .screen-help-grid{gap:5px;padding-top:7px}
 .screen-help-card{padding:7px 10px;gap:12px}
 .screen-help-card h3{font-size:10.8px}
   .screen-help-card-body p,.screen-help-card-body li{font-size:12px;line-height:1.3}
 .screen-help-card-body ul{gap:3px}
}
@media(max-width:760px){
 .screen-help-dialog{
  width:calc(100vw - 20px);height:calc(100dvh - 20px);padding:11px;
  overflow-x:hidden;overflow-y:auto;overscroll-behavior:contain;border-radius:12px;
 }
 .screen-help-header{padding-bottom:8px}
 .screen-help-header h2{font-size:17px}
 .screen-help-header p{font-size:10px}
 .screen-help-grid{grid-template-columns:minmax(0,1fr);grid-template-rows:none;flex:0 0 auto;gap:7px;padding-top:8px;overflow:visible}
 .screen-help-card{grid-template-columns:minmax(0,1fr);gap:4px;padding:8px}
 .screen-help-card h3{font-size:10px;margin:0}
 .screen-help-card-body p,.screen-help-card-body li{font-size:10px;line-height:1.3}
}
@media(prefers-reduced-motion:reduce){.screen-help-tooltip{transition:none}}
/* Comparativa: barra de control, gráfico héroe y panel lateral en una sola pantalla. */
#w .pages{container-type:size;container-name:workspace}
#w #p2{
  display:grid;
  grid-template-rows:auto auto minmax(0,1fr)!important;
  gap:clamp(6px,.7vmin,11px)!important;
  width:100%;height:100%!important;max-height:100dvh;min-height:0!important;
  overflow:hidden!important;padding:0!important;
}
#w #p2 .cmp-toolbar{
  display:grid!important;grid-template-columns:minmax(0,1fr)!important;
  grid-template-rows:auto!important;gap:clamp(4px,.45vmin,7px)!important;
  flex:0 0 auto!important;min-width:0;padding:clamp(6px,.62vmin,9px) clamp(8px,.8vw,13px)!important;
  border:1px solid #30283E!important;border-radius:clamp(7px,.7vw,11px)!important;
  background:#100D17!important;box-shadow:none!important;
}
#w #p2 .cmp-toolbar-row{
  display:flex;align-items:center;gap:5px clamp(7px,.8vw,13px);
  flex-wrap:wrap;min-width:0;
}
#w #p2 .cmp-toolbar-series{
  padding:0 0 clamp(4px,.45vmin,7px);
  border-bottom:1px solid rgba(197,138,255,.16);
}
#w #p2 .cmp-toolbar-label{
  flex:0 0 auto;color:#C8B4D9;font-size:clamp(10px,.62vw,10px);
  font-weight:750;letter-spacing:.12em;text-transform:uppercase;
}
#w #p2 #chips{display:flex;align-items:center;gap:5px;flex-wrap:wrap;min-width:0}
#w #p2 #chips .chip{
  display:inline-flex;align-items:center;gap:5px;margin:0!important;
  padding:4px clamp(6px,.55vw,9px)!important;border:1px solid #51465B;
  border-radius:6px;background:#171320;font-size:clamp(10px,.68vw,11px);
  font-weight:650;line-height:1.15;transition:background .14s,border-color .14s;
}
#w #p2 #chips .chip:has(input:checked){background:#24172F;border-color:#BE82FF}
#w #p2 #chips .chip input{width:12px;height:12px;margin:0;accent-color:#BE82FF}
#w #p2 .cmp-toolbar .it{
  display:inline-flex;align-items:center;gap:5px;margin:0;color:#DDD6E5;
  font-size:clamp(10px,.68vw,11px);white-space:nowrap;
}
#w #p2 .cmp-toolbar select{
  min-width:55px;height:27px;padding:3px 7px;border:1px solid #51465B;
  border-radius:6px;background:#0E0B14!important;color:#F5F1FA!important;
  font-size:clamp(10px,.68vw,11px);
}
#w #p2 .cmp-toolbar #cx{min-width:120px;max-width:min(26vw,250px)}
#w #p2 .cmp-toolbar .cmp-delta{gap:4px}
#w #p2 .cmp-toolbar .cmp-delta select{min-width:72px;max-width:120px}
#w #p2 .cmp-toolbar .cmp-log{gap:5px}
#w #p2 .cmp-toolbar .cmp-log input{width:13px;height:13px;margin:0;accent-color:#BE82FF}
#w #p2 .cmp-actions{display:flex;align-items:center;gap:5px;margin-left:auto}
#w #p2 .cmp-actions button{
  min-height:27px;padding:4px 8px!important;border-radius:6px!important;
  font-size:clamp(10px,.66vw,10.5px)!important;
}
#w #p2 .cmp-actions #ce{border-color:#8A5BA7;color:#F0E4FA;background:#21162B!important}
#w #p2 .cmp-actions #cp,#w #p2 .cmp-actions #cv{background:#171320!important;border-color:#51465B}
#w #p2>.cmp{
  display:grid!important;
  grid-template-columns:minmax(0,1fr) clamp(278px,26cqw,420px)!important;
  grid-template-rows:minmax(0,1fr)!important;
  gap:clamp(8px,.9vw,16px)!important;
  flex:1 1 0!important;width:100%;height:auto!important;min-width:0;min-height:0!important;align-self:stretch;
  max-height:none!important;overflow:hidden!important;margin:0!important;
  container-type:size;container-name:cmpstage;
}
#w #p2>.cmp>div{height:100%!important;min-width:0!important;min-height:0!important;overflow:hidden!important}
#w #p2 .chart-panel{
  grid-column:1;grid-row:1;position:relative!important;inset:auto!important;z-index:1!important;
  display:flex!important;flex-direction:column!important;width:auto!important;height:100%!important;
  min-width:0!important;min-height:0!important;padding:clamp(7px,.72vmin,12px)!important;
  border:1px solid rgba(197,138,255,.18)!important;
  border-radius:clamp(8px,.75vw,13px)!important;overflow:hidden!important;
  background:#0D0B13!important;box-shadow:none!important;
  container-type:inline-size;container-name:cmpchart;
}
#w #p2 .cmp-chart-head{
  display:flex;align-items:baseline;justify-content:space-between;gap:7px;
  flex:0 0 auto;min-width:0;padding:0 2px clamp(5px,.5vmin,8px);
  border-bottom:1px solid rgba(197,138,255,.14);
}
#w #p2 .cmp-chart-head strong{color:#F5F1FA;font-size:clamp(12px,.42vw,18px);font-weight:700}
#w #p2 .cmp-chart-head span{color:#BDB5C8;font-size:clamp(10px,.32vw,13px)}
#w #p2 .chart-panel .chart-tools{
  display:grid;grid-template-columns:auto minmax(0,1fr);align-items:center;
  gap:5px clamp(6px,.7vw,12px);flex:0 0 auto;padding:clamp(5px,.5vmin,8px) 1px;
  min-width:0;
}
#w #p2 .chart-panel .date-controls{display:flex;align-items:center;gap:7px;flex-wrap:wrap;min-width:0}
#w #p2 .chart-panel .date-controls label{font-size:clamp(10px,.62vw,10px)}
#w #p2 .chart-panel .date-controls .date-text{width:72px;min-width:72px;padding:3px 5px;font-size:10px}
#w #p2 .chart-panel .calendar-button{width:22px;height:22px;flex-basis:22px}
#w #p2 .chart-panel .range-controls{
  display:flex;align-items:center;justify-content:flex-end;gap:3px;
  flex-wrap:wrap;min-width:0;overflow:visible;padding:0;white-space:normal;
}
#w #p2 .chart-panel .range-controls button{
  min-width:29px;padding:4px 5px;border-radius:5px;font-size:clamp(10px,.59vw,10px);
}
#w #p2 .chart-panel .chart-wrap{
  position:relative;display:block;flex:1 1 0;width:100%;height:0;
  min-width:0;min-height:0;overflow:hidden;
}
#w #p2 .chart-panel #cch{
  display:block;width:100%;height:100%;min-width:0;min-height:0;flex:1 1 auto;
}
#w #p2 .stats-overlay{
  grid-column:2;grid-row:1;position:relative!important;inset:auto!important;z-index:1!important;
  display:flex!important;flex-direction:column!important;gap:clamp(5px,.55vmin,9px);
  width:auto!important;max-width:none!important;min-width:0!important;height:100%!important;
  max-height:none!important;min-height:0!important;overflow:hidden!important;
  margin:0!important;padding:clamp(7px,.72vmin,12px)!important;align-self:stretch!important;
  border:1px solid rgba(197,138,255,.18)!important;
  border-radius:clamp(8px,.75vw,13px)!important;background:#100D17!important;
  box-shadow:none!important;
}
#w #p2 .stats-overlay .cmp-panel-head{
  display:flex!important;align-items:baseline;gap:6px;flex-wrap:wrap;
  margin:0!important;padding:0 0 5px!important;border-bottom:1px solid rgba(197,138,255,.14);
}
#w #p2 .stats-overlay .cmp-panel-head h2{
  margin:0!important;color:#F5F1FA!important;font-size:clamp(10px,.35vw,14px)!important;
  letter-spacing:.1em!important;
}
#w #p2 .stats-overlay #cs{
  color:#C9C1D2;font-size:clamp(10px,.34vw,12px)!important;line-height:1.25;
}
#w #p2 .stats-overlay #cf{
  flex:0 0 auto;margin:0!important;color:#BDB5C8!important;
  font-size:clamp(10px,.34vw,12px)!important;line-height:1.23!important;
}
#w #p2 .stats-overlay #cf .rebalance-note{color:#C8B4D9!important}
#w #p2 .stats-overlay #ct{
  flex:0 0 auto;width:100%;table-layout:fixed;border-collapse:collapse;
  background:transparent;
}
#w #p2 .stats-overlay #ct th{
  padding:4px 2px!important;color:#BDB5C8;background:rgba(255,255,255,.025);
  font-size:clamp(10px,.34vw,13px)!important;letter-spacing:.015em;text-align:right;
  white-space:nowrap;
}
#w #p2 .stats-overlay #ct th:first-child,#w #p2 .stats-overlay #ct td:first-child{width:28%;text-align:left}
#w #p2 .stats-overlay #ct th:nth-child(2),#w #p2 .stats-overlay #ct td:nth-child(2){width:18%}
#w #p2 .stats-overlay #ct th:nth-child(3),#w #p2 .stats-overlay #ct td:nth-child(3){width:18%}
#w #p2 .stats-overlay #ct th:nth-child(4),#w #p2 .stats-overlay #ct td:nth-child(4){width:18%}
#w #p2 .stats-overlay #ct th:nth-child(5),#w #p2 .stats-overlay #ct td:nth-child(5){width:18%}
#w #p2 .stats-overlay #ct td{
  padding:4px 2px!important;color:#E8E2ED;border-bottom:1px solid rgba(197,138,255,.10);
  font-size:clamp(10px,.43vw,17px)!important;line-height:1.15!important;
  font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap;
}
#w #p2 .stats-overlay #ct td:first-child{
  text-align:left;font-weight:650;overflow:hidden;text-overflow:ellipsis;
}
#w #p2 .stats-overlay #ct .series-name{color:#E8E2ED}
#w #p2 .stats-overlay #ct th.metric-highlight,#w #p2 .stats-overlay #ct td.metric-highlight{color:#FFFFFF;font-weight:800}
#w #p2 .stats-overlay #ct td.metric-cell{border-radius:3px}
#w #p2 .stats-overlay #ct td.metric-rank-0{background:rgba(255,102,150,.15)}
#w #p2 .stats-overlay #ct td.metric-rank-1{background:rgba(255,102,150,.08)}
#w #p2 .stats-overlay #ct td.metric-rank-2{background:rgba(255,255,255,.025)}
#w #p2 .stats-overlay #ct td.metric-rank-3{background:rgba(85,214,165,.08)}
#w #p2 .stats-overlay #ct td.metric-rank-4{background:rgba(85,214,165,.15)}
#w #p2 .stats-overlay #ct tr.delta-row td{
  border-top:1px solid rgba(197,138,255,.36);padding-top:7px!important;
  color:#FFFFFF;font-weight:750;
}
#w #p2 .stats-overlay #ct tr.delta-row td:first-child{white-space:nowrap!important;overflow:hidden;text-overflow:clip;font-size:clamp(10px,.34vw,13px)!important;letter-spacing:-.015em}
#w #p2 .opt-weights-overlay{
  position:relative!important;inset:auto!important;z-index:auto!important;
  display:flex;flex:1 1 0;flex-direction:column;gap:5px;width:100%;min-height:0;max-height:none;overflow:hidden;
  margin:0;padding:5px 0 0;border:0;border-top:1px solid rgba(197,138,255,.14);
  border-radius:0;background:transparent;box-shadow:none;backdrop-filter:none;
  color:#E8E2ED;font:clamp(10px,.35vw,13px)/1.25 Inter,ui-sans-serif,system-ui,sans-serif;
}
#w #p2 .opt-weights-overlay[hidden]{display:none!important}
#w #p2 .opt-w-title{
  display:flex;align-items:baseline;justify-content:space-between;gap:6px;
  margin:0;color:#F5F1FA;font-size:clamp(10px,.34vw,13px);
}
#w #p2 .opt-w-title span{color:#BDB5C8;font-size:clamp(10px,.3vw,11px)}
#w #p2 .opt-w-layout{
  display:flex;align-items:center;justify-content:center;flex:1 1 auto;
  flex:1 1 0;height:100%;width:100%;min-width:0;min-height:0;
}
#w #p2 #optWeightDonut{
  display:block;position:relative;top:0;align-self:stretch;width:100%;height:100%!important;min-width:0;min-height:0;
  margin:0 auto;transform:none;
}
#w #p2 #opt{display:none!important}
#w #p2 .chart-panel .range-controls button.active{border-color:#BE82FF;background:#BE82FF;color:#100D17}
#w #p2 .chart-panel .range-controls button:focus-visible,
#w #p2 .cmp-toolbar button:focus-visible,
#w #p2 .cmp-toolbar select:focus-visible{outline:2px solid #BE82FF;outline-offset:2px}
#w #p2 .cmp-toolbar .it,#w #p2 .cmp-chart-head span,#w #p2 .stats-overlay #cs,
#w #p2 .stats-overlay #cf,#w #p2 .stats-overlay #ct td,#w #p2 .opt-w-item{font-variant-numeric:tabular-nums}
@container cmpchart (max-width:720px){
  #w #p2 .chart-panel .chart-tools{grid-template-columns:minmax(0,1fr)}
  #w #p2 .chart-panel .date-controls{justify-content:flex-start}
  #w #p2 .chart-panel .range-controls{justify-content:flex-start}
}
@container cmpstage (max-height:440px){
  #w #p2 .stats-overlay{gap:4px!important;padding:6px!important}
  #w #p2 .stats-overlay #ct th,#w #p2 .stats-overlay #ct td{padding:2px 1px!important}
  #w #p2 .opt-weights-overlay{gap:3px}
  #w #p2 .opt-w-grid{row-gap:3px}
  #w #p2 .chart-panel{padding:6px!important}
}
@container workspace (max-width:900px) and (min-width:761px){
  #w #p2{display:grid!important;grid-template-rows:auto auto minmax(0,1fr)!important;height:100%!important;min-height:0!important;overflow:hidden!important}
  #w #p2>.cmp{display:grid!important;grid-template-columns:minmax(0,1fr) minmax(238px,32cqw)!important;grid-template-rows:minmax(0,1fr)!important;gap:6px!important;flex:1 1 0!important;height:auto!important;min-height:0!important;overflow:hidden!important}
  #w #p2 .chart-panel{grid-column:1;grid-row:1;order:0;height:100%!important;min-height:0!important}
  #w #p2 .stats-overlay{grid-column:2;grid-row:1;order:0;height:100%!important;min-height:0!important;overflow:hidden!important;padding:5px!important;gap:3px!important}
}
@container workspace (max-height:560px) and (min-width:761px){
  #w #p2{display:grid!important;grid-template-rows:auto auto minmax(0,1fr)!important;height:100%!important;min-height:0!important;overflow:hidden!important}
  #w #p2>.cmp{display:grid!important;grid-template-columns:minmax(0,1fr) minmax(238px,32cqw)!important;grid-template-rows:minmax(0,1fr)!important;gap:6px!important;flex:1 1 0!important;height:auto!important;min-height:0!important;overflow:hidden!important}
  #w #p2 .chart-panel{grid-column:1;grid-row:1;order:0;height:100%!important;min-height:0!important;padding:5px!important}
  #w #p2 .stats-overlay{grid-column:2;grid-row:1;order:0;height:100%!important;min-height:0!important;overflow:hidden!important;padding:5px!important;gap:3px!important}
  #w #p2 .stats-overlay .cmp-panel-head{padding-bottom:3px!important}
  #w #p2 .stats-overlay #ct th{padding:2px 1px!important;font-size:10px!important}
  #w #p2 .stats-overlay #ct td{padding:2px 1px!important;font-size:10px!important}
  #w #p2 .stats-overlay #cs,#w #p2 .stats-overlay #cf{font-size:10px!important}
  #w #p2 .opt-weights-overlay{min-height:88px!important;gap:2px!important}
  #w #p2 .opt-w-layout{min-height:64px!important}
  #w #p2 #optWeightDonut{min-height:64px!important}
}
@media(prefers-reduced-motion:reduce){
  #w #p2 *,#w #p2 *::before,#w #p2 *::after{scroll-behavior:auto!important;animation:none!important;transition:none!important}
}


/* Cartera: Consolidado y Ponderación comparten el ancho en partes iguales. */
#w #p1>.gr{grid-template-columns:minmax(0,1fr) minmax(0,1fr)!important;gap:8px}
#w #p1>.gr>div{min-width:0;overflow:visible}
#w #p1>.gr>div:nth-child(2){overflow:visible}
#w #p1 #g2{width:100%;min-width:0;max-width:100%;overflow:visible}
#w #p1 #g3{width:100%;min-width:0;max-width:100%;overflow:visible}
@media(max-width:760px){#w #p1>.gr{grid-template-columns:1fr!important}#w #p1>.gr>div{min-height:340px}}

/* Cartera: controles gemelos y tabla con mayor jerarquía visual. */



#w #p1>.section-head,#w #p1>.ctl{flex:0 0 auto}
#w #p1>.gr{flex:3 1 0!important;height:0!important;min-height:0!important;margin-top:6px}
#w #p1>.gr>div{display:flex;flex-direction:column;min-width:0;min-height:0}
#w #p1 .gr>div>div[id^="g"]{flex:1 1 0;height:0!important;min-height:0!important;width:100%}
#w #p1>.sc{flex:2 1 0!important;height:0!important;min-height:0;max-height:none;overflow:auto}
#w #p1 .tf thead tr:first-child th{position:sticky;top:0;z-index:4;padding:3px 5px!important;text-align:left!important;background:#20172A}
#w #p1 .table-index-head{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;white-space:nowrap;text-align:center}
#w #p1 .table-index-head>span{font-weight:750;line-height:1.15}
#w #p1 .table-index-head button{width:100%;max-width:52px;padding:3px 2px;border:1px solid #BDBDBD;border-radius:5px;background:#FFFFFF!important;color:#542078!important;font:650 9px/1.1 var(--font-ui),sans-serif;cursor:pointer}
#w #p1 .table-index-head button:hover:not(:disabled){border-color:#A100FF;background:#F7F0FC!important}
#w #p1 .table-index-head button:disabled{opacity:.38;cursor:not-allowed}
#w #p1>.sc{flex:2 1 0!important;height:0!important;min-height:0;max-height:none;overflow:auto}
#w .weight-head-side{flex:0 0 224px;width:224px}
#w .positions-control{display:grid;grid-template-columns:72px 56px minmax(78px,1fr);align-items:center;gap:6px;width:100%;min-width:0}
#w .weight-head-side .coverage-control{display:grid;grid-template-columns:72px 56px minmax(78px,1fr);align-items:center;gap:6px;width:100%;min-width:0}
#w .positions-control,#w .weight-head-side .coverage-control{height:25px;min-height:25px;box-sizing:border-box}
#w .positions-control label,#w .weight-head-side .coverage-control label{display:flex;align-items:center;justify-content:flex-end;height:25px;min-width:0;box-sizing:border-box;padding-right:2px;text-align:right;white-space:nowrap;line-height:1}
#w .positions-control input[type=number],#w .weight-head-side .coverage-control input[type=number]{width:56px;min-width:56px;height:25px;box-sizing:border-box;padding:3px 4px;text-align:center}
#w .positions-control input[type=range],#w .weight-head-side .coverage-control input[type=range]{width:100%;min-width:0;height:13px}
@media(min-width:761px) and (max-width:1400px){
  #w #p1.sector-view .weight-head-side{flex:0 0 170px;width:170px}
  #w #p1.sector-view .positions-control,
  #w #p1.sector-view .weight-head-side .coverage-control{grid-template-columns:62px 42px minmax(44px,1fr);gap:4px}
  #w #p1.sector-view .positions-control input[type=number],
  #w #p1.sector-view .weight-head-side .coverage-control input[type=number]{width:42px;min-width:42px}
}
#w .tf th{font-size:12px!important}
#w .tf td{font-size:14px!important;padding:8px 9px}
#w .tf th:first-child{vertical-align:middle!important;text-align:center!important}
@media(max-width:460px){
  #w .weight-head-side{flex-basis:194px;width:194px}
  #w .positions-control,#w .weight-head-side .coverage-control{grid-template-columns:72px 50px minmax(42px,1fr);gap:4px}
  #w .positions-control input[type=number],#w .weight-head-side .coverage-control input[type=number]{width:50px;min-width:50px;height:25px}
}
/* Cartera: tipografía legible y controles contenidos en el panel. */
#w #p1 .weight-head{gap:12px;align-items:center}
#w #p1 .weight-head h3{font-size:18px!important;line-height:1.2}
#w #p1 .weight-head p{font-size:13px!important;line-height:1.35}
#w #p1 .weight-head-side{flex:0 0 248px;width:248px;max-width:calc(100% - 16px);margin-right:16px;box-sizing:border-box}
#w #p1 .positions-control,#w #p1 .weight-head-side .coverage-control{
  grid-template-columns:78px 50px minmax(55px,1fr)!important;
  gap:6px!important;width:100%;min-width:0;box-sizing:border-box
}
#w #p1 .positions-control label,#w #p1 .weight-head-side .coverage-control label{
  font-size:12px!important;color:#E8E0F0!important;font-weight:700!important
}
#w #p1 .positions-control,#w #p1 .weight-head-side .coverage-control{
  padding-right:10px!important;box-sizing:border-box!important
}
#w #p1 .weight-head input[type=number]{
  width:50px!important;min-width:50px!important;height:29px!important;
  font-size:14px!important;padding:3px!important
}
#w #p1 .positions-control input[type=range],#w #p1 .weight-head-side .coverage-control input[type=range]{
  min-width:0!important;width:calc(100% - 10px)!important;
  justify-self:start!important;height:16px!important
}
@media(max-width:760px){
  #w #p1 .weight-head{flex-wrap:wrap;align-items:flex-start}
  #w #p1 .weight-head-side{flex:1 1 100%;width:100%;max-width:100%}
  #w #p1 .weight-head>div:first-child{flex:1 1 100%}
}

/* Comparativa: reglas finales unificadas para lectura y ajuste de pantalla. */
#w #p2>.cmp{
  grid-template-columns:minmax(0,1fr) clamp(340px,30cqw,440px)!important;
}
#w #p2 .stats-overlay{
  gap:clamp(6px,.65vmin,10px)!important;
}
#w #p2 .stats-overlay .cmp-panel-head{
  align-items:center!important;gap:5px 9px!important;flex-wrap:wrap!important;
}
#w #p2 .stats-overlay #cs{
  font-size:clamp(10px,.66cqw,12px)!important;line-height:1.3!important;
}
#w #p2 .stats-overlay #cf{
  flex:0 0 auto!important;min-width:0!important;margin:0!important;
  font-size:clamp(10.5px,.68cqw,12px)!important;line-height:1.32!important;
}
#w #p2 .stats-overlay #cf .rebalance-note{
  display:block!important;min-height:0!important;max-height:none!important;
  margin:0!important;overflow:visible!important;white-space:normal!important;
  font-size:inherit!important;line-height:inherit!important;
}
#w #p2 .stats-overlay #ct{flex:0 0 auto!important}
#w #p2 .stats-overlay #ct th{
  position:static!important;top:auto!important;
  padding:6px 4px!important;
  font-size:clamp(10px,.64cqw,12px)!important;line-height:1.2!important;
}
#w #p2 .stats-overlay #ct th:first-child{width:32%!important}
#w #p2 .stats-overlay #ct td{
  padding:6px 4px!important;
  font-size:clamp(11px,.72cqw,13px)!important;line-height:1.2!important;
}
#w #p2 .stats-overlay .opt-weights-overlay{
  flex:0 0 auto!important;gap:7px!important;padding-top:7px!important;
}
#w #p2 .chart-panel .date-controls .date-text{
  width:94px!important;min-width:94px!important;flex-basis:94px!important;
  padding:4px 7px!important;font-size:11px!important;
  font-variant-numeric:tabular-nums;
}
#w #p2 .chart-panel .date-controls label{font-size:10.5px!important}
#w #p2 .chart-panel .range-controls{gap:3px!important}
#w #p2 .chart-panel .range-controls button{
  min-width:30px!important;padding:5px 6px!important;
  font-size:10px!important;line-height:1.15!important;
}
@container cmpstage (max-height:440px){
  #w #p2 .stats-overlay{gap:4px!important;padding:6px!important}
  #w #p2 .stats-overlay #ct th{padding:4px 3px!important}
  #w #p2 .stats-overlay #ct td{padding:4px 3px!important}
  #w #p2 .stats-overlay #cf{font-size:10px!important;line-height:1.25!important}
  #w #p2 .chart-panel .date-controls .date-text{
    width:90px!important;min-width:90px!important;flex-basis:90px!important;
  }
}
@container workspace (max-width:900px){
  #w #p2>.cmp{grid-template-columns:minmax(0,1fr)!important}
  #w #p2 .stats-overlay{order:1}
}

/* Comparativa compacta: barra de controles y fechas sin recortar. */
#w #p2 .cmp-toolbar{grid-template-rows:auto auto!important}
#w #p2 .cmp-toolbar-row.cmp-toolbar-series{
  display:flex;align-items:center;flex-wrap:nowrap;gap:clamp(3px,.34vw,6px);
  min-width:0;padding:0!important;border:0!important;
}
#w #p2 .cmp-toolbar-label{font-size:clamp(10px,.54vw,9px);margin-right:1px}
#w #p2 #chips{display:flex;align-items:center;gap:3px;flex:1 1 auto;flex-wrap:nowrap;min-width:0;white-space:nowrap}
#w #p2 #chips .chip{padding:3px 5px!important;gap:3px;font-size:clamp(10px,.56vw,9.5px)}
#w #p2 #chips .chip input{width:11px;height:11px}
#w #p2 .cmp-toolbar .it{gap:3px;font-size:clamp(10px,.56vw,9.5px)}
#w #p2 .cmp-toolbar select{height:25px;padding:2px 5px;font-size:clamp(10px,.56vw,9.5px)}
#w #p2 .cmp-toolbar #cx{width:98px;min-width:80px;max-width:112px}
#w #p2 .cmp-toolbar .cmp-delta{flex:0 0 auto;gap:3px}
#w #p2 .cmp-toolbar .cmp-delta select{width:clamp(54px,5.6vw,72px);min-width:52px;max-width:74px}
#w #p2 .cmp-toolbar .cmp-log{flex:0 0 auto;gap:3px}
#w #p2 .cmp-actions{flex:0 0 auto;gap:3px;margin-left:auto}
#w #p2 .cmp-actions button{min-height:25px;padding:3px 6px!important;font-size:clamp(10px,.54vw,9.5px)!important}
#w #p2 .chart-panel .cmp-chart-head{display:none!important}
#w #p2 .chart-panel .chart-tools{display:block!important;flex:0 0 auto;padding:4px 0 6px!important}
#w #p2 .chart-panel .date-controls{
  display:flex!important;align-items:center;justify-content:space-between;gap:clamp(5px,.55vw,9px);
  flex-wrap:nowrap;width:100%;min-width:0;
}
#w #p2 .chart-panel .date-controls label{display:flex;align-items:center;gap:4px;white-space:nowrap;flex:0 0 auto}
#w #p2 .chart-panel .date-controls .date-text{
  width:106px!important;min-width:106px!important;flex-basis:106px!important;
  padding:3px 5px!important;font-size:10px!important;
}
#w #p2 .chart-panel .calendar-button{width:21px;height:21px;flex-basis:21px}
#w #p2 .chart-panel .date-controls .range-controls{
  display:flex;align-items:center;justify-content:center;flex:1 1 auto;gap:2px;
  flex-wrap:nowrap;min-width:0;overflow:hidden;white-space:nowrap;padding:0 2px;
}
#w #p2 .chart-panel .range-controls button{min-width:25px;padding:3px 4px;font-size:clamp(10px,.52vw,9px);line-height:1.1}
@container workspace (max-width:1120px){
  #w #p2 .cmp-toolbar-row.cmp-toolbar-series{gap:3px}
  #w #p2 .cmp-toolbar-label{display:none}
  #w #p2 #chips .chip{padding:3px 4px!important}
  #w #p2 .cmp-toolbar #cx{width:86px;min-width:72px}
  #w #p2 .cmp-toolbar .cmp-delta select{width:54px;min-width:50px}
  #w #p2 .cmp-actions button{padding:3px 4px!important}
}
@container cmpchart (max-width:680px){
  #w #p2 .chart-panel .date-controls{flex-wrap:wrap;justify-content:flex-start}
  #w #p2 .chart-panel .date-controls .range-controls{order:3;flex:1 1 100%;justify-content:space-between}
}

/* Comparativa: fechas a la izquierda, períodos centrados y señales a la derecha. */
#w #p2 .chart-panel .chart-tools{
  display:grid!important;grid-template-columns:max-content minmax(0,1fr) max-content!important;
  align-items:center;column-gap:clamp(4px,.55cqw,9px);row-gap:0;
  flex:0 0 auto;padding:4px 0 6px!important;min-width:0;white-space:nowrap;
}
#w #p2 .chart-panel .date-controls{
  display:flex!important;flex-flow:row nowrap!important;align-items:center;
  justify-content:flex-start!important;gap:clamp(4px,.5cqw,8px);
  width:auto!important;min-width:0;white-space:nowrap;
}
#w #p2 .chart-panel .date-controls label{
  display:flex!important;flex:0 0 auto;align-items:center;gap:3px;
  font-size:clamp(10px,.9cqw,10px)!important;white-space:nowrap;
}
#w #p2 .chart-panel .date-controls .date-text{
  width:clamp(66px,8cqw,92px)!important;min-width:66px!important;flex-basis:66px!important;
  padding:3px 4px!important;font-size:clamp(10px,.86cqw,10px)!important;
}
#w #p2 .chart-panel .calendar-button{
  width:19px!important;height:19px!important;flex-basis:19px!important;
}
#w #p2 .chart-panel #rangeControls{
  grid-column:2;display:flex!important;align-items:center;justify-content:center;
  flex:1 1 auto;gap:clamp(1px,.18cqw,3px);flex-wrap:nowrap;
  min-width:0;overflow:hidden;white-space:nowrap;padding:0;
}
#w #p2 .chart-panel #rangeControls button{
  flex:0 1 auto;min-width:clamp(19px,2.5cqw,31px);height:22px;
  padding:3px 3px!important;font-size:clamp(10px,.82cqw,10px)!important;
  line-height:1.1;white-space:nowrap;
}
#w #p2 .chart-panel .chart-legend{
  grid-column:3;display:flex;align-items:center;justify-content:flex-end;
  gap:clamp(3px,.38cqw,7px);min-width:0;overflow:hidden;
  flex-wrap:nowrap;white-space:nowrap;
}
#w #p2 .chart-panel .signal-toggle{
  display:inline-flex!important;flex:0 1 auto;align-items:center;gap:3px;
  min-width:0;margin:0;padding:3px 0!important;border:0!important;
  background:transparent!important;box-shadow:none!important;
  color:#E2DBE9!important;font-size:clamp(10px,.88cqw,10px)!important;
  line-height:1.1;white-space:nowrap;opacity:.42;cursor:pointer;
}
#w #p2 .chart-panel .signal-toggle.is-on{opacity:1;color:#FFFFFF!important}
#w #p2 .chart-panel .signal-toggle:hover{opacity:1}
#w #p2 .chart-panel .signal-swatch{
  display:inline-block;flex:0 0 10px;width:10px;height:0;
  border-top:2px solid;opacity:.95;
}
#w #p2 .chart-panel .signal-toggle:not(.is-on) .signal-swatch{opacity:.42}
#w #p2 .chart-panel .signal-label{overflow:hidden;text-overflow:clip}
@container cmpchart (max-width:760px){
  #w #p2 .chart-panel .date-controls{gap:3px}
  #w #p2 .chart-panel .date-controls label{font-size:10px!important;gap:2px}
  #w #p2 .chart-panel .date-controls .date-text{width:58px!important;min-width:58px!important;flex-basis:58px!important}
  #w #p2 .chart-panel .calendar-button{width:17px!important;height:17px!important;flex-basis:17px!important}
  #w #p2 .chart-panel #rangeControls button{min-width:17px;padding:2px 2px!important}
  #w #p2 .chart-panel .chart-legend{gap:2px}
  #w #p2 .chart-panel .signal-toggle{gap:2px;font-size:10px!important}
  #w #p2 .chart-panel .signal-swatch{flex-basis:8px;width:8px}
}
@container cmpchart (max-width:560px){
  #w #p2 .chart-panel .signal-label{display:none}
  #w #p2 .chart-panel .signal-toggle{padding:3px 2px!important}
}
 
/* Comparativa: controles legibles, delta completo y distribución del Óptimo en el espacio inferior. */
#w #p2 .cmp-toolbar .cmp-delta select{
  width:clamp(84px,7.2vw,92px)!important;min-width:84px!important;max-width:92px!important;
}
@container workspace (max-width:1120px){
  #w #p2 .cmp-toolbar .cmp-delta select{width:84px!important;min-width:84px!important;max-width:84px!important}
}
#w #p2 .chart-panel .chart-tools{grid-template-columns:max-content minmax(0,1fr)!important}
#w #p2 .chart-panel .date-controls .date-text{
  width:96px!important;min-width:96px!important;flex-basis:96px!important;
  font-size:10px!important;letter-spacing:0!important;
}
@container cmpchart (max-width:760px){
  #w #p2 .chart-panel .date-controls .date-text{width:86px!important;min-width:86px!important;flex-basis:86px!important}
}
@container cmpchart (max-width:560px){
  #w #p2 .chart-panel .date-controls .date-text{width:82px!important;min-width:82px!important;flex-basis:82px!important}
}
#w #p2 .stats-overlay #ct th:first-child,#w #p2 .stats-overlay #ct td:first-child{width:28%!important}
#w #p2 .stats-overlay #ct th:nth-child(2),#w #p2 .stats-overlay #ct td:nth-child(2){width:18%!important}
#w #p2 .stats-overlay #ct th:nth-child(3),#w #p2 .stats-overlay #ct td:nth-child(3){width:18%!important}
#w #p2 .stats-overlay #ct th:nth-child(4),#w #p2 .stats-overlay #ct td:nth-child(4){width:18%!important}
#w #p2 .stats-overlay #ct th:nth-child(5),#w #p2 .stats-overlay #ct td:nth-child(5){width:18%!important}
#w #p2 .stats-overlay #ct tr.delta-row td:first-child{
  overflow:visible!important;text-overflow:clip!important;white-space:nowrap!important;
  font-size:clamp(10px,.72cqw,12px)!important;letter-spacing:-.02em!important;
}
#w #p2 .opt-weights-overlay{
  display:flex!important;flex:1 1 0!important;min-height:118px!important;
  flex-direction:column!important;gap:5px!important;overflow:hidden!important;
}
#w #p2 .opt-w-layout{flex:1 1 0;min-height:88px}
#w #p2 #optWeightDonut{display:block;width:100%;height:100%;min-width:0;min-height:88px}
/* El anillo absorbe el espacio vertical libre debajo de la tabla de resultados. */
#w #p2 .stats-overlay .opt-weights-overlay{flex:1 1 0!important;min-height:0!important}
#w #p2 .opt-w-layout{
  display:flex!important;flex:1 1 0!important;min-height:0!important;height:0!important;
  align-items:stretch!important;justify-content:stretch!important;overflow:hidden!important;
}
#w #p2 #optWeightDonut{
  display:block!important;flex:1 1 0!important;width:100%!important;
  height:100%!important;min-height:0!important;max-height:none!important;
}
#w #p2 .cmp-train-arrows button{
  flex:0 0 13px!important;width:13px!important;min-width:13px!important;
  height:9px!important;min-height:9px!important;max-height:9px!important;
  padding:0!important;font-size:10px!important;line-height:1!important;
}

/* Móvil: navegación horizontal desplazable y Comparativa en flujo vertical medible. */
@media(max-width:760px){
  #w .nav{
    position:sticky!important;top:0;z-index:120;
    display:flex!important;flex:0 0 auto;flex-direction:row!important;flex-wrap:nowrap!important;
    align-items:center;width:100%;height:54px;min-height:54px;max-height:54px;
    gap:6px!important;padding:5px!important;overflow-x:auto!important;overflow-y:hidden!important;
    overscroll-behavior-x:contain;scrollbar-width:thin;scroll-snap-type:x proximity;
  }
  #w .brand{display:none!important}
  #w .nav-group{display:contents!important}
  #w .nav-heading{display:none!important}
  #w .nav button[role="tab"]{
    display:flex!important;flex:0 0 auto!important;width:auto!important;min-width:94px!important;
    min-height:40px;justify-content:center!important;padding:8px 11px!important;
    white-space:nowrap!important;scroll-snap-align:start;
  }
  #w .nav button[role="tab"] .nav-icon{flex:0 0 15px;width:15px;height:15px;margin-right:6px}
  #w .nav-bottom{display:contents!important;flex:0 0 auto!important}
  #w .nav-bottom button{
    display:flex!important;flex:0 0 auto!important;width:auto!important;min-width:max-content!important;
    min-height:40px;padding:8px 12px!important;white-space:nowrap!important;
  }
  #w .pages{
    container-type:normal!important;height:auto!important;min-height:calc(100vh - 68px);
    overflow:visible!important;padding:7px 4px!important;
  }
  #w .view{height:auto!important;min-height:0!important;overflow:visible!important}
  #w #p2{
    display:flex!important;flex-direction:column!important;gap:8px!important;
    height:auto!important;max-height:none!important;min-height:0!important;overflow:visible!important;
  }
  #w #p2>.cmp{
    display:grid!important;grid-template-columns:minmax(0,1fr)!important;
    grid-template-rows:auto auto!important;gap:9px!important;flex:0 0 auto!important;
    width:100%;height:auto!important;max-height:none!important;min-height:0!important;
    overflow:visible!important;container-type:normal!important;
  }
  #w #p2>.cmp>div{height:auto!important;min-height:0!important;overflow:visible!important}
  #w #p2 .stats-overlay{
    order:1;grid-column:1;grid-row:1;height:auto!important;max-height:none!important;
    min-height:0!important;overflow:visible!important;
  }
  #w #p2 .chart-panel{
    order:2;grid-column:1;grid-row:2;height:390px!important;max-height:390px!important;
    min-height:390px!important;overflow:hidden!important;
  }
  #w #p2 .chart-panel .chart-tools{
    display:grid!important;grid-template-columns:minmax(0,1fr)!important;
    row-gap:5px!important;white-space:normal!important;
  }
  #w #p2 .chart-panel .date-controls{flex-wrap:wrap!important;justify-content:flex-start!important}
  #w #p2 .chart-panel #rangeControls{
    grid-column:1;justify-content:flex-start!important;flex-wrap:nowrap!important;
    overflow-x:auto!important;max-width:100%;padding-bottom:2px;
  }
  #w #p2 .chart-panel .chart-wrap{flex:1 1 0!important;height:0!important;min-height:0!important}
  #w #p2 .chart-panel #cch{height:100%!important;min-height:0!important}
}

#w #p2 .cmp-retry{
  position:fixed!important;right:clamp(12px,2vw,28px);bottom:clamp(12px,2vh,28px);
  z-index:10000!important;display:inline-flex!important;align-items:center;justify-content:center;
  min-height:34px;margin:0;padding:6px 12px;border:1px solid #8D5AB0;
  border-radius:7px;background:#21182B;color:#E9D8FA;
  font:650 12px Inter,system-ui,sans-serif;cursor:pointer;
  box-shadow:0 4px 18px rgba(0,0,0,.45);
}
#w #p2 .cmp-retry:hover{border-color:#C58AFF;background:#2B1D39}
#w #p2 .cmp-retry:focus-visible{outline:2px solid #C58AFF;outline-offset:2px}
#w #p2 .cmp-retry:disabled{opacity:.65;cursor:wait}
#w #p2 .cmp-retry[hidden]{display:none!important}

/* El control de columnas solo aparece en móvil; escritorio aprovecha toda la altura. */
#w #p1 .tf-actions{display:flex!important;align-items:center;gap:8px;flex-wrap:wrap;margin:5px 0}
#w #p1 .tf-extra-toggle{
  display:inline-flex!important;visibility:visible!important;opacity:1!important;
  pointer-events:auto!important;align-self:flex-start;align-items:center;justify-content:center;
  min-height:32px;margin:0;padding:5px 10px;border:1px solid #6C4B85;
  border-radius:7px;background:#21172B;color:#F2E8FA;font:650 11px/1.2 Inter, sans-serif;
}
@media(min-width:761px){#w #p1 .tf-actions{display:none!important}}
@media(max-width:760px){
  #w #p1 .sc{max-width:100%;overflow-x:auto!important;overscroll-behavior-x:contain}
  #w #p1 .tf:not(.tf-expanded) th:nth-child(1),
  #w #p1 .tf:not(.tf-expanded) td:nth-child(1),
  #w #p1 .tf:not(.tf-expanded) th:nth-child(4),
  #w #p1 .tf:not(.tf-expanded) td:nth-child(4),
  #w #p1 .tf:not(.tf-expanded) th:nth-child(5),
  #w #p1 .tf:not(.tf-expanded) td:nth-child(5),
  #w #p1 .tf:not(.tf-expanded) th:nth-child(6),
  #w #p1 .tf:not(.tf-expanded) td:nth-child(6),
  #w #p1 .tf:not(.tf-expanded) th:nth-child(7),
  #w #p1 .tf:not(.tf-expanded) td:nth-child(7),
  #w #p1 .tf:not(.tf-expanded) th:nth-child(8),
  #w #p1 .tf:not(.tf-expanded) td:nth-child(8){display:none!important}
  #w #p1 .tf th,#w #p1 .tf td{padding:6px 5px!important;font-size:11px!important}
  #w #p1 .tf th:nth-child(2),#w #p1 .tf td:nth-child(2){width:22%;white-space:nowrap}
  #w #p1 .tf th:nth-child(3),#w #p1 .tf td:nth-child(3){width:39%;text-align:left}
  #w #p1 .tf th:nth-child(9),#w #p1 .tf td:nth-child(9){width:18%;white-space:nowrap}
  #w #p1 .tf:not(.tf-expanded) th:nth-child(9) .th-filter{display:flex!important;visibility:visible!important;opacity:1!important}
  #w #p1 .tf:not(.tf-expanded) th:nth-child(9) .table-sort{
    display:inline-block!important;visibility:visible!important;opacity:1!important;
    color:#F5F1FA!important;white-space:nowrap!important;
  }
  #w #p1 .tf:not(.tf-expanded) th:nth-child(9) .table-filter{display:none!important}
  #w #p1 .tf th:nth-child(10),#w #p1 .tf td:nth-child(10){width:21%;white-space:nowrap}
  #w #p5 #brkFlow .brk-fallback{
    height:100%;min-height:0;padding:7px;overflow:auto;
  }
  #w #p5 #brkFlow .brk-fallback table{table-layout:fixed;font-size:10px}
  #w #p5 #brkFlow .brk-fallback th,
  #w #p5 #brkFlow .brk-fallback td{padding:6px 3px!important;font-size:10px!important;line-height:1.25;overflow-wrap:anywhere}
  #w #p5 #brkFlow .brk-fallback th:first-child,
  #w #p5 #brkFlow .brk-fallback td:first-child{width:43%}
  #w #p5 #brkFlow .brk-fallback th:not(:first-child),
  #w #p5 #brkFlow .brk-fallback td:not(:first-child){width:19%;text-align:right}
}

/* Ocultar paneles inactivos incluso frente a reglas específicas con display !important. */
#w #p1[hidden],
#w #p2[hidden],
#w #p4[hidden],
#w #p5[hidden],
#w #p6[hidden],
#w #p7[hidden],
#w #p8[hidden]{display:none!important}

/* Sistema espacial transversal: 12 px (≈3 mm) entre componentes y dentro de cada panel. */
#w{--ir-space:12px;--ir-inset:12px}
#w .pages{padding:12px!important;height:100%!important;min-height:0!important}
#w #p1>.gr{gap:var(--ir-space)!important;margin-top:var(--ir-space)!important}
#w #p1>.gr>div{padding:var(--ir-inset)!important;border-radius:8px!important}
#w #p1>.sc{margin-top:var(--ir-space)!important;border:1px solid #30283E!important;border-radius:8px!important;overflow:auto!important}
/* Comparativa: una sola línea para fecha, prueba y duración. */
#w #p2 .stats-overlay #cs{white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;min-width:0!important;letter-spacing:-.015em}
/* El anillo de distribución del Óptimo no anima ni se redimensiona dos veces. */
#w #p2 #optWeightDonut,#w #p2 #optWeightDonut .main-svg{animation:none!important;transition:none!important;transform:none!important}
/* Ganancias: tarjeta compacta; el gráfico absorbe el alto libre del viewport (14–22 pulgadas). */
#w #p6 .spx-card{flex:0 0 auto!important;min-height:0!important;gap:3px!important;padding:5px 7px!important}
#w #p6 .spx-controls{margin-bottom:0!important}
#w #p6 #spxCombined{flex:0 0 auto!important;height:auto!important;min-height:0!important;width:100%!important}
@media(max-width:760px){
 #w .pages{padding:7px 4px!important;height:auto!important}
 #w #p1>.gr{gap:8px!important}
 #w #p1>.gr>div{border-radius:8px!important}
 #w #p1>.sc{margin-top:8px!important}
 #w #p6 .spx-card{flex:0 0 auto!important;min-height:0!important}
 #w #p6 #spxCombined{height:clamp(300px,58dvh,620px)!important;min-height:300px!important;flex:0 0 auto!important}
}

/* Cartera: Consolidado y Ponderación mantienen una proporción 50/50. */
#w #p1>.gr.cartera-grid{display:grid!important;grid-template-columns:minmax(0,1fr) minmax(0,1fr)!important;gap:12px;flex:1 1 0!important;height:0!important;min-height:0!important;margin-top:12px;padding:12px}
#w #p1 .cartera-grid>.consolidado-panel,#w #p1 .cartera-grid>.ponderacion-panel{display:flex;flex-direction:column;min-width:0;min-height:0;overflow:hidden;border:1px solid #30283E;border-radius:10px;background:linear-gradient(150deg,#171321,#100D17);padding:12px}
#w #p1 .cartera-grid .graph-head,#w #p1 .cartera-grid .weight-head{flex:0 0 auto;min-width:0}
#w #p1 .cartera-grid .weight-head p,#w #p1 .cartera-grid .graph-head p{font-size:11.5px!important;line-height:1.3!important;color:#A69DB4!important}
#w #p1 .consolidado-panel .graph-head>div:first-child{flex:1 1 auto;min-width:0}
#w #p1 .consolidado-panel>.graph-head{height:42px;min-height:42px;max-height:42px;overflow:hidden;align-items:center}
#w #p1 .consolidado-panel>.graph-head>div:first-child{height:100%;display:flex;flex-direction:column;justify-content:center;min-height:0}
#w #p1 .consolidado-panel>.graph-head p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
#w #p1 .consolidado-tabs{display:flex;align-items:center;gap:4px;flex:0 0 auto;white-space:nowrap}
#w #p1 .consolidado-tab{min-height:28px;padding:4px clamp(5px,.48vw,9px);border:1px solid #493653;border-radius:7px;background:#171320;color:#BFB4CC;font:650 10.5px var(--font-ui),sans-serif;cursor:pointer;white-space:nowrap}
#w #p1 .consolidado-tab:hover{border-color:#A77BC5;color:#FFFFFF}
#w #p1 .consolidado-tab[aria-pressed="true"]{border-color:#C58AFF;background:#39234B;color:#FFFFFF}
#w #p1 .consolidado-tab:focus-visible{outline:2px solid #BE82FF;outline-offset:2px}
#w #p1 .cartera-grid #g2,#w #p1 .cartera-grid #g3{flex:1 1 0!important;width:100%;height:0!important;min-height:0!important;min-width:0;max-width:100%;overflow:hidden}
/* Mantener idéntica proporción de paneles en Global, Sector e Industria. */

@media(min-width:761px) and (max-width:980px){#w #p1 .consolidado-tab{padding:4px 4px;font-size:10px}#w #p1 .consolidado-tabs{gap:3px}}
@media(max-width:760px){#w #p1>.gr.cartera-grid{grid-template-columns:1fr!important;height:auto!important;min-height:0!important;flex:1 1 auto!important;overflow:auto}#w #p1 .cartera-grid>.consolidado-panel,#w #p1 .cartera-grid>.ponderacion-panel{min-height:320px}}
/* Berkshire · lenguaje visual App Economy Insights adaptado a la identidad ACN. */
#w #p5 #brkFlow{border:1px solid #34263F;border-radius:12px;background:#0E0B14;box-shadow:inset 0 1px 0 rgba(255,255,255,.025)}
#w #p5 .brk-fallback{border:1px solid #34263F;border-radius:10px;background:#100D17;color:#F0EAF5}
#w #p5 .brk-fallback th{background:#21152C;color:#FFFFFF;border-bottom:1px solid #4B315D}
#w #p5 .brk-fallback td{border-bottom:1px solid #30243A;color:#E6DDEC}
#w #p5 .brk-fallback td strong{color:#FFFFFF}
#w #p5 #brkFinSub{color:#D4C9DF}
/* Cartera: controles compactos con porcentaje integrado y color semántico por activo. */
#w #p1>.ctl .asset-control{
  display:grid;grid-template-columns:auto minmax(38px,1fr) auto;align-items:center;
  flex:0 1 176px;min-width:0;gap:clamp(5px,.48vw,8px);
  padding:5px 7px;border:1px solid rgba(255,255,255,.13);border-radius:8px;
  background:#0E0B15;color:var(--spy);
}
#w #p1>.ctl .asset-control.Q{color:var(--qqq)}
#w #p1>.ctl .asset-control.B{color:var(--brk)}
#w #p1>.ctl .asset-name{
  min-width:0;color:inherit;font-size:clamp(10px,.68vw,12px);
  font-weight:800;letter-spacing:.025em;
}
#w #p1>.ctl .asset-value{
  display:inline-flex;align-items:center;justify-content:center;gap:2px;
  min-width:0;padding:2px 5px;border:1px solid currentColor;border-radius:6px;
  background:rgba(255,255,255,.035);color:inherit;
}
#w #p1>.ctl .asset-value input[type=number]{
  box-sizing:border-box;width:31px;min-width:31px;height:21px;padding:1px 0;
  border:0!important;border-radius:0;background:transparent!important;
  color:#FFFFFF!important;font:750 11px/1 Inter,ui-sans-serif,system-ui,sans-serif;
  text-align:right;font-variant-numeric:tabular-nums;
}
#w #p1>.ctl .asset-percent{color:inherit;font-size:11px;font-weight:800;line-height:1}
#w #p1>.ctl .asset-control input[type=range]{
  width:100%;min-width:34px;height:16px;margin:0;padding:0;
  appearance:none;-webkit-appearance:none;
  background:linear-gradient(90deg,currentColor 0%,currentColor var(--ir-range-fill,0%),
    rgba(255,255,255,.17) var(--ir-range-fill,0%),rgba(255,255,255,.17) 100%) center / 100% 5px no-repeat;
  accent-color:currentColor;color:inherit;cursor:pointer;
}
#w #p1>.ctl .asset-control input[type=range]::-webkit-slider-runnable-track{
  height:5px;border-radius:99px;
  background:transparent;
}
#w #p1>.ctl .asset-control input[type=range]::-webkit-slider-thumb{
  appearance:none;-webkit-appearance:none;width:12px;height:12px;margin-top:-3.5px;
  border:2px solid #F8F4FB;border-radius:50%;background:currentColor;
  box-shadow:0 0 0 1px rgba(0,0,0,.45);
}
#w #p1>.ctl .asset-control input[type=range]::-moz-range-track{
  height:5px;border-radius:99px;background:transparent;
}
#w #p1>.ctl .asset-control input[type=range]::-moz-range-progress{
  height:5px;border-radius:99px;background:transparent;
}
#w #p1>.ctl .asset-control input[type=range]::-moz-range-thumb{
  width:9px;height:9px;border:2px solid #F8F4FB;border-radius:50%;
  background:currentColor;box-shadow:0 0 0 1px rgba(0,0,0,.45);
}
#w #p1>.ctl .asset-control input[type=range]:focus-visible{
  outline:2px solid currentColor;outline-offset:3px;border-radius:99px;
}
#w #p1>.ctl #spy100{
  border-color:rgba(161,0,255,.58)!important;color:#D9B2FF!important;
  background:rgba(161,0,255,.10)!important;
}
#w #p1>.ctl #qqq100{
  border-color:rgba(255,80,160,.58)!important;color:#FF9AC6!important;
  background:rgba(255,80,160,.10)!important;
}
#w #p1>.ctl #brk100{
  border-color:rgba(230,230,220,.52)!important;color:#E6E6DC!important;
  background:rgba(230,230,220,.09)!important;
}
#w #p1>.ctl #spy100.preset-selected{background:rgba(161,0,255,.24)!important;border-color:#C77AFF!important}
#w #p1>.ctl #qqq100.preset-selected{background:rgba(255,80,160,.24)!important;border-color:#FF88BB!important}
#w #p1>.ctl #brk100.preset-selected{background:rgba(230,230,220,.20)!important;border-color:#F5F5EC!important}
@media(min-width:761px){
  #w #p1>.ctl .asset-control{flex-basis:clamp(145px,12.2vw,190px)}
}
@media(min-width:761px) and (max-width:980px){
  #w #p1>.ctl .asset-control{flex-basis:145px;gap:4px;padding:4px 5px}
  #w #p1>.ctl .asset-name{font-size:10px}
  #w #p1>.ctl .asset-value{padding:2px 4px}
  #w #p1>.ctl .asset-value input[type=number]{width:28px;min-width:28px;font-size:10px}
}
@media(max-width:760px){
  #w #p1>.ctl .asset-control{width:100%;box-sizing:border-box;grid-template-columns:auto minmax(40px,1fr) auto}
}

/* Resultados: altura equilibrada del Sankey en escritorio; móvil conserva su tabla de respaldo. */
@media(min-width:761px){
  #w #p5 #brkFlow{height:0!important;min-height:0!important;max-height:none!important;flex:1 1 0!important}
}

/* Tipografía compacta: piso común de 10 px para texto funcional en escritorio. */
#w .nav-heading{font-size:10px!important}
#w #p5 #brkFinSub,#w #p5 #brkFinNote{font-size:clamp(10px,.65vw,11px)!important}
#w #p2 .cmp-toolbar-label,
#w #p2 #chips .chip,
#w #p2 .cmp-toolbar .it,
#w #p2 .cmp-toolbar select,
#w #p2 .cmp-actions button{font-size:clamp(10px,.68vw,11px)!important}
#w #p2 .chart-panel .date-controls label{font-size:10px!important}
#w #p2 .chart-panel #rangeControls button{font-size:10px!important}
#w #p2 .stats-overlay #cs,
#w #p2 .stats-overlay #cf{font-size:clamp(10px,.68vw,11px)!important}
@media(min-width:761px){
  #w #p2 .stats-overlay #ct th,
  #w #p2 .stats-overlay #ct td,
  #w #p2 .stats-overlay #ct tr.delta-row td:first-child{font-size:11px!important}
}
@media (min-width:761px) and (max-width:1400px){
  #w #p8 #volMainTable th,#w #p8 #volMainTable td{
    font-size:11px!important;line-height:1.15!important;
  }
  #w #p8 #volMainTable th:nth-child(n+6),
  #w #p8 #volMainTable td:nth-child(n+6){font-size:11px!important}
  #w #p8 #volMainTable td:nth-child(n+6) small{font-size:10px!important}
}

@media(max-width:900px){
  #w #p1>.ctl button,#w #p1>.ctl .B input[type=number]{font-size:10px!important}
}

/* Piso tipográfico residual: microtextos visibles y pestañas responsivas. */
#w .screen-help-kicker{font-size:10px!important}
@media(min-width:761px) and (max-width:980px){
  #w #p1 .consolidado-tab{font-size:10.5px!important}
}

/* Comparativa: chips, selectores y acciones comparten altura mínima en escritorio. */
@media(min-width:761px){
  #w #p2 .cmp-toolbar #chips .chip,
  #w #p2 .cmp-toolbar select,
  #w #p2 .cmp-actions button{min-height:27px;box-sizing:border-box}
}
</style>
<div id="w" class="app-preparing">
<div class="fin-splash" id="finSplash" role="dialog" aria-modal="true" aria-label="Bienvenida a Inversión Racional">
 <div class="fin-splash-content">
  <div class="fin-splash-brand-column">
   <div class="fin-splash-brand">INVERSIÓN RACIONAL</div>
  </div>
  <div class="fin-splash-main">
   <div class="fin-splash-portrait-column">
<div class="fin-splash-portrait" id="finSplashPortrait">
    <svg class="fin-splash-figure" viewBox="0 0 346 360" role="img" aria-label="Ilustración de Warren Buffett">
     <image href="media/warren-buffett.webp?v=20261205b" width="346" height="360"/>
     <svg id="finGuino" x="214" y="106" width="48" height="84" viewBox="0 0 48 84" visibility="hidden">
      <image href="data:image/webp;base64,UklGRvAQAABXRUJQVlA4WAoAAAAQAAAA7wAAUwAAQUxQSBYDAAANCUVtG0nKJr9d/phPABH9FxIkmjkiUPtuSieu0BMH6Ik7+4Ni28WSxraLwrHtDlNDSZIkR5ID9v8HczJVPbsgkzfA8gEufkaInSH5gNp7xAQ4kiS3bQDnUysAoNMHvsqL/Bpv+QsAb5BPymU4c3k9iiCaK2VVzkByYepbvGUuFBflJN8YMD+Tn0SzsRFmWJQzk1A25Xoe3hCJa3KGQfsjvVVaQJ8quCQnQJ/HEiaQIdTnKbAcpxGw32ubtyThAmj7X4GYpTjHb018bL2egYGLlcxkNAxLcXIy3Y+Vmcm9EFUy0ZBxFuIMiT4/IMl79QURrDOTpTihz9Mr4X0puyXnkHU4TbaNflIDBd2PM2cW4oQn6CmflNLd5nwnZBlOL8DDJ6buvTlnJqzDKXIOJ/lM5jqc+GxnzpDPOw1fxQKcu82Xy2Exn9xmXkY/fGfYW2YOkE8fI681H74zts0E4kXqxfjeMuE1/+N3NhUTK0kuQl8vAyesxQnFpLZy8V2evVzmL8dpBHTbKhdtL8r7bFmK83XDbLv3ve7OzCCuyhmU4TAQCDdE96qcpIU44Zh4yBhal+W8dZgkCeQtVWVZzghcoNfz8MIE1uXkwiSSWx0Cy3Pyzsr343YuN//1P/5pLCIAZo3OgDGNcYHOXF6PlGIIujRnSBK0lCqpLMwZmEOUstkU7RZclDPkJFNtEWm1UlmUkxkFdltDoD5glazIOQaw7X5sJhy3E0viipwMtHZvqpkkmT0pJCzIGZPNVlQIuVKjyYwfvvPTYs//Ds5J7jPl0MKc44fv/ATmPnueYSbkhXzSsp1z8rE7PylMaZiY95aEdpsvsx4nQiPvFmTorjOTD9/Jp1z2LvNJ/8ZgzsmCnLZt5gy8QMn9sMx6nNI+5kwyeJEaey+7sx4ndu/mMAMJIuq+t+EVOdm7MIMJF2XV+9hckBNbTW4LowvSntuyaEnOojD3hW9l5ySFwJKcRJnc3tiIMPkSa7IopyST2xvXEGYSrLAoJ5Ahk0APhyFRV+YM5MwkMwyTcDkoC3MCZObMZBiiLsMJVlA4ILQNAADQPgCdASrwAFQAPmEskUYkIqGhJtecmIAMCWYGOAdqj+AfgB+RmBis8MncP/wX2q+8hZn9N5I/Afpj0DHJ/VB5QHRe/cT1kecp/cf1s9+v+s9QD/M/2DraPRe8tr9ifh2/cD0qM16+x3wT/q/5H+evk99j+5fNwef/AP7b7WPaP/geIvxq1AvWP+i4JMA359/ef+R4If+B6b/NdscXg/sB/mH/h/pX8M/95/5PPT9T+wj+s3V69FX9chGqoUNDmvNhOMI0icBSoXI5tin1ng/lw71xO938HeOh3nmJLO+ndSpGLE4vgFu/oaJaKkAXI3BCGMKpiHJ8wUJRcntdjFMHjDBWtYIlnnyYr6fYUSFqidVr5hwOoLaRsTZ8NkaTdB8FX82xPImG9WIEwlan3NYueQNY6/wcuVFfVqx/UAKJF5o01/AmV3P8wJ6+SHMXc82vrQslaTHqxEVrwtIlALJcqsaoF1+vn7uWJicpvOcz0MXhWeRYFrV0zZScxx3rNFdyT4jbrZSnWWH1vfUsIgXWD1IuMFP0f2ZoJLjdZpS2kQNgw9KvT/t+DQa5vTwTdmhQQf6ctpMzG9PAKk4PUK4HCddctuxdh8IwCkxzXhhMIlwWG2cbXD801mai+IgbnvC+zygo9zdm1Xh2MrUdQUydtR+69I+/xl8WP6t06A3gAP5VKSYD8m0MRvIrQQGW+dqWpTmZVjmceRHdCGsk1N4jNCo7ysSHQ69ItY7VCq7u8vGK21RNYBNzXyVTrm1BiZgOTJfDqE1eZ06w/yR6bSUVllAmP7vt024moNc/g4HpVw7OvRDECzf3g9Wkx7FO2Bzy8PlnxnjgHhpxREU//UCwU5YA95K6lvthMnLnEKat9AvQksKTxDtX8num6eVVY9BQc29+erh1g56Me41G5djb3culSR+xLPTqYQB5xlyfKUX30cwRU+vgtzui7iCDpRGD91Q3UJtcx1Tk5z8xWNwUtBrx8iZ5VPdaj7NvXn+CllF3IMPlC2HCiS7a6+womZWt3nd/CQjbclwDk9xdkv7QwYk4vXUxB3Dqs+AHIVVQSSHorvk+cR7sr/i+Dp6HJn/J8KWg6kduP6Z6emUiLZYaio9v6ZpLVPlNk6I/JT49u11Dj/GmAi2qHaZqNoKui2JAVTn4dBfwz4X0p7EraMLH0+9z3MUsbGVpzu0NbUJEk+Hy0D/XyDyAe8aLK06kNvz7tf9QSTRUFgE/80Vyqae4sFXnHy0PDwG1hUnUELSPEAnU1nq9rrnwk3un+CsOzBwlcnI+7UnxisQ/oylAgYjmaLMwh0boILX66nzfCZl3LFOmbKErlANXJ1gksSLcEf3wavhhEPjMe7K/2+thJITI2+7IzfqF+yNPznA3vMs2jifQx4iIQfKmUTwDupc2PsLkPXKdNdW7trRcYtVctT7rR43ByzgXEOk3u1Ne9xMZP2CGGwSMsHIXn1mxHrxa7bH2JPBtW4/Yk2LExeTrJPMpf7sH9uFIVfDAy2Mk8Ml8own/Ioh3nfaHh5B9LXzDgF/ASc0kTfxXtdc8aRP5HHkR3TAPP5GE+EM8ivz6+z9vNRqcA4wtxUBqf04OrXOgSoBchtsDfd2YfWoU1/Dwv3T3P+UWwi7C+4Er7zZ4yaCyUqM9RiRYbbYJht9nVtIE6dxuRHfuG5oRZ7I2lQEZ0D9PtQc+Mnx//tFHWjg26okWljdAbYy3gitlh3EgxQF0dbCB4/T/JqCUa3PK4jHrkgsiaLdTsn0mX7xPPbp//r5EyMsXpxBbTCeRP74CRd1H8EoOKoPmiggvcBfJL3uG9VppE65CTD61YRnz9KLzTBkTxANzZzJKM4gCMOL9QGwUn8xiX5x8TXwCw2zK6PGQ/j22jhPQGKeOEN51kMypm5pwG7sJjTpJaAsL5Vf5C4mUuQlwJ42c+AiO5WC26oBpZn5SmDSb2pyVCjg+l1F45UDT1aQvjXKolSZvNcXEsWX8g0/Hv4oTs6w+UBRTlMwttTq7aO7+Snfty9kHeitr1DjNe4hjUrSNxGc8RRJMjvp8D1V36z8KrR2Oy7BN1kPI9u6DZJ/4uTF/+xKNUuxhLs992G57++VR4gOky+Xkg7HbXmbuAvWCl9LkJtc3m9Gi0M1o3Y0DsLjSpvP4rAxN08S/QQmZUwU2GdeSUiZG8AYjVyO3HF50gKNve87iX9oRKBJgFaTP0PJuhvZpP124vkbbdjpKrlIOVWD5LaajLH/SVBihTmSdbrNFHwFbTBU8ls8GIR3uvYs+umpyaJB3m93If+k6MiwCceAwfTeOoB9F6ZV6fWgl9jClS2bLD1fYUL7tfV91dYGG1mMdAKddJdoWcX26F4e27pRbpji8i+mvVOFhqPvoJ+0X0RLix2SfTDEmgy/IQ4IBLF3g2zxBxWhxfKF/GvkFEnAv7smPVxgLoxb1VsSLE7sy8cGPM/8dnyCRoB+rucGxP6bs9dgTfgpiggVTEnJ5ufI/lPcp0C0vAyldvF6MRGM8MFYNvT/vWYLmK5TCXMrfZpRoz2jr/J9VYUuwrje9AnktTRcgUtbi+PheE45Av+B4ST1kdjMFLGSe8/m0Zs4TgztI7xb92v1E//AGUpzproMqMWIygiMOUkUcvoRMgNDwR8iLZuEZ+ZsWVGAMAAujl70vOYa7jsyuOoNWuP3mmJGM1nLPGi/qMujP61JnTzZcqq8gyr84NvnIPGHST0oOvGvNIbJGLxgqc/gcRJ/SpmyXTr9SNOjPaaF+vta+frVkn8LfmCJDMMPOMTnubUK0X27PGLvdaxmVxL52i9lhI8qcH0c32Nwmn722Z/qzEvC36rHcRcZbLT2P5b+df58NuOTN3fAG304NLCElPSo8y8TCT++4pUpuuX9IVjTrKMyWlLkHvbX3jDSOfxN3NxAvOB5gOxn7zAdMpD7Made5pvD84OC/MLGWWExaNEh7NP1m5jXAMjNiWeogCps4vjBINlJAln47/vmvarMulBo74VvD4Y19YoBPZZW0PqJBFx7omxfHRn+qtW6XKiyp1wQHSTRyWvdAmwINycFk5uyVb/Kcx/0OZVeXhoMqDb0VBWGaSb6USJ0m7zU+fLj/vmpAFw1O4j9RzbnHy8azQozhwG7MD4+l1iU4EC1ABQiFp2FFL8Exs47/3+yDvNr17/qX7HyB4Gd6aDavzD+5AW6Z2HfMBnPeMocAqzNfmILXzfcvo5dhifk8VAPlFGUKQCfgq4CThpTjPPwQMx9Q1OtXRb9ZIO99FFIHDt+qFC0dxvF2iqxd/9MuJPWZLmzPEJ+Q6q4DR5chUGUj87egZvSoz0HlTaYGD4t/Qu5YZWZIBRGCF6Bs6gBy328b1NR1J71w/W+X7R45dI2KakEObIjaSo8vYnoH3BDZwua3MX3iC76nFNzDzfaQKT5NPwNfsemIwAmGzD35F4zZ1VHmSjB7NGD1KaR4QrIqhj/gO4UJ9b8utIDGYj/mhreegOC6DfVI4gu6+gihT6S2ivdQkKEzUWoEQeuCx0LojgH3Ydsz4LYtg5b0JTmPyXy0LQtiugdG+h00mqTKsoOP/X/Dittepmfh6whpLJa8sY38b7UsjV3u85ZkPTS4XN3+7/UnN11uOaC7wXuHTuqcQ+h4Pb15gfOUwegBMi7aatxjyVVmlKGgvvsUTs41vFcljDEN9qziLr9tCThGHqHxTltrsCBHyW15Zi2coDY0rYdTunjpmwkXIqcwZ0oxL9qJNlUcy+J1h12Ow7+Pn4mFmFVG8xBRitctGHV+vGhfE3YBWfzIt18gTzdSXYMtt9JfzGM9Y7JSbg5lO7fM6MUFOmtecDzNZbv3S4W0fqvOM68tleYp0++ji4qwtGJ94d/SbDL/lMRw5Hztk1dD6IWMdOcpGLtxCvnfPUNRyuSycgJhT+BL2vKbmDUJtMMHTTLG3uvONAwk3uF5H8J6qB88EPgN3GwBZLk7it9aMD8uvvDjOvE97MKBlFmEA99k594aJ8UngT6D1/gsywwRbI11+PoTg/e1qwsps2UFsCS3P+omlzZ3Ve4nnXuw7ZnwWxaHeYUbU+yAudEQvk7ZUVWNRxTF3kd9CexIgfL95QBpGUDKInyQmP3pTJsAHr6ucs2JQX4zF+Kk8eFDV74sTSvIn5AgVYAq+XX3hxnXibOCoHmoish7OpfwaRClu43/06SRLxS+SV3Zg8I11+PoRazzEQmaxETmqvP2HU0eWVmH1hCEM7sO2Z7/TSbrB/qzjXw8FU+IzxOC9RyniUq7e4TAHgbpCcyS3sHL+syS+EAPJD7uMxzyZ5l9SBkMPThbr6F/PQZi6K6KHM24PQKsAVfLr7w4W+kUavoyXeo55s10uHYBTv57FaR5FWBerOh8Y/E2vICMQ7R2sbf0KIUualGEoqTM9cdgBHp5UQnSrGhP1a5Hon/jRtO9gT6VaQWR/zxsZXyV/13xMnSR3CVfwql2QweYMniD/FdSimeCJxojz8HxYSv3cQYqSX4BLTv5PX4n/kobPyPhpvhe4vwKZ6aAGywT31dCRXgFC7joeLkVNt//iEfVJ9uZfeuD0iQ5CsMtqVtrBPR8jcQYHUp2uS8cDYsotEyJWMfxzfTkCUDFHhDm5xl964Ph4rAiZIFWk1DoylQGSQiR0uFYD/LNLSa/n2IMeXZUta61yh3zKWBbuJjQgAAA" width="240" height="84"/>
     </svg>
    </svg>
   </div>
   </div>
<div class="fin-splash-copy">
    <div class="fin-splash-kicker">Una idea para empezar <span class="fin-splash-quote-count" id="finSplashQuoteCount"></span></div>
    <blockquote class="fin-splash-quote is-loading" id="finSplashQuote" aria-busy="true"><span class="fin-splash-loader" id="finSplashLoader" role="status" aria-live="polite"><svg viewBox="0 0 120 76" aria-hidden="true" focusable="false"><defs><linearGradient id="finSplashLoaderGradient" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#A100FF"/><stop offset="1" stop-color="#FF50A0"/></linearGradient></defs><path class="fin-splash-loader-glasses" d="M10 23C10 13 17 8 29 8h9c11 0 17 5 17 15v4c0 12-8 19-19 19h-5c-12 0-21-7-21-20V23Zm54 0C64 13 71 8 83 8h9c11 0 17 5 17 15v4c0 12-8 19-19 19h-5c-12 0-21-7-21-20V23ZM55 23c4-3 9-3 13 0M10 18 3 15m106 3 8-3"/><path class="fin-splash-loader-track-base" d="M5 63h18l8-9 8 14 10-14 8 9h13l9-13 9 13h24"/><path class="fin-splash-loader-track-pulse" d="M5 63h18l8-9 8 14 10-14 8 9h13l9-13 9 13h24"/><circle class="fin-splash-loader-dot" cx="5" cy="63" r="2.1"/></svg><span class="fin-splash-loader-label">Consultando al Oráculo de Omaha…</span></span></blockquote>
    <div class="fin-splash-source" id="finSplashSource"></div>
   </div>
  </div>
<div class="fin-splash-controls">
    <button class="fin-splash-pause" id="finSplashPause" type="button" autofocus aria-label="Pausar cuenta regresiva" onclick="window.__IR_WELCOME_EARLY=window.__IR_WELCOME_EARLY||{paused:false,onToggle:null};const s=window.__IR_WELCOME_EARLY;if(typeof s.onToggle==='function'){s.onToggle();}else{s.paused=!s.paused;this.setAttribute('aria-label',s.paused?'Reanudar cuenta regresiva':'Pausar cuenta regresiva');document.getElementById('finSplashPauseLabel').textContent=s.paused?'Reanudar lectura':'Pausar lectura';document.getElementById('finSplashStatus').textContent=s.paused?'':'Ingresás en unos segundos';}">
     <span class="fin-splash-count" id="finSplashCount" style="--progress:100%"><span id="finSplashSeconds">12</span></span>
     <span id="finSplashPauseLabel">Pausar lectura</span>
    </button>
    <span class="fin-splash-status" id="finSplashStatus" aria-live="polite">Cargando…</span>
   </div>
  <p class="fin-splash-legal">Proyecto independiente y sin fines comerciales. Contenido informativo y educativo: no constituye asesoramiento financiero, recomendación personalizada ni oferta de compra o venta de activos. Los datos pueden contener errores o demoras y no se garantiza su integridad o actualidad. Cada usuario es responsable de sus decisiones.</p>
 </div>
</div>
<a class="skip-link" href="#p1">Saltar al contenido</a>
<aside class="nav" role="tablist" aria-label="Secciones de Inversión Racional" inert>
 <button class="brand" type="button" aria-label="Recargar Inversión racional" title="Volver a la pantalla de inicio"><img src="favicon.svg?v=20261205" alt="" aria-hidden="true"><span>Inversión racional</span></button>
 <div class="nav-group"><div class="nav-heading">Global</div>
  <button id="nav1" class="on" role="tab" aria-selected="true" aria-controls="p1" tabindex="0" data-purpose="ajustar la mezcla SPY/QQQ/BRK y ver su exposición consolidada."><svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 7.5h17v12h-17z"/><path d="M3.5 9.5h17M7 7.5V5h10v2.5M15.5 13.5h5"/></svg><span>Cartera</span></button>
  <button id="nav2" role="tab" aria-selected="false" aria-controls="p2" tabindex="-1" data-purpose="comparar retorno, riesgo y liquidez; explorar combinaciones históricas sin ventas cortas."><svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19.5V4.5M4 19.5h17"/><path d="m6.5 15 4-4 3 2 5.5-6"/></svg><span>Comparativa</span></button>
 </div>
 <div class="nav-group"><div class="nav-heading">S&amp;P 500</div>
  <button id="nav6" role="tab" aria-selected="false" aria-controls="p6" tabindex="-1" data-purpose="explorar la valuación fundamental, las ganancias forward y las proyecciones del S&amp;P 500."><svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19.5V4.5M4 19.5h17"/><path d="m6.5 15 4-4 3 2 5.5-6"/><path d="M16 5.5h3v3"/></svg><span>Ganancias</span></button>
  <button id="nav8" role="tab" aria-selected="false" aria-controls="p8" tabindex="-1" data-purpose="medir retornos futuros del S&amp;P 500 según niveles del VIX, con un umbral configurable."><svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 18.5h18M4 15l4-5 3 2 4-7 5 4"/><path d="M4 4v14.5"/></svg><span>Volatilidad</span></button>
 </div>
 <div class="nav-group">
  <a class="nav-heading nav-heading-link" href="https://www.berkshirehathaway.com/" target="_blank" rel="noopener noreferrer" title="Sitio oficial de Berkshire Hathaway">Berkshire Hathaway</a>
  <button id="nav4" role="tab" aria-selected="false" aria-controls="p4" tabindex="-1" data-purpose="ver las empresas enlazadas en el directorio oficial de Berkshire Hathaway."><svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 20V5.5h17V20M2.5 20h19"/><path d="M8 20v-4h8v4M7.5 9h2M14.5 9h2M7.5 12.5h2M14.5 12.5h2"/></svg><span>Privados</span></button>
  <button id="nav5" role="tab" aria-selected="false" aria-controls="p5" tabindex="-1" data-purpose="explorar ingresos, gastos y resultados trimestrales publicados por Berkshire Hathaway."><svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19.5V4.5M4 19.5h17"/><path d="M7 16v-4M12 16V8M17 16V5.5"/></svg><span>Resultados</span></button>
 </div>
 <div class="nav-bottom" aria-label="Preferencias">
  <button id="musicToggle" class="music-toggle" type="button" aria-pressed="false" aria-label="Activar música de fondo" title="Activar música de fondo">
   <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>
   <span id="musicToggleText">Música apagada</span>
  </button>
 </div>
 </aside>
<main class="pages" inert>
<button id="screenHelpButton" class="screen-help-button" type="button" aria-label="Más información sobre esta pantalla" aria-haspopup="dialog" aria-controls="screenHelpBackdrop"><span aria-hidden="true">?</span><span class="screen-help-tooltip" role="tooltip">Más información sobre esta pantalla</span></button>
<section id="p1" class="view" role="tabpanel" aria-labelledby="nav1" tabindex="-1">
<div class="section-head"><h1 id="tt"></h1><div class="sub" id="st"></div></div>
<div class="ctl">
 <div class="it S asset-control" data-asset="SPY">
  <span class="asset-name">SPY</span>
  <input id="rS" type="range" min="0" max="100" step="1" aria-label="Deslizador de peso de SPY">
  <span class="asset-value"><input id="nS" type="number" min="0" max="100" step="1" aria-label="Porcentaje de SPY"><span class="asset-percent">%</span></span>
 </div>
 <div class="it Q asset-control" data-asset="QQQ">
  <span class="asset-name">QQQ</span>
  <input id="rQ" type="range" min="0" max="100" step="1" aria-label="Deslizador de peso de QQQ">
  <span class="asset-value"><input id="nQ" type="number" min="0" max="100" step="1" aria-label="Porcentaje de QQQ"><span class="asset-percent">%</span></span>
 </div>
 <div class="it B asset-control" data-asset="BRK">
  <span class="asset-name">BRK</span>
  <input id="rB" type="range" min="0" max="100" step="1" aria-label="Deslizador de peso de BRK">
  <span class="asset-value"><input id="nB" type="number" min="0" max="100" step="1" aria-label="Porcentaje de BRK"><span class="asset-percent">%</span></span>
 </div>
 <button id="applyOpt" title="Aplica la mejor combinación histórica para SPY, QQQ y BRK">Óptimo</button><button id="restore" title="Recupera la cartera guardada o la asignación inicial">Cartera</button><button id="equalWeights" title="Distribuye SPY, QQQ y BRK en partes iguales (34/33/33 por precisión entera)">Igual</button><button id="spy100" title="Asigna el 100% de la cartera a SPY">SPY</button><button id="qqq100" title="Asigna el 100% de la cartera a QQQ">QQQ</button><button id="brk100" title="Asigna el 100% de la cartera a BRK">BRK</button><button id="es" class="save-preset" title="Guarda la ponderación actual para próximas consultas">Establecer</button>
</div>
 <div class="gr cartera-grid">
 <div class="consolidado-panel"><div class="graph-head"><div><h3>Consolidado</h3><p id="s3"></p></div><div class="consolidado-tabs" role="group" aria-label="Nivel de detalle de Consolidado"><button id="consolidadoGlobal" class="consolidado-tab" type="button" aria-pressed="true">Global</button><button id="consolidadoSector" class="consolidado-tab" type="button" aria-pressed="false">Sector</button><button id="consolidadoIndustria" class="consolidado-tab" type="button" aria-pressed="false">Industria</button></div></div><div id="g3"></div></div>
 <div class="ponderacion-panel"><div class="weight-head"><div><h3 id="weightTitle">Ponderación</h3><p id="s2"></p></div><div class="weight-head-side"><div class="positions-control"><label for="topN">Posiciones</label><input id="topN" type="number" min="1" max="536" step="1" value="15" inputmode="numeric" aria-label="Cantidad de posiciones visibles en Ponderación"><input id="topNRange" type="range" min="1" max="536" step="1" value="15" aria-label="Deslizador de posiciones visibles en Ponderación"></div><div class="coverage-control"><label for="topCoverage">Cobertura %</label><input id="topCoverage" type="number" min="1" max="100" step="1" value="44" inputmode="numeric" aria-label="Porcentaje de la cartera que debe explicar Ponderación"><input id="topCoverageRange" type="range" min="1" max="100" step="1" value="44" aria-label="Deslizador de cobertura de Ponderación"></div></div></div><div id="g2" role="img" aria-label="Barras apiladas por posición y cobertura acumulada de la cartera"></div></div>
</div>

</section>
<section id="p2" class="view" role="tabpanel" aria-labelledby="nav2" tabindex="-1" style="display:none">
<div class="section-head"><h1>Comparativa</h1><div class="sub">Evolución relativa, rendimiento y riesgo en un mismo período.</div></div>
<div class="ctl cmp-toolbar" id="cc">
  <div class="cmp-toolbar-row cmp-toolbar-series">
   <span class="cmp-toolbar-label">Series</span><span id="chips"></span>
   <label class="it">Otro ETF <select id="cx"></select></label>
   <label class="it">Entrenamiento <span class="cmp-train-stepper"><output id="trainPctValue" class="cmp-train-value" aria-label="Porcentaje de entrenamiento" aria-live="polite">70%</output><input type="hidden" id="trainPct" value="70"><span class="cmp-train-arrows"><button id="trainPctUp" type="button" aria-label="Aumentar entrenamiento 10 puntos" title="Aumentar 10 puntos">▲</button><button id="trainPctDown" type="button" aria-label="Reducir entrenamiento 10 puntos" title="Reducir 10 puntos">▼</button></span></span></label>
   <label class="it cmp-metric">Eje derecho <select id="cmpMetric" aria-label="Métrica adicional del eje derecho"><option value="">Ninguna</option><option value="rr">Eficiencia</option><option value="mdd">Máx. caída</option></select></label>
   <label class="it cmp-delta">Δ <select id="da"></select> menos <select id="db"></select></label>
   <div class="cmp-actions"><button id="ce" title="Guarda esta comparativa como base para las próximas consultas en este navegador">Establecer</button></div>
  </div>
 </div><div class="cmp" id="cmp"><div class="stats-overlay"><div class="cmp-meta cmp-panel-head"><h2>RESULTADOS</h2><span id="cs" class="cmp-panel-meta" role="status" aria-live="polite"></span></div><div id="cf" class="cmp-panel-meta stats-context"></div><table id="ct"></table><aside id="optWeightsOverlay" class="opt-weights-overlay" role="status" aria-live="polite" hidden></aside><div id="opt" hidden aria-hidden="true"></div></div><div class="chart-panel"><div class="chart-tools"><div class="date-controls"><label>Desde <span class="date-field"><input type="text" id="dateFromText" class="date-text" inputmode="numeric" maxlength="10" placeholder="dd/mm/aaaa" autocomplete="off" aria-label="Fecha desde, formato día/mes/aaaa"><button type="button" class="calendar-button" data-date-target="dateFrom" aria-label="Abrir calendario desde"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg></button><input type="date" id="dateFrom" class="date-native" tabindex="-1" aria-hidden="true"></span></label><label>Hasta <span class="date-field"><input type="text" id="dateToText" class="date-text" inputmode="numeric" maxlength="10" placeholder="dd/mm/aaaa" autocomplete="off" aria-label="Fecha hasta, formato día/mes/aaaa"><button type="button" class="calendar-button" data-date-target="dateTo" aria-label="Abrir calendario hasta"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg></button><input type="date" id="dateTo" class="date-native" tabindex="-1" aria-hidden="true"></span></label></div><div id="rangeControls" class="range-controls" aria-label="Período analizado"><button type="button" data-period="1d">1d</button><button type="button" data-period="1w">1s</button><button type="button" data-period="1m">1m</button><button type="button" data-period="3m">3m</button><button type="button" data-period="6m">6m</button><button type="button" data-period="ytd">Año</button><button type="button" data-period="1y">1a</button><button type="button" data-period="3y">3a</button><button type="button" data-period="5y">5a</button><button type="button" data-period="10y">10a</button><button type="button" data-period="all">Todo</button></div></div><button id="cmpRetry" class="cmp-retry" type="button" aria-controls="cch" hidden>Reintentar gráfico</button><div class="chart-wrap"><div id="cch"></div></div></div></div>

</section>
<section id="p6" class="view" role="tabpanel" aria-labelledby="nav6" tabindex="-1" style="display:none">
<div class="section-head"><h1>Ganancias del S&amp;P 500</h1><div class="sub" id="spxSubtitle"></div></div>
<div id="spxError" class="spx-error" role="status" hidden></div>
<div class="spx-card">
<div class="spx-intro"><span id="spxSummary"></span></div>
<div class="spx-controls">
 <div class="date-controls spx-date-controls">
  <label>Desde <span class="date-field"><input type="text" id="spxDateFromText" class="date-text" inputmode="numeric" maxlength="10" placeholder="dd/mm/aaaa" autocomplete="off" aria-label="Fecha desde, formato día/mes/aaaa"><button type="button" class="calendar-button" data-date-target="spxDateFrom" aria-label="Abrir calendario desde"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg></button><input type="date" id="spxDateFrom" class="date-native" tabindex="-1" aria-hidden="true"></span></label>
  <label>Hasta <span class="date-field"><input type="text" id="spxDateToText" class="date-text" inputmode="numeric" maxlength="10" placeholder="dd/mm/aaaa" autocomplete="off" aria-label="Fecha hasta, formato día/mes/aaaa"><button type="button" class="calendar-button" data-date-target="spxDateTo" aria-label="Abrir calendario hasta"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></svg></button><input type="date" id="spxDateTo" class="date-native" tabindex="-1" aria-hidden="true"></span></label>
 </div>
 <div id="spxRangeControls" class="range-controls" aria-label="Período analizado">
  <button type="button" data-spx-period="1d">1d</button><button type="button" data-spx-period="1w">1s</button><button type="button" data-spx-period="1m">1m</button><button type="button" data-spx-period="3m">3m</button><button type="button" data-spx-period="6m">6m</button><button type="button" data-spx-period="ytd">Año</button><button type="button" data-spx-period="1y">1a</button><button type="button" data-spx-period="3y">3a</button><button type="button" data-spx-period="5y">5a</button><button type="button" data-spx-period="10y">10a</button><button type="button" data-spx-period="all" class="active">Todo</button>
 </div>
 <div class="spx-signals" role="group" aria-label="Señales y parámetros de Ganancias">
  <label>Ganancia <select id="spxEarningsMode" aria-label="Tipo de ganancia"><option value="forward" selected>Futura</option><option value="past">Pasada</option></select></label>
  <label title="Compra cuando la Brecha cruza hacia arriba este nivel">Compra ≥ <input type="number" id="spxBuyThreshold" min="0" max="5" step="0.1" value="0.5" aria-label="Umbral absoluto de compra en puntos porcentuales"></label>
  <label title="Venta cuando la Brecha cruza hacia abajo este nivel">Venta ≤ <input type="number" id="spxSellThreshold" min="-5" max="0" step="0.1" value="-0.5" aria-label="Umbral absoluto de venta en puntos porcentuales"></label>
  <span class="spx-fixed-setting" title="La tasa de señal y la posición defensiva usan la Letra del Tesoro de Estados Unidos a 3 meses">Letra 3 meses</span><input type="hidden" id="spxSignalTenor" value="tbill3m">
  <input type="hidden" id="spxStatsWindow" value="total">
  <label title="La línea blanca muestra el último cierre disponible de cada semana; Semanas define el intervalo de cálculo del índice S&P 500.">Semanas <input type="number" id="spxRollingN" min="1" max="5000" step="1" value="52" aria-label="Cantidad de semanas para la variación del precio del índice S&P 500"></label>
    <button type="button" id="spxStatsToggle" class="on" aria-pressed="true" title="Estadísticos históricos siempre visibles" style="display:none" tabindex="-1" aria-hidden="true">Estadísticos</button>
  <button type="button" id="spxSignalsToggle" class="on" aria-pressed="true" title="Oculta o muestra las capas de señales sin modificar los datos ni sus parámetros">Apagar todo</button>
  <button type="button" id="spxEstablecer" disabled title="Guarda el período y todos los parámetros para próximas sesiones">Establecer</button>
 </div>
 </div>
 <div id="spxCombined" class="spx-chart" role="img" aria-label="Precio y ganancia del S&amp;P 500 con escalas independientes; Brecha, variación del precio y ganancias en ejes derechos separados"></div>
</section>
<section id="p8" class="view" role="tabpanel" aria-labelledby="nav8" tabindex="-1" style="display:none">
 <div class="section-head"><h1>Volatilidad</h1><div class="sub" id="volSubtitle">Retorno total neto futuro del S&amp;P 500 según el nivel de volatilidad.</div></div>
 <div id="volError" class="vol-error" role="status" hidden></div>
 <div class="vol-toolbar">
  <span class="vol-series-label">VIX · S&amp;P 500</span>
  <label>Umbral <input id="volThreshold" type="number" min="1" max="100" step="1" value="20"></label>
  <input id="volThresholdRange" type="range" min="1" max="100" step="1" value="20" aria-label="Deslizador del umbral de volatilidad">
  <button id="volCurrent" type="button" aria-pressed="false">VIX actual</button>
  <span id="volThresholdShare" aria-live="polite"></span>
  <label class="vol-check"><input id="volShowSPX" type="checkbox"> S&amp;P 500 en eje derecho</label>
  <span id="volLatest" aria-live="polite"></span>
 </div>
 <div class="vol-top-grid">
  <article class="vol-card"><header><b>Volatilidad histórica y zonas sobre el umbral</b><span id="volCoverage"></span></header><div id="volChart" role="img" aria-label="Evolución histórica del indicador de volatilidad"></div></article>
  <article class="vol-card"><header><b id="volDiffTitle">Diferencia frente a la media histórica</b><label class="vol-horizon">Horizonte <select id="volDiffHorizon"><optgroup label="Horizontes cortos"><option value="1">1 día</option><option value="5">1 semana</option><option value="21">1 mes</option><option value="63">3 meses</option><option value="126">6 meses</option></optgroup><optgroup label="Horizontes largos"><option value="252" selected>1 año</option><option value="504">2 años</option><option value="756">3 años</option><option value="1008">4 años</option><option value="1260">5 años</option><option value="2520">10 años</option></optgroup></select></label></header><div id="volDiffChart" role="img" aria-label="Diferencia de retorno futuro entre volatilidad elevada y baja"></div></article>
 </div>
 <article class="vol-card vol-main-card">
  <header><b id="volMainTitle">Bloques de volatilidad y estrés acumulado</b></header>
  <div class="vol-table-scroll"><table id="volMainTable"></table></div>
 </article>
</section>

<section id="p4" class="view" role="tabpanel" aria-labelledby="nav4" tabindex="-1" style="display:none">
<div class="section-head"><h1 id="privadosTitle">__TITULO_PRIVADOS__</h1><div class="sub">Directorio oficial de subsidiarias de Berkshire Hathaway; conteo por nombre enlazado único, no por entidad legal. <a href="https://www.berkshirehathaway.com/subs/sublinks.html" target="_blank" rel="noopener noreferrer" title="Abrir directorio oficial de subsidiarias">Abrir directorio</a>.</div></div>
<ol class="sb">__SUBS__</ol>
</section>
<section id="p5" class="view" role="tabpanel" aria-labelledby="nav5" tabindex="-1" style="display:none">
<div class="section-head"><h1 id="brkFinTitle">Resultados</h1><div class="sub brk-fin-meta"><span class="brk-fin-brand">Berkshire Hathaway</span><span id="brkFinSub"></span><span class="flow-note" id="brkFinNote"></span></div></div>
<div id="brkFlow"></div>

</section>


</main>

<div id="screenHelpBackdrop" class="screen-help-backdrop" hidden aria-hidden="true">
 <section class="screen-help-dialog" role="dialog" aria-modal="true" aria-labelledby="screenHelpTitle" aria-describedby="screenHelpLead">
  <header class="screen-help-header">
   <div class="screen-help-heading">
    <span class="screen-help-kicker">GUÍA DE USO</span>
    <h2 id="screenHelpTitle">Más información</h2>
    <p id="screenHelpLead"></p>
   </div>
   <button id="screenHelpClose" class="screen-help-close" type="button" aria-label="Cerrar ayuda">×</button>
  </header>
  <div class="screen-help-grid">
   <article class="screen-help-card"><h3>Para qué sirve</h3><div class="screen-help-card-body" id="screenHelpPurpose"></div></article>
   <article class="screen-help-card"><h3>Cómo interpretar la información</h3><div class="screen-help-card-body" id="screenHelpReading"></div></article>
   <article class="screen-help-card"><h3>Premisas y limitaciones</h3><div class="screen-help-card-body" id="screenHelpPremises"></div></article>
   <article class="screen-help-card"><h3>Fuentes y fechas</h3><div class="screen-help-card-body"><div id="screenHelpSources"></div><p><a id="screenHelpMethodLink" href="https://github.com/maurosimeonoff/InversionRacional/blob/main/README.md#metodologia-y-criterios-de-calculo" target="_blank" rel="noopener noreferrer">Metodología completa · fórmulas, fuentes y limitaciones</a></p></div></article>
  </div> </section>
</div>

</div>

<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<script>
(async function(){

const $=id=>document.getElementById(id);
const FIN_SPLASH_LOADER_MIN_MS=1800;
const finSplashLoaderInicio=performance.now();
window.__IR_SPLASH_LOADER_STARTED_AT=finSplashLoaderInicio;
const finSplashEstadoTemprano=window.__IR_WELCOME_EARLY||(window.__IR_WELCOME_EARLY={paused:false,onToggle:null});
let finSplash=$('finSplash');
let finSplashPausado=!!finSplashEstadoTemprano.paused,finSplashCerrado=false,finSplashListo=false,finSplashUltimoTick=0,finSplashFrame=0;
let finSplashDuracion=12000,finSplashRestante=finSplashDuracion;
const FIN_SPLASH_FADE_MS=1000;
function pintarCuentaInicio(){
 const segundos=Math.ceil(finSplashRestante/1000);
 const numero=$('finSplashSeconds'),arco=$('finSplashCount'),pausa=$('finSplashPause'),etiqueta=$('finSplashPauseLabel');
 if(numero)numero.textContent=String(Math.max(0,segundos));
 if(arco)arco.style.setProperty('--progress',Math.max(0,Math.min(100,finSplashRestante/finSplashDuracion*100))+'%');
 if(etiqueta)etiqueta.textContent=finSplashCerrado?'Ingresando':(finSplashPausado?'Reanudar lectura':'Pausar lectura');
 if(pausa)pausa.setAttribute('aria-label',finSplashCerrado?'Ingresando':(finSplashPausado?'Reanudar lectura':'Pausar lectura'));
 if(finSplash){finSplash.classList.toggle('is-paused',finSplashPausado);finSplash.classList.toggle('is-finishing',finSplashCerrado||(!finSplashPausado&&finSplashRestante<=FIN_SPLASH_FADE_MS));}
}
finSplashEstadoTemprano.onToggle=()=>{
 if(finSplashCerrado)return;
 finSplashPausado=!finSplashPausado;
 finSplashEstadoTemprano.paused=finSplashPausado;
 finSplashUltimoTick=0;
 pintarCuentaInicio();
 const estado=$('finSplashStatus');
 if(estado)estado.textContent=finSplashPausado?'':(finSplashListo?'Ingresás en unos segundos':'Cargando…');
 if(!finSplashPausado)iniciarCuentaInicio();
 else if(finSplashFrame){cancelAnimationFrame(finSplashFrame);finSplashFrame=0;}
};
const CITAS_SHA256='__CITAS_SHA256__';
const CITAS_URL='/InversionRacional/buffett_citas.json?v=__CITAS_SHA256__';
let CITAS_BUFFETT=Array.isArray(window.__IR_INLINE_PAYLOAD?.CITAS_BUFFETT)?window.__IR_INLINE_PAYLOAD.CITAS_BUFFETT:null;
let CITA_BUFFETT_ACTUAL=null,finSplashDatosListos=false,finSplashAppInicializada=false;
function prepararCuentaInicio(){
 if(finSplashListo||!finSplashDatosListos||!CITA_BUFFETT_ACTUAL)return;
 const palabras=(CITA_BUFFETT_ACTUAL.text||'').trim().split(/\s+/).filter(Boolean).length;
 finSplashDuracion=Math.max(12000,Math.min(24000,Math.round(palabras/3.3*1000)+6500));
 finSplashRestante=finSplashDuracion;
 finSplashListo=true;
 const estado=$('finSplashStatus');
 if(estado)estado.textContent=finSplashPausado?'':'Ingresás en unos segundos';
 pintarCuentaInicio();
 if(finSplashAppInicializada&&!finSplashPausado)window.setTimeout(iniciarCuentaInicio,180);
}
const PROMESA_CITAS_BUFFETT=(async()=>{
 if(CITAS_BUFFETT)return CITAS_BUFFETT;
 const respuesta=await fetch(CITAS_URL,{credentials:'same-origin'});
 if(!respuesta.ok)throw new Error('HTTP '+respuesta.status);
 const bytes=await respuesta.arrayBuffer();
 if(!window.crypto||!window.crypto.subtle)throw new Error('El navegador no permite verificar SHA-256.');
 const huella=await window.crypto.subtle.digest('SHA-256',bytes);
 const hashReal=Array.from(new Uint8Array(huella),b=>b.toString(16).padStart(2,'0')).join('');
 if(hashReal!==CITAS_SHA256)throw new Error('El banco de citas no coincide con la versión de esta página.');
 const citas=JSON.parse(new TextDecoder('utf-8').decode(bytes));
 if(!Array.isArray(citas)||citas.length<40)throw new Error('El banco independiente no cumple el esquema esperado.');
 return citas;
})().then(citas=>{
 if(Array.isArray(citas)&&citas.length){
  CITAS_BUFFETT=citas;
  if(!CITA_BUFFETT_ACTUAL){
   CITA_BUFFETT_ACTUAL=mostrarCitaBuffett(citas);
   prepararCuentaInicio();
  }
 }
 return citas;
}).catch(error=>{
 console.warn('No se pudo cargar el banco independiente de Buffett:',error);
 return null;
});
const PAYLOAD_SHA256='__PAYLOAD_SHA256__';
const PAYLOAD_URL='/InversionRacional/ultima_publicacion.json?v=__PAYLOAD_SHA256__';
const PAYLOAD_GZIP_URL='/InversionRacional/ultima_publicacion.json.gz?v=__PAYLOAD_SHA256__';
async function obtenerPayloadBytes(){
 if(typeof DecompressionStream==='function'){
  try{
   const comprimido=await fetch(PAYLOAD_GZIP_URL,{credentials:'same-origin'});
   if(comprimido.ok){
    const flujo=comprimido.body.pipeThrough(new DecompressionStream('gzip'));
    return await new Response(flujo).arrayBuffer();
   }
  }catch(error){console.warn('Payload gzip no disponible; se usa JSON plano.',error);}
 }
 const respuesta=await fetch(PAYLOAD_URL,{credentials:'same-origin'});
 if(!respuesta.ok)throw new Error('HTTP '+respuesta.status);
 return await respuesta.arrayBuffer();
}
let payload=window.__IR_INLINE_PAYLOAD||null;
try{
 if(!payload){
  const bytes=await obtenerPayloadBytes();
  if(!window.crypto||!window.crypto.subtle)throw new Error('El navegador no permite verificar la integridad SHA-256.');
  const huella=await window.crypto.subtle.digest('SHA-256',bytes);
  const hashReal=Array.from(new Uint8Array(huella),b=>b.toString(16).padStart(2,'0')).join('');
  if(hashReal!==PAYLOAD_SHA256)throw new Error('El archivo de datos no coincide con la versión de esta página.');
  payload=JSON.parse(new TextDecoder('utf-8').decode(bytes));
 }
 if(!payload||payload.schema!==1||!payload.D||!payload.meta||!payload.PX||!payload.BRK_FIN||!payload.SPX||!payload.VOL||!payload.AYUDA_FUENTES||!Array.isArray(payload.CITAS_BUFFETT))throw new Error('El archivo de datos no cumple el esquema esperado.');
}catch(error){
 console.error('No se pudieron cargar los datos de Inversión racional:',error);
 const status=$('finSplashStatus');
 if(status)status.textContent='No se pudo cargar';
 const pausa=$('finSplashPause');if(pausa)pausa.disabled=true;
 const reintentar=document.createElement('button');
 reintentar.type='button';reintentar.className='fin-splash-enter';reintentar.textContent='Reintentar carga';
 reintentar.addEventListener('click',()=>window.location.reload());
 const controles=document.querySelector('.fin-splash-controls');
 if(controles)controles.appendChild(reintentar);
 return;
}
const D=payload.D,M=payload.meta,PX=payload.PX,BF=payload.BRK_FIN,SPX=payload.SPX,VOL=payload.VOL,
 AYUDA_FUENTES=payload.AYUDA_FUENTES;
if(!CITA_BUFFETT_ACTUAL&&Array.isArray(payload.CITAS_BUFFETT)){
 CITAS_BUFFETT=payload.CITAS_BUFFETT;
 CITA_BUFFETT_ACTUAL=mostrarCitaBuffett(CITAS_BUFFETT);
}
finSplashDatosListos=true;
prepararCuentaInicio();
const estadoInicial=$('finSplashStatus');if(estadoInicial)estadoInicial.textContent=finSplashPausado?'':'Ingresás en unos segundos';
// Regla de mantenimiento: cada cambio funcional o visual de una pantalla exige actualizar su ayuda antes de publicar.
const AYUDA_PANTALLAS={
  1:{
    titulo:'Cartera',
    bajada:'Medí la exposición económica final que surge de combinar SPY, QQQ y Berkshire Hathaway.',
    para:'<ul><li><b>Cartera:</b> ajustá SPY, QQQ y BRK con el deslizador o el porcentaje dentro de cada ficha. SPY usa violeta, QQQ rosa y BRK marfil; esos colores identifican el tramo completado y el botón que asigna el 100%. Los pesos siempre suman 100%; Igual distribuye 34/33/33. Guardá con Establecer.</li><li>La vista desarma las tenencias de los ETF y de BRK para mostrar qué empresas explican la exposición final, más efectivo, instrumentos especiales y Privados. Las clases cotizadas de un mismo emisor se consolidan; Alphabet Clase A y C se resuelven por su denominación oficial y se confirman con el CUSIP o ticker correspondiente en la API de Invesco del mismo corte.</li></ul>',
    lectura:'<ul><li><b>Ponderación:</b> las barras apiladas desglosan cada posición por aportes de SPY, QQQ y BRK; la línea indica cobertura acumulada. Elegí cantidad de posiciones y cobertura; el porcentaje se aplica al confirmar y el campo puede quedar vacío mientras editás. El eje derecho está en porcentaje.</li><li><b>Consolidado:</b> Global inicia con el anillo y pasa a Sector a los 7 segundos si no elegís otra vista. Global, Sector e Industria permiten navegar hasta Empresas; navegar no modifica los pesos. En escritorio ambos paneles mantienen 50/50 en todos los niveles. El texto adapta su contraste y oculta etiquetas menores a 12 px. Las etiquetas de peso muestran un decimal; el tooltip conserva dos para no ocultar posiciones pequeñas.</li></ul>',
    premisas:'<ul><li><b>Aporte:</b> peso en la fuente × peso de cartera. <b>SPY:</b> Daily debe coincidir con Fund Top Holdings y sus diez mayores pesos (±0,05 puntos). <b>QQQ:</b> DNG mensual oficial primario; fecha efectiva y pesos dinámicos. Diario/CUSIP son respaldos; All Holdings/CSV, contraste.</li><li><b>BRK:</b> se sustituye su posición en SPY. El 13F/excepciones se valúa a precios de mercado de CNBC del último cierre disponible; capitalización concilia con acciones A/B del 10-Q (≤0,50%). <b>Privados</b> es el residuo entre capitalización, posiciones públicas y efectivo neto; no una tasación. Se conservan pesos originales, sin reescalar. Si falla el balance oficial o cualquier etapa de captura/control BRK, se conserva el último paquete íntegro validado y se advierte; no se mezclan cortes. <b>QQQ:</b> mensual primario; diario y CUSIP, respaldos. Se validan cartera completa, recuento, suma, seis decimales e identidad. Alphabet genérico solo se acepta si CUSIP/ticker confirman la clase; las contradicciones se rechazan. Alphabet Clase A (02079K305) y Clase C (02079K107) se consolidan bajo «Alphabet». Las equivalencias verificadas FOX/FOXA, NWS/NWSA y BRK.A/BRK.B también se consolidan. Colaterales, efectivo sintético y dividendos retenidos integran Efectivo; futuros netean con signo. Yahoo Finance usa únicamente el último cierre completo de NYSE; la rueda abierta se excluye. Las edades se calculan en días calendario de Buenos Aires y se actualizan al abrir la ayuda. Cuando una referencia diaria supera cuatro días, solo el contador de días se resalta en rojo tenue; la fecha efectiva no cambia. La antigüedad es informativa; se rechazan fechas futuras e inconsistencias. Si State Street no entrega o no logra conciliar la captura completa de SPY, se conserva la última composición oficial validada con sus fechas originales. Si Invesco no entrega una composición completa, se conserva la última tabla validada con su fecha original; los precios disponibles se actualizan por separado y se informa el desfase.</li></ul>'
  },
  2:{
    titulo:'Comparativa',
    bajada:'Compará crecimiento, rendimiento y riesgo sobre un período común y con supuestos homogéneos.',
    para:'<ul><li>Elegí las series y el intervalo. Ajustá el porcentaje de historia destinado al entrenamiento con las flechas, en pasos de 10 puntos entre 0% y 90%. Con 0%, el resultado es de punta a punta y Óptimo no se calcula. Cuando hay al menos 2 años de entrenamiento y 6 meses de prueba, el período restante se evalúa fuera de muestra; en rangos menores, la prueba no está disponible y se indica expresamente.</li><li>«Óptimo» calcula los pesos de SPY, QQQ y BRK; «Igual» distribuye el capital en partes iguales y «Cartera» conserva la asignación guardada. El anillo muestra la distribución del Óptimo. «Eje derecho» permite sumar una sola serie de Eficiencia o Máx. caída; queda apagado por defecto.</li></ul>',
    lectura:'<ul><li>Base 100 compara la evolución patrimonial desde un inicio común; no representa niveles nominales. La tabla separa retorno, riesgo y eficiencia; sus encabezados y valores mantienen 11 px en escritorio. El selector del eje derecho agrega, de forma excluyente, Eficiencia o Máx. caída calculadas en ventana expansiva, sin adelantar información futura. La línea conserva el color de cada cartera y se presenta punteada.</li><li>La Eficiencia es el retorno anualizado en exceso de la desviación negativa anualizada, expresado como porcentaje. Máx. caída es la mayor pérdida desde un máximo previo alcanzado desde el inicio de la ventana. Ambas series evolucionan a medida que se incorporan nuevos cierres. El encabezado informa fechas efectivas y duración total del tramo; debajo se distingue la duración de la prueba fuera de muestra cuando está disponible.</li></ul>',
    premisas:'<ul><li>Las métricas adicionales se calculan desde la base efectiva del gráfico: comienzo del rango o inicio del tramo de prueba. En cada fecha utilizan solo los cierres disponibles hasta ese día. La Eficiencia aplica el retorno anualizado dividido por la desviación negativa anualizada, menos uno; Máx. caída mide el retroceso acumulado desde el máximo alcanzado. Si no hay observaciones suficientes, la línea queda sin dato.</li><li>La optimización no permite posiciones vendidas, rebalancea anualmente y descuenta una fricción del 0,1815% sobre el volumen operado. Simulación retrospectiva; no es recomendación. El uso de ETF vigentes puede introducir sesgo de supervivencia; el 65% neto de distribuciones es un supuesto del modelo, no una liquidación fiscal individual.</li></ul>'
  },
  4:{
    titulo:'Privados',
    bajada:'Identificá los negocios que Berkshire Hathaway incluye en su directorio corporativo público.',
    para:'<ul><li>El listado reúne las compañías enlazadas por Berkshire y permite abrir la página de referencia de cada negocio. La actualización depende del directorio que publica la propia compañía.</li><li>El conteo se hace por nombre enlazado único: no equivale necesariamente al número de sociedades legales, plantas, marcas o unidades operativas.</li></ul>',
    lectura:'<ul><li>Una subsidiaria puede tener accionistas minoritarios y puede compartir su propiedad con otros accionistas. Control no implica propiedad económica del 100% ni que todo su resultado le corresponda.</li><li>La lista permite reconocer actividades y marcas del grupo, pero no ordena las compañías por ventas, rentabilidad, valor o importancia estratégica.</li></ul>',
    premisas:'<ul><li>El directorio puede omitir asociadas, emprendimientos conjuntos y participaciones cotizadas. Las casas comerciales japonesas, por ejemplo, son participaciones bursátiles y no subsidiarias de este listado.</li><li>No es una valuación: no informa porcentaje económico exacto, ventas, activos, deuda ni valor de mercado de cada negocio. Para analizar propiedad y resultados hacen falta los informes correspondientes.</li></ul>'
  },
  5:{
    titulo:'Resultados de Berkshire Hathaway',
    bajada:'Seguí la conciliación de ingresos, gastos y resultados del último trimestre publicado por Berkshire Hathaway.',
    para:'<ul><li>El diagrama conecta los ingresos y gastos operativos con el resultado consolidado, mostrando también las ganancias o pérdidas de inversiones cuando corresponde.</li><li>La comparación utiliza el mismo trimestre del año anterior para reducir distorsiones estacionales. La fecha y el período del informe utilizado se identifican junto al gráfico.</li></ul>',
    lectura:'<ul><li>El ancho de cada flujo representa su importe del trimestre actual. Los nodos muestran el nombre de cada partida y su variación porcentual interanual, redondeada al entero; el tooltip conserva esa misma variación, sin duplicar los importes actuales y anteriores. La comparación utiliza el mismo trimestre del año previo.</li><li>Los segmentos de ingresos se ordenan dinámicamente de mayor a menor según el importe del trimestre actual, con el de mayor peso arriba y sin prioridad fija. El violeta identifica los ingresos, el verde los resultados positivos y el coral los costos e impuestos; el color orienta la lectura, pero solo el ancho representa importes. El margen operativo relaciona el resultado operativo con los ingresos. Las variaciones de inversiones pueden mover mucho el resultado neto sin reflejar un cambio equivalente en la rentabilidad recurrente.</li></ul>',
    premisas:'<ul><li>Se prioriza el último informe trimestral oficial disponible y se compara con el trimestre equivalente del ejercicio anterior. Las cifras conservan la definición y el alcance con que fueron reportadas.</li><li>Es una representación contable simplificada, no un estado de flujo de efectivo, flujo de caja libre ni una valuación. Cuando una partida impide una conciliación completa, la vista limita el diagrama y conserva las cifras informadas.</li></ul>'
  },
  6:{
    titulo:'Ganancias del S&P 500',
    bajada:'Brecha de valoración, precio del índice y señales manuales en un gráfico conjunto con escalas independientes.',
    para:'<ul><li>La <b>Brecha</b> compara la rentabilidad de las ganancias futuras con la tasa de la Letra del Tesoro de EE. UU. a 3 meses. Configurá manualmente los umbrales absolutos de <b>Compra</b> y <b>Venta</b>; no se optimizan automáticamente.</li><li><b>Semanas</b> define el horizonte de la variación del precio nominal del S&amp;P 500. La leyenda permite ocultar cada capa por separado y <b>Apagar todo</b> oculta todas las señales a la vez, sin afectar las series base.</li></ul>',
    lectura:'<ul><li>La línea blanca es el precio nominal del S&amp;P 500, sin dividendos; las barras muestran su variación en N semanas, desde cero, verde si es positiva y roja si es negativa. La escala del eje usa etiquetas verdes arriba de cero y rojas debajo. N se limita a las semanas con cierre disponible.</li><li>En la vista Futura, la tasa DTB3 se prolonga doce meses como línea rosa punteada, al mismo nivel del último rendimiento real válido; es una hipótesis visual constante, no un pronóstico. La referencia horizontal punteada de variación coincide con su último valor real. La mediana histórica de Brecha es descriptiva; los marcadores Compra/Venta responden a los umbrales manuales. <b>Apagar todo</b> alterna entre ocultar y mostrar umbrales, barras, mediana histórica, marcadores, zonas y anotaciones de señales; Precio, ganancias, Brecha y tasas permanecen visibles y los parámetros no se modifican. Precio, ganancias y P/G se muestran como enteros; E/P, Brecha y variación semanal, con un decimal. El resumen superior conserva una sola línea y cuerpo de 12 px incluso en ventanas de escritorio bajas; el exceso de texto se trunca visualmente sin alterar los datos.</li></ul>',
    premisas:'<ul><li>El horizonte inicial es <b>52 semanas</b> y queda guardado con las preferencias. La variación usa cierres semanales del índice, no el retorno total de SPY.</li><li>Los umbrales de Compra y Venta son manuales, se expresan como diferenciales absolutos de Brecha y no pueden superponerse. La mediana histórica no activa operaciones; las señales son descriptivas y no constituyen una recomendación operativa.</li></ul>'
  },
  8:{
    titulo:'Volatilidad',
    bajada:'Compara el retorno total neto futuro del S&amp;P 500 según el nivel histórico del VIX y permite separar regímenes de volatilidad con un umbral dinámico.',
    para:'<ul><li>El umbral se inicia en el último cierre VIX de Cboe y se puede modificar con el campo numérico o el deslizador. El botón <b>VIX actual</b> queda activo mientras el umbral coincide con el último cierre redondeado; al cambiarlo, se desactiva.</li><li>La frecuencia se calcula sobre las fechas con cierre VIX y precio del S&amp;P 500 coincidentes. La clasificación se presenta como <b>Mayor o igual al umbral</b> y <b>Menor al umbral</b>.</li></ul>',
    lectura:'<ul><li><b>Tabla única:</b> distribuye cada observación coincidente en cinco bloques excluyentes: VIX hasta 20, superior a 20 y hasta 30, superior a 30 y hasta 40, superior a 40 y hasta 50 y superior a 50. Muestra casos, participación y porcentaje acumulado de la muestra. Los retornos de cada bloque se expresan como diferencia respecto de la media histórica del mismo horizonte; cada celda informa su cantidad de retornos completos.</li><li>Las filas de estrés ≥20, ≥30, ≥40 y ≥50 son acumulativas y se calculan sobre las mismas observaciones, sin duplicarlas en los bloques. Las condiciones Mayor/Menor conservan el umbral editable y el estado VIX actual; el gráfico compara los cinco bloques. Los horizontes incluyen 1 día, 1 semana, 1 mes, 3 meses, 6 meses y 1, 2, 3, 4, 5 y 10 años, todos medidos en ruedas de mercado. La columna elegida se resalta. Retornos y diferenciales se muestran con un decimal; el VIX conserva dos decimales.. Los encabezados y valores principales de la tabla usan 11 px; las aclaraciones secundarias dentro de las celdas conservan 10 px para mantener legible la tabla completa en escritorio.</li></ul>',
    premisas:'<ul><li>El VIX oficial comienza el 02/01/1990; 1979–1989 es contexto del histórico de precios del S&amp;P 500, no historia del VIX. En el payload auditado hay 9,342 cierres VIX y 9,307 fechas coincidentes con precios diarios del S&amp;P 500. Las 35 fechas VIX sin precio coincidente se excluyen de la muestra común; la frecuencia, los cinco bloques y los retornos usan las mismas 9,307 observaciones.</li><li>Los horizontes se miden en ruedas de mercado y se superponen; no son observaciones independientes ni evidencia causal. La cantidad de retornos completos puede variar entre horizontes. Desde 1993 se usa SPY con distribuciones netas; antes, precio del índice más dividendos Shiller aproximados. El 35% de retención es un supuesto sobre distribuciones, no una tasa fiscal personal. La antigüedad del histórico VIX no lo invalida por cantidad de ruedas; se conserva su fecha efectiva y solo se rechazan fechas inválidas o futuras e históricos incompletos o inconsistentes.</li></ul>'
  }
};
const ayudaEsc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;').replace(/'/g,'&#39;');
function ayudaEnlace(url,texto){
  const u=String(url||'');
  if(!/^https:\/\//i.test(u))return ayudaEsc(texto);
  return '<a href="'+ayudaEsc(u)+'" target="_blank" rel="noopener noreferrer">'+ayudaEsc(texto)+'</a>';
}
function diasDesdeFecha(fechaISO,ahora=new Date()){
  const m=String(fechaISO||'').match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if(!m)return null;
  const partes=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Argentina/Buenos_Aires',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(ahora);
  const p=Object.fromEntries(partes.map(x=>[x.type,x.value]));
  const hoy=Date.UTC(Number(p.year),Number(p.month)-1,Number(p.day));
  return Math.max(0,Math.floor((hoy-Date.UTC(Number(m[1]),Number(m[2])-1,Number(m[3])))/864e5));
}
function ayudaFecha(nombre){
  const f=(AYUDA_FUENTES&&AYUDA_FUENTES[nombre])||{};
  const valor=String(f.fecha||'');
  const texto=valor.replace(/·\s*\d+\s*d(?::\s*verificar)?/g,'').trim();
  if(!texto)return 'fecha no disponible';
  const diaria=['SPY · State Street','QQQ · Invesco','Yahoo Finance','BRK · Japón','BRK · capitalización'].includes(nombre);
  let indice=0;
  return texto.split(/(\d{2}\/\d{2}\/\d{2,4})/).map(parte=>{
    const m=parte.match(/^(\d{2})\/(\d{2})\/(\d{2,4})$/);
    if(!m)return ayudaEsc(parte);
    const posicion=indice++;
    const anio=Number(m[3])<100?2000+Number(m[3]):Number(m[3]);
    const fechaISO=String(anio).padStart(4,'0')+'-'+m[2]+'-'+m[1];
    const dias=diasDesdeFecha(fechaISO);
    if(dias===null)return ayudaEsc(parte);
    // Solo las referencias diarias se resaltan en rojo tenue al superar cuatro días; 13F y balances son trimestrales.
    const umbral=(diaria||(nombre==='BRK · acciones'&&posicion===2))?4:0;
    const alerta=umbral>0&&dias>umbral;
    return ayudaEsc(parte)+' <span class="data-age'+(alerta?' w':'')+'" data-age="" data-date="'+fechaISO+'" data-threshold="'+umbral+'">· '+dias+' d</span>';
  }).join('');
}
function ayudaLinkFuente(nombre,alternativa,etiqueta){
  const f=(AYUDA_FUENTES&&AYUDA_FUENTES[nombre])||{};
  return ayudaEnlace(f.url||alternativa,etiqueta||nombre);
}
function ayudaFechaPrecios(){ return ayudaFecha('Yahoo Finance'); }
function ayudaFuentes(n){
  const consulta=ayudaEsc((M&&M.consulta)||'s/d');
  if(n===1){
    return '<ul>'+
      '<li>SPY: '+ayudaLinkFuente('SPY · State Street','https://www.ssga.com/ch/fr/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy')+' · '+ayudaFecha('SPY · State Street')+'; QQQ: '+ayudaLinkFuente('QQQ · Invesco','https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF','Invesco · cartera oficial')+' · '+ayudaEnlace('https://www.invesco.com/qqq-etf/en/about.html','ficha del ETF')+' · '+ayudaFecha('QQQ · Invesco')+'; Yahoo: '+ayudaLinkFuente('Yahoo Finance','https://finance.yahoo.com/')+' · '+ayudaFecha('Yahoo Finance')+' (último cierre completo NYSE).</li>'+
      '<li>BRK: 13F '+ayudaFecha('BRK · acciones')+'; '+ayudaLinkFuente('CNBC','https://www.cnbc.com/berkshire-hathaway-portfolio/')+'; A/B 10-Q '+ayudaFecha('BRK · acciones A/B')+'; Japón '+ayudaFecha('BRK · Japón')+'; efectivo bruto/neto '+ayudaFecha('BRK · efectivo bruto')+' / '+ayudaFecha('BRK · efectivo neto')+'; capitalización '+ayudaFecha('BRK · capitalización')+'; 13F-HR SEC: '+ayudaEnlace('https://www.sec.gov/Archives/edgar/data/1067983/000119312526463399/0001193125-26-463399-index.html','presentación')+' · '+ayudaEnlace('https://www.sec.gov/Archives/edgar/data/1067983/000119312526463399/60471.html','tabla')+'; '+ayudaEnlace('https://www.berkshirehathaway.com/reports.html','informes oficiales')+'.</li>'+
      '</ul><p>Sector/industria: '+ayudaEnlace('https://www.msci.com/our-solutions/indexes/gics','GICS')+', State Street y Yahoo. Consulta: '+consulta+'. Fechas independientes; NYSE: feriados y cierres anticipados.</p>';
  }
  if(n===2){
    return '<ul>'+
      '<li>Precios y distribuciones: '+ayudaEnlace('https://finance.yahoo.com/','Yahoo Finance')+'; último cierre incluido '+ayudaFechaPrecios()+'. Los retornos contemplan distribuciones netas del supuesto del modelo.</li>'+
      '<li>Se supone una retención del 35% sobre distribuciones, no sobre precios. El '+ayudaEnlace('https://www.irs.gov/individuals/international-taxpayers/federal-income-tax-withholding-and-reporting-on-other-kinds-of-us-source-income-paid-to-nonresident-aliens','IRS')+' informa una tasa general del 30% para no residentes, sujeta a tratados y excepciones.</li>'+
      '</ul>';
  }
  if(n===4){
    return '<ul><li>Fuente: '+ayudaEnlace('https://www.berkshirehathaway.com/subs/sublinks.html','directorio oficial de Berkshire Hathaway')+'. Consulta: '+consulta+' (Buenos Aires).</li></ul>';
  }
  if(n===8){
    const fuentes=VOL&&VOL.sources||{},vix=fuentes.vix||{};
    return '<ul><li>VIX: '+ayudaEnlace('https://www.cboe.com/tradable_products/vix/vix_historical_data','Cboe · histórico oficial')+' · cobertura '+ayudaEsc(vix.from||'s/d')+' a '+ayudaEsc(vix.latest||'s/d')+'; última revisión '+ayudaEsc(vix.checked_at||'s/d')+'.</li><li>Retorno del S&amp;P 500: '+ayudaEnlace('https://finance.yahoo.com/','Yahoo Finance · ^GSPC y SPY')+'; dividendos históricos previos a 1993: Shiller Data; metodología neta al 65% de distribuciones.</li></ul>';
  }
  if(n===5){
    const url=BF&&BF.fuente?BF.fuente:'https://www.berkshirehathaway.com/reports.html';
    return '<ul>'+
      '<li>Informe utilizado: '+ayudaEnlace(url,(BF&&BF.periodo)||'último informe trimestral')+'; comparación: '+ayudaEsc((BF&&BF.comparacion)||'período interanual')+'.</li>'+
      '<li>Índice de informes: '+ayudaEnlace('https://www.berkshirehathaway.com/reports.html','Berkshire Hathaway')+'. Consulta: '+consulta+' (Buenos Aires).</li>'+
      '</ul>';
  }
  const factset=SPX&&SPX.source_url?ayudaEnlace(SPX.source_url,'PDF FactSet'):'último informe FactSet disponible';
  const fechaInforme=ayudaEsc((SPX&&SPX.report_date)||'s/d');
  const partesFecha=String((SPX&&SPX.report_date)||'').split('/');
  const anioInforme=Number(partesFecha[2])<100?2000+Number(partesFecha[2]):Number(partesFecha[2]);
  const antiguedadInforme=partesFecha.length===3&&partesFecha.every(x=>Number.isFinite(Number(x)))?Math.max(0,Math.floor((Date.UTC(new Date().getFullYear(),new Date().getMonth(),new Date().getDate())-Date.UTC(anioInforme,Number(partesFecha[1])-1,Number(partesFecha[0])))/86400000)):null;
  return '<ul>'+
    '<li>Informe utilizado: '+factset+' · '+fechaInforme+(antiguedadInforme===null?'':' · '+antiguedadInforme+' días')+'. El histórico combina Yardeni (1979–1987), FED/LSEG (1988–2017) y FactSet desde 2017.</li>'+ 
    '<li>Tasa de liquidez: '+ayudaEnlace('https://fred.stlouisfed.org/series/DTB3','FRED DTB3 · Letra del Tesoro de Estados Unidos a 3 meses')+'. La proyección de Brecha mantiene constante durante 12 meses el último rendimiento observado; no representa una curva de futuros ni un pronóstico de tasa.</li>' +
    '<li>Auditoría descargable: '+ayudaEnlace('https://github.com/maurosimeonoff/InversionRacional/blob/main/docs/ganancias_sp500_auditoria.csv','observaciones y metadatos por fecha')+'. Cobertura: '+ayudaEsc((SPX&&SPX.from)||'s/d')+' a '+ayudaEsc((SPX&&SPX.to)||'s/d')+'.</li>'+
    '</ul>';
  }

let focoPrevioAyuda=null;
function abrirAyudaPantalla(){
  const spec=AYUDA_PANTALLAS[tab];
  const modal=$('screenHelpBackdrop');
  if(!spec||!modal)return;
  focoPrevioAyuda=document.activeElement;
  $('screenHelpTitle').textContent='Ayuda · '+spec.titulo;
  $('screenHelpLead').textContent=spec.bajada;
  $('screenHelpPurpose').innerHTML=spec.para;
  $('screenHelpReading').innerHTML=spec.lectura;
  $('screenHelpPremises').innerHTML=spec.premisas;
  $('screenHelpSources').innerHTML=ayudaFuentes(tab);
  actualizarAntiguedad();
  modal.hidden=false;modal.setAttribute('aria-hidden','false');
  const nav=document.querySelector('.nav'),pages=document.querySelector('.pages');
  if(nav)nav.setAttribute('aria-hidden','true');
  if(pages)pages.setAttribute('aria-hidden','true');
  $('screenHelpClose').focus();
}
function cerrarAyudaPantalla(){
  const modal=$('screenHelpBackdrop');
  if(!modal||modal.hidden)return;
  modal.hidden=true;modal.setAttribute('aria-hidden','true');
  const nav=document.querySelector('.nav'),pages=document.querySelector('.pages');
  if(nav)nav.removeAttribute('aria-hidden');
  if(pages)pages.removeAttribute('aria-hidden');
  if(focoPrevioAyuda&&typeof focoPrevioAyuda.focus==='function')focoPrevioAyuda.focus({preventScroll:true});
}
$('screenHelpButton').addEventListener('click',abrirAyudaPantalla);
$('screenHelpClose').addEventListener('click',cerrarAyudaPantalla);
$('screenHelpBackdrop').addEventListener('click',e=>{if(e.target===$('screenHelpBackdrop'))cerrarAyudaPantalla();});
document.addEventListener('keydown',e=>{
  const modal=$('screenHelpBackdrop');
  if(!modal||modal.hidden)return;
  if(e.key==='Escape'){e.preventDefault();cerrarAyudaPantalla();return;}
  if(e.key==='Tab'){
    const focusables=Array.from(modal.querySelectorAll('button:not([disabled]),a[href],[tabindex="0"]'));
    if(!focusables.length)return;
    const first=focusables[0],last=focusables[focusables.length-1];
    if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}
    else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}
  }
});

function elegirIndiceCitaBuffett(total,vistos,aleatorio=Math.random){
  const recorridos=Array.from(new Set((Array.isArray(vistos)?vistos:[]).filter(i=>Number.isInteger(i)&&i>=0&&i<total)));
  let disponibles=Array.from({length:total},(_,i)=>i).filter(i=>!recorridos.includes(i));
  if(!disponibles.length){
    const anterior=recorridos[recorridos.length-1];
    recorridos.length=0;
    disponibles=Array.from({length:total},(_,i)=>i);
    if(disponibles.length>1)disponibles=disponibles.filter(i=>i!==anterior);
  }
  if(!disponibles.length)return {indice:-1,vistos:[]};
  const muestra=Number(aleatorio());
  const posicion=Math.max(0,Math.min(disponibles.length-1,Math.floor((Number.isFinite(muestra)?muestra:0)*disponibles.length)));
  const indice=disponibles[posicion];
  recorridos.push(indice);
  return {indice,vistos:recorridos};
}
function mostrarCitaBuffett(citas){
 const total=Array.isArray(citas)?citas.length:0;
 const contador=$('finSplashQuoteCount');
 if(contador)contador.textContent=total.toLocaleString('en-US')+' ideas';
 if(!total)return null;
 const clave='ir_buffett_citas_v2';
 const claveAnterior='ir_buffett_citas_v1';
 const prefijoAntiguo='ir_buffett_citas_v1_ip_';
 let vistos=[],guardado=null;
 try{
  guardado=JSON.parse(localStorage.getItem(clave)||'null');
  if(guardado&&Array.isArray(guardado.vistos))vistos=guardado.vistos;
  else{
   const legado=JSON.parse(localStorage.getItem(claveAnterior)||'null');
   if(Array.isArray(legado))vistos=legado;
  }
 }catch(e){}
 const seleccion=elegirIndiceCitaBuffett(total,vistos);
 vistos=seleccion.vistos.slice(-total);
 try{
  localStorage.setItem(clave,JSON.stringify({vistos:vistos}));
  localStorage.removeItem(claveAnterior);
  for(let i=localStorage.length-1;i>=0;i--){
   const key=localStorage.key(i);
   if(key&&key.startsWith(prefijoAntiguo))localStorage.removeItem(key);
  }
 }catch(e){}
 const cita=citas[seleccion.indice];
 const texto=$('finSplashQuote'),fuente=$('finSplashSource');
 if(texto){
  const loader=texto.querySelector('.fin-splash-loader');
  const frase=document.createElement('span');
  frase.className='fin-splash-quote-text';
  frase.textContent=cita.kind==='traducción'?'“'+cita.text+'”':cita.text;
  texto.appendChild(frase);
  const revelarCita=()=>{
   if(!texto.isConnected)return;
   texto.classList.remove('is-loading');
   texto.removeAttribute('aria-busy');
   if(loader){
    loader.classList.add('is-hiding');
    window.setTimeout(()=>loader.remove(),180);
   }
  };
  const espera=Math.max(0,FIN_SPLASH_LOADER_MIN_MS-(performance.now()-finSplashLoaderInicio));
  if(espera>0)window.setTimeout(revelarCita,espera);
  else revelarCita();
 }
 if(fuente){
  const autor=document.createElement('span');
  autor.textContent='Warren Buffett';
  const a=document.createElement('a');
  a.href=cita.url;a.target='_blank';a.rel='noopener noreferrer';
  const titulo=String(cita.source||'Fuente primaria');
  const tipoFuente=cita.kind==='traducción'?'Cita traducida':'Síntesis editorial';
  const tituloCorto=titulo==='Carta a los accionistas'?'Carta':titulo;
  a.textContent=(tituloCorto.includes(String(cita.year))?tituloCorto:tituloCorto+' '+cita.year)+' · '+tipoFuente;
  a.title=cita.kind==='traducción'?'Cita traducida de Warren Buffett. Fuente primaria: '+titulo+' '+cita.year:'Síntesis editorial no literal basada en una fuente primaria de Buffett: '+titulo+' '+cita.year;
  fuente.replaceChildren(autor,document.createTextNode(' · '),a);
 }
 return cita;
}
if($('spxNotes'))$('spxNotes').innerHTML=(SPX&&SPX.notes)||'';
const errorVisible=e=>{const target=$('st')||$('cs');if(target)target.textContent='Error al inicializar la vista: '+((e&&e.message)||String(e||'desconocido'))+'. Revisá la consola del navegador.';};
window.addEventListener('error',e=>errorVisible(e.error||e.message));
window.addEventListener('unhandledrejection',e=>errorVisible(e.reason));

const LS={get:k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},set:(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));return true}catch(e){return false}}};
const CARTERA_SHARE_PARAM='cartera';
function decodificarCarteraCompartida(valor){
  if(typeof valor!=='string')return {estado:'invalido'};
  const partes=valor.split(':');
  if(partes.length!==4||partes[0]!=='v1')return {estado:'invalido'};
  const numeros=partes.slice(1);
  if(!numeros.every(x=>/^(0|[1-9]\d{0,2})$/.test(x)))return {estado:'invalido'};
  const [S,Q,B]=numeros.map(Number);
  if([S,Q,B].some(x=>!Number.isInteger(x)||x<0||x>100)||S+Q+B!==100)return {estado:'invalido'};
  return {estado:'valido',pesos:{S,Q,B}};
}
const carteraCompartidaUrl=(()=>{
  const parametros=new URLSearchParams(window.location.search);
  const valores=parametros.getAll(CARTERA_SHARE_PARAM);
  if(!valores.length)return {estado:'ausente'};
  if(valores.length!==1)return {estado:'invalido'};
  return decodificarCarteraCompartida(valores[0]);
})();
const TOP_N_KEY='cg_ponderacion_posiciones_v1';
const CARTERA_CONFIG_KEY='cg_cartera_config_v1';
const carteraConfigGuardada=LS.get(CARTERA_CONFIG_KEY);
const pesosGuardadosCartera=carteraConfigGuardada?.pesos||LS.get('cg_pesos_v1');
const pesosBaseCartera=pesosGuardadosCartera&&[pesosGuardadosCartera.S,pesosGuardadosCartera.Q,pesosGuardadosCartera.B].every(x=>Number.isInteger(x)&&x>=0)&&pesosGuardadosCartera.S+pesosGuardadosCartera.Q+pesosGuardadosCartera.B===100
  ?{S:pesosGuardadosCartera.S,Q:pesosGuardadosCartera.Q,B:pesosGuardadosCartera.B}
  :{S:M.w[0],Q:M.w[1],B:M.w[2]};
const posicionesBaseCartera=Math.max(1,Math.round(Number(carteraConfigGuardada?.posiciones??LS.get(TOP_N_KEY))||15));
let posiciones=posicionesBaseCartera;
let carteraParametrosEstablecidos={pesos:{...pesosBaseCartera},posiciones:posicionesBaseCartera};
const filtrosDetalle={q:'',empresa:'',sector:'',industria:'',fuente:'all',minS:'',minQ:'',minB:'',minT:'',orden:'T',direccion:-1};
let sectorDrill=null,industryDrill=null,pesoAnteriorMacro=null;
let vistaConsolidado='macro',consolidadoFadePendiente=false,consolidadoFadeTimer=0,consolidadoAutoTimer=0;
const estilos=getComputedStyle($('w')),token=k=>estilos.getPropertyValue(k).trim();
const CS={S:token('--spy'),Q:token('--qqq'),B:token('--brk')},BG=token('--sf'),
  PAL=[token('--spy'),token('--qqq'),token('--optimal'),token('--brk'),token('--gray-light'),token('--gray-mid'),token('--portfolio'),token('--accent-deep'),token('--accent-soft'),token('--neutral-mid'),token('--neutral-soft'),token('--cash')],
  COL={'Efectivo':token('--cash'),'Privados':token('--gray-light'),'Otros':token('--gray-mid'),'Sin clasificar':token('--neutral-mid')};
let w=(()=>{
  if(carteraCompartidaUrl.estado==='valido')return {...carteraCompartidaUrl.pesos};
  return {...pesosBaseCartera};
})(),cn=0;
const SECTORES_GICS=['Energía','Materiales','Industrial','Discrecional','Básico','Salud','Finanzas','Tecnología','Comunicación','Utilidades','Inmobiliario'];
const COLORES_SECTOR=['#A100FF','#7500C0','#460073','#B455AA','#A055F5','#BE82FF','#DCAFFF','#E6DCFF','#FF50A0','#0041F0','#A2A2A0']; // Violetas y rosas principales; acentos secundarios y grises neutros para distinguir los 11 sectores.
SECTORES_GICS.forEach((s,i)=>{COL[s]=COLORES_SECTOR[i];});
const col=l=>COL[l]||(COL[l]=PAL[cn++%PAL.length]);
const fmtCache=new Map(),fmtN=(v,d=0)=>{
  const n=Number(v);if(!Number.isFinite(n))return '—';
  let f=fmtCache.get(d);
  if(!f){f=new Intl.NumberFormat('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});fmtCache.set(d,f);}
  return f.format(Math.abs(n)<5e-10?0:n);
};
const p1=v=>fmtN(Math.abs(v)<5e-10?0:v,1)+'%',p2=v=>v>1e-10?fmtN(v,2)+'%':'—';
const valorTotal=r=>r.T,valorFuente=(r,k)=>r[k];
function conectarHover(id,tipo){const el=$(id);if(!el||el.__finHover)return;el.__finHover=true;el.on('plotly_hover',ev=>{const p=ev&&ev.points&&ev.points[0];if(!p)return;if(el.data?.[0]?.type==='pie'){const tr=el.data&&el.data[0],valores=tr?.values||[],total=valores.reduce((a,v)=>a+Number(v||0),0)||1,previo=valores.slice(0,p.pointNumber).reduce((a,v)=>a+Number(v||0),0),angulo=((Number(tr?.rotation)||0)+360*(previo+Number(valores[p.pointNumber]||0)/2)/total-90)*Math.PI/180,dx=(Math.cos(angulo)*5).toFixed(2),dy=(Math.sin(angulo)*5).toFixed(2);el.querySelectorAll('.slice').forEach((slice,i)=>{slice.style.transition='opacity .12s ease, translate .12s ease';slice.style.opacity=i===p.pointNumber?'1':'.22';slice.style.translate=i===p.pointNumber?dx+'px '+dy+'px':'';});}else{const n=el.data?el.data.length:0;Plotly.restyle(el,{opacity:Array.from({length:n},(_,i)=>i===p.curveNumber?1:.28)});}});el.on('plotly_unhover',()=>{if(tipo==='pie'){el.querySelectorAll('.slice').forEach(slice=>{slice.style.opacity='';slice.style.translate='';});}else Plotly.restyle(el,{opacity:1});});}
function conectarClick(id,accion){
  const el=$(id);if(!el)return;
  el.__finClickAction=accion;
  if(el.__finClick)return;
  el.__finClick=e=>{const p=e&&e.points&&e.points[0];if(p&&el.__finClickAction)el.__finClickAction(p);};
  el.on('plotly_click',el.__finClick);
}
function limpiarNavegacion(){sectorDrill=null;industryDrill=null;}
function limpiarFiltrosExploracion(){
  Object.assign(filtrosDetalle,{q:'',empresa:'',sector:'',industria:'',fuente:'all',minS:'',minQ:'',minB:'',minT:'',orden:'T',direccion:-1});
}

function entrarSector(sector){
  if(sectorDrill||!SECTORES_GICS.includes(sector))return;
  if(!calc().all.some(r=>r.sector===sector))return;
  limpiarFiltrosExploracion();sectorDrill=sector;industryDrill=null;
  go();
}
function entrarIndustria(industria){
  if(industryDrill)return;
  const filas=calc().all.filter(r=>(!sectorDrill||r.sector===sectorDrill)&&!['Efectivo','Privados'].includes(r.l)&&r.sector!=='No aplica'&&(r.industria&&r.industria!=='—'?r.industria:'Sin industria informada')===industria);
  if(!filas.length)return;
  limpiarFiltrosExploracion();industryDrill=industria;go();
}
function seleccionarNivelConsolidado(nivel){
  if(consolidadoAutoTimer){window.clearTimeout(consolidadoAutoTimer);consolidadoAutoTimer=0;}
  const vistas={global:'macro',sector:'sectores',industria:'industrias'};
  const vista=vistas[nivel];
  if(!vista)return;
  if(nivel==='global'&&pesoAnteriorMacro){
    const anterior=pesoAnteriorMacro;pesoAnteriorMacro=null;
    w={...anterior.w};
    marcarPreset(anterior.preset||'restore',false);
    actualizarEstadoEstablecer();
    sync();
  }
  limpiarNavegacion();
  vistaConsolidado=vista;
  consolidadoFadePendiente=true;
  go();
}


function seleccionarFuenteMacro(etiqueta){
  if(consolidadoAutoTimer){window.clearTimeout(consolidadoAutoTimer);consolidadoAutoTimer=0;}
  const seleccion={
    SPY:{w:{S:100,Q:0,B:0},preset:'spy100'},
    QQQ:{w:{S:0,Q:100,B:0},preset:'qqq100'},
    BRK:{w:{S:0,Q:0,B:100},preset:'brk100'}
  }[etiqueta];
  if(!seleccion)return;
  if(consolidadoFadeTimer){window.clearTimeout(consolidadoFadeTimer);consolidadoFadeTimer=0;}
  consolidadoFadePendiente=false;
  sectorDrill=null;industryDrill=null;
  const anteriores={...w};
  if(w.S!==seleccion.w.S||w.Q!==seleccion.w.Q||w.B!==seleccion.w.B)pesoAnteriorMacro={w:anteriores,preset:presetActivo};
  w={...seleccion.w};
  marcarPreset(seleccion.preset);
  sync();
  if(w.S!==anteriores.S||w.Q!==anteriores.Q||w.B!==anteriores.B)marcarCarteraDirty();
  go();
}

function calc(){
  const pb=w.B+w.S*D.bs/100,R=[];
  let ajuste=null;
  for(let i=0;i<D.t.length;i++){
    const S=w.S*D.s[i]/100,Q=w.Q*D.q[i]/100,B=pb*D.b[i]/100,T=S+Q+B,clave=D.t[i];
    if(clave==='__SPY_AJUSTE_NETO_NO_DESGLOSADO'){
      if(Math.abs(T)>1e-10)ajuste={t:clave,l:'Diferencia técnica',n:D.n[i],sector:'No aplica',industria:'—',ir:null,S:S,Q:Q,B:B,T:T,ajuste:true};
      continue;
    }
    if(T>1e-10)R.push({t:clave,l:clave,n:D.n[i],sector:D.sector?.[i]||'Sin clasificar',industria:D.industria?.[i]||'—',ir:D.ir?.[clave]||null,S:S,Q:Q,B:B,T:T});
  }
  const E={t:'Efectivo',l:'Efectivo',n:'Efectivo y equivalentes',sector:'Efectivo',S:w.S*D.cs/100,Q:w.Q*D.cq/100,B:pb*D.cb/100},
    P={t:'Privados',l:'Privados',n:'Negocios privados implícitos de BRK',sector:'Privados',ir:'/InversionRacional/privados',S:0,Q:0,B:pb*D.bp/100};
  const acc=R.slice().sort((a,b)=>b.T-a.T),sp=[E,P];
  if(ajuste)sp.push(ajuste);
  sp.forEach(x=>{if(x.T===undefined)x.T=x.S+x.Q+x.B;});
  const on=sp.filter(x=>Math.abs(x.T)>1e-10),all=R.concat(on);
  all.sort((a,b)=>b.T-a.T||a.l.localeCompare(b.l));
  all.forEach(r=>r.k=(Math.abs(r.S)>1e-10)+(Math.abs(r.Q)>1e-10)+(Math.abs(r.B)>1e-10));
  const sel=acc.slice(0,10-on.length).concat(on).sort((a,b)=>b.T-a.T);
  const tot=all.reduce((s,r)=>s+r.T,0),rest=tot-sel.reduce((s,r)=>s+r.T,0);
  return {pb,all,sel,tot,rest,nres:all.length-sel.length};
}
const cfg={displayModeBar:false,responsive:true,scrollZoom:false,doubleClick:false,showAxisDragHandles:false,locale:'en'},L0={separators:'.,',margin:{l:8,r:8,t:8,b:8},paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',showlegend:false,dragmode:false,font:{family:'Inter, sans-serif',size:14,color:'#F1ECF6'},hoverlabel:{bgcolor:'#21182B',bordercolor:'#C58AFF',font:{color:'#FFFFFF',size:13}}};
function donutDomain(id,grande=false){
  // Geometría fija y centrada: el anillo inicial aprovecha el panel sin invadir las etiquetas.
  const actual=$(id),w=Math.max(1,(actual?.clientWidth||320)-48),h=Math.max(1,(actual?.clientHeight||420)-48);
  const diametro=grande?Math.min(w*.74,h*.76):Math.min(w*.44,h*.52);
  const dx=diametro/w,dy=diametro/h;
  return {x:[.5-dx/2,.5+dx/2],y:[.5-dy/2,.5+dy/2]};
}
function donutLabelSize(id,cantidad=1,labels=[]){
  const el=$(id),ancho=el?el.clientWidth:320;
  const n=Math.max(1,Number(cantidad)||labels.length||1);
  const largoMaximo=labels.reduce((m,l)=>Math.max(m,String(l).length),0);
  const base=Math.max(11,Math.min(13.5,ancho/30));
  const densidad=Math.max(.88,1-Math.max(0,n-4)*.008);
  const largo=Math.max(.90,1-Math.max(0,largoMaximo-14)*.004);
  return Math.round(base*densidad*largo*10)/10;
}
function donutLabelMaxChars(id,labelSize){
  const ancho=$(id)?.clientWidth||320;
  return Math.max(10,Math.min(18,Math.floor(ancho*.32/Math.max(4.2,labelSize*.52))));
}
function envolverEtiquetas(etiquetas,maxCaracteres=17){
  return etiquetas.map(etiqueta=>{
    const lineas=[];let linea='';
    for(const palabra of String(etiqueta).split(/\\s+/)){
      if(linea&&linea.length+1+palabra.length>maxCaracteres){lineas.push(linea);linea=palabra;}
      else linea+=(linea?' ':'')+palabra;
    }
    if(linea)lineas.push(linea);
    return lineas.join('<br>');
  });
}
const pie=(lb,vl,cl,t,rot,dom,info,labelSize=11)=>({type:'pie',hole:.58,rotation:rot||0,pull:0,domain:dom||{x:[.08,.92],y:[.08,.92]},labels:lb,text:envolverEtiquetas(lb,donutLabelMaxChars('g3',labelSize)),values:vl,customdata:info||lb,marker:{colors:cl,line:{color:BG,width:2}},sort:false,direction:'clockwise',automargin:false,
  textfont:{size:labelSize,color:'#F0E6FA'},
  texttemplate:'%{text}<br>%{value:.'+t+'f}%',textposition:'outside',hovertemplate:'<b>%{customdata}</b><extra></extra>'});
function renderConsolidadoResponsive(contenedor,trazas,layout){
  const render=Plotly.react(contenedor,trazas,layout,cfg);
  if(render&&typeof render.then==='function')render.then(()=>{
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
      if(contenedor&&contenedor.data&&contenedor._fullLayout){
        try{Plotly.Plots.resize(contenedor)}catch(error){}
      }
    }));
  });
  return render;
}
function dibujarConsolidado(trazas,layout){
  const contenedor=$('g3');
  if(!contenedor.__irResizeObserver&&typeof ResizeObserver!=='undefined'){
    contenedor.__irResizeObserver=new ResizeObserver(()=>{
      requestAnimationFrame(()=>{
        if(contenedor.data&&contenedor._fullLayout){
          try{Plotly.Plots.resize(contenedor)}catch(error){}
        }
      });
    });
    contenedor.__irResizeObserver.observe(contenedor);
  }
  if(consolidadoFadeTimer){window.clearTimeout(consolidadoFadeTimer);consolidadoFadeTimer=0;}
  if(!consolidadoFadePendiente){
    contenedor.classList.remove('consolidado-fade-out');
    return renderConsolidadoResponsive(contenedor,trazas,layout);
  }
  consolidadoFadePendiente=false;
  contenedor.classList.add('consolidado-fade-out');
  consolidadoFadeTimer=window.setTimeout(()=>{
    consolidadoFadeTimer=0;
    Promise.resolve(renderConsolidadoResponsive(contenedor,trazas,layout)).then(()=>{
      requestAnimationFrame(()=>contenedor.classList.remove('consolidado-fade-out'));
    }).catch(error=>{
      contenedor.classList.remove('consolidado-fade-out');
      console.warn('No se pudo actualizar el gráfico Consolidado.',error);
    });
  },220);
}
function renderDetalle(c){
  const sectorRows=sectorDrill?c.all.filter(r=>r.sector===sectorDrill):c.all;
  const baseRows=industryDrill?sectorRows.filter(r=>(r.industria&&r.industria!=='—'?r.industria:'Sin industria informada')===industryDrill):sectorRows;
  return {baseRows,filas:baseRows};
}
const escHtml=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

function conectarEnlacesPonderacion(filas){
  const el=$('g2');if(!el)return;
  el.__irEtiquetas=new Map(filas.map(r=>{
    const url=r.ir&&(r.ir.startsWith('https://')||r.ir.startsWith('http://')||r.ir==='/InversionRacional/privados')?r.ir:null;
    const etiqueta=r.l==='Privados'?'Privados':r.l==='Efectivo'?'Efectivo':r.t;
    return [etiqueta,url];
  }));
  const aplicar=()=>el.querySelectorAll('.xtick text').forEach(n=>{
    const url=el.__irEtiquetas.get(n.textContent.trim());
    if(!url)return;
    n.style.cursor='pointer';n.style.pointerEvents='all';n.style.fill='#E2C3FF';
    n.setAttribute('role','link');n.setAttribute('tabindex','0');
    n.setAttribute('aria-label','Abrir relaciones con inversores de '+n.textContent.trim());
    n.setAttribute('title','Abrir relaciones con inversores oficiales');
  });
  const abrir=e=>{
    const tick=e.target.closest('.xtick');if(!tick)return;
    const texto=tick.querySelector('text'),url=texto&&el.__irEtiquetas.get(texto.textContent.trim());
    if(!url)return;
    if(e.type==='keydown'&&!['Enter',' '].includes(e.key))return;
    e.preventDefault();
    if(url==='/InversionRacional/privados')show(4);
    else window.open(url,'_blank','noopener,noreferrer');
  };
  if(!el.__irEtiquetasConectadas){
    el.on('plotly_afterplot',aplicar);
    el.addEventListener('click',abrir);
    el.addEventListener('keydown',abrir);
    el.__irEtiquetasConectadas=true;
  }
  aplicar();
}
function renderBarrasPonderacion(visibles,scopeTotal){
  const etiquetas=visibles.map(r=>r.l==='Privados'?'Privados':r.l==='Efectivo'?'Efectivo':r.t);
  const detalleActivo=visibles.map(r=>[r.n,valorTotal(r)]),acumulado=[];
  let acumuladoActual=0;
  visibles.forEach(r=>{
    acumuladoActual+=valorTotal(r);
    acumulado.push(scopeTotal>0?Math.min(100,100*acumuladoActual/scopeTotal):0);
  });
  const cantidad=visibles.length,maxEtiquetas=Math.min(cantidad,18);
  const pasoEtiquetas=Math.max(1,Math.ceil(cantidad/maxEtiquetas));
  const etiquetasEje=etiquetas.filter((_,i)=>i%pasoEtiquetas===0||i===cantidad-1);
  const trazas=[];
  for(const k of ['S','Q','B']){
    const nombre={S:'SPY',Q:'QQQ',B:'BRK'}[k];
    trazas.push({
      type:'bar',orientation:'v',name:nombre,x:etiquetas,
      y:visibles.map(r=>valorFuente(r,k)),marker:{color:CS[k]},
      customdata:detalleActivo,
      hovertemplate:'<b>%{customdata[0]}</b><br>'+nombre+': %{y:.1f}%<br>Total: %{customdata[1]:.1f}%<extra></extra>'
    });
  }
  trazas.push({
    type:'scatter',mode:'lines+markers',name:'Cobertura',x:etiquetas,y:acumulado,yaxis:'y2',
    line:{color:'#D7B8FF',width:2},
    marker:{symbol:'cross',color:'#D7B8FF',size:cantidad>100?5:7,line:{color:'#D7B8FF',width:1}},
    hovertemplate:'<b>%{x}</b><br>Cobertura: %{y:.1f}%<extra></extra>'
  });
  if(visibles.length<=16)trazas.push({
    type:'scatter',mode:'text',x:etiquetas,y:visibles.map(valorTotal),
    text:visibles.map(r=>p1(valorTotal(r))),textposition:'top center',
    textfont:{color:'#F1ECF6',size:11},showlegend:false,hoverinfo:'skip',cliponaxis:true
  });
  const minTotal=Math.min(0,...visibles.map(r=>valorTotal(r))),maxTotal=Math.max(1e-9,...visibles.map(r=>valorTotal(r)));
  const maxAcumulado=Math.max(1,Math.min(100,(acumulado[acumulado.length-1]||0)*1.10));
  const limiteEje=Math.max(25,Math.min(100,Math.ceil(maxAcumulado/25)*25));
  const marcasEje=[0,25,50,75,100].filter(v=>v<=limiteEje);
  const bargap=cantidad>400?0.015:cantidad>200?0.035:cantidad>80?0.075:cantidad>35?0.13:0.24;
  const fuenteEje=cantidad>80?10:11;
  const grafico=$('g2');
  // Ponderación puede cambiar de ancho al cambiar la vista o el tamaño del viewport.
  // Plotly.react no recalcula siempre el ancho tras esos cambios: observar el contenedor.
  if(grafico&&!grafico.__irResizeObserver&&typeof ResizeObserver!=='undefined'){
    grafico.__irResizeObserver=new ResizeObserver(()=>{
      requestAnimationFrame(()=>{
        if(grafico.data&&grafico._fullLayout){
          try{Plotly.Plots.resize(grafico)}catch(error){}
        }
      });
    });
    grafico.__irResizeObserver.observe(grafico);
  }
  const dibujo=Plotly.react(grafico||'g2',trazas,Object.assign({},L0,{
    transition:{duration:140},barmode:'stack',bargap,
    margin:{l:34,r:54,t:14,b:cantidad>80?84:74},
    xaxis:{
      type:'category',categoryorder:'array',categoryarray:etiquetas,
      tickmode:'array',tickvals:etiquetasEje,tickangle:-50,
      tickfont:{size:fuenteEje,color:'#BFB4CC'},automargin:true,fixedrange:true
    },
    yaxis:{
      ticksuffix:'%',gridcolor:'rgba(205,196,220,.28)',griddash:'dot',
      linecolor:'rgba(229,229,229,.35)',zeroline:false,
      range:[minTotal<0?minTotal*1.25:0,maxTotal/0.90],fixedrange:true
    },
    yaxis2:{
      overlaying:'y',side:'right',range:[0,limiteEje],tickmode:'array',tickvals:marcasEje,
      ticktext:marcasEje.map(v=>fmtN(v,0)+'%'),showgrid:false,zeroline:false,showline:false,
      tickfont:{size:13,color:'#D7B8FF'},
      title:{text:'Cobertura acumulada',font:{size:13,color:'#D7B8FF'}}
    }
  }),cfg);
  if(dibujo&&typeof dibujo.then==='function')dibujo.then(()=>{
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
      if(grafico&&grafico.data&&grafico._fullLayout){
        try{Plotly.Plots.resize(grafico)}catch(error){}
      }
    }));
  });
  conectarHover('g2','bar');
  conectarEnlacesPonderacion(visibles);
}


function renderBarrasConsolidadoSector(grupos,scopeTotal,detalleOrigen){
  const nombres={
    'Energía':'Energía','Materiales':'Materiales','Industrial':'Industriales',
    'Discrecional':'Consumo discrecional','Básico':'Consumo básico','Salud':'Salud',
    'Finanzas':'Servicios financieros','Tecnología':'Tecnología de la información',
    'Comunicación':'Servicios de comunicación','Utilidades':'Servicios públicos',
    'Inmobiliario':'Bienes raíces','Sin clasificar':'Sin clasificar',
    'Efectivo':'Efectivo','Privados':'Privados'
  };
  const etiquetas=grupos.map(g=>nombres[g.sector]||g.sector);
  const valores=grupos.map(g=>Number(g.T)||0);
  let suma=0;
  const acumulados=grupos.map(g=>{
    suma+=Number(g.T)||0;
    return scopeTotal>0?Math.min(100,100*suma/scopeTotal):0;
  });
  const detalle=grupos.map((g,i)=>[acumulados[i],detalleOrigen(g),g.sector]);
  const trazas=[
    {
      type:'bar',orientation:'v',name:'Peso',x:etiquetas,y:valores,
      customdata:detalle,text:valores.map(p1),textposition:'outside',cliponaxis:false,
      textfont:{size:10,color:'#F1ECF6'},
      marker:{color:grupos.map(g=>col(g.sector)),line:{color:'#171321',width:1}},
      hovertemplate:'<b>%{x}</b><br>Peso de cartera: %{y:.1f}%<br>Acumulado: %{customdata[0]:.1f}%<br>Aporte SPY / QQQ / BRK: %{customdata[1]}<extra></extra>'
    },
    {
      type:'scatter',mode:'lines+markers',name:'Acumulado',x:etiquetas,y:acumulados,yaxis:'y2',
      customdata:detalle,line:{color:'#D7B8FF',width:2.2},
      marker:{color:'#D7B8FF',size:5,line:{color:'#09080F',width:1}},
      hovertemplate:'<b>%{x}</b><br>Acumulado: %{y:.1f}%<br>Aporte SPY / QQQ / BRK: %{customdata[1]}<extra></extra>'
    }
  ];
  const maxPeso=Math.max(0,...valores);
  const limitePeso=Math.max(5,Math.ceil(maxPeso/5)*5);
  const dibujo=Plotly.react('g3',trazas,Object.assign({},L0,{
    barmode:'group',bargap:.22,hovermode:'closest',
    margin:{l:36,r:57,t:38,b:182},
    legend:{orientation:'h',x:.5,xanchor:'center',y:1.13,yanchor:'bottom',font:{size:10,color:'#D4CCDE'}},
    xaxis:{
      type:'category',domain:[0,1],categoryorder:'array',categoryarray:etiquetas,
      tickmode:'array',tickvals:etiquetas,ticktext:etiquetas,tickangle:-90,
      tickfont:{size:10,color:'#CEC6D9'},automargin:true,fixedrange:true
    },
    yaxis:{
      range:[0,limitePeso],ticksuffix:'%',dtick:5,
      gridcolor:'rgba(205,196,220,.24)',griddash:'dot',
      zeroline:false,fixedrange:true,
      title:{text:'Peso de cartera',font:{size:10,color:'#CEC6D9'}}
    },
    yaxis2:{
      overlaying:'y',side:'right',range:[0,100],tickmode:'array',
      tickvals:[0,25,50,75,100],ticktext:['0%','25%','50%','75%','100%'],
      showgrid:false,zeroline:false,showline:false,fixedrange:true,
      tickfont:{size:11,color:'#D7B8FF'},
      title:{text:'Acumulado',font:{size:10,color:'#D7B8FF'}}
    },
    uirevision:'cartera-sector-barras'
  }),cfg);
  const el=typeof document!=='undefined'?document.getElementById('g3'):null;
  if(el&&typeof ResizeObserver!=='undefined'&&!el.__irResizeObserver){
    el.__irResizeObserver=new ResizeObserver(()=>{if(el.data&&el._fullLayout)Plotly.Plots.resize(el);});
    el.__irResizeObserver.observe(el);
  }
  if(dibujo&&typeof dibujo.then==='function')dibujo.then(()=>requestAnimationFrame(()=>Plotly.Plots.resize($('g3'))));
  return dibujo;
}

function renderTreemapConsolidado(grupos,total,detalleOrigen,etiquetaNivel='Sector'){
  const etiquetas=grupos.map(g=>String(g.etiqueta||g.sector));
  const valores=grupos.map(g=>Math.max(0,Number(g.T)||0));
  const custom=grupos.map(g=>[String(g.clave||g.sector),detalleOrigen(g),String(g.clave||g.sector)]);
  const colores=grupos.map(g=>g.color||col(g.sector));
  // Elegir texto por contraste WCAG: evita blanco sobre grises y pasteles claros.
  const textos=colores.map(color=>{
    const m=String(color).match(/^#([0-9a-f]{6})$/i);
    if(!m)return '#171321';
    const rgb=[0,2,4].map(i=>parseInt(m[1].slice(i,i+2),16)/255)
      .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
    const lum=.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];
    const contraste=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    return contraste(lum,0.005)<contraste(lum,1)?'#FFFFFF':'#171321';
  });
  const traza={type:'treemap',uid:'cartera-'+etiquetaNivel.toLowerCase(),
    domain:{x:[0,1],y:[0,1]},labels:etiquetas,
    parents:etiquetas.map(()=>''),values:valores,customdata:custom,branchvalues:'total',sort:true,
    tiling:{packing:'squarify',pad:3,squarifyratio:1.15},
    marker:{colors:colores,line:{color:'#171321',width:1.5}},
    texttemplate:'<b>%{label}</b><br>%{percentRoot:.1%}',
    textfont:{family:'Inter, sans-serif',size:15,color:textos},
    hovertemplate:'<b>%{label}</b><br>Peso: %{percentRoot:.2%}<br>%{customdata[1]}<extra></extra>',
    pathbar:{visible:false},root:{color:'rgba(0,0,0,0)'},maxdepth:1};
  return dibujarConsolidado([traza],Object.assign({},L0,{margin:{l:8,r:8,t:8,b:8},
    transition:{duration:0},uniformtext:{minsize:12,mode:'hide'},uirevision:'cartera-areas-'+etiquetaNivel}));
}

function render(){
  const c=calc(),detalle=renderDetalle(c);
  const scopeRows=sectorDrill?c.all.filter(r=>r.sector===sectorDrill):c.all;
  const visibleRows=(detalle?.filas||scopeRows).slice().sort((a,b)=>b.T-a.T||String(a.t).localeCompare(String(b.t)));
  const posicionesRows=visibleRows.filter(r=>!r.ajuste);
  const ov=posicionesRows.filter(r=>r.k>1).length;
  $('tt').textContent='Cartera';
  const nivelActivo=(industryDrill||sectorDrill)?'industria':vistaConsolidado==='industrias'?'industria':vistaConsolidado==='sectores'?'sector':'global';
  $('p1').classList.toggle('sector-view',vistaConsolidado!=='macro');
  [['global','consolidadoGlobal'],['sector','consolidadoSector'],['industria','consolidadoIndustria']].forEach(([nivel,id])=>{
    const boton=$(id),activo=nivel===nivelActivo;
    boton.classList.toggle('activo',activo);
    boton.setAttribute('aria-pressed',activo?'true':'false');
  });
  $('st').innerHTML=(filtrosDetalle.industria?'<span class="header-meta">Industria: '+escHtml(filtrosDetalle.industria)+'</span><span class="header-sep"> · </span>':sectorDrill?'<span class="header-meta">Sector: '+escHtml(sectorDrill)+'</span><span class="header-sep"> · </span>':'<span class="header-alloc"><span class="S">SPY '+w.S+'%</span><span class="header-plus">+</span><span class="Q">QQQ '+w.Q+'%</span><span class="header-plus">+</span><span class="B">BRK '+w.B+'%</span></span><span class="header-sep"> · </span>')+'<span class="header-meta">'+posicionesRows.length+' activos · '+ov+' con solapamiento</span>';
  $('weightTitle').textContent=industryDrill?'Acciones · '+industryDrill:sectorDrill?'Empresas · '+sectorDrill:'Ponderación';
  const scopeTotal=visibleRows.reduce((a,r)=>a+r.T,0);
  const maxPosiciones=Math.max(1,posicionesRows.length);
  const cantidad=Math.min(maxPosiciones,Math.max(1,Math.round(posiciones)||10));
  const seleccionadas=posicionesRows.slice(0,cantidad),visibles=seleccionadas;
  const pesoSeleccionado=seleccionadas.reduce((a,r)=>a+r.T,0);
  const concentracion=scopeTotal>0?fmtN(100*pesoSeleccionado/scopeTotal,0)+'%':'0%';
  const porcentajeActivos=posicionesRows.length?Math.round(100*cantidad/posicionesRows.length):0;
  $('s2').textContent=!posicionesRows.length
    ?'No hay posiciones para la selección actual.'
    :'El '+porcentajeActivos+'% de las posiciones ('+cantidad+' de '+posicionesRows.length+') pondera el '+concentracion+' del peso de la cartera.';
  $('topN').max=String(maxPosiciones);$('topN').value=String(cantidad);$('topNRange').max=String(maxPosiciones);$('topNRange').value=String(cantidad);
  const cobertura=scopeTotal>0?Math.min(100,100*visibles.reduce((a,r)=>a+r.T,0)/scopeTotal):0;
  const coberturaEntera=Math.max(1,Math.min(100,Math.round(cobertura)));
  $('topCoverage').value=String(coberturaEntera);$('topCoverageRange').value=String(coberturaEntera);
  $('topCoverage').title='Cobertura real: '+fmtN(cobertura,2)+'%';
  const sectoresPresentes=new Set(visibleRows.filter(r=>!r.ajuste&&!['Efectivo','Privados'].includes(r.l)).map(r=>r.sector).filter(s=>SECTORES_GICS.includes(s)));
  const clasesSector=[sectoresPresentes.size+' '+(sectoresPresentes.size===1?'sector GICS':'sectores GICS')];
  if(visibleRows.some(r=>r.l==='Efectivo'))clasesSector.push('Efectivo');
  if(visibleRows.some(r=>r.l==='Privados'))clasesSector.push('Privados');
  if(visibleRows.some(r=>r.sector==='Sin clasificar'))clasesSector.push('Sin clasificar');
  $('s3').textContent=clasesSector.join(' + ');
  renderBarrasPonderacion(visibles,scopeTotal);
  const detalleOrigen=r=>[['SPY',r.S],['QQQ',r.Q],['BRK',r.B]].filter(x=>x[1]>1e-8).map(x=>x[0]+' '+p1(x[1])).join(' + ')||'Sin aporte material';
  if(industryDrill){
    const acciones=visibleRows.slice().sort((a,b)=>b.T-a.T||a.t.localeCompare(b.t));
    const totalIndustria=acciones.reduce((a,r)=>a+r.T,0),cantidadConsolidado=Math.min(Math.max(1,Math.round(posiciones)||10),acciones.length,8);
    const principales=acciones.slice(0,cantidadConsolidado),restantes=acciones.slice(cantidadConsolidado);
    const filasArea=principales.map((r,i)=>({sector:r.t,etiqueta:r.t,clave:r.t,T:r.T,color:PAL[i%PAL.length],info:'Empresa: '+r.n+' · Peso en '+industryDrill+': '+p1(totalIndustria>0?100*r.T/totalIndustria:0)+' · Aporte a la cartera: '+p1(r.T)}));
    if(restantes.length){const pesoResto=restantes.reduce((a,r)=>a+r.T,0);filasArea.push({sector:'Resto',etiqueta:'Resto',clave:'Resto',T:pesoResto,color:'#77717F',info:restantes.length+' empresas agrupadas · Peso conjunto: '+p1(totalIndustria>0?100*pesoResto/totalIndustria:0)});}
    $('s3').textContent=(sectorDrill||industryDrill)+': '+principales.length+' '+(principales.length===1?'empresa destacada':'empresas destacadas')+(restantes.length?' + '+restantes.length+' empresas agrupadas en Resto':'');
    renderTreemapConsolidado(filasArea,totalIndustria,g=>g.info,'Empresas');
  }else if(sectorDrill){
    const porIndustria=new Map();
    visibleRows.forEach(r=>{
      const industria=r.industria&&r.industria!=='—'?r.industria:'Sin industria informada';
      if(!porIndustria.has(industria))porIndustria.set(industria,{sector:industria,T:0,S:0,Q:0,B:0});
      const g=porIndustria.get(industria);g.T+=r.T;g.S+=r.S;g.Q+=r.Q;g.B+=r.B;
    });
    const gruposIndustria=[...porIndustria.values()].sort((a,b)=>b.T-a.T);
    const cantidadConsolidado=Math.min(Math.max(1,Math.round(posiciones)||10),gruposIndustria.length),principales=gruposIndustria.slice(0,cantidadConsolidado),restantes=gruposIndustria.slice(cantidadConsolidado);
    const filasArea=principales.map((g,i)=>({sector:g.sector,etiqueta:g.sector,clave:g.sector,T:g.T,color:PAL[i%PAL.length],info:detalleOrigen(g)}));
    if(restantes.length){const resto=restantes.reduce((a,g)=>({T:a.T+g.T,S:a.S+g.S,Q:a.Q+g.Q,B:a.B+g.B}),{T:0,S:0,Q:0,B:0});filasArea.push({sector:'Resto',etiqueta:'Resto',clave:'Resto',T:resto.T,color:'#77717F',info:restantes.length+' industrias agrupadas · '+detalleOrigen(resto)});}
    $('s3').textContent=sectorDrill+': '+gruposIndustria.length+' '+(gruposIndustria.length===1?'industria':'industrias');
    renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Industrias');
  }else{
    const porSector=new Map();
    visibleRows.forEach(r=>{
      if(r.sector==='No aplica')return;
      const sector=r.l==='Efectivo'?'Efectivo':r.l==='Privados'?'Privados':r.sector||'Sin clasificar';
      if(!porSector.has(sector))porSector.set(sector,{sector,T:0,S:0,Q:0,B:0});
      const g=porSector.get(sector);g.T+=r.T;g.S+=r.S;g.Q+=r.Q;g.B+=r.B;
    });
    const gruposSector=[...porSector.values()].sort((a,b)=>b.T-a.T);
    if(vistaConsolidado==='macro'){
      const macroEtiquetas=['SPY','QQQ','BRK'],macroValores=[w.S,w.Q,w.B];
      const macroInfo=[
        'SPDR S&P 500 ETF Trust',
        'Invesco QQQ Trust',
        'Berkshire Hathaway Inc.'
      ];
      const macroActivos=macroEtiquetas.map((label,i)=>({label,value:macroValores[i],color:[CS.S,CS.Q,CS.B][i],info:macroInfo[i]})).filter(x=>x.value>0);
      $('s3').textContent='Cartera · distribución '+macroActivos.map(x=>x.label).join(' / ');
      const anilloMacro=pie(macroActivos.map(x=>x.label),macroActivos.map(x=>x.value),macroActivos.map(x=>x.color),0,75,donutDomain('g3',true),macroActivos.map(x=>x.info),donutLabelSize('g3',macroActivos.length,macroActivos.map(x=>x.label)));
      dibujarConsolidado([anilloMacro],Object.assign({},L0,{margin:{l:18,r:18,t:18,b:18},transition:{duration:0}}));
    }else if(vistaConsolidado==='industrias'){
      const porIndustria=new Map();
      visibleRows.forEach(r=>{
        if(['Efectivo','Privados'].includes(r.l)||r.sector==='No aplica')return;
        const industria=r.industria&&r.industria!=='—'?r.industria:'Sin industria informada';
        if(!porIndustria.has(industria))porIndustria.set(industria,{sector:industria,T:0,S:0,Q:0,B:0});
        const g=porIndustria.get(industria);g.T+=r.T;g.S+=r.S;g.Q+=r.Q;g.B+=r.B;
      });
      const gruposIndustria=[...porIndustria.values()].sort((a,b)=>b.T-a.T);
      const cantidadConsolidado=Math.min(Math.max(1,Math.round(posiciones)||10),gruposIndustria.length);
      const principales=gruposIndustria.slice(0,cantidadConsolidado),restantes=gruposIndustria.slice(cantidadConsolidado);
      const filasArea=principales.map(g=>({sector:g.sector,etiqueta:g.sector,clave:g.sector,T:g.T,color:col(g.sector),info:detalleOrigen(g)}));
      if(restantes.length){
        const resto=restantes.reduce((a,g)=>({T:a.T+g.T,S:a.S+g.S,Q:a.Q+g.Q,B:a.B+g.B}),{T:0,S:0,Q:0,B:0});
        filasArea.push({sector:'Resto',etiqueta:'Resto',clave:'Resto',T:resto.T,color:'#77717F',info:restantes.length+' industrias agrupadas · '+detalleOrigen(resto)});
      }
      $('s3').textContent=gruposIndustria.length+' industrias en la cartera';
      renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Industrias');
    }else{
      $('s3').textContent=clasesSector.join(' · ');
      const nombres={'Energía':'Energía','Materiales':'Materiales','Industrial':'Industriales','Discrecional':'Consumo discrecional','Básico':'Consumo básico','Salud':'Salud','Finanzas':'Servicios financieros','Tecnología':'Tecnología de la información','Comunicación':'Servicios de comunicación','Utilidades':'Servicios públicos','Inmobiliario':'Bienes raíces','Sin clasificar':'Sin clasificar','Efectivo':'Efectivo','Privados':'Privados'};
      const filasArea=gruposSector.map(g=>({sector:g.sector,etiqueta:nombres[g.sector]||g.sector,clave:g.sector,T:g.T,color:col(g.sector),info:detalleOrigen(g)}));
      renderTreemapConsolidado(filasArea,scopeTotal,g=>g.info,'Sectores');
    }
  }
  conectarHover('g3','pie');
  conectarClick('g3',p=>{
    const etiqueta=String((Array.isArray(p.customdata)?p.customdata[2]:null)||p.label||p.x||'');
    if(vistaConsolidado==='macro'){seleccionarFuenteMacro(etiqueta);return;}
    if(industryDrill)return;
    if(sectorDrill||vistaConsolidado==='industrias'){entrarIndustria(etiqueta);return;}
    if(SECTORES_GICS.includes(etiqueta))entrarSector(etiqueta);
  });
const sum=k=>c.all.reduce((s,r)=>s+r[k],0),eff=c.all.find(r=>r.l==='Efectivo'),prv=c.all.find(r=>r.l==='Privados');
  const tablaKP=$('kp');if(tablaKP)tablaKP.innerHTML='<tr><td>Asignación SPY / QQQ / BRK</td><td>'+w.S+'% / '+w.Q+'% / '+w.B+'%</td></tr><tr><td>BRK recibido vía SPY</td><td>'+p1(w.S*D.bs/100)+'</td></tr><tr><td>BRK descompuesto (directo + vía SPY)</td><td>'+p1(c.pb)+'</td></tr>'+
   '<tr><td>Aporte final de SPY / QQQ / BRK</td><td>'+p1(sum('S'))+' / '+p1(sum('Q'))+' / '+p1(sum('B'))+'</td></tr>'+
   '<tr><td>Efectivo / Privados</td><td>'+p1(eff?eff.T:0)+' / '+p1(prv?prv.T:0)+'</td></tr><tr><td><b>Total</b></td><td><b>'+p1(c.tot)+'</b></td></tr>';
  delete cache.CG; if(tab==2&&cmpOK)drawC();
}
let q=0;const go=()=>{cancelAnimationFrame(q);q=requestAnimationFrame(render);};
function sync(){for(const k of ['S','Q','B']){const r=$('r'+k);r.value=w[k];r.style.setProperty('--ir-range-fill',w[k]+'%');$('n'+k).value=w[k];}}
const PRESET_IDS=['applyOpt','restore','equalWeights','spy100','qqq100','brk100','es'];
const PRESET_KEY='cg_preset_activo_v1';
// La cartera guardada es la vista inicial; el estado visual antiguo no se reutiliza.
let presetActivo='restore',carteraDirty=false;
function hayCambiosPersistibles(){
  const base=carteraParametrosEstablecidos;
  return w.S!==base.pesos.S||w.Q!==base.pesos.Q||w.B!==base.pesos.B||posiciones!==base.posiciones;
}
function actualizarEstadoEstablecer(){
  carteraDirty=hayCambiosPersistibles();
  const boton=$('es');
  if(!boton)return;
  boton.disabled=!carteraDirty;
  boton.setAttribute('aria-disabled',carteraDirty?'false':'true');
}
function marcarCarteraDirty(){actualizarEstadoEstablecer();}
function limpiarCarteraDirty(){actualizarEstadoEstablecer();}
function marcarPreset(id,guardar=true){
  if(!PRESET_IDS.includes(id))return;
  presetActivo=id;
  PRESET_IDS.forEach(pid=>{
    const boton=$(pid),activo=pid===id;
    boton.classList.toggle('preset-selected',activo);
    boton.setAttribute('aria-pressed',activo?'true':'false');
  });
  if(guardar)LS.set(PRESET_KEY,id);
}
function aplicarPesosPreset(pesos,preset){
  const cambio=pesos.S!==w.S||pesos.Q!==w.Q||pesos.B!==w.B;
  w={...pesos};
  marcarPreset(preset);sync();go();
  if(cambio)marcarCarteraDirty();
}
limpiarCarteraDirty();
function set(k,v){  // enteros que siempre suman 100: SPY reparte entre QQQ y BRK; QQQ solo mueve a BRK; BRK reparte entre SPY y QQQ
  limpiarNavegacion();
  const anterior={...w};
  v=Math.max(0,Math.min(100,Math.round(+v||0)));
  if(k==='Q'){v=Math.min(v,100-w.S);w.Q=v;w.B=100-w.S-v;}
  else{const o=k==='S'?['Q','B']:['S','Q'],r=100-v,so=w[o[0]]+w[o[1]],a=so<1?Math.round(r/2):Math.round(r*w[o[0]]/so);w[o[0]]=a;w[o[1]]=r-a;w[k]=v;}
  if(w.S!==anterior.S||w.Q!==anterior.Q||w.B!==anterior.B)marcarCarteraDirty();
  sync();go();
}
for(const k of ['S','Q','B']){$('r'+k).oninput=e=>set(k,e.target.value);$('n'+k).onchange=e=>set(k,e.target.value);}
function aplicarPosiciones(valor){
 const filas=(renderDetalle(calc())?.filas||[]).filter(r=>!r.ajuste).slice().sort((a,b)=>b.T-a.T||String(a.t).localeCompare(String(b.t)));
 const max=Math.max(1,filas.length),anterior=posiciones;
 posiciones=Math.min(max,Math.max(1,Math.round(Number(valor)||15)));
 if(posiciones!==anterior)marcarCarteraDirty();
 $('topN').value=String(posiciones);$('topNRange').value=String(posiciones);go();
}
$('topN').oninput=e=>aplicarPosiciones(e.target.value);
$('topNRange').oninput=e=>aplicarPosiciones(e.target.value);
function aplicarCobertura(objetivo){
 const todas=renderDetalle(calc())?.filas||[];
 const filas=todas.filter(r=>!r.ajuste).slice().sort((a,b)=>b.T-a.T||String(a.t).localeCompare(String(b.t)));
 const total=todas.reduce((a,r)=>a+r.T,0);objetivo=Math.max(1,Math.min(100,Math.round(Number(objetivo)||1)));
 let suma=0,n=0;
 for(const r of filas){suma+=r.T;n++;if(total>0&&100*suma/total>=objetivo)break;}
 const anterior=posiciones;
 posiciones=Math.max(1,n);
 if(posiciones!==anterior)marcarCarteraDirty();
 $('topN').value=String(posiciones);$('topNRange').value=String(posiciones);$('topCoverage').value=String(objetivo);$('topCoverageRange').value=String(objetivo);go();
}
// El campo numérico admite quedar vacío durante la edición; se aplica al confirmar.
$('topCoverage').onchange=e=>{
 const valor=e.target.value;
 if(valor==='')return;
 if(!Number.isFinite(Number(valor)))return;
 aplicarCobertura(valor);
};
$('topCoverageRange').oninput=e=>aplicarCobertura(e.target.value);
$('consolidadoGlobal').onclick=()=>seleccionarNivelConsolidado('global');
$('consolidadoSector').onclick=()=>seleccionarNivelConsolidado('sector');
$('consolidadoIndustria').onclick=()=>seleccionarNivelConsolidado('industria');
const aviso=(b,ok)=>{const t=b.dataset.t||(b.dataset.t=b.textContent);b.textContent=ok?'Guardado ✓':'No se pudo guardar';setTimeout(()=>b.textContent=t,1600);};
$('es').onclick=function(){
  const ok=LS.set(CARTERA_CONFIG_KEY,{pesos:{...w},posiciones});
  if(ok){
    LS.set('cg_pesos_v1',w);LS.set(TOP_N_KEY,posiciones);
    carteraParametrosEstablecidos={pesos:{...w},posiciones};
    marcarPreset('es');actualizarEstadoEstablecer();
  }
  aviso(this,ok);
};
if(carteraCompartidaUrl.estado==='valido'){
  const guardada=pesosGuardadosCartera;
  const base=guardada&&[guardada.S,guardada.Q,guardada.B].every(x=>Number.isInteger(x)&&x>=0&&x<=100)&&guardada.S+guardada.Q+guardada.B===100
    ? guardada : {S:M.w[0],Q:M.w[1],B:M.w[2]};
  if(w.S!==base.S||w.Q!==base.Q||w.B!==base.B)marcarCarteraDirty();
}
$('restore').onclick=()=>{
  limpiarNavegacion();
  const config=LS.get(CARTERA_CONFIG_KEY);
  const saved=config?.pesos||LS.get('cg_pesos_v1');
  w=saved&&[saved.S,saved.Q,saved.B].every(x=>Number.isInteger(x)&&x>=0)&&saved.S+saved.Q+saved.B===100
    ?{S:saved.S,Q:saved.Q,B:saved.B}:{...pesosBaseCartera};
  const cantidad=config?.posiciones??LS.get(TOP_N_KEY);
  posiciones=Number.isFinite(Number(cantidad))&&Number(cantidad)>0?Math.max(1,Math.round(Number(cantidad))):carteraParametrosEstablecidos.posiciones;
  carteraParametrosEstablecidos={pesos:{...w},posiciones};
  marcarPreset('restore');actualizarEstadoEstablecer();sync();go();
};
$('spy100').onclick=()=>{limpiarNavegacion();aplicarPesosPreset({S:100,Q:0,B:0},'spy100');};
$('qqq100').onclick=()=>{limpiarNavegacion();aplicarPesosPreset({S:0,Q:100,B:0},'qqq100');};
$('brk100').onclick=()=>{limpiarNavegacion();aplicarPesosPreset({S:0,Q:0,B:100},'brk100');};
$('equalWeights').onclick=()=>{limpiarNavegacion();aplicarPesosPreset({S:34,Q:33,B:33},'equalWeights');};
$('applyOpt').onclick=()=>{
  if(!PX||!PX.f)return;
  if(!cmpOK)initC();
  if(!cmpOK||!N)return;
  if(C.x){sincronizarAplicarOptimo();return;}
  C.period='all';ca=0;cb=N-1;C.from=PX.f[0];C.to=PX.f[cb];
  delete cache.CG;delete cache.OPT;delete cache.markowitz;
  drawC();
  const resultado=resultadoOptimizacion();
  if(!resultado||resultado.short||!resultado.best)return;
  const pesos=repartirPorcentaje(resultado.best.weights);
  limpiarNavegacion();
  const anteriores={...w};
  w={S:pesos[resultado.keys.indexOf('SPY')],Q:pesos[resultado.keys.indexOf('QQQ')],B:pesos[resultado.keys.indexOf('BRK-A')]};
  marcarPreset('applyOpt');
  if(w.S!==anteriores.S||w.Q!==anteriores.Q||w.B!==anteriores.B)marcarCarteraDirty();
  sync();
  delete cache.CG;delete cache.OPT;delete cache.markowitz;
  drawC();go();
};
// ---------------- comparativa cuantitativa ----------------
const OTHER_ETFS=__OTROS_ETF__,TODOS_ETF='__TODOS__';
const CP={OPT:token('--optimal'),CG:token('--portfolio'),EQ:'#E5B85C',SPY:CS.S,QQQ:CS.Q,'BRK-A':CS.B},LB={OPT:'Óptimo',CG:'Cartera',EQ:'Igual',SPY:'SPY',QQQ:'QQQ','BRK-A':'BRK'},OB=['CG','EQ','SPY','QQQ','BRK-A'];
const DIRECCION_DELTA={tot:1,ann:1,dsd:-1,mdd:1,dist:-1,rr:1,cor:-1,beta:-1};
const DIRECCION_VALOR={tot:1,ann:1,dsd:-1,mdd:1,dist:-1,rr:1};
const TONO_RANK={mejor:'rgba(112,220,139,.24)',medio:'rgba(229,185,64,.2)',peor:'rgba(255,117,117,.24)'};
let chartRenderQueue=Promise.resolve(),chartRenderVersion=0,cmpResizeObserver=null,cmpActivationId=0;
let optRenderQueue=Promise.resolve(),optRenderVersion=0;
let tab=1,cmpOK=false,C={chk:{CG:1,OPT:1,SPY:1,QQQ:1,'BRK-A':1},x:M.otro||'',dA:'CG',dB:'OPT',metric:'',trainPct:70,period:'all',fee:.1815,from:'',to:''},lgx=true,ca=0,cb=0,busy=false,bound=false,nivelBaseComparativa=100,indiceShapeBase100=0,N=0,TS=[],MO=[],YM=[],WK=[],REBALANCE_PLAN={kind:'months',months:1,label:'Mensual'};const cache={};let omitirOptimizacion=false;
window.addEventListener('resize',()=>{if(tab===1)['g2','g3'].forEach(i=>{try{Plotly.Plots.resize(i)}catch(e){}});else if(tab===2&&cmpOK)programarComparativaVisible(false);});
const chartColor=k=>CP[k]||'#B79CED',colK=k=>CP[k]||'#B79CED',nmK=k=>LB[k]||k;
const colorDelta=(k,delta,d,a,b)=>{
  const visible=k==='cor'?Math.abs(b)-Math.abs(a):k==='beta'?Math.abs(b-1)-Math.abs(a-1):Number(delta.toFixed(d))*DIRECCION_DELTA[k];
  return visible>1e-10?token('--positive'):visible< -1e-10?token('--negative'):token('--neutral');
};
function puntajeFila(k,v){
  if(k==='cor')return-Math.abs(v);                 // menor correlación absoluta = más diversificación
  if(k==='beta')return-Math.abs(v-1);              // beta más próxima a 1
  return DIRECCION_VALOR[k]===undefined?NaN:v*DIRECCION_VALOR[k];
}
function coloresFila(k,valores,d){
  const puntos=valores.map(v=>v===null||v===undefined||!Number.isFinite(Number(v))?NaN:puntajeFila(k,Number(Number(v).toFixed(d))));
  const validos=puntos.filter(Number.isFinite),mejor=Math.max(...validos),peor=Math.min(...validos);
  if(validos.length<2||mejor===peor)return puntos.map(()=>'');
  return puntos.map(v=>!Number.isFinite(v)?'':v===mejor?TONO_RANK.mejor:v===peor?TONO_RANK.peor:TONO_RANK.medio);
}
function fin(o){return o;}
function ser(k){
  if(cache[k])return cache[k];const o=PX.a[k];if(!o)return null;
  const valores=o.v,p=new Float64Array(N).fill(NaN);
  for(let i=0;i<valores.length;i++)p[o.s+i]=valores[i];
  return cache[k]=fin({s:o.s,p:p,netDividend:true});
}
function cart(){  // rebalanceo anual fijo, descontando compras y ventas
  const A=['SPY','QQQ','BRK-A'].map(ser);if(A.some(x=>!x))return null;
  const inicio=Math.max(0,Math.min(N-1,Number.isInteger(ca)?ca:0));
  const s0=Math.max(inicio,...A.map(x=>x.s)),hasta=Number.isInteger(cb)&&cb>s0?Math.min(cb,N-1):N-1;
  if(hasta<=s0)return null;
  const p=new Float64Array(N).fill(NaN),W=[w.S,w.Q,w.B].map(x=>x/100);
  const ventana=Number(C.trainPct)>0?ventanaOptimizacion(inicio,hasta,A):null;
  const desde=ventana&&!ventana.short?ventana.trainLast:s0;
  const fee=Math.max(0,Math.min(5,Number(C.fee)||0))/100,v=W.slice();
  const plan={kind:'months',months:12,label:'Anual'};REBALANCE_PLAN=plan;p[desde]=100;
  for(let i=desde+1;i<=hasta;i++){
    let total=0;for(let k=0;k<3;k++){v[k]*=A[k].p[i]/A[k].p[i-1];total+=v[k];}
    if(!(total>0&&Number.isFinite(total)))return null;
    if(YM.length>i&&Math.floor(YM[i]/12)!==Math.floor(YM[i-1]/12)){
      const turnover=v.reduce((sum,value,k)=>sum+Math.abs(value/total-W[k]),0);
      total*=Math.max(0,1-fee*turnover);
      for(let k=0;k<3;k++)v[k]=total*W[k];
    }
    p[i]=100*total;
  }
  return fin({s:desde,p:p,rebalance:plan,netDividends:A.every(x=>x.netDividend)});
}
function resultadoOptimizacion(){
  if(Number(C.trainPct)===0){delete cache.markowitz;delete cache.OPT;return null;}
  const clave=[ca,cb,C.x,C.fee,C.trainPct].join('|');
  if(cache.claveOpt!==clave){
    delete cache.markowitz;delete cache.OPT;cache.claveOpt=clave;
  }
  if(!Object.prototype.hasOwnProperty.call(cache,'markowitz'))cache.markowitz=calcularOptimo(ca,cb);
  return cache.markowitz;
}
function ventanaOptimizacion(a,b,series){
  if(!series.length||series.some(x=>!x))return null;
  const first=Math.max(a,...series.map(x=>x.s)),last=Math.min(b,N-1);
  if(last<=first)return null;
  const trainPct=Number(C.trainPct)||0;
  if(trainPct===0)return null;
  const corteSolicitado=first+Math.floor((last-first)*trainPct/100);
  const trainDays=(TS[corteSolicitado]-TS[first])/864e5,testDays=(TS[last]-TS[corteSolicitado])/864e5;
  const inSample=trainPct===0||trainDays<2*365.25||testDays<.5*365.25;
  // En ventanas demasiado cortas, se optimiza y evalúa sobre el rango completo.
  // No se bloquean series ni se presenta una prueba fuera de muestra ficticia.
  return {first:first,trainLast:inSample?last:corteSolicitado,last:last,trainPct:trainPct,
    trainDays:trainDays,testDays:testDays,inSample:inSample,short:false};
}
function porcentajeEntrenamientoDesdeCorte(fecha,primero,ultimo){
  const rango=ultimo-primero;
  if(rango<=0)return Number(C.trainPct)||0;
  const indice=idx(fecha,fecha)[0];
  return Math.max(10,Math.min(90,Math.round((indice-primero)*10/rango)*10));
}
function calcularOptimo(a,b){
  const universo=universoOptimizacion(a,b),keys=universo.keys;
  if(!keys.length||(!universo.broad&&universo.excluded.length))
    return {short:true,universe:universo};
  const window=ventanaOptimizacion(a,b,keys.map(ser));
  if(!window)return {short:true,universe:universo};
  const result=markowitz(window.first,window.trainLast,keys);
  if(!result||result.short)return Object.assign(result||{short:true},{universe:universo});
  return Object.assign(result,{
    short:false,universe:universo,
    shortSample:window.inSample||window.trainDays<3*365.25||window.testDays<365.25,
    inSample:window.inSample,
    trainFirst:window.first,trainLast:window.trainLast,trainPct:window.trainPct,
    validationFirst:window.inSample?window.first:window.trainLast,validationLast:window.last,
    trainDays:window.trainDays,testDays:window.testDays
  });
}
function serieCombinada(weights,keys,first,last,plan){
  const series=keys.map(ser);if(series.some(x=>!x))return null;
  const s=Math.max(first,...series.map(x=>x.s));if(last<=s)return null;
  const target=weights.slice(),current=weights.slice(),p=new Float64Array(N).fill(NaN);
  let nav=1;p[s]=100;
  const fee=Math.max(0,Math.min(5,Number(C.fee)||0))/100,regla=plan||REBALANCE_PLAN;
  for(let i=s+1;i<=last;i++){
    let growth=0;const drift=[];
    for(let k=0;k<keys.length;k++){
      const previo=series[k].p[i-1],actual=series[k].p[i];
      if(!(previo>0&&actual>0))return null;
      const value=current[k]*(actual/previo);drift[k]=value;growth+=value;
    }
    if(!(growth>0&&Number.isFinite(growth)))return null;
    for(let k=0;k<drift.length;k++)drift[k]/=growth;
    let rebalancear=false;
    if(regla.kind==='daily')rebalancear=true;
    else if(regla.kind==='weekly')rebalancear=WK.length>i&&WK[i]!==WK[i-1];
    else if(regla.kind==='months'){
      const n=Math.max(1,Number(regla.months)||1);
      rebalancear=YM.length>i?Math.floor(YM[i]/n)!==Math.floor(YM[i-1]/n):(n===1&&MO[i]!==MO[i-1]);
    }else if(regla.kind==='drift'){
      const desvio=drift.reduce((sum,value,k)=>sum+Math.abs(value-target[k]),0)/2;
      rebalancear=desvio+1e-12>=Math.max(.5,Number(regla.drift)||5)/100;
    }
    if(rebalancear){
      const turnover=drift.reduce((sum,value,k)=>sum+Math.abs(value-target[k]),0);
      growth*=Math.max(0,1-fee*turnover);
      for(let k=0;k<current.length;k++)current[k]=target[k];
    }else for(let k=0;k<current.length;k++)current[k]=drift[k];
    nav*=growth;p[i]=100*nav;
  }
  return {s:s,p:p,rebalance:regla,netDividends:series.every(x=>x.netDividend)};
}
function obtenerSerieOpt(){
  const resultado=resultadoOptimizacion();
  if(Object.prototype.hasOwnProperty.call(cache,'OPT'))return cache.OPT;
  if(!resultado||resultado.short)return cache.OPT=null;
  return cache.OPT=serieCombinada(resultado.best.weights,resultado.keys,
    resultado.validationFirst,resultado.validationLast,resultado.best.plan);
}
function obtenerSerieEquiponderada(){
  const clave=[ca,cb,C.x,C.fee,C.trainPct].join('|');
  if(cache.claveEQ===clave&&Object.prototype.hasOwnProperty.call(cache,'EQ'))return cache.EQ;
  cache.claveEQ=clave;
  const keys=clavesOptimizacion(ca,cb),series=keys.map(ser);
  if(!keys.length||series.some(x=>!x))return cache.EQ=null;
  const ventana=Number(C.trainPct)>0?ventanaOptimizacion(ca,cb,series):null;
  const desde=ventana?(ventana.inSample?ventana.first:ventana.trainLast):Math.max(ca,...series.map(x=>x.s));
  return cache.EQ=serieCombinada(Array(keys.length).fill(1/keys.length),keys,desde,cb,
    {kind:'months',months:12,label:'Anual'});
}
function get(k){
  if(k==='CG'){
    const clave=[ca,cb,w.S,w.Q,w.B,C.x,C.fee,C.trainPct].join('|');
    if(cache.claveCG!==clave){delete cache.CG;cache.claveCG=clave;}
    if(!Object.prototype.hasOwnProperty.call(cache,'CG'))cache.CG=cart();
    return cache.CG;
  }
  if(k==='OPT')return obtenerSerieOpt();
  if(k==='EQ')return obtenerSerieEquiponderada();
  return ser(k);
}
const mean=x=>x.reduce((s,v)=>s+v,0)/x.length,sd=x=>{const m=mean(x);return Math.sqrt(x.reduce((s,v)=>s+(v-m)*(v-m),0)/(x.length-1));};
const fd=i=>{const z=PX.f[i].split('-');return z[2]+'/'+z[1]+'/'+z[0];};
function formatoTramoComparativa(desde,hasta){
  const dias=(TS[hasta]-TS[desde])/864e5;
  return fd(desde)+' a '+fd(hasta)+' · '+(dias/365.25).toFixed(1)+' años';
}
function fm(v,d,u,sg){if(v===Infinity)return '∞';if(v===-Infinity)return '−∞';if(v===null||v===undefined||!Number.isFinite(v))return '-';const n=Number(v.toFixed(d));return (n<0?'−':(sg&&n>0?'+':''))+fmtN(Math.abs(n),d)+(u||'');}
function selK(){
  const disponibles=['CG','OPT','EQ','SPY','QQQ','BRK-A'];
  if(C.x&&C.x!=='__TODOS__')disponibles.push(C.x);
  return disponibles.filter(k=>C.chk[k]&&(!(typeof omitirOptimizacion!=='undefined'&&omitirOptimizacion)||k!=='OPT')&&get(k));
}
function metricasSerie(o,inicio,fin){
  if(!o||o.s>fin)return null;
  const desde=Math.max(inicio,o.s);
  if(desde>fin||!(Number.isFinite(o.p[desde])&&o.p[desde]>0))return null;
  if(fin-desde<1)return null;
  const p=o.p,r=[];
  for(let i=desde+1;i<=fin;i++){
    if(!(Number.isFinite(p[i-1])&&Number.isFinite(p[i])&&p[i-1]>0&&p[i]>0))return null;
    r.push(p[i]/p[i-1]-1);
  }
  const dias=(TS[fin]-TS[desde])/864e5;
  if(!(dias>0))return null;
  const F=r.length/(dias/365.25),tot=p[fin]/p[desde]-1;
  const ann=dias>=30?Math.pow(1+tot,365.25/dias)-1:NaN;
  const vol=r.length>=20?sd(r)*Math.sqrt(F):NaN;
  let negativos2=0,dsd=NaN,rr=NaN;
  if(r.length>=20){
    for(const retorno of r)if(retorno<0)negativos2+=retorno*retorno;
    const anios=dias/365.25;
    dsd=Math.sqrt(negativos2/anios)*100;
    const cagrPct=ann*100;
    rr=Number.isFinite(cagrPct)?(dsd>1e-12?(cagrPct/dsd-1)*100:cagrPct>1e-12?Infinity:cagrPct< -1e-12?-Infinity:NaN):NaN;
  }
  let mdd=NaN,dist=NaN;
  if(r.length>=2){
    mdd=0;let pk=-Infinity;
    for(let i=desde;i<=fin;i++){const v=p[i];if(v>pk)pk=v;const caida=(v/pk-1)*100;if(caida<mdd)mdd=caida;}
    dist=pk>0?Math.max(0,(pk/p[fin]-1)*100):NaN;
  }
  return {tot:tot*100,ann:ann*100,retorno:(dias>=30?ann:tot)*100,vol:vol*100,dsd:dsd,mdd:mdd,dist:dist,
    rr:rr,start:desde,n:fin-desde,dias:dias};
}
function serieMetricaExpansiva(o,inicio,fin,tipo){
  const salida=Array(N).fill(null);
  if(!o||!['rr','mdd'].includes(tipo)||o.s>fin)return salida;
  const desde=Math.max(inicio,o.s),base=o.p[desde];
  if(desde>=fin||!(Number.isFinite(base)&&base>0))return salida;
  let pico=base,peorCaida=0,negativos2=0;
  for(let i=desde+1;i<=fin;i++){
    const previo=o.p[i-1],actual=o.p[i];
    if(!(Number.isFinite(previo)&&previo>0&&Number.isFinite(actual)&&actual>0))break;
    const retorno=actual/previo-1;
    if(retorno<0)negativos2+=retorno*retorno;
    if(actual>pico)pico=actual;
    const caida=(actual/pico-1)*100;
    if(caida<peorCaida)peorCaida=caida;
    if(tipo==='mdd'){
      if(i-desde>=2)salida[i]=peorCaida;
      continue;
    }
    if(i-desde<20)continue;
    const dias=TS[i]-TS[desde];
    if(!(dias>=30*864e5))continue;
    const anios=dias/864e5/365.25;
    const dsd=Math.sqrt(negativos2/anios)*100;
    const cagr=(Math.pow(actual/base,1/anios)-1)*100;
    if(Number.isFinite(cagr)&&dsd>1e-12)salida[i]=(cagr/dsd-1)*100;
  }
  return salida;
}
function stats(keys,a,b,ref,anchors){
  const S=keys.map(get),res={};
  const disponibles=S.some(o=>o&&o.s<=b&&Number.isFinite(o.p[b])&&o.p[b]>0);
  if(!disponibles)return null;
  keys.forEach((k,i)=>{
    const o=S[i];
    res[k]=o?metricasSerie(o,Math.max(a,o.s),b):null;
  });
  const dias=(TS[b]-TS[a])/864e5;
  return {a2:a,res,dias,n:b-a,start:a,end:b};
}
const OPT_BASE=['SPY','QQQ','BRK-A'],OPT_LABELS={SPY:'SPY',QQQ:'QQQ','BRK-A':'BRK'};
function universoOptimizacion(a=ca,b=cb){
  const extras=C.x===TODOS_ETF?OTHER_ETFS.slice():C.x&&!OPT_BASE.includes(C.x)?[C.x]:[];
  const solicitados=[...new Set(OPT_BASE.concat(extras))];
  const cargados=solicitados.map(k=>({k,o:ser(k)}))
    .filter(x=>x.o&&x.o.s<=b&&Number.isFinite(x.o.p[b])&&x.o.p[b]>0);
  const first=cargados.length?Math.max(a,...cargados.map(x=>x.o.s)):a;
  const completos=cargados.filter(({o})=>{
    for(let i=first;i<=b;i++)if(!(Number.isFinite(o.p[i])&&o.p[i]>0))return false;
    return first<b;
  });
  const validos=new Set(completos.map(x=>x.k));
  return {
    keys:completos.map(x=>x.k),first:first,total:solicitados.length,
    available:completos.length,excluded:solicitados.filter(k=>!validos.has(k)),
    broad:C.x===TODOS_ETF
  };
}
function clavesOptimizacion(a=ca,b=cb){return universoOptimizacion(a,b).keys;}
const OPT_REBALANCE_PLANS=[
  {kind:'months',months:12,label:'Anual'}
];
function metricOpt(weights,returns,dias,first,planOverride){
  const n=returns[0].length,anios=dias/365.25;if(!n||anios<=0)return null;
  const target=weights.slice(),current=weights.slice();
  const plan=planOverride||(typeof REBALANCE_PLAN!=='undefined'&&REBALANCE_PLAN?REBALANCE_PLAN:{kind:'months',months:12,label:'Anual'});
  const fee=first===undefined?0:Math.max(0,Math.min(5,Number(C.fee)||0))/100;
  let log=0,negativos2=0,nav=1,costoAcumulado=0,volumenOperado=0,rebalanceos=0;
  for(let i=0;i<n;i++){
    let growth=0;const drift=[];
    for(let k=0;k<weights.length;k++){
      const r=returns[k][i];if(!Number.isFinite(r)||r<=-1)return null;
      const value=current[k]*(1+r);drift[k]=value;growth+=value;
    }
    if(!Number.isFinite(growth)||growth<=0)return null;
    for(let k=0;k<drift.length;k++)drift[k]/=growth;
    let r=growth-1,rebalancear=false;
    if(first!==undefined){
      const idx=first+i+1;
      if(plan.kind==='daily')rebalancear=true;
      else if(plan.kind==='weekly')rebalancear=typeof WK!=='undefined'&&WK.length>idx&&WK[idx]!==WK[idx-1];
      else if(plan.kind==='months'){
        const m=Math.max(1,Number(plan.months)||1);
        rebalancear=typeof YM!=='undefined'&&YM.length>idx
          ?Math.floor(YM[idx]/m)!==Math.floor(YM[idx-1]/m)
          :(m===1&&MO[idx]!==MO[idx-1]);
      }else if(plan.kind==='drift'){
        const desvio=drift.reduce((sum,value,k)=>sum+Math.abs(value-target[k]),0)/2;
        rebalancear=desvio+1e-12>=Math.max(.5,Number(plan.drift)||5)/100;
      }
    }
    if(rebalancear){
      const turnover=drift.reduce((sum,value,k)=>sum+Math.abs(value-target[k]),0);
      const volumen=nav*growth*turnover;
      volumenOperado+=volumen;costoAcumulado+=volumen*fee;rebalanceos++;
      r=growth*(1-fee*turnover)-1;
      for(let k=0;k<current.length;k++)current[k]=target[k];
    }else for(let k=0;k<current.length;k++)current[k]=drift[k];
    if(r<=-1)return null;
    if(r<0)negativos2+=r*r;
    nav*=1+r;log+=Math.log1p(r);
  }
  const downsideVol=Math.sqrt(negativos2/anios),cagr=Math.expm1(log/anios);
  const score=downsideVol>1e-12?cagr/downsideVol:(cagr>1e-12?Infinity:cagr< -1e-12?-Infinity:0);
  return Number.isFinite(cagr)&&Number.isFinite(downsideVol)?{
    weights:weights.slice(),plan:Object.assign({},plan),cagr:cagr,downsideVol:downsideVol,
    score:score,feeRate:fee*100,rebalanceCount:rebalanceos,
    grossTradedInitial:volumenOperado,transactionCostInitialPct:costoAcumulado*100
  }:null;
}
function fronteraEficiente(points){
  const ordenados=points.slice().sort((x,y)=>x.downsideVol-y.downsideVol||y.cagr-x.cagr),frontera=[];
  let mayor=-Infinity;
  for(const p of ordenados)if(p.cagr>mayor+1e-9){frontera.push(p);mayor=p.cagr;}
  return frontera;
}
function markowitz(a,b,keysOverride){
  const keys=keysOverride||OPT_BASE.concat(C.x&&!OPT_BASE.includes(C.x)?[C.x]:[]);
  const series=keys.map(get);
  if(series.some(x=>!x))return {short:true};
  const first=Math.max(a,...series.map(x=>x.s)),n=b-first;
  if(n<1)return {short:true,first:first};
  const returns=series.map(x=>{const r=[];for(let i=first+1;i<=b;i++)r.push(x.p[i]/x.p[i-1]-1);return r;});
  const days=(TS[b]-TS[first])/864e5;
  if(days<=0)return {short:true,first:first};
  return markowitzAmplio(keys,returns,first,days,n);
}
function markowitzAmplio(keys,returns,first,days,n){
  const cantidad=keys.length,evaluados=new Map();
  if(!cantidad||!returns.length||returns.some(x=>x.length!==returns[0].length))return null;
  const normalizar=pesos=>{
    const ajustados=pesos.map(x=>Math.max(0,Number(x)||0)),suma=ajustados.reduce((a,b)=>a+b,0);
    if(!(suma>0))return Array(cantidad).fill(1/cantidad);
    for(let i=0;i<ajustados.length;i++)ajustados[i]/=suma;
    const mayor=ajustados.indexOf(Math.max(...ajustados));
    ajustados[mayor]+=1-ajustados.reduce((a,b)=>a+b,0);return ajustados;
  };
  const clave=pesos=>pesos.map(x=>x.toFixed(8)).join(',');
  const mejorQue=(a,b)=>{
    if(!a)return false;if(!b)return true;
    if(a.score===b.score)return a.cagr>b.cagr+1e-12;
    return a.score>b.score+1e-12;
  };
  const evaluar=pesos=>{
    const w=normalizar(pesos),id=clave(w);if(evaluados.has(id))return evaluados.get(id);
    let mejor=null;
    for(const plan of OPT_REBALANCE_PLANS){
      const m=metricOpt(w,returns,days,first,plan);if(mejorQue(m,mejor))mejor=m;
    }
    evaluados.set(id,mejor);return mejor;
  };
  let semilla=2166136261;
  for(const c of keys.join('|')+':'+n)semilla=Math.imul(semilla^c.charCodeAt(0),16777619)>>>0;
  const aleatorio=()=>{semilla=(Math.imul(1664525,semilla)+1013904223)>>>0;return semilla/4294967296;};
  const inicios=[Array(cantidad).fill(1/cantidad)];
  for(let i=0;i<cantidad;i++){const w=Array(cantidad).fill(0);w[i]=1;inicios.push(w);}
  for(let intento=0;intento<12;intento++)inicios.push(normalizar(Array.from({length:cantidad},()=>-Math.log(Math.max(1e-12,aleatorio())))));
  const iniciales=[];for(const inicio of inicios){const m=evaluar(inicio);if(m)iniciales.push(m);}
  if(!iniciales.length)return null;
  iniciales.sort((a,b)=>mejorQue(a,b)?-1:mejorQue(b,a)?1:0);
  for(const seed of iniciales.slice(0,Math.min(6,iniciales.length))){
    let pesos=seed.weights.slice(),actual=seed;
    for(const paso of [.10,.03,.01,.003])for(let intento=0;intento<12;intento++){
      const donantes=pesos.map((x,i)=>x>1e-8?i:-1).filter(i=>i>=0);if(!donantes.length)break;
      const desde=donantes[Math.floor(aleatorio()*donantes.length)];
      let hacia=Math.floor(aleatorio()*(cantidad-1));if(hacia>=desde)hacia++;
      const movimiento=Math.min(pesos[desde],paso*(.35+.65*aleatorio()));if(movimiento<=1e-10)continue;
      const candidata=pesos.slice();candidata[desde]-=movimiento;candidata[hacia]+=movimiento;
      const metrica=evaluar(candidata);if(mejorQue(metrica,actual)){pesos=metrica.weights.slice();actual=metrica;}
    }
  }
  const points=[...evaluados.values()].filter(Boolean),best=points.reduce((a,b)=>mejorQue(b,a)?b:a,null);
  return {keys:keys,basePoints:iniciales,points:points,frontier:fronteraEficiente(points),
    best:best,days:days,n:n,first:first,returns:returns,approximate:true,
    searchMethod:'multi-start',searchStarts:inicios.length,searchEvaluations:evaluados.size};
}
function repartirPorcentaje(pesos){
  const total=pesos.reduce((sum,value)=>sum+Math.max(0,Number(value)||0),0);
  if(total<=0)return pesos.map(()=>0);
  const exactos=pesos.map(value=>Math.max(0,Number(value)||0)*100/total);
  const enteros=exactos.map(Math.floor);
  let faltan=100-enteros.reduce((sum,value)=>sum+value,0);
  const orden=exactos.map((value,i)=>({i,resto:value-enteros[i]})).sort((a,b)=>b.resto-a.resto||a.i-b.i);
  for(let i=0;i<faltan;i++)enteros[orden[i%orden.length].i]++;
  return enteros;
}
function repartirPorcentajeDecimal(pesos){
  const total=pesos.reduce((sum,value)=>sum+Math.max(0,Number(value)||0),0);
  if(total<=0)return pesos.map(()=>0);
  const exactos=pesos.map(value=>Math.max(0,Number(value)||0)*1000/total);
  const decimas=exactos.map(Math.floor);
  let faltan=1000-decimas.reduce((sum,value)=>sum+value,0);
  const orden=exactos.map((value,i)=>({i,resto:value-decimas[i]})).sort((a,b)=>b.resto-a.resto||a.i-b.i);
  for(let i=0;i<faltan;i++)decimas[orden[i%orden.length].i]++;
  return decimas.map(value=>value/10);
}
function renderEstadisticos(result,st){
  const tabla=$('ct');if(!tabla)return;
  const metricas=[
    ['Retorno','retorno',0,'%','Rendimiento compuesto del período; anualizado solo en ventanas de 30 días o más.',1],
    ['Riesgo','dsd',0,'%','Volatilidad negativa anualizada',-1],
    ['Eficiencia','rr',0,'%','Retorno adicional por cada unidad de riesgo, expresado como porcentaje sobre una relación 1 a 1. Se calcula como (rendimiento anualizado compuesto / volatilidad negativa anualizada − 1) × 100.',1],
    ['Máx. caída','mdd',0,'%','Máxima caída desde un máximo previo',1]
  ];
  const base=['OPT','CG','EQ','SPY','QQQ','BRK-A'];
  const extras=[C.x].filter(k=>k&&k!=='__TODOS__'&&!base.includes(k));
  const columnas=base.concat(extras);
  const visibles=columnas.filter(k=>!!C.chk[k]||k===C.dA||k===C.dB);
  const escalas=metricas.map(m=>{
    const key=m[1],sentido=m[5];
    const validos=visibles.map(k=>({k,v:st&&st.res&&st.res[k]?st.res[k][key]:NaN}))
      .filter(x=>Number.isFinite(x.v));
    if(!validos.length)return new Map();
    const minimo=Math.min(...validos.map(x=>x.v)),maximo=Math.max(...validos.map(x=>x.v));
    return new Map(validos.map(x=>{
      const relativo=maximo-minimo>1e-12?(x.v-minimo)/(maximo-minimo):.5;
      const favorable=sentido<0?1-relativo:relativo;
      const nivel=maximo-minimo>1e-12?Math.max(0,Math.min(4,Math.round(favorable*4))):2;
      return [x.k,'metric-cell metric-rank-'+nivel];
    }));
  });
  let html='<thead><tr><th>Serie</th>'+metricas.map(([label,key,d,u,ayuda])=>'<th title="'+ayuda+'"'+(key==='rr'?' class="metric-highlight"':'')+'>'+label+'</th>').join('')+'</tr></thead><tbody>';
  visibles.forEach(k=>{
    const valores=st&&st.res&&st.res[k]?st.res[k]:null;
    const nombre=nmK(k),color=typeof chartColor==='function'?chartColor(k):colK(k);
    html+='<tr><td class="series-name" title="'+nombre+'"><span style="color:'+color+'">'+nombre+'</span></td>'+
      metricas.map(([label,key,d,u],j)=>{
        const valor=valores?valores[key]:NaN;
        const clase=(escalas[j].get(k)||'metric-cell')+(key==='rr'?' metric-highlight':'');
        return '<td class="'+clase+'">'+fm(valor,d,u)+'</td>';
      }).join('')+'</tr>';
  });
  if(C.dA&&C.dB&&C.dA!==C.dB&&st){
    const serieA=get(C.dA),serieB=get(C.dB);
    const inicio=Math.max(st.a2,serieA?serieA.s:st.a2,serieB?serieB.s:st.a2);
    const ma=serieA?metricasSerie(serieA,inicio,st.end):null;
    const mb=serieB?metricasSerie(serieB,inicio,st.end):null;
    const diferencias=metricas.map(([label,key,d,u])=>{
      const a=ma?ma[key]:NaN,b=mb?mb[key]:NaN;
      const valor=Number.isFinite(a)&&Number.isFinite(b)?a-b:NaN;
      return '<td'+(key==='rr'?' class="metric-highlight"':'')+'>'+fm(valor,d,u,true)+'</td>';
    }).join('');
    html+='<tr class="delta-row"><td class="series-name"><b>Δ '+nmK(C.dA)+' − '+nmK(C.dB)+'</b></td>'+diferencias+'</tr>';
  }
  tabla.innerHTML=html+'</tbody>';
}


function actualizarPanelOptimo(result){
  const panel=$('optWeightsOverlay');if(!panel)return;
  if(!result||result.short||!result.best||!result.keys||!result.keys.length){
    panel.hidden=true;panel.innerHTML='';panel.dataset.firma='';return;
  }
  const partes=result.keys.map((k,i)=>({
    k,label:OPT_LABELS[k]||nmK(k),valor:Math.max(0,Number(result.best.weights[i])*100)
  })).filter(x=>x.valor>1e-6);
  if(!partes.length){panel.hidden=true;panel.innerHTML='';panel.dataset.firma='';return;}
  const firma=partes.map(x=>x.k+':'+x.valor.toFixed(8)).join('|');
  if(!panel.hidden&&panel.dataset.firma===firma&&panel.querySelector('#optWeightDonut'))return;
  panel.dataset.firma=firma;
  const paleta=['#BE82FF','#FF50A0','#58C4D9','#E5B85C','#FFFFFF','#78B88D'];
  const colores=partes.map((x,i)=>Object.prototype.hasOwnProperty.call(CP,x.k)?chartColor(x.k):paleta[i%paleta.length]);
  panel.innerHTML='<div class="opt-w-title"><b>Distribución del Óptimo</b></div>'+
    '<div class="opt-w-layout"><div id="optWeightDonut" role="img" aria-label="Distribución de ponderaciones del Óptimo"></div></div>';
  panel.hidden=false;
  const renderDonut=Plotly.react('optWeightDonut',[{
    type:'pie',hole:.58,sort:false,direction:'clockwise',rotation:0,
    labels:partes.map(x=>x.label),values:partes.map(x=>x.valor),
    marker:{colors:colores,line:{color:BG,width:2}},
    domain:{x:[.08,.92],y:[.05,.95]},
    text:envolverEtiquetas(partes.map(x=>x.label),donutLabelMaxChars('optWeightDonut',11)),
    textfont:{size:12,color:'#F0E6FA'},
    texttemplate:'%{text}<br>%{value:.0f}%',
    textposition:'outside',automargin:false,showlegend:false,
    hovertemplate:'<b>%{label}</b><br>%{percent:.0%} del Óptimo<extra></extra>'
  }],Object.assign({},L0,{
    autosize:true,margin:{l:12,r:12,t:5,b:5},transition:{duration:0},
    uirevision:'opt-weight-static',showlegend:false,annotations:[]
  }),Object.assign({},cfg,{responsive:true}));
  const contenedorDonut=panel.querySelector('.opt-w-layout');
  if(contenedorDonut&&!contenedorDonut.__irResizeObserver&&typeof ResizeObserver!=='undefined'){
    contenedorDonut.__irResizeObserver=new ResizeObserver(()=>requestAnimationFrame(ajustarTamanoAnilloOptimo));
    contenedorDonut.__irResizeObserver.observe(contenedorDonut);
  }
  if(renderDonut&&typeof renderDonut.then==='function')renderDonut.then(()=>requestAnimationFrame(()=>requestAnimationFrame(ajustarTamanoAnilloOptimo)));
}

function reactOpt(traces,layout,options=cfg){
  const version=++optRenderVersion;
  optRenderQueue=optRenderQueue.catch(()=>{}).then(()=>{
    if(version!==optRenderVersion)return;
    return Plotly.react('opt',traces,layout,options);
  }).catch(()=>{
    if(version===optRenderVersion&&$('optNote'))$('optNote').textContent+=' No se pudo refrescar la frontera.';
  });
}
function ajustarTamanoAnilloOptimo(){try{Plotly.Plots.resize('optWeightDonut')}catch(e){}}

function drawMarkowitz(a,b){
  const nota=$('optNote');
  if(nota)nota.textContent='';
}
function sincronizarAplicarOptimo(){
  const boton=$('applyOpt');if(!boton)return;
  const bloqueado=!!C.x||Number(C.trainPct)===0;
  boton.disabled=bloqueado;  boton.title=C.x
    ?'La frontera incluye un ETF adicional; seleccioná «Ninguno» para aplicar un Óptimo comparable con la Cartera editable.'
    :Number(C.trainPct)===0
      ?'El ajuste 0% no define una muestra de entrenamiento para optimizar.'
      :'Aplica la mejor combinación histórica para SPY, QQQ y BRK';
}
function initC(){
  cmpOK=true;
  if(!PX||!PX.f){$('cs').innerHTML='<span class="w">Datos de precios no disponibles'+(PX&&PX.err?': '+PX.err:'')+'.</span>';$('cc').style.display='none';$('cmp').style.display='none';return;}
  N=PX.f.length;TS=PX.f.map(s=>Date.parse(s+'T00:00:00Z'));MO=PX.f.map(s=>+s.slice(5,7));YM=PX.f.map(s=>Number(s.slice(0,4))*12+Number(s.slice(5,7))-1);WK=PX.f.map(s=>{const d=new Date(s+'T00:00:00Z');d.setUTCDate(d.getUTCDate()-((d.getUTCDay()+6)%7));return Math.floor(d.getTime()/604800000);});
  const sv=LS.get('cg_comp_v1');if(sv&&sv.chk){C=Object.assign(C,sv);}
  C.chk=Object.assign({CG:1,OPT:1,EQ:1,SPY:1,QQQ:1,'BRK-A':1},C.chk||{});
  if(sv&&sv.chk&&!Object.prototype.hasOwnProperty.call(sv.chk,'OPT'))C.chk.OPT=1;
  if(sv&&sv.trainPct===undefined&&C.dA==='CG'&&C.dB==='SPY')C.dB='OPT';
   C.metric=['','rr','mdd'].includes(C.metric)?C.metric:'';
  C.trainPct=[0,10,20,30,40,50,60,70,80,90].includes(Number(C.trainPct))?Number(C.trainPct):70;
  C.fee=.1815;delete C.rebalance;delete C.drift;
  C.period=C.period||'all';
  const ex=OTHER_ETFS.filter(k=>Object.prototype.hasOwnProperty.call(PX.a,k)).sort();
  if(C.x!==TODOS_ETF&&!ex.includes(C.x))C.x='';
  if(C.x&&C.x!==TODOS_ETF&&C.chk[C.x]===undefined)C.chk[C.x]=1;
  sincronizarAplicarOptimo();
  const renderSelector=()=>{
    const variables=['CG','OPT','EQ','SPY','QQQ','BRK-A'];if(C.x&&C.x!==TODOS_ETF&&!variables.includes(C.x))variables.push(C.x);
    $('chips').innerHTML=variables.map(k=>'<label class="chip" style="color:'+colK(k)+'"><input type="checkbox" data-k="'+k+'">'+nmK(k)+'</label>').join('');
    document.querySelectorAll('#chips input').forEach(e=>e.onchange=()=>{C.chk[e.dataset.k]=e.checked?1:0;drawC();});
  };
  const actualizarDeltas=()=>{
    const deltaKeys=['OPT'].concat(OB,C.x&&C.x!==TODOS_ETF?[C.x]:[]);
    if(C.dA&&!deltaKeys.includes(C.dA))C.dA='CG';
    if(C.dB&&!deltaKeys.includes(C.dB))C.dB='OPT';
    const opts='<option value="">—</option>'+deltaKeys.map(k=>'<option value="'+k+'">'+(LB[k]||(k===C.x?'Otro · '+k:nmK(k)))+'</option>').join('');
    $('da').innerHTML=opts;$('db').innerHTML=opts;
    sincronizarSelectoresDiferencial();
  };
  renderSelector();
  $('cx').innerHTML='<option value="'+TODOS_ETF+'">Todos</option><option value="">Ninguno</option>'+ex.map(k=>'<option value="'+k+'">'+k+(PX.m[k]?' · '+PX.m[k].n.slice(0,34):'')+'</option>').join('');
  $('cx').value=C.x;$('cmpMetric').value=C.metric;
  actualizarDeltas();$('trainPct').value=String(C.trainPct);$('trainPctValue').textContent=C.trainPct+'%';
  $('cx').onchange=e=>{
    const anterior=C.x;C.x=e.target.value;
    if(C.x&&C.x!==TODOS_ETF)C.chk[C.x]=1;
    if(C.dA===anterior)C.dA='CG';if(C.dB===anterior)C.dB='OPT';
    actualizarDeltas();renderSelector();sincronizarAplicarOptimo();drawC();
  };
  $('da').onchange=e=>{C.dA=e.target.value;if(C.dA&&C.dA===C.dB)C.dB='';sincronizarSelectoresDiferencial();drawC();};
  $('db').onchange=e=>{C.dB=e.target.value;if(C.dB&&C.dB===C.dA)C.dA='';sincronizarSelectoresDiferencial();drawC();};
  $('trainPct').onchange=e=>{C.trainPct=Number(e.target.value);$('trainPctValue').textContent=C.trainPct+'%';delete cache.CG;delete cache.OPT;delete cache.markowitz;drawC();};
   $('cmpMetric').onchange=e=>{C.metric=['rr','mdd'].includes(e.target.value)?e.target.value:'';drawC();};
  const ajustarEntrenamiento=delta=>{const selector=$('trainPct'),actual=Number(selector.value)||0,nuevo=Math.max(0,Math.min(90,actual+delta));if(nuevo===actual)return;selector.value=String(nuevo);selector.dispatchEvent(new Event('change',{bubbles:true}));};
  $('trainPctUp').onclick=()=>ajustarEntrenamiento(10);
  $('trainPctDown').onclick=()=>ajustarEntrenamiento(-10);
  $('dateFrom').onchange=aplicarFechas;$('dateTo').onchange=aplicarFechas;
  $('dateFromText').onchange=()=>{const iso=fechaDMYtoISO($('dateFromText').value);if(!iso){syncPeriodControls();return;}$('dateFrom').value=iso;aplicarFechas();};
  $('dateToText').onchange=()=>{const iso=fechaDMYtoISO($('dateToText').value);if(!iso){syncPeriodControls();return;}$('dateTo').value=iso;aplicarFechas();};
  document.querySelectorAll('#p2 .calendar-button').forEach(btn=>btn.onclick=()=>{const picker=$(btn.dataset.dateTarget);try{if(typeof picker.showPicker==='function')picker.showPicker();else picker.click();}catch(e){picker.click();}});
  $('ce').onclick=function(){const estado=Object.assign({},C,{lgx:lgx});delete estado.fee;aviso(this,LS.set('cg_comp_v1',estado));};
  $('rangeControls').querySelectorAll('button').forEach(b=>b.onclick=()=>aplicarPeriodo(b.dataset.period));
  if(!cmpResizeObserver&&typeof ResizeObserver!=='undefined'){
    const area=$('p2').querySelector('.chart-wrap');
    if(area){cmpResizeObserver=new ResizeObserver(()=>{
      if(tab!==2||!cmpOK)return;
      const grafico=$('cch');
      if(!grafico||!grafico._fullLayout){programarComparativaVisible(false);return;}
      requestAnimationFrame(()=>{if(tab===2){try{Plotly.Plots.resize(grafico)}catch(e){}}});
    });cmpResizeObserver.observe(area);}
  }
  const k0=selK();ca=Math.max(0,...k0.map(k=>get(k).s));cb=N-1;
  if(C.period==='custom'&&C.from&&C.to){const r=idx(C.from,C.to);ca=Math.max(r[0],...k0.map(k=>get(k).s));cb=Math.min(r[1],N-1);if(cb-ca<1)C.period='all';}
  if(C.period==='custom'){C.from=PX.f[ca];C.to=PX.f[cb];syncPeriodControls();}else aplicarPeriodo(C.period,false);
  drawC();
}
function fechaDMYtoISO(valor){
  const m=/^(\d{1,2})\/(\d{1,2})\/(\d{2}|\d{4})$/.exec(String(valor||'').trim());if(!m)return null;
  const d=Number(m[1]),mes=Number(m[2]);let anio=Number(m[3]);
  if(m[3].length===2)anio+=anio>=70?1900:2000;
  const fecha=new Date(Date.UTC(anio,mes-1,d));
  if(fecha.getUTCFullYear()!==anio||fecha.getUTCMonth()!==mes-1||fecha.getUTCDate()!==d)return null;
  return String(anio).padStart(4,'0')+'-'+String(mes).padStart(2,'0')+'-'+String(d).padStart(2,'0');
}
function fechaISOtoDMY(valor){
  if(!/^\d{4}-\d{2}-\d{2}$/.test(String(valor||'')))return '';
  const [anio,mes,dia]=valor.split('-');return dia+'/'+mes+'/'+anio;
}
function syncPeriodControls(){
  if(!N)return;
  const desde=$('dateFrom'),hasta=$('dateTo');
  desde.min=hasta.min=PX.f[0];desde.max=hasta.max=PX.f[N-1];
  desde.value=PX.f[Math.max(0,Math.min(N-1,ca))]||PX.f[0];
  hasta.value=PX.f[Math.max(0,Math.min(N-1,cb))]||PX.f[N-1];
  $('dateFromText').value=fechaISOtoDMY(desde.value);
  $('dateToText').value=fechaISOtoDMY(hasta.value);
  document.querySelectorAll('#rangeControls button').forEach(b=>b.classList.toggle('active',b.dataset.period===C.period));
}
function clavesBaseSeleccionadas(){
  const solicitadas=['CG','OPT','EQ','SPY','QQQ','BRK-A'].filter(k=>C.chk[k]&&(!(typeof omitirOptimizacion!=='undefined'&&omitirOptimizacion)||k!=='OPT'));
  if(C.x&&C.x!=='__TODOS__'&&C.chk[C.x])solicitadas.push(C.x);
  if(C.x==='__TODOS__')solicitadas.push(...clavesOptimizacion(ca,cb));
  if(C.dA)solicitadas.push(C.dA);if(C.dB)solicitadas.push(C.dB);
  const keys=[];
  solicitadas.forEach(k=>{
    if(k==='CG'||k==='EQ')keys.push(...OPT_BASE);
    else if(k==='OPT')keys.push(...clavesOptimizacion(ca,cb));
    else keys.push(k);
  });
  return [...new Set(keys)].filter(k=>ser(k));
}
function seriesBaseSeleccionadas(){return clavesBaseSeleccionadas().map(ser).filter(Boolean);}
function aplicarPeriodo(periodo,redraw=true){
  if(!cmpOK||!PX||!PX.f||!N)return;
  cb=N-1;
  // Solo limitan el rango los activos elegidos y los componentes necesarios de Cartera.
  const inicios=seriesBaseSeleccionadas().filter(o=>o.s<cb).map(o=>o.s);
  if(periodo==='all')ca=0;
  else if(periodo==='1d')ca=Math.max(0,N-2);
  else{
    const fin=new Date(PX.f[N-1]+'T00:00:00Z'),inicio=new Date(fin);
    if(periodo==='1w')inicio.setUTCDate(inicio.getUTCDate()-7);
    else if(periodo==='ytd')inicio.setUTCMonth(0,1);
    else{
      const meses={'1m':1,'3m':3,'6m':6,'1y':12,'3y':36,'5y':60,'10y':120}[periodo];if(!meses)return;
      const dia=inicio.getUTCDate();inicio.setUTCDate(1);inicio.setUTCMonth(inicio.getUTCMonth()-meses);
      const ultimo=new Date(Date.UTC(inicio.getUTCFullYear(),inicio.getUTCMonth()+1,0)).getUTCDate();
      inicio.setUTCDate(Math.min(dia,ultimo));
    }
    ca=idx(inicio.toISOString().slice(0,10),PX.f[N-1])[0];
  }
  if(inicios.length)ca=Math.max(ca,...inicios);
  ca=Math.max(0,Math.min(N-2,ca));cb=N-1;
  C.period=periodo;C.from=PX.f[ca];C.to=PX.f[cb];
  syncPeriodControls();
  if(redraw)drawC();
}
function aplicarFechas(){
  const desde=$('dateFrom').value,hasta=$('dateTo').value;
  if(!desde||!hasta)return;
  let activos=seriesBaseSeleccionadas();
  if(!activos.length)activos=[ser('SPY')].filter(Boolean);
  if(!activos.length){syncPeriodControls();return;}
  const r=idx(desde,hasta),a=Math.max(r[0],...activos.map(o=>o.s)),b=Math.min(r[1],N-1);
  if(b-a<1){syncPeriodControls();return;}
  ca=a;cb=b;C.period='custom';C.from=PX.f[ca];C.to=PX.f[cb];syncPeriodControls();drawC();
}
function idx(x0,x1){const t0=Date.parse(String(x0).slice(0,19).replace(' ','T')+'Z'),t1=Date.parse(String(x1).slice(0,19).replace(' ','T')+'Z');let a=0,b=N-1;while(a<N-1&&TS[a]<t0)a++;while(b>0&&TS[b]>t1)b--;return [a,b];}
function limpiarGraficoComparativa(){
  const version=++chartRenderVersion;busy=true;
  chartRenderQueue=chartRenderQueue.catch(()=>{}).then(()=>{
    if(version!==chartRenderVersion)return;
    return Plotly.react('cch',[],{...L0,height:$('cch').clientHeight||320,margin:{l:62,r:18,t:12,b:44},
      xaxis:{gridcolor:'#E5E5E5'},yaxis:{gridcolor:'#E5E5E5'}},cfg);
  }).then(()=>{if(version===chartRenderVersion)busy=false;}).catch(()=>{
    if(version===chartRenderVersion)busy=false;
  });
}
function sincronizarSelectoresDiferencial(){
  if(C.dA&&C.dA===C.dB)C.dB='';
  const a=$('da'),b=$('db');
  if(a)Array.from(a.options).forEach(op=>{op.disabled=!!(C.dB&&op.value===C.dB);});
  if(b)Array.from(b.options).forEach(op=>{op.disabled=!!(C.dA&&op.value===C.dA);});
  if(a)a.value=C.dA||'';if(b)b.value=C.dB||'';
}
function sincronizarOptimo(){
  const bloqueado=Number(C.trainPct)===0;
  const check=document.querySelector('#chips input[data-k="OPT"]');
  if(check)check.disabled=bloqueado;
  for(const id of ['da','db']){const select=$(id),option=select&&select.querySelector('option[value="OPT"]');if(option)option.disabled=bloqueado;}
  sincronizarSelectoresDiferencial();
}
function renderizarGraficoComparativa(trazas,layout,version){
  const id='cch',opciones={displayModeBar:false,responsive:true,scrollZoom:true,doubleClick:false,editable:true,edits:{shapePosition:true,axisTitleText:false}};
  return Promise.resolve().then(()=>Plotly.react(id,trazas,layout,opciones)).then(()=>({recuperado:false})).catch(error=>{
    if(version!==chartRenderVersion)return;
    console.warn('Falló Plotly.react en Comparativa; se reconstruye el gráfico completo.',error);
    try{Plotly.purge(id)}catch(_){}
    return Promise.resolve().then(()=>Plotly.newPlot(id,trazas,layout,opciones)).then(()=>({recuperado:true,modo:'completo'})).catch(errorCompleto=>{
      if(version!==chartRenderVersion)return;
      console.warn('Falló la reconstrucción completa; se aplica el modo básico.',errorCompleto);
      try{Plotly.purge(id)}catch(_){}
      const simples=trazas.filter(t=>t.yaxis!=='y2').map(t=>({
        x:t.x,y:t.y,name:t.name,type:'scatter',mode:t.mode||'lines',
        connectgaps:false,showlegend:false,line:t.line||{}
      }));
      const grafico=$(id),alto=Math.max(260,grafico&&grafico.clientHeight||420);
      const rangoX=layout&&layout.xaxis&&Array.isArray(layout.xaxis.range)?layout.xaxis.range:undefined;
      const rangoY=layout&&layout.yaxis&&Array.isArray(layout.yaxis.range)?layout.yaxis.range:undefined;
      const basico={
        autosize:true,height:alto,margin:{l:62,r:14,t:10,b:38},
        paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',
        showlegend:false,hovermode:'x',
        xaxis:{type:'date',gridcolor:'#30283E',...(rangoX?{range:rangoX}:{})},
        yaxis:{type:layout&&layout.yaxis&&layout.yaxis.type==='log'?'log':'linear',
          gridcolor:'#30283E',...(rangoY?{range:rangoY}:{})}
      };
      return Promise.resolve().then(()=>Plotly.newPlot(id,simples,basico,{
        displayModeBar:false,responsive:true,scrollZoom:true,doubleClick:false
      })).then(()=>({recuperado:true,modo:'basico'}));
    });
  });
}
function mostrarReintentoComparativa(mensaje){
  const estado=$('cs'),boton=$('cmpRetry');
  if(estado)estado.textContent=mensaje;
  if(boton){boton.hidden=false;boton.disabled=false;boton.textContent='Reintentar gráfico';}
}
function ocultarReintentoComparativa(){
  const boton=$('cmpRetry');
  if(boton){boton.hidden=true;boton.disabled=false;boton.textContent='Reintentar gráfico';}
}
function drawC(){
  if(!cmpOK||!PX||!PX.f)return;
  ocultarReintentoComparativa();
  $('cs').textContent='';
  $('cf').innerHTML='<div class="rebalance-note" id="optNote"></div>';
  sincronizarOptimo();
  sincronizarAplicarOptimo();
  const solicitado=C.from&&C.to?idx(C.from,C.to):[ca,cb];
  const inicioSolicitado=C.period==='all'?0:Math.max(0,Math.min(N-1,solicitado[0]));
  cb=Math.max(inicioSolicitado,Math.min(N-1,solicitado[1]));
  const seriesBase=seriesBaseSeleccionadas();
  const seriesConCierre=seriesBase.filter(x=>x.s<cb&&Number.isFinite(x.p[cb]));
  ca=Math.max(inicioSolicitado,...seriesConCierre.map(x=>x.s));
  if(ca>cb){
    actualizarPanelOptimo(null);
    $('cs').innerHTML='<span class="w">No hay dos cierres comunes para el período seleccionado. Revisar fechas y cobertura de los activos.</span>';
    renderEstadisticos(null,null);drawMarkowitz(ca,cb);
    limpiarGraficoComparativa();
    return;
  }
  if(typeof omitirOptimizacion!=='undefined'&&omitirOptimizacion){
    const clave=[ca,cb,C.x,C.fee,C.trainPct].join('|');
    omitirOptimizacion=!(cache.claveOpt===clave&&Object.prototype.hasOwnProperty.call(cache,'markowitz'));
    if(!omitirOptimizacion){
      const seriesConOptimo=seriesBaseSeleccionadas().filter(x=>x.s<cb&&Number.isFinite(x.p[cb]));
      ca=Math.max(inicioSolicitado,...seriesConOptimo.map(x=>x.s));
    }
  }
  // Los campos de fecha reflejan el primer y último cierre realmente graficados.
  C.from=PX.f[ca];C.to=PX.f[cb];syncPeriodControls();
  get('CG');
  const resultado=(typeof omitirOptimizacion!=='undefined'&&omitirOptimizacion)?null:resultadoOptimizacion(),keys=selK(),ref=C.dB||C.dA||'SPY';
  actualizarPanelOptimo(resultado);
  const seriesCorte=clavesOptimizacion(ca,cb).map(ser);
  const ventanaCorte=ventanaOptimizacion(ca,cb,seriesCorte),splitIdx=ventanaCorte?ventanaCorte.trainLast:null,trainPct=ventanaCorte?ventanaCorte.trainPct:C.trainPct;
  const mostrarCorte=!!(ventanaCorte&&!ventanaCorte.inSample&&Number.isInteger(splitIdx)&&(TS[cb]-TS[ca])/864e5>=365.25);
  $('da').value=C.dA;$('db').value=C.dB;$('cx').value=C.x;$('cmpMetric').value=C.metric;$('trainPct').value=String(C.trainPct);$('trainPctValue').textContent=C.trainPct+'%';
  document.querySelectorAll('#chips input').forEach(e=>e.checked=!!C.chk[e.dataset.k]);
  if(!keys.length){
    $('cs').innerHTML='<span class="w">No hay series disponibles para la selección actual.</span>';
    renderEstadisticos(resultado,null);drawMarkowitz(ca,cb);limpiarGraficoComparativa();return;
  }
  const usarPeriodoPrueba=!!(mostrarCorte&&resultado&&!resultado.short&&!resultado.inSample&&!omitirOptimizacion);
  const inicioMetricas=usarPeriodoPrueba?splitIdx:ca;
  const columnasStats=['OPT','CG','EQ','SPY','QQQ','BRK-A'];
  const extras=[C.x].filter(k=>k&&k!=='__TODOS__'&&!columnasStats.includes(k));
  const statsKeys=columnasStats.concat(extras).filter(k=>!(typeof omitirOptimizacion!=='undefined'&&omitirOptimizacion)||k!=='OPT'),st=stats(statsKeys,inicioMetricas,cb,ref,clavesBaseSeleccionadas());
  if(!st){
    $('cs').innerHTML='<span class="w">No hay series con datos para el período seleccionado.</span>';
    renderEstadisticos(resultado,null);drawMarkowitz(ca,cb);limpiarGraficoComparativa();return;
  }
  const a2=st.a2;
  const esPrueba=usarPeriodoPrueba;
  $('cs').textContent=st.n<1?'Un cierre seleccionado':formatoTramoComparativa(a2,cb);
  renderEstadisticos(resultado,st);
    const notaPrueba=usarPeriodoPrueba
    ?'<div class="w">Evaluación fuera de muestra</div>'
    :Number(C.trainPct)>0
      ?'<div class="w">Prueba fuera de muestra: no disponible para el rango actual</div>'
      :'<div class="w">Entrenamiento 0%: resultado de punta a punta</div>';
  $('cf').innerHTML='<div class="rebalance-note" id="optNote"></div>'+notaPrueba+
    keys.filter(k=>(PX.m[k]||{}).w&&!['CG','OPT'].includes(k)).map(k=>'<div class="w">Aviso: '+nmK(k)+' es un '+PX.m[k].w+'</div>').join('')
  drawMarkowitz(ca,cb);
  const ys=[];let lo=Infinity,hi=-Infinity;
  keys.forEach(k=>{
    const o=get(k),y=new Array(N).fill(null);
    if(!o){ys.push(y);return;}
    const inicioSerie=Math.max(ca,o.s),baseIdx=mostrarCorte?Math.max(splitIdx,o.s):inicioSerie,b0=o.p[baseIdx];
    if(inicioSerie>cb||baseIdx>cb||!(Number.isFinite(b0)&&b0>0)){ys.push(y);return;}
    for(let i=inicioSerie;i<=cb;i++){
      const actual=o.p[i];if(!(Number.isFinite(actual)&&actual>0)){y[i]=null;continue;}
      const valor=100*actual/b0;y[i]=valor;
      if(i>=ca&&i<=cb){if(valor<lo)lo=valor;if(valor>hi)hi=valor;}
    }
    ys.push(y);
  });
  indiceShapeBase100=mostrarCorte?2:0;
  const baseNivel=nivelBaseComparativa;
  if(!Number.isFinite(lo)||!Number.isFinite(hi)){lo=baseNivel*.96;hi=baseNivel*1.04;}
  lo=Math.min(lo,baseNivel);hi=Math.max(hi,baseNivel);
  const pad=(hi-lo)*.06||1,rg=lgx?[Math.log10(Math.max(Number.MIN_VALUE,lo/1.04)),Math.log10(hi*1.04)]:[lo-pad,hi+pad];
  const serieReferencia=C.dB?get(C.dB):null;
  const baseReferenciaIdx=serieReferencia?Math.max(mostrarCorte?splitIdx:ca,serieReferencia.s):N;
  const baseReferencia=serieReferencia&&baseReferenciaIdx<=cb?serieReferencia.p[baseReferenciaIdx]:NaN,referenciaSeleccionada=new Array(N).fill(null);
  if(Number.isFinite(baseReferencia)&&baseReferencia>0)for(let i=Math.max(ca,serieReferencia.s);i<=cb;i++){
    const valor=serieReferencia.p[i];if(Number.isFinite(valor)&&valor>0)referenciaSeleccionada[i]=100*valor/baseReferencia;
  }
  const tr=keys.map((k,i)=>({
    x:PX.f,y:ys[i],uid:k,name:nmK(k),type:'scatter',mode:cb-ca<2?'lines+markers':'lines',connectgaps:false,
    showlegend:false,legendgroup:k,
    customdata:ys[i].map((valor,j)=>[Number.isFinite(valor)&&valor>0&&Number.isFinite(referenciaSeleccionada[j])&&referenciaSeleccionada[j]>0?(valor/referenciaSeleccionada[j]-1)*100:null]),
    line:{color:chartColor(k),width:k==='CG'?2.9:k==='OPT'?2.7:1.9,dash:'solid'},
    hovertemplate:'<b>%{fullData.name}</b> %{y:,.0f}'+(C.dB?'<br>'+nmK(k)+' vs '+nmK(C.dB)+' %{customdata[0]:+,.0f}%':'')+'<extra></extra>'
  }));
  const etiquetaMetrica=C.metric==='rr'?'Eficiencia':'Máx. caída';
  let hayMetrica=false,minMetrica=Infinity,maxMetrica=-Infinity;
  if(C.metric==='rr'||C.metric==='mdd'){
    const baseMetrica=mostrarCorte?splitIdx:ca;
    keys.forEach(k=>{
      const serie=get(k),valores=serieMetricaExpansiva(serie,baseMetrica,cb,C.metric);
      const visibles=valores.slice(ca,cb+1).filter(Number.isFinite);
      if(!visibles.length)return;
      hayMetrica=true;minMetrica=Math.min(minMetrica,...visibles);maxMetrica=Math.max(maxMetrica,...visibles);
      tr.push({
        x:PX.f,y:valores,uid:'metric-'+k,name:nmK(k)+' · '+etiquetaMetrica,
        type:'scatter',mode:'lines',yaxis:'y2',connectgaps:false,showlegend:false,legendgroup:k,
        line:{color:chartColor(k),width:1.45,dash:'dot'},
        hovertemplate:'<b>'+nmK(k)+' · '+etiquetaMetrica+'</b> %{y:+,.0f}%<extra></extra>'
      });
    });
  }
  const margenMetrica=Math.max(.5,(maxMetrica-minMetrica)*.08,Math.max(Math.abs(minMetrica),Math.abs(maxMetrica))*.05);
  const rangoMetrica=hayMetrica?[minMetrica-margenMetrica,maxMetrica+margenMetrica]:null;
  const anchoGrafico=$('cch').clientWidth||800,altoGrafico=$('cch').clientHeight||420;
  const fuenteGrafico=13;
  const annotations=mostrarCorte?[{x:PX.f[splitIdx],y:.96,xref:'x',yref:'paper',text:'Base 100 · arrastrar',showarrow:false,xanchor:'center',yanchor:'top',yshift:0,bgcolor:'rgba(16,13,23,.88)',bordercolor:'#BE82FF',borderwidth:1,borderpad:3,font:{color:'#D9B8F5',size:fuenteGrafico}}]:[];
  const ax={gridcolor:'#342B40',linecolor:'#5A4B67',zeroline:false,showspikes:true,spikemode:'across',
    spikethickness:1,spikecolor:'#666666',spikedash:'dot',hoverformat:'%d/%m/%Y',type:'date',
    minallowed:PX.f[0],maxallowed:PX.f[N-1]};
  const margenIzquierdo=Math.max(52,Math.min(68,fuenteGrafico*5.2));
  const lay=Object.assign({},L0,{
    title:{text:'',subtitle:{text:''}},dragmode:'pan',
    margin:{l:margenIzquierdo,r:hayMetrica?62:12,t:10,b:Math.max(30,fuenteGrafico*2.5)},hovermode:'x unified',showlegend:false,
    uirevision:'comparativa-base100-v7-metrica-'+C.metric+'-rango-'+PX.f[ca]+'-'+PX.f[cb],
    xaxis:Object.assign({},ax,{range:[PX.f[ca],PX.f[cb]],automargin:true,nticks:Math.max(3,Math.min(12,Math.floor(anchoGrafico/90))),tickfont:{color:'#C9C1D2',size:fuenteGrafico},title:{text:''}}),
    yaxis:{
      domain:[0,1],type:lgx?'log':'linear',range:rg,ticksuffix:'',nticks:Math.max(4,Math.min(6,Math.floor(altoGrafico/70))),
      tickformat:',.0f',title:{text:'Índice base 100',font:{size:fuenteGrafico,color:'#C9C1D2'}},
      tickfont:{color:'#C9C1D2',size:fuenteGrafico},gridcolor:'#30283E',zeroline:!lgx,zerolinecolor:'#78658A',fixedrange:true,automargin:true
    },
    yaxis2:hayMetrica?{
      overlaying:'y',side:'right',type:'linear',range:rangoMetrica,nticks:Math.max(4,Math.min(6,Math.floor(altoGrafico/70))),
      tickformat:'+,.0f',title:{text:etiquetaMetrica+' (%)',font:{size:fuenteGrafico,color:'#D8CEE1'}},
      tickfont:{color:'#D8CEE1',size:fuenteGrafico},ticksuffix:'%',showgrid:false,zeroline:true,zerolinecolor:'#78658A',
      linecolor:'#9A8EA4',fixedrange:true,automargin:true
    }:undefined,
    shapes:[
      ...(mostrarCorte?[{type:'line',editable:true,xref:'x',yref:'paper',x0:PX.f[splitIdx],x1:PX.f[splitIdx],y0:0,y1:1,line:{color:'#BE82FF',width:1.7,dash:'dot'}},
        {type:'rect',editable:false,xref:'x',yref:'paper',x0:PX.f[ca],x1:PX.f[splitIdx],y0:0,y1:1,fillcolor:'rgba(161,0,255,.09)',line:{width:0},layer:'below'}]:[]),
      {type:'line',editable:true,xref:'paper',yref:'y',x0:0,x1:1,y0:baseNivel,y1:baseNivel,line:{color:'#D7B8FF',width:1.6,dash:'dot'}},
      ...(hayMetrica?[{type:'line',xref:'paper',yref:'y2',x0:0,x1:1,y0:0,y1:0,line:{color:'#8E8799',width:1,dash:'dot'}}]:[])
    ],
    annotations:annotations
  });
  const version=++chartRenderVersion;busy=true;
  chartRenderQueue=chartRenderQueue.catch(()=>{}).then(()=>{
    if(version!==chartRenderVersion)return;
    return renderizarGraficoComparativa(tr,lay,version);
  }).then(estado=>{
    if(version!==chartRenderVersion)return;
    // La recuperación del gráfico es un detalle interno; no se agrega texto al panel.
    try{Plotly.Plots.resize('cch');if(Array.isArray(lay.shapes))Plotly.relayout('cch',{shapes:lay.shapes})}catch(e){}
    busy=false;
    if(!bound){bound=true;$('cch').on('plotly_relayout',e=>{
      if(busy)return;
      const fechaCorte=e['shapes[0].x0']!==undefined?e['shapes[0].x0']:e['shapes[0].x1'];
      if(fechaCorte!==undefined&&Number(C.trainPct)>0){
        const seriesCorte=clavesOptimizacion(ca,cb).map(ser).filter(Boolean);
        if(seriesCorte.length){
          const primero=Math.max(ca,...seriesCorte.map(x=>x.s));
          if(cb>primero){
            const nuevo=porcentajeEntrenamientoDesdeCorte(fechaCorte,primero,cb);
            if(nuevo!==Number(C.trainPct)){
              C.trainPct=nuevo;$('trainPct').value=String(nuevo);$('trainPctValue').textContent=nuevo+'%';
              delete cache.CG;delete cache.OPT;delete cache.markowitz;
              drawC();
            }
          }
        }
        return;
      }
      const claveBaseY0='shapes['+indiceShapeBase100+'].y0';
      const claveBaseY1='shapes['+indiceShapeBase100+'].y1';
      const baseMovida=e[claveBaseY0]!==undefined?e[claveBaseY0]:e[claveBaseY1];
      if(baseMovida!==undefined){
        const nuevoBase=Number(baseMovida);
        if(Number.isFinite(nuevoBase)&&nuevoBase>0&&Math.abs(nuevoBase-nivelBaseComparativa)>1e-8){
          nivelBaseComparativa=nuevoBase;
          drawC();
        }
        return;
      }
      let x0,x1,full=false;
      if(e['xaxis.range[0]']!==undefined){x0=e['xaxis.range[0]'];x1=e['xaxis.range[1]'];}
      else if(e['xaxis.range']){x0=e['xaxis.range'][0];x1=e['xaxis.range'][1];}
      else if(e['xaxis.autorange'])full=true;
      if(x0===undefined&&!full)return;
      const activos=seriesBaseSeleccionadas(),inicio=full?Math.max(0,...activos.map(o=>o.s)):0,r=full?[inicio,N-1]:idx(x0,x1);
      if(r[1]-r[0]<1)return;
      ca=r[0];cb=r[1];C.period=full?'all':'custom';C.from=PX.f[ca];C.to=PX.f[cb];syncPeriodControls();drawC();
    });}
  }).catch(error=>{
    if(version!==chartRenderVersion)return;
    console.error('No se pudo recuperar el gráfico de Comparativa:',error);
    busy=false;
    mostrarReintentoComparativa('Falló el render del gráfico. Las métricas se conservaron; podés reintentarlo.');
  });
}
function animarCartera(){/* Sin animación global: los gráficos conservan su geometría al cambiar pesos. */}
const RUTA_BASE='/InversionRacional/',RUTAS={1:'cartera',2:'comparativa',4:'privados',5:'resultados',6:'ganancias',8:'volatilidad'};
const rutaPendiente=new URLSearchParams(location.search).get('__ruta');
if(rutaPendiente){const destino=new URL(rutaPendiente,location.origin);history.replaceState(null,'',destino.pathname.startsWith(RUTA_BASE)?destino.pathname+destino.search+destino.hash:RUTA_BASE);}
function rutaNumero(){const p=location.pathname.replace(/\/+$/,'');if(p==='/InversionRacional')return 1;for(const [n,slug] of Object.entries(RUTAS))if(p===RUTA_BASE+slug)return Number(n);history.replaceState(null,'',RUTA_BASE);return 1;}
const entradaDirectaPrivados=rutaNumero()===4;
function actualizarRuta(n,reemplazar=false){const destino=n===1?RUTA_BASE:RUTA_BASE+RUTAS[n];if(location.pathname!==destino)history[reemplazar?'replaceState':'pushState']({seccion:n},'',destino);}
const botonReintentoComparativa=$('cmpRetry');
if(botonReintentoComparativa)botonReintentoComparativa.addEventListener('click',()=>{
  botonReintentoComparativa.disabled=true;
  botonReintentoComparativa.textContent='Reintentando…';
  const estado=$('cs');
  if(estado)estado.textContent='Reintentando gráfico…';
  programarComparativaVisible(true);
});
let vistaInicializada=false;
function programarComparativaVisible(redibujar=true){
  const token=++cmpActivationId;
  let intentos=0;
  const intentar=()=>{
    if(token!==cmpActivationId||tab!==2)return;
    const grafico=$('cch'),panel=$('p2').querySelector('.chart-panel');
    if(!grafico||!panel)return;
    const caja=panel.getBoundingClientRect();
    if((caja.width<120||caja.height<160)&&intentos<12){
      intentos++;
      requestAnimationFrame(intentar);
      return;
    }
    if(caja.width<120||caja.height<160){
      mostrarReintentoComparativa('El panel del gráfico no obtuvo dimensiones suficientes. Ajustá la vista o reintentá.');
      return;
    }
    if(!cmpOK)initC();
    else if(redibujar||!grafico._fullLayout)drawC();
    Promise.resolve(chartRenderQueue).then(()=>requestAnimationFrame(()=>{
      if(token!==cmpActivationId||tab!==2)return;
      const visible=grafico.getBoundingClientRect();
      if(visible.width>0&&visible.height>0){
        try{Plotly.Plots.resize(grafico)}catch(error){console.warn('No se pudo redimensionar el gráfico de Comparativa.',error);}
      }
    }));
  };
  requestAnimationFrame(()=>requestAnimationFrame(intentar));
}
function show(n,actualizarUrl=true){
  if(actualizarUrl)actualizarRuta(n);
  tab=n;
  for(const i of [1,2,4,5,6,8]){
    const activo=i===n,boton=$('nav'+i),panel=$('p'+i);
    panel.hidden=!activo;
    panel.style.removeProperty('display');
    boton.className=activo?'on':'';
    boton.setAttribute('aria-selected',activo?'true':'false');
    boton.tabIndex=activo?0:-1;
  }
  // Transición breve solo al cambiar de vista mediante navegación explícita.
  const vistaActiva=$('p'+n);
  if(vistaInicializada&&vistaActiva){
    vistaActiva.classList.remove('view-enter');
    void vistaActiva.offsetWidth;
    vistaActiva.classList.add('view-enter');
  }
  vistaInicializada=true;
  if(n!==2)cmpActivationId++;
  if(n===2)programarComparativaVisible(true);
  else if(n===1){render();animarCartera();setTimeout(()=>['g2','g3'].forEach(i=>{try{Plotly.Plots.resize(i)}catch(e){}}),30);}
  else if(n===5)requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(tab!==5)return;
    const flow=$('brkFlow');
    try{
      renderBrkFinanzas();
      requestAnimationFrame(()=>{if(tab===5&&typeof Plotly!=='undefined'&&Plotly.Plots){try{Plotly.Plots.resize(flow)}catch(e){}}});
    }catch(error){
      console.error('No se pudo inicializar Resultados de Berkshire:',error);
      const nota=$('brkFinNote');
      if(nota)nota.textContent='No se pudo renderizar el gráfico. Se conserva el detalle trimestral validado.';
      if(flow)flow.innerHTML='<div class="brk-fallback"><p>No se pudo dibujar el Sankey. Volvé a seleccionar Resultados para reintentar.</p></div>';
    }
  }));
  else if(n===6)requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(tab!==6)return;
    renderSPX();
    requestAnimationFrame(resizeSPX);
  }));
  else if(n===8)requestAnimationFrame(()=>requestAnimationFrame(()=>{if(tab===8)renderVolatilidad();}));
}
window.addEventListener('popstate',()=>show(rutaNumero(),false));
// Un solo manejador mantiene activas las pantallas disponibles.
const botonesPestana=Array.from(document.querySelectorAll('.nav [role="tab"]'));
botonesPestana.forEach(boton=>{
  boton.addEventListener('click',()=>{
    const numero=Number(boton.id.slice(3));
    if(RUTAS[numero])show(numero);
  });
  boton.addEventListener('keydown',e=>{
    if(!['ArrowRight','ArrowLeft','Home','End'].includes(e.key))return;
    e.preventDefault();
    const indice=botonesPestana.indexOf(boton);
    const destino=e.key==='Home'?0:e.key==='End'?botonesPestana.length-1:(indice+(e.key==='ArrowRight'?1:botonesPestana.length-1))%botonesPestana.length;
    botonesPestana[destino].focus();botonesPestana[destino].click();
  });
});
function renderBrkFinanzas(){
  const box=$('brkFinNote');
  box.classList.remove('brk-stale');
  if(!BF||BF.err){
    $('brkFinSub').textContent='Datos trimestrales no disponibles.';
    box.textContent='No se pudo validar el informe oficial: '+((BF&&BF.err)||'respuesta vacía');
    const contenedor=$('brkFlow');
    if(typeof Plotly!=='undefined'&&typeof Plotly.purge==='function')Plotly.purge(contenedor);
    contenedor.innerHTML='<div class="brk-fallback"><p>No hay datos trimestrales validados para representar en este momento.</p></div>';return;
  }
  const resultadoOperativoActual=BF.actual.ingresos-BF.actual.gastos;
  const resultadoOperativoAnterior=BF.anterior.ingresos-BF.anterior.gastos;
  const margenActual=BF.actual.ingresos>0?resultadoOperativoActual/BF.actual.ingresos*100:null;
  const margenAnterior=BF.anterior.ingresos>0?resultadoOperativoAnterior/BF.anterior.ingresos*100:null;
  const brkSub=$('brkFinSub');
  brkSub.textContent=BF.periodo+' vs. '+BF.comparacion+' · Margen operativo: '+(margenActual===null?'s/d':fmtN(margenActual,0)+'%')+' vs. '+(margenAnterior===null?'s/d':fmtN(margenAnterior,0)+'%');
  const deltaMargen=margenActual===null||margenAnterior===null?null:margenActual-margenAnterior;
  if(deltaMargen===null){
    brkSub.appendChild(document.createTextNode(' (Δ s/d)'));
  }else{
    const delta=document.createElement('span');
    delta.className=deltaMargen<0?'brk-delta-neg':deltaMargen>0?'brk-delta-pos':'brk-delta-neutral';
    const signo=deltaMargen<0?'-':deltaMargen>0?'+':'';
    delta.textContent=' (Δ '+signo+fmtN(Math.abs(deltaMargen),0)+'%)';
    brkSub.appendChild(delta);
  }
  brkSub.appendChild(document.createTextNode(' · importes en miles de millones de USD · '));
  const puedeMostrarOperacion=BF.actual.ingresos>=0&&BF.actual.gastos>=0&&BF.operativo>=0;
  let nota=BF.puente_completo
    ?''
    :!BF.segmentos_no_negativos
      ?'Hay ingresos segmentados negativos; se conserva el detalle en una tabla sin representarlos como flujos positivos. '
      :!puedeMostrarOperacion
        ?'El resultado operativo no admite un puente positivo completo; se muestran solo los flujos conciliables. '
        :'Hay partidas negativas fuera del tramo operativo; el Sankey se limita a ingresos y resultado operativo, sin flujos inventados. ';
  if(BF.actualizacion_error){
    nota='No se pudo actualizar el informe: '+BF.actualizacion_error+'. Se conserva el último trimestre validado. '+nota;
    box.classList.add('brk-stale');
  }
  box.textContent='Variación porcentual interanual. '+nota;
  if(/^https:\/\/www\.berkshirehathaway\.com\/[^?#]+\.pdf(?:\?[^#]*)?$/i.test(BF.fuente)){
    const link=document.createElement('a');link.href=BF.fuente;link.target='_blank';link.rel='noopener';link.textContent='Según el informe oficial';
    box.appendChild(link);
    box.appendChild(document.createTextNode('.'));
  }
  const compacto=window.innerWidth<900;
  const flow=$('brkFlow');
  const height=Math.max(360,flow.clientHeight||Math.max(360,window.innerHeight-180));
  const fmtG=v=>(v<0?'−':'')+fmtN(Math.abs(v/1000),0);
  const fmtPctAnterior=(c,p)=>{
    if(p===0)return 'i.a. s/d';
    const cambio=Math.round((c-p)/Math.abs(p)*100);
    return (cambio<0?'−':cambio>0?'+':'')+fmtN(Math.abs(cambio),0)+'% i.a.';
  };
  const variacionPorcentualBrk=(actual,anterior)=>{
    const a=Number(actual),p=Number(anterior);
    if(!Number.isFinite(a)||!Number.isFinite(p)||p===0)return 's/d';
    const cambio=(a-p)/Math.abs(p)*100;
    return (cambio<0?'−':cambio>0?'+':'')+fmtN(Math.abs(cambio),0)+'%';
  };

  const escaparHTML=valor=>String(valor??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const tablaRespaldo=mensaje=>{
    const filas=(BF.segmentos||[]).map(x=>[x.nombre,x.actual,x.anterior]);
    [['Ingresos totales','ingresos'],['Costos y gastos','gastos'],['Ganancias de inversión','ganancias_inversion'],
      ['Resultado antes de impuestos','antes_impuestos'],['Impuestos','impuestos'],['Ganancia neta atribuible a BRK','atribuible']]
      .forEach(([nombre,k])=>filas.push([nombre,BF.actual[k],BF.anterior[k]]));
    flow.innerHTML='<div class="brk-fallback">'+(mensaje?'<p>'+escaparHTML(mensaje)+'</p>':'')+
      '<table><thead><tr><th>Concepto</th><th>Variación interanual</th></tr></thead><tbody>'+
      filas.map(x=>'<tr><td><strong>'+escaparHTML(x[0])+'</strong></td><td>'+fmtPctAnterior(x[1],x[2])+'</td></tr>').join('')+'</tbody></table></div>';
  };
  if(compacto){
    tablaRespaldo('Vista tabular para pantallas pequeñas. Importes en miles de millones de USD.');
    return;
  }
  if(!BF.segmentos_no_negativos){
    tablaRespaldo('Hay ingresos segmentados negativos; se conserva el detalle sin representar flujos positivos.');
    return;
  }
  if(typeof Plotly==='undefined'||typeof Plotly.react!=='function'){
    tablaRespaldo('No se pudo cargar el motor de gráficos. Se muestran los importes validados.');
    return;
  }
  const nombresGrafico={
    'BNSF':'BNSF','Energía (BHE)':'Energía (BHE)','Manufactura':'Manufactura',
    'Servicios y comercio minorista':'Servicios y comercio minorista','Pilot':'Pilot','McLane':'McLane',
    'Seguros, corporativo y otros':'Seguros corporativos y otros','Ingresos totales':'Ingresos totales',
    'Costos y gastos':'Costos y gastos','Resultado operativo':'Resultado operativo',
    'Ganancias de inversión':'Ganancias de inversión','Resultado antes de participadas':'Resultado antes de participadas',
    'Método de participación':'Método de participación','Resultado antes de impuestos':'Resultado antes de impuestos',
    'Ganancia neta':'Ganancia neta','No controlantes':'No controlantes',
    'Atribuible a accionistas BRK':'Atribuible a accionistas BRK'
  };
  const labels=[],fullLabels=[],values=[],previous=[],colors=[],nodeX=[],nodeY=[],sources=[],targets=[],flows=[],flowColors=[],flowComparisons=[];
  const addNode=(label,current,prior,color,x,y)=>{
    const i=labels.length;
    const variacion=variacionPorcentualBrk(current,prior);
    labels.push((nombresGrafico[label]||label)+' · '+variacion+' i.a.');
    fullLabels.push(label);values.push(current);previous.push(prior);colors.push(color);nodeX.push(x);nodeY.push(y);
    return i;
  };
  const addFlow=(from,to,value,prior,color='rgba(164,124,191,.30)')=>{
    if(value>0){
      sources.push(from);targets.push(to);flows.push(value);
      flowColors.push(color);
      flowComparisons.push([variacionPorcentualBrk(value,prior)]);
    }
  };
  const coloresSegmentos=['#806394','#8E6AA5','#9A74AF','#A680BA','#B28AC4','#8A6C9D','#9C79AF'];
  // Ordenar por el importe actual: el segmento de mayor peso queda siempre arriba.
  const segmentosOrdenados=[...BF.segmentos].sort((a,b)=>Math.abs(Number(b.actual)||0)-Math.abs(Number(a.actual)||0));
  const pasoSegmentos=.84/Math.max(segmentosOrdenados.length,1);
  const seg=segmentosOrdenados.map((x,i)=>addNode(x.nombre,x.actual,x.anterior,coloresSegmentos[i]||'#527d99',.045,.08+i*pasoSegmentos));
  const revenue=addNode('Ingresos totales',BF.actual.ingresos,BF.anterior.ingresos,'#A100FF',.24,.40);
  segmentosOrdenados.forEach((x,i)=>addFlow(seg[i],revenue,x.actual,x.anterior));
  if(puedeMostrarOperacion){
    const cost=addNode('Costos y gastos',BF.actual.gastos,BF.anterior.gastos,'#D36D85',.38,.28);
    addFlow(revenue,cost,BF.actual.gastos,BF.anterior.gastos,'rgba(211,109,133,.43)');
    const operating=addNode('Resultado operativo',BF.operativo,resultadoOperativoAnterior,'#27966d',.38,.74);
    addFlow(revenue,operating,BF.operativo,resultadoOperativoAnterior,'rgba(92,186,140,.46)');
    if(BF.puente_completo){
      const gains=addNode('Ganancias de inversión',BF.actual.ganancias_inversion,BF.anterior.ganancias_inversion,'#59B58A',.55,.16);
      const beforeEquity=addNode('Resultado antes de participadas',BF.actual.antes_equity,BF.anterior.antes_equity,'#A100FF',.55,.42);
      const equity=addNode('Método de participación',BF.actual.equity,BF.anterior.equity,'#75C49A',.55,.70);
      const pretax=addNode('Resultado antes de impuestos',BF.actual.antes_impuestos,BF.anterior.antes_impuestos,'#9863C6',.76,.50);
      const tax=addNode('Impuestos',BF.actual.impuestos,BF.anterior.impuestos,'#D36D85',.87,.16);
      const net=addNode('Ganancia neta',BF.actual.neto,BF.anterior.neto,'#47B985',.87,.67);
      const noncontrolling=addNode('No controlantes',BF.actual.no_controlantes,BF.anterior.no_controlantes,'#81798B',.945,.36);
      const attributable=addNode('Atribuible a accionistas BRK',BF.actual.atribuible,BF.anterior.atribuible,'#59C493',.945,.90);
      addFlow(operating,beforeEquity,BF.operativo,BF.anterior.ingresos-BF.anterior.gastos,'rgba(92,186,140,.42)');
      addFlow(gains,beforeEquity,BF.actual.ganancias_inversion,BF.anterior.ganancias_inversion,'rgba(92,186,140,.52)');
      addFlow(beforeEquity,pretax,BF.actual.antes_equity,BF.anterior.antes_equity,'rgba(92,186,140,.42)');
      addFlow(equity,pretax,BF.actual.equity,BF.anterior.equity,'rgba(92,186,140,.50)');
      addFlow(pretax,tax,BF.actual.impuestos,BF.anterior.impuestos,'rgba(211,109,133,.43)');
      addFlow(pretax,net,BF.actual.neto,BF.anterior.neto,'rgba(92,186,140,.46)');
      addFlow(net,noncontrolling,BF.actual.no_controlantes,BF.anterior.no_controlantes,'rgba(129,121,139,.35)');
      addFlow(net,attributable,BF.actual.atribuible,BF.anterior.atribuible,'rgba(92,186,140,.52)');
    }
  }
  const cd=values.map((v,i)=>[fullLabels[i],variacionPorcentualBrk(v,previous[i])]);
  let dibujado;
  try{
    dibujado=Plotly.react('brkFlow',[{type:'sankey',arrangement:'fixed',textfont:{family:'Inter, ui-sans-serif, system-ui, sans-serif',size:compacto?10:12,color:'#F4EFF8'},
      node:{label:labels,customdata:cd,x:nodeX,y:nodeY,pad:compacto?10:12,thickness:compacto?9:11,line:{color:'rgba(255,255,255,.10)',width:.65},color:colors,
        hovertemplate:'<b>%{customdata[0]}</b><br>Variación interanual: <b>%{customdata[1]}</b><extra></extra>'},
      link:{source:sources,target:targets,value:flows,customdata:flowComparisons,color:flowColors,
        hovertemplate:'Variación interanual: <b>%{customdata[0]}</b><extra></extra>'}
    }],{...L0,height:height,margin:{l:30,r:30,t:22,b:20},paper_bgcolor:'#0E0B14',plot_bgcolor:'#0E0B14',font:{family:'Inter, ui-sans-serif, system-ui, sans-serif',size:compacto?11:13,color:'#F4EFF8'},hoverlabel:{bgcolor:'#1A1422',bordercolor:'#8D54B3',font:{color:'#F7F1FA',size:12}}},cfg);
  }catch(error){
    console.error('No se pudo dibujar el Sankey de Berkshire:',error);
    tablaRespaldo('No se pudo renderizar el gráfico. Se muestran los importes validados.');
    return;
  }
  if(typeof ResizeObserver!=='undefined'&&!flow.__irResizeObserver){
    flow.__irResizeObserver=new ResizeObserver(()=>{if(flow.data&&flow._fullLayout)Plotly.Plots.resize(flow);});
    flow.__irResizeObserver.observe(flow);
  }
  if(dibujado&&typeof dibujado.then==='function')dibujado.then(()=>requestAnimationFrame(()=>{try{Plotly.Plots.resize(flow)}catch(e){}})).catch(error=>{
    console.error('Falló el renderizado del Sankey de Berkshire:',error);
    tablaRespaldo('No se pudo completar el gráfico. Se muestran los importes validados.');
  });
}
let SPX_RANGE={period:'all',from:null,to:null,initialized:false};
const SPX_PREF_KEY='ir_ganancias_preferencia_v2';
let SPX_PREF_SAVED=null,SPX_PREF_DIRTY=false,SPX_OPTIMO_APLICADO=null;
try{
 SPX_PREF_SAVED=JSON.parse(localStorage.getItem(SPX_PREF_KEY)||'null');
 if(!SPX_PREF_SAVED)SPX_PREF_SAVED=JSON.parse(localStorage.getItem('ir_ganancias_preferencia_v1')||'null');
}catch(e){SPX_PREF_SAVED=null;}
function spxNormalizarUmbrales(compra,venta,modificado='compra'){
 const lim=(v,d,min,max)=>{const n=Number(v);return Math.max(min,Math.min(max,Math.round((Number.isFinite(n)?n:d)*10)/10));};
 let c=lim(compra,0.5,0,5),v=lim(venta,-0.5,-5,0);
 if(v>=c){if(modificado==='venta')c=Math.min(5,Math.round((v+0.1)*10)/10);else v=Math.max(-5,Math.round((c-0.1)*10)/10);}
 return {compra:c,venta:v};
}
let SPX_PRECIO_SEMANAL=null;
function spxSeriePrecioSemanal(){
 if(Array.isArray(SPX_PRECIO_SEMANAL))return SPX_PRECIO_SEMANAL;
 const fuente=SPX?.daily_price_series||[],diarios=fuente.filter(r=>r&&r.date&&Number.isFinite(Number(r.price))&&Number(r.price)>0).slice().sort((a,b)=>a.date.localeCompare(b.date));
 const semanas=new Map();
 for(const r of diarios){
  const fecha=new Date(r.date+'T00:00:00Z');if(!Number.isFinite(fecha.getTime()))continue;
  const desplazamiento=(fecha.getUTCDay()+6)%7;
  const lunes=new Date(Date.UTC(fecha.getUTCFullYear(),fecha.getUTCMonth(),fecha.getUTCDate()-desplazamiento));
  const semana=lunes.toISOString().slice(0,10);
  // Al sobrescribir la semana queda su último cierre bursátil disponible.
  semanas.set(semana,{date:r.date,week:semana,price:Number(r.price)});
 }
 SPX_PRECIO_SEMANAL=Array.from(semanas.values());
 return SPX_PRECIO_SEMANAL;
}
function spxMaxSemanasVariacion(){
 return Math.max(1,spxSeriePrecioSemanal().length-1);
}
function spxNormalizarSemanasVariacion(valor){
 const numero=valor===null||valor===undefined||String(valor).trim()===''?NaN:Number(valor),base=Number.isFinite(numero)?Math.round(numero):52;
 return Math.max(1,Math.min(spxMaxSemanasVariacion(),base));
}
function valoresParametrosSPX(){
 const n=spxNormalizarUmbrales($('spxBuyThreshold').value,$('spxSellThreshold').value);
 return {buyThreshold:n.compra,sellThreshold:n.venta,
  earningsMode:$('spxEarningsMode')?.value==='past'?'past':'forward',
  rollingN:spxNormalizarSemanasVariacion($('spxRollingN')?.value),
  signalTenor:'tbill3m',
  defensiveTenor:'tbill3m',
  statsWindow:'total',
  showStats:true};
}
function actualizarLimitesSPX(){
 $('spxBuyThreshold').min='0';$('spxBuyThreshold').max='5';$('spxSellThreshold').min='-5';$('spxSellThreshold').max='0';
 const semanas=$('spxRollingN'),max=spxMaxSemanasVariacion();
 if(semanas){semanas.min='1';semanas.max=String(max);semanas.value=String(spxNormalizarSemanasVariacion(semanas.value||52));}
}
function aplicarParametrosSPX(p={}){
 const n=spxNormalizarUmbrales(p.buyThreshold,p.sellThreshold);
 $('spxBuyThreshold').value=n.compra.toFixed(1);$('spxSellThreshold').value=n.venta.toFixed(1);
 $('spxSignalTenor').value='tbill3m';
 $('spxEarningsMode').value=p.earningsMode==='past'?'past':'forward';
 $('spxRollingN').value=String(spxNormalizarSemanasVariacion(p.rollingN??52));
 actualizarLimitesSPX();
 $('spxStatsWindow').value='total';
 const show=true;$('spxStatsToggle').classList.add('on');$('spxStatsToggle').setAttribute('aria-pressed','true');
}
function actualizarEstadoPreferenciaSPX(){
 const boton=$('spxEstablecer');if(!boton)return;
 boton.disabled=!SPX_PREF_DIRTY;
 boton.classList.toggle('dirty',SPX_PREF_DIRTY);
 boton.textContent='Establecer';
}
function marcarPreferenciaSPX(){SPX_PREF_DIRTY=true;actualizarEstadoPreferenciaSPX();}
function spxOptimoVigente(){
 const o=SPX_OPTIMO_APLICADO,p=valoresParametrosSPX();
 return !!o&&o.from===SPX_RANGE.from&&o.to===SPX_RANGE.to&&o.compra===p.buyThreshold&&o.venta===p.sellThreshold&&
  o.tenor==='tbill3m'&&o.earningsMode===p.earningsMode&&o.rollingN===p.rollingN&&Number.isFinite(Number(o.variationThreshold));
}
function actualizarEstadoOptimoSPX(){
 const boton=$('spxOptimo');if(!boton)return;
 const activo=spxOptimoVigente();
 boton.classList.toggle('on',activo);boton.setAttribute('aria-pressed',activo?'true':'false');
}
function limpiarOptimoSPX(){SPX_OPTIMO_APLICADO=null;actualizarEstadoOptimoSPX();}
function restaurarOptimoSPX(preferencia){
 const o=preferencia&&preferencia.optimo;
 SPX_OPTIMO_APLICADO=o&&o.from===SPX_RANGE.from&&o.to===SPX_RANGE.to
  ?{...o,variationThreshold:Number(o.variationThreshold)}:null;
 actualizarEstadoOptimoSPX();
}
function guardarPreferenciaSPX(){
 const preferencia={version:10,period:SPX_RANGE.period,from:SPX_RANGE.from,to:SPX_RANGE.to,...valoresParametrosSPX()},boton=$('spxEstablecer');
 try{localStorage.setItem(SPX_PREF_KEY,JSON.stringify(preferencia));SPX_PREF_SAVED=preferencia;SPX_PREF_DIRTY=false;boton.disabled=true;boton.classList.remove('dirty');boton.textContent='Establecido';}
 catch(error){boton.textContent='No guardado';}
 window.setTimeout(()=>{if(boton&&boton.isConnected)actualizarEstadoPreferenciaSPX();},1600);
}
function restaurarPreferenciaSPX(){
 const p=SPX_PREF_SAVED;
 if(p&&(p.version===1||p.version===2||p.version===3||p.version===4||p.version===5||p.version===6||p.version===7||p.version===8||p.version===9||p.version===10)){
  // Las preferencias anteriores guardaban percentiles; no se reinterpretan como niveles absolutos.
  aplicarParametrosSPX(p.version===5||p.version===6||p.version===7||p.version===8||p.version===9||p.version===10?p:{});
  const rango=fechasDisponiblesSPX();if(!rango)return;
  if(p.period==='custom'&&/^\d{4}-\d{2}-\d{2}$/.test(String(p.from||''))&&/^\d{4}-\d{2}-\d{2}$/.test(String(p.to||''))){
   const desde=p.from<rango.min?rango.min:p.from>rango.max?rango.max:p.from,hasta=p.to>rango.max?rango.max:p.to<rango.min?rango.min:p.to;
   SPX_RANGE=desde<=hasta?{period:'custom',from:desde,to:hasta,initialized:true}:{period:'all',from:rango.min,to:rango.max,initialized:true};
   sincronizarFechasSPX();SPX_OPTIMO_APLICADO=null;SPX_PREF_DIRTY=false;actualizarEstadoPreferenciaSPX();return;
  }
  const validos=['1d','1w','1m','3m','6m','ytd','1y','3y','5y','10y','all'];aplicarSPXPeriodo(validos.includes(p.period)?p.period:'all',false);SPX_OPTIMO_APLICADO=null;
 }else{aplicarParametrosSPX();const rango=fechasDisponiblesSPX();if(rango){SPX_RANGE={period:'all',from:rango.min,to:rango.max,initialized:true};sincronizarFechasSPX();}}
 SPX_PREF_DIRTY=false;actualizarEstadoPreferenciaSPX();
}
const spxFmt=(v,d=0)=>v===null||v===undefined||!Number.isFinite(Number(v))?'s/d':Number(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const spxSigned=(v,d=0)=>v===null||v===undefined||!Number.isFinite(Number(v))?'s/d':(Number(v)>0?'+':'')+spxFmt(v,d)+'%';
function dateLabelSPX(value){
 const p=String(value||'').slice(0,10).split('-');
 return p.length===3?p[2]+'/'+p[1]+'/'+p[0]:'s/d';
}
function fechasDisponiblesSPX(){
 const modo=valoresParametrosSPX().earningsMode,serie=modo==='past'?(SPX&&SPX.past_series||[]):(SPX&&SPX.series||[]);
 const minimo=serie[0]?.date||null;
 const fechas=[...serie.map(r=>r.date),...(SPX&&SPX.price_series||[]).filter(r=>!minimo||r.date>=minimo).map(r=>r.date)]
  .filter(f=>/^\d{4}-\d{2}-\d{2}$/.test(String(f||''))).sort();
 return fechas.length?{min:fechas[0],max:fechas[fechas.length-1]}:null;
}
function sincronizarFechasSPX(){
 const rango=fechasDisponiblesSPX();if(!rango)return;
 const desde=$('spxDateFrom'),hasta=$('spxDateTo');
 SPX_RANGE.from=SPX_RANGE.from||rango.min;SPX_RANGE.to=SPX_RANGE.to||rango.max;
 SPX_RANGE.from=SPX_RANGE.from<rango.min?rango.min:SPX_RANGE.from;
 SPX_RANGE.to=SPX_RANGE.to>rango.max?rango.max:SPX_RANGE.to;
 if(SPX_RANGE.from>SPX_RANGE.to){SPX_RANGE.from=rango.min;SPX_RANGE.to=rango.max;SPX_RANGE.period='all';}
 desde.min=hasta.min=rango.min;desde.max=hasta.max=rango.max;
 desde.value=SPX_RANGE.from;hasta.value=SPX_RANGE.to;
 $('spxDateFromText').value=fechaISOtoDMY(desde.value);
 $('spxDateToText').value=fechaISOtoDMY(hasta.value);
 document.querySelectorAll('#spxRangeControls button').forEach(b=>b.classList.toggle('active',b.dataset.spxPeriod===SPX_RANGE.period));
}
function aplicarSPXPeriodo(periodo,redraw=true){
 const rango=fechasDisponiblesSPX();if(!rango)return;
 const fin=new Date(rango.max+'T00:00:00Z'),inicio=new Date(fin);
 if(periodo==='1d')inicio.setUTCDate(inicio.getUTCDate()-1);
 else if(periodo==='1w')inicio.setUTCDate(inicio.getUTCDate()-7);
 else if(periodo==='ytd')inicio.setUTCMonth(0,1);
 else if(periodo!=='all'){
  const meses={'1m':1,'3m':3,'6m':6,'1y':12,'3y':36,'5y':60,'10y':120}[periodo];if(!meses)return;
  const dia=inicio.getUTCDate();inicio.setUTCDate(1);inicio.setUTCMonth(inicio.getUTCMonth()-meses);
  const ultimo=new Date(Date.UTC(inicio.getUTCFullYear(),inicio.getUTCMonth()+1,0)).getUTCDate();
  inicio.setUTCDate(Math.min(dia,ultimo));
 }
 const desde=periodo==='all'?rango.min:inicio.toISOString().slice(0,10);
 SPX_RANGE={period:periodo,from:desde<rango.min?rango.min:desde,to:rango.max,initialized:true};
 sincronizarFechasSPX();
 if(redraw&&tab===6)drawSPX();
}
function aplicarFechasSPX(){
 const rango=fechasDisponiblesSPX();if(!rango)return;
 let desde=$('spxDateFrom').value,hasta=$('spxDateTo').value;
 if(!desde||!hasta||desde>hasta){sincronizarFechasSPX();return;}
 desde=desde<rango.min?rango.min:desde;hasta=hasta>rango.max?rango.max:hasta;
 if(desde>hasta){sincronizarFechasSPX();return;}
 SPX_RANGE={period:'custom',from:desde,to:hasta,initialized:true};
 sincronizarFechasSPX();if(tab===6)drawSPX();
}
function conectarControlesSPX(){
 const desde=$('spxDateFrom'),hasta=$('spxDateTo');
 if(!desde||!hasta)return;
 desde.addEventListener('change',()=>{aplicarFechasSPX();limpiarOptimoSPX();marcarPreferenciaSPX();});hasta.addEventListener('change',()=>{aplicarFechasSPX();limpiarOptimoSPX();marcarPreferenciaSPX();});
 $('spxDateFromText').addEventListener('change',()=>{
  const iso=fechaDMYtoISO($('spxDateFromText').value);if(!iso){sincronizarFechasSPX();return;}
  desde.value=iso;aplicarFechasSPX();limpiarOptimoSPX();marcarPreferenciaSPX();
 });
 $('spxDateToText').addEventListener('change',()=>{
  const iso=fechaDMYtoISO($('spxDateToText').value);if(!iso){sincronizarFechasSPX();return;}
  hasta.value=iso;aplicarFechasSPX();limpiarOptimoSPX();marcarPreferenciaSPX();
 });
 document.querySelectorAll('#p6 .calendar-button').forEach(btn=>btn.addEventListener('click',()=>{
  const picker=$(btn.dataset.dateTarget);try{if(typeof picker.showPicker==='function')picker.showPicker();else picker.click();}catch(e){picker.click();}
 }));
 document.querySelectorAll('#spxRangeControls [data-spx-period]').forEach(btn=>btn.addEventListener('click',()=>{aplicarSPXPeriodo(btn.dataset.spxPeriod);limpiarOptimoSPX();marcarPreferenciaSPX();}));
 actualizarLimitesSPX();
  ['spxBuyThreshold','spxSellThreshold'].forEach(id=>{
   $(id).addEventListener('input',()=>{
    const n=spxNormalizarUmbrales($('spxBuyThreshold').value,$('spxSellThreshold').value,id==='spxBuyThreshold'?'compra':'venta');
    $('spxBuyThreshold').value=n.compra.toFixed(1);$('spxSellThreshold').value=n.venta.toFixed(1);
    actualizarLimitesSPX();SPX_OOS=null;limpiarOptimoSPX();marcarPreferenciaSPX();if(tab===6)drawSPX();
   });
   $(id).addEventListener('change',()=>{
    const n=spxNormalizarUmbrales($('spxBuyThreshold').value,$('spxSellThreshold').value);
    $('spxBuyThreshold').value=n.compra.toFixed(1);$('spxSellThreshold').value=n.venta.toFixed(1);actualizarLimitesSPX();if(tab===6)drawSPX();
   });
  });
  $('spxRollingN').addEventListener('change',()=>{
   $('spxRollingN').value=String(spxNormalizarSemanasVariacion($('spxRollingN').value));
   limpiarOptimoSPX();marcarPreferenciaSPX();if(tab===6)drawSPX();
  });
  $('spxSignalTenor').value='tbill3m';
 $('spxEarningsMode').addEventListener('change',()=>{
  SPX_OOS=null;limpiarOptimoSPX();SPX_RANGE.initialized=false;
  const rango=fechasDisponiblesSPX();if(rango){SPX_RANGE={period:'all',from:rango.min,to:rango.max,initialized:true};sincronizarFechasSPX();}
  marcarPreferenciaSPX();if(tab===6)drawSPX();
 });
  
 $('spxStatsWindow').value='total';
 $('spxStatsToggle').setAttribute('aria-pressed','true');
 $('spxEstablecer').addEventListener('click',guardarPreferenciaSPX);
 }
conectarControlesSPX();

const VOL_HORIZONTES=[{n:1,label:'1 día'},{n:5,label:'1 semana'},{n:21,label:'1 mes'},{n:63,label:'3 meses'},{n:126,label:'6 meses'},{n:252,label:'1 año'},{n:504,label:'2 años'},{n:756,label:'3 años'},{n:1008,label:'4 años'},{n:1260,label:'5 años'},{n:2520,label:'10 años'}];
const volSeriesActiva='vix';let volMuestras=[],volMercado=[],volInicializado=false;
const volFmt=(v,d=1)=>Number.isFinite(v)?v.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d})+'%':'—';
const volFmtNum=v=>Number.isFinite(v)?v.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2}):'—';
const volFecha=s=>s?String(s).split('-').reverse().join('/'):'s/d';
function volConstruirRetornoTotal(){
 const ultimoCierreVIX=(VOL?.series?.vix||[]).at(-1)?.date||null;
 const diarios=(SPX.daily_price_series||[]).filter(r=>r&&r.date&&(!ultimoCierreVIX||r.date<=ultimoCierreVIX)&&Number.isFinite(Number(r.price))&&Number(r.price)>0).slice().sort((a,b)=>a.date.localeCompare(b.date));
 const spy=PX&&PX.a&&PX.a.SPY,fechas=PX&&Array.isArray(PX.f)?PX.f:[],spyMap=new Map();
 if(spy&&Array.isArray(spy.v))for(let i=0;i<spy.v.length;i++){const f=fechas[Number(spy.s||0)+i],v=Number(spy.v[i]);if(f&&Number.isFinite(v)&&v>0)spyMap.set(f,v);}
 const rendimientos=(SPX.price_series||[]).filter(r=>r&&r.date&&Number.isFinite(Number(r.dividend_yield_pct))&&Number(r.dividend_yield_pct)>=0).slice().sort((a,b)=>a.date.localeCompare(b.date));
 let j=-1,ultimoYield=null,nivel=100,anteriorSPY=null;const salida=[];
 for(let i=0;i<diarios.length;i++){
  const fila=diarios[i],fecha=fila.date,precio=Number(fila.price);
  while(j+1<rendimientos.length&&rendimientos[j+1].date<fecha){j++;ultimoYield=Number(rendimientos[j].dividend_yield_pct);}
  if(i>0){
   const previo=Number(diarios[i-1].price);let factor=precio/previo;const spyValue=spyMap.get(fecha);
   if(fecha>='1993-01-01'&&Number.isFinite(spyValue)&&Number.isFinite(anteriorSPY)&&anteriorSPY>0)factor=spyValue/anteriorSPY;
   else if(fecha<'1993-01-01'&&Number.isFinite(ultimoYield)&&ultimoYield>=0)factor*=1+(ultimoYield/100)*0.65/252;
   if(!Number.isFinite(factor)||factor<=0)continue;nivel*=factor;
  }
  const spyValue=spyMap.get(fecha);if(Number.isFinite(spyValue)&&spyValue>0)anteriorSPY=spyValue;
  salida.push({date:fecha,index:salida.length,level:nivel,price:precio});
 }
 return salida;
}
function volMediana(valores){if(!valores.length)return null;const a=valores.slice().sort((x,y)=>x-y),m=(a.length-1)/2,lo=Math.floor(m);return(a[lo]+a[Math.ceil(m)])/2;}
function volResumen(filas){
 const validas=filas.filter(x=>Number.isFinite(x.ret));if(!validas.length)return{avg:null,median:null,positive:null,worst:null,n:0,episodes:0,episodeAvg:null};
 const valores=validas.map(x=>x.ret),episodios=[];
 for(const x of validas){const ultimo=episodios.at(-1);if(!ultimo||x.i-ultimo.last>=63)episodios.push({first:x,last:x.i});else ultimo.last=x.i;}
 const reps=episodios.map(e=>e.first.ret).filter(Number.isFinite);
 return{avg:valores.reduce((a,b)=>a+b,0)/valores.length,median:volMediana(valores),positive:valores.filter(v=>v>0).length/valores.length*100,worst:Math.min(...valores),n:valores.length,episodes:reps.length,episodeAvg:reps.length?reps.reduce((a,b)=>a+b,0)/reps.length:null};
}
function volMuestraGrupo(muestras,selector,horizonte){
 const filas=[];for(const m of muestras){if(!selector(m.value))continue;const ret=m.returns[horizonte];if(Number.isFinite(ret))filas.push({i:m.index,ret});}return volResumen(filas);
}
function volMuestrasPorHorizonte(){
 const serie=VOL&&VOL.series&&VOL.series.vix||[],indice=volMercado.length?new Map(volMercado.map((r,i)=>[r.date,i])):new Map(),items=[];
 for(const f of serie){const i=indice.get(f.date);if(i===undefined)continue;const returns={};for(const h of VOL_HORIZONTES){const destino=volMercado[i+h.n];returns[h.n]=destino?((destino.level/volMercado[i].level)-1)*100:NaN;}items.push({date:f.date,value:Number(f.value),index:i,returns});}
 return items;
}
function volColor(v){return v===null||!Number.isFinite(v)?'vol-neutral':v>0.000001?'vol-positive':v< -0.000001?'vol-negative':'vol-neutral';}
function volTituloEstadistica(s){return'Mediana: '+volFmt(s.median)+' · Positivos: '+volFmt(s.positive)+' · Peor: '+volFmt(s.worst)+' · n: '+s.n+' · Episodios: '+s.episodes+' · Promedio por episodio: '+volFmt(s.episodeAvg);}
function volCelda(s){if(!s||s.avg===null)return'<td class="vol-neutral" title="Sin horizonte completo">—</td>';return'<td class="'+volColor(s.avg)+'" title="'+volTituloEstadistica(s)+'">'+volFmt(s.avg)+' <small>('+s.n+')</small></td>';}
const volVIXElevado=(valor,umbral)=>Number(valor)>=Number(umbral);
function volActualizarFrecuencia(){
 const u=Number($('volThreshold').value),total=volMuestras.length;
 const conteo=volMuestras.filter(r=>volVIXElevado(r.value,u)).length,porcentaje=total?conteo/total*100:NaN;
 const nodo=$('volThresholdShare');
 if(nodo)nodo.textContent=total?'Mayor o igual a '+u+' · '+volFmt(porcentaje,0)+' ('+conteo.toLocaleString('en-US')+'/'+total.toLocaleString('en-US')+')':'Frecuencia no disponible';
}
function volActualizarTablaPrincipal(){
 volActualizarFrecuencia();
 const u=Number($('volThreshold').value),h=Number($('volDiffHorizon')?.value||252);
 const grupos=volBucketsConstruir(volMuestras),total=volMuestras.length;
 const horizontes=VOL_HORIZONTES.map(x=>x.n),base=horizontes.map(n=>volBucketsEstadistica(volMuestras,n));
 const seleccionado=VOL_HORIZONTES.find(x=>x.n===h);
 $('volMainTitle').textContent='Bloques de volatilidad y estrés acumulado';
 $('volDiffTitle').textContent='Diferencia frente a la media histórica · '+(seleccionado?.label||'');
 const claseActiva=n=>n===h?' vol-horizon-active':'';
 if(!total||!grupos.length){
  $('volMainTable').innerHTML='<tbody><tr><td colspan="'+(5+horizontes.length)+'">Sin observaciones coincidentes.</td></tr></tbody>';
  Plotly.react('volDiffChart',[],{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',margin:{l:38,r:8,t:8,b:35}},{displayModeBar:false,responsive:true});
  return;
 }
 const celdasDiferencia=(filas,n,j)=>{
  const x=volBucketsEstadistica(filas,n),referencia=base[j];
  const delta=x.avg!==null&&referencia.avg!==null?x.avg-referencia.avg:null;
  const valor=delta===null?'—':(delta>0?'+':'')+volFmt(delta,1);
  const titulo='Retorno medio del grupo: '+volFmt(x.avg,1)+' · Media histórica: '+volFmt(referencia.avg,1)+
   ' · Diferencia: '+valor+' · Casos completos del grupo: '+x.n+' · Casos históricos completos: '+referencia.n;
  return '<td class="'+volColor(delta)+claseActiva(n)+'" title="'+titulo+'">'+valor+' <small>('+x.n.toLocaleString('en-US')+')</small></td>';
 };
 let acumulado=0;
 const filas=grupos.map((g,i)=>{
  acumulado+=g.rows.length;
  const participacion=total?g.rows.length/total*100:0,acumuladoPct=total?acumulado/total*100:0;
  const celdas=horizontes.map((n,j)=>celdasDiferencia(g.rows,n,j)).join('');
  return '<tr class="vol-row-band"><td>'+g.label+'</td><td>'+g.range+'</td><td>'+g.rows.length.toLocaleString('en-US')+
   '</td><td>'+volFmt(participacion,0)+'</td><td>'+volFmt(acumuladoPct,0)+'</td>'+celdas+'</tr>';
 });
 const historico='<tr class="vol-row-diff"><td colspan="2">Histórico total</td><td>'+total.toLocaleString('en-US')+
  '</td><td>100%</td><td>100%</td>'+base.map((x,j)=>'<td class="'+volColor(x.avg)+claseActiva(horizontes[j])+
   '" title="Media histórica del horizonte · Casos completos: '+x.n+'">'+volFmt(x.avg,1)+' <small>('+x.n.toLocaleString('en-US')+')</small></td>').join('')+'</tr>';
 const crearCondicion=(nombre,selector,clase='vol-row-threshold')=>{
  const observaciones=volMuestras.filter(m=>selector(Number(m.value))),frecuencia=total?observaciones.length/total*100:0;
  const estadisticas=horizontes.map((n,j)=>{
   const x=volBucketsEstadistica(observaciones,n),referencia=base[j];
   const delta=x.avg!==null&&referencia.avg!==null?x.avg-referencia.avg:null;
   const valor=delta===null?'—':(delta>0?'+':'')+volFmt(delta,1);
   const titulo='Retorno medio del grupo: '+volFmt(x.avg,1)+' · Media histórica: '+volFmt(referencia.avg,1)+
    ' · Diferencia: '+valor+' · Casos completos: '+x.n+' · Casos históricos: '+referencia.n;
   return '<td class="'+volColor(delta)+claseActiva(n)+'" title="'+titulo+'">'+valor+' <small>('+x.n.toLocaleString('en-US')+')</small></td>';
  }).join('');
  return '<tr class="'+clase+'"><td>'+nombre+'</td><td>—</td><td>'+observaciones.length.toLocaleString('en-US')+
   '</td><td>'+volFmt(frecuencia,0)+'</td><td>—</td>'+estadisticas+'</tr>';
 };
 const estres=[20,30,40,50].map(n=>crearCondicion('Estrés acumulado ≥ '+n,v=>v>=n,'vol-row-stress'));
 const umbralMayor=crearCondicion('Mayor ≥ '+u,v=>volVIXElevado(v,u));
 const umbralMenor=crearCondicion('Menor < '+u,v=>!volVIXElevado(v,u));
 const encabezado='<thead><tr><th colspan="5">Distribución y frecuencia de VIX</th><th colspan="'+horizontes.length+'">Diferencia frente a la media histórica</th></tr>'+
  '<tr><th>Bloque</th><th>Rango VIX</th><th>Casos</th><th>% muestra</th><th>Acum. ≤</th>'+
  VOL_HORIZONTES.map(x=>'<th class="'+claseActiva(x.n).trim()+'">'+x.label+'</th>').join('')+'</tr></thead>';
 const columnas='<colgroup>'+Array.from({length:5+horizontes.length},()=>'<col>').join('')+'</colgroup>';
 $('volMainTable').innerHTML=columnas+encabezado+'<tbody>'+historico+filas.join('')+estres.join('')+umbralMayor+umbralMenor+'</tbody>';
 const diferencias=grupos.map((g,j)=>{
  const x=volBucketsEstadistica(g.rows,h),referencia=base[horizontes.indexOf(h)];
  return{label:g.short,avg:x.avg!==null&&referencia?.avg!==null?x.avg-referencia.avg:null,n:x.n,share:total?g.rows.length/total*100:0};
 });
 volDibujarDiferencial(diferencias);
}
function volDibujarDiferencial(dif){
 const valores=dif.map(x=>x.avg),labels=dif.map((x,i)=>x.label||('D'+(i+1))),colores=valores.map(v=>v===null?'#77717D':v>=0?'#45B77B':'#E77F83');
 Plotly.react('volDiffChart',[{type:'bar',x:labels,y:valores,marker:{color:colores},customdata:dif.map(r=>[r.n]),hovertemplate:'%{x}<br>Diferencial frente al histórico: %{y:.1f}%<br>Casos completos: %{customdata[0]}<extra></extra>'}],{
  paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:'Inter,system-ui,sans-serif',color:'#D8CEE1',size:12},margin:{l:54,r:12,t:12,b:52},
  xaxis:{tickfont:{size:12,color:'#D8CEE1'},showgrid:false,zeroline:false,tickangle:-20},yaxis:{title:{text:'Diferencia de retorno',font:{size:12}},ticksuffix:'%',tickfont:{size:12,color:'#D8CEE1'},showgrid:true,gridcolor:'#342B40',zeroline:true,zerolinecolor:'#A2A2A0'},
  showlegend:false,hoverlabel:{bgcolor:'#21182B',font:{color:'#FFF',size:11}}
 },{displayModeBar:false,responsive:true});
}
function volBucketsConstruir(muestras){
 const bandas=[
  {label:'VIX hasta 20',short:'≤20',range:'VIX ≤ 20',test:v=>v<=20},
  {label:'VIX superior a 20 y hasta 30',short:'20–30',range:'20 < VIX ≤ 30',test:v=>v>20&&v<=30},
  {label:'VIX superior a 30 y hasta 40',short:'30–40',range:'30 < VIX ≤ 40',test:v=>v>30&&v<=40},
  {label:'VIX superior a 40 y hasta 50',short:'40–50',range:'40 < VIX ≤ 50',test:v=>v>40&&v<=50},
  {label:'VIX superior a 50',short:'>50',range:'VIX > 50',test:v=>v>50}
 ];
 const validas=muestras.filter(m=>m&&m.value!==null&&m.value!==undefined&&String(m.value).trim()!==''&&Number.isFinite(Number(m.value)));
 return bandas.map(b=>({...b,rows:validas.filter(m=>b.test(Number(m.value)))}));
}
function volBucketsEstadistica(filas,horizonte){
 const v=filas.map(m=>m.returns[horizonte]).filter(Number.isFinite);
 return{avg:v.length?v.reduce((a,b)=>a+b,0)/v.length:null,n:v.length};
}
function volActualizarGrupos(){volActualizarTablaPrincipal();}
$('volDiffHorizon').addEventListener('change',volActualizarTablaPrincipal);
function volDibujarSerie(){
 const serie=VOL.series&&VOL.series.vix||[],u=Number($('volThreshold').value);
 if(!serie.length){$('volChart').innerHTML='';$('volCoverage').textContent='Sin datos';return;}
 const shapes=[];let inicio=null,previo=null;
 for(const f of serie){const alto=volVIXElevado(f.value,u);if(alto&&!inicio)inicio=f.date;if(!alto&&inicio){shapes.push({type:'rect',xref:'x',yref:'paper',x0:inicio,x1:previo,y0:0,y1:1,fillcolor:'rgba(190,130,255,.11)',line:{width:0},layer:'below'});inicio=null;}previo=f.date;}
 if(inicio)shapes.push({type:'rect',xref:'x',yref:'paper',x0:inicio,x1:serie.at(-1).date,y0:0,y1:1,fillcolor:'rgba(190,130,255,.11)',line:{width:0},layer:'below'});
 const trazas=[{type:'scatter',mode:'lines',x:serie.map(r=>r.date),y:serie.map(r=>Number(r.value)),name:volSeriesActiva.toUpperCase(),line:{color:'#BE82FF',width:1.5},hovertemplate:'%{x|%d/%m/%Y}<br>'+volSeriesActiva.toUpperCase()+': %{y:.2f}<extra></extra>'}];
 if($('volShowSPX').checked&&volMercado.length){const mapa=new Map(volMercado.map(r=>[r.date,r.price])),line=serie.map(r=>({date:r.date,value:mapa.get(r.date)})).filter(r=>Number.isFinite(r.value));if(line.length)trazas.push({type:'scatter',mode:'lines',x:line.map(r=>r.date),y:line.map(r=>r.value),name:'S&P 500 · precio',yaxis:'y2',line:{color:'#F0F0E8',width:1.2},hovertemplate:'%{x|%d/%m/%Y}<br>S&P 500: %{y:,.0f}<extra></extra>'});}
 Plotly.react('volChart',trazas,{
  paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:'Inter,system-ui,sans-serif',color:'#D8CEE1',size:12},margin:{l:50,r:($('volShowSPX').checked?66:14),t:12,b:38},
  xaxis:{type:'date',showgrid:false,tickfont:{size:12,color:'#D8CEE1'},zeroline:false},yaxis:{title:{text:volSeriesActiva.toUpperCase(),font:{size:12}},showgrid:true,gridcolor:'#342B40',tickfont:{size:12,color:'#D8CEE1'},rangemode:'tozero'},
  yaxis2:{overlaying:'y',side:'right',type:'log',showgrid:false,visible:$('volShowSPX').checked,title:{text:'S&P 500',font:{size:12}},tickmode:'array',tickvals:[250,500,1000,2000,4000,7000],ticktext:['250','500','1.000','2.000','4.000','7.000'],ticks:'outside',tickfont:{size:12,color:'#D8CEE1'}},
  shapes:shapes.concat([{type:'line',xref:'paper',x0:0,x1:1,yref:'y',y0:u,y1:u,line:{color:'#FF50A0',width:1.4,dash:'dash'}}]),
  legend:{orientation:'h',x:0,y:1.13,font:{size:11}},hovermode:'x unified',showlegend:true
 },{displayModeBar:false,responsive:true});
 $('volCoverage').textContent=volFecha(serie[0].date)+' – '+volFecha(serie.at(-1).date);
}
function renderVolatilidad(){
 const error=$('volError'),fuente=VOL.sources&&VOL.sources.vix||{},serie=VOL.series&&VOL.series.vix||[];
 error.hidden=true;error.textContent='';
 if(!volMercado.length)volMercado=volConstruirRetornoTotal();
 if(!serie.length||!volMercado.length){
  error.hidden=false;error.textContent=fuente.error?'No se pudo actualizar VIX. Se conserva el último histórico validado, si existe. '+fuente.error:'Todavía no hay un histórico VIX incorporado al conjunto publicado. La actualización automática descargará la serie completa.';
  $('volCoverage').textContent='Datos no disponibles';$('volChart').innerHTML='';$('volDiffChart').innerHTML='';$('volMainTable').innerHTML='';return;
 }
 volMuestras=volMuestrasPorHorizonte();
 const ultimaVIX=serie.at(-1);
 if(!volInicializado){$('volThreshold').value=String(ultimaVIX?Math.round(ultimaVIX.value):50);$('volThresholdRange').value=$('volThreshold').value;volInicializado=true;}
 $('volCurrent').disabled=!ultimaVIX;$('volCurrent').textContent='VIX actual';
 $('volLatest').textContent=ultimaVIX?'Último VIX '+volFmtNum(ultimaVIX.value)+' · '+volFecha(ultimaVIX.date):'VIX sin dato actual';
 $('volSubtitle').textContent='VIX · Cboe · opciones del S&P 500 · '+volFecha(serie[0].date)+' – '+volFecha(serie.at(-1).date);
 volActualizarBotonActual();volDibujarSerie();volActualizarTablaPrincipal();
}
function volActualizarBotonActual(){
 const boton=$('volCurrent'),ultima=(VOL?.series?.vix||[]).at(-1),actual=!!ultima&&Number($('volThreshold').value)===Math.round(ultima.value);
 if(!boton)return;
 boton.classList.toggle('on',actual);boton.setAttribute('aria-pressed',actual?'true':'false');
}
function volCambiarUmbral(valor){
 const n=Math.max(1,Math.min(100,Math.round(Number(valor)||1)));$('volThreshold').value=String(n);$('volThresholdRange').value=String(n);
 volActualizarBotonActual();
 if(!volMuestras.length)return;volDibujarSerie();volActualizarTablaPrincipal();
}
function redimensionarVolatilidad(){if(tab!==8||typeof Plotly==='undefined'||!Plotly.Plots)return;for(const id of ['volChart','volDiffChart']){const e=$(id);if(e&&e._fullLayout)try{Plotly.Plots.resize(e)}catch(error){console.warn('No se pudo redimensionar '+id,error);}}}
$('volThreshold').addEventListener('input',e=>volCambiarUmbral(e.target.value));
$('volThresholdRange').addEventListener('input',e=>volCambiarUmbral(e.target.value));
$('volCurrent').addEventListener('click',()=>{const ultima=(VOL?.series?.vix||[]).at(-1);if(!ultima)return;volInicializado=true;volCambiarUmbral(Math.round(ultima.value));});
$('volShowSPX').addEventListener('change',()=>{if(tab===8)volDibujarSerie();});


function renderSPX(){
 const err=$('spxError'),meta=SPX||{},m=meta.metrics||{};
 err.hidden=!meta.error;err.textContent=meta.error||'';
 $('spxSubtitle').textContent='';
 const fechaBrecha=m.brecha_date?String(m.brecha_date).split('-').reverse().join('/'):'s/d';
  $('spxSummary').textContent='Precio '+spxFmt(m.price,0)+' · Ganancia futura '+spxFmt(m.eps,0)+' · Brecha '+spxSigned(m.brecha_pp,1);
 if(meta.series&&meta.series.length){
  if(!SPX_RANGE.initialized)restaurarPreferenciaSPX();else sincronizarFechasSPX();
  drawSPX();
 }
}
function spxSerieVariacionSemanas(n){
 const precios=spxSeriePrecioSemanal(),salida=[],observaciones=spxNormalizarSemanasVariacion(n);
 for(let i=observaciones;i<precios.length;i++){
  const actual=precios[i],anterior=precios[i-observaciones];
  const variacion=(actual.price/anterior.price-1)*100;
  if(Number.isFinite(variacion))salida.push({date:actual.date,value:variacion,startPrice:anterior.price,endPrice:actual.price,startDate:anterior.date,endDate:actual.date});
 }
 return salida;
}
function spxConstruirProyeccionTasa(ancla, proyeccion, tasa) {
 if(!ancla?.date||!Number.isFinite(Number(tasa))||!Array.isArray(proyeccion))return [];
 return [{date:ancla.date,ust_pct:Number(tasa)},...proyeccion
  .filter(r=>r&&r.date>ancla.date)
  .map(r=>({date:r.date,ust_pct:Number(tasa)}))];
}
function drawSPX(){
 const p=valoresParametrosSPX(),tenor=p.signalTenor,serieActiva=p.earningsMode==='past'?(SPX?.past_series||[]):(SPX?.series||[]);
 if(!SPX||!serieActiva.length||typeof Plotly==='undefined')return;
 const cfgs={
  tbill3m:{band:'series_tbill3m',series:'tbill3m_series',key:'tbill3m_pct',label:'Letra del Tesoro de Estados Unidos a 3 meses'},
  '1y':{band:'series_ust1y',series:'ust1y_series',key:'ust1y_pct',label:'Tasa del Tesoro de Estados Unidos a 1 año'},
  '5y':{band:'series_ust5y',series:'ust5y_series',key:'ust5y_pct',label:'Tasa del Tesoro de Estados Unidos a 5 años'},
  '10y':{band:'series_ust10y',series:'ust10y_series',key:'ust10y_pct',label:'Tasa del Tesoro de Estados Unidos a 10 años'}
 };
 const rateCfg=cfgs[tenor]||cfgs.tbill3m;
 const dentro=r=>r&&r.date&&r.date>=SPX_RANGE.from&&r.date<=SPX_RANGE.to;
 const inicioSerie=serieActiva[0]?.date||SPX_RANGE.from;
 const rows=serieActiva.filter(r=>dentro(r)&&Number.isFinite(Number(r.eps))&&Number(r.eps)>0).slice().sort((a,b)=>a.date.localeCompare(b.date));
 const prices=spxSeriePrecioSemanal().filter(r=>dentro(r)&&r.date>=inicioSerie&&Number.isFinite(Number(r.price))&&Number(r.price)>0);
 const bandaActiva=p.earningsMode==='past'?SPX.past_brecha_band:SPX.brecha_band;
 const allBandRows=(bandaActiva&&bandaActiva[rateCfg.band]||[])
  .filter(r=>r&&r.date&&r.brecha_pp!==null&&r.brecha_pp!==undefined&&r.brecha_pp!==''&&Number.isFinite(Number(r.brecha_pp)))
  .slice().sort((a,b)=>a.date.localeCompare(b.date));
 const bandRows=allBandRows.filter(dentro),brechaRows=bandRows,valorBrecha=r=>Number(r.brecha_pp);
 if(!rows.length||!prices.length||!bandRows.length){
  $('spxError').hidden=false;$('spxError').textContent='No hay observaciones suficientes para el intervalo y la serie de ganancias seleccionados.';
  Plotly.react('spxCombined',[],{paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)'},{displayModeBar:false,responsive:true});return;
 }
 const errorSPX=String(SPX?.error||'').trim();$('spxError').hidden=!errorSPX;$('spxError').textContent=errorSPX;
 const firstDate=rows[0].date<prices[0].date?rows[0].date:prices[0].date;
 const lastDate=rows.at(-1).date>prices.at(-1).date?rows.at(-1).date:prices.at(-1).date;
 const latest=serieActiva.filter(r=>r&&r.date).reduce((a,r)=>!a||r.date>a?r.date:a,'');
 const projection=p.earningsMode==='forward'?(SPX.projection||[]).filter(r=>r&&r.date&&Number(r.price)>0&&Number(r.eps)>0):[];
 const rateLabel=rateCfg.label,rateSource=SPX[rateCfg.series]||[];
 const rateRowsDirect=rateSource.filter(r=>r&&r.date&&r.date<=latest&&r[rateCfg.key]!==null&&r[rateCfg.key]!==undefined&&r[rateCfg.key]!==''&&Number.isFinite(Number(r[rateCfg.key])))
  .map(r=>({date:r.date,ust_pct:Number(r[rateCfg.key])})).sort((a,b)=>a.date.localeCompare(b.date));
 const rateRows=rateRowsDirect.filter(dentro),rateAnchor=rateRowsDirect.at(-1)||null;
 const rateAge=rateAnchor?Math.round((Date.parse(latest)-Date.parse(rateAnchor.date))/864e5):Infinity;
 const flatRate=rateAnchor&&rateAge>=0&&rateAge<=5?rateAnchor.ust_pct:NaN;
 const rateProjectionRows=tenor==='tbill3m'&&p.earningsMode==='forward'&&Number.isFinite(flatRate)
  ?spxConstruirProyeccionTasa(rateAnchor,projection,flatRate):[];
 const brechaProjection=p.earningsMode==='forward'&&SPX_RANGE.to>=latest&&Number.isFinite(flatRate)
  ?projection.map(r=>({date:r.date,brecha_pp:Number(r.eps)/Number(r.price)*100-flatRate,tasa_base_pct:flatRate})).filter(r=>Number.isFinite(r.brecha_pp)):[];
 const xEnd=projection.length?projection.at(-1).date:lastDate;
 const lastPrice=Number(prices.at(-1).price),lastEPS=Number(rows.at(-1).eps),latestRow=bandRows.at(-1);
 const currentRate=latestRow&&latestRow.ust_pct!==null&&latestRow.ust_pct!==undefined?Number(latestRow.ust_pct):NaN;
 const peActual=lastEPS>0?lastPrice/lastEPS:NaN,epActual=lastPrice>0?lastEPS/lastPrice*100:NaN;
 const percentilActual=Number.isFinite(Number(latestRow?.percentil))?Math.round(Number(latestRow.percentil))+'':'s/d';
 $('spxSummary').textContent='Precio '+lastPrice.toLocaleString('en-US',{maximumFractionDigits:0})+' · '+(p.earningsMode==='past'?'Ganancia pasada ':'Ganancia futura ')+lastEPS.toLocaleString('en-US',{maximumFractionDigits:0})+' · P/G '+(Number.isFinite(peActual)?peActual.toFixed(0):'s/d')+' · E/P '+(Number.isFinite(epActual)?epActual.toFixed(1)+'%':'s/d')+' · Brecha '+spxSigned(latestRow?.brecha_pp,1)+' · Percentil '+percentilActual;
 const rollingRows=spxSerieVariacionSemanas(p.rollingN).filter(dentro);
 const umbralVariacionActivo=spxUmbralVariacion(p);
 const rollingPaneVisible=false;
 const font='Inter,system-ui,sans-serif',cfg={displayModeBar:false,responsive:true,scrollZoom:false,doubleClick:'reset'};
 const traces=[
  {uid:'price',x:prices.map(r=>r.date),y:prices.map(r=>Number(r.price)),name:'Precio',type:'scatter',mode:'lines',connectgaps:true,legendgroup:'precio',line:{color:'#FFFFFF',width:2.5},hovertemplate:'Cierre semanal del índice · %{x|%d/%m/%Y}: %{y:,.0f}<extra></extra>'},
  {uid:'earnings',x:rows.map(r=>r.date),y:rows.map(r=>Number(r.eps)),name:p.earningsMode==='past'?'Ganancia pasada':'Ganancia futura',type:'scatter',mode:'lines',connectgaps:true,yaxis:'y4',legendgroup:'ganancia',line:{color:'#A100FF',width:2.5},hovertemplate:'Ganancia '+(p.earningsMode==='past'?'pasada':'futura')+' · %{x|%d/%m/%Y}: %{y:,.0f}<extra></extra>'},
  {uid:'brecha',x:brechaRows.map(r=>r.date),y:brechaRows.map(valorBrecha),customdata:brechaRows.map(r=>[r.source||'',r.quality||'']),name:'Brecha',type:'scatter',mode:'lines',connectgaps:false,xaxis:'x2',yaxis:'y2',legendgroup:'brecha',line:{color:'#DCAFFF',width:1.8,shape:'linear',simplify:false},hovertemplate:'Brecha · %{x|%d/%m/%Y}: %{y:.1f}%<br>Fuente: %{customdata[0]}<br>Calidad: %{customdata[1]}<extra></extra>'},
  {uid:'expensive-band',x:[firstDate,xEnd],y:[p.sellThreshold,p.sellThreshold],name:'Venta ≤ '+spxSigned(p.sellThreshold,1),type:'scatter',mode:'lines',showlegend:true,xaxis:'x2',yaxis:'y2',legendgroup:'expensive-band',line:{color:token('--negative'),width:1.8,dash:'dash'},hovertemplate:'Umbral de venta: %{y:.1f}%<extra></extra>'},
  {uid:'cheap-band',x:[firstDate,xEnd],y:[p.buyThreshold,p.buyThreshold],name:'Compra ≥ '+spxSigned(p.buyThreshold,1),type:'scatter',mode:'lines',showlegend:true,xaxis:'x2',yaxis:'y2',legendgroup:'cheap-band',line:{color:token('--positive'),width:1.8,dash:'dash'},hovertemplate:'Umbral de compra: %{y:.1f}%<extra></extra>'}
 ];
 if(rollingRows.length){
  const n=p.rollingN,unidad=n===1?'semana':'semanas',ultimo=rollingRows.at(-1);
  traces.push({uid:'rolling-bars',x:rollingRows.map(r=>r.date),y:rollingRows.map(r=>r.value),name:'Variación del precio · '+n+' '+unidad+' (actual: '+spxSigned(ultimo.value,1)+')',type:'bar',xaxis:'x',yaxis:'y5',showlegend:true,legendgroup:'variacion',width:432000000,
   marker:{color:rollingRows.map(r=>r.value>=0?'#45C17A':'#E7838D'),line:{color:rollingRows.map(r=>r.value>=0?'#2F9C65':'#D56F7A'),width:.35}},
   customdata:rollingRows.map(r=>[n,r.startPrice,r.endPrice,r.startDate,r.endDate]),hovertemplate:'Variación del índice · %{x|%d/%m/%Y}: <b>%{y:+.1f}%</b><br>Precio inicial: %{customdata[1]:,.0f} · final: %{customdata[2]:,.0f}<br>Ventana: %{customdata[0]} '+unidad+' · %{customdata[3]} a %{customdata[4]}<extra></extra>'});
  traces.push({uid:'rolling-reference',x:[firstDate,xEnd],y:[ultimo.value,ultimo.value],name:'Referencia del valor actual',type:'scatter',mode:'lines',xaxis:'x',yaxis:'y5',showlegend:false,legendgroup:'variacion',line:{color:ultimo.value>=0?token('--positive'):token('--negative'),width:1.8,dash:'dot'},hoverinfo:'skip'});
 }
 // Las proyecciones solo existen en la vista futura; no se agregan trazas vacías en la vista pasada.
 if(projection.length){
  traces.push(
   {uid:'price-projection',x:projection.map(r=>r.date),y:projection.map(r=>Number(r.price)),name:'Proyección de precio · 12 meses',type:'scatter',mode:'lines',showlegend:false,legendgroup:'precio',line:{color:'#FFFFFF',width:2,dash:'dot'},hovertemplate:'Precio proyectado · %{x|%d/%m/%Y}: %{y:,.0f}<extra></extra>'},
   {uid:'earnings-projection',x:projection.map(r=>r.date),y:projection.map(r=>Number(r.eps)),name:'Proyección de ganancia · 12 meses',type:'scatter',mode:'lines',showlegend:false,yaxis:'y4',legendgroup:'ganancia',line:{color:'#A100FF',width:2,dash:'dot'},hovertemplate:'Ganancia futura proyectada · %{x|%d/%m/%Y}: %{y:,.0f}<extra></extra>'}
  );
 }
 const shapes=[],annotations=[],pricesBT=spxPrecioBacktest().filter(r=>r.date>=inicioSerie&&r.date>=SPX_RANGE.from&&r.date<=SPX_RANGE.to);
 const defensiveMarket=spxPrepararMercado('tbill3m',pricesBT);
 const crossingsBase=spxCrearSenalesCruce(spxPrepararEventos(tenor,true,p.earningsMode),p.buyThreshold,p.sellThreshold).filter(e=>e.date>=SPX_RANGE.from&&e.date<=SPX_RANGE.to);
 const crossings=spxFiltrarSenalesVariacion(crossingsBase,spxSerieVariacionSemanas(p.rollingN),umbralVariacionActivo);
 const events=defensiveMarket?spxVincularEventos(crossings,defensiveMarket.precios):[];
 const strategy=defensiveMarket?spxSimularEstrategia(events,defensiveMarket,p.buyThreshold,p.sellThreshold):null;
 if(strategy){
  let state='SPY',from=pricesBT[0]?.date;
  const paint=to=>{if(from&&to&&to>from)shapes.push({type:'rect',xref:'x',yref:'paper',x0:from,x1:to,y0:rollingPaneVisible?0.26:0,y1:1,fillcolor:state==='BONO'?'rgba(231,131,141,0.055)':'rgba(69,193,122,0.035)',line:{width:0},layer:'below'});};
  const precioEnFecha=fecha=>{
   let lo=0,hi=prices.length;while(lo<hi){const mid=(lo+hi)>>1;if(prices[mid].date<fecha)lo=mid+1;else hi=mid;}
   return lo<prices.length?prices[lo]:(lo>0?prices[lo-1]:null);
  };
  const comprasPrecio=[],ventasPrecio=[];
  strategy.cambios.forEach(change=>{
   const punto=precioEnFecha(change.date);
   if(punto)(change.estado==='SPY'?comprasPrecio:ventasPrecio).push({date:punto.date,price:Number(punto.price)});
   paint(change.date);
   annotations.push({xref:'x',yref:'paper',x:change.date,y:rollingPaneVisible?0.285:0.015,text:change.estado==='BONO'?'▼':'▲',showarrow:false,font:{size:12,color:change.estado==='BONO'?token('--negative'):token('--positive')},hovertext:(change.estado==='BONO'?'Venta ':'Compra ')+dateLabelSPX(change.date)});
   state=change.estado;from=change.date;
  });
  paint(pricesBT.at(-1)?.date);
  if(comprasPrecio.length)traces.push({uid:'signal-buy-price',x:comprasPrecio.map(r=>r.date),y:comprasPrecio.map(r=>r.price),name:'Compra en Precio',type:'scatter',mode:'markers',showlegend:false,hovertemplate:'Compra · %{x|%d/%m/%Y}<br>Precio: %{y:,.0f}<extra></extra>',marker:{symbol:'triangle-up',size:10,color:token('--positive'),line:{color:'#10291C',width:1}}});
  if(ventasPrecio.length)traces.push({uid:'signal-sell-price',x:ventasPrecio.map(r=>r.date),y:ventasPrecio.map(r=>r.price),name:'Venta en Precio',type:'scatter',mode:'markers',showlegend:false,hovertemplate:'Venta · %{x|%d/%m/%Y}<br>Precio: %{y:,.0f}<extra></extra>',marker:{symbol:'triangle-down',size:10,color:token('--negative'),line:{color:'#351919',width:1}}});
 }
 if(rateRows.length)traces.push({uid:'ust-real',x:rateRows.map(r=>r.date),y:rateRows.map(r=>Number(r.ust_pct)),name:rateLabel,type:'scatter',mode:'lines',connectgaps:false,xaxis:'x2',yaxis:'y2',legendgroup:'tasa',line:{color:'#FF50A0',width:2,shape:'linear',simplify:false},hovertemplate:rateLabel+' · %{x|%d/%m/%Y}: %{y:.1f}%<extra></extra>'});
 if(rateProjectionRows.length>1)traces.push({uid:'tbill3m-projection',x:rateProjectionRows.map(r=>r.date),y:rateProjectionRows.map(r=>r.ust_pct),name:'Proyección de tasa · 12 meses',type:'scatter',mode:'lines',connectgaps:false,xaxis:'x2',yaxis:'y2',showlegend:false,legendgroup:'tasa',line:{color:'#FF50A0',width:2,dash:'dot'},hovertemplate:'Letra del Tesoro de Estados Unidos a 3 meses proyectada · %{x|%d/%m/%Y}: %{y:.1f}%<br>Hipótesis: último rendimiento válido constante<extra></extra>'});
 if(brechaProjection.length){
  const anchor=brechaRows.at(-1),points=[{date:anchor.date,value:valorBrecha(anchor),rate:null},...brechaProjection.filter(r=>r.date>anchor.date).map(r=>({date:r.date,value:Number(r.brecha_pp),rate:Number(r.tasa_base_pct)}))];
  traces.push({uid:'brecha-projection',x:points.map(r=>r.date),y:points.map(r=>r.value),customdata:points.map(r=>[r.rate]),name:'Proyección de Brecha · 12 meses',type:'scatter',mode:'lines',connectgaps:false,xaxis:'x2',yaxis:'y2',showlegend:false,legendgroup:'brecha',line:{color:'#C58AFF',width:1.8,dash:'dot'},hovertemplate:'Brecha proyectada · %{x|%d/%m/%Y}: %{y:.1f}%<br>Hipótesis: '+rateLabel+' constante en %{customdata[0]:.1f}%<extra></extra>'});
 }
 if(p.showStats){
  const quantile=(values,q)=>{
   if(!values.length)return null;const ordered=values.slice().sort((a,b)=>a-b),pos=(ordered.length-1)*q,base=Math.floor(pos),rest=pos-base;
   return ordered[base]+(ordered[Math.min(base+1,ordered.length-1)]-ordered[base])*rest;
  };
  const refs=[['p50','Mediana histórica de brecha',0.50,'#A2A2A0']];
  for(const [key,label,q,color] of refs){
   // Los percentiles son estadísticos de observaciones reales; nunca incorporan proyecciones.
   const points=bandRows.map(r=>{const stats=r['stats_'+p.statsWindow],value=stats&&stats['p'+(q*100)];return {date:r.date,value:value===null||value===undefined?NaN:Number(value)};}).filter(r=>Number.isFinite(r.value));
   if(!points.length)continue;
   const uid=key==='p10'?'percentile-lower':key==='p90'?'percentile-upper':'percentile-median';
   traces.push({uid,x:points.map(r=>r.date),y:points.map(r=>r.value),name:label,type:'scatter',mode:'lines',connectgaps:false,xaxis:'x2',yaxis:'y2',line:{color,width:1.4,dash:'dot'},hovertemplate:label+' · %{x|%d/%m/%Y}: %{y:.1f}%<extra></extra>'});
  }
 }
 const signalTraceUids=['expensive-band','cheap-band','rolling-bars','rolling-reference','signal-buy-price','signal-sell-price','percentile-median'];
 const graph=$('spxCombined');
 if(graph){
  if(typeof graph.__spxSignalsEnabled!=='boolean')graph.__spxSignalsEnabled=true;
  if(!graph.__spxVisibility)graph.__spxVisibility={};const visibility=graph.__spxVisibility;
  if(Array.isArray(graph._fullData))graph._fullData.forEach(t=>{if(t.uid&&t.visible!==undefined)visibility[t.uid]=t.visible;else if(t.uid&&!Object.prototype.hasOwnProperty.call(visibility,t.uid))visibility[t.uid]=true;});
  traces.forEach(t=>{
   if(t.uid&&Object.prototype.hasOwnProperty.call(visibility,t.uid))t.visible=visibility[t.uid];
   if(signalTraceUids.includes(t.uid)&&!graph.__spxSignalsEnabled)t.visible='legendonly';
  });
  graph.__spxSignalTraceUids=signalTraceUids;
  graph.__spxSignalShapes=shapes.slice();
  graph.__spxSignalAnnotations=annotations.slice();
 }
 const signalsEnabled=!graph||graph.__spxSignalsEnabled!==false;
 const toggleSignals=$('spxSignalsToggle');
 if(toggleSignals){
  toggleSignals.textContent=signalsEnabled?'Apagar todo':'Mostrar todo';
  toggleSignals.setAttribute('aria-pressed',String(signalsEnabled));
  toggleSignals.classList.toggle('on',signalsEnabled);
 }
 resizeSPX();
 const altoGraficoEje=$('spxCombined').clientHeight||420;
 const divisionesEje=Math.max(4,Math.min(6,Math.floor(altoGraficoEje/70)));
 const maxVariacion=rollingRows.reduce((max,r)=>Math.max(max,Math.abs(Number(r.value)||0)),0);
 const intervalosMitad=Math.max(2,Math.ceil(divisionesEje/2));
 const pasoCrudo=(maxVariacion||1)/intervalosMitad;
 const magnitud=Math.pow(10,Math.floor(Math.log10(pasoCrudo)));
 const fraccion=pasoCrudo/magnitud;
 const pasoBonito=(fraccion<=1?1:fraccion<=2?2:fraccion<=2.5?2.5:fraccion<=5?5:10)*magnitud;
 const limiteVariacion=pasoBonito*intervalosMitad;
 const ticksVariacion=Array.from({length:intervalosMitad*2+1},(_,i)=>Number((i===intervalosMitad?0:-limiteVariacion+i*pasoBonito).toPrecision(12)));
 const decimalesVariacion=pasoBonito>=1?0:pasoBonito>=0.1?1:2;
 const etiquetasEjeVariacion=rollingRows.length?ticksVariacion.map(value=>({
  name:'spx-rolling-axis-tick',xref:'paper',x:0.952,yref:'y5',y:value,xanchor:'left',yanchor:'middle',xshift:2,showarrow:false,
  text:value.toLocaleString('en-US',{maximumFractionDigits:decimalesVariacion})+'%',
  font:{size:12,color:value>0?'#45C17A':value<0?'#E7838D':'#D8CEE1'}
 })): [];
 const rollingAxisVisible=rollingRows.length>0&&signalsEnabled&&(!graph||['rolling-bars','rolling-reference'].some(uid=>{
  const saved=graph.__spxVisibility?.[uid];return saved!==false&&saved!=='legendonly';
 }));
 if(graph)graph.__spxAxisAnnotations=etiquetasEjeVariacion;
 const annotationsVisibles=[...(signalsEnabled?annotations:[]),...(rollingAxisVisible?etiquetasEjeVariacion:[])];
 const earningsAxis=spxEscalaLogaritmica(traces.filter(t=>t.yaxis==='y4').flatMap(t=>t.y||[]),divisionesEje);
 const drawing=Plotly.react('spxCombined',traces,{
  paper_bgcolor:'rgba(0,0,0,0)',plot_bgcolor:'rgba(0,0,0,0)',font:{family:font,color:'#D8CEE1',size:13},margin:{l:36,r:136,t:18,b:30},showlegend:true,hovermode:'closest',hoverdistance:12,spikedistance:-1,annotations:annotationsVisibles,
  legend:{orientation:'h',x:0,y:1.02,xanchor:'left',yanchor:'bottom',font:{size:12,color:'#D8CEE1'},groupclick:'togglegroup'},
  xaxis:{type:'date',domain:[0,0.88],range:[firstDate,xEnd],anchor:rollingPaneVisible?'y3':'y',tickfont:{size:13,color:'#D8CEE1'},showticklabels:true,showgrid:false,zeroline:false,showspikes:true,spikemode:'across',spikesnap:'cursor',spikethickness:1,spikedash:'dot',spikecolor:'rgba(205,190,220,.48)'},
  yaxis:{type:'log',domain:[0,1],nticks:divisionesEje,tickformat:',.0f',title:{text:'Precio',font:{size:13}},showgrid:false,gridcolor:'rgba(0,0,0,0)',linecolor:'#5A4B67',tickfont:{size:13,color:'#D8CEE1'},automargin:true,showspikes:true,spikemode:'across',spikesnap:'cursor',spikethickness:1,spikedash:'dot',spikecolor:'rgba(205,190,220,.48)'},
  xaxis2:{type:'date',overlaying:'x',range:[firstDate,xEnd],anchor:'y2',matches:'x',showticklabels:false,showgrid:false,zeroline:false,showspikes:true,spikemode:'across',spikesnap:'cursor',spikethickness:1,spikedash:'dot',spikecolor:'rgba(205,190,220,.48)'},
  yaxis2:{type:'linear',overlaying:'y',side:'right',anchor:'free',position:0.90,visible:true,title:{text:'Brecha y tasa',font:{size:13,color:'#D8CEE1'}},tickformat:',.0f',ticksuffix:'%',nticks:divisionesEje,zeroline:true,showgrid:false,gridcolor:'rgba(0,0,0,0)',linecolor:'#9A8EA4',tickfont:{size:13,color:'#D8CEE1'},automargin:true,showspikes:true,spikemode:'across',spikesnap:'cursor',spikethickness:1,spikedash:'dot',spikecolor:'rgba(205,190,220,.48)'},
  yaxis5:{type:'linear',overlaying:'y',side:'right',anchor:'free',position:0.95,visible:rollingAxisVisible,title:{text:'Variación del precio · '+(p.rollingN===1?'1 semana':p.rollingN+' semanas'),font:{size:12,color:'#D8CEE1'}},range:[-limiteVariacion,limiteVariacion],tickmode:'array',tickvals:ticksVariacion,showticklabels:false,tickformat:',.0f',ticksuffix:'%',nticks:divisionesEje,zeroline:true,zerolinecolor:'#77677F',showgrid:false,gridcolor:'rgba(0,0,0,0)',linecolor:'#9A8EA4',tickfont:{size:12,color:'#D8CEE1'},automargin:true,showspikes:true,spikemode:'across',spikesnap:'cursor',spikethickness:1,spikedash:'dot',spikecolor:'rgba(205,190,220,.48)'},
  yaxis3:{visible:false,showticklabels:false,showgrid:false},
  yaxis4:{type:'log',overlaying:'y',side:'right',anchor:'free',position:0.995,visible:true,showgrid:false,title:{text:'Ganancia',font:{size:13,color:'#A100FF'}},range:earningsAxis.range,tickmode:'array',tickvals:earningsAxis.tickvals,tickformat:',.0f',showticklabels:window.innerWidth>760,tickfont:{size:13,color:'#A100FF'},linecolor:'#A100FF',automargin:true,showspikes:true,spikemode:'across',spikesnap:'cursor',spikethickness:1,spikedash:'dot',spikecolor:'rgba(205,190,220,.48)'},
  shapes:signalsEnabled?shapes:[],hoverlabel:{bgcolor:'#21182B',bordercolor:'rgba(197,138,255,.65)',font:{color:'#FFF',size:12},namelength:18},uirevision:'spx-ganancias-umbrales-'+tenor
 },cfg);
 if(drawing&&typeof drawing.then==='function')drawing.then(()=>{
  if(graph&&!graph.__spxVisibilityListener&&typeof graph.on==='function'){
   graph.on('plotly_restyle',change=>{
    if(!Array.isArray(change)||!change[0]||!Array.isArray(change[1])||!Object.prototype.hasOwnProperty.call(change[0],'visible'))return;
    const values=change[0].visible;
    change[1].forEach((index,pos)=>{const trace=graph._fullData?.[index]||graph.data?.[index];if(trace?.uid)graph.__spxVisibility[trace.uid]=Array.isArray(values)?values[pos]:values;});
    const visible=ids=>ids.some(uid=>{const t=(graph._fullData||[]).find(x=>x.uid===uid);return !!t&&t.visible!==false&&t.visible!=='legendonly';});
    const rollingVisible=visible(['rolling-bars','rolling-reference']);
    const signalAnnotations=graph.__spxSignalsEnabled===false?[]:(graph.__spxSignalAnnotations||[]);
    const axisAnnotations=rollingVisible?(graph.__spxAxisAnnotations||[]):[];
    Plotly.relayout(graph,{
     'yaxis.visible':visible(['price','price-projection']),
     'yaxis2.visible':visible(['brecha','ust-real','tbill3m-projection','percentile-median','expensive-band','cheap-band']),
     'yaxis4.visible':visible(['earnings','earnings-projection']),
     'yaxis5.visible':rollingVisible,
     annotations:[...signalAnnotations,...axisAnnotations]
    });
   });graph.__spxVisibilityListener=true;
  }
  if(graph&&!graph.__spxSignalsToggleBound){
   const button=$('spxSignalsToggle');
   if(button){
    button.addEventListener('click',()=>{
     const mostrar=graph.__spxSignalsEnabled===false;
     graph.__spxSignalsEnabled=mostrar;
     button.textContent=mostrar?'Apagar todo':'Mostrar todo';
     button.setAttribute('aria-pressed',String(mostrar));
     button.classList.toggle('on',mostrar);
     const ids=graph.__spxSignalTraceUids||[];
     const indices=(graph._fullData||[]).reduce((out,t,i)=>{if(ids.includes(t.uid))out.push(i);return out;},[]);
     const aplicar=()=>{
      const rollingVisible=mostrar&&(graph._fullData||[]).some(t=>(t.uid==='rolling-bars'||t.uid==='rolling-reference')&&t.visible!==false&&t.visible!=='legendonly');
      Plotly.relayout(graph,{
       shapes:mostrar?(graph.__spxSignalShapes||[]):[],
       annotations:[...(rollingVisible?(graph.__spxAxisAnnotations||[]):[]),...(mostrar?(graph.__spxSignalAnnotations||[]):[])]
      });
     };
     const cambio=indices.length?Plotly.restyle(graph,{visible:mostrar?true:'legendonly'},indices):null;
     if(cambio&&typeof cambio.then==='function')cambio.then(aplicar);else aplicar();
    });
    graph.__spxSignalsToggleBound=true;
   }
  }
  if(tab===6)requestAnimationFrame(resizeSPX);
 }).catch(error=>{console.error('No se pudo dibujar Ganancias del S&P 500:',error);const aviso=$('spxError');if(aviso){aviso.hidden=false;aviso.textContent='No se pudo completar el gráfico. Los controles y datos se conservaron; volvé a seleccionar Ganancias para reintentar.';}});
}
function spxEscalaLogaritmica(valores,cantidad=7){
 const validos=(valores||[]).map(Number).filter(v=>Number.isFinite(v)&&v>0);
 if(!validos.length)return {range:[0,1],tickvals:[]};
 let minimo=Math.log10(Math.min(...validos)),maximo=Math.log10(Math.max(...validos));
 const centro=(minimo+maximo)/2;
 if(maximo-minimo<0.30){minimo=centro-0.15;maximo=centro+0.15;}
 const amplitud=maximo-minimo,padding=amplitud*0.06;
 return {
  range:[minimo-padding,maximo+padding],
  tickvals:Array.from({length:Math.max(2,cantidad)},(_,i)=>Math.pow(10,minimo+amplitud*i/(Math.max(2,cantidad)-1)))
 };
}
function spxPrecioBacktest(){
 const crudos=(SPX.price_series||[]).filter(r=>r&&r.date&&Number.isFinite(Number(r.price))&&Number(r.price)>0)
  .map(r=>({date:r.date,value:Number(r.price),rawValue:Number(r.price),dividendYield:Number(r.dividend_yield_pct)})).sort((a,b)=>a.date.localeCompare(b.date));
 // La señal es mensual: se conserva un único cierre por mes para no ejecutar sobre velas semanales.
 const indice=crudos.filter((r,i)=>i===crudos.length-1||crudos[i+1].date.slice(0,7)!==r.date.slice(0,7));
 // Hasta 1992 se reinvierte el 65% del dividendo anualizado Shiller, prorrateado por los meses transcurridos.
 let nivel=indice.length?indice[0].value:0,precioAnterior=nivel;
 for(let i=1;i<indice.length;i++){
  const precioActual=indice[i].value;
  const yieldPct=indice[i].dividendYield;
  const meses=(Number(indice[i].date.slice(0,4))-Number(indice[i-1].date.slice(0,4)))*12+
   Number(indice[i].date.slice(5,7))-Number(indice[i-1].date.slice(5,7));
  const factorDividendo=indice[i].date<'1993-01-01'&&Number.isFinite(yieldPct)&&yieldPct>=0
   ?Math.pow(1+(yieldPct/100)*0.65/12,Math.max(1,meses)):1;
  nivel*=precioActual/precioAnterior*factorDividendo;
  indice[i].value=nivel;precioAnterior=precioActual;
 }
 const activo=PX&&PX.a&&PX.a.SPY,fechas=PX&&PX.f;
 if(!activo||!Array.isArray(activo.v)||!Array.isArray(fechas)||!activo.v.length)return indice;
 const limite=indice.length?indice[indice.length-1].date:null,diario=[];
 for(let i=0;i<activo.v.length;i++){
  const fecha=fechas[activo.s+i],valor=Number(activo.v[i]);
  if(fecha&&(!limite||fecha<=limite)&&Number.isFinite(valor)&&valor>0)diario.push({date:fecha,value:valor});
 }
 const spyMensual=diario.filter((r,i)=>i===diario.length-1||diario[i+1].date.slice(0,7)!==r.date.slice(0,7));
 const primero=spyMensual.find(r=>indice.some(p=>p.date===r.date));
 if(!primero)return indice;
 const precioInicio=indice.find(r=>r.date===primero.date);
 const base=indice.filter(r=>r.date<primero.date).slice(-1)[0];
 if(!base||!(base.rawValue>0)||!(precioInicio.rawValue>0))return indice;
 // Empalma el primer cierre mensual de SPY con el índice previo, conservando el retorno de precio del mes de transición.
 const nivelInicio=base.value*precioInicio.rawValue/base.rawValue;
 const combinado=indice.filter(r=>r.date<primero.date),baseSPY=primero.value;
 for(const r of spyMensual.filter(x=>x.date>=primero.date))
  combinado.push({date:r.date,value:nivelInicio*r.value/baseSPY});
 return combinado.sort((a,b)=>a.date.localeCompare(b.date));
}
function spxBuscarFecha(filas,fecha){
 let lo=0,hi=filas.length;
 while(lo<hi){const mid=(lo+hi)>>1;if(filas[mid].date<fecha)lo=mid+1;else hi=mid;}
 return lo<filas.length?filas[lo]:null;
}
const SPX_FRICCION=0.001815; // 0,1815% por cada USD comprado o vendido.
function spxBuscarFechaAnterior(filas,fecha){
 let lo=0,hi=filas.length;
 while(lo<hi){const mid=(lo+hi)>>1;if(filas[mid].date<=fecha)lo=mid+1;else hi=mid;}
 return lo>0?filas[lo-1]:null;
}
function spxPrepararEventos(tenor,historico=false,modo='forward'){
 const clave=tenor==='tbill3m'?'series_tbill3m':tenor==='1y'?'series_ust1y':tenor==='5y'?'series_ust5y':'series_ust10y';
 const banda=modo==='past'?SPX.past_brecha_band:SPX.brecha_band;
 return (banda&&banda[clave]||[])
  .filter(f=>f&&f.date&&f.brecha_pp!==null&&f.brecha_pp!==undefined&&f.brecha_pp!==''&&Number.isFinite(Number(f.brecha_pp)))
  .map(f=>({date:f.date,brecha:Number(f.brecha_pp),source:f.source||'',quality:f.quality||''}))
  .sort((a,b)=>a.date.localeCompare(b.date));
}
function spxCrearSenalesCruce(serie,compra,venta){
 const eventos=[];let anterior=null;
 for(const fila of serie){
  const actual=Number(fila.brecha);if(!Number.isFinite(actual))continue;
  if(anterior!==null){
   let tipo=null,umbral=null;
   if(anterior<compra&&actual>=compra){tipo='Compra';umbral=compra;}
   else if(anterior>venta&&actual<=venta){tipo='Venta';umbral=venta;}
   if(tipo)eventos.push({...fila,tipo,anterior,umbral});
  }
  anterior=actual;
 }
 return eventos;
}
function spxFiltrarSenalesVariacion(eventos,serieVariacion,umbral=-3.4){
 const salida=[],serie=Array.isArray(serieVariacion)?serieVariacion:[];
 let indice=0,ultimo=null;
 for(const evento of eventos){
  while(indice<serie.length&&serie[indice].date<=evento.date){ultimo=serie[indice];indice++;}
  if(!ultimo)continue;
  const variacion=Number(ultimo.value);
  if(!Number.isFinite(variacion))continue;
  if(evento.tipo==='Compra'?variacion<=umbral:variacion>umbral){
   salida.push({...evento,variacionSemanas:variacion,umbralVariacion:umbral});
  }
 }
 return salida;
}
function spxFactorBono(tasas,inicio,fin){
 let lo=0,hi=tasas.length;
 while(lo<hi){const mid=(lo+hi)>>1;if(tasas[mid].date<=inicio)lo=mid+1;else hi=mid;}
 let indice=lo-1;if(indice<0)return NaN;
 let tasa=tasas[indice],cursor=inicio,factor=1;
 for(let i=lo;i<tasas.length&&tasas[i].date<fin;i++){
  const dias=(Date.parse(tasas[i].date)-Date.parse(cursor))/864e5;
  if(dias>0)factor*=Math.pow(1+tasa.rate/100,dias/365.25);
  cursor=tasas[i].date;tasa=tasas[i];
 }
 const diasFinal=(Date.parse(fin)-Date.parse(cursor))/864e5;
 if(diasFinal>0)factor*=Math.pow(1+tasa.rate/100,diasFinal/365.25);
 return factor;
}
function spxPrepararMercado(tenor,precios){
 const clave=tenor==='tbill3m'?'tbill3m_pct':tenor==='1y'?'ust1y_pct':tenor==='5y'?'ust5y_pct':'ust10y_pct';
 const origen=tenor==='tbill3m'?(SPX.tbill3m_series||[]):tenor==='1y'?(SPX.ust1y_series||[]):tenor==='5y'?(SPX.ust5y_series||[]):(SPX.ust10y_series||[]);
 const tasas=origen.filter(r=>r&&r.date&&Number.isFinite(Number(r[clave])))
  .map(r=>({date:r.date,rate:Number(r[clave])})).sort((a,b)=>a.date.localeCompare(b.date));
 // Cada tenor comienza cuando existe una tasa observable; el comparador SPY usa exactamente el mismo tramo.
 const inicioTasa=tasas[0]&&tasas[0].date;
 const serie=precios;
 if(serie.length<2)return null;
 const indiceBonos=[1];
 for(let i=1;i<serie.length;i++){
  let factor=1;
  if(tenor!=='0'){
   const inicio=serie[i-1].date<inicioTasa?inicioTasa:serie[i-1].date;
   if(serie[i].date>inicio)factor=spxFactorBono(tasas,inicio,serie[i].date);
  }
  if(!Number.isFinite(factor)||factor<=0)return null;
  indiceBonos.push(indiceBonos[i-1]*factor);
 }
 return {precios:serie,tasas,indiceBonos,tenor,inicioTasa};
}
function spxBuscarIndicePosterior(precios,fecha){
 let lo=0,hi=precios.length;
 while(lo<hi){const mid=(lo+hi)>>1;if(precios[mid].date<=fecha)lo=mid+1;else hi=mid;}
 return lo<precios.length?lo:-1;
}
function spxVincularEventos(eventos,precios){
 return eventos.map(evento=>({...evento,indice:spxBuscarIndicePosterior(precios,evento.date)}))
  .filter(evento=>evento.indice>=0);
}
function spxSimularEstrategia(eventos,mercado,compra,venta,estadoInicial='SPY'){
 if(!mercado||!mercado.precios||mercado.precios.length<2)return null;
 const precios=mercado.precios,bonos=mercado.indiceBonos,costo=SPX_FRICCION;
 let patrimonio=1,referencia=1,estado=estadoInicial,operaciones=0,diasBonos=0;
 const cambios=[],porIndice=new Map(),serieEstrategia=[1],serieSPY=[1];
 for(const evento of eventos){
  const tipo=evento.tipo;
  if((tipo==='Venta'||tipo==='Compra')&&evento.indice>=0&&(!mercado.inicioTasa||precios[evento.indice].date>=mercado.inicioTasa))
   porIndice.set(evento.indice,{...evento,tipo});
 }
 // Conserva el comportamiento histórico si la primera señal cae en el primer cierre disponible.
 const inicial=porIndice.get(0);
 if(inicial){
  const nuevoEstado=inicial.tipo==='Venta'?'BONO':'SPY';
  if(nuevoEstado!==estado){
   patrimonio*=(1-costo)**2;
   if(estado==='BONO'&&nuevoEstado==='SPY')operaciones++;
   estado=nuevoEstado;cambios.push({date:precios[0].date,estado});
   serieEstrategia.push(patrimonio);
  }
 }
 for(let indice=1;indice<precios.length;indice++){
  const anterior=precios[indice-1],actual=precios[indice];
  const factor=estado==='SPY'?actual.value/anterior.value:bonos[indice]/bonos[indice-1];
  const factorSpy=actual.value/anterior.value;
  if(!Number.isFinite(factor)||factor<=0||!Number.isFinite(factorSpy)||factorSpy<=0)return null;
  patrimonio*=factor;referencia*=factorSpy;
  if(estado==='BONO')diasBonos+=(Date.parse(actual.date)-Date.parse(anterior.date))/864e5;
  const evento=porIndice.get(indice);
  if(evento){
   const nuevoEstado=evento.tipo==='Venta'?'BONO':'SPY';
   if(nuevoEstado!==estado){
    patrimonio*=(1-costo)**2;
    if(estado==='BONO'&&nuevoEstado==='SPY')operaciones++;
    estado=nuevoEstado;cambios.push({date:actual.date,estado});
   }
  }
  serieEstrategia.push(patrimonio);serieSPY.push(referencia);
 }
 const ultimo=precios.length-1,dias=(Date.parse(precios[ultimo].date)-Date.parse(precios[0].date))/864e5;
 if(!(patrimonio>0&&referencia>0&&dias>0))return null;
 const maxCaida=serie=>{
  let maximo=serie[0],caida=0;
  for(const valor of serie){if(valor>maximo)maximo=valor;if(maximo>0)caida=Math.max(caida,(maximo-valor)/maximo);}
  return caida*100;
 };
 const relativo=patrimonio/referencia,detalle=[];let ventaAbierta=null;
 for(const cambio of cambios){if(cambio.estado==='BONO')ventaAbierta=cambio.date;else if(ventaAbierta){detalle.push({venta:ventaAbierta,compra:cambio.date});ventaAbierta=null;}}
 if(ventaAbierta)detalle.push({venta:ventaAbierta,compra:precios[ultimo].date,cierreFinal:true});
 // Ventaja compuesta de cada ciclo cerrado: letras frente a SPY en el mismo intervalo,
 // neta de los dos cambios de posición (dos costos por transición).
 const indiceFecha=new Map(precios.map((p,i)=>[p.date,i]));let factorRelativoCiclos=1;
 for(const ciclo of detalle.filter(x=>!x.cierreFinal)){
  const iv=indiceFecha.get(ciclo.venta),ic=indiceFecha.get(ciclo.compra);
  if(iv===undefined||ic===undefined||ic<=iv)continue;
  const factorBonos=bonos[ic]/bonos[iv],factorAcciones=precios[ic].value/precios[iv].value;
  if(factorBonos>0&&factorAcciones>0)factorRelativoCiclos*=(factorBonos/factorAcciones)*(1-costo)**4;
 }
 const diferencialCiclos=(factorRelativoCiclos-1)*100;
 const cagrEstrategia=(Math.pow(patrimonio,365.25/dias)-1)*100;
 const cagrSPY=(Math.pow(referencia,365.25/dias)-1)*100;
 return {diferencial:diferencialCiclos,diferencialRelativo:(relativo-1)*100,diferencialAcumulado:(patrimonio-referencia)*100,
  capitalInicialUSD:100,capitalFinalEstrategiaUSD:patrimonio*100,capitalFinalSPYUSD:referencia*100,
  deltaCagrPP:cagrEstrategia-cagrSPY,cagrEstrategia,cagrSPY,
  maxDrawdownEstrategia:maxCaida(serieEstrategia),maxDrawdownSPY:maxCaida(serieSPY),
  operaciones,diasBonos,cambios,detalle,estadoFinal:estado};
}
function spxFmtPct(valor){
 return Number.isFinite(valor)?(valor>0?'+':'')+Math.round(valor)+'%':'s/d';
}
function spxFmtPatrimonio(valor){
 if(!Number.isFinite(valor))return 's/d';
 const importe=Math.round(Math.abs(valor)).toLocaleString('en-US');
 return (valor>0?'+':valor<0?'−':'')+'$'+importe;
}
function spxFmtPct1(valor){
 return Number.isFinite(valor)?(valor>0?'+':'')+Number(valor).toFixed(1)+'%':'s/d';
}
function spxFmtCapital(valor){
 const numero=Number(valor);
 return Number.isFinite(numero)?'USD '+Math.round(Math.abs(numero)).toLocaleString('en-US'):'s/d';
}
function spxEtiquetaFueraMuestra(corte){
 const periodo=String(corte?.corte||'').slice(0,4)||'s/f',r=corte?.resultado;
 if(!r)return periodo+': s/d';
 const ciclos=Math.max(0,Math.floor(Number(r.operaciones)||0));
 if(ciclos<10)return periodo+': pendiente ('+ciclos+'/10 ciclos)';
 return periodo+': '+spxFmtPatrimonio(Number(r.diferencialAcumulado))+' ('+ciclos+' ciclos)';
}
function spxCagr(inicio,fin,fechaInicio,fechaFin){
 const a=Number(inicio),b=Number(fin),dias=(Date.parse(fechaFin)-Date.parse(fechaInicio))/864e5;
 return a>0&&b>0&&dias>0?(Math.pow(b/a,365.25/dias)-1)*100:NaN;
}
function spxRetornosAnualizados(tenor='tbill3m'){
 const dentro=r=>r&&r.date&&r.date>=SPX_RANGE.from&&r.date<=SPX_RANGE.to;
 const precios=spxPrecioBacktest().filter(dentro).sort((a,b)=>a.date.localeCompare(b.date));
 const serieActiva=valoresParametrosSPX().earningsMode==='past'?(SPX.past_series||[]):(SPX.series||[]);
 const ganancias=serieActiva.filter(r=>dentro(r)&&Number(r.eps)>0).sort((a,b)=>a.date.localeCompare(b.date));
 const mercado=spxPrepararMercado('tbill3m',precios);
 const ip=precios.length-1,ie=ganancias.length-1,ib=mercado?mercado.precios.length-1:-1;
 const p=ip>0?spxCagr(precios[0].value,precios[ip].value,precios[0].date,precios[ip].date):NaN;
 const e=ie>0?spxCagr(ganancias[0].eps,ganancias[ie].eps,ganancias[0].date,ganancias[ie].date):NaN;
 const b=ib>0?spxCagr(mercado.indiceBonos[0],mercado.indiceBonos[ib],mercado.precios[0].date,mercado.precios[ib].date):NaN;
 return {spx:p,ganancias:e,bonos:b};
}
function renderSPXCoverage(){
 const meta=SPX||{},retornos=spxRetornosAnualizados('tbill3m');
 $('spxCoverage').textContent=meta.count?meta.count.toLocaleString('en-US')+' obs. · '+SPX_RANGE.from+'—'+SPX_RANGE.to+' · anual: S&P 500 total '+spxFmtPct1(retornos.spx)+' · Gan. '+spxFmtPct1(retornos.ganancias)+' · Letra del Tesoro de Estados Unidos a 3 meses '+spxFmtPct1(retornos.bonos):'';
}
function spxEficienciaRelativa(r,mercado){
 if(!r||!mercado||mercado.precios.length<2)return NaN;
 const cambios=new Map(r.cambios.map(c=>[c.date,c.estado]));let estado='SPY',pat=1,patSpy=1,down=0,downSpy=0,n=0;
 for(let i=1;i<mercado.precios.length;i++){const a=mercado.precios[i-1],b=mercado.precios[i],cambio=cambios.get(b.date);
  const bruto=estado==='SPY'?b.value/a.value:mercado.indiceBonos[i]/mercado.indiceBonos[i-1],factor=bruto*(cambio?(1-SPX_FRICCION)**2:1),ret=factor-1,retSpy=b.value/a.value-1;
  pat*=factor;patSpy*=1+retSpy;down+=Math.min(0,ret)**2;downSpy+=Math.min(0,retSpy)**2;n++;if(cambio)estado=cambio;}
 const dias=(Date.parse(mercado.precios.at(-1).date)-Date.parse(mercado.precios[0].date))/864e5,cagr=Math.pow(pat,365.25/dias)-1,cagrSpy=Math.pow(patSpy,365.25/dias)-1;
 const anios=dias/365.25,vol=Math.sqrt(down/anios),volSpy=Math.sqrt(downSpy/anios);
 return vol>0&&volSpy>0?((cagr/vol)/(cagrSpy/volSpy)-1)*100:NaN;
}
function spxUmbralVariacion(p){return -3.4;}

function spxDesempatarCombinaciones(candidatos){
 if(!candidatos.length)return null;
 const objetivo=x=>Number.isFinite(x.diferencialAcumulado)?x.diferencialAcumulado:x.diferencial;
 const mejorDiferencial=Math.max(...candidatos.map(objetivo));
 const maximos=candidatos.filter(x=>Math.abs(objetivo(x)-mejorDiferencial)<=1e-9);
 const menosCiclos=Math.min(...maximos.map(x=>x.operaciones));
 const empatados=maximos.filter(x=>x.operaciones===menosCiclos);
 const centro={compra:empatados.reduce((s,x)=>s+x.compra,0)/empatados.length,
  venta:empatados.reduce((s,x)=>s+x.venta,0)/empatados.length};
 empatados.sort((a,b)=>(a.compra-centro.compra)**2+(a.venta-centro.venta)**2-
  ((b.compra-centro.compra)**2+(b.venta-centro.venta)**2)||a.compra-b.compra||a.venta-b.venta);
 return empatados[0];
}
function spxBuscarMejorCombinacion(serieBrecha,mercado,desde=null,hasta=null,incluirHasta=true,serieVariacion=null,umbralVariacion=null,pasoBrecha=0.1,centro=null,radio=0.5){
 let mejorDiferencial=-Infinity,candidatos=[];
 const indiceInicio=desde?serieBrecha.findIndex(e=>e.date>=desde):0;
 const inicio=desde?Math.max(0,indiceInicio<0?serieBrecha.length:indiceInicio-1):0;
 const muestra=serieBrecha.slice(inicio).filter(e=>!hasta||(incluirHasta?e.date<=hasta:e.date<hasta));
 const paso=Math.max(1,Math.round(pasoBrecha*10));
 const compraMin=centro?Math.max(0,Math.round((centro.compra-radio)*10)):0;
 const compraMax=centro?Math.min(50,Math.round((centro.compra+radio)*10)):50;
 const ventaMin=centro?Math.max(-50,Math.round((centro.venta-radio)*10)):-50;
 const ventaMax=centro?Math.min(0,Math.round((centro.venta+radio)*10)):0;
 for(let compraTick=compraMin;compraTick<=compraMax;compraTick+=paso){
  const compra=compraTick/10;
  for(let ventaTick=ventaMin;ventaTick<=ventaMax;ventaTick+=paso){
   const venta=ventaTick/10;if(venta>=compra)continue;
   const crucesBase=spxCrearSenalesCruce(muestra,compra,venta).filter(e=>(!desde||e.date>=desde)&&(!hasta||(incluirHasta?e.date<=hasta:e.date<hasta)));
   const cruces=umbralVariacion===null?crucesBase:spxFiltrarSenalesVariacion(crucesBase,serieVariacion,umbralVariacion);
   const eventos=spxVincularEventos(cruces,mercado.precios),r=spxSimularEstrategia(eventos,mercado,compra,venta);
   if(!r||!Number.isFinite(r.diferencialAcumulado))continue;
   if(r.diferencialAcumulado>mejorDiferencial+1e-9){mejorDiferencial=r.diferencialAcumulado;candidatos=[];}
   if(Math.abs(r.diferencialAcumulado-mejorDiferencial)<=1e-9)candidatos.push({...r,compra,venta});
  }
 }
 return candidatos;
}
function spxCandidatosSemanas(maximo){
 const max=Math.max(1,Math.floor(maximo||1));
 const base=[1,2,4,8,13,26,39,52,78,104,156,208,260,520,1040,1560,max];
 return [...new Set(base.filter(n=>n<=max))].sort((a,b)=>a-b);
}
function spxOptimizarConjunto(serie,mercado,desde,hasta,incluirHasta=true,maxSemanas=null,refinar=true){
 const maximo=Math.max(1,Math.min(spxMaxSemanasVariacion(),Math.floor(maxSemanas==null?spxMaxSemanasVariacion():maxSemanas)));
 const nBase=spxCandidatosSemanas(maximo),umbralesBase=[-12,-9,-7,-5,-4,-3,-2,-1,0,1,2,4],candidatos=[];
 for(const n of nBase){
  const variacion=spxSerieVariacionSemanas(n);
  for(const umbral of umbralesBase){
   const resultados=spxBuscarMejorCombinacion(serie,mercado,desde,hasta,incluirHasta,variacion,umbral,0.5);
   resultados.forEach(r=>candidatos.push({...r,rollingN:n,variationThreshold:umbral}));
  }
 }
 const mejorBase=spxDesempatarCombinaciones(candidatos);
 if(!mejorBase||!refinar)return mejorBase;
 const pasoN=Math.max(1,Math.round(Math.max(4,mejorBase.rollingN*0.08)/2));
 const nRefino=[mejorBase.rollingN-2*pasoN,mejorBase.rollingN-pasoN,mejorBase.rollingN,
                mejorBase.rollingN+pasoN,mejorBase.rollingN+2*pasoN]
  .map(n=>Math.max(1,Math.min(maximo,Math.round(n))));
 const umbralCentro=mejorBase.variationThreshold,umbralesRefino=[];
 for(let tick=-4;tick<=4;tick++)umbralesRefino.push(Math.round((umbralCentro+tick*0.25)*100)/100);
 const refinados=[];
 for(const n of [...new Set(nRefino)]){
  const variacion=spxSerieVariacionSemanas(n);
  for(const umbral of umbralesRefino){
   const resultados=spxBuscarMejorCombinacion(serie,mercado,desde,hasta,incluirHasta,variacion,umbral,0.1,
    {compra:mejorBase.compra,venta:mejorBase.venta},0.5);
   resultados.forEach(r=>refinados.push({...r,rollingN:n,variationThreshold:umbral}));
  }
 }
 return spxDesempatarCombinaciones(candidatos.concat(refinados))||mejorBase;
}
let SPX_OOS=null;
function spxValidarFueraMuestra(precios,modo='forward'){
 const cortes=['1999-12-31','2006-12-31','2013-12-31'],semanal=spxSeriePrecioSemanal();
 return cortes.map(corte=>{
  const entrenamiento=precios.filter(r=>r.date<=corte),mercadoEntrenamiento=spxPrepararMercado('tbill3m',entrenamiento);
  if(!mercadoEntrenamiento||mercadoEntrenamiento.precios.length<2)return {corte,resultado:null};
  const fechaBase=mercadoEntrenamiento.precios.at(-1).date,prueba=precios.filter(r=>r.date>=fechaBase),mercadoPrueba=spxPrepararMercado('tbill3m',prueba);
  if(!mercadoPrueba||mercadoPrueba.precios.length<2)return {corte,resultado:null};
  const inicioMuestra=precios[0].date,serie=spxPrepararEventos('tbill3m',true,modo);
  const maxSemanas=semanal.filter(r=>r.date<=corte).length-1;
  const elegido=spxOptimizarConjunto(serie,mercadoEntrenamiento,inicioMuestra,corte,false,maxSemanas,false);
  if(!elegido)return {corte,resultado:null};
  const variacion=spxSerieVariacionSemanas(elegido.rollingN);
  const seriePrueba=spxPrepararEventos('tbill3m',true,modo);
  const cruces=spxFiltrarSenalesVariacion(spxCrearSenalesCruce(seriePrueba,elegido.compra,elegido.venta).filter(e=>e.date>=fechaBase),variacion,elegido.variationThreshold);
  const eventos=spxVincularEventos(cruces,mercadoPrueba.precios);
  const resultado=spxSimularEstrategia(eventos,mercadoPrueba,elegido.compra,elegido.venta,elegido.estadoFinal);
  return {corte,resultado:resultado?{diferencial:resultado.diferencial,diferencialAcumulado:resultado.diferencialAcumulado,
   operaciones:resultado.operaciones,compra:elegido.compra,venta:elegido.venta,tenor:'tbill3m',
   rollingN:elegido.rollingN,variationThreshold:elegido.variationThreshold}:null};
 });
}
function optimizarParametrosSPX(){
 const parametros=valoresParametrosSPX(),bandaActiva=parametros.earningsMode==='past'?SPX?.past_brecha_band:SPX?.brecha_band;
 if(!SPX||!bandaActiva)return;
 limpiarOptimoSPX();
 const serieActiva=parametros.earningsMode==='past'?(SPX.past_series||[]):(SPX.series||[]);
 const inicioDisponible=serieActiva[0]?.date||'9999-12-31';
 const inicioOptimo=SPX_RANGE.from<inicioDisponible?inicioDisponible:SPX_RANGE.from;
 const precios=spxPrecioBacktest().filter(r=>r.date>=inicioOptimo&&r.date<=SPX_RANGE.to);
 const mercado=spxPrepararMercado('tbill3m',precios);
 if(!mercado){
  const nodo=$('spxEfficiency');if(nodo)nodo.innerHTML='<div><span>Óptimo</span><b>s/d</b></div><div class="eff-note">No hay datos suficientes de SPY y Letras del Tesoro a 3 meses para optimizar.</div>';return;
 }
 const serie=spxPrepararEventos('tbill3m',true,parametros.earningsMode);
 const mejor=spxOptimizarConjunto(serie,mercado,inicioOptimo,SPX_RANGE.to,true,spxMaxSemanasVariacion(),true);
 if(!mejor){
  const nodo=$('spxEfficiency');if(nodo)nodo.innerHTML='<div><span>Óptimo</span><b>s/d</b></div><div class="eff-note">No hay datos suficientes para optimizar Brecha, semanas y variación.</div>';return;
 }
 SPX_OOS=spxValidarFueraMuestra(precios,parametros.earningsMode);
 $('spxBuyThreshold').value=mejor.compra.toFixed(1);$('spxSellThreshold').value=mejor.venta.toFixed(1);
 $('spxRollingN').value=String(mejor.rollingN);$('spxSignalTenor').value='tbill3m';
 SPX_OPTIMO_APLICADO={from:inicioOptimo,to:SPX_RANGE.to,compra:mejor.compra,venta:mejor.venta,tenor:'tbill3m',
  earningsMode:parametros.earningsMode,rollingN:mejor.rollingN,variationThreshold:mejor.variationThreshold};
 actualizarLimitesSPX();actualizarEstadoOptimoSPX();marcarPreferenciaSPX();drawSPX();
}
function resizeSPX(){
 const graph=$('spxCombined'),page=$('p6');
 if(!graph||!page)return;
 if(window.innerWidth>760){
  const pageRect=page.getBoundingClientRect(),graphRect=graph.getBoundingClientRect();
  const alto=Math.max(180,Math.floor(pageRect.bottom-graphRect.top-4));
  graph.style.setProperty('height',alto+'px','important');
 }else graph.style.removeProperty('height');
 if(!graph._fullLayout||typeof Plotly==='undefined'||!Plotly.Plots)return;
 try{
  const result=Plotly.Plots.resize(graph);
  if(result&&typeof result.catch==='function')result.catch(()=>{});
 }catch(error){console.warn('No se pudo redimensionar el gráfico de Ganancias.',error);}
}

// El sonido sintetizado anterior fue retirado; se integrará una grabación real cuando el archivo original esté disponible.

let resizeFrame=0;
window.addEventListener('resize',()=>{cancelAnimationFrame(resizeFrame);resizeFrame=requestAnimationFrame(()=>{
  
  if(cmpOK&&tab===2)drawC();
  if(tab===1)render();
  if(tab===5&&BF&&!BF.err)renderBrkFinanzas();
  if(tab===6)resizeSPX();
  if(tab===8)redimensionarVolatilidad();
});});

document.querySelector('.brand').addEventListener('click',()=>window.location.reload());
// El audio arranca en silencio y en bucle al cargar la página.
// En Chrome esto permite que el guiño lo vuelva audible sin depender de un clic previo.
const sonidoGuino=new Audio('/InversionRacional/sounds/cash-register.mp3');
sonidoGuino.preload='auto';sonidoGuino.volume=0;sonidoGuino.muted=true;sonidoGuino.loop=true;sonidoGuino.load();
const VOLUMEN_FINAL_SONIDO=.18;
let sonidoGuinoEmitido=false,sonidoGuinoPreparado=false;
const preparacionSonidoGuino=(()=>{
  try{
    return Promise.resolve(sonidoGuino.play()).then(()=>{
      sonidoGuinoPreparado=true;
      return true;
    }).catch(()=>{
      sonidoGuinoPreparado=false;
      return false;
    });
  }catch(e){
    sonidoGuinoPreparado=false;
    return Promise.resolve(false);
  }
})();
function reproducirSonidoGuino(){
  if(sonidoGuinoEmitido)return Promise.resolve();
  sonidoGuinoEmitido=true;
  return new Promise(resolve=>{
    let finalizado=false,temporizador=0;
    const finalizar=()=>{
      if(finalizado)return;
      finalizado=true;
      if(temporizador)window.clearTimeout(temporizador);
      sonidoGuino.removeEventListener('ended',finalizar);
      sonidoGuino.removeEventListener('error',finalizar);
      try{sonidoGuino.pause();sonidoGuino.volume=0;sonidoGuino.muted=true;sonidoGuino.currentTime=0;}catch(e){}
      resolve();
    };
    const iniciar=()=>{
      sonidoGuino.addEventListener('ended',finalizar,{once:true});
      sonidoGuino.addEventListener('error',finalizar,{once:true});
      temporizador=window.setTimeout(finalizar,7000);
      try{
        sonidoGuino.loop=false;
        sonidoGuino.volume=VOLUMEN_FINAL_SONIDO;
        if(sonidoGuinoPreparado){
          // El audio ya está reproduciéndose en silencio. No llamar play()
          // por segunda vez: algunos navegadores vuelven a aplicar autoplay
          // y bloquean esa segunda orden aunque la pista ya esté activa.
          try{sonidoGuino.currentTime=0;}catch(e){}
          sonidoGuino.muted=false;
          const duracion=Number.isFinite(sonidoGuino.duration)&&sonidoGuino.duration>0
            ?sonidoGuino.duration*1000+350:7000;
          window.clearTimeout(temporizador);
          temporizador=window.setTimeout(finalizar,Math.min(15000,duracion));
        }else{
          // Si el navegador bloqueó incluso la preparación silenciosa, se
          // intenta una única reproducción audible sincronizada con el guiño.
          sonidoGuino.muted=false;
          Promise.resolve(sonidoGuino.play()).then(()=>{
            const duracion=Number.isFinite(sonidoGuino.duration)&&sonidoGuino.duration>0
              ?sonidoGuino.duration*1000+350:7000;
            window.clearTimeout(temporizador);
            temporizador=window.setTimeout(finalizar,Math.min(15000,duracion));
          }).catch(finalizar);
        }
      }catch(e){finalizar();}
    };
    preparacionSonidoGuino.then(iniciar,iniciar);
  });
}

const PISTAS_MUSICA=[
 {nombre:'First Snow',lufs:-15.9,url:'https://huggingface.co/datasets/SoundSafari/Public-Domain-Music/resolve/main/HoliznaCC0%20-%20First%20Snow.mp3.mp3'},
 {nombre:'Above The Clouds',lufs:-17.5,url:'https://huggingface.co/datasets/SoundSafari/Public-Domain-Music/resolve/main/John%20Bartmann%20-%20above-the-clouds-master.mp3'},
 {nombre:'Somewhere Nice',lufs:-20.7,url:'https://huggingface.co/datasets/SoundSafari/Public-Domain-Music/resolve/main/John%20Bartmann%20-%20Somewhere%20Nice.mp3'}
]; // Ambient piano/pads and acoustic guitar/keys, without marked percussion; all CC0 1.0.
const CLAVE_MUSICA='ir_musica_fondo_v2',VOLUMEN_MUSICA=.022,CRUCE_MUSICA_MS=8000,DURACION_ENTRADA_MUSICA_MS=1800,PAUSA_MUSICA_POST_ENTRADA_MS=600;
function volumenPistaMusica(pista){
 const lufs=Number(pista?.lufs);
 if(!Number.isFinite(lufs))return VOLUMEN_MUSICA;
 return Math.min(.035,Math.max(.015,VOLUMEN_MUSICA*Math.pow(10,(-18-lufs)/20)));
}
const reproductoresMusica=[new Audio(),new Audio()];
reproductoresMusica.forEach(a=>{a.preload='auto';a.volume=0;a.muted=true;});
let musicaPreferida=(()=>{try{const valor=localStorage.getItem(CLAVE_MUSICA);return valor===null?false:valor==='on';}catch(e){return false;}})();
let musicaActiva=false,musicaPreparada=false,musicaPreparando=false,musicaInicioSolicitado=false,musicaIntento=0;
let indiceMusicaActiva=0,pistaMusicaActual=null,colaMusica=[],ultimaPistaMusica=null;
let cambioMusica=false,animacionMusica=0,reintentoMusicaDesde=0;
function pintarControlMusica(){
 const boton=$('musicToggle'),texto=$('musicToggleText');if(!boton)return;
 const activa=musicaPreferida;
 boton.setAttribute('aria-pressed',activa?'true':'false');
 boton.setAttribute('aria-label',activa?'Apagar música de fondo':'Activar música de fondo');
 boton.title=activa?'Apagar música de fondo':'Activar música de fondo';
 boton.setAttribute('aria-busy',activa&&!musicaActiva?'true':'false');
 if(texto)texto.textContent=activa?'Música activada':'Música apagada';
}
function guardarPreferenciaMusica(estado){
 musicaPreferida=!!estado;
 try{localStorage.setItem(CLAVE_MUSICA,estado?'on':'off');}catch(e){}
 pintarControlMusica();
}
function siguientePistaMusica(){
 if(!colaMusica.length){
  colaMusica=PISTAS_MUSICA.filter(p=>p.nombre!==ultimaPistaMusica);
  for(let i=colaMusica.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[colaMusica[i],colaMusica[j]]=[colaMusica[j],colaMusica[i]];}
 }
 const pista=colaMusica.shift()||PISTAS_MUSICA.find(p=>p.nombre!==ultimaPistaMusica)||PISTAS_MUSICA[0];
 ultimaPistaMusica=pista.nombre;
 return pista;
}
function limpiarReproductorMusica(audio){
 audio.pause();audio.removeAttribute('src');audio.load();audio.volume=0;audio.muted=true;audio.loop=false;
}
function fundirEntradaMusica(audio){
 const intento=musicaIntento,volumen=volumenPistaMusica(pistaMusicaActual),inicio=performance.now();
 function paso(ahora){
  if(!musicaActiva||intento!==musicaIntento||audio!==reproductoresMusica[indiceMusicaActiva])return;
  const p=Math.max(0,Math.min(1,(ahora-inicio)/DURACION_ENTRADA_MUSICA_MS));
  audio.volume=Math.max(0,Math.min(1,volumen*p));
  if(p<1)animacionMusica=requestAnimationFrame(paso);
  else animacionMusica=0;
 }
 animacionMusica=requestAnimationFrame(paso);
}
function activarMusicaPreparada(entradaSuave=true){
 if(!musicaPreferida||!musicaPreparada)return;
 const audio=reproductoresMusica[indiceMusicaActiva];
 musicaPreparada=false;musicaInicioSolicitado=false;
 audio.loop=false;
 try{audio.currentTime=0;}catch(e){}
 audio.muted=false;audio.volume=0;
 musicaActiva=true;pintarControlMusica();
 if(entradaSuave)fundirEntradaMusica(audio);
 else audio.volume=volumenPistaMusica(pistaMusicaActual);
}
function prepararMusicaSilenciosa(){
 if(!musicaPreferida||musicaActiva||musicaPreparada||musicaPreparando)return;
 musicaPreparando=true;
 const intento=++musicaIntento,audio=reproductoresMusica[indiceMusicaActiva],pista=siguientePistaMusica();
 limpiarReproductorMusica(audio);
 pistaMusicaActual=pista;
 audio.preload='auto';audio.src=pista.url;audio.volume=0;audio.muted=true;audio.loop=true;audio.load();
 let promesa;
 try{promesa=audio.play();}catch(e){promesa=Promise.reject(e);}
 Promise.resolve(promesa).then(()=>{
  if(intento!==musicaIntento||!musicaPreferida)return;
  musicaPreparando=false;musicaPreparada=true;
  if(musicaInicioSolicitado)activarMusicaPreparada(true);
 }).catch(()=>{
  if(intento!==musicaIntento)return;
  musicaPreparando=false;musicaPreparada=false;
  limpiarReproductorMusica(audio);
 });
}
function desbloquearMusicaLectura(event){
 if(!event.isTrusted||!musicaPreferida||musicaActiva||musicaPreparada||musicaPreparando)return;
 prepararMusicaSilenciosa();
}
window.addEventListener('pointerdown',desbloquearMusicaLectura,{capture:true,passive:true});
window.addEventListener('touchstart',desbloquearMusicaLectura,{capture:true,passive:true});
window.addEventListener('keydown',desbloquearMusicaLectura,true);
function iniciarMusica(guardar=true,entradaSuave=true){
 if(guardar)guardarPreferenciaMusica(true);
 if(!musicaPreferida||musicaActiva)return;
 musicaInicioSolicitado=true;
 if(musicaPreparada){activarMusicaPreparada(entradaSuave);return;}
 prepararMusicaSilenciosa();
}
function fundirMusica(duracion=CRUCE_MUSICA_MS,forzado=false){
 if(!musicaActiva||cambioMusica||(!forzado&&Date.now()<reintentoMusicaDesde))return;
 cambioMusica=true;
 const intento=musicaIntento,indiceNuevo=1-indiceMusicaActiva,anterior=reproductoresMusica[indiceMusicaActiva],siguiente=reproductoresMusica[indiceNuevo],pista=siguientePistaMusica();
 const volumenAnterior=volumenPistaMusica(pistaMusicaActual),volumenSiguiente=volumenPistaMusica(pista);
 limpiarReproductorMusica(siguiente);
 siguiente.preload='auto';siguiente.src=pista.url;siguiente.volume=0;siguiente.muted=false;siguiente.loop=false;siguiente.load();
 let promesa;
 try{promesa=siguiente.play();}catch(e){promesa=Promise.reject(e);}
 Promise.resolve(promesa).then(()=>{
  if(intento!==musicaIntento)return;
  if(!musicaActiva){limpiarReproductorMusica(siguiente);cambioMusica=false;return;}
  const inicio=performance.now();
  function paso(ahora){
   if(intento!==musicaIntento)return;
   if(!musicaActiva){limpiarReproductorMusica(siguiente);cambioMusica=false;return;}
   const p=Math.max(0,Math.min(1,(ahora-inicio)/duracion));
   anterior.volume=Math.max(0,Math.min(1,volumenAnterior*(1-p)));
   siguiente.volume=Math.max(0,Math.min(1,volumenSiguiente*p));
   if(p<1){animacionMusica=requestAnimationFrame(paso);return;}
   limpiarReproductorMusica(anterior);
   indiceMusicaActiva=indiceNuevo;pistaMusicaActual=pista;cambioMusica=false;reintentoMusicaDesde=0;pintarControlMusica();
  }
  animacionMusica=requestAnimationFrame(paso);
 }).catch(()=>{
  if(intento!==musicaIntento)return;
  limpiarReproductorMusica(siguiente);cambioMusica=false;reintentoMusicaDesde=Date.now()+5000;
 });
}
function detenerMusica(guardar=true){
 if(guardar)guardarPreferenciaMusica(false);
 musicaIntento++;musicaActiva=false;musicaPreparada=false;musicaPreparando=false;musicaInicioSolicitado=false;cambioMusica=false;
 if(animacionMusica)cancelAnimationFrame(animacionMusica);
 animacionMusica=0;
 reproductoresMusica.forEach(limpiarReproductorMusica);
 indiceMusicaActiva=0;pistaMusicaActual=null;pintarControlMusica();
}
reproductoresMusica.forEach((audio,indice)=>{
 audio.addEventListener('timeupdate',()=>{
  if(indice!==indiceMusicaActiva||!musicaActiva||cambioMusica||!Number.isFinite(audio.duration))return;
  if(audio.duration-audio.currentTime<=CRUCE_MUSICA_MS/1000+.5)fundirMusica();
 });
 audio.addEventListener('ended',()=>{
  if(indice===indiceMusicaActiva&&musicaActiva&&!cambioMusica)fundirMusica(CRUCE_MUSICA_MS,true);
 });
 audio.addEventListener('error',()=>{
  if(indice===indiceMusicaActiva&&musicaActiva&&!cambioMusica)detenerMusica(false);
 });
});
const botonMusica=$('musicToggle');
if(botonMusica)botonMusica.addEventListener('click',()=>{
 if(musicaPreferida)detenerMusica(true);
 else iniciarMusica(true,true);
});
function iniciarMusicaPreferida(){if(musicaPreferida)iniciarMusica(false,true);}
pintarControlMusica();
prepararMusicaSilenciosa();

const DURACION_CUADRO_GUINO_MS=90,PAUSA_FIN_GUINO_MS=120;
function animarRetratoIngreso(){
  const guino=document.getElementById('finGuino');
  const retrato=document.getElementById('finSplashPortrait');
  const movimientoReducido=!!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if(retrato&&!movimientoReducido)retrato.classList.add('is-winking');
  // El efecto sonoro pertenece al ingreso, no a la animación visual: también
  // debe ejecutarse si falta el SVG o el usuario prefiere movimiento reducido.
  const sonido=reproducirSonidoGuino();
  if(!guino||!retrato||movimientoReducido)return sonido;
  const animacion=new Promise(resolve=>{
    let k=0;
    const paso=()=>{
      if(k===5){guino.setAttribute('visibility','hidden');retrato.classList.remove('is-winking');resolve();return;}
      guino.setAttribute('viewBox',(k*48)+' 0 48 84');
      guino.setAttribute('visibility','visible');
      k++;window.setTimeout(paso,DURACION_CUADRO_GUINO_MS);
    };
    paso();
  });
  return Promise.all([sonido,animacion]);
}
function cerrarBienvenida(){
  if(finSplashCerrado)return;
  finSplashCerrado=true;
  if(finSplashFrame)cancelAnimationFrame(finSplashFrame);
  finSplashPausado=true;
  pintarCuentaInicio();
  if(finSplash){
    finSplash.classList.add('is-finishing');
    finSplash.classList.add('is-entering');
  }
  const estado=document.getElementById('finSplashStatus');
  if(estado)estado.textContent='Reproduciendo sonido de entrada…';
  const pausa=document.getElementById('finSplashPause');
  const controles=pausa?.parentElement;
  if(controles){
    const alto=controles.getBoundingClientRect().height;
    if(Number.isFinite(alto)&&alto>0){
      controles.style.setProperty('height',alto+'px');
      controles.style.setProperty('min-height',alto+'px');
    }
  }
  if(pausa){
    pausa.disabled=true;
    pausa.hidden=true;
    pausa.style.setProperty('display','none','important');
  }
  // El sonido se inicia dentro de animarRetratoIngreso, en el mismo evento
  // que activa el primer cuadro del guiño; no queda pendiente tras cerrar.
  sonidoGuinoEmitido=false;
  const animacionRetrato=animarRetratoIngreso();
  Promise.all([animacionRetrato]).then(()=>{
    window.setTimeout(iniciarMusicaPreferida,PAUSA_MUSICA_POST_ENTRADA_MS);
    const completarIngreso=()=>{
      const nav=document.querySelector('.nav'),paginas=document.querySelector('.pages');
      if(nav)nav.removeAttribute('inert');
      if(paginas)paginas.removeAttribute('inert');
      const app=document.getElementById('w');
      if(app)app.classList.remove('app-preparing');
      if(tab===1&&vistaConsolidado==='macro'&&!sectorDrill&&!industryDrill){
        if(consolidadoAutoTimer)window.clearTimeout(consolidadoAutoTimer);
        consolidadoAutoTimer=window.setTimeout(()=>{
          consolidadoAutoTimer=0;
          if(tab===1&&vistaConsolidado==='macro'&&!sectorDrill&&!industryDrill)seleccionarNivelConsolidado('sector');
        },7000);
      }
      
      const pestanaActiva=document.querySelector('.nav [aria-selected="true"]');
      if(pestanaActiva)pestanaActiva.focus({preventScroll:true});
      if(finSplash)finSplash.classList.add('is-hidden');
      window.setTimeout(()=>{if(finSplash&&finSplash.parentNode)finSplash.remove();finSplash=null;},430);
    };
    // Misma pausa final para ingreso manual y vencimiento automático; después comienza el fundido del splash.
    window.setTimeout(completarIngreso,PAUSA_FIN_GUINO_MS);
  });
}
function avanzarCuentaInicio(ahora){
 if(finSplashCerrado||finSplashPausado||!finSplashListo)return;
 if(finSplashUltimoTick)finSplashRestante-=Math.min(250,ahora-finSplashUltimoTick);
 finSplashUltimoTick=ahora;
 if(finSplashRestante<=0){finSplashRestante=0;pintarCuentaInicio();cerrarBienvenida();return;}
 pintarCuentaInicio();
 finSplashFrame=requestAnimationFrame(avanzarCuentaInicio);
}
function iniciarCuentaInicio(){
 if(!finSplashListo||finSplashPausado||finSplashCerrado)return;
 if(finSplashFrame)cancelAnimationFrame(finSplashFrame);
 finSplashUltimoTick=0;
 finSplashFrame=requestAnimationFrame(avanzarCuentaInicio);
}
finSplashAppInicializada=true;
if(entradaDirectaPrivados){
  finSplashCerrado=true;
  finSplashPausado=true;
  if(finSplash&&finSplash.parentNode)finSplash.remove();
  finSplash=null;
}else{
  pintarCuentaInicio();
  if(!finSplashPausado)window.setTimeout(iniciarCuentaInicio,180);
}
function actualizarAntiguedad(){
  document.querySelectorAll('.data-age[data-date]').forEach(el=>{
    const dias=diasDesdeFecha(el.dataset.date);
    if(dias===null)return;
    const umbral=Number(el.dataset.threshold||0);
    el.textContent='· '+dias+' d';
    el.classList.toggle('w',!!umbral&&dias>umbral);
  });
}
actualizarAntiguedad();
if(typeof Plotly==='undefined'){
  const aviso='<div class="w">No se pudo cargar Plotly (requiere acceso a cdn.plot.ly). Los gráficos no están disponibles en esta sesión.</div>';
  for(const id of ['g2','g3','cch','brkFlow','spxCombined']){
    const contenedor=$(id);if(contenedor)contenedor.innerHTML=aviso;
  }
  $('st').textContent='Los datos están cargados; falta la biblioteca de gráficos. Recargá la página para reintentar.';
  sync();marcarPreset(presetActivo,false);
  if(entradaDirectaPrivados){
    const nav=document.querySelector('.nav'),paginas=document.querySelector('.pages'),app=document.getElementById('w');
    if(nav)nav.removeAttribute('inert');
    if(paginas)paginas.removeAttribute('inert');
    if(app)app.classList.remove('app-preparing');
  }
  return;
}
sync();marcarPreset(presetActivo,false);show(rutaNumero(),false);
if(entradaDirectaPrivados){
  const nav=document.querySelector('.nav'),paginas=document.querySelector('.pages'),app=document.getElementById('w');
  if(nav)nav.removeAttribute('inert');
  if(paginas)paginas.removeAttribute('inert');
  if(app)app.classList.remove('app-preparing');
  iniciarMusicaPreferida();
}
})();
</script>
'''


CACHE_DATOS = os.path.join("docs", "ultima_publicacion.json")

def _inner_html(nodo):
    from lxml import etree
    partes = [escape(nodo.text or "")]
    for hijo in nodo:
        partes.append(etree.tostring(hijo, encoding="unicode", method="html"))
        if hijo.tail:
            partes.append(escape(hijo.tail))
    return "".join(partes)

def _contenido_despues_del_titulo(nodo):
    from lxml import etree
    partes = []
    titulo = nodo.find("h4")
    if nodo.text:
        partes.append(escape(nodo.text))
    for hijo in nodo:
        if hijo is not titulo:
            partes.append(etree.tostring(hijo, encoding="unicode", method="html"))
        if hijo.tail:
            partes.append(escape(hijo.tail))
    return "".join(partes)

def extraer_cache_pagina(ruta="docs/index.html"):
    if not os.path.exists(ruta):
        raise RuntimeError("No existe una página publicada desde la cual iniciar el caché de datos.")

    # La versión externa tiene prioridad; el parser HTML queda como recuperación de páginas legacy.
    directorio = os.path.dirname(ruta) or "."
    cache_externo = os.path.join(directorio, "ultima_publicacion.json")
    if os.path.abspath(cache_externo) != os.path.abspath(ruta) and os.path.isfile(cache_externo):
        with open(cache_externo, encoding="utf-8") as archivo:
            payload = json.load(archivo)
        requeridas = (
            "D", "meta", "PX", "BRK_FIN", "fechas", "criterios",
            "salvedades", "comparativa", "subs", "titulo_privados",
        )
        if payload.get("schema") != 1 or not all(clave in payload for clave in requeridas):
            raise RuntimeError("El payload externo publicado no tiene un esquema de caché válido.")
        if not isinstance(payload["D"], dict) or not all(clave in payload["D"] for clave in ("t", "s", "q", "b")):
            raise RuntimeError("El payload externo publicado no contiene una cartera válida.")
        if len(payload["D"]["t"]) != len(payload["D"]["s"]):
            raise RuntimeError("El payload externo publicado tiene series de cartera desalineadas.")
        if not isinstance(payload["meta"], dict) or not isinstance(payload["PX"], dict) or not isinstance(payload["BRK_FIN"], dict):
            raise RuntimeError("El payload externo publicado contiene metadatos incompletos.")
        return payload

    with open(ruta, encoding="utf-8") as archivo:
        fuente = archivo.read()
    decodificador = json.JSONDecoder()

    def objeto(nombre, marcador, siguiente):
        inicio = fuente.find(marcador)
        if inicio < 0:
            raise RuntimeError(f"No se encontró el bloque {nombre} en la página publicada.")
        inicio += len(marcador)
        valor, fin = decodificador.raw_decode(fuente[inicio:])
        resto = fuente[inicio + fin:].lstrip()
        if not resto.startswith(siguiente):
            raise RuntimeError(f"El bloque {nombre} de la página no tiene el cierre esperado.")
        return valor

    D = objeto("D", "const D=", ",M=")
    meta = objeto("M", ",M=", ",PX=")
    PX = objeto("PX", ",PX=", ",BF=")
    tiene_spx = ",SPX=" in fuente
    BRK_FIN = objeto("BF", ",BF=", ",SPX=" if tiene_spx else ",$=")
    if tiene_spx:
        inicio_spx = fuente.find(",SPX=")
        marcadores_spx = (",AYUDA_FUENTES=", ",CITAS_BUFFETT=", ",$=")
        cierres_spx = [(fuente.find(marcador, inicio_spx + len(",SPX=")), marcador)
                       for marcador in marcadores_spx]
        cierres_spx = [(posicion, marcador) for posicion, marcador in cierres_spx if posicion >= 0]
        siguiente_spx = min(cierres_spx, key=lambda item: item[0])[1] if cierres_spx else ",$="
        SPX = objeto("SPX", ",SPX=", siguiente_spx)
    else:
        SPX = {}
    if not isinstance(D, dict) or not all(k in D for k in ("t", "s", "q", "b")):
        raise RuntimeError("La página publicada no contiene una cartera válida.")
    if not isinstance(meta, dict) or not isinstance(PX, dict) or not isinstance(BRK_FIN, dict):
        raise RuntimeError("La página publicada tiene datos embebidos incompletos.")

    from lxml import html as lxml_html
    doc = lxml_html.fromstring(fuente)
    nodos_p3 = doc.xpath('//*[@id=$vista]', vista="p3")
    p3 = nodos_p3[0] if nodos_p3 else None
    p4 = doc.get_element_by_id("p4")

    if p3 is not None:
        bloques = p3.xpath('.//div[contains(concat(" ", normalize-space(@class), " "), " mt ")]')

        def bloque_numero(numero):
            # Admite títulos actuales con cero inicial (02) y la estructura previa sin él (2).
            for nodo in bloques:
                titulos = nodo.xpath("./h4")
                if not titulos:
                    continue
                m = re.match(r"\s*0*(\d+)\s*[·.-]", titulos[0].text_content())
                if m and int(m.group(1)) == numero:
                    return nodo
            return None

        def bloque(prefijo):
            for nodo in bloques:
                titulos = nodo.xpath("./h4")
                if titulos and titulos[0].text_content().strip().startswith(prefijo):
                    return nodo
            raise RuntimeError(f"No se encontró en la página publicada la sección «{prefijo}».")

        bloque_fuentes = bloque_numero(2) or bloque("2 · Fuentes y fechas")
        tabla_fechas = bloque_fuentes.xpath("./table")
        if not tabla_fechas:
            raise RuntimeError("La página publicada no contiene la tabla de fechas.")

        # Estructura histórica: 03 = comparativa; 04 = GPA forward y controles.
        bloque_comparativa = bloque_numero(3)
        bloque_controles = bloque_numero(4)
        if bloque_comparativa is not None and bloque_controles is not None:
            from lxml import etree
            listas_control = bloque_controles.xpath("./ul")
            if len(listas_control) < 2:
                raise RuntimeError("La metodología publicada no contiene los dos bloques de criterios y salvedades.")
            criterios = etree.tostring(listas_control[0], encoding="unicode", method="html")
            salvedades = etree.tostring(listas_control[1], encoding="unicode", method="html")
            comparativa = _contenido_despues_del_titulo(bloque_comparativa)
        else:
            # Compatibilidad con páginas anteriores que separaban criterios y comparativa.
            criterios = _contenido_despues_del_titulo(bloque("3 · Criterios de cálculo"))
            salvedades = _contenido_despues_del_titulo(bloque("4 · Controles y salvedades"))
            comparativa = _contenido_despues_del_titulo(bloque("5 · Comparativa cuantitativa"))
        fechas = _inner_html(tabla_fechas[0])
    else:
        # La versión actual eliminó la pestaña Metodología y trasladó las fuentes a la ayuda contextual.
        ayuda_fuentes = objeto("AYUDA_FUENTES", ",AYUDA_FUENTES=", ",CITAS_BUFFETT=")
        if not isinstance(ayuda_fuentes, dict) or not ayuda_fuentes:
            raise RuntimeError("La página publicada no contiene las fuentes de la ayuda contextual.")
        from lxml import etree
        tabla = etree.Element("table")
        for nombre, datos in ayuda_fuentes.items():
            datos = datos if isinstance(datos, dict) else {}
            fila = etree.SubElement(tabla, "tr")
            nombre_celda = etree.SubElement(fila, "td")
            url = datos.get("url")
            if url:
                enlace = etree.SubElement(nombre_celda, "a", href=str(url))
                enlace.text = str(nombre)
            else:
                nombre_celda.text = str(nombre)
            etree.SubElement(fila, "td").text = str(datos.get("fecha") or "s/d")
            etree.SubElement(fila, "td").text = str(datos.get("detalle") or "")
        fechas = _inner_html(tabla)
        # Estos campos se conservan por compatibilidad del esquema del caché;
        # la interfaz actual muestra las premisas en cada ayuda contextual.
        criterios = metodologia_criterios()
        salvedades = metodologia_salvedades()
        comparativa = metodologia_comparativa()

    directorio = p4.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " sb ")]')
    titulos_privados = p4.xpath('.//*[@id="privadosTitle"]')
    if not directorio or not titulos_privados:
        raise RuntimeError("La página publicada no contiene el directorio de subsidiarias.")
    return {
        "schema": 1, "D": D, "meta": meta, "PX": PX, "BRK_FIN": BRK_FIN, "SPX": SPX,
        "fechas": fechas, "criterios": criterios,
        "salvedades": salvedades, "comparativa": comparativa,
        "subs": _inner_html(directorio[0]),
        "titulo_privados": titulos_privados[0].text_content().strip(),
    }

def guardar_cache(payload):
    os.makedirs(os.path.dirname(CACHE_DATOS), exist_ok=True)
    temporal = CACHE_DATOS + ".tmp"
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(payload, archivo, ensure_ascii=False, separators=(",", ":"))
    os.replace(temporal, CACHE_DATOS)

def leer_cache():
    if os.path.exists(CACHE_DATOS):
        with open(CACHE_DATOS, encoding="utf-8") as archivo:
            payload = json.load(archivo)
        if payload.get("schema") != 1 or not all(k in payload for k in (
            "D", "meta", "PX", "BRK_FIN", "fechas", "criterios", "salvedades", "comparativa", "subs", "titulo_privados"
        )):
            raise RuntimeError("El caché de datos existe pero su estructura no es válida; no se sobrescribió.")
        return payload
    payload = extraer_cache_pagina()
    guardar_cache(payload)
    return payload

SP500_CSV = os.path.join("data", "sp500_forward_eps_full.csv")
SP500_CHECKS = os.path.join("data", "sp500_dias_chequeados.csv")
SP500_BASE_URL = "https://advantage.factset.com/hubfs/Website/Resources%20Section/Research%20Desk/Earnings%20Insight/EarningsInsight_{}.pdf"
SP500_COLUMNS = [
    "fecha", "sp500_price", "forward_pe", "sp500_fwd_eps", "target_price_12m",
    "ret_12m_price_pct", "g_cy0", "g_cy1", "price_source", "target_source",
    "target_return_gap_pp", "deep_parse", "url",
]
SP500_MESES = "January|February|March|April|May|June|July|August|September|October|November|December"
SP500_NUM = r"[\d,]+(?:\.\d+)?"

SP500_FORWARD_PE_CSV = os.path.join("data", "sp500_forward_pe_lseg.csv")
SP500_PRICE_CSV = os.path.join("data", "sp500_price_monthly.csv")
SP500_PRICE_DAILY_CSV = os.path.join("data", "sp500_price_daily.csv")
SP500_SHILLER_EARNINGS_CSV = os.path.join("data", "sp500_shiller_earnings.csv")
SHILLER_SOURCE_PAGE = "https://shillerdata.com/"
SP500_DIVIDENDOS_CSV = os.path.join("data", "sp500_dividendos_shiller_1979_1992.csv")
SP500_PRICE_MIN_DATE = "1979-01-01"
SP500_UST10Y_CSV = os.path.join("data", "sp500_ust10y.csv")
SP500_UST_SERIES = {"ust1y_pct": "DGS1", "ust5y_pct": "DGS5", "ust10y_pct": "DGS10", "tbill3m_pct": "DTB3"}
SP500_UST_MIN_DATES = {"DGS1": "1979-01-02", "DGS5": "1979-01-02", "DGS10": "1979-01-02", "DTB3": "1954-01-04"}
SP500_FORWARD_CURVE_CSV = os.path.join("data", "sp500_treasury_forward_curve.csv")
SP500_FORWARD_CURVE_URL = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
SP500_FORWARD_CURVE_SOURCE = "U.S. Treasury · curva par diaria; forwards 1Y–2Y, 1Y–6Y y 1Y–11Y derivados por bootstrap semestral e interpolación lineal"
SP500_TREASURY_TENORS = {
    0.5: "BC_6MONTH", 1.0: "BC_1YEAR", 2.0: "BC_2YEAR", 3.0: "BC_3YEAR",
    5.0: "BC_5YEAR", 7.0: "BC_7YEAR", 10.0: "BC_10YEAR",
    20.0: "BC_20YEAR", 30.0: "BC_30YEAR",
}
SP500_FECHA_FED = "https://www.federalreserve.gov/publications/{}-{}-financial-stability-report-accessibility-tables.htm"

# Base histórica consolidada de Ganancias y backfill diario de FactSet.
SP500_YARDENI_CSV = os.path.join("data", "sp500_forward_eps_yardeni_1979_1989_samples.csv")
SP500_PRE_FACTSET_CSV = os.path.join("data", "sp500_forward_eps_pre_factset_1988_2017.csv")
SP500_LSEG_EXTENDIDO_CSV = os.path.join("data", "sp500_forward_eps_lseg_1990_2026.csv")
SP500_HISTORICO_CSV = os.path.join("data", "sp500_forward_eps_integrado.csv")
SP500_AUDITORIA_PUBLICA_CSV = os.path.join("docs", "ganancias_sp500_auditoria.csv")
SP500_BACKFILL_CHECKS = os.path.join("data", "sp500_factset_backfill_checks.csv")
SP500_BACKFILL_STATE = os.path.join("data", "sp500_factset_backfill_state.json")
SP500_BACKFILL_MIN_DATE = "2007-01-01"
SP500_BACKFILL_PARSER_VERSION = "v1"
SP500_DAILY_PARSER_VERSION = "v9"
SP500_DAILY_SCAN_DAYS = 42
SP500_DAILY_RETRY_404_DAYS = 7
SP500_DAILY_ALWAYS_RETRY_404_DAYS = 3
SP500_BACKFILL_REQUEST_DELAY_SECONDS = 1.0
SP500_BACKFILL_RETRY_COOLDOWN_HOURS = 18


def exportar_auditoria_ganancias_sp500(datos, destino=None):
    """Publica todas las observaciones auditables con unidades y metadatos explícitos."""
    columnas = [
        "fecha", "fecha_informe", "precio_indice", "ganancia_esperada_12m", "pg_futura",
        "fecha_tasa_ust1y", "fecha_tasa_ust5y", "fecha_tasa_ust10y", "rendimiento_ganancias_pct",
        "ust1y_pct", "ust5y_pct", "ust10y_pct", "brecha_ust1y_pp", "brecha_ust5y_pp", "brecha_ust10y_pp", "brecha_pp",
        "fuente", "definicion", "frecuencia", "calidad", "tipo_dato", "rol", "url",
    ]
    if datos is None or datos.empty:
        return 0
    if "fecha_informe" not in datos.columns and "fecha" in datos.columns:
        datos = datos.copy()
        datos["fecha_informe"] = datos["fecha"]
    datos = datos.copy()
    for opcional in ("fecha_tasa_ust1y", "fecha_tasa_ust5y", "fecha_tasa_ust10y", "rendimiento_ganancias_pct",
                     "ust1y_pct", "ust5y_pct", "ust10y_pct", "brecha_ust1y_pp", "brecha_ust5y_pp", "brecha_ust10y_pp", "brecha_pp"):
        if opcional not in datos.columns:
            datos[opcional] = np.nan
    faltantes = set(columnas).difference(datos.columns)
    if faltantes:
        raise ValueError("El histórico de auditoría no contiene las columnas: " + ", ".join(sorted(faltantes)))

    salida = datos.loc[:, columnas].copy()
    unidades = (
        ("precio_indice", "unidad_precio_indice", "puntos de índice"),
        ("ganancia_esperada_12m", "unidad_ganancia_esperada_12m", "USD por unidad del índice"),
        ("pg_futura", "unidad_pg_futura", "razón adimensional"),
        ("rendimiento_ganancias_pct", "unidad_rendimiento_ganancias_pct", "% anual implícito"),
        ("ust1y_pct", "unidad_ust1y_pct", "% anual"),
        ("ust5y_pct", "unidad_ust5y_pct", "% anual"),
        ("ust10y_pct", "unidad_ust10y_pct", "% anual"),
        ("brecha_ust1y_pp", "unidad_brecha_ust1y_pp", "puntos porcentuales"),
        ("brecha_ust5y_pp", "unidad_brecha_ust5y_pp", "puntos porcentuales"),
        ("brecha_ust10y_pp", "unidad_brecha_ust10y_pp", "puntos porcentuales"),
        ("brecha_pp", "unidad_brecha_pp", "puntos porcentuales"),
    )
    for columna, unidad, valor in unidades:
        salida.insert(salida.columns.get_loc(columna), unidad, valor)
    destino = destino or SP500_AUDITORIA_PUBLICA_CSV
    os.makedirs(os.path.dirname(destino) or ".", exist_ok=True)
    temporal = destino + ".tmp"
    salida.to_csv(temporal, index=False, sep=";", encoding="utf-8-sig")
    os.replace(temporal, destino)
    return len(salida)


def generar_exportacion_auditoria_ganancias_sp500():
    if not os.path.isfile(SP500_HISTORICO_CSV):
        raise RuntimeError("No existe el histórico canónico de Ganancias para publicar su exportación.")
    datos = pd.read_csv(SP500_HISTORICO_CSV)
    cantidad = exportar_auditoria_ganancias_sp500(datos)
    if cantidad <= 0:
        raise RuntimeError("El histórico canónico de Ganancias está vacío; se canceló la publicación del CSV.")
    return cantidad


def actualizar_series_valoracion_sp500():
    """Actualiza el P/E previsto LSEG/IBES y el índice de precio mensual S&P 500 (^GSPC)."""
    errores = []
    os.makedirs("data", exist_ok=True)
    candidatos = sorted(
        ((anio, mes, nombre) for anio in (AHORA.year, AHORA.year - 1, AHORA.year - 2)
         for mes, nombre in ((11, "november"), (5, "may"))
         if (anio, mes) <= (AHORA.year, AHORA.month)),
        reverse=True,
    )
    actualizada_pe = False
    sesion = requests.Session()
    sesion.headers.update({"User-Agent": UA})
    for anio, mes, nombre in candidatos:
        try:
            respuesta = sesion.get(SP500_FECHA_FED.format(anio, nombre), timeout=(8, 30))
            if respuesta.status_code != 200 or not respuesta.content:
                continue
            for tabla in pd.read_html(io.StringIO(respuesta.text)):
                if isinstance(tabla.columns, pd.MultiIndex):
                    tabla.columns = [" ".join(str(p) for p in columna if str(p) != "nan") for columna in tabla.columns]
                columnas = list(tabla.columns)
                fecha_col = next((c for c in columnas if nk(c).startswith("date")), None)
                pe_col = next((c for c in columnas if "forwardpricetoearningsratio" in nk(c)), None)
                if fecha_col is None or pe_col is None:
                    continue
                datos = pd.DataFrame({
                    "fecha": pd.to_datetime(tabla[fecha_col], errors="coerce"),
                    "forward_pe": pd.to_numeric(tabla[pe_col], errors="coerce"),
                }).dropna()
                datos = datos[(datos["forward_pe"] > 0) & (datos["fecha"].dt.year >= 1990)]
                if len(datos) < 300 or datos["fecha"].min() > pd.Timestamp("1991-01-01"):
                    continue
                datos["fecha"] = datos["fecha"].dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")
                datos["fuente"] = "LSEG/IBES · Reserva Federal"
                datos = datos.drop_duplicates("fecha", keep="last").sort_values("fecha")
                temporal = SP500_FORWARD_PE_CSV + ".tmp"
                datos.to_csv(temporal, index=False)
                os.replace(temporal, SP500_FORWARD_PE_CSV)
                actualizada_pe = True
                break
            if actualizada_pe:
                break
        except Exception as exc:
            errores.append(f"Fed/LSEG: {type(exc).__name__}: {str(exc)[:120]}")
    if not actualizada_pe and not os.path.isfile(SP500_FORWARD_PE_CSV):
        errores.append("No se pudo actualizar la serie mensual LSEG/IBES de la Fed.")

    # ^GSPC mide el índice de precio: excluye dividendos y reinversión de distribuciones.
    try:
        yf = _yf()
        historico = yf.Ticker("^GSPC").history(
            period="max", interval="1d", auto_adjust=False, actions=False
        )
        if historico.empty or "Close" not in historico:
            raise RuntimeError("Yahoo no devolvió cierres diarios de ^GSPC.")
        fechas = pd.to_datetime(historico.index)
        if getattr(fechas, "tz", None) is not None:
            fechas = fechas.tz_localize(None)
        # El endpoint mensual de Yahoo empieza en 1990; reconstruimos el cierre
        # mensual tomando el último cierre negociado real de cada mes desde el daily.
        diario = pd.DataFrame({
            "fecha": fechas,
            "precio": pd.to_numeric(historico["Close"], errors="coerce").to_numpy(),
        }).dropna()
        diario = diario[(diario["precio"] > 0) & (diario["fecha"] >= pd.Timestamp(SP500_PRICE_MIN_DATE))]
        diario = diario.sort_values("fecha")
        diario_export = diario.assign(fecha=diario["fecha"].dt.strftime("%Y-%m-%d"), fuente="S&P 500 Price Index · Yahoo Finance (^GSPC)")
        diario_export[["fecha", "precio", "fuente"]].to_csv(SP500_PRICE_DAILY_CSV + ".tmp", index=False)
        os.replace(SP500_PRICE_DAILY_CSV + ".tmp", SP500_PRICE_DAILY_CSV)
        diario["mes"] = diario["fecha"].dt.to_period("M")
        precio = diario.groupby("mes", sort=True, as_index=False).tail(1).copy()
        precio["fecha_cierre"] = precio["fecha"].dt.strftime("%Y-%m-%d")
        precio["fecha"] = precio["mes"].dt.to_timestamp()
        ultimo_mes_completo = pd.Timestamp(AHORA.date()).to_period("M") - 1
        precio = precio[precio["mes"] <= ultimo_mes_completo]
        precio = precio[["fecha", "fecha_cierre", "precio"]].sort_values("fecha").reset_index(drop=True)
        precio["fecha"] = precio["fecha"].dt.strftime("%Y-%m-%d")
        precio["fuente"] = "S&P 500 Price Index · Yahoo Finance (^GSPC)"
        precio = precio.drop_duplicates("fecha", keep="last").sort_values("fecha")
        if len(precio) < 560 or pd.to_datetime(precio["fecha"]).min() > pd.Timestamp(SP500_PRICE_MIN_DATE):
            raise RuntimeError("El histórico diario de ^GSPC no permite construir cierres mensuales desde enero de 1979 (mínimo 560 meses).")
        temporal = SP500_PRICE_CSV + ".tmp"
        precio.to_csv(temporal, index=False)
        os.replace(temporal, SP500_PRICE_CSV)
    except Exception as exc:
        errores.append(f"Yahoo ^GSPC: {type(exc).__name__}: {str(exc)[:140]}")
        if not os.path.isfile(SP500_PRICE_CSV):
            errores.append("No se pudo obtener el histórico mensual de precio del S&P 500 (^GSPC).")
    return "; ".join(errores) or None



def _derivar_forward_tesoro(curva):
    """Deriva forwards BEY desde tasas par oficiales con bootstrap semestral transparente."""
    puntos = []
    for tenor, columna in SP500_TREASURY_TENORS.items():
        valor = pd.to_numeric(pd.Series([curva.get(columna)]), errors="coerce").iloc[0]
        if pd.notna(valor) and np.isfinite(valor):
            puntos.append((float(tenor), float(valor) / 100.0))
    disponibles = {tenor for tenor, _ in puntos}
    if not {0.5, 1.0, 2.0, 5.0, 10.0, 20.0}.issubset(disponibles):
        raise ValueError("La curva del Tesoro no contiene 6M, 1Y, 2Y, 5Y, 10Y y 20Y.")
    puntos.sort()
    tenores = np.asarray([p[0] for p in puntos], dtype=float)
    tasas_par = np.asarray([p[1] for p in puntos], dtype=float)
    vencimientos = np.arange(0.5, 11.0 + 0.25, 0.5)
    cupones = np.interp(vencimientos, tenores, tasas_par) / 2.0
    descuentos = []
    suma_descuentos = 0.0
    for cupon in cupones:
        factor = (1.0 - cupon * suma_descuentos) / (1.0 + cupon)
        if not np.isfinite(factor) or factor <= 0:
            raise ValueError("La curva par del Tesoro produjo factores de descuento inválidos.")
        descuentos.append(float(factor))
        suma_descuentos += float(factor)

    # BEY: tasa nominal anual con capitalización semestral.
    df_1y, df_2y, df_11y = descuentos[1], descuentos[3], descuentos[21]
    df_6y = descuentos[11]
    forward_1y = 2.0 * ((df_1y / df_2y) ** 0.5 - 1.0) * 100.0
    # UST5Y dentro de un año: rendimiento a cinco años entre t=1 y t=6.
    forward_5y = 2.0 * ((df_1y / df_6y) ** (1.0 / 10.0) - 1.0) * 100.0
    forward_10y = 2.0 * ((df_1y / df_11y) ** (1.0 / 20.0) - 1.0) * 100.0
    if not all(np.isfinite(v) for v in (forward_1y, forward_5y, forward_10y)):
        raise ValueError("No se pudieron derivar forwards finitos desde la curva par del Tesoro.")
    return float(forward_1y), float(forward_5y), float(forward_10y)


def _leer_curva_par_tesoro(xml):
    """Lee el feed OData oficial del Tesoro y deriva forwards por fecha."""
    raiz = ET.fromstring(xml)
    filas = []
    for entrada in raiz.iter():
        if entrada.tag.rsplit("}", 1)[-1].lower() != "entry":
            continue
        campos = {
            nodo.tag.rsplit("}", 1)[-1].upper(): (nodo.text or "").strip()
            for nodo in entrada.iter()
        }
        fecha_bruta = campos.get("NEW_DATE", "")
        fecha_bruta = re.sub(r"^datetime(?:offset)?'|'$", "", fecha_bruta, flags=re.I)
        fecha = pd.to_datetime(fecha_bruta, errors="coerce")
        if pd.isna(fecha):
            continue
        try:
            fwd_1y, fwd_5y, fwd_10y = _derivar_forward_tesoro(campos)
        except (TypeError, ValueError):
            continue
        filas.append({
            "fecha": fecha.strftime("%Y-%m-%d"),
            "fwd_ust1y_1y_pct": fwd_1y,
            "fwd_ust5y_1y_pct": fwd_5y,
            "fwd_ust10y_1y_pct": fwd_10y,
            "curve_source": SP500_FORWARD_CURVE_SOURCE,
        })
    if not filas:
        raise ValueError("El XML oficial del Tesoro no contiene curvas par completas y utilizables.")
    return pd.DataFrame(filas).drop_duplicates("fecha", keep="last").sort_values("fecha")


def actualizar_tasa_ust10y_sp500():
    """Actualiza DGS1/DGS5/DGS10 y forwards derivados de la curva par diaria oficial del Tesoro."""
    os.makedirs("data", exist_ok=True)
    sesion = requests.Session()
    reintentos = Retry(
        total=3, connect=3, read=3, status=3, backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(("GET",)),
        respect_retry_after_header=True,
    )
    adaptador = HTTPAdapter(max_retries=reintentos)
    sesion.mount("https://", adaptador)
    sesion.mount("http://", adaptador)
    anteriores = pd.read_csv(SP500_UST10Y_CSV) if os.path.isfile(SP500_UST10Y_CSV) else pd.DataFrame()
    if not anteriores.empty and "fecha" in anteriores:
        anteriores["fecha"] = pd.to_datetime(anteriores["fecha"], errors="coerce").dt.strftime("%Y-%m-%d")
    tasas = []
    errores = []
    for destino, serie in SP500_UST_SERIES.items():
        try:
            # FRED limita el tamaño de algunas respuestas; descargar ventanas de diez años
            # evita aceptar silenciosamente un CSV truncado en sus primeras 8.001 filas.
            bloques = []
            fecha_inicio = date.fromisoformat(SP500_UST_MIN_DATES[serie])
            fecha_final = AHORA.date()
            for anio in range(fecha_inicio.year, fecha_final.year + 1, 10):
                desde = date(anio, 1, 1)
                hasta = min(date(anio + 9, 12, 31), fecha_final)
                url = (
                    f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}"
                    f"&cosd={desde.isoformat()}&coed={hasta.isoformat()}"
                )
                respuesta = sesion.get(url, timeout=(10, 60))
                respuesta.raise_for_status()
                bruto = pd.read_csv(io.StringIO(respuesta.text))
                columnas = {str(col).strip().lower(): col for col in bruto.columns}
                col_fecha = columnas.get("observation_date") or columnas.get("date")
                col_tasa = columnas.get(serie.lower())
                if col_fecha is None or col_tasa is None:
                    raise ValueError(f"FRED no devolvió fecha y {serie} ({desde}—{hasta}).")
                valores = pd.to_numeric(bruto[col_tasa].replace(".", np.nan), errors="coerce")
                if serie == "DTB3":
                    # DTB3 es tasa de descuento; convertir a rendimiento de inversión equivalente.
                    descuento = valores / 100
                    valores = 365 * descuento / (360 - 91 * descuento) * 100
                bloque = pd.DataFrame({
                    "fecha": pd.to_datetime(bruto[col_fecha], errors="coerce").dt.strftime("%Y-%m-%d"),
                    destino: valores,
                }).dropna(subset=["fecha", destino])
                bloque = bloque[np.isfinite(bloque[destino])]
                if not bloque.empty:
                    bloques.append(bloque)
            if not bloques:
                raise ValueError(f"FRED no devolvió observaciones para {serie}.")
            datos = pd.concat(bloques, ignore_index=True).sort_values("fecha").drop_duplicates("fecha", keep="last")
            minimo = SP500_UST_MIN_DATES[serie]
            ultima_admisible = (fecha_final - timedelta(days=10)).isoformat()
            if len(datos) < 8000 or datos["fecha"].min() > minimo or datos["fecha"].max() < ultima_admisible:
                raise ValueError(
                    f"La serie {serie} no supera la validación temporal: "
                    f"{datos['fecha'].min()}—{datos['fecha'].max()} ({len(datos):,} observaciones)."
                )
            tasas.append(datos)
            print(f"FRED {serie}: {len(datos):,} observaciones, {datos['fecha'].min()}—{datos['fecha'].max()}.")
        except Exception as exc:
            detalle = f"FRED {serie}: {type(exc).__name__}: {str(exc)[:220]}"
            errores.append(detalle)
            print(detalle + "; se conserva la última serie validada si existe.")
            if destino in anteriores.columns:
                tasas.append(anteriores[["fecha", destino]].dropna())
    if tasas:
        combinadas = tasas[0]
        for datos in tasas[1:]:
            combinadas = combinadas.merge(datos, on="fecha", how="outer", suffixes=("", "_nuevo"))
            for columna in SP500_UST_SERIES:
                nueva = columna + "_nuevo"
                if nueva in combinadas:
                    combinadas[columna] = combinadas[nueva].combine_first(combinadas.get(columna))
                    combinadas.drop(columns=[nueva], inplace=True)
        columnas = ["fecha"] + [c for c in SP500_UST_SERIES if c in combinadas]
        combinadas = combinadas[columnas].sort_values("fecha").drop_duplicates("fecha", keep="last")
        if "ust10y_pct" not in combinadas or combinadas["ust10y_pct"].count() < 8000:
            errores.append("FRED: no hay una serie DGS10 histórica validada.")
        if "ust5y_pct" not in combinadas or combinadas["ust5y_pct"].count() < 8000:
            errores.append("FRED: no hay una serie DGS5 histórica validada.")
        # Una serie secundaria incompleta no debe impedir guardar las otras
        # series diarias válidas; la validación de publicación exige DGS5.
        if "ust10y_pct" in combinadas and combinadas["ust10y_pct"].count() >= 8000:
            temporal = SP500_UST10Y_CSV + ".tmp"
            combinadas.to_csv(temporal, index=False, float_format="%.6f")
            os.replace(temporal, SP500_UST10Y_CSV)

    try:
        respuesta = sesion.get(
            SP500_FORWARD_CURVE_URL,
            params={"data": "daily_treasury_yield_curve", "field_tdr_date_value": str(AHORA.year)},
            timeout=(10, 60),
        )
        respuesta.raise_for_status()
        datos = _leer_curva_par_tesoro(respuesta.content or respuesta.text)
        fecha_minima = (AHORA.date() - timedelta(days=45)).strftime("%Y-%m-%d")
        if datos.empty or datos["fecha"].max() < fecha_minima:
            raise ValueError("La curva par oficial del Tesoro no tiene cobertura reciente.")
        temporal = SP500_FORWARD_CURVE_CSV + ".tmp"
        datos.to_csv(temporal, index=False, float_format="%.8f")
        os.replace(temporal, SP500_FORWARD_CURVE_CSV)
        print(f"U.S. Treasury: {len(datos):,} curvas par diarias; último corte {datos['fecha'].max()}.")
    except Exception as exc:
        cache_tesoro_valida = False
        if os.path.isfile(SP500_FORWARD_CURVE_CSV):
            try:
                cache = pd.read_csv(SP500_FORWARD_CURVE_CSV)
                fechas_cache = pd.to_datetime(cache["fecha"], errors="coerce")
                ultima_cache = fechas_cache.max()
                cache_tesoro_valida = (
                    {"fecha", "fwd_ust1y_1y_pct", "fwd_ust5y_1y_pct", "fwd_ust10y_1y_pct", "curve_source"}.issubset(cache.columns)
                    and cache["curve_source"].astype(str).str.startswith("U.S. Treasury").all()
                    and pd.notna(ultima_cache)
                    and ultima_cache >= pd.Timestamp(fecha_minima)
                )
            except Exception:
                cache_tesoro_valida = False
        detalle = f"Curva forward Tesoro: {type(exc).__name__}: {str(exc)[:140]}"
        errores.append(detalle + ("; se conserva la última curva del Tesoro validada." if cache_tesoro_valida else "; proyección de Brecha sin forward oficial reciente."))
    return "; ".join(errores) or None

def _fecha_precio_informe_sp500(text, report_date):
    """Devuelve la fecha de mercado solo si el PDF la identifica expresamente."""
    meses = (
        r"January|February|March|April|May|June|July|August|September|October|November|December|"
        r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
    )
    patron = re.compile(
        rf"\b(?:on|as of|reflect(?:s|ed)? values as of)\s+({meses})\.?\s+(\d{{1,2}})(?:,?\s+(\d{{4}}))?",
        re.I,
    )
    numero_mes = {
        "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
        "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
        "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
        "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
    }
    candidatos = []
    for match in patron.finditer(text):
        mes, dia, anio_texto = match.groups()
        anio = int(anio_texto or report_date.year)
        try:
            fecha = date(anio, numero_mes[mes.lower()], int(dia))
            if not anio_texto and fecha > report_date:
                fecha = fecha.replace(year=fecha.year - 1)
        except (KeyError, ValueError):
            continue
        diferencia = (report_date - fecha).days
        if 0 <= diferencia <= 7:
            candidatos.append(fecha)
    return max(candidatos).isoformat() if candidatos else None


def _parsear_informe_sp500(pdf_bytes, url_date):
    import pdfplumber

    fecha_rx = re.compile(rf"\b({SP500_MESES}) (\d{{1,2}}), (\d{{4}})")
    pe_rx = re.compile(
        rf"forward\s*12[\s-]*month\s*P/E\s*ratio\s*for\s*the\s*S&P\s*500(?:\s*index)?\s*is\s*({SP500_NUM})",
        re.I,
    )
    target_rx = re.compile(
        rf"bottom-up\s*target\s*price\s*for\s*the\s*S&P\s*500(?:\s*index)?\s*is\s*\$?({SP500_NUM})"
        rf"\s*,?\s*([\d,]+(?:\.\d+)?)%\s*(above|below)\s*(?:the\s*)?(?:closing\s*)?price\s*of\s*\$?({SP500_NUM})",
        re.I,
    )
    target_was_rx = re.compile(
        rf"bottom-up\s*target\s*price\s*for\s*the\s*S&P\s*500(?:\s*index)?\s*was\s*\$?({SP500_NUM})"
        rf"\s*,?\s*which\s*(?:was|is)\s*([\d,]+(?:\.\d+)?)%\s*(above|below)\s*"
        rf"(?:the\s*)?(?:closing\s*)?price\s*of\s*\$?({SP500_NUM})",
        re.I,
    )
    target_only_rx = re.compile(
        rf"bottom-up\s*target\s*price\s*for\s*the\s*S&P\s*500(?:\s*index)?\s*is\s*\$?({SP500_NUM})",
        re.I,
    )
    close_rx = [
        re.compile(rf"closing\s*price\s*of\s*\$?({SP500_NUM})", re.I),
        re.compile(rf"S&P\s*500(?:\s*index)?\s*(?:closed|close[d]?)\s*(?:at|on)\s*\$?({SP500_NUM})", re.I),
        re.compile(rf"S&P\s*500(?:\s*index)?\s*(?:was|stood\s*at)\s*\$?({SP500_NUM})", re.I),
    ]
    # Plantilla FactSet 2016/2017: informa el cierre del período como
    # “to 2411.80 from 2362.72”, en lugar de “closing price of ...”.
    period_close_rx = re.compile(
        rf"From\s+(?:{SP500_MESES})\s+\d{{1,2}}\s+through\s+(?:{SP500_MESES})\s+\d{{1,2}},"
        rf"\s+the\s+value\s+of\s+the\s+S&P\s+500(?:\s+index)?\s+increased"
        rf".{{0,180}}?\(to\s+\$?({SP500_NUM})\s+from\s+\$?({SP500_NUM})\)",
        re.I,
    )
    growth_rx = re.compile(
        r"For\s*CY\s*(\d{4}),?\s*analysts\s*are\s*(?:projecting|predicting|calling\s*for)[^%]{0,80}?earnings\s*growth\s*of\s*(-?\d+(?:\.\d+)?)%",
        re.I,
    )
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        text = " ".join(page.extract_text() or "" for page in pdf.pages)
    # FactSet varía entre guion ASCII, non-breaking hyphen y guiones tipográficos
    # según la plantilla PDF. Se normalizan antes de aplicar patrones de texto.
    text = text.replace("\u00ad", "")
    for guion in "‐‑‒–—―−":
        text = text.replace(guion, "-")
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    text = re.sub(r"\s+", " ", text)
    match_pe = pe_rx.search(text)
    if not match_pe:
        return None
    match_date = fecha_rx.search(text)
    if match_date:
        try:
            report_date = datetime.strptime(" ".join(match_date.groups()), "%B %d %Y").date()
        except ValueError:
            report_date = url_date
    else:
        report_date = url_date
    if abs((report_date - url_date).days) > 6:
        report_date = url_date
    pe = float(match_pe.group(1).replace(",", ""))
    if not np.isfinite(pe) or pe <= 0:
        return None
    price = target = stated_return = None
    price_source = target_source = ""
    # La plantilla semanal también expresa el objetivo como "was X, which was Y% above".
    match_target = target_rx.search(text) or target_was_rx.search(text)
    if match_target:
        target = float(match_target.group(1).replace(",", ""))
        stated_return = float(match_target.group(2).replace(",", ""))
        if match_target.group(3).lower() == "below":
            stated_return = -stated_return
        price = float(match_target.group(4).replace(",", ""))
        price_source, target_source = "target_sentence_close", "target_sentence"
    else:
        match_only = target_only_rx.search(text)
        if match_only:
            target = float(match_only.group(1).replace(",", ""))
            target_source = "target_only"
        for close_pattern in close_rx:
            close = close_pattern.search(text)
            if close:
                price = float(close.group(1).replace(",", ""))
                price_source = "closing_price"
                break
        if price is None:
            period_close = period_close_rx.search(text)
            if period_close:
                price = float(period_close.group(1).replace(",", ""))
                price_source = "period_end_close"
        if target is not None and price is not None:
            stated_return = (target / price - 1) * 100
    if price is None and target is not None:
        anchor = text.lower().find("bottom-up target price for the s&p 500")
        context = text[anchor:anchor + 700] if anchor >= 0 else ""
        percent = re.search(rf"({SP500_NUM})%\s*(above|below).*?closing\s*price", context, re.I)
        if percent:
            amount = float(percent.group(1).replace(",", ""))
            price = target / (1 + amount / 100) if percent.group(2).lower() == "above" else target / (1 - amount / 100)
            stated_return = amount if percent.group(2).lower() == "above" else -amount
            price_source, target_source = "derived_target_pct", "target_sentence_derived"
    if price is None:
        anchors = []
        target_anchor = text.lower().find("bottom-up target price for the s&p 500")
        pe_anchor = text.lower().find("forward 12-month p/e ratio")
        if target_anchor >= 0:
            anchors.append(text[target_anchor:target_anchor + 900])
        if pe_anchor >= 0:
            anchors.append(text[pe_anchor:pe_anchor + 1400])
        for context in anchors:
            close = next((match for pattern in close_rx if (match := pattern.search(context))), None)
            if close:
                price = float(close.group(1).replace(",", ""))
                price_source = "local_context_close"
                break
    if price is None or not np.isfinite(price) or price <= 0:
        return None
    if target is not None and abs(price / target - 1) < 0.0005:
        if stated_return is not None and abs(stated_return) > 0.5:
            price = target / (1 + stated_return / 100)
            price_source = "derived_target_pct"
        else:
            return None
    growth = {int(year): float(value) for year, value in growth_rx.findall(text)}
    fecha_precio = _fecha_precio_informe_sp500(text, report_date)
    calc_return = (target / price - 1) * 100 if target is not None else None
    return {
        "fecha": report_date.isoformat(),
        "fecha_precio": fecha_precio,
        "sp500_price": price,
        "forward_pe": pe,
        "sp500_fwd_eps": round(price / pe, 2),
        "target_price_12m": target,
        "ret_12m_price_pct": round(stated_return, 1) if stated_return is not None else None,
        "g_cy0": growth.get(report_date.year),
        "g_cy1": growth.get(report_date.year + 1),
        "price_source": price_source,
        "target_source": target_source,
        "target_return_gap_pp": round(calc_return - stated_return, 2) if calc_return is not None and stated_return is not None else None,
        "deep_parse": True,
    }

def actualizar_informes_sp500():
    """Busca publicaciones semanales de FactSet y reintenta 404 con cadencia acotada."""
    if not os.path.isfile(SP500_CSV):
        return "No se encontró el histórico versionado de FactSet."
    raw = pd.read_csv(SP500_CSV)
    if "fecha" not in raw or raw.empty:
        raise RuntimeError("El histórico de FactSet no contiene fechas.")
    fechas_raw = pd.to_datetime(raw["fecha"], errors="coerce").dropna()
    if fechas_raw.empty:
        raise RuntimeError("No hay fechas válidas en el histórico de FactSet.")

    hoy = AHORA.date()
    # Seis semanas cubren informes semanales demorados y adelantos de jueves.
    # El barrido es independiente de la última fila: puede faltar una semana intermedia
    # aunque ya exista un informe más reciente.
    inicio = hoy - timedelta(days=SP500_DAILY_SCAN_DAYS)
    parser_version = SP500_DAILY_PARSER_VERSION
    columnas_checks = ["dia", "sufijo", "status", "parser_v", "checked_at"]
    if os.path.isfile(SP500_CHECKS):
        checks = pd.read_csv(SP500_CHECKS, dtype={"dia": "object", "sufijo": "object"})
    else:
        checks = pd.DataFrame(columns=columnas_checks)
    for column, default in (("dia", ""), ("sufijo", ""), ("status", ""), ("parser_v", ""), ("checked_at", "")):
        if column not in checks:
            checks[column] = default
    checks["_dia_parseada"] = pd.to_datetime(checks["dia"], errors="coerce")
    checks = checks.dropna(subset=["_dia_parseada"])
    checks["dia"] = checks["_dia_parseada"].dt.strftime("%Y-%m-%d")
    checks = checks.drop(columns=["_dia_parseada"])
    checks["sufijo"] = checks["sufijo"].fillna("").astype(str)
    checks["status"] = checks["status"].fillna("").astype(str)
    checks["parser_v"] = checks["parser_v"].fillna("").astype(str)
    checks["checked_at"] = checks["checked_at"].fillna("").astype(str)

    prior = {
        (datetime.strptime(str(row.dia), "%Y-%m-%d").date(), str(row.sufijo or "")): {
            "status": str(row.status or ""),
            "parser_v": str(row.parser_v or ""),
            "checked_at": str(row.checked_at or ""),
        }
        for row in checks.itertuples()
    }
    # El propio histórico actúa como registro de PDFs ya incorporados, incluso cuando
    # proviene de versiones anteriores del CSV de chequeos.
    existing_reports = set()
    for value in raw.get("url", pd.Series(dtype=str)).dropna():
        match = re.search(r"EarningsInsight_(\d{6})([AB]?)\.pdf", str(value), re.I)
        if match:
            try:
                existing_reports.add((
                    datetime.strptime(match.group(1), "%m%d%y").date(),
                    match.group(2).upper(),
                ))
            except ValueError:
                continue
    ahora = pd.Timestamp(AHORA)
    if ahora.tzinfo is None:
        ahora = ahora.tz_localize("America/Argentina/Buenos_Aires")

    def reintentar_404(registro, dia):
        # Los últimos tres días siempre se revisan: FactSet puede publicar el PDF
        # después del primer barrido del viernes. Fechas anteriores se revisan semanalmente.
        if (hoy - dia).days <= SP500_DAILY_ALWAYS_RETRY_404_DAYS:
            return True
        ultimo = registro.get("checked_at", "")
        if not ultimo:
            return True
        try:
            ultima_revision = pd.Timestamp(ultimo)
            if ultima_revision.tzinfo is None:
                ultima_revision = ultima_revision.tz_localize("America/Argentina/Buenos_Aires")
            return ahora - ultima_revision >= pd.Timedelta(days=SP500_DAILY_RETRY_404_DAYS)
        except (TypeError, ValueError):
            return True

    def reintentar_sin_match(registro):
        # Un PDF HTTP 200 con plantilla no reconocida no se descarta para siempre:
        # se vuelve a revisar semanalmente por si FactSet corrige o reemplaza el archivo.
        ultimo = registro.get("checked_at", "")
        if not ultimo:
            return True
        try:
            ultima_revision = pd.Timestamp(ultimo)
            if ultima_revision.tzinfo is None:
                ultima_revision = ultima_revision.tz_localize("America/Argentina/Buenos_Aires")
            return ahora - ultima_revision >= pd.Timedelta(days=SP500_DAILY_RETRY_404_DAYS)
        except (TypeError, ValueError):
            return True

    session = requests.Session()
    session.headers.update({
        "User-Agent": UA,
        "Referer": "https://www.factset.com/earningsinsight",
        "Cache-Control": "no-cache, no-store, max-age=0",
        "Pragma": "no-cache",
    })
    new_rows, new_checks, warnings_sp500 = [], [], []

    for day_ts in pd.date_range(inicio, hoy, freq="D"):
        day = day_ts.date()
        # FactSet suele publicar los viernes; algunas semanas adelanta al jueves.
        # El resto de los días se consulta la URL base, sin multiplicar peticiones.
        sufijos = ("", "A", "B") if day.weekday() in (3, 4) else ("",)
        if any(prior.get((day, suffix), {}).get("status") == "ok" for suffix in sufijos):
            continue

        for suffix in sufijos:
            if (day, suffix) in existing_reports:
                continue
            previo = prior.get((day, suffix), {})
            estado = previo.get("status", "")
            version_previa = previo.get("parser_v", "")
            if estado == "ok":
                continue
            if (
                estado == "sin_match"
                and version_previa == parser_version
                and not reintentar_sin_match(previo)
            ):
                continue
            if estado == "404" and not reintentar_404(previo, day):
                continue

            url = SP500_BASE_URL.format(day.strftime("%m%d%y"))
            if suffix:
                url = url[:-4] + suffix + ".pdf"
            registro = {
                "dia": day.isoformat(), "sufijo": suffix, "status": "error",
                "parser_v": parser_version, "checked_at": AHORA.isoformat(),
            }
            # Evita que un 404 almacenado por el CDN tape un PDF recién publicado.
            request_url = url + f"?_ir_refresh={time.time_ns()}"
            try:
                response = session.get(request_url, timeout=(8, 25))
            except requests.RequestException as exc:
                registro["status"] = "error"
                new_checks.append(registro)
                warnings_sp500.append(
                    f"Error de red FactSet {day:%d/%m/%Y}{suffix}: {type(exc).__name__}: {exc}"
                )
                continue

            if response.status_code == 404:
                registro["status"] = "404"
                new_checks.append(registro)
                continue
            if response.status_code != 200 or not response.content:
                registro["status"] = (
                    f"http_{response.status_code}" if response.status_code != 200 else "empty"
                )
                new_checks.append(registro)
                warnings_sp500.append(
                    f"FactSet devolvió HTTP {response.status_code} para {day:%d/%m/%Y}{suffix}; se reintentará."
                )
                continue

            try:
                row = _parsear_informe_sp500(response.content, day)
            except Exception as exc:
                registro["status"] = "parser_error"
                new_checks.append(registro)
                warnings_sp500.append(
                    f"No se pudo procesar el PDF FactSet {day:%d/%m/%Y}{suffix}: "
                    f"{type(exc).__name__}: {exc}"
                )
                continue

            if row is None:
                registro["status"] = "sin_match"
                new_checks.append(registro)
                warnings_sp500.append(f"PDF FactSet no reconocido para {day:%d/%m/%Y}{suffix}")
                continue

            row["url"] = url
            new_rows.append(row)
            existing_reports.add((day, suffix))
            registro["status"] = "ok"
            new_checks.append(registro)
            break

    if new_rows:
        raw = pd.concat([raw, pd.DataFrame(new_rows)], ignore_index=True)
        raw = raw.drop_duplicates(subset=["fecha"], keep="last").sort_values("fecha")
        temporal = SP500_CSV + ".tmp"
        raw.to_csv(temporal, index=False)
        os.replace(temporal, SP500_CSV)
    if new_checks:
        checks = pd.concat([checks, pd.DataFrame(new_checks)], ignore_index=True)
        checks = checks.drop_duplicates(["dia", "sufijo"], keep="last")
        temporal = SP500_CHECKS + ".tmp"
        checks.to_csv(temporal, index=False)
        os.replace(temporal, SP500_CHECKS)
    return "; ".join(warnings_sp500) or None


def _guardar_checkpoint_backfill_sp500(raw, checks, state):
    """Guarda informes, chequeos y cursor de forma atómica."""
    os.makedirs("data", exist_ok=True)
    for path, frame in ((SP500_CSV, raw), (SP500_BACKFILL_CHECKS, checks)):
        temporal = path + ".backfill.tmp"
        frame.to_csv(temporal, index=False)
        os.replace(temporal, path)
    temporal = SP500_BACKFILL_STATE + ".tmp"
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(state, archivo, ensure_ascii=False, separators=(",", ":"))
    os.replace(temporal, SP500_BACKFILL_STATE)


def _publicar_checkpoint_backfill_sp500():
    """Publica avances periódicos en el workflow dedicado."""
    if os.environ.get("SP500_BACKFILL_PUSH_CHECKPOINTS") != "1":
        return
    archivos = (SP500_CSV, SP500_BACKFILL_CHECKS, SP500_BACKFILL_STATE)
    subprocess.run(["git", "add", *archivos], check=True)
    commit = subprocess.run(
        ["git", "commit", "-m", "Checkpoint backfill FactSet forward"],
        text=True, capture_output=True
    )
    if commit.returncode == 0:
        subprocess.run(["git", "pull", "--rebase", "origin", "main"], check=True)
        subprocess.run(["git", "push", "origin", "HEAD:main"], check=True)


def actualizar_backfill_factset_historico(max_dias=None, workers=1):
    """Consulta cada fecha calendario y URL base/A/B hacia atrás hasta 01/01/2007.

    Respeta la frecuencia de la fuente (una petición por segundo). Si FactSet devuelve
    HTTP 429, registra el error, guarda el cursor en la fecha afectada y pausa el
    proceso. Los errores se reintentan sólo mediante ejecución manual tras el cooldown.
    """
    from concurrent.futures import ThreadPoolExecutor

    if not os.path.isfile(SP500_CSV):
        return {"error": "No existe el CSV FactSet para determinar la fecha de inicio."}
    raw = pd.read_csv(SP500_CSV)
    fechas = pd.to_datetime(raw.get("fecha"), errors="coerce").dropna()
    if fechas.empty:
        return {"error": "El CSV FactSet no contiene fechas válidas."}

    minimo = datetime.strptime(SP500_BACKFILL_MIN_DATE, "%Y-%m-%d").date()
    if os.path.isfile(SP500_BACKFILL_STATE):
        try:
            with open(SP500_BACKFILL_STATE, encoding="utf-8") as archivo:
                state = json.load(archivo)
        except (OSError, ValueError, json.JSONDecodeError):
            state = {}
    else:
        state = {}

    ahora = pd.Timestamp(AHORA)
    if ahora.tzinfo is None:
        ahora = ahora.tz_localize("America/Argentina/Buenos_Aires")
    ahora_utc = ahora.tz_convert("UTC")
    pausa_texto = state.get("rate_limited_until")
    if pausa_texto:
        try:
            pausa = pd.Timestamp(pausa_texto)
            if pausa.tzinfo is None:
                pausa = pausa.tz_localize("America/Argentina/Buenos_Aires")
            if pausa > ahora:
                return {
                    "complete": bool(state.get("complete")),
                    "calendar_sweep_complete": bool(
                        state.get("calendar_sweep_complete", state.get("complete", False))
                    ),
                    "pending_errors": int(state.get("pending_errors", 0)),
                    "parser_errors": int(state.get("parser_errors", 0)),
                    "sin_match": int(state.get("sin_match", 0)),
                    "rate_limited": True,
                    "deferred_until": pausa.isoformat(),
                    "cursor_date": state.get("cursor_date"),
                    "dias_explorados": 0,
                    "reintentos": 0,
                    "nuevos_pdf": 0,
                    "consultas_registradas": 0,
                }
        except (TypeError, ValueError):
            pass

    version_parser_cambio = state.get("parser_v") != SP500_BACKFILL_PARSER_VERSION
    # Compatibilidad con el estado anterior: complete=True significaba que se
    # había recorrido el calendario, aunque todavía quedaran respuestas HTTP 429.
    barrido_calendario_completo = bool(
        state.get("calendar_sweep_complete", state.get("complete", False))
    ) and not version_parser_cambio
    if version_parser_cambio:
        cursor = fechas.min().date() - timedelta(days=1)
    elif barrido_calendario_completo:
        cursor = minimo - timedelta(days=1)
    else:
        try:
            cursor = datetime.strptime(state["cursor_date"], "%Y-%m-%d").date()
        except (KeyError, TypeError, ValueError):
            cursor = fechas.min().date() - timedelta(days=1)
    cursor = min(cursor, AHORA.date())

    columnas = [
        "dia", "sufijo", "url", "http_status", "status", "parser_v",
        "fecha_informe", "precio", "forward_pe", "forward_eps", "error", "checked_at"
    ]
    if os.path.isfile(SP500_BACKFILL_CHECKS):
        try:
            checks = pd.read_csv(SP500_BACKFILL_CHECKS, dtype={"dia": "string", "sufijo": "string"})
        except (OSError, ValueError, pd.errors.ParserError):
            checks = pd.DataFrame(columns=columnas)
    else:
        checks = pd.DataFrame(columns=columnas)
    for columna in columnas:
        if columna not in checks:
            checks[columna] = ""
    checks = checks[columnas].copy()
    for columna in ("dia", "sufijo", "status", "parser_v"):
        checks[columna] = checks[columna].fillna("").astype(str)

    def resumen_checks():
        estados = checks["status"].fillna("").astype(str)
        return {
            "pending_errors": int(estados.eq("error").sum()),
            "parser_errors": int(estados.eq("parser_error").sum()),
            "sin_match": int(estados.eq("sin_match").sum()),
            "pdfs_ok": int(estados.eq("ok").sum()),
            "not_found": int(estados.eq("404").sum()),
        }

    def sin_pendientes():
        resumen = resumen_checks()
        return not any(resumen[k] for k in ("pending_errors", "parser_errors", "sin_match"))

    sufijos = ("", "A", "B")
    terminales = {"ok", "404", "sin_match", "parser_error"}
    mapa = {
        (str(fila.dia), str(fila.sufijo)): (str(fila.status), str(fila.parser_v))
        for fila in checks.itertuples(index=False)
    }
    intentadas, reintentos, nuevos_pdf = set(), 0, 0

    def consultar(dia, sufijo):
        if int(workers) <= 1 and SP500_BACKFILL_REQUEST_DELAY_SECONDS > 0:
            time.sleep(SP500_BACKFILL_REQUEST_DELAY_SECONDS)
        url = SP500_BASE_URL.format(dia.strftime("%m%d%y"))
        if sufijo:
            url = url[:-4] + sufijo + ".pdf"
        registro = {
            "dia": dia.isoformat(), "sufijo": sufijo, "url": url,
            "http_status": "", "status": "error", "parser_v": SP500_BACKFILL_PARSER_VERSION,
            "fecha_informe": "", "precio": "", "forward_pe": "", "forward_eps": "",
            "error": "", "checked_at": AHORA.isoformat(),
        }
        try:
            respuesta = requests.get(
                url,
                headers={"User-Agent": UA, "Referer": "https://www.factset.com/earningsinsight"},
                timeout=(8, 25),
            )
            registro["http_status"] = int(respuesta.status_code)
            if respuesta.status_code == 404:
                registro["status"] = "404"
                return registro, None
            if respuesta.status_code != 200 or not respuesta.content:
                registro["error"] = f"HTTP {respuesta.status_code}" if respuesta.status_code != 200 else "PDF vacío"
                if respuesta.status_code == 429:
                    registro["error"] = "HTTP 429 · límite de solicitudes FactSet"
                return registro, None
            try:
                fila = _parsear_informe_sp500(respuesta.content, dia)
            except Exception as exc:
                registro["status"] = "parser_error"
                registro["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
                return registro, None
            if fila is None:
                registro["status"] = "sin_match"
                registro["error"] = "PDF disponible, sin campos forward reconocibles."
                return registro, None
            fila["url"] = url
            registro.update({
                "status": "ok", "fecha_informe": fila.get("fecha", ""),
                "precio": fila.get("sp500_price", ""),
                "forward_pe": fila.get("forward_pe", ""),
                "forward_eps": fila.get("sp500_fwd_eps", ""),
            })
            return registro, fila
        except requests.RequestException as exc:
            registro["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
            return registro, None

    def procesar_lote(items):
        nonlocal raw, checks, reintentos, nuevos_pdf
        if not items:
            return None
        resultados = []
        if int(workers) <= 1:
            for item in items:
                resultado = consultar(*item)
                resultados.append(resultado)
                if resultado[0]["http_status"] == 429:
                    break
        else:
            with ThreadPoolExecutor(max_workers=max(1, int(workers))) as executor:
                resultados = list(executor.map(lambda item: consultar(*item), items))

        nuevas_filas, nuevos_checks = [], []
        fecha_limitada = None
        for registro, fila in resultados:
            clave = (registro["dia"], registro["sufijo"])
            intentadas.add(clave)
            if clave in mapa:
                reintentos += 1
            mapa[clave] = (registro["status"], SP500_BACKFILL_PARSER_VERSION)
            nuevos_checks.append(registro)
            if registro["http_status"] == 429:
                fecha_limitada = datetime.strptime(registro["dia"], "%Y-%m-%d").date()
            if fila is not None:
                nuevas_filas.append(fila)

        if nuevas_filas:
            columnas_raw = list(dict.fromkeys(list(raw.columns) + list(pd.DataFrame(nuevas_filas).columns)))
            raw = raw.reindex(columns=columnas_raw)
            incorporadas = pd.DataFrame(nuevas_filas).reindex(columns=columnas_raw)
            raw = pd.concat([raw, incorporadas], ignore_index=True)
            raw = raw.drop_duplicates("url", keep="last")
            nuevos_pdf += len(nuevas_filas)
        checks = pd.concat([checks, pd.DataFrame(nuevos_checks)], ignore_index=True)
        checks = checks.drop_duplicates(["dia", "sufijo"], keep="last")
        _guardar_checkpoint_backfill_sp500(raw, checks, state)
        return fecha_limitada

    def detener_por_rate_limit(fecha):
        espera = timedelta(hours=SP500_BACKFILL_RETRY_COOLDOWN_HOURS)
        hasta = AHORA + espera
        resumen = resumen_checks()
        state.update({
            "cursor_date": fecha.isoformat(),
            "min_date": SP500_BACKFILL_MIN_DATE,
            "parser_v": SP500_BACKFILL_PARSER_VERSION,
            "updated_at": AHORA.isoformat(),
            "rate_limited_until": hasta.isoformat(),
            "rate_limited_date": fecha.isoformat(),
            "calendar_sweep_complete": barrido_calendario_completo,
            "complete": False,
            **resumen,
        })
        _guardar_checkpoint_backfill_sp500(raw, checks, state)
        return {
            "complete": False,
            "calendar_sweep_complete": barrido_calendario_completo,
            **resumen,
            "rate_limited": True,
            "deferred_until": hasta.isoformat(),
            "cursor_date": state["cursor_date"],
            "dias_explorados": 0, "reintentos": reintentos,
            "nuevos_pdf": nuevos_pdf, "consultas_registradas": len(checks),
        }

    # Reintentar únicamente errores transitorios (HTTP 429/red). Los PDF 200
    # clasificados como sin_match ya se reprocesaron con la plantilla corregida;
    # repetirlos en cada ejecución no agrega información y bloquea el avance.
    errores = checks[checks["status"] == "error"].copy()
    if not errores.empty:
        errores["_checked_at"] = pd.to_datetime(errores["checked_at"], errors="coerce", utc=True)
        cutoff = ahora_utc - pd.Timedelta(hours=SP500_BACKFILL_RETRY_COOLDOWN_HOURS)
        errores = errores[errores["_checked_at"].isna() | (errores["_checked_at"] <= cutoff)]
        errores = errores.sort_values(["_checked_at", "dia", "sufijo"],
                                      ascending=[True, False, False], na_position="first")
    reintentar_items = []
    for fila in errores.head(min(300, max_dias * 3 if max_dias is not None else 300)).itertuples(index=False):
        try:
            dia = datetime.strptime(str(fila.dia), "%Y-%m-%d").date()
        except ValueError:
            continue
        sufijo = str(fila.sufijo)
        if sufijo in sufijos:
            reintentar_items.append((dia, sufijo))
    fecha_limitada = procesar_lote(reintentar_items)
    if fecha_limitada is not None:
        return detener_por_rate_limit(fecha_limitada)

    if cursor < minimo:
        resumen = resumen_checks()
        barrido_calendario_completo = True
        complete = sin_pendientes()
        state.update({
            "cursor_date": minimo.isoformat(), "min_date": SP500_BACKFILL_MIN_DATE,
            "parser_v": SP500_BACKFILL_PARSER_VERSION, "updated_at": AHORA.isoformat(),
            "calendar_sweep_complete": True,
            "complete": complete, "rate_limited_until": "",
            **resumen,
        })
        _guardar_checkpoint_backfill_sp500(raw, checks, state)
        return {
            "complete": complete, "calendar_sweep_complete": True,
            **resumen,
            "rate_limited": False,
            "cursor_date": state["cursor_date"], "dias_explorados": 0,
            "reintentos": reintentos, "nuevos_pdf": nuevos_pdf,
            "consultas_registradas": len(checks),
        }

    disponibles = max(0, (cursor - minimo).days + 1)
    cantidad = disponibles if max_dias is None else min(disponibles, max(0, int(max_dias)))
    dias = [cursor - timedelta(days=i) for i in range(cantidad)]
    explorados, siguiente = 0, cursor
    for inicio in range(0, len(dias), 10):
        bloque = dias[inicio:inicio + 10]
        tareas = []
        for dia in bloque:
            for sufijo in sufijos:
                clave = (dia.isoformat(), sufijo)
                estado_previo, version_previa = mapa.get(clave, ("", ""))
                if estado_previo not in terminales or version_previa != SP500_BACKFILL_PARSER_VERSION:
                    if clave not in intentadas:
                        tareas.append((dia, sufijo))
        fecha_limitada = procesar_lote(tareas)
        if fecha_limitada is not None:
            return detener_por_rate_limit(fecha_limitada)
        explorados += len(bloque)
        siguiente = bloque[-1] - timedelta(days=1)
        resumen = resumen_checks()
        barrido_calendario_completo = siguiente < minimo
        state.update({
            "cursor_date": siguiente.isoformat(), "min_date": SP500_BACKFILL_MIN_DATE,
            "parser_v": SP500_BACKFILL_PARSER_VERSION, "updated_at": AHORA.isoformat(),
            "calendar_sweep_complete": barrido_calendario_completo,
            "complete": barrido_calendario_completo and sin_pendientes(),
            "dias_explorados_total": int(state.get("dias_explorados_total", 0)) + len(bloque),
            "rate_limited_until": "",
            **resumen,
        })
        _guardar_checkpoint_backfill_sp500(raw, checks, state)
        if os.environ.get("SP500_BACKFILL_PUSH_CHECKPOINTS") == "1" and explorados % 90 == 0:
            _publicar_checkpoint_backfill_sp500()

    completo = siguiente < minimo if dias else cursor < minimo
    resumen = resumen_checks()
    if completo:
        state["cursor_date"] = minimo.isoformat()
    state["calendar_sweep_complete"] = bool(completo)
    state["complete"] = bool(completo and sin_pendientes())
    state.update({
        "parser_v": SP500_BACKFILL_PARSER_VERSION,
        "updated_at": AHORA.isoformat(),
        "rate_limited_until": "",
        **resumen,
    })
    _guardar_checkpoint_backfill_sp500(raw, checks, state)
    return {
        "complete": bool(state["complete"]),
        "calendar_sweep_complete": bool(completo),
        **resumen,
        "rate_limited": False,
        "cursor_date": state.get("cursor_date"),
        "dias_explorados": explorados, "reintentos": reintentos,
        "nuevos_pdf": nuevos_pdf, "consultas_registradas": len(checks),
    }



def _numero_sp500(value, digits=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(number):
        return None
    return round(number, digits) if digits is not None else number


def serie_mensual_pg_forward_sp500(series):
    """Una observación mensual de P/G forward; FactSet prevalece sobre FED/LSEG."""
    # Yardeni aporta la única observación histórica anterior a 1988.
    # Se incorpora como semilla aproximada; FED/LSEG y FactSet la reemplazan
    # en los meses coincidentes y dominan el tramo mensual comparable.
    prioridad = {"Yardeni": 0, "FED / LSEG": 1, "FactSet": 2, "Shiller": 3}
    registros = []
    for fila in series or []:
        fuente = str(fila.get("source") or "")
        if fuente not in prioridad:
            continue
        fecha = pd.to_datetime(fila.get("date"), errors="coerce")
        try:
            precio = float(fila.get("price"))
            eps = float(fila.get("eps"))
            pe = float(fila.get("pe"))
        except (TypeError, ValueError):
            continue
        if pd.isna(fecha) or fecha < pd.Timestamp("1988-01-01"):
            continue
        if not all(np.isfinite(v) and v > 0 for v in (precio, eps, pe)):
            continue
        registros.append({
            "date": fecha.normalize(),
            "periodo": fecha.to_period("M"),
            "priority": prioridad[fuente],
            "pe": pe,
        })
    if not registros:
        return []
    mensual = pd.DataFrame(registros).sort_values(
        ["periodo", "priority", "date"], kind="stable"
    ).drop_duplicates("periodo", keep="last")
    return [
        {"date": fila.date.strftime("%Y-%m-%d"), "pe": float(fila.pe)}
        for fila in mensual.sort_values("date").itertuples(index=False)
    ]


def construir_banda_pg_forward_sp500(series, eps_actual):
    """Percentiles del P/G mensual comparable y precios condicionales con EPS constante."""
    mensual = serie_mensual_pg_forward_sp500(series)
    valores = np.asarray([fila["pe"] for fila in mensual], dtype=float)
    valores = valores[np.isfinite(valores) & (valores > 0)]
    fecha_final = pd.Timestamp(mensual[-1]["date"]) if mensual else pd.NaT
    def media_historica(anios):
        if pd.isna(fecha_final):
            return None, 0
        corte = fecha_final - pd.DateOffset(years=anios)
        muestra = [float(f["pe"]) for f in mensual if corte < pd.Timestamp(f["date"]) <= fecha_final]
        return (float(np.mean(muestra)), len(muestra)) if len(muestra) >= 12 else (None, len(muestra))
    media_5y, media_5y_n = media_historica(5)
    media_10y, media_10y_n = media_historica(10)
    try:
        eps = float(eps_actual)
    except (TypeError, ValueError):
        eps = np.nan
    if len(valores) < 12 or not np.isfinite(eps) or eps <= 0:
        return {
            "count": int(len(valores)),
            "from": mensual[0]["date"] if mensual else None,
            "to": mensual[-1]["date"] if mensual else None,
            "p10": None, "p50": None, "p90": None,
            "mean_5y": _numero_sp500(media_5y, 2), "mean_5y_count": media_5y_n,
            "mean_10y": _numero_sp500(media_10y, 2), "mean_10y_count": media_10y_n,
            "eps_constant": _numero_sp500(eps, 2),
            "price_p10": None, "price_p50": None, "price_p90": None,
            "series": mensual,
        }
    p10, p50, p90 = (float(np.quantile(valores, q)) for q in (0.10, 0.50, 0.90))
    return {
        "count": int(len(valores)),
        "from": mensual[0]["date"],
        "to": mensual[-1]["date"],
        "p10": _numero_sp500(p10, 2),
        "p50": _numero_sp500(p50, 2),
        "p90": _numero_sp500(p90, 2),
        "mean_5y": _numero_sp500(media_5y, 2), "mean_5y_count": media_5y_n,
        "mean_10y": _numero_sp500(media_10y, 2), "mean_10y_count": media_10y_n,
        "eps_constant": _numero_sp500(eps, 2),
        "price_p10": _numero_sp500(p10 * eps, 2),
        "price_p50": _numero_sp500(p50 * eps, 2),
        "price_p90": _numero_sp500(p90 * eps, 2),
        "series": mensual,
    }


def descomponer_precio_eps_pg_sp500(series):
    """Tasas compuestas geométricas de precio, EPS forward y P/G en las mismas fechas."""
    validas = []
    for fila in series or []:
        fecha = pd.to_datetime(fila.get("date"), errors="coerce")
        try:
            precio = float(fila.get("price"))
            eps = float(fila.get("eps"))
            pe = float(fila.get("pe"))
        except (TypeError, ValueError):
            continue
        if pd.isna(fecha) or not all(np.isfinite(v) and v > 0 for v in (precio, eps, pe)):
            continue
        validas.append({
            "date": fecha.normalize(), "price": precio, "eps": eps, "pe": pe,
            "source": str(fila.get("source") or ""),
            "definition": str(fila.get("definition") or ""),
        })
    validas.sort(key=lambda fila: fila["date"])
    if len(validas) < 2:
        return []
    final = validas[-1]
    fecha_final = final["date"]
    periodos = [
        ("1 año", fecha_final - pd.DateOffset(years=1)),
        ("3 años", fecha_final - pd.DateOffset(years=3)),
        ("5 años", fecha_final - pd.DateOffset(years=5)),
        ("10 años", fecha_final - pd.DateOffset(years=10)),
        ("Desde 2000", pd.Timestamp("2000-01-01")),
        ("Desde 1979", pd.Timestamp("1979-01-01")),
    ]
    resultado = []
    for etiqueta, objetivo in periodos:
        if etiqueta.startswith("Desde "):
            # Períodos de origen fijo: usar la primera observación efectiva en o después del ancla.
            candidatos = [fila for fila in validas if fila["date"] >= objetivo]
            if not candidatos:
                continue
            base = candidatos[0]
        else:
            # Ventanas móviles: último cierre disponible anterior o igual al corte.
            candidatos = [fila for fila in validas if fila["date"] <= objetivo]
            if not candidatos:
                continue
            base = candidatos[-1]
        dias = int((fecha_final - base["date"]).days)
        if dias <= 0:
            continue
        factor_tiempo = 365.2425 / dias

        def tasa(fin, inicio):
            return _numero_sp500(((fin / inicio) ** factor_tiempo - 1) * 100, 6)

        resultado.append({
            "period": etiqueta,
            "from": base["date"].strftime("%Y-%m-%d"),
            "to": fecha_final.strftime("%Y-%m-%d"),
            "elapsed_days": dias,
            "price_cagr_pct": tasa(final["price"], base["price"]),
            "eps_cagr_pct": tasa(final["eps"], base["eps"]),
            "pe_cagr_pct": tasa(final["pe"], base["pe"]),
            "crosses_definitions": (
                base["source"] != final["source"]
                or base["definition"] != final["definition"]
            ),
        })
    return resultado



def variaciones_semanales_sp500(weekly):
    """Variaciones t vs. t-1 de informes FactSet en semanas consecutivas; nunca interpola."""
    if weekly.empty or len(weekly) < 2:
        return []
    columna_fecha = "fecha_efectiva" if "fecha_efectiva" in weekly.columns else "fecha"
    ordered = weekly.sort_values(["wk_end", columna_fecha], kind="stable").reset_index(drop=True)
    dates = pd.to_datetime(ordered[columna_fecha], errors="coerce")
    weeks = pd.to_datetime(ordered["wk_end"], errors="coerce")
    prices = pd.to_numeric(ordered["price_clean"], errors="coerce").to_numpy(dtype=float)
    eps = pd.to_numeric(ordered["eps"], errors="coerce").to_numpy(dtype=float)
    changes = []
    for i in range(1, len(ordered)):
        if pd.isna(weeks.iloc[i]) or pd.isna(weeks.iloc[i - 1]):
            continue
        if (weeks.iloc[i] - weeks.iloc[i - 1]).days != 7:
            continue
        p0, p1, e0, e1 = prices[i - 1], prices[i], eps[i - 1], eps[i]
        if not all(np.isfinite(v) and v > 0 for v in (p0, p1, e0, e1)):
            continue
        changes.append({
            "date": dates.iloc[i].strftime("%Y-%m-%d"),
            "price_pct": round((p1 / p0 - 1) * 100, 4),
            "eps_pct": round((e1 / e0 - 1) * 100, 4),
        })
    return changes


def ultimo_dia_chequeado_sp500():
    if not os.path.isfile(SP500_CHECKS):
        return None
    try:
        raw_dates = pd.read_csv(SP500_CHECKS, usecols=["dia"], dtype={"dia": "string"})["dia"]
        # El histórico puede mezclar fechas ISO con y sin hora; se normaliza antes de parsear.
        dates = pd.to_datetime(raw_dates.str.slice(0, 10), format="%Y-%m-%d", errors="coerce").dropna()
    except (OSError, ValueError, KeyError, pd.errors.ParserError):
        return None
    return dates.max().strftime("%d/%m/%Y") if len(dates) else None


def estadistica_correlacion_sp500(x, y):
    """Pearson, R² y regresión lineal sobre pares válidos; IC de Fisher orientativo."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    valido = np.isfinite(x) & np.isfinite(y)
    x, y = x[valido], y[valido]
    n = len(x)
    if n < 3 or np.std(x) <= 0 or np.std(y) <= 0:
        return {"n": n, "r": None, "r2": None, "slope": None, "intercept": None, "ci_low": None, "ci_high": None}
    r = float(np.corrcoef(x, y)[0, 1])
    slope = float(np.cov(x, y, ddof=0)[0, 1] / np.var(x))
    intercept = float(np.mean(y) - slope * np.mean(x))
    if n > 3:
        z = np.arctanh(np.clip(r, -0.999999, 0.999999))
        error = 1 / np.sqrt(n - 3)
        ci_low, ci_high = float(np.tanh(z - 1.96 * error)), float(np.tanh(z + 1.96 * error))
    else:
        ci_low = ci_high = None
    return {"n": n, "r": r, "r2": r * r, "slope": slope, "intercept": intercept, "ci_low": ci_low, "ci_high": ci_high}



def analizar_pares_pe_retorno_precio_sp500(pe_mensual, precio_mensual, anios=5):
    """P/E previsto a 12 meses al inicio frente al retorno anualizado del precio en cinco años.

    Usa ventanas consecutivas de 60 meses, no superpuestas y ancladas al último
    mes común. No solapamiento evita compartir períodos de retorno, pero no
    garantiza independencia serial completa entre observaciones.
    """
    def mapa_mensual(frame, columna):
        if frame is None or frame.empty or not {"fecha", columna}.issubset(frame.columns):
            return {}
        fechas = pd.to_datetime(frame["fecha"], errors="coerce")
        valores = pd.to_numeric(frame[columna], errors="coerce")
        base = pd.DataFrame({"periodo": fechas.dt.to_period("M"), "valor": valores}).dropna()
        base = base[base["valor"] > 0].drop_duplicates("periodo", keep="last")
        return dict(zip(base["periodo"], base["valor"].astype(float)))

    pe_map = mapa_mensual(pe_mensual, "forward_pe")
    precio_map = mapa_mensual(precio_mensual, "precio")
    comunes = sorted(set(pe_map).intersection(precio_map))
    vacio = {
        "n": 0, "r": None, "r2": None, "adjusted_r2": None,
        "slope": None, "intercept": None, "points": [], "years": int(anios),
    }
    paso = 12 * int(anios)
    if len(comunes) <= paso:
        return {
            "five_year": dict(vacio), "years": int(anios),
            "from": comunes[0].strftime("%Y-%m") if comunes else None,
            "to": comunes[-1].strftime("%Y-%m") if comunes else None,
            "window_from": None, "window_to": None, "max_windows": 0,
        }

    primero, ultimo = comunes[0], comunes[-1]
    puntos, fin = [], ultimo
    while fin - paso >= primero:
        inicio = fin - paso
        if inicio in pe_map and inicio in precio_map and fin in precio_map:
            inicial, final = precio_map[inicio], precio_map[fin]
            if inicial > 0 and final > 0:
                puntos.append({
                    "start": inicio.strftime("%Y-%m"),
                    "end": fin.strftime("%Y-%m"),
                    "pe": round(float(pe_map[inicio]), 4),
                    "annualized_pct": round(float(((final / inicial) ** (1 / anios) - 1) * 100), 4),
                })
        # El siguiente tramo termina donde empieza el anterior: no comparte meses de retorno.
        fin = inicio
    puntos.reverse()

    stats = estadistica_correlacion_sp500(
        [p["pe"] for p in puntos], [p["annualized_pct"] for p in puntos]
    )
    n = stats["n"]
    adjusted = (
        1 - (1 - stats["r2"]) * (n - 1) / (n - 2)
        if n >= 3 and stats["r2"] is not None else None
    )
    modelo = dict(stats, adjusted_r2=adjusted, years=int(anios), points=puntos)
    return {
        "five_year": modelo, "years": int(anios),
        "from": primero.strftime("%Y-%m"), "to": ultimo.strftime("%Y-%m"),
        "window_from": puntos[0]["start"] if puntos else None,
        "window_to": puntos[-1]["end"] if puntos else None,
        "max_windows": int((ultimo.ordinal - primero.ordinal) // paso),
    }


def cargar_analisis_valoracion_sp500():
    """Lee el P/E mensual LSEG/IBES y el índice mensual de precio ^GSPC."""
    if not os.path.isfile(SP500_FORWARD_PE_CSV) or not os.path.isfile(SP500_PRICE_CSV):
        return analizar_pares_pe_retorno_precio_sp500(pd.DataFrame(), pd.DataFrame())
    try:
        return analizar_pares_pe_retorno_precio_sp500(
            pd.read_csv(SP500_FORWARD_PE_CSV), pd.read_csv(SP500_PRICE_CSV)
        )
    except (OSError, ValueError, KeyError, pd.errors.ParserError):
        return analizar_pares_pe_retorno_precio_sp500(pd.DataFrame(), pd.DataFrame())




def pares_anuales_no_superpuestos_sp500(weekly, tolerancia_dias=14):
    """Cambios interanuales en tramos consecutivos no superpuestos."""
    if weekly.empty or len(weekly) < 2:
        return []
    columna_fecha = "fecha_efectiva" if "fecha_efectiva" in weekly.columns else "fecha"
    ordered = weekly.sort_values(columna_fecha).reset_index(drop=True)
    dates = pd.DatetimeIndex(ordered[columna_fecha])
    prices = pd.to_numeric(ordered["price_clean"], errors="coerce").to_numpy(dtype=float)
    eps = pd.to_numeric(ordered["eps"], errors="coerce").to_numpy(dtype=float)
    total_years = (dates[-1] - dates[0]).days / 365.2425
    previous, pairs = 0, []
    for year in range(1, int(total_years) + 1):
        target = dates[0] + pd.Timedelta(days=round(year * 365.2425))
        first = previous + 1
        if first >= len(dates):
            break
        distances = np.abs((dates[first:] - target).days.to_numpy())
        offset = int(np.argmin(distances))
        index = first + offset
        if distances[offset] > tolerancia_dias:
            continue
        days = int((dates[index] - dates[previous]).days)
        if 350 <= days <= 380:
            p0, p1, e0, e1 = prices[previous], prices[index], eps[previous], eps[index]
            if all(np.isfinite(v) and v > 0 for v in (p0, p1, e0, e1)):
                pairs.append({"from": dates[previous].strftime("%Y-%m-%d"),
                              "to": dates[index].strftime("%Y-%m-%d"), "days": days,
                              "price_pct": round((p1 / p0 - 1) * 100, 4),
                              "eps_pct": round((e1 / e0 - 1) * 100, 4)})
        previous = index
    return pairs





def compilar_historico_ganancias_sp500(factset_df, factset_weekly):
    """Combina Yardeni, FED/LSEG y FactSet; calcula Brecha solo con fecha de mercado y tasa coincidentes."""
    columnas = [
        "fecha", "fecha_informe", "precio_indice", "ganancia_esperada_12m", "pg_futura",
        "fecha_tasa_ust1y", "fecha_tasa_ust5y", "fecha_tasa_ust10y", "rendimiento_ganancias_pct",
        "ust1y_pct", "ust5y_pct", "ust10y_pct", "brecha_ust1y_pp", "brecha_ust5y_pp", "brecha_ust10y_pp", "brecha_pp",
        "fuente", "definicion", "frecuencia", "calidad", "tipo_dato", "rol", "url",
    ]
    if os.path.isfile(SP500_PRICE_CSV):
        precios = pd.read_csv(SP500_PRICE_CSV)
        precios["fecha"] = pd.to_datetime(precios["fecha"], errors="coerce")
        precios["fecha_cierre"] = pd.to_datetime(precios["fecha_cierre"], errors="coerce") if "fecha_cierre" in precios else pd.NaT
        precios["precio"] = pd.to_numeric(precios["precio"], errors="coerce")
        precios = precios.dropna(subset=["fecha", "precio"]).sort_values("fecha")
    else:
        precios = pd.DataFrame(columns=["fecha", "fecha_cierre", "precio"])
    precio_mensual, fecha_cierre_mensual = {}, {}
    for fila in precios.to_dict("records"):
        if pd.isna(fila.get("fecha")) or not np.isfinite(fila.get("precio", np.nan)) or fila["precio"] <= 0:
            continue
        clave = pd.Timestamp(fila["fecha"]).strftime("%Y-%m-%d")
        precio_mensual[clave] = float(fila["precio"])
        fecha_cierre_mensual[clave] = (
            pd.Timestamp(fila["fecha_cierre"]).strftime("%Y-%m-%d")
            if pd.notna(fila.get("fecha_cierre")) else None
        )

    tasas_ust = {}
    if os.path.isfile(SP500_UST10Y_CSV):
        try:
            tasas = pd.read_csv(SP500_UST10Y_CSV)
            if "fecha" in tasas.columns:
                tasas["fecha"] = pd.to_datetime(tasas["fecha"], errors="coerce")
                for columna in ("ust1y_pct", "ust5y_pct", "ust10y_pct"):
                    if columna not in tasas.columns:
                        tasas[columna] = np.nan
                    tasas[columna] = pd.to_numeric(tasas[columna], errors="coerce")
                tasas = tasas.dropna(subset=["fecha"])
                tasas_ust = {
                    pd.Timestamp(f.fecha).strftime("%Y-%m-%d"): {
                        "ust1y_pct": float(f.ust1y_pct) if pd.notna(f.ust1y_pct) and np.isfinite(f.ust1y_pct) else None,
                        "ust5y_pct": float(f.ust5y_pct) if pd.notna(f.ust5y_pct) and np.isfinite(f.ust5y_pct) else None,
                        "ust10y_pct": float(f.ust10y_pct) if pd.notna(f.ust10y_pct) and np.isfinite(f.ust10y_pct) else None,
                    }
                    for f in tasas.itertuples(index=False)
                }
        except (OSError, ValueError, KeyError, pd.errors.ParserError):
            tasas_ust = {}

    registros, series = [], []
    if os.path.isfile(SP500_YARDENI_CSV):
        yardeni = pd.read_csv(SP500_YARDENI_CSV)
        for fila in yardeni.to_dict("records"):
            fecha = pd.to_datetime(fila.get("fecha"), errors="coerce")
            ganancia = pd.to_numeric(pd.Series([fila.get("eps_operativo_forward_yardeni_usd_estimado")]), errors="coerce").iloc[0]
            if pd.isna(fecha) or pd.isna(ganancia) or ganancia <= 0:
                continue
            fecha_mes = fecha.strftime("%Y-%m-%d")
            fecha_cierre = fecha_cierre_mensual.get(fecha_mes)
            precio = precio_mensual.get(fecha_mes)
            fecha_curva = fecha_cierre or fecha_mes
            pg = float(precio / ganancia) if precio is not None else None
            control = fecha >= pd.Timestamp("1988-01-01")
            definicion = "Ganancia operativa esperada a doce meses; promedio temporal del consenso de año corriente y siguiente"
            registro = {
                "fecha": fecha_curva, "fecha_informe": fecha_mes, "precio_indice": precio,
                "ganancia_esperada_12m": float(ganancia), "pg_futura": pg,
                "fecha_tasa_ust10y": fecha_cierre, "rendimiento_ganancias_pct": None, "ust10y_pct": None, "brecha_pp": None,
                "fuente": "Yardeni", "definicion": definicion,
                "frecuencia": str(fila.get("frecuencia_muestra") or "trimestral"),
                "calidad": "aproximado digitalizado · incertidumbre estimada ±USD 1.50",
                "tipo_dato": "aproximado_digitalizado",
                "rol": "control_solapamiento" if control else "principal",
                "url": str(fila.get("url_fuente") or ""),
            }
            registros.append(registro)
            if not control:
                series.append({
                    "date": fecha_curva, "report_date": fecha_mes, "price": precio,
                    "eps": float(ganancia), "pe": pg, "source": "Yardeni",
                    "definition": definicion, "frequency": registro["frecuencia"],
                    "quality": registro["calidad"], "ust10y_date": fecha_cierre,
                })

    # El identificador mensual se conserva por trazabilidad; la curva usa el cierre negociado.
    fed = pd.read_csv(SP500_PRE_FACTSET_CSV) if os.path.isfile(SP500_PRE_FACTSET_CSV) else pd.DataFrame()
    pg_mensual = {}
    if not fed.empty:
        fed["fecha"] = pd.to_datetime(fed["fecha"], errors="coerce")
        for fila in fed.to_dict("records"):
            fecha = fila.get("fecha")
            if pd.isna(fecha):
                continue
            valores = [
                pd.to_numeric(pd.Series([fila.get(col)]), errors="coerce").iloc[0]
                for col in ("precio_indice", "forward_pe", "forward_eps")
            ]
            precio, pg, ganancia = valores
            if any(pd.isna(v) or v <= 0 for v in valores):
                continue
            fecha_mes = pd.Timestamp(fecha).strftime("%Y-%m-%d")
            fecha_cierre = fecha_cierre_mensual.get(fecha_mes)
            fecha_curva = fecha_cierre or fecha_mes
            definicion = str(fila.get("definicion") or "Consenso agregado de ganancias esperadas a doce meses")
            registros.append({
                "fecha": fecha_curva, "fecha_informe": fecha_mes, "precio_indice": float(precio),
                "ganancia_esperada_12m": float(ganancia), "pg_futura": float(pg),
                "fecha_tasa_ust10y": fecha_cierre, "rendimiento_ganancias_pct": None, "ust10y_pct": None, "brecha_pp": None,
                "fuente": "FED / LSEG-I/B/E/S", "definicion": definicion,
                "frecuencia": str(fila.get("frecuencia") or "mensual"),
                "calidad": "tabular · ganancia derivada de precio/P-G futura",
                "tipo_dato": "consenso_tabular_derivado", "rol": "principal",
                "url": str(fila.get("url_forward_pe") or ""),
            })
            series.append({
                "date": fecha_curva, "report_date": fecha_mes, "price": float(precio),
                "eps": float(ganancia), "pe": float(pg), "source": "FED / LSEG",
                "definition": definicion, "frequency": str(fila.get("frecuencia") or "mensual"),
                "quality": "tabular · ganancia derivada de precio/P-G futura", "ust10y_date": fecha_cierre,
            })
            pg_mensual[pd.Timestamp(fecha).to_period("M")] = (float(pg), 1)

    fechas_factset_cierre = pd.to_datetime(
        factset_df.get("fecha_precio", pd.Series(dtype="datetime64[ns]")), errors="coerce"
    ).dropna()
    meses_factset_con_cierre = {
        fecha.to_period("M") for fecha in fechas_factset_cierre
        if fecha.strftime("%Y-%m-%d") in tasas_ust
    }

    meses_lseg_con_cierre = set()
    if os.path.isfile(SP500_LSEG_EXTENDIDO_CSV):
        lseg = pd.read_csv(SP500_LSEG_EXTENDIDO_CSV)
        lseg["fecha"] = pd.to_datetime(lseg["fecha"], errors="coerce")
        for fila in lseg.to_dict("records"):
            fecha = fila.get("fecha")
            if pd.isna(fecha) or pd.Timestamp(fecha) < pd.Timestamp("2017-06-01"):
                continue
            valores = [
                pd.to_numeric(pd.Series([fila.get(col)]), errors="coerce").iloc[0]
                for col in ("precio_indice", "forward_pe", "forward_eps")
            ]
            precio, pg, ganancia = valores
            if any(pd.isna(v) or v <= 0 for v in valores):
                continue
            fecha_mes = pd.Timestamp(fecha).strftime("%Y-%m-%d")
            fecha_cierre = fecha_cierre_mensual.get(fecha_mes)
            fecha_curva = fecha_cierre or fecha_mes
            if fecha_cierre and fecha_cierre in tasas_ust:
                meses_lseg_con_cierre.add(pd.Timestamp(fecha).to_period("M"))
            registros.append({
                "fecha": fecha_curva, "fecha_informe": fecha_mes, "precio_indice": float(precio),
                "ganancia_esperada_12m": float(ganancia), "pg_futura": float(pg),
                "fecha_tasa_ust10y": fecha_cierre, "rendimiento_ganancias_pct": None, "ust10y_pct": None, "brecha_pp": None,
                "fuente": "FED / LSEG · control de empalme",
                "definicion": str(fila.get("definicion") or "Consenso agregado de ganancias esperadas a doce meses"),
                "frecuencia": "mensual", "calidad": "tabular · control de solapamiento",
                "tipo_dato": "control_empalme", "rol": "control_solapamiento",
                "url": str(fila.get("url_forward_pe") or ""),
            })
            # Si FactSet no ofrece cierre de mercado verificable en ese mes,
            # LSEG conserva el dato mensual tabular con precio y UST10Y del mismo cierre.
            if pd.Timestamp(fecha).to_period("M") not in meses_factset_con_cierre:
                series.append({
                    "date": fecha_curva, "report_date": fecha_mes, "price": float(precio),
                    "eps": float(ganancia), "pe": float(pg), "source": "FED / LSEG",
                    "definition": str(fila.get("definicion") or "Consenso agregado de ganancias esperadas a doce meses"),
                    "frequency": "mensual", "quality": "tabular · control de empalme usado como cierre mensual",
                    "ust10y_date": fecha_cierre,
                })
            pg_mensual[pd.Timestamp(fecha).to_period("M")] = (float(pg), 1)

    factset = factset_df.copy()
    factset["fecha"] = pd.to_datetime(factset["fecha"], errors="coerce")
    factset["fecha_precio"] = pd.to_datetime(factset["fecha_precio"], errors="coerce") if "fecha_precio" in factset else pd.NaT
    factset["fecha_efectiva"] = factset["fecha_precio"].fillna(factset["fecha"])
    factset = factset.sort_values(["fecha_efectiva", "fecha"]).drop_duplicates("fecha_efectiva", keep="last")
    pg_factset_mes = {}
    factset_sin_cierre_mes = {}
    for fila in factset.to_dict("records"):
        fecha = fila.get("fecha_efectiva")
        fecha_informe = fila.get("fecha")
        valores = [
            pd.to_numeric(pd.Series([fila.get(col)]), errors="coerce").iloc[0]
            for col in ("price_clean", "forward_pe", "eps")
        ]
        precio, pg, ganancia = valores
        if pd.isna(fecha) or any(pd.isna(v) or v <= 0 for v in valores):
            continue
        fecha_txt = pd.Timestamp(fecha).strftime("%Y-%m-%d")
        definicion = "Consenso FactSet de ganancias esperadas a doce meses; ganancia implícita como precio/P-G futura"
        informe_txt = pd.Timestamp(fecha_informe).strftime("%Y-%m-%d") if pd.notna(fecha_informe) else fecha_txt
        fecha_cierre_explicita = pd.notna(fila.get("fecha_precio"))
        if not fecha_cierre_explicita:
            fecha_ref = pd.Timestamp(fecha_informe) if pd.notna(fecha_informe) else pd.Timestamp(fecha)
            periodo_ref = fecha_ref.to_period("M")
            previo_mes = factset_sin_cierre_mes.get(periodo_ref)
            if previo_mes is None or fecha_ref > previo_mes[0]:
                factset_sin_cierre_mes[periodo_ref] = (fecha_ref, fila)
        frecuencia = (
            "cierre de mercado explícito · semanal/bi-semanal"
            if fecha_cierre_explicita else "fecha de publicación · cierre no identificado"
        )
        registro = {
            "fecha": fecha_txt, "fecha_informe": informe_txt, "precio_indice": float(precio),
            "ganancia_esperada_12m": float(ganancia), "pg_futura": float(pg),
            "fecha_tasa_ust10y": fecha_txt if fecha_cierre_explicita else None,
            "rendimiento_ganancias_pct": None, "ust10y_pct": None, "brecha_pp": None,
            "fuente": "FactSet", "definicion": definicion, "frecuencia": frecuencia,
            "calidad": "informe PDF · ganancia derivada de precio/P-G futura",
            "tipo_dato": "consenso_derivado_factset", "rol": "principal",
            "url": str(fila.get("url") or ""),
        }
        registros.append(registro)
        series.append({
            "date": fecha_txt, "report_date": informe_txt, "price": float(precio),
            "eps": float(ganancia), "pe": float(pg), "source": "FactSet",
            "definition": definicion, "frequency": frecuencia,
            "quality": registro["calidad"], "ust10y_date": fecha_txt if fecha_cierre_explicita else None,
        })
        periodo = pd.Timestamp(fecha).to_period("M")
        previo = pg_factset_mes.get(periodo)
        if previo is None or pd.Timestamp(fecha) > previo[0]:
            pg_factset_mes[periodo] = (pd.Timestamp(fecha), float(pg))

    # Cuando un mes no tiene cierre FactSet explícito ni dato mensual LSEG,
    # se usa el último consenso FactSet publicado dentro del mes. El EPS queda
    # fechado por separado; precio ^GSPC y DGS10 se toman del mismo cierre mensual.
    # No se arrastra la tasa de otro día ni se inventa un cierre.
    for periodo, (fecha_informe, fila) in factset_sin_cierre_mes.items():
        if periodo in meses_factset_con_cierre or periodo in meses_lseg_con_cierre:
            continue
        fecha_mes = periodo.start_time.strftime("%Y-%m-%d")
        fecha_cierre = fecha_cierre_mensual.get(fecha_mes)
        precio = precio_mensual.get(fecha_mes)
        tasas_fecha = tasas_ust.get(fecha_cierre, {}) if fecha_cierre else {}
        hay_tasa = any(tasas_fecha.get(k) is not None for k in ("ust1y_pct", "ust5y_pct", "ust10y_pct"))
        ganancia = pd.to_numeric(pd.Series([fila.get("eps")]), errors="coerce").iloc[0]
        if (
            not fecha_cierre or precio is None or not hay_tasa
            or not np.isfinite(ganancia) or ganancia <= 0
        ):
            continue
        pg = float(precio / ganancia)
        informe_txt = pd.Timestamp(fecha_informe).strftime("%Y-%m-%d")
        fecha_txt = fecha_cierre
        definicion = "Consenso FactSet de ganancias esperadas a doce meses; último informe del mes"
        frecuencia = "último informe disponible del mes · cierre mensual verificable"
        calidad = "EPS FactSet fechado por informe; precio S&P 500 y DGS10 del mismo cierre mensual"
        url = str(fila.get("url") or "")
        registro = {
            "fecha": fecha_txt, "fecha_informe": informe_txt, "precio_indice": float(precio),
            "ganancia_esperada_12m": float(ganancia), "pg_futura": pg,
            "fecha_tasa_ust10y": fecha_txt, "rendimiento_ganancias_pct": None,
            "ust10y_pct": None, "brecha_pp": None, "fuente": "FactSet",
            "definicion": definicion, "frecuencia": frecuencia, "calidad": calidad,
            "tipo_dato": "consenso_factset_anclaje_cierre_mensual", "rol": "principal", "url": url,
        }
        registros.append(registro)
        series.append({
            "date": fecha_txt, "report_date": informe_txt, "price": float(precio),
            "eps": float(ganancia), "pe": pg, "source": "FactSet",
            "definition": definicion, "frequency": frecuencia, "quality": calidad,
            "ust10y_date": fecha_txt,
        })
        pg_factset_mes[periodo] = (pd.Timestamp(fecha_cierre), pg)

    for periodo, (fecha, pg) in pg_factset_mes.items():
        pg_mensual[periodo] = (pg, 2)
    percentil_pg = [
        dato[0] for _, dato in sorted(pg_mensual.items(), key=lambda item: item[0])
        if np.isfinite(dato[0]) and dato[0] > 0
    ]

    # La coincidencia es exacta: no se rellena una tasa de otro día.
    def completar_brecha(fila, fecha_tasa):
        try:
            precio = float(fila.get("precio_indice", fila.get("price")))
            ganancia = float(fila.get("ganancia_esperada_12m", fila.get("eps")))
        except (TypeError, ValueError):
            precio = ganancia = np.nan
        tasas_fecha = tasas_ust.get(str(fecha_tasa), {}) if fecha_tasa else {}
        tasa1 = tasas_fecha.get("ust1y_pct")
        tasa5 = tasas_fecha.get("ust5y_pct")
        tasa10 = tasas_fecha.get("ust10y_pct")
        rendimiento = ganancia / precio * 100 if (
            np.isfinite(precio) and precio > 0 and np.isfinite(ganancia) and ganancia > 0
        ) else None
        brecha1 = rendimiento - tasa1 if rendimiento is not None and tasa1 is not None else None
        brecha5 = rendimiento - tasa5 if rendimiento is not None and tasa5 is not None else None
        brecha10 = rendimiento - tasa10 if rendimiento is not None and tasa10 is not None else None
        fila["fecha_tasa_ust1y"] = fecha_tasa if tasa1 is not None else None
        fila["fecha_tasa_ust5y"] = fecha_tasa if tasa5 is not None else None
        fila["fecha_tasa_ust10y"] = fecha_tasa if tasa10 is not None else None
        fila["rendimiento_ganancias_pct"] = _numero_sp500(rendimiento, 6) if rendimiento is not None else None
        fila["ust1y_pct"] = _numero_sp500(tasa1, 6) if tasa1 is not None else None
        fila["ust5y_pct"] = _numero_sp500(tasa5, 6) if tasa5 is not None else None
        fila["ust10y_pct"] = _numero_sp500(tasa10, 6) if tasa10 is not None else None
        fila["brecha_ust1y_pp"] = _numero_sp500(brecha1, 6) if brecha1 is not None else None
        fila["brecha_ust5y_pp"] = _numero_sp500(brecha5, 6) if brecha5 is not None else None
        fila["brecha_ust10y_pp"] = _numero_sp500(brecha10, 6) if brecha10 is not None else None
        fila["brecha_pp"] = fila["brecha_ust10y_pp"]

    for fila in registros:
        completar_brecha(fila, fila.get("fecha_tasa_ust10y"))
    for fila in series:
        completar_brecha(fila, fila.get("ust10y_date"))

    fechas_factset = pd.to_datetime(factset_weekly.get("fecha_efectiva", factset_weekly["fecha"]), errors="coerce").dropna()
    primer_factset = fechas_factset.min() if len(fechas_factset) else pd.Timestamp.max
    precio_serie = []
    if not precios.empty:
        antes = precios[precios["fecha"].dt.to_period("M") < primer_factset.to_period("M")]
        precio_serie.extend({
            "date": pd.Timestamp(r.fecha_cierre).strftime("%Y-%m-%d")
            if pd.notna(r.fecha_cierre) else pd.Timestamp(r.fecha).strftime("%Y-%m-%d"),
            "price": float(r.precio),
        } for r in antes.itertuples(index=False) if r.precio > 0)
    for fila in factset_weekly.itertuples(index=False):
        if np.isfinite(fila.price_clean) and fila.price_clean > 0:
            precio_serie.append({
                "date": pd.Timestamp(fila.fecha_efectiva).strftime("%Y-%m-%d"),
                "price": float(fila.price_clean),
            })

    base = pd.DataFrame(registros, columns=columnas)
    if not base.empty:
        base = base.sort_values(["fecha", "fuente", "rol"]).reset_index(drop=True)
        temporal = SP500_HISTORICO_CSV + ".tmp"
        base.to_csv(temporal, index=False)
        os.replace(temporal, SP500_HISTORICO_CSV)
    # Un solo registro visible por fecha. Si un PDF FactSet carece de cierre
    # explícito pero coincide con un cierre mensual LSEG, prevalece el dato
    # LSEG que sí tiene precio y DGS10 verificables para esa fecha.
    prioridad_visible = {"Yardeni": 1, "FED / LSEG": 2, "FactSet": 3}
    unicas = {}
    for fila in series:
        fecha = fila["date"]
        previo = unicas.get(fecha)
        if previo is None:
            unicas[fecha] = fila
            continue
        brecha_nueva = fila.get("brecha_pp") is not None
        brecha_previa = previo.get("brecha_pp") is not None
        if (brecha_nueva and not brecha_previa) or (
            brecha_nueva == brecha_previa
            and prioridad_visible.get(fila.get("source"), 0) > prioridad_visible.get(previo.get("source"), 0)
        ):
            unicas[fecha] = fila
    series = sorted(unicas.values(), key=lambda fila: (fila["date"], fila["source"]))
    # Completa la serie de precio en las fechas con Brecha válida: LSEG y el
    # anclaje mensual FactSet también aportan un cierre S&P 500 verificable.
    fechas_precios = {fila["date"] for fila in precio_serie}
    for fila in series:
        if fila.get("brecha_pp") is None or fila["date"] in fechas_precios:
            continue
        try:
            precio = float(fila.get("price"))
        except (TypeError, ValueError):
            continue
        if np.isfinite(precio) and precio > 0:
            precio_serie.append({"date": fila["date"], "price": precio})
            fechas_precios.add(fila["date"])
    precio_serie.sort(key=lambda fila: fila["date"])
    return series, precio_serie, percentil_pg



def construir_serie_pasada_shiller_sp500(historico, precios):
    """EPS S&P reportado por Shiller, con rezago de tres meses y cierre del mismo mes."""
    if historico is None or precios is None:
        return []
    if not {"fecha", "eps"}.issubset(historico.columns) or not {"fecha", "precio"}.issubset(precios.columns):
        raise ValueError("Shiller requiere fecha/eps y el histórico de precios fecha/precio.")
    eps = historico[["fecha", "eps"]].copy()
    eps["fecha"] = pd.to_datetime(eps["fecha"], errors="coerce")
    eps["eps"] = pd.to_numeric(eps["eps"], errors="coerce")
    eps = eps.dropna(subset=["fecha", "eps"])
    eps = eps.loc[(eps["fecha"] >= pd.Timestamp("1979-01-01")) & (eps["eps"] > 0)].copy()
    eps["fecha_origen"] = eps["fecha"]
    eps["mes_efectivo"] = (eps["fecha"] + pd.DateOffset(months=3)).dt.to_period("M").dt.to_timestamp()
    eps = eps.drop_duplicates("mes_efectivo", keep="last")
    cierres = precios.copy()
    cierres["fecha"] = pd.to_datetime(cierres["fecha"], errors="coerce")
    cierres["precio"] = pd.to_numeric(cierres["precio"], errors="coerce")
    if "fecha_cierre" not in cierres:
        cierres["fecha_cierre"] = cierres["fecha"]
    cierres["fecha_cierre"] = pd.to_datetime(cierres["fecha_cierre"], errors="coerce")
    cierres = cierres.dropna(subset=["fecha", "precio"])
    cierres = cierres.loc[cierres["precio"] > 0].drop_duplicates("fecha", keep="last")
    cierres["mes_efectivo"] = cierres["fecha"].dt.to_period("M").dt.to_timestamp()
    unido = eps.merge(cierres[["mes_efectivo", "fecha_cierre", "precio"]], on="mes_efectivo", how="inner")
    unido["fecha_grafico"] = unido["fecha_cierre"].fillna(unido["mes_efectivo"])
    unido = unido.dropna(subset=["fecha_grafico"]).sort_values("fecha_grafico")
    salida = []
    for fila in unido.itertuples(index=False):
        precio, ganancia = float(fila.precio), float(fila.eps)
        salida.append({
            "date": pd.Timestamp(fila.fecha_grafico).strftime("%Y-%m-%d"),
            "report_date": pd.Timestamp(fila.fecha_origen).strftime("%Y-%m-%d"),
            "price": precio, "eps": ganancia, "pe": precio / ganancia,
            "source": "Shiller",
            "definition": "Ganancias reportadas del S&P 500 de cuatro trimestres; serie mensual interpolada por Shiller",
            "frequency": "mensual · interpolación lineal desde totales trimestrales",
            "quality": "rezago fijo de tres meses · cierre mensual emparejado",
            "source_url": SHILLER_SOURCE_PAGE,
        })
    return salida


def actualizar_serie_pasada_shiller_sp500():
    """Actualiza EPS reportado desde el XLS oficial de Shiller sin reemplazar un caché válido ante fallos."""
    try:
        pagina = requests.get(SHILLER_SOURCE_PAGE, headers={"User-Agent": "Mozilla/5.0 InversionRacional/1.0"}, timeout=30)
        pagina.raise_for_status()
        etiqueta = re.search(r'<a\b[^>]*ie_data\.xls[^>]*>', pagina.text, flags=re.I)
        atributo = re.search(r'href\s*=\s*["\']([^"\']+)["\']', etiqueta.group(0), flags=re.I) if etiqueta else None
        if not atributo:
            raise RuntimeError("No se encontró el enlace vigente a ie_data.xls en shillerdata.com.")
        url = urljoin(SHILLER_SOURCE_PAGE, atributo.group(1))
        descarga = requests.get(url, headers={"User-Agent": "Mozilla/5.0 InversionRacional/1.0"}, timeout=60)
        descarga.raise_for_status()
        hoja = xlrd.open_workbook(file_contents=descarga.content).sheet_by_name("Data")
        encabezados = {
            columna: " ".join(str(hoja.cell_value(fila, columna)).strip() for fila in range(1, min(8, hoja.nrows))).lower()
            for columna in range(hoja.ncols)
        }
        col_fecha = next((c for c, h in encabezados.items() if "date" in h and "fraction" not in h), None)
        col_eps = next((c for c, h in encabezados.items()
                        if "earnings" in h and " e" in h
                        and "real" not in h and "scaled" not in h and "ratio" not in h), None)
        if col_fecha is None or col_eps is None:
            raise RuntimeError("Cambió el encabezado de fecha/ganancias en el XLS de Shiller.")
        registros = []
        for fila in range(8, hoja.nrows):
            bruto_fecha, bruto_eps = hoja.cell_value(fila, col_fecha), hoja.cell_value(fila, col_eps)
            if not isinstance(bruto_fecha, (int, float)) or isinstance(bruto_fecha, bool):
                continue
            anio = int(bruto_fecha)
            mes = int(round((float(bruto_fecha) - anio) * 100))
            if anio < 1979 or not 1 <= mes <= 12 or not isinstance(bruto_eps, (int, float)) or isinstance(bruto_eps, bool):
                continue
            eps = float(bruto_eps)
            if np.isfinite(eps) and eps > 0:
                registros.append({"fecha": f"{anio:04d}-{mes:02d}-01", "eps": eps})
        nuevo = pd.DataFrame(registros).drop_duplicates("fecha", keep="last").sort_values("fecha")
        if len(nuevo) < 500 or nuevo.empty or nuevo.iloc[0]["fecha"] > "1979-01-01":
            raise RuntimeError(f"Histórico Shiller incompleto: {len(nuevo)} observaciones.")
        if os.path.isfile(SP500_SHILLER_EARNINGS_CSV):
            anterior = pd.read_csv(SP500_SHILLER_EARNINGS_CSV)
            if not anterior.empty and nuevo.iloc[-1]["fecha"] < str(anterior["fecha"].max()):
                raise RuntimeError("El nuevo histórico Shiller retrocede respecto del archivo validado.")
        temporal = SP500_SHILLER_EARNINGS_CSV + ".tmp"
        nuevo.to_csv(temporal, index=False, float_format="%.6f")
        os.replace(temporal, SP500_SHILLER_EARNINGS_CSV)
        return None
    except Exception as exc:
        return f"Shiller EPS: {type(exc).__name__}: {str(exc)[:220]}"


def construir_banda_brecha_sp500(series, tasas_tbill3m=None):
    """Estadísticos expansivos y móviles para UST1Y, UST5Y, UST10Y y tasa base 0%."""
    prioridad = {"Yardeni": 0, "FED / LSEG": 1, "FactSet": 2, "Shiller": 3}

    def construir(campo_brecha=None, campo_tasa=None, rendimiento_base=False):
        filas = []
        for fila in series or []:
            fuente = str(fila.get("source") or "")
            if fuente not in prioridad:
                continue
            try:
                fecha = pd.to_datetime(fila.get("date"), errors="coerce")
                if rendimiento_base:
                    precio = float(fila.get("price"))
                    ganancia = float(fila.get("eps"))
                    if not np.isfinite(precio) or precio <= 0 or not np.isfinite(ganancia) or ganancia <= 0:
                        continue
                    brecha = ganancia / precio * 100
                    rendimiento = brecha
                    tasa = 0.0
                else:
                    valor_bruto = fila.get(campo_brecha)
                    if (valor_bruto is None or pd.isna(valor_bruto)) and campo_brecha == "brecha_ust10y_pp":
                        valor_bruto = fila.get("brecha_pp")
                    brecha = float(valor_bruto)
                    tasa_bruta = pd.to_numeric(pd.Series([fila.get(campo_tasa)]), errors="coerce").iloc[0]
                    tasa = float(tasa_bruta) if pd.notna(tasa_bruta) and np.isfinite(tasa_bruta) else None
                    precio = pd.to_numeric(pd.Series([fila.get("price")]), errors="coerce").iloc[0]
                    ganancia = pd.to_numeric(pd.Series([fila.get("eps")]), errors="coerce").iloc[0]
                    rendimiento = (
                        float(ganancia) / float(precio) * 100
                        if pd.notna(precio) and pd.notna(ganancia) and float(precio) > 0 and float(ganancia) > 0
                        else None
                    )
            except (TypeError, ValueError):
                continue
            if pd.isna(fecha) or not np.isfinite(brecha):
                continue
            filas.append({
                "date": fecha.normalize(), "periodo": fecha.to_period("M"),
                "priority": prioridad[fuente], "source": fuente,
                "brecha_pp": brecha, "ust_pct": tasa,
                "rendimiento_ganancias_pct": rendimiento,
                "quality": fila.get("quality") or fila.get("calidad") or "",
                "frequency": fila.get("frequency") or fila.get("frecuencia") or "",
            })
        if not filas:
            return []
        mensual = pd.DataFrame(filas).sort_values(
            ["periodo", "priority", "date"], kind="stable"
        ).drop_duplicates("periodo", keep="last").sort_values("date").reset_index(drop=True)
        observaciones = []
        for indice, fila in mensual.iterrows():
            fecha = fila["date"]
            valor = float(fila["brecha_pp"])
            disponibles = mensual.iloc[:indice + 1]
            estadisticos = {}
            for clave, anios in (("total", None), ("1y", 1), ("5y", 5), ("10y", 10)):
                muestra_df = disponibles
                if anios is not None:
                    corte = fecha - pd.DateOffset(years=anios)
                    muestra_df = disponibles.loc[disponibles["date"] > corte]
                muestra = muestra_df["brecha_pp"].to_numpy(dtype=float)
                ordenada = np.sort(muestra)
                menores = int(np.searchsorted(ordenada, valor, side="left"))
                iguales = int(np.searchsorted(ordenada, valor, side="right") - menores)
                percentil = 100 * (menores + iguales / 2) / len(ordenada) if len(ordenada) else None
                estadisticos[clave] = {
                    "p10": float(np.quantile(muestra, 0.10)) if len(muestra) else None,
                    "p50": float(np.quantile(muestra, 0.50)) if len(muestra) else None,
                    "p90": float(np.quantile(muestra, 0.90)) if len(muestra) else None,
                    "mean": float(np.mean(muestra)) if len(muestra) else None,
                    "percentil": percentil, "count": int(len(muestra)),
                }
            total = estadisticos["total"]
            observaciones.append({
                "date": fecha.strftime("%Y-%m-%d"), "brecha_pp": valor,
                "ust_pct": fila["ust_pct"], "rendimiento_ganancias_pct": fila["rendimiento_ganancias_pct"],
                "source": fila["source"], "quality": fila["quality"], "frequency": fila["frequency"],
                "percentil": _numero_sp500(total["percentil"], 1),
                "categoria": (
                    "Venta" if total["percentil"] is not None and total["percentil"] <= 20
                    else "Compra" if total["percentil"] is not None and total["percentil"] >= 80
                    else "Zona intermedia" if total["percentil"] is not None else None
                ),
                "stats_total": estadisticos["total"], "stats_1y": estadisticos["1y"],
                "stats_5y": estadisticos["5y"], "stats_10y": estadisticos["10y"],
                "p10": _numero_sp500(total["p10"], 6), "p50": _numero_sp500(total["p50"], 6),
                "p90": _numero_sp500(total["p90"], 6), "mean": _numero_sp500(total["mean"], 6),
                "mean_1y": _numero_sp500(estadisticos["1y"]["mean"], 6),
                "mean_5y": _numero_sp500(estadisticos["5y"]["mean"], 6),
                "mean_10y": _numero_sp500(estadisticos["10y"]["mean"], 6),
                "count_total": total["count"], "count_1y": estadisticos["1y"]["count"],
                "count_5y": estadisticos["5y"]["count"], "count_10y": estadisticos["10y"]["count"],
            })
        return observaciones

    serie_1y = construir("brecha_ust1y_pp", "ust1y_pct")
    serie_5y = construir("brecha_ust5y_pp", "ust5y_pct")
    serie_10y = construir("brecha_ust10y_pp", "ust10y_pct")
    serie_0 = construir(rendimiento_base=True)
    serie_tbill3m = []
    if tasas_tbill3m is not None and not tasas_tbill3m.empty and {"fecha", "tbill3m_pct"}.issubset(tasas_tbill3m.columns):
        tasas = tasas_tbill3m[["fecha", "tbill3m_pct"]].copy()
        tasas["fecha"] = pd.to_datetime(tasas["fecha"], errors="coerce")
        tasas["tbill3m_pct"] = pd.to_numeric(tasas["tbill3m_pct"], errors="coerce")
        tasas = tasas.dropna().sort_values("fecha")
        base = pd.DataFrame(series or [])
        if not tasas.empty and not base.empty and {"date", "price", "eps", "source"}.issubset(base.columns):
            base["fecha"] = pd.to_datetime(base["date"], errors="coerce")
            base = base.dropna(subset=["fecha"]).sort_values("fecha")
            base = base.drop(columns=["tbill3m_pct"], errors="ignore")
            unido = pd.merge_asof(base, tasas, on="fecha", direction="backward")
            if "tbill3m_pct" not in unido.columns:
                raise RuntimeError("No se pudo emparejar la tasa DTB3 con las observaciones de Ganancias.")
            unido["brecha_tbill3m_pp"] = pd.to_numeric(unido["eps"], errors="coerce") / pd.to_numeric(unido["price"], errors="coerce") * 100 - unido["tbill3m_pct"]
            original = series
            series = unido.dropna(subset=["tbill3m_pct", "brecha_tbill3m_pp"]).to_dict(orient="records")
            serie_tbill3m = construir("brecha_tbill3m_pp", "tbill3m_pct")
            series = original
    principal = serie_10y or serie_5y or serie_1y or serie_0
    ultima = principal[-1] if principal else {}
    return {
        "count": len(principal),
        "from": principal[0]["date"] if principal else None,
        "to": principal[-1]["date"] if principal else None,
        "p10": ultima.get("p10"), "p50": ultima.get("p50"), "p90": ultima.get("p90"),
        "percentil": ultima.get("percentil"), "categoria": ultima.get("categoria"),
        "mean_1y": ultima.get("mean_1y"), "mean_5y": ultima.get("mean_5y"), "mean_10y": ultima.get("mean_10y"),
        "mean_1y_count": ultima.get("count_1y", 0), "mean_5y_count": ultima.get("count_5y", 0),
        "mean_10y_count": ultima.get("count_10y", 0),
        "series": serie_10y, "series_ust10y": serie_10y, "series_ust5y": serie_5y,
        "series_ust1y": serie_1y, "series_0": serie_0, "series_tbill3m": serie_tbill3m,
    }

def _curva_forward_tesoro_para_spx(curva_publicada, latest_date):
    requeridas = {"fecha", "fwd_ust1y_1y_pct", "fwd_ust5y_1y_pct", "fwd_ust10y_1y_pct", "curve_source"}
    if not requeridas.issubset(curva_publicada.columns):
        return {}
    curva = curva_publicada.copy()
    curva["fecha"] = pd.to_datetime(curva["fecha"], errors="coerce")
    for columna in ("fwd_ust1y_1y_pct", "fwd_ust5y_1y_pct", "fwd_ust10y_1y_pct"):
        curva[columna] = pd.to_numeric(curva[columna], errors="coerce")
    curva = curva.dropna(subset=["fecha", "fwd_ust1y_1y_pct", "fwd_ust10y_1y_pct"])
    curva = curva[curva["curve_source"].astype(str).str.startswith("U.S. Treasury")]
    if curva.empty:
        return {}
    fecha_fuente = curva["fecha"].max()
    alineada = curva[curva["fecha"] <= pd.Timestamp(latest_date)]
    if alineada.empty:
        return {}
    ultima = alineada.sort_values("fecha").iloc[-1]
    return {
        "date": ultima["fecha"].strftime("%Y-%m-%d"),
        "source_date": fecha_fuente.strftime("%Y-%m-%d"),
        "ust1y_pct": float(ultima["fwd_ust1y_1y_pct"]),
        "ust5y_pct": float(ultima["fwd_ust5y_1y_pct"]),
        "ust10y_pct": float(ultima["fwd_ust10y_1y_pct"]),
        "source": str(ultima["curve_source"]),
    }


def procesar_datos_sp500(update_error=None):
    if not os.path.isfile(SP500_CSV):
        return {"error": "No se encontró data/sp500_forward_eps_full.csv.", "metrics": {}, "series": []}
    df = pd.read_csv(SP500_CSV)
    missing = set(SP500_COLUMNS).difference(df.columns)
    if missing:
        raise RuntimeError("El histórico de FactSet no contiene las columnas: " + ", ".join(sorted(missing)))
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce").dt.normalize()
    # fecha identifica el informe; fecha_precio solo se usa cuando el PDF declara el cierre de referencia.
    fecha_precio = pd.to_datetime(df["fecha_precio"], errors="coerce").dt.normalize() if "fecha_precio" in df else pd.Series(pd.NaT, index=df.index)
    df["fecha_precio"] = fecha_precio
    df["fecha_efectiva"] = fecha_precio.fillna(df["fecha"])
    numeric = ["sp500_price", "forward_pe", "target_price_12m", "ret_12m_price_pct", "g_cy0", "g_cy1", "target_return_gap_pp"]
    for column in numeric:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    # EPS trailing publicado por FactSet; los faltantes permanecen ausentes.
    df["sp500_actual_eps"] = pd.to_numeric(df.get("sp500_actual_eps", pd.Series(np.nan, index=df.index)), errors="coerce")
    df = df.dropna(subset=["fecha"]).copy()
    bad_price = (
        df["target_price_12m"].notna()
        & df["sp500_price"].notna()
        & df["ret_12m_price_pct"].notna()
        & ((df["sp500_price"] / df["target_price_12m"] - 1).abs() < 0.0005)
        & (df["ret_12m_price_pct"].abs() > 0.5)
    )
    df.loc[bad_price, "sp500_price"] = df.loc[bad_price, "target_price_12m"] / (1 + df.loc[bad_price, "ret_12m_price_pct"] / 100)
    df["eps"] = df["sp500_price"] / df["forward_pe"]
    implied_return = (df["target_price_12m"] / df["sp500_price"] - 1) * 100
    df["consistent"] = ((implied_return - df["ret_12m_price_pct"]).abs() <= 0.35).fillna(False).astype(int)
    df["completeness"] = df[["sp500_price", "forward_pe", "target_price_12m", "g_cy1"]].notna().sum(axis=1)
    revision = df["url"].astype(str).str.extract(r"_\d{6}([AB]?)\.pdf")[0].fillna("")
    df["revision"] = revision.map({"": 0, "A": 1, "B": 2}).fillna(0)
    df = df.sort_values(["fecha", "consistent", "completeness", "revision"], ascending=[True, False, False, False])
    df = df.drop_duplicates("fecha", keep="first").sort_values("fecha").reset_index(drop=True)
    implied_return = (df["target_price_12m"] / df["sp500_price"] - 1) * 100
    df["verified"] = ((implied_return - df["ret_12m_price_pct"]).abs() <= 0.35).fillna(False)
    implied_eps = df["sp500_price"] / df["forward_pe"]
    verified_eps = implied_eps.where(df["verified"])
    clean_price = df["sp500_price"].copy()
    for index in range(len(df)):
        if bool(df.at[index, "verified"]) or not np.isfinite(implied_eps.iloc[index]):
            continue
        neighbors = pd.concat([verified_eps.iloc[max(0, index - 3):index], verified_eps.iloc[index + 1:index + 4]]).dropna()
        if len(neighbors) >= 2 and abs(np.log(implied_eps.iloc[index] / neighbors.median())) > 0.12:
            clean_price.iloc[index] = np.nan
    df["price_clean"] = clean_price
    df.loc[(df["forward_pe"] <= 0) | (df["forward_pe"] > 100), "forward_pe"] = np.nan
    df["eps"] = df["price_clean"] / df["forward_pe"]
    df["ret_clean"] = df["ret_12m_price_pct"].where(
        df["ret_12m_price_pct"].notna() & df["price_clean"].notna(),
        (df["target_price_12m"] / df["price_clean"] - 1) * 100,
    )
    df.loc[df["price_clean"].isna(), ["eps", "ret_clean"]] = np.nan
    df = df.replace([np.inf, -np.inf], np.nan)
    df.loc[(df["sp500_price"] <= 0) | (df["price_clean"] <= 0), ["sp500_price", "price_clean"]] = np.nan
    df["wk_end"] = df["fecha_efectiva"].dt.to_period("W-FRI").dt.end_time.dt.normalize()
    weekly = (
        df.dropna(subset=["price_clean", "forward_pe"])
        .sort_values(["wk_end", "fecha_efectiva", "fecha"])
        .drop_duplicates("wk_end", keep="last")
        .sort_values("fecha_efectiva")
        .reset_index(drop=True)
    )
    if weekly.empty:
        return {"error": "No hay observaciones semanales válidas de FactSet.", "metrics": {}, "series": []}
    dates = pd.DatetimeIndex(weekly["fecha_efectiva"])
    prices = weekly["price_clean"].to_numpy(dtype=float)
    eps = weekly["eps"].to_numpy(dtype=float)
    pes = weekly["forward_pe"].to_numpy(dtype=float)
    forecast = weekly["ret_clean"].to_numpy(dtype=float)
    target = weekly["target_price_12m"].to_numpy(dtype=float)
    back = dates.get_indexer(dates - pd.DateOffset(months=12), method="nearest", tolerance=pd.Timedelta(days=7))
    pairs = []
    for index, base in enumerate(back):
        if base < 0 or not np.isfinite(forecast[base]) or not np.isfinite(prices[index]) or not np.isfinite(prices[base]):
            continue
        pairs.append({
            "date": dates[index].strftime("%Y-%m-%d"),
            "actual": (prices[index] / prices[base] - 1) * 100,
            "forecast": forecast[base],
        })
    series, price_series, pe_historical = compilar_historico_ganancias_sp500(df, df)
    if not series or not price_series:
        return {"error": "No se pudo compilar la base histórica de ganancias esperadas.", "metrics": {}, "series": []}
    # Ganancia pasada: EPS reportado de cuatro trimestres de Shiller, con tres meses de rezago.
    if not os.path.isfile(SP500_SHILLER_EARNINGS_CSV) or not os.path.isfile(SP500_PRICE_CSV):
        raise RuntimeError("Falta el histórico Shiller o el cierre mensual del S&P 500 para Ganancia pasada.")
    shiller_eps = pd.read_csv(SP500_SHILLER_EARNINGS_CSV)
    precios_pasados = pd.read_csv(SP500_PRICE_CSV)
    past_series = construir_serie_pasada_shiller_sp500(shiller_eps, precios_pasados)
    if len(past_series) < 500:
        raise RuntimeError("La Ganancia pasada de Shiller no supera la validación mínima de cobertura.")
    if not os.path.isfile(SP500_DIVIDENDOS_CSV):
        raise RuntimeError("Falta el histórico de dividendos Shiller para completar el retorno total previo a SPY.")
    dividendos = pd.read_csv(SP500_DIVIDENDOS_CSV)
    if not {"fecha", "dividendo_anualizado"}.issubset(dividendos.columns):
        raise RuntimeError("El histórico de dividendos Shiller no contiene fecha y dividendo anualizado.")
    dividendos["fecha"] = pd.to_datetime(dividendos["fecha"], errors="coerce")
    dividendos["dividendo_anualizado"] = pd.to_numeric(dividendos["dividendo_anualizado"], errors="coerce")
    dividendos = dividendos.dropna(subset=["fecha", "dividendo_anualizado"]).copy()
    dividendos["periodo"] = dividendos["fecha"].dt.to_period("M")
    if len(dividendos) != 168 or dividendos["fecha"].min() > pd.Timestamp("1979-01-01") or dividendos["fecha"].max() < pd.Timestamp("1992-12-01"):
        raise RuntimeError("La serie Shiller de dividendos debe cubrir los 168 meses de 1979–1992.")
    dividendos_por_mes = dividendos.set_index("periodo")["dividendo_anualizado"].to_dict()
    for fila in price_series:
        periodo = pd.Timestamp(fila["date"]).to_period("M")
        dividendo = dividendos_por_mes.get(periodo)
        precio = float(fila.get("price") or 0)
        if dividendo is not None and precio > 0 and pd.Timestamp(fila["date"]) < pd.Timestamp("1993-01-01"):
            fila["dividend_yield_pct"] = float(dividendo / precio * 100)
    # Conserva los percentiles móviles históricos que consumen otros análisis:
    # se calculan sobre observaciones FactSet reales, nunca sobre líneas interpoladas.
    for observacion in series:
        p10 = p50 = p90 = None
        if observacion["source"] == "FactSet":
            fecha_obs = pd.Timestamp(observacion["date"])
            muestra = pes[(dates > fecha_obs - pd.Timedelta(days=1826)) & (dates <= fecha_obs)]
            if len(muestra) >= 52:
                p10 = float(np.quantile(muestra, 0.10))
                p50 = float(np.quantile(muestra, 0.50))
                p90 = float(np.quantile(muestra, 0.90))
        observacion.update({
            "p10": _numero_sp500(p10, 2),
            "p50": _numero_sp500(p50, 2),
            "p90": _numero_sp500(p90, 2),
        })
    latest_date = dates[-1]
    latest_row = weekly.iloc[-1]
    current_price, current_eps, current_pe = prices[-1], eps[-1], pes[-1]
    valuation_band = construir_banda_pg_forward_sp500(series, current_eps)
    tasas_banda = pd.read_csv(SP500_UST10Y_CSV) if os.path.isfile(SP500_UST10Y_CSV) else pd.DataFrame()
    brecha_band = construir_banda_brecha_sp500(series, tasas_banda)
    # Empareja el EPS trailing con tasas publicadas previas, sin interpolar ni arrastrar más de cinco días.
    past_brecha_band = {"series_ust1y": [], "series_ust5y": [], "series_ust10y": [], "series_tbill3m": []}
    if past_series and not tasas_banda.empty and {"fecha", "ust1y_pct", "ust5y_pct", "ust10y_pct", "tbill3m_pct"}.issubset(tasas_banda.columns):
        past_frame = pd.DataFrame(past_series)
        past_frame["fecha"] = pd.to_datetime(past_frame["date"], errors="coerce")
        tasas_past = tasas_banda.copy()
        tasas_past["fecha"] = pd.to_datetime(tasas_past["fecha"], errors="coerce")
        for campo in ("ust1y_pct", "ust5y_pct", "ust10y_pct", "tbill3m_pct"):
            tasas_past[campo] = pd.to_numeric(tasas_past[campo], errors="coerce")
        tasas_past = tasas_past.dropna(subset=["fecha"]).sort_values("fecha")
        past_frame = pd.merge_asof(past_frame.sort_values("fecha"), tasas_past, on="fecha", direction="backward", tolerance=pd.Timedelta(days=5))
        for plazo in ("1y", "5y", "10y"):
            past_frame[f"brecha_ust{plazo}_pp"] = past_frame["eps"] / past_frame["price"] * 100 - past_frame[f"ust{plazo}_pct"]
        past_frame = past_frame.drop(columns=["fecha"]).astype(object)
        past_series = past_frame.where(pd.notna(past_frame), None).to_dict(orient="records")
        past_brecha_band = construir_banda_brecha_sp500(past_series, tasas_banda)
    decomposition = descomponer_precio_eps_pg_sp500(series)
    ust1y_series, ust5y_series, ust10y_series, tbill3m_series = [], [], [], []
    if os.path.isfile(SP500_UST10Y_CSV):
        try:
            tasas_publicadas = pd.read_csv(SP500_UST10Y_CSV)
            if "fecha" in tasas_publicadas.columns:
                tasas_publicadas["fecha"] = pd.to_datetime(tasas_publicadas["fecha"], errors="coerce")
                for columna in ("ust1y_pct", "ust5y_pct", "ust10y_pct", "tbill3m_pct"):
                    if columna not in tasas_publicadas.columns:
                        tasas_publicadas[columna] = np.nan
                    tasas_publicadas[columna] = pd.to_numeric(tasas_publicadas[columna], errors="coerce")
                tasas_publicadas = tasas_publicadas.dropna(subset=["fecha"]).sort_values("fecha")
                ust1y_series = [{"date": f.fecha.strftime("%Y-%m-%d"), "ust1y_pct": float(f.ust1y_pct)}
                                for f in tasas_publicadas.itertuples(index=False)
                                if pd.notna(f.ust1y_pct) and np.isfinite(f.ust1y_pct)]
                ust5y_series = [{"date": f.fecha.strftime("%Y-%m-%d"), "ust5y_pct": float(f.ust5y_pct)}
                                for f in tasas_publicadas.itertuples(index=False)
                                if pd.notna(f.ust5y_pct) and np.isfinite(f.ust5y_pct)]
                ust10y_series = [{"date": f.fecha.strftime("%Y-%m-%d"), "ust10y_pct": float(f.ust10y_pct)}
                                 for f in tasas_publicadas.itertuples(index=False)
                                 if pd.notna(f.ust10y_pct) and np.isfinite(f.ust10y_pct)]
                tbill3m_series = [{"date": f.fecha.strftime("%Y-%m-%d"), "tbill3m_pct": float(f.tbill3m_pct)}
                                  for f in tasas_publicadas.itertuples(index=False)
                                  if pd.notna(f.tbill3m_pct) and np.isfinite(f.tbill3m_pct)]
        except (OSError, ValueError, KeyError, pd.errors.ParserError):
            ust1y_series, ust5y_series, ust10y_series = [], [], []
    curva_forward = {}
    if os.path.isfile(SP500_FORWARD_CURVE_CSV):
        try:
            curva_forward = _curva_forward_tesoro_para_spx(
                pd.read_csv(SP500_FORWARD_CURVE_CSV), latest_date
            )
        except (OSError, ValueError, KeyError, pd.errors.ParserError):
            curva_forward = {}
    ultimo_brecha = brecha_band["series"][-1] if brecha_band.get("series") else {}
    ultimo_brecha_1y = brecha_band["series_ust1y"][-1] if brecha_band.get("series_ust1y") else {}
    pe_window = pes[np.isfinite(pes)]
    pe_window_5y = pes[dates > latest_date - pd.Timedelta(days=1826)]
    pe_historical = np.asarray(pe_historical, dtype=float)
    pe_historical = pe_historical[np.isfinite(pe_historical) & (pe_historical > 0)]
    pe_rank = float(np.mean(pe_historical <= current_pe) * 100) if len(pe_historical) else None
    pe_p10 = float(np.quantile(pe_window_5y, 0.10)) if len(pe_window_5y) >= 52 else None
    pe_p50 = float(np.quantile(pe_window_5y, 0.50)) if len(pe_window_5y) >= 52 else None
    pe_p90 = float(np.quantile(pe_window_5y, 0.90)) if len(pe_window_5y) >= 52 else None
    recent_targets = weekly.dropna(subset=["target_price_12m"])
    if len(recent_targets) and (latest_date - recent_targets.iloc[-1]["fecha_efectiva"]).days <= 21:
        target_now = float(recent_targets.iloc[-1]["target_price_12m"])
    else:
        target_now = None
    target_return = (target_now / current_price - 1) * 100 if target_now else None
    latest_growth = pd.to_numeric(pd.Series([latest_row["g_cy1"]]), errors="coerce").iloc[0]
    growth_missing = pd.isna(latest_growth)
    g1 = float(latest_growth) if not growth_missing else None
    if g1 is None:
        g1 = (current_eps / eps[-53] - 1) * 100 if len(eps) > 53 else 0.0
    weight = (pd.Timestamp(year=latest_date.year, month=12, day=31) - latest_date).days / 365
    rate_cy1 = 1 + g1 / 100
    rate_cy2 = rate_cy1  # FactSet no publica CY+2; se mantiene el crecimiento de CY+1.
    eps_factor = rate_cy1 * (weight + (1 - weight) * rate_cy2) / (weight + (1 - weight) * rate_cy1)
    eps_future = current_eps * eps_factor
    projection = []
    if target_now:
        end = latest_date + pd.DateOffset(months=12)
        for step in range(13):
            point = latest_date + (end - latest_date) * (step / 12)
            fraction = step / 12
            projected_price = np.exp(np.log(current_price) + fraction * (np.log(target_now) - np.log(current_price)))
            projected_eps = np.exp(np.log(current_eps) + fraction * np.log(eps_factor))
            projection.append({
                "date": point.strftime("%Y-%m-%d"),
                "price": _numero_sp500(projected_price, 2),
                "eps": _numero_sp500(projected_eps, 2),
                "pe": _numero_sp500(projected_price / projected_eps, 2),
            })
    brecha_projection = []
    def ultima_tasa_diaria(serie, campo):
        fecha_maxima = latest_date.strftime("%Y-%m-%d")
        candidatas = [r for r in serie if r.get("date") and r["date"] <= fecha_maxima]
        if not candidatas:
            return None
        fecha_tasa = pd.Timestamp(candidatas[-1]["date"])
        if (latest_date - fecha_tasa).days > 5:
            return None
        return float(candidatas[-1][campo])

    tasa_actual_1y = ultima_tasa_diaria(ust1y_series, "ust1y_pct")
    tasa_actual_5y = ultima_tasa_diaria(ust5y_series, "ust5y_pct")
    tasa_actual_10y = ultima_tasa_diaria(ust10y_series, "ust10y_pct")
    if projection and curva_forward:
        for punto in projection:
            fraccion = max(0.0, min(1.0, (pd.Timestamp(punto["date"]) - latest_date).days / 365.25))
            rendimiento_ganancias = float(punto["eps"]) / float(punto["price"]) * 100
            tasa1 = (
                tasa_actual_1y + fraccion * (curva_forward["ust1y_pct"] - tasa_actual_1y)
                if tasa_actual_1y is not None else None
            )
            tasa5 = (
                tasa_actual_5y + fraccion * (curva_forward["ust5y_pct"] - tasa_actual_5y)
                if tasa_actual_5y is not None else None
            )
            tasa10 = (
                tasa_actual_10y + fraccion * (curva_forward["ust10y_pct"] - tasa_actual_10y)
                if tasa_actual_10y is not None else None
            )
            brecha_projection.append({
                "date": punto["date"],
                "ust1y_pct": _numero_sp500(tasa1, 6) if tasa1 is not None else None,
                "ust5y_pct": _numero_sp500(tasa5, 6) if tasa5 is not None else None,
                "ust10y_pct": _numero_sp500(tasa10, 6) if tasa10 is not None else None,
                "brecha_ust1y_pp": _numero_sp500(rendimiento_ganancias - tasa1, 6) if tasa1 is not None else None,
                "brecha_ust5y_pp": _numero_sp500(rendimiento_ganancias - tasa5, 6) if tasa5 is not None else None,
                "brecha_ust10y_pp": _numero_sp500(rendimiento_ganancias - tasa10, 6) if tasa10 is not None else None,
            })
    pair_frame = pd.DataFrame(pairs)
    mae = float((pair_frame["actual"] - pair_frame["forecast"]).abs().mean()) if len(pair_frame) else None
    annual_pairs = pares_anuales_no_superpuestos_sp500(weekly)
    annual_stats = estadistica_correlacion_sp500([p["eps_pct"] for p in annual_pairs], [p["price_pct"] for p in annual_pairs])
    annual_lag_stats = estadistica_correlacion_sp500([p["eps_pct"] for p in annual_pairs[:-1]], [p["price_pct"] for p in annual_pairs[1:]])
    valuation_returns = cargar_analisis_valoracion_sp500()
    valuation_returns["current_pe"] = _numero_sp500(current_pe, 2)
    checked_date = ultimo_dia_chequeado_sp500()
    source_url = str(latest_row.get("url", ""))
    source_link = ""
    if re.fullmatch(r"https://advantage\.factset\.com/hubfs/Website/Resources%20Section/Research%20Desk/Earnings%20Insight/EarningsInsight_\d{6}[AB]?\.pdf", source_url):
        source_link = f' · <a href="{escape(source_url, quote=True)}" target="_blank" rel="noopener">informe más reciente</a>'
    revisions = []
    fechas_informes = pd.DatetimeIndex(df["fecha_efectiva"])
    ganancias_informes = pd.to_numeric(df["eps"], errors="coerce").to_numpy(dtype=float)
    for horizon in (7, 30, 90, 180, 365):
        cutoff = latest_date - pd.Timedelta(days=horizon)
        candidates = np.flatnonzero(fechas_informes <= cutoff)
        if len(candidates):
            base_index = int(candidates[-1])
            base_eps = ganancias_informes[base_index]
            if np.isfinite(base_eps) and base_eps > 0:
                revisions.append({"days": horizon, "from": fechas_informes[base_index].strftime("%Y-%m-%d"),
                                  "elapsed_days": int((latest_date - fechas_informes[base_index]).days),
                                  "base_eps": _numero_sp500(base_eps, 2), "latest_eps": _numero_sp500(current_eps, 2),
                                  "change_pct": _numero_sp500((current_eps / base_eps - 1) * 100, 2)})
    notes = (
        "Fuentes: <a href=\"https://www.factset.com/earningsinsight\" target=\"_blank\" rel=\"noopener\">FactSet Earnings Insight</a>"
        + source_link
        + ". La expectativa de ganancias a doce meses se muestra por fuente: Yardeni Operating (36 muestras trimestrales aproximadas desde 1979), FED/LSEG tabular (353 observaciones mensuales desde enero de 1988 hasta mayo de 2017), LSEG mensual para meses posteriores sin cierre FactSet verificable y FactSet semanal/bi-semanal. En FactSet, si el PDF identifica el cierre de mercado, ésa es la fecha efectiva y la publicación se conserva por separado. Si no lo identifica y no existe LSEG mensual válido, se usa el EPS del último informe del mes con precio ^GSPC y tasas DGS1/DGS5/DGS10 del mismo cierre mensual verificado; la fecha del informe se mantiene separada. "
        + "Los ocho puntos Yardeni 1988–1989 y los 113 meses FED/LSEG solapados con FactSet se conservan como controles; Yardeni 1979–1987 aporta la semilla trimestral aproximada de los estadísticos de Brecha. "
        + "No se calibran niveles entre proveedores porque las definiciones difieren. La línea conecta observaciones originales mediante interpolación lineal solo visual; no se crean registros sintéticos ni se usan interpolaciones en estadísticas. "
        + "Brecha se calcula con la ganancia esperada, el cierre del S&P 500 y el rendimiento equivalente de inversión de DTB3 en la misma fecha. La señal y la posición defensiva del backtest utilizan esa misma tasa fija de la Letra del Tesoro de Estados Unidos a 3 meses. En 1979–1987 se utiliza la muestra Yardeni trimestral aproximada; en 1988–mayo de 2017, FED/LSEG mensual; desde junio de 2017, FactSet con cierre explícito o LSEG al cierre mensual. Si ninguno está disponible, el EPS del último informe FactSet del mes puede anclarse al último cierre mensual ^GSPC y a las tasas disponibles, con fechas de informe y cierre diferenciadas. "
        + "La clasificación estadística se inicia con las muestras trimestrales aproximadas de Yardeni 1979–1987; desde 1988 usa FED/LSEG y FactSet mensuales, con prioridad FactSet. Los percentiles y la mediana se calculan sobre la totalidad del histórico disponible de la serie seleccionada y solo utilizan observaciones reales. Compra y Venta se activan por cruces de umbrales absolutos configurables; los percentiles y la mediana son descriptivos y no generan señales. "
        + "Las revisiones muestran los días calendario reales entre la fecha del informe anterior disponible y la última observación. "
        + ("Cuando falta la previsión de crecimiento del siguiente año calendario, se aproxima con la variación interanual de la ganancia por acción prevista. " if growth_missing else "")
        + "La proyección de precio y ganancia combina el objetivo vigente (hasta 21 días) con la ganancia esperada. La Brecha se proyecta hasta doce meses desde el precio y EPS actuales, manteniendo constante el último rendimiento equivalente de inversión de DTB3 disponible. La proyección se muestra separada: no interviene en señales, backtest ni percentiles. Las curvas P10/P50/P90 y la mediana terminan en la última observación real. La proyección y las estimaciones no garantizan resultados futuros. No es asesoramiento financiero."
    )
    metrics = {
        "price": _numero_sp500(current_price, 2), "eps": _numero_sp500(current_eps, 2),
        "pe": _numero_sp500(current_pe, 2), "pe_rank": _numero_sp500(pe_rank, 1),
        "pe_p10": _numero_sp500(pe_p10, 2), "pe_p50": _numero_sp500(pe_p50, 2),
        "pe_p90": _numero_sp500(pe_p90, 2),
        "brecha_pp": _numero_sp500(ultimo_brecha.get("brecha_pp"), 6),
        "ust1y_pct": _numero_sp500(ultimo_brecha_1y.get("ust_pct"), 6),
        "ust5y_pct": _numero_sp500(brecha_band["series_ust5y"][-1].get("ust_pct"), 6) if brecha_band.get("series_ust5y") else None,
        "ust10y_pct": _numero_sp500(ultimo_brecha.get("ust_pct"), 6),
        "brecha_ust1y_pp": _numero_sp500(ultimo_brecha_1y.get("brecha_pp"), 6),
        "brecha_ust10y_pp": _numero_sp500(ultimo_brecha.get("brecha_pp"), 6),
        "brecha_percentil": _numero_sp500(ultimo_brecha.get("percentil"), 1),
        "brecha_categoria": ultimo_brecha.get("categoria"),
        "rendimiento_ganancias_pct": _numero_sp500(ultimo_brecha.get("rendimiento_ganancias_pct"), 6),
        "brecha_date": ultimo_brecha.get("date"),
        "target": _numero_sp500(target_now, 2), "target_return": _numero_sp500(target_return, 2),
        "eps_12m": _numero_sp500(eps_future, 2),
        "pe_12m": _numero_sp500(target_now / eps_future, 2) if target_now and eps_future > 0 else None,
        "r2": _numero_sp500(annual_stats.get("r2"), 3),
        "mae": _numero_sp500(mae, 2), "pairs": len(pairs),
    }
    daily_price_series = []
    if os.path.isfile(SP500_PRICE_DAILY_CSV):
        diario = pd.read_csv(SP500_PRICE_DAILY_CSV)
        if {"fecha", "precio"}.issubset(diario.columns):
            diario["fecha"] = pd.to_datetime(diario["fecha"], errors="coerce")
            diario["precio"] = pd.to_numeric(diario["precio"], errors="coerce")
            diario = diario.dropna(subset=["fecha", "precio"]).query("precio > 0").sort_values("fecha")
            daily_price_series = [{"date": fila.fecha.strftime("%Y-%m-%d"), "price": float(fila.precio)} for fila in diario.itertuples(index=False)]
    error = update_error or ""
    if checked_date:
        notes += f" Última revisión automática: {checked_date}."
    if error:
        notes += " La actualización diaria no se completó; se conserva el histórico validado."
    return {
        "error": error, "latest": latest_date.strftime("%d/%m/%Y"),
        "report_date": pd.Timestamp(latest_row["fecha"]).strftime("%d/%m/%Y"),
        "market_date_verified": bool(pd.notna(latest_row.get("fecha_precio"))),
        "source_url": source_url,
        "from": pd.to_datetime(series[0]["date"]).strftime("%d/%m/%Y"),
        "to": latest_date.strftime("%d/%m/%Y"),
        "count": len(series), "updated": checked_date, "metrics": metrics,
        "series": series, "past_series": past_series, "price_series": price_series, "daily_price_series": daily_price_series,
        "brecha_band": brecha_band, "past_brecha_band": past_brecha_band,
        "ust1y_series": ust1y_series, "ust5y_series": ust5y_series, "ust10y_series": ust10y_series, "tbill3m_series": tbill3m_series,
        "brecha_band": brecha_band, "projection": projection,
        "brecha_projection": brecha_projection, "forward_curve": curva_forward, "pairs": pairs,
        "annual_pairs": annual_pairs, "annual_stats": annual_stats,
        "annual_lag_stats": annual_lag_stats, "valuation_returns": valuation_returns,
        "valuation_band": valuation_band, "decomposition": decomposition,
        "revisions": revisions,
        "pe_window": [_numero_sp500(value, 3) for value in pe_window],
        "notes": notes,
    }

def preparar_datos_sp500(refrescar=False):
    errores = []
    if refrescar:
        error_shiller = actualizar_serie_pasada_shiller_sp500()
        if error_shiller:
            if os.path.isfile(SP500_SHILLER_EARNINGS_CSV):
                print("Se conserva el histórico Shiller validado: " + error_shiller)
            else:
                errores.append(error_shiller)
        try:
            error_factset = actualizar_informes_sp500()
            if error_factset:
                errores.append(error_factset)
        except requests.RequestException as exc:
            errores.append(f"No se pudo consultar FactSet: {type(exc).__name__}: {exc}")
        # El backfill histórico es exploratorio y manual: los 429 no deben
        # provocar un reintento diario dentro del refresco normal de la cartera.
        if os.environ.get("SP500_BACKFILL_ENABLED") == "1":
            try:
                avance = actualizar_backfill_factset_historico(max_dias=30)
                if avance.get("error"):
                    errores.append(avance["error"])
            except Exception as exc:
                errores.append(f"Backfill FactSet histórico: {type(exc).__name__}: {str(exc)[:180]}")
    falta_fecha_cierre = True
    if os.path.isfile(SP500_PRICE_CSV):
        try:
            falta_fecha_cierre = "fecha_cierre" not in pd.read_csv(SP500_PRICE_CSV, nrows=1).columns
        except (OSError, ValueError, pd.errors.ParserError):
            falta_fecha_cierre = True
    if refrescar or falta_fecha_cierre or not (os.path.isfile(SP500_FORWARD_PE_CSV) and os.path.isfile(SP500_PRICE_CSV)):
        error_series = actualizar_series_valoracion_sp500()
        if error_series:
            errores.append(error_series)
    falta_dgs5 = True
    if os.path.isfile(SP500_UST10Y_CSV):
        try:
            falta_dgs5 = "ust5y_pct" not in pd.read_csv(SP500_UST10Y_CSV, nrows=1).columns
        except (OSError, ValueError, pd.errors.ParserError):
            falta_dgs5 = True
    falta_tbill3m = True
    if os.path.isfile(SP500_UST10Y_CSV):
        try:
            historico_tbill = pd.read_csv(SP500_UST10Y_CSV, usecols=["fecha", "tbill3m_pct"])
            fechas_tbill = pd.to_datetime(historico_tbill.loc[pd.to_numeric(historico_tbill["tbill3m_pct"], errors="coerce").notna(), "fecha"], errors="coerce").dropna()
            falta_tbill3m = len(fechas_tbill) < 8000 or fechas_tbill.min() > pd.Timestamp("1954-01-04")
        except (OSError, ValueError, KeyError, pd.errors.ParserError):
            falta_tbill3m = True
    falta_forward5 = True
    if os.path.isfile(SP500_FORWARD_CURVE_CSV):
        try:
            falta_forward5 = "fwd_ust5y_1y_pct" not in pd.read_csv(SP500_FORWARD_CURVE_CSV, nrows=1).columns
        except (OSError, ValueError, pd.errors.ParserError):
            falta_forward5 = True
    if (refrescar or falta_dgs5 or falta_tbill3m or falta_forward5 or not os.path.isfile(SP500_UST10Y_CSV)
            or not os.path.isfile(SP500_FORWARD_CURVE_CSV)):
        error_tasa = actualizar_tasa_ust10y_sp500()
        if error_tasa:
            errores.append(error_tasa)
    return procesar_datos_sp500("; ".join(errores) or None)


def actualizar_fila_fecha_sp500(payload):
    payload["fechas"] = re.sub(
        r"<tr><td>S(?:&amp;|&)P 500 · (?:FactSet|Ganancias esperadas|valuación y retorno del precio)</td>.*?</tr>",
        "",
        payload["fechas"],
        flags=re.I,
    )
    spx = payload.get("SPX", {})
    ultima = escape(str(spx.get("latest") or "s/d"))
    chequeo = escape(str(spx.get("updated") or "s/d"))
    payload["fechas"] += (
        f"<tr><td>S&amp;P 500 · Ganancias esperadas</td><td>{ultima}</td>"
        f"<td>Ganancia esperada a doce meses; Brecha experimental con DTB3, convertida a rendimiento equivalente de inversión y emparejada por fecha efectiva; último chequeo FactSet {chequeo}</td></tr>"
    )
    analisis = spx.get("valuation_returns", {})
    desde = escape(str(analisis.get("from") or "s/d"))
    hasta = escape(str(analisis.get("to") or "s/d"))
    payload["fechas"] += (
        f"<tr><td>S&amp;P 500 · valuación y retorno del precio</td><td>{desde}—{hasta}</td>"
        "<td>P/E mensual LSEG/IBES · índice de precio ^GSPC de Yahoo Finance, sin dividendos</td></tr>"
    )


def resultados_brk_validos(datos):
    if not isinstance(datos, dict) or datos.get("err") or datos.get("unidad") != "US$ millones":
        return False
    periodo = re.fullmatch(r"Q([1-3]) (\d{4})", str(datos.get("periodo", "")))
    if not periodo or datos.get("comparacion") != f"Q{periodo.group(1)} {int(periodo.group(2)) - 1}":
        return False
    trimestre, anio = int(periodo.group(1)), int(periodo.group(2))
    mes, dia = {1: (3, 31), 2: (6, 30), 3: (9, 30)}[trimestre]
    if datos.get("corte") != f"{anio}-{mes:02d}-{dia:02d}":
        return False
    if not re.fullmatch(r"https://www\.berkshirehathaway\.com/[^?#]+\.pdf(?:\?[^#]*)?", str(datos.get("fuente", "")), re.I):
        return False
    actuales, anteriores = datos.get("actual"), datos.get("anterior")
    if not all(
        isinstance(valores, dict)
        and all(
            isinstance(valores.get(clave), (int, float))
            and not isinstance(valores.get(clave), bool)
            and np.isfinite(valores[clave])
            for clave in BRK_FILAS_RESULTADOS
        )
        for valores in (actuales, anteriores)
    ):
        return False
    segmentos = datos.get("segmentos")
    if not isinstance(segmentos, list) or [x.get("nombre") for x in segmentos if isinstance(x, dict)] != list(BRK_SEGMENTOS):
        return False
    if any(
        not isinstance(x, dict)
        or any(
            not isinstance(x.get(campo), (int, float))
            or isinstance(x.get(campo), bool)
            or not np.isfinite(x[campo])
            for campo in ("actual", "anterior")
        )
        for x in segmentos
    ):
        return False
    for valores, campo in ((actuales, "actual"), (anteriores, "anterior")):
        segmentos_periodo = [x[campo] for x in segmentos]
        checks = (
            (sum(segmentos_periodo), valores["ingresos"]),
            (valores["ingresos"] - valores["gastos"] + valores["ganancias_inversion"], valores["antes_equity"]),
            (valores["antes_equity"] + valores["equity"], valores["antes_impuestos"]),
            (valores["antes_impuestos"] - valores["impuestos"], valores["neto"]),
            (valores["neto"] - valores["no_controlantes"], valores["atribuible"]),
        )
        if any(not np.isclose(observado, esperado, atol=1.0, rtol=0) for observado, esperado in checks):
            return False
    operativo = actuales["ingresos"] - actuales["gastos"]
    no_negativos = all(x["actual"] >= 0 for x in segmentos)
    puente = all(actuales[k] >= 0 for k in (
        "ingresos", "gastos", "antes_equity", "ganancias_inversion", "equity",
        "antes_impuestos", "impuestos", "neto", "no_controlantes", "atribuible",
    )) and operativo >= 0 and no_negativos
    return (
        isinstance(datos.get("operativo"), (int, float))
        and np.isfinite(datos["operativo"])
        and np.isclose(datos["operativo"], operativo, atol=1.0, rtol=0)
        and datos.get("segmentos_no_negativos") is no_negativos
        and datos.get("puente_completo") is puente
    )

def resultados_brk_con_respaldo(error):
    mensaje = f"{type(error).__name__}: {error}"[:240]
    if not os.path.exists(CACHE_DATOS):
        return {"err": mensaje}
    previo = leer_cache()["BRK_FIN"]
    if not resultados_brk_validos(previo):
        return {"err": mensaje}
    try:
        validar_balance_brk(previo.get("balance"))
    except Exception:
        return {"err": mensaje + " No existe un balance oficial previo validado."}
    return {**previo, "actualizacion_error": mensaje}

def normalizar_directorio_html(fragmento):
    # Ordena alfabéticamente y sustituye destinos antiguos por las URL canónicas verificadas.
    if not re.search(r"<(?:li|div)\b", fragmento, re.I):
        return fragmento
    from lxml import etree, html as lxml_html
    raiz = lxml_html.fragment_fromstring(fragmento, create_parent="div")
    for enlace in raiz.xpath(".//a[@href]"):
        enlace.set("href", url_subsidiaria_canonica(enlace.get("href")))
        enlace.set("target", "_blank")
        enlace.set("rel", "noopener noreferrer")
    items = raiz.xpath(".//li[.//a[@href]]")
    if items:
        items.sort(key=lambda nodo: clave_alfabetica_subs(nodo.xpath(".//a[@href]")[0].text_content()))
        return "".join(etree.tostring(item, encoding="unicode", method="html") for item in items)
    enlaces = [(a.text_content().strip(), a.get("href", "")) for a in raiz.xpath(".//a[@href]")]
    if not enlaces:
        return fragmento
    enlaces = sorted(enlaces, key=lambda item: clave_alfabetica_subs(item[0]))
    return "".join(
        f'<li><a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{escape(nombre)}</a></li>'
        for nombre, url in enlaces if nombre and url
    )


def leer_citas_buffett():
    # Diferencia citas traducidas de lecciones editoriales no literales; ambas requieren fuente primaria.
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "buffett_citas.json")
    with open(ruta, "r", encoding="utf-8") as archivo:
        citas = json.load(archivo)
    if not isinstance(citas, list) or len(citas) < 40:
        raise RuntimeError("El banco editorial de Buffett debe contener al menos 40 entradas.")
    ids = [c.get("id") for c in citas if isinstance(c, dict)]
    if len(ids) != len(citas) or len(ids) != len(set(ids)):
        raise RuntimeError("El banco de citas contiene registros inválidos o identificadores repetidos.")
    obligatorios = ("id", "text", "year", "kind", "source", "url")
    dominios_primarios = {
        "berkshirehathaway.com", "www.berkshirehathaway.com",
        "buffett.cnbc.com", "www.nytimes.com",
        "www.hbomax.com", "hbomax.com",
        "fortune.com", "business.columbia.edu",
        "www.ivey.uwo.ca", "ivey.uwo.ca",
        "rbcpa.com", "www.rbcpa.com", "sec.gov", "www.sec.gov",
    }
    tipos_permitidos = {"traducción", "lección editorial"}
    textos = []
    for cita in citas:
        if any(not cita.get(k) for k in obligatorios):
            raise RuntimeError("Cada entrada debe tener texto, año, tipo, fuente y enlace.")
        url = str(cita["url"])
        dominio = url.split("/")[2].lower() if url.startswith("https://") and len(url.split("/")) > 2 else ""
        if cita["kind"] not in tipos_permitidos or dominio not in dominios_primarios:
            raise RuntimeError("Solo se admiten citas traducidas o lecciones editoriales con fuentes primarias autorizadas.")
        if not isinstance(cita["year"], int):
            raise RuntimeError(f"La entrada {cita['id']} debe tener un año numérico.")
        cantidad_palabras = len(str(cita["text"]).split())
        if cantidad_palabras > 25:
            raise RuntimeError(f"La entrada {cita['id']} tiene {cantidad_palabras} palabras; el máximo es 25.")
        if cita["kind"] == "lección editorial":
            if cita["source"] == "Carta a los accionistas":
                if (
                    dominio not in {"berkshirehathaway.com", "www.berkshirehathaway.com"}
                    or not 1977 <= cita["year"] <= 2024
                ):
                    raise RuntimeError("Cada lección de una carta debe enlazar la carta oficial correspondiente.")
            elif dominio not in {
                "berkshirehathaway.com", "www.berkshirehathaway.com",
                "buffett.cnbc.com", "www.nytimes.com",
                "fortune.com", "business.columbia.edu",
                "www.ivey.uwo.ca", "ivey.uwo.ca",
                "rbcpa.com", "www.rbcpa.com", "sec.gov", "www.sec.gov",
            }:
                raise RuntimeError("Las lecciones editoriales adicionales deben enlazar una fuente primaria autorizada.")
        localizador = cita.get("locator")
        if localizador is not None and (
            not isinstance(localizador, str) or not localizador.strip() or len(localizador) > 160
        ):
            raise RuntimeError(f"La entrada {cita['id']} tiene un localizador inválido.")
        if cita["source"] in {
            "Carta a socios · Buffett Partnership",
            "Conferencia y Q&A · University of Florida",
            "Prefacio · A Plain English Handbook · SEC",
        } and not localizador:
            raise RuntimeError(f"La entrada {cita['id']} debe incluir un localizador verificable.")
        normalizado = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(cita["text"])).strip()).casefold()
        textos.append(normalizado)
    if len(textos) != len(set(textos)):
        raise RuntimeError("El banco editorial contiene textos duplicados.")
    return citas


def normalizar_fechas_visibles(texto):
    """Migra fechas visibles heredadas a dd/mm/aaaa sin modificar fechas ISO."""
    def completar(match):
        fecha = match.group(0)
        formato = "%d/%m/%y" if len(fecha.rsplit("/", 1)[-1]) == 2 else "%d/%m/%Y"
        return datetime.strptime(fecha, formato).strftime("%d/%m/%Y")

    return re.sub(
        r"(?<!\d)\d{2}/\d{2}/(?:\d{2}|\d{4})(?!\d)",
        completar,
        str(texto or "")
    )



def renderizar_payload(payload, guardar_publico=False):
    subs_html = normalizar_directorio_html(payload["subs"])
    meta_ui = dict(payload["meta"])
    if meta_ui.get("consulta"):
        meta_ui["consulta"] = normalizar_fechas_visibles(meta_ui["consulta"])

    # Un único payload canónico para GitHub Pages y el caché del generador.
    payload_web = dict(payload)
    payload_web.setdefault("VOL", {"version": 1, "series": {"vix": []}, "sources": {}, "errors": []})
    payload_web["meta"] = meta_ui
    fechas_ui = metodologia_fechas(payload.get("fechas", ""))
    payload_web["fechas"] = fechas_ui
    payload_web["AYUDA_FUENTES"] = datos_fuentes_ayuda(fechas_ui)
    payload_web["CITAS_BUFFETT"] = leer_citas_buffett()
    serializado = json.dumps(payload_web, separators=(",", ":"), ensure_ascii=False)
    serializado_citas = json.dumps(payload_web["CITAS_BUFFETT"], separators=(",", ":"), ensure_ascii=False)
    import hashlib
    digest = hashlib.sha256(serializado.encode("utf-8")).hexdigest()
    digest_citas = hashlib.sha256(serializado_citas.encode("utf-8")).hexdigest()
    if guardar_publico and not EN_COLAB:
        os.makedirs(os.path.dirname(CACHE_DATOS), exist_ok=True)
        temporal = CACHE_DATOS + ".tmp"
        with open(temporal, "w", encoding="utf-8", newline="") as archivo:
            archivo.write(serializado)
        os.replace(temporal, CACHE_DATOS)
        # Publica una copia gzip determinista; el JSON plano queda como fallback universal.
        ruta_gzip = os.path.join(os.path.dirname(CACHE_DATOS), "ultima_publicacion.json.gz")
        temporal_gzip = ruta_gzip + ".tmp"
        comprimido = gzip.compress(serializado.encode("utf-8"), compresslevel=9, mtime=0)
        with open(temporal_gzip, "wb") as archivo:
            archivo.write(comprimido)
        os.replace(temporal_gzip, ruta_gzip)
        ruta_citas = os.path.join(os.path.dirname(CACHE_DATOS), "buffett_citas.json")
        temporal_citas = ruta_citas + ".tmp"
        with open(temporal_citas, "w", encoding="utf-8", newline="") as archivo:
            archivo.write(serializado_citas)
        os.replace(temporal_citas, ruta_citas)

    html = (HTML_T.replace("__PAYLOAD_SHA256__", digest).replace("__CITAS_SHA256__", digest_citas)
            .replace("__FECHAS__", fechas_ui).replace("__CRITERIOS__", metodologia_criterios())
            .replace("__SALVEDADES__", metodologia_salvedades()).replace("__COMPARATIVA__", metodologia_comparativa())
            .replace("__SUBS__", subs_html).replace("__TITULO_PRIVADOS__", payload["titulo_privados"])
             .replace("__OTROS_ETF__", json.dumps(ETFS_EXTRA, ensure_ascii=False, separators=(",", ":"))))

    # En Colab el HTML vive dentro de un iframe y no puede pedir el recurso bajo la ruta de Pages.
    # Se inyecta el mismo payload en memoria, sin publicar ni depender de una URL externa.
    if EN_COLAB:
        literal = json.dumps(payload_web, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
        marcador = "<script>\n(async function(){"
        html = html.replace(marcador, "<script>window.__IR_INLINE_PAYLOAD=" + literal + ";</script>\n" + marcador, 1)
    return html


def metodologia_fechas(fragmento):
    # Normaliza fechas nuevas y heredadas a dd/mm/aaaa sin alterar las fechas ISO internas.
    from lxml import etree, html as lxml_html

    fragmento = normalizar_fechas_visibles(fragmento)
    raiz = lxml_html.fragment_fromstring(fragmento, create_parent="div")
    enlaces = {
        "SPY · State Street": "https://www.ssga.com/ch/fr/intermediary/etfs/state-street-spdr-sp-500-etf-trust-spy",
        "QQQ · Invesco": "https://dng-api.invesco.com/cache/v1/accounts/en_US/shareclasses/QQQ/holdings/fund?idType=ticker&interval=monthly&productType=ETF",
        "BRK · acciones": "https://www.cnbc.com/berkshire-hathaway-portfolio/",
        "Yahoo Finance": "https://finance.yahoo.com/",
        "S&P 500 · FactSet": "https://www.factset.com/earningsinsight",
    }
    for fila in raiz.xpath(".//tr"):
        celdas = fila.xpath("./td")
        if len(celdas) < 3:
            continue
        fuente = celdas[0].text_content().strip()
        if fuente in enlaces:
            celdas[0].clear()
            ancla = etree.SubElement(celdas[0], "a")
            ancla.set("class", "source-link")
            ancla.set("href", enlaces[fuente])
            ancla.set("target", "_blank")
            ancla.set("rel", "noopener")
            ancla.text = fuente

        # El caché conserva el texto pero no los atributos; reconstruir la antigüedad dinámica.
        if fuente in ("SPY · State Street", "QQQ · Invesco", "Yahoo Finance", "BRK · acciones A/B"):
            fecha_texto = celdas[1].text_content().strip()
            m_fecha = re.match(r"(\d{2}/\d{2}/\d{4})", fecha_texto)
            if m_fecha:
                fecha = datetime.strptime(m_fecha.group(1), "%d/%m/%Y").date()
                fecha_iso = fecha.strftime("%Y-%m-%d")
                dias = max(0, (AHORA.date() - fecha).days)
                diaria = fuente in ("SPY · State Street", "QQQ · Invesco", "Yahoo Finance")
                umbral = 4 if diaria else None
                alerta = diaria and dias > umbral
                celdas[1].clear()
                celdas[1].text = m_fecha.group(1)
                edad = etree.SubElement(celdas[1], "span")
                edad.set("class", "w data-age" if alerta else "data-age")
                edad.set("data-date", fecha_iso)
                edad.set("data-threshold", str(umbral) if umbral is not None else "")
                edad.text = f" · {dias} d"

        if fuente != "BRK · acciones":
            continue
        fecha = celdas[1].text_content().strip()
        m = re.search(
            r"cantidades al (\d{2}/\d{2}/\d{4}) \(13F presentado el (\d{2}/\d{2}/\d{4})\), "
            r"valuadas al cierre del (\d{2}/\d{2}/\d{4})",
            fecha
        )
        if m:
            celdas[1].text = f"13F: {m.group(1)} · presentado {m.group(2)} · valuado {m.group(3)}"
        detalle = celdas[2].text_content().strip()
        m = re.search(r"Excepciones de fecha:\s*(.*)", detalle)
        if m:
            excepciones = [x.strip() for x in m.group(1).split(",") if x.strip()]
            celdas[2].clear()
            desplegable = etree.SubElement(celdas[2], "details")
            resumen = etree.SubElement(desplegable, "summary")
            resumen.text = f"{len(excepciones)} excepciones con fecha propia"
            lista = etree.SubElement(desplegable, "small")
            lista.text = " · ".join(excepciones)
        else:
            celdas[2].text = "Tenencias del último 13F; excepciones con fecha particular."
    return "".join(etree.tostring(nodo, encoding="unicode", method="html") for nodo in raiz)


def datos_fuentes_ayuda(fragmento):
    """Extrae fecha efectiva, descripción y URL de cada fuente para la ayuda contextual."""
    from lxml import html as lxml_html
    try:
        raiz = lxml_html.fragment_fromstring(metodologia_fechas(fragmento or ""), create_parent="div")
        salida = {}
        for fila in raiz.xpath(".//tr"):
            celdas = fila.xpath("./td")
            if len(celdas) < 3:
                continue
            nombre = celdas[0].text_content().strip()
            enlaces = celdas[0].xpath(".//a/@href")
            salida[nombre] = {
                "fecha": celdas[1].text_content().strip(),
                "detalle": celdas[2].text_content().strip(),
                "url": enlaces[0] if enlaces else None,
            }
        return salida
    except Exception:
        return {}

def metodologia_criterios():
    return ("<ul>"
        "<li><b>Ganancia prevista:</b> expectativa de ganancia a doce meses; se muestra en su nivel nominal.</li>"
        "<li><b>Brecha (experimental):</b> rendimiento de ganancias (ganancia futura / precio) menos el rendimiento equivalente de inversión de la Letra del Tesoro de Estados Unidos a 3 meses (DTB3). La tasa de señal y la posición defensiva son fijas. Compra y Venta se activan por cruces de umbrales absolutos configurables; los percentiles y la mediana histórica total son descriptivos y no generan operaciones. Se calculan sobre el histórico disponible de la serie seleccionada y solo utilizan observaciones reales.</li>"
        "<li><b>Alcance:</b> Brecha se extiende hasta la primera muestra trimestral Yardeni disponible de 1979 (Operating EPS digitalizado y aproximado); desde 1988 usa FED/LSEG mensual. Desde 2017 utiliza FactSet con cierre explícito o LSEG al cierre mensual; si faltan ambos, el último informe FactSet del mes puede combinarse con precio y tasa disponible del cierre mensual verificado, conservando la fecha del informe por separado. Yardeni aporta una semilla trimestral aproximada a los estadísticos desde 1979; su procedencia y calidad se identifican en el cursor. La proyección a doce meses mantiene constante el último rendimiento equivalente de inversión de DTB3 y no interviene en las señales, el backtest ni los percentiles. No es una prima de riesgo de acciones validada ni un pronóstico de retorno.</li>"
        "<li><b>Precio:</b> el gráfico muestra el índice S&amp;P 500 de precio, sin reinversión de dividendos. Para backtest y comparación anualizada se utiliza retorno total con dividendos netos reinvertidos al 65%, tanto en estrategia como en referencia. El P/G futuro se conserva en la auditoría de datos, pero la señal visible es Brecha.</li>"
        "</ul>")

def metodologia_salvedades():
    return ("<ul>"
        "<li>SPY: el XLSX Daily completo se contrasta cada mañana con la fecha y los diez pesos principales de Fund Top Holdings de State Street; NAV, precio y características generales del fondo tienen fechas distintas y no se usan como fecha de posiciones. QQQ solo se acepta con tabla completa cuya fecha efectiva coincida con All Holdings en Invesco.</li>"
        "<li>Las acciones públicas de BRK usan el último 13F disponible. El 13F es trimestral y puede presentarse hasta 45 días después del cierre del trimestre; su fecha no representa una falla de refresco diario. La capitalización de CNBC se verifica de forma independiente con acciones A+B del último 10-Q y cierres de ambas clases; el efectivo se concilia con el balance oficial.</li>"
        "<li>Sin datos inventados ni interpolados: ante una fuente inválida se conserva el último conjunto validado. Se contemplan feriados recurrentes y cierres anticipados de NYSE; los cierres extraordinarios requieren revisión.</li>"
        "</ul>")


def metodologia_comparativa():
    return ("<ul>"
        "<li><b>Retornos:</b> Yahoo Close (ajustado por splits) + 65% de las distribuciones registradas, reinvertidas en fecha ex. El 35% de retención supuesta es un supuesto del modelo aplicado a distribuciones, no al precio; no representa una retención fiscal individual. La regla general del <a href=\"https://www.irs.gov/individuals/international-taxpayers/federal-income-tax-withholding-and-reporting-on-other-kinds-of-us-source-income-paid-to-nonresident-aliens\" target=\"_blank\" rel=\"noopener\">IRS</a> para dividendos estadounidenses pagados a no residentes es 30%, salvo reducción por tratado.</li>"
        "<li><b>Objetivo:</b> maximizar el cociente entre rendimiento anual y volatilidad negativa anualizada, calculada sobre retornos diarios inferiores a 0%; cartera sin posiciones vendidas.</li>"
        "<li><b>Muestra:</b> período de ajuste configurable de 0% a 90%, en pasos de 10% (70% por defecto). Con 0% no hay optimización ni tramo de prueba.</li>"
        "<li><b>Ejecución:</b> rebalanceo anual y fricción de 0,1815% sobre el volumen transado; sin costo inicial de conformación. Universo de ETF vigentes (sesgo de supervivencia); búsqueda multicomienzo y refinamiento local, sin garantía de óptimo global.</li>"
        "</ul>")



def enriquecer_cache_industrias():
    """Completa una vez la columna de industria del caché sin alterar las tenencias ni los pesos."""
    payload = leer_cache()
    datos = payload.get("D", {})
    tickers = datos.get("t", [])
    existentes = dict(zip(tickers, datos.get("industria", [])))
    industrias = resolver_industrias(tickers, existentes)
    datos["industria"] = [industrias.get(t, "—") for t in tickers]
    datos["ir"] = resolver_enlaces_ir(tickers, datos.get("ir", {}), reintentar_sin_ir=True)
    payload["D"] = datos
    guardar_cache(payload)
    return sum(valor != "—" for valor in datos["industria"])


def limitar_px_a_ultimo_cierre(px, fecha_cierre=None):
    """Recorta el payload de precios al último cierre completo sin desalinear las series."""
    if not isinstance(px, dict):
        return None
    fechas = px.get("f")
    if not isinstance(fechas, list) or not fechas:
        return None
    limite = pd.Timestamp(fecha_cierre or ult_cierre()).date().isoformat()
    if fechas != sorted(fechas):
        raise RuntimeError("El caché de Yahoo tiene fechas desordenadas.")
    cantidad = sum(str(fecha) <= limite for fecha in fechas)
    if cantidad == 0:
        raise RuntimeError("El caché de Yahoo no contiene cierres completos anteriores al límite.")
    if cantidad == len(fechas):
        return str(fechas[-1])
    for ticker, activo in (px.get("a") or {}).items():
        if not isinstance(activo, dict):
            raise RuntimeError(f"El caché de Yahoo tiene una serie inválida para {ticker}.")
        inicio = int(activo.get("s", 0))
        esperado = len(fechas) - inicio
        nuevo_largo = max(0, cantidad - inicio)
        for clave in ("v", "c", "d", "cg"):
            valores = activo.get(clave)
            if not isinstance(valores, list) or len(valores) != esperado:
                raise RuntimeError(f"El caché de Yahoo está desalineado en {ticker}.{clave}.")
            activo[clave] = valores[:nuevo_largo]
    px["f"] = fechas[:cantidad]
    return str(px["f"][-1])


def actualizar_fechas_fuentes_desde_cache(payload):
    """Migra la tabla de fuentes al esquema actual usando las fechas efectivas del caché."""
    from lxml import etree, html as lxml_html

    meta = payload.setdefault("meta", {})
    fuentes = meta.setdefault("fuentes", {})
    fecha_yahoo = limitar_px_a_ultimo_cierre(payload.get("PX"))
    if fecha_yahoo:
        fuentes["yahoo_ultimo_cierre"] = fecha_yahoo

    fecha_acciones = str(fuentes.get("brk_acciones_publicadas") or "")
    if fecha_acciones:
        try:
            fecha_acciones = datetime.strptime(fecha_acciones, "%Y-%m-%d").date().isoformat()
        except ValueError:
            fecha_acciones = ""

    raiz = lxml_html.fragment_fromstring(str(payload.get("fechas") or ""), create_parent="div")
    filas = raiz.xpath(".//tr")

    def celdas_de(nombre):
        for fila in filas:
            celdas = fila.xpath("./td")
            if len(celdas) >= 3 and celdas[0].text_content().strip() == nombre:
                return fila, celdas
        return None, None

    if fecha_yahoo:
        fila, celdas = celdas_de("Yahoo Finance")
        if fila is None:
            fila, celdas = celdas_de("Precios de la comparativa")
        if fila is None:
            fila = etree.Element("tr")
            raiz.append(fila)
            celdas = [etree.SubElement(fila, "td") for _ in range(3)]
        celdas[0].clear()
        celdas[0].text = "Yahoo Finance"
        celdas[1].clear()
        celdas[1].text = dmy(fecha_yahoo)
        celdas[2].clear()
        celdas[2].text = "Último cierre diario completo de NYSE; la rueda abierta se excluye."

    if fecha_acciones:
        fila, celdas = celdas_de("BRK · acciones A/B")
        if fila is None:
            fila, _ = celdas_de("BRK · acciones")
            nueva = etree.Element("tr")
            for valor in (
                "BRK · acciones A/B",
                dmy(fecha_acciones),
                "Fecha de las cantidades de acciones A/B del último 10-Q.",
            ):
                celda = etree.SubElement(nueva, "td")
                celda.text = valor
            if fila is not None:
                fila.addnext(nueva)
            else:
                raiz.append(nueva)
        else:
            celdas[1].clear()
            celdas[1].text = dmy(fecha_acciones)
            celdas[2].clear()
            celdas[2].text = "Fecha de las cantidades de acciones A/B del último 10-Q."

    payload["fechas"] = "".join(
        etree.tostring(nodo, encoding="unicode", method="html") for nodo in raiz
    )
    return fecha_yahoo


def construir_desde_cache():
    payload = leer_cache()
    datos = payload.get("D", {})
    datos.setdefault("industria", ["—"] * len(datos.get("t", [])))
    # Los enlaces IR se revisan en enriquecer_cache_industrias antes de regenerar la página.
    universo_ir = set(datos.get("t", []))
    datos["ir"] = {ticker: url for ticker, url in datos.get("ir", {}).items()
                   if ticker in universo_ir}
    # El directorio oficial vigente prevalece sobre el caché, incluso al reconstruir solo la interfaz.
    datos["ir"].update({ticker: url for ticker, url in IR_OFICIALES.items() if ticker in universo_ir})
    payload["D"] = datos
    # Normaliza también publicaciones reconstruidas desde caché; no revive claves históricas de otros indicadores.
    payload["VOL"] = actualizar_historico_volatilidad(payload.get("VOL"), refrescar=False)
    payload["SPX"] = preparar_datos_sp500()
    actualizar_fila_fecha_sp500(payload)
    migrar_px_a_retorno_neto(payload.get("PX"))
    actualizar_fechas_fuentes_desde_cache(payload)
    guardar_cache(payload)
    payload["comparativa"] = metodologia_comparativa()
    nota_calendario = (
        "<li>El último cierre se determina con los feriados recurrentes y cierres anticipados de NYSE; "
        "los cierres extraordinarios no programados requieren revisión.</li>"
    )
    payload["salvedades"] = payload["salvedades"].replace(
        "<li>El último cierre se determina con feriados recurrentes y cierres anticipados de NYSE; los cierres extraordinarios no programados requieren revisión.</li>", ""
    )
    if nota_calendario not in payload["salvedades"]:
        payload["salvedades"] = payload["salvedades"].replace("</ul>", nota_calendario + "</ul>", 1)
    return renderizar_payload(payload, guardar_publico=True)

def qqq_desde_cache(payload, error=""):
    """Reconstruye la última captura QQQ validada sin límite de antigüedad."""
    if not isinstance(payload, dict):
        raise RuntimeError(f"QQQ no se pudo actualizar y no hay una publicación previa utilizable: {error}")
    datos = payload.get("D", {})
    tickers, nombres, valores = datos.get("t"), datos.get("n"), datos.get("q")
    if not all(isinstance(x, list) for x in (tickers, nombres, valores)) or not tickers:
        raise RuntimeError(f"QQQ no se pudo actualizar y el caché no contiene posiciones completas: {error}")
    if not (len(tickers) == len(nombres) == len(valores)) or len(set(tickers)) != len(tickers):
        raise RuntimeError("QQQ no se pudo actualizar y el caché tiene vectores de posiciones inconsistentes.")
    try:
        pesos = np.asarray(valores, dtype=float)
        efectivo = float(datos.get("cq"))
    except (TypeError, ValueError):
        raise RuntimeError("QQQ no se pudo actualizar y el caché contiene pesos inválidos.") from None
    if (not np.isfinite(pesos).all() or (pesos < 0).any()
            or not np.isfinite(efectivo) or efectivo < 0):
        raise RuntimeError("QQQ no se pudo actualizar y el caché contiene pesos no finitos o negativos.")
    bruto = float(pesos.sum() + efectivo)
    faltante = 100.0 - bruto
    if bruto > 100.0 + 1e-6 or faltante > TOL_FUENTE + 1e-6:
        raise RuntimeError(f"QQQ no se pudo actualizar y el caché no concilia al 100% (suma {bruto:.4f}%).")
    fechas = str(payload.get("fechas", ""))
    fecha_html = re.search(
        r"<tr>\s*<td>\s*QQQ\s*·\s*Invesco\s*</td>\s*<td>\s*(\d{2}/\d{2}/\d{2})",
        fechas, re.I,
    )
    if not fecha_html:
        raise RuntimeError("QQQ no se pudo actualizar y el caché no conserva una fecha efectiva verificable.")
    fecha = datetime.strptime(fecha_html.group(1), "%d/%m/%y").strftime("%Y-%m-%d")
    validar_vigencia_holdings(fecha, "QQQ · última captura oficial validada")
    w = pd.Series(pesos, index=tickers, dtype=float)
    w = w[w > 0].copy()
    if w.empty:
        raise RuntimeError("QQQ no se pudo actualizar y el caché no conserva posiciones positivas.")
    n = pd.Series([str(x or "") for x in nombres], index=tickers, dtype=object).reindex(w.index)
    desconocido = float(w[[str(t).startswith("__QQQ_SIN_CLASIFICAR") for t in w.index]].sum())
    salvedades_previas = str(payload.get("salvedades", ""))
    m_desconocido = re.search(
        r"<b>QQQ:</b>\s*([\d.]+)% corresponde a posiciones sin clasificar",
        salvedades_previas, re.I,
    )
    m_sin_tna = re.search(
        r"<b>QQQ:</b>\s*([\d.]+)% de dividendos pendientes sin %TNA",
        salvedades_previas, re.I,
    )
    if m_desconocido:
        desconocido = max(desconocido, float(m_desconocido.group(1)))
    peso_sin_tna = float(m_sin_tna.group(1)) if m_sin_tna else 0.0
    detalle = re.sub(r"\s+", " ", str(error or "fallo transitorio de Invesco")).strip()[:800]
    print(f"QQQ: se conserva la última captura oficial validada al {fecha}; la consulta actual falló y se reintentará.")
    return dict(
        w=w, n=n, ef=efectivo, bruto=bruto, desconocido=desconocido,
        peso_sin_tna_derivado=peso_sin_tna, fecha=fecha, lineas=len(w),
        respaldo_error=detalle,
        errores_endpoint=(detalle,) if error else (),
    )



def resolver_qqq_actualizacion(raw, cache_previo):
    """Usa la composición QQQ actual o la última captura íntegra ante una falla de fuente."""
    if raw.get("qqq") is None:
        return qqq_desde_cache(
            cache_previo,
            raw.get("qqq_err") or "fallo de captura oficial de Invesco",
        )
    return proc_qqq(*raw["qqq"])


def brk_para_cache(datos, validado_en=None):
    """Serializa el paquete BRK completo ya validado, sin objetos pandas ni fechas inferidas."""
    def nativo(valor):
        if isinstance(valor, dict):
            return {str(k): nativo(v) for k, v in valor.items()}
        if isinstance(valor, (list, tuple)):
            return [nativo(v) for v in valor]
        if isinstance(valor, np.generic):
            return valor.item()
        return valor

    control = datos.get("control_capitalizacion")
    if not isinstance(control, dict) or control.get("estado") != "conciliado":
        raise RuntimeError("BRK: no se puede guardar un respaldo sin control A+B conciliado.")
    campos = (
        "ef", "pv", "fecha_efectivo", "f13", "f13p", "exc", "cap", "pub",
        "cash", "cash_neto", "balance", "total_cnbc", "dif_total",
        "tipo_control", "max_error_valor", "lineas", "tickers_cnbc",
        "pub_cnbc", "pv_cnbc", "japon", "japon_alertas", "japon_fecha",
        "japon_fecha_fx", "japon_reemplazos",
    )
    faltantes = [campo for campo in campos if campo not in datos]
    if faltantes:
        raise RuntimeError("BRK: no se puede guardar un paquete incompleto: " + ", ".join(faltantes))
    return {
        "schema": 1,
        "validado_en": validado_en,
        "w": {str(k): float(v) for k, v in datos["w"].items()},
        "n": {str(k): str(v) for k, v in datos["n"].items()},
        **{campo: nativo(datos[campo]) for campo in campos},
        "control_capitalizacion": nativo(control),
    }


def brk_desde_cache(payload, error=""):
    """Restaura BRK únicamente desde el último paquete completo validado y conciliado."""
    if not isinstance(payload, dict) or payload.get("schema") != 1:
        raise RuntimeError(f"BRK falló y no existe un caché publicado utilizable: {error}")
    respaldo = payload.get("BRK_POSICIONES")
    if not isinstance(respaldo, dict) or respaldo.get("schema") != 1:
        raise RuntimeError("BRK falló y todavía no existe un paquete completo de posiciones validado en caché.")

    requeridos = (
        "w", "n", "ef", "pv", "fecha_efectivo", "f13", "f13p", "exc", "cap",
        "pub", "cash", "cash_neto", "balance", "lineas", "tickers_cnbc",
        "japon", "japon_fecha", "japon_fecha_fx", "control_capitalizacion",
    )
    faltantes = [campo for campo in requeridos if campo not in respaldo]
    if faltantes:
        raise RuntimeError("BRK: el respaldo no conserva el paquete completo: " + ", ".join(faltantes))

    if not isinstance(respaldo["w"], dict) or not respaldo["w"] or not isinstance(respaldo["n"], dict):
        raise RuntimeError("BRK: el respaldo no contiene posiciones públicas identificables.")
    if set(respaldo["w"]) != set(respaldo["n"]) or "BRK" in respaldo["w"]:
        raise RuntimeError("BRK: los tickers y nombres del respaldo no coinciden o incluyen Berkshire como posición.")
    try:
        pesos = pd.Series({str(k): float(v) for k, v in respaldo["w"].items()}, dtype=float)
        nombres = pd.Series({str(k): str(v) for k, v in respaldo["n"].items()}, dtype=object)
        cap = float(respaldo["cap"])
        publicas = float(respaldo["pub"])
        efectivo = float(respaldo["cash"])
        efectivo_neto = float(respaldo["cash_neto"])
        efectivo_pct = float(respaldo["ef"])
        privados_pct = float(respaldo["pv"])
    except (TypeError, ValueError):
        raise RuntimeError("BRK: el respaldo contiene importes o ponderaciones inválidos.") from None
    numeros = np.r_[pesos.to_numpy(), [cap, publicas, efectivo, efectivo_neto, efectivo_pct, privados_pct]]
    if (not np.isfinite(numeros).all() or (pesos < -1e-10).any()
            or cap <= 0 or publicas <= 0 or efectivo <= 0 or efectivo_neto <= 0
            or efectivo_neto > efectivo or efectivo_pct < 0 or privados_pct < 0):
        raise RuntimeError("BRK: el respaldo contiene valores no finitos, negativos o incompatibles.")

    balance = validar_acciones_brk(validar_balance_brk(respaldo["balance"]))
    if (balance["fecha"] != respaldo["fecha_efectivo"]
            or not np.isclose(float(balance["cash_bruto"]), efectivo, atol=1, rtol=0)
            or not np.isclose(float(balance["cash_neto"]), efectivo_neto, atol=1, rtol=0)):
        raise RuntimeError("BRK: el balance guardado no coincide con el efectivo y su fecha publicados.")

    tolerancia = max(1.0, cap * 1e-9)
    if (not np.isclose(float(pesos.sum()) * cap / 100, publicas, atol=tolerancia, rtol=0)
            or not np.isclose(efectivo_pct, efectivo_neto / cap * 100, atol=1e-6, rtol=0)
            or not np.isclose(privados_pct, (cap - publicas - efectivo_neto) / cap * 100, atol=1e-6, rtol=0)
            or cap < publicas + efectivo_neto
            or not np.isclose(float(pesos.sum()) + efectivo_pct + privados_pct, 100.0, atol=1e-6, rtol=0)):
        raise RuntimeError("BRK: el respaldo no concilia posiciones públicas, efectivo neto y Privados al 100%.")

    tickers_cnbc = respaldo["tickers_cnbc"]
    if not isinstance(tickers_cnbc, list) or len(tickers_cnbc) != int(respaldo["lineas"]):
        raise RuntimeError("BRK: el respaldo tiene un recuento de posiciones CNBC inconsistente.")
    for ticker in BRK_JAPON_TICKERS:
        if sum(str(x).upper() == ticker for x in tickers_cnbc) != 1:
            raise RuntimeError(f"BRK: la posición japonesa {ticker} no aparece exactamente una vez en CNBC.")
    japon = respaldo["japon"]
    if not isinstance(japon, list) or len(japon) != len(BRK_JAPON_TICKERS):
        raise RuntimeError("BRK: el respaldo no conserva la auditoría de las seis posiciones japonesas.")
    tickers_japon = [str(x.get("ticker", "")).upper() for x in japon if isinstance(x, dict)]
    if len(tickers_japon) != len(BRK_JAPON_TICKERS) or set(tickers_japon) != set(BRK_JAPON_TICKERS):
        raise RuntimeError("BRK: las posiciones japonesas del respaldo están incompletas o duplicadas.")
    if any(str(t).upper() not in {str(x).upper() for x in tickers_cnbc} for t in BRK_JAPON_TICKERS):
        raise RuntimeError("BRK: falta una posición japonesa en la captura CNBC respaldada.")
    if respaldo["japon_fecha"] != respaldo["japon_fecha_fx"]:
        raise RuntimeError("BRK: la fecha de cierre japonés y USD/JPY del respaldo no coincide.")
    for registro in japon:
        if (registro.get("fecha_precio") != respaldo["japon_fecha"]
                or registro.get("fecha_fx") != respaldo["japon_fecha_fx"]):
            raise RuntimeError("BRK: la auditoría japonesa no corresponde al cierre guardado de acciones y FX.")

    control = respaldo["control_capitalizacion"]
    if not isinstance(control, dict) or control.get("estado") != "conciliado":
        raise RuntimeError("BRK: el respaldo no conserva un control A+B aprobado.")
    try:
        control_cap = float(control["capitalizacion_cnbc"])
        control_ab = float(control["capitalizacion_acciones_ab"])
        precio_a, precio_b = float(control["precio_clase_a"]), float(control["precio_clase_b"])
        acciones_a, acciones_b = int(control["acciones_clase_a"]), int(control["acciones_clase_b"])
        diferencia = float(control["diferencia_pct"])
        limite = float(control["tolerancia_pct"])
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("BRK: el control A+B guardado está incompleto.") from None
    calculada_ab = acciones_a * precio_a + acciones_b * precio_b
    diferencia_real = abs(calculada_ab / cap - 1) * 100 if cap > 0 else float("inf")
    control_numeros = np.asarray(
        [control_cap, control_ab, precio_a, precio_b, diferencia, limite, calculada_ab],
        dtype=float,
    )
    if (not np.isfinite(control_numeros).all()
            or min(control_cap, control_ab, precio_a, precio_b, acciones_a, acciones_b, limite) <= 0
            or abs(control_cap - cap) > tolerancia
            or abs(calculada_ab - control_ab) > tolerancia
            or abs(diferencia_real - diferencia) > 1e-6
            or diferencia_real > limite
            or acciones_a != int(balance["acciones_clase_a"])
            or acciones_b != int(balance["acciones_clase_b"])
            or control.get("fecha_acciones") != balance["fecha_acciones"]):
        raise RuntimeError("BRK: el control A+B del respaldo perdió conciliación o correspondencia de fechas.")

    fechas = {
        "13F": respaldo["f13"],
        "presentación 13F": respaldo["f13p"],
        "balance": respaldo["fecha_efectivo"],
        "Japón": respaldo["japon_fecha"],
        "cierre A/B": control["fecha_cierre"],
        "acciones A/B": control["fecha_acciones"],
    }
    for fuente, fecha in fechas.items():
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(fecha or "")):
            raise RuntimeError(f"BRK: fecha efectiva inválida en el respaldo ({fuente}).")
        validar_vigencia_holdings(fecha, "BRK · " + fuente)

    detalle = re.sub(r"\s+", " ", str(error or "fallo de captura BRK")).strip()[:800]
    resultado = dict(respaldo)
    resultado.update(
        w=pesos, n=nombres, balance=balance,
        exc=[tuple(x) for x in respaldo["exc"]],
        control_capitalizacion=dict(control),
        respaldo_error=detalle,
    )
    print(
        f"BRK: se conserva el último paquete completo validado; 13F al "
        f"{resultado['f13']} y valuación A/B al {control['fecha_cierre']}. Se reintentará la captura."
    )
    return resultado


def resolver_brk_actualizacion(raw, cache_previo, balance):
    """Prefiere CNBC validado y conserva el paquete BRK íntegro si falla cualquier control."""
    try:
        if raw.get("brk") is None:
            raise RuntimeError(raw.get("brk_err") or "CNBC no entregó una captura completa.")
        if balance is None:
            raise RuntimeError(raw.get("brk_err") or "BRK no dispone de un balance oficial validado para esta captura.")
        return proc_brk(*raw["brk"], balance=balance)
    except Exception as exc:
        error = str(exc)
        try:
            return brk_desde_cache(cache_previo, error)
        except Exception as respaldo:
            raise RuntimeError(
                f"BRK: falló la captura actual ({error}) y no existe un paquete validado utilizable ({respaldo})."
            ) from respaldo


def spy_desde_cache(payload, error=""):
    """Reconstruye SPY desde la última cartera íntegra publicada, sin adelantar sus fechas."""
    if not isinstance(payload, dict) or payload.get("schema") != 1:
        raise RuntimeError(f"SPY falló y no existe un caché publicado utilizable: {error}")
    datos = payload.get("D", {})
    tickers, nombres, valores = datos.get("t"), datos.get("n"), datos.get("s")
    sectores = datos.get("sector")
    if not all(isinstance(x, list) for x in (tickers, nombres, valores, sectores)) or not tickers:
        raise RuntimeError("SPY falló y el caché no conserva vectores completos de posiciones.")
    if not (len(tickers) == len(nombres) == len(valores) == len(sectores)):
        raise RuntimeError("SPY falló y el caché tiene vectores de posiciones desalineados.")
    if len(set(tickers)) != len(tickers) or "BRK" in tickers:
        raise RuntimeError("SPY falló y el caché contiene tickers duplicados o una clave BRK incompatible.")
    try:
        pesos = np.asarray(valores, dtype=float)
        efectivo = float(datos.get("cs"))
        peso_brk = float(datos.get("bs"))
    except (TypeError, ValueError):
        raise RuntimeError("SPY falló y el caché contiene pesos inválidos.") from None
    if (not np.isfinite(pesos).all() or not np.isfinite([efectivo, peso_brk]).all()
            or efectivo < 0 or peso_brk < 0):
        raise RuntimeError("SPY falló y el caché contiene pesos no finitos o negativos.")
    pesos_por_ticker = dict(zip(tickers, pesos))
    negativos = [
        ticker for ticker, peso in pesos_por_ticker.items()
        if peso < -1e-10 and ticker != "__SPY_AJUSTE_NETO_NO_DESGLOSADO"
    ]
    ajuste = float(pesos_por_ticker.get("__SPY_AJUSTE_NETO_NO_DESGLOSADO", 0.0))
    if negativos or ajuste < -TOL_FUENTE - 1e-6:
        raise RuntimeError("SPY falló y el caché contiene exposiciones negativas no autorizadas.")
    bruto = float(pesos.sum() + efectivo + peso_brk)
    if not np.isclose(bruto, 100.0, atol=1e-3, rtol=0):
        raise RuntimeError(f"SPY falló y el caché no concilia al 100% (suma {bruto:.6f}%).")

    fuentes = (payload.get("meta") or {}).get("fuentes", {})
    fecha = fuentes.get("spy_efectiva")
    fecha_web = fuentes.get("spy_web_efectiva")
    fecha_nav = fuentes.get("spy_nav_efectiva")
    if not fecha or fecha != fecha_web or not fecha_nav:
        raise RuntimeError("SPY falló y el caché no conserva fechas efectivas verificables de posiciones y NAV.")
    validar_vigencia_holdings(fecha, "SPY · última captura validada")
    validar_vigencia_holdings(fecha_nav, "SPY · último NAV validado")

    w = pd.Series(pesos, index=tickers, dtype=float)
    w = w[w.abs() > 1e-12].copy()
    if peso_brk > 1e-12:
        w.loc["BRK"] = peso_brk
    n = pd.Series([str(x or "") for x in nombres], index=tickers, dtype=object).reindex(w.index)
    n.loc["BRK"] = "Berkshire Hathaway"
    sectores_cache = {
        ticker: normalizar_sector_gics(sector)
        for ticker, sector in zip(tickers, sectores)
        if ticker in w.index and normalizar_sector_gics(sector)
    }
    especiales = float(w[[str(t).startswith("__SPY_ESPECIAL_") for t in w.index]].sum())
    m_sin_tna = re.search(
        r"<b>SPY:</b>\s*([\d.]+)% de efectivo o dividendos pendientes",
        str(payload.get("salvedades", "")), re.I,
    )
    detalle = re.sub(r"\s+", " ", str(error or "fallo de captura o conciliación de State Street")).strip()[:800]
    print(f"SPY: se conserva la última composición oficial íntegra validada al {fecha}; la nueva captura se reintentará.")
    return dict(
        w=w, n=n, sectores=sectores_cache, ef=efectivo, raro=especiales,
        peso_sin_tna_derivado=float(m_sin_tna.group(1)) if m_sin_tna else 0.0,
        bruto=bruto, ajuste_neto_no_desglosado=ajuste, fecha=fecha,
        pagina_efectiva=fecha_web, nav_fecha=fecha_nav,
        lineas=int((np.abs(pesos) > 1e-12).sum()), top_pesos=[],
        respaldo_error=detalle,
    )


def resolver_spy_actualizacion(raw, cache_previo):
    """Prefiere la captura SPY completa y conciliada; si falla, conserva el último corte validado."""
    try:
        if raw.get("spy") is None:
            raise RuntimeError(raw.get("spy_err") or "State Street no entregó el archivo Daily.")
        if raw.get("spy_web") is None:
            raise RuntimeError(raw.get("spy_err") or "State Street no entregó Fund Top Holdings.")
        datos = proc_spy(raw["spy"])
        diferencia = validar_top_holdings_spy(datos, raw["spy_web"])
        nav_fecha = raw["spy_web"].get("nav_fecha")
        if not nav_fecha:
            raise RuntimeError("SPY: la página oficial no informa la fecha efectiva del NAV.")
        validar_vigencia_holdings(datos["fecha"], "SPY · State Street")
        validar_vigencia_holdings(nav_fecha, "SPY · NAV de State Street")
        datos["pagina_efectiva"] = raw["spy_web"]["fecha"]
        datos["nav_fecha"] = nav_fecha
        datos["top10_diferencia"] = diferencia
        print(
            f"SPY: XLSX Daily y Fund Top Holdings de State Street concilian al {datos['fecha']}; "
            f"diferencia máxima Top 10={diferencia:.3f} puntos porcentuales."
        )
        return datos
    except Exception as exc:
        error = str(exc)
        try:
            return spy_desde_cache(cache_previo, error)
        except Exception as respaldo:
            raise RuntimeError(
                f"SPY: falló la captura actual ({error}) y no existe un respaldo validado utilizable ({respaldo})."
            ) from respaldo


def validar_historico_volatilidad(vol):
    """Exige un histórico VIX completo desde 1990 y un último cierre vigente."""
    series = (vol or {}).get("series") or {}
    filas = series.get("vix") or []
    fechas = [str(f.get("date") or "") for f in filas if isinstance(f, dict)]
    if len(filas) < 7000 or len(fechas) != len(filas):
        raise RuntimeError(f"Histórico VIX incompleto: {len(filas)} observaciones; se requieren al menos 7000.")
    if fechas != sorted(set(fechas)) or fechas[0] > "1990-01-09":
        raise RuntimeError("Histórico VIX inválido: fechas duplicadas, desordenadas o inicio posterior a 09/01/1990.")
    for fila in filas:
        try:
            valor = float(fila.get("value"))
        except (TypeError, ValueError):
            raise RuntimeError("Histórico VIX contiene valores no numéricos.")
        if not math.isfinite(valor) or valor <= 0:
            raise RuntimeError("Histórico VIX contiene valores no positivos o no finitos.")
    resumen = {"vix": {"n": len(filas), "desde": fechas[0], "hasta": fechas[-1]}}
    validar_vigencia_holdings(resumen["vix"]["hasta"], "VIX · Cboe")
    return resumen


async def construir():
    cache_previo, datos_previos = {}, {}
    try:
        cache_previo = leer_cache()
        datos_previos = cache_previo.get("D", {})
        industrias_previas = dict(zip(datos_previos.get("t", []), datos_previos.get("industria", [])))
    except Exception:
        industrias_previas = {}
    raw = await traer()
    loop = asyncio.get_running_loop()
    tarea_resultados = loop.run_in_executor(None, bajar_resultados_brk)
    tarea_sp500 = loop.run_in_executor(None, preparar_datos_sp500, True)
    tarea_volatilidad = loop.run_in_executor(None, actualizar_historico_volatilidad, cache_previo.get("VOL"), True)
    S = resolver_spy_actualizacion(raw, cache_previo)
    Q = resolver_qqq_actualizacion(raw, cache_previo)
    try:
        BRK_FIN = await tarea_resultados
    except Exception as e:
        BRK_FIN = resultados_brk_con_respaldo(e)
    try:
        balance_oficial = validar_balance_brk(BRK_FIN.get("balance"))
    except Exception as exc:
        balance_oficial = None
        raw["brk_err"] = " | ".join(x for x in (raw.get("brk_err", ""), f"balance oficial: {exc}") if x)
    B = resolver_brk_actualizacion(raw, cache_previo, balance_oficial)
    if not B.get("respaldo_error"):
        try:
            posiciones_japon = cargar_posiciones_brk_japon()
            tarea_cotizaciones_japon = loop.run_in_executor(
                None, descargar_cotizaciones_brk_japon, posiciones_japon
            )
            cotizaciones_japon = await tarea_cotizaciones_japon
            B = integrar_posiciones_brk_japon(B, posiciones_japon, cotizaciones_japon)
            B["control_capitalizacion"] = await loop.run_in_executor(
                None, bajar_control_capitalizacion_brk, B["balance"], B["cap"]
            )
        except Exception as exc:
            B = brk_desde_cache(
                cache_previo,
                f"la captura parcial BRK no superó los controles de Japón/capitalización: {exc}",
            )
    control_brk = B["control_capitalizacion"]
    print(
        "BRK capitalización: CNBC US$ "
        f"{control_brk['capitalizacion_cnbc']/1e9:,.2f} mil millones; "
        "A+B independiente US$ "
        f"{control_brk['capitalizacion_acciones_ab']/1e9:,.2f} mil millones; "
        f"diferencia={control_brk['diferencia_pct']:.3f}%."
    )
    sectores = await loop.run_in_executor(None, resolver_sectores, S, Q, B, raw.get("sector_map"))
    D, subs, gap = armar(S, Q, B, raw["subs"], raw["subs_err"], sectores)
    industrias = resolver_industrias(D["t"], industrias_previas)
    D["industria"] = [industrias.get(t, "—") for t in D["t"]]
    D["ir"] = resolver_enlaces_ir(D["t"], datos_previos.get("ir", {}), reintentar_sin_ir=True)
    w0 = np.array([Peso_SPY, Peso_QQQ, Peso_BRK], float)
    if w0.sum() <= 0: raise ValueError("La asignación original suma 0%.")
    w = enteros(w0); aviso = "" if abs(w0.sum() - 100) < 1e-9 else f"La asignación ingresada sumaba {w0.sum():.0f}% y se reescaló a 100%. "
    pb = w[2] + w[0] * D["bs"] / 100                                    # control de cierre con la asignación inicial
    tot = w[0] * (sum(D["s"]) + D["cs"]) / 100 + w[1] * (sum(D["q"]) + D["cq"]) / 100 + pb * (sum(D["b"]) + D["cb"] + D["bp"]) / 100
    assert abs(tot - 100) < 1e-4, f"la cartera no cierra en 100% ({tot:.6f}%)"
    # --- precios para la comparativa (si fallan, la cartera igual se publica y la pestaña lo informa) ---
    contrib = np.array(D["s"]) * w[0] / 100 + np.array(D["q"]) * w[1] / 100 + pb * np.array(D["b"]) / 100
    top = [D["t"][i] for i in np.argsort(-contrib) if ":" not in D["t"][i] and not D["t"][i].startswith("__")][:20]
    nombres = dict(zip(D["t"], D["n"])); nombres.update(NOMBRES_ETF); extras = leer_extras()
    tks = list(dict.fromkeys(BASE + top + ETFS_EXTRA + extras))
    try: PX = await asyncio.get_running_loop().run_in_executor(None, bajar_precios, tks, nombres, extras)
    except Exception as e: PX = {"err": str(e)[:220]}
    SPX = await tarea_sp500
    VOL = await tarea_volatilidad
    validar_historico_volatilidad(VOL)
    cierre = ult_cierre()
    fechas_px = PX.get("f") if isinstance(PX, dict) else None
    fecha_yahoo = fechas_px[-1] if isinstance(fechas_px, list) and fechas_px else None
    fila = lambda a, b, c: f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>"
    exc = ", ".join(f"{n} {dmy(d)}" for n, d in B["exc"])
    cap_ctrl = B["control_capitalizacion"]
    detalle_cap = (
        f"CNBC: {fmt_mil_millones(cap_ctrl['capitalizacion_cnbc'])}; "
        f"control A+B: {fmt_mil_millones(cap_ctrl['capitalizacion_acciones_ab'])}; "
        f"diferencia {cap_ctrl['diferencia_pct']:.2f}% (máximo {cap_ctrl['tolerancia_pct']:.2f}%). "
        f"Acciones informadas al {dmy(cap_ctrl['fecha_acciones'])}; cierres A y B al {dmy(cap_ctrl['fecha_cierre'])}."
    )
    spy_detalle = (
        "Última captura oficial completa validada; se conserva la fecha original de posiciones y NAV."
        if S.get("respaldo_error") else
        f"Posiciones del fondo al {dmy(S['fecha'])}; NAV al {dmy(S['nav_fecha'])}. "
        f"Daily completo y Top 10 oficial conciliados "
        f"(diferencia máx. {S['top10_diferencia']:.3f} puntos)"
    )
    fechas = (fila("SPY · State Street", dmy(S["fecha"]) + ant(S["fecha"], 4), spy_detalle) +
              fila("QQQ · Invesco", dmy(Q["fecha"]) + ant(Q["fecha"], 4),
                   "Última captura oficial validada; se reintenta en cada actualización" if Q.get("respaldo_error") else "Fecha efectiva informada por la fuente") +
              fila("BRK · acciones", f'cantidades al {dmy(B["f13"])} (13F presentado el {dmy(B["f13p"])}), valuadas al cierre del {dmy(cap_ctrl["fecha_cierre"])}', ("Último paquete completo validado; " + (("excepciones de fecha: " + exc) if exc else "sin excepciones de fecha.")) if B.get("respaldo_error") else (("Excepciones de fecha: " + exc) if exc else "Valor de mercado vigente según CNBC")) +
              fila("BRK · acciones A/B", dmy(cap_ctrl["fecha_acciones"]), "Fecha de las cantidades de acciones A/B del último 10-Q usadas para conciliar la capitalización") +
              fila("BRK · Japón", dmy(B["japon_fecha"]), "Seis posiciones valoradas en JPY y convertidas con USD/JPY en la misma fecha") +
              fila("BRK · efectivo bruto", dmy(B["fecha_efectivo"]) + ant(B["fecha_efectivo"]),
                   fmt_mil_millones(B["cash"]) + " · balance oficial: caja de Insurance and Other, T-Bills y efectivo de Rail, antes de netear pagos pendientes") +
              fila("BRK · efectivo neto", dmy(B["fecha_efectivo"]),
                   fmt_mil_millones(B["cash_neto"]) + " · balance oficial: caja y T-Bills de Insurance and Other menos compras pendientes; excluye Rail y se usa en Privados") +
              fila("BRK · capitalización", f'{dmy(cap_ctrl["fecha_cierre"])} (último cierre hábil)', detalle_cap) +
              fila("Yahoo Finance", dmy(fecha_yahoo) + ant(fecha_yahoo, 4) if fecha_yahoo else "s/d",
                    "Último cierre diario completo de NYSE; se excluye la rueda en curso") +
              fila("S&amp;P 500 · FactSet", SPX.get("latest") or "s/d",
                   f'Earnings Insight; verificación diaria, último chequeo {SPX.get("updated") or "s/d"}'))
    if raw["subs"] is None:
        subs_h = f'<div class="w">No se pudo validar el directorio oficial ({raw["subs_err"] or "respuesta vacía"}).</div>'
        titulo_privados = "Privados: datos no disponibles"
    else:
        subs_h = "".join(
            f'<li><a href="{escape(u, quote=True)}" target="_blank" rel="noopener">{escape(n)}</a></li>'
            for n, u in subs
        )
        negocios = contar_negocios(subs)
        titulo_privados = f"Privados: {negocios} {'negocio privado' if negocios == 1 else 'negocios privados'} de Berkshire Hathaway"
    pub_base_cnbc = float(B.get("pub_cnbc", B["pub"]))
    if B["total_cnbc"] is not None:
        dif = B["dif_total"]
        ctrl = (
            f"<li><b>Control contra CNBC:</b> {B['lineas']} posiciones; "
            f"suma CNBC US$ {pub_base_cnbc/1e9:.1f} mil millones frente a TOTAL US$ {B['total_cnbc']/1e9:.1f} mil millones; "
            f"diferencia {dif:.2f}% (tolerancia máxima {TOL_TOTAL_BRK:.1f}%).</li>"
        )
    else:
        ctrl = (
            f"<li><b>Control de posiciones CNBC:</b> {B['lineas']} registros; "
            f"valor agregado CNBC US$ {pub_base_cnbc/1e9:.1f} mil millones. "
            f"Se verificó Holdings × Mkt. price contra Value en cada fila "
            f"(desvío máximo {B['max_error_valor']:.3f}%; tolerancia {TOL_VALOR_BRK:.2f}%). "
            f"CNBC dejó TOTAL sin importe; no se usa su columna Pct of portfolio porque no constituye "
            f"una ponderación válida de la cartera.</li>"
        )
    criterios = ("<ul><li><b>Aporte:</b> peso en la fuente × asignación de esa fuente.</li>"
        "<li><b>SPY:</b> cada peso diario del archivo completo se conserva sin reescalarlo. Antes de publicar, la fecha del XLSX Daily debe coincidir con la fecha de Fund Top Holdings de State Street y sus diez principales pesos deben conciliar dentro de 0,05 puntos porcentuales; la fecha de NAV/precio no sustituye la fecha de las posiciones.</li>"
        "<li><b>BRK en SPY:</b> se sustituye por la composición de BRK y se suma al aporte directo, sin doble conteo.</li>"
        "<li><b>Tickers:</b> clases conocidas se consolidan; sufijos de mercados extranjeros se conservan.</li>"
        "<li><b>QQQ:</b> Cash &amp; Equivalents, Cash Collateral, Currency Collateral, Synthetic Cash y dividendos retenidos con peso positivo se integran en Efectivo. Si falta el %TNA de dividendos pero hay valor de mercado, se deriva el peso; cuando resulta positivo, también se incluye en Efectivo. Los dividendos que quedan en cero permanecen separados como pendientes. Futuros y contra-futuros se netean por suma firmada y quedan aparte; garantías, colaterales no reconocidos como efectivo, divisas y posiciones desconocidas conservan su categoría. Se rechazan pesos negativos fuera de contra-futuros identificados y conciliados.</li>"
        "<li><b>Capitalización BRK:</b> el valor de CNBC se contrasta con las acciones Clase A y Clase B del último 10-Q, multiplicadas por sus cotizaciones de cierre del mismo día. Se exige una diferencia máxima de 0,50%; sin esa conciliación no se publica Privados.</li>"
        "<li><b>Privados:</b> valor de mercado implícito del conjunto de negocios no cotizados de BRK a la fecha de referencia: capitalización bursátil menos el valor de mercado de las posiciones públicas y el efectivo neto del último balance oficial. Es una valuación agregada por diferencia, no una tasación individual de cada subsidiaria.</li>"
        "<li><b>Resultados BRK:</b> último PDF trimestral listado en el índice oficial de Berkshire; compara el mismo trimestre interanual por estacionalidad y reconcilia ingresos segmentados y estado consolidado. El Sankey informa valores actuales, comparativos y variación en nodos y flujos. El violeta identifica ingresos, el verde resultados positivos y el coral costos e impuestos; el ancho, no el color, representa el importe. Si las partidas consolidadas son negativas, se limita al tramo operativo; si un ingreso segmentado es negativo, se omite el Sankey y se muestran las cifras.</li>"
        "<li><b>Sectores:</b> clasificación sectorial GICS en 11 sectores; los Select Sector SPDR de State Street identifican las acciones de cada sector y Yahoo Finance completa nuevas incorporaciones o símbolos externos. Se normalizan las denominaciones para consolidar cada sector en una única categoría. La columna Industria usa la ficha de Yahoo Finance como referencia complementaria y no se presenta como una clasificación GICS oficial. Efectivo e instrumentos especiales no tienen sector o industria aplicables.</li>"
        "<li><b>Vista:</b> Ponderación ordena los activos por exposición final, permite elegir cuántas posiciones mostrar y agrega el acumulado en un eje secundario con marcas explícitas en porcentaje; el remanente se resume como resto. Consolidado ofrece tres agrupaciones directas: Global (SPY, QQQ y BRK), Sector (once sectores GICS, Efectivo y Privados) e Industria (clasificación complementaria de Yahoo Finance para las acciones cotizadas). Sector usa barras verticales ordenadas por peso; cada barra muestra su porcentaje de cartera y la línea representa el acumulado, con los nombres completos de las categorías. Al seleccionar un sector se abre su distribución por industrias; al seleccionar una industria se muestran las empresas que la integran y sus aportes SPY, QQQ y BRK. Los tres botones permiten cambiar de nivel sin flechas ni navegación automática. Global restaura la asignación previa al elegir un componente de la macrocartera. Las etiquetas porcentuales de los anillos Global e Industria se redondean al entero más cercano; los cálculos conservan la precisión original. Los selectores de cartera siempre suman 100.</li></ul>")
    alertas = []
    if S.get("respaldo_error"):
        alertas.append(
            f"<li><b>SPY · State Street:</b> se conserva la última composición íntegra validada al {dmy(S['fecha'])}; "
            "la nueva captura no pudo validarse y se volverá a consultar.</li>"
        )
    if Q.get("respaldo_error"):
        alertas.append(
            f"<li><b>QQQ · Invesco:</b> la composición se conserva desde la última captura oficial validada al {dmy(Q['fecha'])}; "
            "los precios se actualizan por separado y la consulta se reintenta automáticamente.</li>"
        )
    if B.get("respaldo_error"):
        alertas.append(
            f"<li><b>BRK:</b> se conserva el último paquete completo validado (13F al {dmy(B['f13'])}, "
            f"balance al {dmy(B['fecha_efectivo'])} y cierre A/B al {dmy(cap_ctrl['fecha_cierre'])}); "
            "la captura actual no superó los controles y se volverá a consultar. No se mezclan cortes.</li>"
        )
    for alerta_japon in B.get("japon_alertas", []):
        alertas.append(f"<li><b>BRK Japón:</b> {escape(alerta_japon)}</li>")
    if gap["S"] > 1e-6: alertas.append(f"<li><b>SPY:</b> {gap['S']:.2f}% quedó explícito como brecha de fuente sin asignar.</li>")
    if gap["Q"] > 1e-6: alertas.append(f"<li><b>QQQ:</b> {gap['Q']:.2f}% quedó explícito como brecha de fuente sin asignar.</li>")
    if gap["raro"] > 0: alertas.append(f"<li><b>SPY:</b> {gap['raro']:.2f}% corresponde a posiciones especiales; se conserva como categoría explícita.</li>")
    if gap["desconocido"] > 0: alertas.append(f"<li><b>QQQ:</b> {gap['desconocido']:.2f}% corresponde a posiciones sin clasificar; se conserva aparte del efectivo.</li>")
    if abs(float(gap.get("ajuste_neto_S", 0.0))) > 1e-6:
        bruto_spy = 100.0 - float(gap["ajuste_neto_S"])
        alertas.append(
            f"<li><b>SPY:</b> el archivo oficial suma {bruto_spy:.4f}%; se conserva cada peso publicado "
            f"y se registra un ajuste neto no desglosado de {float(gap['ajuste_neto_S']):+.4f}% "
            "para cerrar el 100%, sin reescalar posiciones.</li>"
        )
    if gap["sin_tna_S"] > 0: alertas.append(f"<li><b>SPY:</b> {gap['sin_tna_S']:.4f}% de efectivo o dividendos pendientes se ponderó desde el valor de mercado porque la fuente no informó %TNA. Se asigna solo el remanente compatible y se preservan los pesos conocidos; si una posición material no tiene remanente, la captura se rechaza.</li>")
    if gap["sin_tna_Q"] > 0: alertas.append(f"<li><b>QQQ:</b> {gap['sin_tna_Q']:.4f}% de dividendos pendientes sin %TNA se ponderó desde el valor de mercado. Si los pesos publicados ya sumaban 100%, se ajustaron proporcionalmente para incorporar ese renglón; el peso positivo derivado se integra en Efectivo como dividendo retenido. Solo los dividendos que quedan en cero permanecen separados como pendientes.</li>")
    salvedades = ("<ul><li><b>Efectivo BRK:</b> se toma del último balance trimestral oficial de Berkshire, no de CNBC. Se calcula como caja de Insurance and Other más T-Bills, menos compras de T-Bills pendientes; excluye la caja de Rail. El efectivo bruto, que incluye Rail, se conserva solo como control.</li>"
        "<li><b>Japón BRK:</b> las cantidades se contrastan con documentos de National Indemnity y comunicaciones de los emisores; se ajustan por splits y se valoran con cierres en yenes. Solo reemplazan CNBC cuando la fecha oficial es igual o posterior y la diferencia no supera 5%; discrepancias mayores quedan en CNBC y se advierten.</li>"
        "<li><b>Fechas BRK:</b> efectivo del último balance oficial y posiciones públicas al último cierre disponible; Privados absorbe el desfase entre ambas referencias a través del valor implícito de mercado.</li>"
        "<li>El último cierre se determina con los feriados recurrentes y cierres anticipados de NYSE; los cierres extraordinarios no programados requieren revisión.</li>"
        "<li>Bending Spoons es aproximado según CNBC; posiciones japonesas tienen fecha propia.</li>"
        f"{ctrl}{''.join(alertas)}<li><b>Sin respaldo estático:</b> si una fuente falla, el programa informa cuál; nunca completa con datos inventados.</li></ul>{aviso}")
    comparativa = metodologia_comparativa()
    def fecha_iso_spx(valor):
        try:
            return datetime.strptime(str(valor), "%d/%m/%Y").date().isoformat() if valor else None
        except (TypeError, ValueError):
            return None

    fuentes = {
        "spy_efectiva": S.get("fecha"),
        "spy_web_efectiva": S.get("pagina_efectiva"),
        "spy_nav_efectiva": S.get("nav_fecha"),
        "qqq_efectiva": Q.get("fecha"),
        "qqq_fuente": Q.get("fuente") or "respaldo de última captura validada",
        "qqq_precision": Q.get("precision") or "caché publicado",
        "qqq_posiciones": Q.get("lineas"),
        "brk_13f": B.get("f13"),
        "brk_13f_presentacion": B.get("f13p"),
        "brk_acciones_publicadas": B["control_capitalizacion"].get("fecha_acciones"),
        "brk_cap_cierre": B["control_capitalizacion"].get("fecha_cierre"),
        "brk_japon": B.get("japon_fecha"),
        "brk_efectivo": B.get("fecha_efectivo"),
        "brk_balance_oficial": B.get("fecha_efectivo"),
        "brk_valorizacion_cierre": control_brk["fecha_cierre"],
        "yahoo_ultimo_cierre": fecha_yahoo,
        "brk_resultados_corte": BRK_FIN.get("corte"),
        "factset_mercado": fecha_iso_spx(SPX.get("latest")),
        "factset_informe": fecha_iso_spx(SPX.get("report_date")),
        "factset_ultimo_chequeo": fecha_iso_spx(SPX.get("updated")),
        "ust1y": (SPX.get("ust1y_series") or [{}])[-1].get("date"),
        "ust5y": (SPX.get("ust5y_series") or [{}])[-1].get("date"),
        "ust10y": (SPX.get("ust10y_series") or [{}])[-1].get("date"),
        "tbill3m": (SPX.get("tbill3m_series") or [{}])[-1].get("date"),
        "tesoro_forward": (SPX.get("forward_curve") or {}).get("source_date")
            or (SPX.get("forward_curve") or {}).get("date"),
    }
    captura = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    meta = dict(
        w=w,
        consulta=captura.strftime("%d/%m/%y %H:%M") + " (hora de Buenos Aires)",
        capturado_en=captura.isoformat(timespec="seconds"),
        fuentes=fuentes,
        spy_respaldo_error=S.get("respaldo_error") or None,
        qqq_respaldo_error=Q.get("respaldo_error") or None,
        brk_respaldo_error=B.get("respaldo_error") or None,
        qqq_endpoint_errores=(" | ".join(Q.get("errores_endpoint") or ())[:800] or None),
        otro=(Otro_activo or "").strip().upper(),
    )
    payload = dict(schema=1, D=D, meta=meta, PX=PX, BRK_FIN=BRK_FIN,
                    BRK_POSICIONES=brk_para_cache(
                        B, B.get("validado_en") or captura.isoformat(timespec="seconds")
                    ),
                    BRK_CAP_CONTROL=B["control_capitalizacion"],
                    SPX=SPX, VOL=VOL, fechas=fechas,
                    criterios=criterios, salvedades=salvedades, comparativa=comparativa,
                    subs=subs_h, titulo_privados=titulo_privados)
    guardar_cache(payload)
    return renderizar_payload(payload, guardar_publico=True)

# ---------- EJECUCIÓN ----------
EN_COLAB = "google.colab" in sys.modules

async def principal():  # en Colab muestra la página; en GitHub Actions escribe docs/index.html
    if EN_COLAB:
        display(HTML('<div style="font-family:sans-serif;padding:10px;color:#374151">Consultando SPY (State Street), QQQ (Invesco), BRK (CNBC) y precios (Yahoo Finance)… tarda entre 1 y 2 minutos la primera vez.</div>'))
        try: frag = await construir()
        except Exception as e:
            clear_output(wait=True); display(HTML(f'<div style="font-family:sans-serif;color:#b91c1c;padding:12px;border:1px solid #fecaca;border-radius:8px"><b>Error:</b> {e}</div>')); return
        clear_output(wait=True); display(HTML(frag))
        display(HTML(f'<div style="font:12px sans-serif;color:#6b7280;padding:2px 18px">Versión web (actualizaciones 18:45 y controles 00:15, 05:15, 05:45, 06:15 y 06:45, hora de Buenos Aires): <a href="{URL_WEB}" target="_blank">{URL_WEB}</a></div>'))
    else:
        if "--backfill-factset" in sys.argv:
            try:
                max_dias = int(os.environ.get("SP500_BACKFILL_MAX_DAYS", "3"))
            except (TypeError, ValueError):
                max_dias = 3
            max_dias = max(1, min(max_dias, 10))
            print(f"Backfill FactSet: tanda de hasta {max_dias} días; workers=1, corte ante HTTP 429.")
            resultado = actualizar_backfill_factset_historico(max_dias=max_dias, workers=1)
            print("Backfill FactSet:", json.dumps(resultado, ensure_ascii=False))
            return
        if "--refresh-industries-cache" in sys.argv:
            cantidad = enriquecer_cache_industrias()
            print(f"Industrias completadas: {cantidad} activos.")
            return
        frag = construir_desde_cache() if "--build-from-cache" in sys.argv else await construir()
        os.makedirs("docs", exist_ok=True)
        filas_auditoria = generar_exportacion_auditoria_ganancias_sp500()
        print(f"Exportación de auditoría de Ganancias: {filas_auditoria} observaciones.")
        open("docs/index.html", "w", encoding="utf-8").write(pagina(frag))
        open("docs/404.html", "w", encoding="utf-8").write(pagina_404())
        modo = "caché validado" if "--build-from-cache" in sys.argv else "datos actualizados"
        print("docs/index.html actualizado desde", modo, AHORA.strftime("%d/%m/%Y %H:%M"))

if __name__ == "__main__": asyncio.run(principal())
