# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta un recorrido cronológico único por variable:
- Precio del S&P 500: blanco, puntos nominales del índice.
- Ganancia futura a doce meses: rosa, dólares por unidad del índice.
- Brecha experimental: oscilador en el segundo eje, expresado en puntos porcentuales; el selector alterna entre UST1Y y UST10Y.
- Tasa de referencia: rendimiento diario del Treasury estadounidense a uno o diez años (FRED DGS1/DGS10), en un tercer eje porcentual.

Precio y ganancia futura conservan escala logarítmica en el eje principal. La Brecha reemplaza la curva visible de P/G futura; P/G futura se mantiene en la auditoría de datos. Cada mes se compara solo con observaciones válidas disponibles hasta esa fecha. Mediana, percentiles y media comienzan en la primera observación; no hay espera de 120 meses. Los límites de relativamente cara/barata son configurables. Los estadísticos admiten historia total acumulada o ventanas móviles de 5 y 10 años; el mismo percentil de la ventana elegida define las áreas rojas y verdes. Yardeni 1979–1987 inicia los estadísticos con sus 36 observaciones trimestrales aproximadas, visibles como tales en el cursor. Desde 1988, FED/LSEG y FactSet aportan la historia mensual comparable; cuando coinciden en un mes prevalece FactSet.

La fecha de precio y tasa siempre es un cierre verificable compartido por ^GSPC y DGS1/DGS10. Para FactSet sin cierre explícito, el consenso del último informe publicado dentro del mes puede anclarse al cierre mensual de ^GSPC y las tasas disponibles solo cuando no existe un cierre FactSet verificable ni una observación LSEG mensual para ese mes; la fecha del informe queda conservada por separado. No se arrastra una tasa entre días ni se interpola en el histórico. Yardeni se incorpora a la curva y a los estadísticos desde enero de 1979 con 36 muestras trimestrales aproximadas (1979–1987). La fuente y la calidad aproximada se identifican en el cursor; desde 1988, la frecuencia mensual FED/LSEG y FactSet domina el cálculo, sin duplicar los meses de control.

Brecha = ganancia futura / precio del S&P 500 × 100 − UST1Y o UST10Y, según el selector. Un percentil bajo indica que la brecha es reducida frente a su historia disponible; un percentil alto indica que es elevada frente a esa historia. Es una comparación experimental, no una prima de riesgo accionaria validada ni un pronóstico del retorno a doce meses.

El titular presenta precio y ganancia futura sin decimales, Brecha con un decimal y la tasa seleccionada con un decimal. Los dos ejes porcentuales se rotulan sin decimales; La tasa seleccionada se ubica a la derecha del eje de Brecha. El cursor unificado muestra una sola fecha y valores nominales; no repite la fecha en cada tooltip. Las proyecciones de precio, ganancia futura y Brecha a doce meses se muestran punteadas. La Brecha proyectada interpola entre la última tasa DGS1/DGS10 observada y el forward implícito derivado de la curva par diaria publicada por el U.S. Treasury. La aplicación toma los rendimientos par oficiales, interpola linealmente entre vencimientos y reconstruye factores de descuento por bootstrap con cupones semestrales. Deriva 1Y–2Y para la referencia UST1Y y 1Y–11Y para UST10Y. Es una aproximación de cálculo propia: el Tesoro publica tasas par (no forwards ni una curva diaria cero cupón) y su metodología oficial utiliza una interpolación monotone-convex distinta; la tasa derivada no es una previsión oficial.

## Fuente de verdad

`actualizar.py` genera la interfaz y `data/sp500_forward_eps_integrado.csv` conserva el registro auditable. `docs/index.html` no se edita manualmente.
