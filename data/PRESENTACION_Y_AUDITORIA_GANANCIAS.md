# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta una única serie de ganancias por vez:
- Precio del S&P 500: blanco, puntos nominales del índice, en el eje izquierdo logarítmico.
- Ganancia futura a doce meses: violeta Accenture, dólares por unidad del índice, en un eje logarítmico independiente a la derecha.
- Ganancia pasada: ganancias reportadas de cuatro trimestres de Shiller, también violeta; se aplican con tres meses de rezago y se emparejan con el cierre del mes efectivo. Usa el mismo eje independiente de ganancias.
- Brecha: lila (#DCAFFF); tasa: rosa (#FF50A0), ambas en el primer eje derecho compartido, expresado en porcentaje sin decimales en sus marcas.
- Variación del precio de N semanas: barras sobre cierres semanales del S&P 500 integradas al gráfico principal, en un eje derecho porcentual propio, independiente de Brecha/tasa y Ganancia; verde (#45C17A) para variaciones positivas, rojo suave (#E7838D) para negativas y referencia horizontal punteada con el mismo color del último valor según su signo.
- Mediana histórica de la Brecha: única curva estadística visible (P50); P10 y P90 se mantienen fuera del gráfico para reducir la saturación.
- Señales: compra verde y venta roja.

Precio y Ganancia conservan sus escalas logarítmicas independientes. Brecha y tasa comparten un eje derecho; Variación del precio de N semanas utiliza otro eje derecho porcentual independiente. El encabezado resume precio, ganancia seleccionada, P/G, E/P, Brecha y percentil histórico calculado solo con observaciones reales de esa serie. En el gráfico se conserva únicamente la curva de mediana histórica total (P50) de la Brecha; las referencias P10 y P90 no se dibujan. La opción Futura utiliza el consenso de EPS a doce meses. La opción Pasada utiliza ganancias reportadas de cuatro trimestres de Shiller, mensualizadas por interpolación lineal entre totales trimestrales. No es una definición idéntica a FactSet ni debe describirse como GAAP puro. Para evitar anticipación, cada dato se aplica con tres meses de rezago y se empareja con el cierre del mes efectivo. No se extrapolan observaciones ausentes. Al elegir Pasada, el gráfico, las señales, el backtest y el optimizador utilizan exclusivamente esta serie rezagada.

La serie «Variación del precio de N semanas» utiliza el precio nominal del índice S&P 500 de `SPX.daily_price_series`: agrupa los cierres diarios por semana ISO y conserva el último cierre bursátil disponible de cada semana. La línea blanca del gráfico muestra esos mismos cierres semanales. No utiliza SPY, dividendos, ajustes por distribuciones ni reinversión. Para cada semana t se calcula:

[
R_{t,N}=\left(\frac{P_t}{P_{t-N}}-1\right)\times100
]

N es un número entero de semanas con cierre de mercado. El valor inicial es 52; el usuario puede definirlo entre 1 y el máximo de semanas históricas disponibles menos una. N=1 compara el último cierre de una semana con el último cierre de la semana anterior. El cálculo se realiza sobre la serie semanal completa antes de aplicar el intervalo visible, por lo que conserva correctamente la ventana al cambiar de período. Las barras se integran en el gráfico principal sobre un eje derecho porcentual propio, separado del eje derecho de Brecha y tasa; el eje izquierdo conserva el precio logarítmico. Se reducen las líneas de referencia horizontales para evitar saturación visual. La etiqueta de la señal incluye el último valor calculado con el horizonte seleccionado. La línea horizontal punteada se ubica en ese mismo valor, usa verde si es positivo y rojo suave si es negativo, y se activa u oculta junto con las barras desde la leyenda. No se agrega una segunda etiqueta flotante sobre el gráfico ni una referencia visual fija de −3,4%. N se guarda con las demás preferencias al pulsar «Establecer». Es una variación histórica descriptiva, no una señal predictiva ni recomendación operativa.

La Brecha se calcula como EPS / Precio × 100 − rendimiento equivalente de inversión de la Letra del Tesoro de Estados Unidos a 3 meses (DTB3). La tasa de señal y la posición defensiva del backtest utilizan siempre esa misma referencia; no hay selector de vencimiento. Compra ocurre al cruzar la Brecha hacia arriba el umbral absoluto configurable (0 a 5), y Venta al cruzar hacia abajo el umbral configurable (-5 a 0). La normalización impide que ambos umbrales se superpongan. P10, P50 y P90 se conservan como estadísticas del histórico total disponible, pero en la pantalla solo se dibuja la mediana P50 como referencia descriptiva; ninguna de estas estadísticas dispara operaciones.

## Fechas, fuentes y proyecciones

La ganancia futura integra Yardeni 1979–1987 (36 muestras trimestrales aproximadas), FED/LSEG-I/B/E/S desde enero de 1988 y FactSet desde junio de 2017, priorizando FactSet cuando hay observaciones comparables. La ganancia pasada utiliza ganancias reportadas de cuatro trimestres de Shiller, mensualizadas e incorporadas con tres meses de rezago; la definición difiere del consenso futuro de FactSet. No se empalman ni se mezclan ambas series.

La fecha de precio y tasa debe corresponder a observaciones de mercado verificables. En el histórico futuro se conservan por separado fecha de informe y fecha efectiva del precio. En la serie Shiller, la fecha de origen se desplaza tres meses y se empareja con el cierre del mes correspondiente; las tasas se vinculan únicamente con observaciones anteriores disponibles dentro de cinco días. No se interpolan tasas.

Las proyecciones de precio, ganancia futura, Brecha y tasa se muestran activadas por defecto en la vista Futura. Son escenarios visuales de doce meses y no intervienen en señales, backtest, percentiles ni optimización. La vista Pasada no proyecta EPS trailing. La curva histórica de mediana (P50) termina en la última observación real y no incorpora proyecciones; P10 y P90 no se dibujan.

La posición defensiva del backtest se compara con la Letra del Tesoro de Estados Unidos a 3 meses. El índice de referencia utiliza retorno total: antes de enero de 1993 se aproxima reinvirtiendo el 65% neto del dividendo anualizado de Shiller; desde el inicio de SPY se utiliza su serie ajustada con el mismo tratamiento neto. La reconstrucción previa a SPY es mensual y aproximada, no un registro exacto de distribuciones.

## Optimización y lectura del resultado

El optimizador evalúa combinaciones de umbrales absolutos de Brecha con la tasa de señal fija en la Letra del Tesoro de Estados Unidos a 3 meses, sobre el período y la serie seleccionados, filtrando compras y ventas por la variación semanal del precio del índice. En Futura incluye las muestras aproximadas de Yardeni desde 1979, que deben interpretarse con su incertidumbre documentada; en Pasada utiliza la serie Shiller ya rezagada. La detección del cruce conserva la observación previa al inicio del rango, igual que el gráfico. No se optimiza la ventana estadística ni la tasa defensiva, que permanece fija en la Letra del Tesoro de Estados Unidos a 3 meses.

El optimizador maximiza la **diferencia absoluta de patrimonio final frente a comprar y mantener SPY**, no la ventaja compuesta promedio de los ciclos. Parte de USD 100: el patrimonio de la estrategia y el de SPY se capitalizan en paralelo sobre las mismas fechas. Al cierre, el diferencial mostrado es `capital final de la estrategia − capital final de SPY`, expresado en USD por cada USD 100 iniciales; no es porcentaje ni rentabilidad anualizada. La ayuda emergente del indicador permite auditar el capital inicial y ambos capitales finales. Cada cambio de posición aplica una fricción de 0,1815% en cada una de las dos patas, es decir, dos factores de costo por transición. Un ciclo completo (salir a T-Bill 3M y volver a SPY) tiene dos transiciones y cuatro factores de costo. La cantidad «ciclos cerrados» cuenta solo los reingresos efectivamente completados; una última posición defensiva que continúa al final de la muestra forma un ciclo abierto y no incrementa esa cuenta, aunque su evolución hasta el último cierre sí integra el patrimonio final. El indicador auxiliar de ventaja compuesta de ciclos cerrados no se utiliza como objetivo del optimizador. La caída máxima se calcula sobre toda la trayectoria de estrategia y SPY. En cada corte fuera de muestra, los parámetros se vuelven a optimizar únicamente con la historia previa. **Si la prueba posterior contiene menos de diez ciclos cerrados, su diferencial se muestra como «pendiente (n/10 ciclos)» y no se publica un resultado numérico ni se interpreta como validación.** En la vista Pasada, la cobertura temporal corta exige especial cautela.

## Tasas y limitaciones

DTB3 publica una tasa de descuento sobre base 360 días. Se convierte a rendimiento equivalente de inversión y se capitaliza entre observaciones; esto representa renovar Letras de tres meses, no mantener una letra individual hasta vencimiento.

Para proyectar UST1Y, UST5Y y UST10Y, la aplicación deriva tasas forward desde la curva par diaria del U.S. Treasury mediante bootstrap semestral e interpolación lineal. Es una aproximación propia: el Tesoro publica tasas par, no forwards ni una curva diaria cero cupón, y su metodología oficial utiliza una interpolación monotone-convex distinta. Las tasas derivadas no son previsiones oficiales.

Óptimo es retrospectivo, no un pronóstico. La Brecha es experimental y no constituye una prima de riesgo validada. Los resultados no garantizan resultados futuros ni constituyen asesoramiento financiero.

## Regla de mantenimiento

Antes de cada implementación que modifique una pantalla, actualizar su entrada correspondiente en `AYUDA_PANTALLAS` dentro de `actualizar.py` y la documentación metodológica aplicable. La ayuda y la interfaz deben publicarse en el mismo cambio. `docs/index.html` se genera exclusivamente mediante `actualizar.py`; no se edita manualmente.


## Fuente de ganancia pasada Shiller

- Fuente primaria: [Shiller Data](https://shillerdata.com/), archivo mensual *ie_data.xls*.
- Se utiliza la columna de ganancias reportadas del S&P 500, expresada como total de cuatro trimestres. Desde 1926, la propia fuente mensualiza esta serie mediante interpolación lineal entre totales trimestrales; no equivale al consenso de analistas a doce meses ni debe describirse como una serie GAAP perfectamente homogénea.
- La fecha del dato se desplaza tres meses calendario y se empareja por mes con el cierre negociado de `data/sp500_price_monthly.csv`. El gráfico usa la fecha efectiva de ese cierre.
- El CSV local `data/sp500_shiller_earnings.csv` es un caché validado. El flujo de actualización vuelve a resolver el enlace vigente de `ie_data.xls` desde la página oficial, vuelve a leer encabezados y valida cobertura/no regresión antes de reemplazar el caché.


## Filtro conjunto de Brecha y variación semanal

La estrategia y el optimizador combinan los cruces absolutos de Brecha con la variación del precio del índice en el horizonte N seleccionado. El valor inicial de N es 52 semanas y se conserva en las preferencias. La serie se calcula con cierres semanales del S&P 500 sin dividendos, no con el retorno total de SPY.

- Compra: cruce alcista de Brecha y variación del precio de N semanas menor o igual a −3,4%.
- Venta: cruce bajista de Brecha y variación del precio de N semanas mayor a −3,4%.
- El umbral −3,4% permanece como filtro interno del backtest de señales; no se dibuja como referencia del gráfico. La referencia visible representa exclusivamente la variación actual calculada para N semanas.
- Para cada señal se utiliza el último cierre semanal disponible en esa fecha; no se usa información futura.
- Óptimo busca los umbrales absolutos de Brecha que maximizan la diferencia de patrimonio compuesto frente a SPY, con Letras del Tesoro de Estados Unidos a 3 meses como posición defensiva y fricciones netas.
- La validación fuera de muestra repite el mismo filtro y el mismo horizonte N. Si cambia N, la combinación optimizada deja de estar vigente.

