# Presentación continua y auditoría interna de Ganancias

## Presentación

La pantalla Ganancias presenta una única serie de ganancias por vez:

- **Precio del S&P 500:** blanco, puntos nominales del índice, eje izquierdo logarítmico.
- **Ganancia futura a doce meses:** violeta, dólares por unidad del índice, eje logarítmico independiente.
- **Ganancia pasada:** ganancias reportadas de cuatro trimestres de Shiller, también violeta; se aplican con tres meses de rezago y se emparejan con el cierre del mes efectivo. Comparte el eje independiente de ganancias.
- **Brecha:** lila (`#DCAFFF`); **tasa:** rosa (`#FF50A0`), ambas en el primer eje derecho porcentual.
- **Variación del precio de N semanas:** barras en el gráfico principal y en un eje derecho porcentual propio. Positivas en verde (`#45C17A`), negativas en rojo suave (`#E7838D`).
- **Referencia actual de variación:** línea horizontal punteada en el último valor calculado para N semanas. Verde si el valor es positivo y roja si es negativo. Su etiqueta de leyenda incluye «actual ±X%» y utiliza un cuadrado como marcador. La leyenda activa u oculta conjuntamente barras y referencia.
- **Mediana histórica de la Brecha:** única curva estadística visible (P50). P10 y P90 se mantienen fuera del gráfico para reducir la saturación.
- **Señales:** compra verde y venta roja.

El gráfico conserva escalas logarítmicas independientes para precio y ganancias. Brecha y tasa comparten un eje derecho; variación del precio utiliza otro eje derecho. El resumen conserva precio, ganancia seleccionada, P/G, E/P, Brecha y percentil histórico calculado exclusivamente con observaciones reales.

## Variación del precio de N semanas

La serie utiliza el precio nominal del índice S&P 500 de `SPX.daily_price_series`: agrupa cierres diarios por semana ISO y conserva el último cierre bursátil disponible de cada semana. No utiliza SPY, dividendos, ajustes por distribuciones ni reinversión. Para cada semana t:

\[
R_{t,N}=\left(\frac{P_t}{P_{t-N}}-1\right)\times100
\]

N es un número entero de semanas con cierre de mercado. El valor inicial es 52; el usuario puede definirlo entre 1 y el máximo de semanas históricas disponibles menos una. N=1 compara el último cierre de una semana con el último cierre de la semana anterior. El cálculo se realiza sobre la serie semanal completa antes de aplicar el intervalo visible, por lo que conserva correctamente la ventana al cambiar de período.

La línea de referencia representa el valor actual de esa misma variación, no un umbral fijo ni un parámetro de optimización. No existe la referencia fija de −3,4%. El último valor no se repite como una etiqueta flotante sobre el gráfico: queda integrado en el nombre de la leyenda, por ejemplo «Variación del precio de 52 semanas (actual +7%)». La línea es punteada, toma el color del signo y se puede activar u ocultar junto con las barras desde la leyenda. La referencia es descriptiva: **no filtra las señales de compra y venta ni modifica los umbrales de Brecha**.

## Brecha, tasas y señales

La Brecha se calcula como:

\[
\text{Brecha}=\frac{\text{EPS}}{\text{Precio}}\times100-\text{Tasa de referencia}
\]

La tasa de señal y la posición defensiva de la simulación utilizan siempre la Letra del Tesoro de EE. UU. a 3 meses (T-Bill 3M); no hay selector de vencimiento. Compra ocurre al cruzar la Brecha hacia arriba el umbral absoluto configurable (0 a 5), y Venta al cruzar hacia abajo el umbral configurable (-5 a 0). La normalización impide que ambos umbrales se superpongan. La variación semanal del precio es una serie visual independiente y no interviene en la detección de cruces.

P10, P50 y P90 se conservan como estadísticas del histórico total disponible, pero en la pantalla solo se dibuja la mediana P50 como referencia descriptiva; ninguna de estas estadísticas dispara operaciones.

## Fechas, fuentes y proyecciones

La ganancia futura integra Yardeni 1979–1987 (36 muestras trimestrales aproximadas), FED/LSEG-I/B/E/S desde enero de 1988 y FactSet desde junio de 2017, priorizando FactSet cuando hay observaciones comparables. La ganancia pasada utiliza ganancias reportadas de cuatro trimestres de Shiller, mensualizadas e incorporadas con tres meses de rezago; la definición difiere del consenso futuro de FactSet.

La fecha de precio y tasa debe corresponder a observaciones de mercado verificables. En el histórico futuro se conservan por separado fecha de informe y fecha efectiva del precio. En la serie Shiller, la fecha de origen se desplaza tres meses y se empareja con el cierre del mes correspondiente; las tasas se vinculan únicamente con observaciones anteriores disponibles dentro de cinco días. No se interpolan tasas.

Las proyecciones de precio, ganancia futura, Brecha y tasa se muestran activadas por defecto en la vista Futura. Son escenarios visuales de doce meses y no intervienen en señales, backtest ni percentiles. La vista Pasada no proyecta EPS trailing. La curva histórica de mediana (P50) termina en la última observación real y no incorpora proyecciones; P10 y P90 no se dibujan.

## Simulación y supuestos

La posición defensiva se compara con la Letra del Tesoro de EE. UU. a 3 meses. El índice de referencia utiliza retorno total: antes de enero de 1993 se aproxima reinvirtiendo el 65% neto del dividendo anualizado de Shiller; desde el inicio de SPY se utiliza su serie ajustada con el mismo tratamiento neto. La reconstrucción previa a SPY es aproximada, no un registro exacto de distribuciones.

Cada cambio de posición simulado aplica una fricción de 0,1815% en cada pata. La simulación se conserva para representar transiciones y marcas de compra/venta en el gráfico; no se presentan métricas de ciclos cerrados, delta de patrimonio, caída máxima ni validación fuera de muestra.

## Retiro del optimizador

El optimizador de Ganancias fue retirado de la interfaz y de la lógica ejecutable. Los niveles de compra y venta se administran manualmente. No se ejecuta una búsqueda automática de combinaciones, no se aplica un umbral fijo de variación semanal y no se restaura desde preferencias una optimización anterior.

Se conservan el resumen estadístico de mercado (precio, ganancias, P/G, E/P, Brecha y percentil), las series históricas, las proyecciones visuales, los controles manuales, las señales de cruce y la simulación necesaria para dibujar las transiciones. No se muestran ni calculan como resultado visible: ciclos cerrados, diferencia de patrimonio frente a SPY, caída máxima de la estrategia o prueba fuera de muestra del optimizador.
