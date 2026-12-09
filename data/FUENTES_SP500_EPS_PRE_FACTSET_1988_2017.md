# S&P 500 Forward EPS pre-FactSet — Fed 1988–1989 + Fed/LSEG 1990–mayo 2017

## Objetivo y cobertura

Dataset integrado de la fase previa a FactSet, exclusivamente de EPS forward implícito. Contiene **353 observaciones mensuales consecutivas**, de enero de 1988 a mayo de 2017:

- 24 meses, enero de 1988–diciembre de 1989: P/E forward tabular de la Reserva Federal, con datos de Powell (1988) y Financial Stability Report mayo de 2025 (1989).
- 329 meses, enero de 1990–mayo de 2017: P/E forward tabular Fed/LSEG/IBES.

## Cálculo común

En todos los meses:

`EPS_forward = precio_mensual_del_S&P_500 / P/E_forward`

El precio es el último cierre diario negociado de ^GSPC del mes, sin dividendos. El P/E está expresado a cierre mensual y se conserva con precisión de fuente. La etiqueta `fecha` utiliza el primer día del mes para normalizar la frecuencia mensual; no representa precio de apertura de ese día. Precio y EPS derivado se expresan a dos decimales.

## Trazabilidad de fuentes

- Powell/Fed, 28/11/2018, Figura 8, enero–diciembre 1988: https://www.federalreserve.gov/newsevents/speech/powell20181128a1.htm
- Fed, Financial Stability Report, mayo 2025, Figura 1.4, enero–diciembre 1989: https://www.federalreserve.gov/publications/2025-financial-stability-report-accessibility-tables.htm
- Fed, Financial Stability Report, noviembre 2026, Figura 1.4, enero 1990–mayo 2017: https://www.federalreserve.gov/publications/2026-november-financial-stability-report-accessibility-tables.htm
- Precio S&P 500 ^GSPC: Yahoo Finance, historial mensual derivado de cierres diarios: https://finance.yahoo.com/quote/%5EGSPC/history/

Cada fila conserva fuente, URL, definición, frecuencia, clasificación del P/E como `tabular` y del EPS como `derivado`.

## Límite del tramo

El archivo se detiene en mayo de 2017. La serie FactSet forward de frecuencia semanal/bi-semanal comienza en junio de 2017 y se mantiene en su archivo original. El solapamiento LSEG/FactSet entre junio de 2017 y octubre de 2026 se conserva aparte como control de proveedor; no se añade a este dataset principal.

El segmento Yardeni 1979–1987/88 todavía no se integra: su curva de Operating EPS forward debe digitalizarse y quedar identificada como aproximada, no como observación tabular ni como definición automáticamente equivalente a Fed/LSEG.
