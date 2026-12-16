# Base histórica integrada de ganancias esperadas del S&P 500

## Cobertura

`data/sp500_forward_eps_integrado.csv` integra datos de Yardeni, FED/LSEG-I/B/E/S y FactSet. Se preservan observaciones originales, definiciones, frecuencias, calidad, URL y rol.

- Yardeni: 36 puntos trimestrales de ganancia operativa esperada a doce meses, 1979–1987. Ocho puntos 1988–1989 se conservan como controles.
- FED/LSEG-I/B/E/S: 353 observaciones mensuales tabulares, enero de 1988–mayo de 2017; ganancia implícita = precio del índice / P/G forward.
- FactSet Earnings Insight: cada informe por su fecha efectiva, semanal o bi-semanal.
- FRED, series DGS1, DGS5 y DGS10: rendimientos diarios de Treasury a uno, cinco y diez años. Para T-Bill 3M se usa DTB3 desde 1954, publicado sobre base de descuento; se convierte a rendimiento de inversión equivalente con `y = 365d / (360 - 91d)`, con `d` en decimal. Todas las series se conservan en `data/sp500_ust10y.csv`. Para proyectar la tasa de referencia se consulta el feed XML diario oficial del U.S. Treasury (`daily_treasury_yield_curve`) y sus rendimientos par de 6 meses, 1, 2, 3, 5, 7, 10, 20 y 30 años. En `data/sp500_treasury_forward_curve.csv` se guardan los forwards derivados mediante bootstrap semestral, con interpolación lineal entre vencimientos publicados.
- Para las observaciones mensuales FED/LSEG, la fecha nominal del primer día identifica el mes; la fecha efectiva de precio y de cruce con DGS1/DGS5/DGS10 es el último cierre negociado de ese mes, conservado como `fecha_cierre` en `data/sp500_price_monthly.csv`.
- Si FactSet no identifica cierre de mercado y no existe LSEG mensual para ese mes, se toma el EPS del último informe FactSet publicado dentro del mes y se lo ancla al último cierre mensual verificado de ^GSPC y DGS1/DGS10. La fecha del informe se conserva por separado; es una observación mensual con rezago de publicación explícito, no un cierre FactSet atribuido.
- No se arrastra DGS1/DGS10 entre días ni se rellenan feriados: precio y tasa seleccionada deben coincidir en el mismo cierre; si falta cualquiera, la Brecha correspondiente queda vacía.
- La curva publicada por el Tesoro es una curva de rendimientos par, no una curva cero cupón ni una previsión. La aplicación obtiene factores de descuento por bootstrap de cupones semestrales y deriva tres tasas forward: 1Y–2Y para UST1Y, 1Y–6Y para UST5Y y 1Y–11Y para UST10Y. Se interpolan linealmente los rendimientos par entre vencimientos publicados; el cálculo es una aproximación transparente propia y no replica exactamente el método monotone-convex del Tesoro.
- Solapamiento FED/LSEG–FactSet: 113 meses almacenados como controles, sin duplicar la serie principal.

Yardeni tiene una definición operativa y una digitalización aproximada; FED/LSEG y FactSet reflejan consenso agregado forward. No se aplican factores de calibración entre fuentes.

La presentación pública no divide ni rotula las curvas por proveedor. La serie principal se representa como una trayectoria cronológica única por variable. Esta continuidad visual no homogeneiza las definiciones: la procedencia, definición, frecuencia, calidad, tipo de dato, rol y URL permanecen almacenados por observación en el CSV. La política completa está en `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md`.

## Backfill histórico FactSet (manual e incompleto)

El barrido de fechas llegó al extremo 01/01/2007, pero **no completó la cobertura documental**. En el corte auditado del 09/12/2026 se registraron 11.436 candidatos de URL: 11.127 HTTP 429, 304 HTTP 404 y 5 PDF con HTTP 200 sin campos forward reconocibles; `pdfs_ok=0`. El estado se conserva como `calendar_sweep_complete=true`, `complete=false`, `pending_errors=11127`, `sin_match=5` y `not_found=304`. Un HTTP 429 no demuestra que el documento no exista.

El backfill se ejecuta solo desde `.github/workflows/backfill-factset.yml`, manualmente y en tandas limitadas (3 días por defecto, máximo 10). Cada día explora URL base/A/B en forma secuencial y el proceso se detiene ante el primer HTTP 429. Los errores transitorios se reintentan después de un cooldown de 18 horas. El workflow diario no define `SP500_BACKFILL_ENABLED` y no retoma este rastreo histórico. Los checks, el cursor y los checkpoints atómicos permanecen en `data/sp500_factset_backfill_checks.csv` y `data/sp500_factset_backfill_state.json`.

La auditoría del histórico crudo FactSet, con 509 filas, 430 fechas únicas y 68 grupos duplicados, está en `data/AUDITORIA_DUPLICADOS_FACTSET_2017_2026.md`. Distingue los cuatro grupos con diferencias numéricas y explica la regla determinista de selección de revisión.

## Gráfico y estadística

- Precio: índice S&P 500 ^GSPC, sin dividendos, para la visualización nominal. Para el backtest y la comparación anualizada se usa una serie de retorno total con dividendos netos reinvertidos al 65%, consistente entre estrategia y referencia SPY.
- Ganancia esperada: consenso forward a doce meses; Yardeni conserva explícitamente la definición Operating.
- P/G futura: precio / ganancia esperada; se conserva en la auditoría histórica.
- Brecha experimental: `ganancia_esperada_12m / precio_indice × 100 − tasa seleccionada`, expresada en puntos porcentuales. La tasa seleccionada puede ser DTB3 convertido a rendimiento equivalente de inversión, DGS1, DGS5 o DGS10. La Brecha se calcula solo en fechas exactas compartidas por precio/ganancias y la tasa respectiva.
- Brecha se extiende a enero de 1979 con las 36 muestras trimestrales Yardeni disponibles de 1979–1987: EPS operativo digitalizado aproximado, emparejado con el cierre mensual de ^GSPC y las tasas DGS1/DGS10 de la misma fecha. Se visualiza como dato aproximado, no como serie tabular mensual, y se utiliza únicamente como semilla estadística anterior a 1988.
- Desde enero de 1988, FED/LSEG aporta la serie mensual tabular. Desde junio de 2017, FactSet aporta los informes con cierre explícito; LSEG mensual completa los meses sin cierre FactSet verificable. Si no hay dato LSEG, el último informe FactSet del mes se ancla al último cierre mensual ^GSPC y tasas disponibles verificadas, manteniendo separada la fecha de publicación. Si FactSet o LSEG ya aporta un cierre válido, no se crea un segundo punto mensual.
- Los estadísticos se calculan desde la primera observación disponible e incluyen el dato corriente, siempre sin observaciones futuras. Las 36 muestras Yardeni trimestrales aproximadas de 1979–1987 inician el histórico; desde 1988 se usa una observación mensual FED/LSEG o FactSet, con prioridad FactSet cuando comparte un mes. Los ocho puntos Yardeni de control 1988–1989 no duplican las observaciones tabulares. El usuario configura umbrales absolutos de Venta/Compra y elige historia total acumulada o ventana móvil de 1/5/10 años; percentiles y mediana son referencias estadísticas, no disparadores de señales. Las curvas estadísticas solo usan datos observados y no se extienden al período proyectado. La media no se representa en pantalla.
- La señal operativa no depende de percentiles: Compra y Venta se activan por cruces de umbrales absolutos configurables de Brecha. La posición defensiva del backtest usa siempre DTB3/T-Bill a 3 meses; UST1Y, UST5Y y UST10Y son alternativas para calcular la señal, no para la renta defensiva. Los percentiles solo describen la distribución histórica. No es una prima de riesgo de acciones validada ni un pronóstico de retorno a doce meses. La ganancia futura puede no materializarse y la renta variable no es comparable en riesgo con un Treasury a diez años.
- Presentación: se conectan únicamente observaciones originales; la clasificación por percentil colorea los datos mensuales comparables, sin insertar puntos sintéticos ni forzar cruces por cero.
- Percentil: observación trimestral Yardeni aproximada entre 1979 y 1987; observación mensual FED/LSEG/FactSet desde 1988. FactSet prevalece cuando ambos proveedores tienen un registro en el mismo mes. La procedencia y calidad se mantienen visibles para distinguir el tramo aproximado.
- Las revisiones indican la diferencia en días calendario reales entre informes.
- Brecha y tasa seleccionada comparten un único eje derecho, ambas en porcentaje y sin decimales en las marcas; el cursor conserva dos decimales. El titular redondea la tasa a un decimal.
- La pantalla Ganancias permite configurar percentiles de barato/caro, vencimiento UST, ventana estadística y visibilidad de «Estadísticos». «Establecer» guarda todos los parámetros y el período en el navegador para próximas sesiones. Las proyecciones de Brecha a doce meses usan la última tasa seleccionada disponible como hipótesis constante. No intervienen en las señales ni en el backtest. La aplicación reconstruye factores de descuento mediante bootstrap semestral e interpolación lineal entre vencimientos oficiales; es una aproximación propia, no una tasa forward publicada ni un pronóstico del Tesoro.

## Fuentes

- Yardeni Research, *Topical Study #85*, Figura 2: https://archive.yardeni.com/pub/ts85cc.pdf
- Powell/FED, Figura 8 (2018): https://www.federalreserve.gov/newsevents/speech/powell20181128a1.htm
- FED, *Financial Stability Report Accessibility Tables*: https://www.federalreserve.gov/publications/financial-stability-report.htm
- FactSet Earnings Insight: https://www.factset.com/earningsinsight
- Yahoo Finance, S&P 500 ^GSPC: https://finance.yahoo.com/quote/%5EGSPC/history/
- FRED, Market Yield on U.S. Treasury Securities at 1-Year Constant Maturity (DGS1): https://fred.stlouisfed.org/series/DGS1; DGS10: https://fred.stlouisfed.org/series/DGS10
- U.S. Treasury, Daily Treasury Par Yield Curve Rates y feed XML: https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve y https://home.treasury.gov/treasury-daily-interest-rate-xml-feed
- U.S. Treasury, Yield Curve Methodology: https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/yield-curve-methodology

`docs/index.html` se genera exclusivamente mediante `actualizar.py`.

## Retorno total previo a SPY

El índice de precios ^GSPC no incluye dividendos. Para que la comparación histórica no trate las salidas de SPY como si fueran gratuitas antes de su lanzamiento, el backtest incorpora la serie mensual de dividendos anualizados de Robert Shiller (1979–1992), disponible en `data/sp500_dividendos_shiller_1979_1992.csv`. Se aproxima el retorno mensual bruto como variación del precio más dividendo anualizado dividido por doce; se reinvierte el 65% neto, consistente con el tratamiento aplicado a SPY. La serie Shiller interpola dividendos móviles de cuatro trimestres y sus precios son promedios mensuales; por eso la reconstrucción sobre cierres ^GSPC es una aproximación mensual, no un historial exacto de pagos ni un ETF sintético negociable.

Fuente primaria: Robert J. Shiller, Yale University, [Online Data](https://www.econ.yale.edu/~shiller/data.htm). Copia CSV estructurada: [datasets/s-and-p-500](https://github.com/datasets/s-and-p-500), licencia ODC-PDDL para la copia mantenida.
