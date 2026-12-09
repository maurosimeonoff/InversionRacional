# S&P 500 Forward P/E — Fed, 1988–1989

## Fuente y alcance

Este archivo conserva 24 observaciones mensuales tabulares del P/E forward agregado del S&P 500, con el múltiplo original y trazabilidad por tramo:

- **1988-01 a 1988-12:** Federal Reserve Board, intervención de Jerome Powell del 28/11/2018, Figura 8, versión accesible. La tabla publica dos decimales.
  - URL: https://www.federalreserve.gov/newsevents/speech/powell20181128a1.htm
- **1989-01 a 1989-12:** Federal Reserve Board, Financial Stability Report, edición de mayo de 2025, Figura 1.4, versión accesible. Se conserva la precisión decimal publicada en la tabla.
  - URL: https://www.federalreserve.gov/publications/2025-financial-stability-report-accessibility-tables.htm

Ambas fuentes definen el indicador como el P/E forward agregado de las empresas del S&P 500 basado en ganancias esperadas para los próximos 12 meses. La nota de la Figura 1.4 de mayo de 2025 identifica como fuente a LSEG/IBES, North American Summary & Detail Estimates, Level 2, Current & History Data, Adjusted and Unadjusted. En Powell, la nota atribuye el cálculo al staff de la Fed con datos Refinitiv/IBES.

## Clasificación y precisión

- Unidad: múltiplo P/E (veces).
- Frecuencia: mensual; valores reportados al cierre de mes.
- Tipo de dato: `tabular` en las 24 observaciones. No se digitalizó ningún punto de las figuras.
- Los valores de 1988 mantienen los dos decimales publicados por Powell; los de 1989 conservan los decimales de la tabla de 2025.
- Las fuentes coinciden en el orden de magnitud y en la definición general, pero son ediciones/proveedores históricos distintos. No se deben redondear los datos de 1989 a dos decimales ni sustituirlos silenciosamente por la versión de Powell.

## Convención de fechas

`fecha` representa el primer día de cada mes para conservar el esquema de `data/sp500_forward_pe_lseg.csv` y `data/sp500_price_monthly.csv`. Es una etiqueta mensual; la fuente define el valor como reportado a fin de mes, no como precio de apertura del primer día.

## Uso

El EPS forward implícito se calcula únicamente cuando exista el precio mensual del índice compatible para el mismo mes:

`forward_eps = precio_mensual / forward_pe`

No calcularlo con un precio de otro mes, no interpolar datos faltantes y no usar un índice de retorno total. El múltiplo es una relación sobre consenso de ganancias esperado a 12 meses; el EPS resultante es **derivado**, no un valor de EPS tabular publicado directamente por la Fed. No denominarlo GAAP EPS ni Operating EPS.

## Límites

Este conjunto no contiene todavía el precio mensual pre-1990 ni el EPS forward implícito. El tramo de precio se está reconstruyendo por separado desde cierres diarios de ^GSPC. La comparación con Yardeni 1979–1995 y el empalme con Fed/LSEG a partir de 1990 deben validarse antes de integrar al CSV principal o al gráfico de Ganancias.
