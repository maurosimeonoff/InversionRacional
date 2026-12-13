# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta un recorrido cronológico único por variable:
- Precio del S&P 500: blanco, puntos nominales del índice.
- Ganancia futura a doce meses: rosa, dólares por unidad del índice.
- Brecha experimental: oscilador en el segundo eje, expresado en puntos porcentuales; verde por encima de cero y rojo por debajo.
- UST1Y: rendimiento diario del Treasury estadounidense a un año (FRED DGS1), en un tercer eje porcentual.

Precio y ganancia futura conservan escala logarítmica en el eje principal. Brecha reemplaza la curva visible de P/G futura; P/G futura se mantiene en la auditoría de datos. El eje de Brecha incluye línea cero, percentiles 10/50/90 y medias móviles históricas de 5 y 10 años, calculados sobre observaciones mensuales comparables desde 1988. FactSet prevalece cuando comparte un mes con FED/LSEG.

La fecha de cada cruce es la fecha efectiva del precio: cierre mensual real para FED/LSEG o cierre explícito del informe FactSet. DGS1 solo se incorpora en esa misma fecha; no se usa el dato anterior ni se interpola. Yardeni se excluye de Brecha por su digitalización trimestral aproximada y por no identificar un cierre de mercado.

Brecha = ganancia futura / precio del S&P 500 × 100 − UST1Y. Un valor positivo indica que el rendimiento de ganancias implícito supera la tasa del Treasury a un año; uno negativo indica lo contrario. Es una comparación experimental, no una prima de riesgo accionaria validada, ni un retorno contractual o garantizado.

El titular presenta precio y ganancia futura sin decimales, Brecha con un decimal y UST1Y con dos. El cursor unificado muestra una sola fecha y valores nominales; no repite la fecha en cada tooltip. Las proyecciones a doce meses se muestran punteadas, sin extender el oscilador ni la tasa hacia fechas futuras.


## Fuente de verdad

`actualizar.py` genera la interfaz y `data/sp500_forward_eps_integrado.csv` conserva el registro auditable. `docs/index.html` no se edita manualmente.