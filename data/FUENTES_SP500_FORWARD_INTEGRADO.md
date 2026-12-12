# Base histórica integrada de ganancias esperadas del S&P 500

## Cobertura

`data/sp500_forward_eps_integrado.csv` integra datos de Yardeni, FED/LSEG-I/B/E/S y FactSet. Se preservan observaciones originales, definiciones, frecuencias, calidad, URL y rol.

- Yardeni: 36 puntos trimestrales de ganancia operativa esperada a doce meses, 1979–1987. Ocho puntos 1988–1989 se conservan como controles.
- FED/LSEG-I/B/E/S: 353 observaciones mensuales tabulares, enero de 1988–mayo de 2017; ganancia implícita = precio del índice / P/G forward.
- FactSet Earnings Insight: cada informe por su fecha efectiva, semanal o bi-semanal.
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
- P/G futura: precio / ganancia esperada, observados en la misma fecha.
- Interpolación: unión lineal entre observaciones originales, solo para mostrar líneas. No se crean filas sintéticas ni se usan puntos interpolados en estadísticas.
- Percentil: una observación mensual FED/LSEG/FactSet desde 1988. FactSet prevalece cuando ambos proveedores tienen un registro en el mismo mes. Yardeni se excluye del percentil por definición y calidad aproximada.
- Las revisiones indican la diferencia en días calendario reales entre informes.

## Fuentes

- Yardeni Research, *Topical Study #85*, Figura 2: https://archive.yardeni.com/pub/ts85cc.pdf
- Powell/FED, Figura 8 (2018): https://www.federalreserve.gov/newsevents/speech/powell20181128a1.htm
- FED, *Financial Stability Report Accessibility Tables*: https://www.federalreserve.gov/publications/financial-stability-report.htm
- FactSet Earnings Insight: https://www.factset.com/earningsinsight
- Yahoo Finance, S&P 500 ^GSPC: https://finance.yahoo.com/quote/%5EGSPC/history/

`docs/index.html` se genera exclusivamente mediante `actualizar.py`.
