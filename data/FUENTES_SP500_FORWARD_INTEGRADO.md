# Base histórica integrada de ganancias esperadas del S&P 500

## Cobertura

`data/sp500_forward_eps_integrado.csv` integra datos de Yardeni, FED/LSEG-I/B/E/S y FactSet. Se preservan observaciones originales, definiciones, frecuencias, calidad, URL y rol.

- Yardeni: 36 puntos trimestrales de ganancia operativa esperada a doce meses, 1979–1987. Ocho puntos 1988–1989 se conservan como controles.
- FED/LSEG-I/B/E/S: 353 observaciones mensuales tabulares, enero de 1988–mayo de 2017; ganancia implícita = precio del índice / P/G forward.
- FactSet Earnings Insight: cada informe por su fecha efectiva, semanal o bi-semanal.
- FRED, serie DGS100: rendimiento diario del Treasury estadounidense a diez años, porcentaje anual; se descarga desde 1979 y se conserva en `data/sp500_ust10y.csv`.
- Para las observaciones mensuales FED/LSEG, la fecha nominal del primer día identifica el mes; la fecha efectiva de precio y de cruce con DGS100 es el último cierre negociado de ese mes, conservado como `fecha_cierre` en `data/sp500_price_monthly.csv`.
- Si FactSet no identifica cierre de mercado y no existe LSEG mensual para ese mes, se toma el EPS del último informe FactSet publicado dentro del mes y se lo ancla al último cierre mensual verificado de ^GSPC y DGS100. La fecha del informe se conserva por separado; es una observación mensual con rezago de publicación explícito, no un cierre FactSet atribuido.
- No se arrastra DGS100 entre días ni se rellenan feriados: precio y tasa deben coincidir en el mismo cierre mensual; si falta cualquiera de los dos, la Brecha queda vacía.
- Solapamiento FED/LSEG–FactSet: 113 meses almacenados como controles, sin duplicar la serie principal.

Yardeni tiene una definición operativa y una digitalización aproximada; FED/LSEG y FactSet reflejan consenso agregado forward. No se aplican factores de calibración entre fuentes.

La presentación pública no divide ni rotula las curvas por proveedor. La serie principal se representa como una trayectoria cronológica única por variable. Esta continuidad visual no homogeneiza las definiciones: la procedencia, definición, frecuencia, calidad, tipo de dato, rol y URL permanecen almacenados por observación en el CSV. La política completa está en `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md`.

## Backfill histórico FactSet (manual e incompleto)

El barrido de fechas llegó al extremo 01/01/2007, pero **no completó la cobertura documental**. En el corte auditado del 09/12/2026 se registraron 11.436 candidatos de URL: 11.127 HTTP 429, 304 HTTP 404 y 5 PDF con HTTP 200 sin campos forward reconocibles; `pdfs_ok=0`. El estado se conserva como `calendar_sweep_complete=true`, `complete=false`, `pending_errors=11127`, `sin_match=5` y `not_found=304`. Un HTTP 429 no demuestra que el documento no exista.

El backfill se ejecuta solo desde `.github/workflows/backfill-factset.yml`, manualmente y en tandas limitadas (3 días por defecto, máximo 10). Cada día explora URL base/A/B en forma secuencial y el proceso se detiene ante el primer HTTP 429. Los errores transitorios se reintentan después de un cooldown de 18 horas. El workflow diario no define `SP500_BACKFILL_ENABLED` y no retoma este rastreo histórico. Los checks, el cursor y los checkpoints atómicos permanecen en `data/sp500_factset_backfill_checks.csv` y `data/sp500_factset_backfill_state.json`.

La auditoría del histórico crudo FactSet, con 509 filas, 430 fechas únicas y 68 grupos duplicados, está en `data/AUDITORIA_DUPLICADOS_FACTSET_2017_2026.md`. Distingue los cuatro grupos con diferencias numéricas y explica la regla determinista de selección de revisión.

## Gráfico y estadística

- Precio: índice S&P 500 ^GSPC, sin dividendos.
- Ganancia esperada: consenso forward a doce meses; Yardeni conserva explícitamente la definición Operating.
- P/G futura: precio / ganancia esperada; se conserva en la auditoría histórica.
- Brecha experimental: `ganancia_esperada_12m / precio_indice × 100 − UST10Y`, expresada en puntos porcentuales. Se calcula solo en fechas exactas compartidas por precio/ganancias y DGS100.
- Brecha se extiende a enero de 1979 con las 36 muestras trimestrales Yardeni disponibles de 1979–1987: EPS operativo digitalizado aproximado, emparejado con el cierre mensual de ^GSPC y DGS100 en la misma fecha. Se visualiza como dato aproximado, no como serie tabular mensual, y no entra en estadísticas.
- Desde enero de 1988, FED/LSEG aporta la serie mensual tabular. Desde junio de 2017, FactSet aporta los informes con cierre explícito; LSEG mensual completa los meses sin cierre FactSet verificable. Si no hay dato LSEG, el último informe FactSet del mes se ancla al último cierre mensual ^GSPC/DGS100 verificado, manteniendo separada la fecha de publicación. Si FactSet o LSEG ya aporta un cierre válido, no se crea un segundo punto mensual.
- Para percentiles y medias se usa una observación mensual comparable con Brecha válida; FactSet prevalece cuando comparte un mes con FED/LSEG. Yardeni se excluye de las estadísticas. El percentil de cada mes se compara únicamente con observaciones anteriores y comienza tras 120 meses previos; P20/P80 delimitan las zonas relativamente cara/barata. P10/P50/P90 y las medias de 5/10 años también se calculan con datos disponibles hasta la fecha de cada observación.
- La lectura relativa no depende del signo de Brecha: percentil expansivo ≤20 indica valuación relativamente exigente frente a su historia; ≥80, relativamente holgada; entre ambos, zona intermedia. No es una prima de riesgo de acciones validada ni un pronóstico de retorno a doce meses. La ganancia futura puede no materializarse y la renta variable no es comparable en riesgo con un Treasury a diez años.
- Interpolación: unión lineal entre observaciones originales, solo para mostrar líneas. En los cruces de signo se agrega únicamente un punto visual de Brecha = 0 para que los tramos verde y rojo se unan sin interrupciones; no se crea una observación histórica ni se usa ese punto en estadísticas.
- Percentil: una observación mensual FED/LSEG/FactSet desde 1988. FactSet prevalece cuando ambos proveedores tienen un registro en el mismo mes. Yardeni se excluye del percentil por definición y calidad aproximada.
- Las revisiones indican la diferencia en días calendario reales entre informes.
- El eje de Brecha se ubica a la izquierda del eje UST10Y; ambos porcentajes se rotulan sin decimales. El titular redondea UST10Y a un decimal.
- La pantalla Ganancias permite guardar el período y los indicadores visibles con «Establecer» en el almacenamiento local del navegador para restaurarlos en próximas sesiones.

## Fuentes

- Yardeni Research, *Topical Study #85*, Figura 2: https://archive.yardeni.com/pub/ts85cc.pdf
- Powell/FED, Figura 8 (2018): https://www.federalreserve.gov/newsevents/speech/powell20181128a1.htm
- FED, *Financial Stability Report Accessibility Tables*: https://www.federalreserve.gov/publications/financial-stability-report.htm
- FactSet Earnings Insight: https://www.factset.com/earningsinsight
- Yahoo Finance, S&P 500 ^GSPC: https://finance.yahoo.com/quote/%5EGSPC/history/
- FRED, Market Yield on U.S. Treasury Securities at 1-Year Constant Maturity (DGS100): https://fred.stlouisfed.org/series/DGS100

`docs/index.html` se genera exclusivamente mediante `actualizar.py`.
