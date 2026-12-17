# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta una única serie de ganancias por vez:
- Precio del S&P 500: blanco, puntos nominales del índice.
- Ganancia futura a doce meses: violeta Accenture, dólares por unidad del índice.
- Ganancia pasada: EPS trailing reportado por FactSet, también violeta; solo se muestra cuando existe una observación publicada.
- Brecha y tasa: tonos violetas en el eje derecho compartido, expresado en porcentaje sin decimales en sus marcas.
- Señales: compra verde y venta roja.

El eje principal presenta Precio y Ganancia con escala logarítmica. La opción Futura utiliza el consenso de EPS a doce meses. La opción Pasada utiliza el EPS trailing que FactSet informa en sus reportes; su cobertura disponible es irregular y comienza en 2021. Los faltantes se conservan como faltantes: no se interpolan, no se reconstruyen y no se extiende esa serie a décadas sin datos. Al elegir Pasada, el gráfico, las señales, el backtest y el optimizador utilizan exclusivamente su tramo observable.

La Brecha se calcula como EPS / Precio × 100 − tasa seleccionada. Con la Letra a 3 meses se resta su rendimiento equivalente de inversión; con UST se resta el rendimiento de ese vencimiento. La tasa elegida determina la señal; la posición defensiva del backtest siempre utiliza la Letra del Tesoro de Estados Unidos a 3 meses. Compra ocurre al cruzar la Brecha hacia arriba el umbral absoluto configurable (0 a 5), y Venta al cruzar hacia abajo el umbral configurable (-5 a 0). La normalización impide que ambos umbrales se superpongan. Los percentiles P10/P50/P90 son referencias descriptivas, no disparan operaciones.

## Fechas, fuentes y proyecciones

La ganancia futura integra Yardeni 1979–1987 (36 muestras trimestrales aproximadas), FED/LSEG-I/B/E/S desde enero de 1988 y FactSet desde junio de 2017, priorizando FactSet cuando hay observaciones comparables. La ganancia pasada se obtiene del campo EPS trailing publicado en los informes FactSet; la disponibilidad irregular desde 2021 implica una muestra mucho más corta. No se mezclan ambas definiciones ni se completa el pasado con valores forward.

La fecha de precio y tasa debe corresponder a observaciones de mercado verificables. En el histórico de ganancias futuras se conservan por separado la fecha del informe y la fecha efectiva del precio. No se interpolan tasas en el histórico. Para el EPS trailing, las tasas publicadas se emparejan con la observación anterior disponible dentro de cinco días.

Las proyecciones de precio, ganancia futura, Brecha y tasa se conservan en la vista Futura. Son escenarios visuales de doce meses y no intervienen en señales, backtest, percentiles ni optimización. La vista Pasada no proyecta EPS trailing. Las curvas históricas P10/P50/P90 y la mediana terminan en la última observación real y no incorporan proyecciones.

La posición defensiva del backtest se compara con T-Bill a 3 meses. El índice de referencia utiliza retorno total: antes de enero de 1993 se aproxima reinvirtiendo el 65% neto del dividendo anualizado de Shiller; desde el inicio de SPY se utiliza su serie ajustada con el mismo tratamiento neto. La reconstrucción previa a SPY es mensual y aproximada, no un registro exacto de distribuciones.

## Optimización y lectura del resultado

El optimizador evalúa 10.400 combinaciones de umbrales absolutos y tasa de señal para la serie de ganancias seleccionada. La vista Futura comienza en 1988 para excluir la digitalización aproximada de Yardeni del ajuste. La vista Pasada comienza en su primera observación trailing válida. No se optimiza la ventana estadística ni la tasa defensiva, que permanece fija en T-Bill a 3 meses.

El resultado principal es la diferencia de riqueza frente a SPY: patrimonio final de la estrategia menos patrimonio final de SPY, como porcentaje del capital inicial común. Incluye la fricción del 0,1815% por cada operación de compra o venta y los dividendos netos de SPY. No es la diferencia de CAGR. Se muestran también ciclos cerrados y caída máxima. Con menos de diez ciclos cerrados, la muestra es insuficiente para inferir una ventaja repetible. En la vista Pasada, la cobertura temporal corta exige especial cautela.

## Tasas y limitaciones

DTB3 publica una tasa de descuento sobre base 360 días. Se convierte a rendimiento equivalente de inversión y se capitaliza entre observaciones; esto representa renovar Letras de tres meses, no mantener una letra individual hasta vencimiento.

Para proyectar UST1Y, UST5Y y UST10Y, la aplicación deriva tasas forward desde la curva par diaria del U.S. Treasury mediante bootstrap semestral e interpolación lineal. Es una aproximación propia: el Tesoro publica tasas par, no forwards ni una curva diaria cero cupón, y su metodología oficial utiliza una interpolación monotone-convex distinta. Las tasas derivadas no son previsiones oficiales.

Óptimo es retrospectivo, no un pronóstico. La Brecha es experimental y no constituye una prima de riesgo validada. Los resultados no garantizan resultados futuros ni constituyen asesoramiento financiero.

## Regla de mantenimiento

Antes de cada implementación que modifique una pantalla, actualizar su entrada correspondiente en `AYUDA_PANTALLAS` dentro de `actualizar.py` y la documentación metodológica aplicable. La ayuda y la interfaz deben publicarse en el mismo cambio. `docs/index.html` se genera exclusivamente mediante `actualizar.py`; no se edita manualmente.
