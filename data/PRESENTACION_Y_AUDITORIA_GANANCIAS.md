# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta una única serie de ganancias por vez:
- Precio del S&P 500: blanco, puntos nominales del índice, en el eje izquierdo logarítmico.
- Ganancia futura a doce meses: violeta Accenture, dólares por unidad del índice, en un eje logarítmico independiente a la derecha.
- Ganancia pasada: ganancias reportadas de cuatro trimestres de Shiller, también violeta; se aplican con tres meses de rezago y se emparejan con el cierre del mes efectivo. Usa el mismo eje independiente de ganancias.
- Brecha: lila (#DCAFFF); tasa: rosa (#FF50A0), ambas en el primer eje derecho compartido, expresado en porcentaje sin decimales en sus marcas.
- Variación N semanas: barras sobre cierres semanales del S&P 500 integradas al gráfico principal, en un eje derecho porcentual propio, independiente de Brecha/tasa y Ganancia; verde (#45C17A) para variaciones positivas, rojo suave (#E7838D) para negativas y línea punteada rosa (#FF50A0) para el último valor visible.
- Mediana histórica de la Brecha: única curva estadística visible (P50); P10 y P90 se mantienen fuera del gráfico para reducir la saturación.
- Señales: compra verde y venta roja.

Precio y Ganancia conservan sus escalas logarítmicas independientes. Brecha y tasa comparten un eje derecho; Variación N semanas utiliza otro eje derecho porcentual independiente. El encabezado resume precio, ganancia seleccionada, P/G, E/P, Brecha y percentil histórico calculado solo con observaciones reales de esa serie. En el gráfico se conserva únicamente la curva de mediana histórica total (P50) de la Brecha; las referencias P10 y P90 no se dibujan. La opción Futura utiliza el consenso de EPS a doce meses. La opción Pasada utiliza ganancias reportadas de cuatro trimestres de Shiller, mensualizadas por interpolación lineal entre totales trimestrales. No es una definición idéntica a FactSet ni debe describirse como GAAP puro. Para evitar anticipación, cada dato se aplica con tres meses de rezago y se empareja con el cierre del mes efectivo. No se extrapolan observaciones ausentes. Al elegir Pasada, el gráfico, las señales, el backtest y el optimizador utilizan exclusivamente esta serie rezagada.

La serie «Variación N semanas» utiliza el precio nominal del índice S&P 500 de `SPX.daily_price_series`: agrupa los cierres diarios por semana ISO y conserva el último cierre bursátil disponible de cada semana. La línea blanca del gráfico muestra esos mismos cierres semanales. No utiliza SPY, dividendos, ajustes por distribuciones ni reinversión. Para cada semana t se calcula:

[
R_{t,N}=\left(\frac{P_t}{P_{t-N}}-1\right)\times100
]

N es un número entero de semanas con cierre de mercado. El valor inicial es 5; el usuario puede definirlo entre 1 y el máximo de semanas históricas disponibles menos una. N=1 compara el último cierre de una semana con el último cierre de la semana anterior. El cálculo se realiza sobre la serie semanal completa antes de aplicar el intervalo visible, por lo que conserva correctamente la ventana al cambiar de período. Las barras se integran en el gráfico principal sobre un eje derecho porcentual propio, separado del eje derecho de Brecha y tasa; el eje izquierdo conserva el precio logarítmico. Se reducen las líneas de referencia horizontales para evitar saturación visual. El botón permite activar o desactivar las barras; N y el estado se guardan con las demás preferencias al pulsar «Establecer». La línea punteada rosa señala el último valor visible. Es una variación histórica descriptiva, no una señal predictiva ni recomendación operativa.

La Brecha se calcula como EPS / Precio × 100 − rendimiento equivalente de inversión de la Letra del Tesoro de Estados Unidos a 3 meses (DTB3). La tasa de señal y la posición defensiva del backtest utilizan siempre esa misma referencia; no hay selector de vencimiento. Compra ocurre al cruzar la Brecha hacia arriba el umbral absoluto configurable (0 a 5), y Venta al cruzar hacia abajo el umbral configurable (-5 a 0). La normalización impide que ambos umbrales se superpongan. P10, P50 y P90 se conservan como estadísticas del histórico total disponible, pero en la pantalla solo se dibuja la mediana P50 como referencia descriptiva; ninguna de estas estadísticas dispara operaciones.

## Fechas, fuentes y proyecciones

La ganancia futura integra Yardeni 1979–1987 (36 muestras trimestrales aproximadas), FED/LSEG-I/B/E/S desde enero de 1988 y FactSet desde junio de 2017, priorizando FactSet cuando hay observaciones comparables. La ganancia pasada utiliza ganancias reportadas de cuatro trimestres de Shiller, mensualizadas e incorporadas con tres meses de rezago; la definición difiere del consenso futuro de FactSet. No se empalman ni se mezclan ambas series.

La fecha de precio y tasa debe corresponder a observaciones de mercado verificables. En el histórico futuro se conservan por separado fecha de informe y fecha efectiva del precio. En la serie Shiller, la fecha de origen se desplaza tres meses y se empareja con el cierre del mes correspondiente; las tasas se vinculan únicamente con observaciones anteriores disponibles dentro de cinco días. No se interpolan tasas.

Las proyecciones de precio, ganancia futura, Brecha y tasa se muestran activadas por defecto en la vista Futura. Son escenarios visuales de doce meses y no intervienen en señales, backtest, percentiles ni optimización. La vista Pasada no proyecta EPS trailing. La curva histórica de mediana (P50) termina en la última observación real y no incorpora proyecciones; P10 y P90 no se dibujan.

La posición defensiva del backtest se compara con la Letra del Tesoro de Estados Unidos a 3 meses. El índice de referencia utiliza retorno total: antes de enero de 1993 se aproxima reinvirtiendo el 65% neto del dividendo anualizado de Shiller; desde el inicio de SPY se utiliza su serie ajustada con el mismo tratamiento neto. La reconstrucción previa a SPY es mensual y aproximada, no un registro exacto de distribuciones.

## Optimización y lectura del resultado

El optimizador evalúa combinaciones de umbrales absolutos con la tasa de señal fija en la Letra del Tesoro de Estados Unidos a 3 meses, sobre el período y la serie seleccionados. En Futura incluye las muestras aproximadas de Yardeni desde 1979, que deben interpretarse con su incertidumbre documentada; en Pasada utiliza la serie Shiller ya rezagada. La detección del cruce conserva la observación previa al inicio del rango, igual que el gráfico. No se optimiza la ventana estadística ni la tasa defensiva, que permanece fija en la Letra del Tesoro de Estados Unidos a 3 meses.

El indicador se denomina «Ventaja compuesta vs. SPY». Su cálculo es la ventaja compuesta de los ciclos cerrados: para cada salida de SPY hacia T-Bill 3M y posterior reingreso, se calcula el factor de crecimiento de la letra dividido por el factor de SPY durante exactamente las mismas fechas, neto de los costos de ambas transiciones (0,1815% por cambio). Los factores relativos de los ciclos cerrados se multiplican entre sí y se resta uno. Los ciclos abiertos no se incluyen. La caída máxima sigue calculándose sobre toda la trayectoria de la estrategia y de SPY; la diferencia anualizada queda como dato auxiliar. Con menos de diez ciclos cerrados, la muestra es insuficiente para inferir una ventaja repetible. En la vista Pasada, la cobertura temporal corta exige especial cautela.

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


## Modelo de Brecha

La pantalla «Modelo», debajo de Ganancias, contrasta la última Brecha disponible dentro de cada año (sin usar datos posteriores al cierre de diciembre) con el retorno total acumulado del S&P 500 hasta diciembre de uno, dos o tres años después. Reutiliza la serie de Brecha seleccionada (Futura o Pasada) y la referencia fija DTB3; no recalcula señales ni altera el backtest. En la reconstrucción forward trimestral, el dato del año puede corresponder al último trimestre publicado antes de diciembre; se toma solo información disponible a esa fecha.

Para cada horizonte H se forman H fases posibles. En cada fase, los años de inicio se separan exactamente H años: dos grillas para H=2 y tres para H=3. Dentro de cada regresión las ventanas de retorno no se solapan. Se muestran todas las fases sin seleccionar retrospectivamente la más favorable. El retorno total es neto: utiliza la serie mensual del backtest, que reinvierte el 65% de las distribuciones (retención supuesta del 35%) tanto en la reconstrucción histórica con dividendos Shiller hasta 1992 como en el índice de retorno total de SPY desde 1993. No se extrapolan fechas faltantes y se excluye el último año si todavía no cuenta con cierre anual completo.

Cada fase presenta MCO de retorno total acumulado contra Brecha: pendiente, intercepto, R², R² ajustado, error estándar, t, p-valor, intervalo de confianza del 95% de la pendiente, correlación de Spearman y p-valor, pendiente excluyendo las dos observaciones de mayor distancia de Cook, signo de pendiente en ambas mitades y error estándar de regresión. Las fases son grillas alternativas que se superponen entre sí: se informan por separado y no se combinan ni se cuentan como observaciones independientes. Dentro de cada fase los retornos no se solapan, lo que elimina la dependencia mecánica entre ventanas, pero no garantiza residuos estadísticamente independientes. Los p-valores e intervalos clásicos son orientativos; con muestras pequeñas la potencia es limitada. El análisis es descriptivo y no produce señales operativas.
