# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta un recorrido cronológico único por variable:
- Precio del S&P 500: blanco, puntos nominales del índice.
- Ganancia futura a doce meses: rosa, dólares por unidad del índice.
- Brecha: oscilador en el segundo eje, expresado en porcentaje.
- Tasa de referencia para la Brecha: Letra del Tesoro de Estados Unidos a 3 meses (FRED DTB3), UST1Y (DGS1), UST5Y (DGS5) o UST10Y (DGS10). La posición defensiva del backtest usa siempre la Letra a 3 meses.

Precio y ganancia futura conservan escala logarítmica en el eje principal. La Brecha compara el rendimiento de ganancias con la tasa seleccionada: EPS / Precio × 100 − UST; con la Letra a 3 meses, se resta su rendimiento equivalente de inversión; con UST se resta el rendimiento de ese vencimiento. Las operaciones no se disparan por percentiles: Compra ocurre al cruzar la Brecha hacia arriba del umbral absoluto configurable (0 a 5), y Venta al cruzar hacia abajo del umbral absoluto configurable (-5 a 0). La normalización impide que ambos umbrales se superpongan. Los percentiles P10/P50/P90 son referencias descriptivas de la distribución histórica y no intervienen en las señales. Es una regla experimental, no una prima de riesgo accionaria validada ni un pronóstico del retorno a doce meses.

Los umbrales de Compra y Venta son configurables. Mediana y percentiles se calculan desde la primera observación disponible, sin período de espera, y pueden usar historia total o ventanas móviles de 1, 5 y 10 años. Yardeni 1979–1987 inicia los estadísticos con sus 36 observaciones trimestrales aproximadas. Desde 1988, FED/LSEG y FactSet aportan la historia mensual comparable; cuando coinciden en un mes prevalece FactSet. La ventana afecta las curvas estadísticas de percentiles y mediana. Esas curvas se calculan exclusivamente con observaciones reales hasta cada fecha y terminan en el último dato observado: no incorporan ni se prolongan con proyecciones. La proyección de Brecha, cuando se activa, se muestra separada y no modifica las estadísticas ni el backtest.

La fecha de precio y tasa siempre es un cierre verificable compartido por ^GSPC y la serie de tasa seleccionada (DTB3, DGS1, DGS5 o DGS10). Para FactSet sin cierre explícito, el consenso del último informe publicado dentro del mes puede anclarse al cierre mensual de ^GSPC y las tasas disponibles solo cuando no existe un cierre FactSet verificable ni una observación LSEG mensual para ese mes; la fecha del informe queda conservada por separado. No se arrastra una tasa entre días ni se interpola en el histórico.

Brecha y tasa de referencia comparten un único eje derecho porque ambas se expresan en porcentaje; sus marcas se muestran sin decimales y el cursor conserva dos decimales. El eje de precio y ganancia futura es logarítmico.

El cursor unificado muestra una sola fecha y valores nominales. Las proyecciones de precio, ganancia futura, Brecha y tasa se extienden doce meses desde el último dato disponible. Precio y EPS proyectados continúan en punteado con el color de su serie realizada. La tasa UST real diaria continúa desde su último dato observado con el mismo color y pasa a punteado al enlazarse con el forward implícito derivado de la curva par diaria del U.S. Treasury. Este criterio se aplica a UST1Y, UST5Y y UST10Y. La Brecha mantiene el mismo color entre realizado y proyectado; percentiles y mediana se mantienen punteados y extienden su trayectoria calculada con precio, EPS y tasa proyectados. No se muestra media histórica.

La posición defensiva del backtest se compara con T-Bill a 3 meses, mientras que la tasa seleccionada (T-Bill 3M, UST1Y, UST5Y o UST10Y) solo determina la Brecha y las señales. La comparación del encabezado usa el mismo índice de S&P 500 con dividendos netos reinvertidos que la referencia del backtest; no compara el precio desnudo del índice con una estrategia de retorno total.

La aplicación toma los rendimientos par oficiales, interpola linealmente entre vencimientos y reconstruye factores de descuento por bootstrap con cupones semestrales. Deriva 1Y–2Y para UST1Y, 1Y–6Y para UST5Y y 1Y–11Y para UST10Y. Es una aproximación propia: el Tesoro publica tasas par (no forwards ni una curva diaria cero cupón) y su metodología oficial utiliza una interpolación monotone-convex distinta; la tasa derivada no es una previsión oficial.

## El optimizador evalúa 10.400 combinaciones de umbrales absolutos y tasa de señal, pero ajusta desde 1988 para excluir la digitalización aproximada de Yardeni. La validación fuera de muestra también parte de 1988. El resumen de desempeño muestra la diferencia entre la tasa anual compuesta de la estrategia y la de SPY en puntos porcentuales anualizados, los ciclos cerrados y la caída máxima de ambos. El diferencial acumulado relativo se conserva internamente para ordenar el optimizador. Con menos de diez ciclos cerrados, la pantalla advierte que la muestra es insuficiente y no presenta el resultado como evidencia de una ventaja repetible.

## Fuente de verdad

actualizar.py genera la interfaz y data/sp500_forward_eps_integrado.csv conserva el registro auditable. docs/index.html no se edita manualmente.
