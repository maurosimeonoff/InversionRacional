# Base histórica integrada de ganancias esperadas del S&P 500

## Cobertura

`data/sp500_forward_eps_integrado.csv` integra datos de Yardeni, FED/LSEG-I/B/E/S y FactSet. Se preservan observaciones originales, definiciones, frecuencias, calidad, URL y rol.

- Yardeni: 36 puntos trimestrales de ganancia operativa esperada a doce meses, 1979–1987. Ocho puntos 1988–1989 se conservan como controles.
- FED/LSEG-I/B/E/S: 353 observaciones mensuales tabulares, enero de 1988–mayo de 2017; ganancia implícita = precio del índice / P/G forward.
- FactSet Earnings Insight: cada informe por su fecha efectiva, semanal o bi-semanal.
- Solapamiento FED/LSEG–FactSet: 113 meses almacenados como controles, sin duplicar la serie principal.

Yardeni tiene una definición operativa y una digitalización aproximada; FED/LSEG y FactSet reflejan consenso agregado forward. No se aplican factores de calibración entre fuentes.

La presentación pública no divide ni rotula las curvas por proveedor. La serie principal se representa como una trayectoria cronológica única por variable. Esta continuidad visual no homogeneiza las definiciones: la procedencia, definición, frecuencia, calidad, tipo de dato, rol y URL permanecen almacenados por observación en el CSV. La política completa está en `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md`.

## Exploración diaria de FactSet

El backfill comienza el día calendario anterior al informe más antiguo ya guardado y consulta hacia atrás hasta 01/01/2007. Para cada fecha consulta la URL base y las variantes A y B. Cada combinación día/sufijo queda guardada en `data/sp500_factset_backfill_checks.csv`, con URL, HTTP, estado de extracción, fecha del informe y valores detectados.

Los PDF parseados, los 404 y los PDF sin campos reconocibles son estados terminales por versión del parser. Los errores de red/HTTP se reintentan. Cursor y archivos de datos se guardan mediante reemplazo atómico en `data/sp500_factset_backfill_state.json`. El workflow dedicado publica checkpoints versionados y permite retomar tras cortes.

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
