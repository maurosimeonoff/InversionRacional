# S&P 500 Forward EPS derivado — Fed/LSEG/IBES, 1990–2026

## Fuente y definición

- P/E forward mensual: Federal Reserve Board, Financial Stability Report, edición de noviembre de 2026, tabla de accesibilidad de la Figura 1.4.
- URL: https://www.federalreserve.gov/publications/2026-november-financial-stability-report-accessibility-tables.htm
- La Fed define el ratio como P/E agregado de las empresas del S&P 500 basado en ganancias esperadas para los próximos 12 meses. La fuente subyacente es LSEG, Institutional Brokers' Estimate System (IBES), North American Summary & Detail Estimates, Level 2, Current & History Data, Adjusted and Unadjusted.
- Precio: Yahoo Finance, ticker `^GSPC`, campo de cierre mensual `Close`, índice de precio sin dividendos ni reinversión.
- URL: https://finance.yahoo.com/quote/%5EGSPC/history/

## Construcción

Para cada etiqueta mensual presente en ambas series:

`EPS_forward = precio_indice / forward_PE`

El cálculo usa precio y múltiplo del mismo mes calendario. El precio se conserva a dos decimales, el P/E se conserva con la precisión tabular de origen y el EPS derivado se redondea a dos decimales para no insinuar más precisión económica que la disponible.

La columna `fecha` utiliza el primer día del mes como etiqueta de frecuencia; tanto el precio como el P/E representan observaciones de cierre de ese mes. No es el precio de apertura del día 1.

## Cobertura y rol de las observaciones

- 442 observaciones mensuales, enero de 1990 a octubre de 2026.
- 329 observaciones, enero de 1990 a mayo de 2017: tramo principal Fed/LSEG antes del inicio de la serie FactSet semanal/bi-semanal.
- 113 observaciones, junio de 2017 a octubre de 2026: control de solapamiento con FactSet, no una sustitución de la serie FactSet de mayor frecuencia.
- No hay faltantes de precio para los meses con P/E; no hay duplicados de fecha; ambos inputs y el EPS calculado son positivos.

## Clasificación

- `forward_pe`: `tabular`, fuente Fed/LSEG/IBES.
- `forward_eps`: `derivado`, cálculo propio precio/P/E.
- Frecuencia: mensual.
- El EPS no es un valor GAAP publicado directamente por la Fed ni una medida equivalente al Operating EPS de Yardeni. Es el EPS implícito en el múltiplo forward agregado de IBES.

## Solapamiento con FactSet

Los 113 meses desde junio de 2017 se conservan explícitamente como `control_solapamiento_factset`. Sirven para auditar diferencias de proveedor y definición. No aplicar un factor de empalme a ciegas ni confundir coincidencia de calendario con identidad de fecha efectiva: FactSet conserva su fecha de informe semanal/bi-semanal, mientras que esta serie está agregada por mes y reportada a cierre de mes.

El factor de P/E LSEG/FactSet y su dispersión se documentarán aparte, junto con la convención de emparejamiento utilizada. Para EPS, verificar el sentido algebraico del factor dado que `EPS = precio / P/E`.

## Límites

La serie LSEG/Fed termina en octubre de 2026; el archivo de precio mensual llega a noviembre de 2026. No se extrapola P/E forward para noviembre de 2026. El tramo 1979–1987/88 continúa separado para digitalización de la curva de Yardeni, que debe quedar etiquetada como aproximada.
