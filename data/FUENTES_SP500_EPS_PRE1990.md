# S&P 500 Forward P/E — Fed, 1988–1989

## Fuente y alcance

- Fuente primaria: Federal Reserve Board, speech del presidente Jerome Powell del 28 de noviembre de 2018, versión accesible, figura 8.
- URL: https://www.federalreserve.gov/newsevents/speech/powell20181128a1.htm
- La versión accesible publica una tabla mensual explícita con P/E forward desde enero de 1988. Este archivo conserva 24 observaciones entre enero de 1988 y diciembre de 1989.
- Definición: ratio agregado precio/ganancias esperadas a 12 meses para empresas del S&P 500, calculado por el staff de la Reserva Federal a partir de datos Refinitiv/IBES.
- Unidad: múltiplo P/E (veces). Frecuencia: mensual. Los valores se mantienen con los dos decimales publicados.
- Tipo de dato: `tabular`. No requiere digitalización de píxeles.

## Convención de fechas

`fecha` representa el primer día del mes para mantener el esquema mensual usado en `data/sp500_forward_pe_lseg.csv` y `data/sp500_price_monthly.csv`. No significa que la observación corresponda al precio de apertura de ese día: la frecuencia y fecha nominal son mensuales, según la tabla de la Fed.

## Uso

El EPS forward implícito se podrá calcular solo después de disponer del precio mensual S&P 500 compatible para el mismo mes:

`forward_eps = precio_mensual / forward_pe`

No se calcula en este archivo porque el CSV de precio actualmente versionado comienza en enero de 1990. No se debe rellenar ese precio faltante con datos interpolados ni con un índice de retorno total.

## Trazabilidad y límites

La fuente tabular es preferible a una lectura visual de la figura 8. No obstante, el múltiplo corresponde a consenso de ganancias esperado a 12 meses y no debe denominarse GAAP EPS ni Operating EPS. El dato no se empalma automáticamente con Yardeni o FactSet sin comparar definiciones y solapamientos.
