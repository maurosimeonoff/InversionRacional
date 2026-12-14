# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias presenta un recorrido cronológico único por variable:
- Precio del S&P 500: blanco, puntos nominales del índice.
- Ganancia futura a doce meses: rosa, dólares por unidad del índice.
- Brecha experimental: oscilador en el segundo eje, expresado en puntos porcentuales; la clasificación se basa en percentiles históricos expansivos.
- UST10Y: rendimiento diario del Treasury estadounidense a diez años (FRED DGS10), en un tercer eje porcentual.

Precio y ganancia futura conservan escala logarítmica en el eje principal. La Brecha reemplaza la curva visible de P/G futura; P/G futura se mantiene en la auditoría de datos. Cada mes se compara con los meses comparables anteriores, nunca con observaciones futuras. El percentil se habilita después de 120 meses previos: P20 o inferior, relativamente cara; P80 o superior, relativamente barata; entre ambos, zona intermedia. P10/P50/P90 y las medias de 5 y 10 años se calculan de manera expansiva o móvil con información disponible hasta cada fecha. La serie Yardeni de 1979–1987 se mantiene en la trayectoria, pero no participa en la clasificación estadística.

La fecha de precio y tasa siempre es un cierre verificable compartido por ^GSPC y DGS10. Para FactSet sin cierre explícito, el consenso del último informe publicado dentro del mes puede anclarse al cierre mensual de ^GSPC y DGS10 solo cuando no existe un cierre FactSet verificable ni una observación LSEG mensual para ese mes; la fecha del informe queda conservada por separado. No se arrastra DGS10 entre días ni se interpola. Yardeni se incorpora a la curva desde enero de 1979 con 36 muestras trimestrales aproximadas (1979–1987), pero se excluye de medias y percentiles por su frecuencia y definición operativa distinta.

Brecha = ganancia futura / precio del S&P 500 × 100 − UST10Y. Un percentil bajo indica que la brecha es reducida frente a su historia disponible; un percentil alto indica que es elevada frente a esa historia. Es una comparación experimental, no una prima de riesgo accionaria validada ni un pronóstico del retorno a doce meses.

El titular presenta precio y ganancia futura sin decimales, Brecha con un decimal y UST10Y con un decimal. Los dos ejes porcentuales se rotulan sin decimales; UST10Y se ubica a la derecha del eje de Brecha. El cursor unificado muestra una sola fecha y valores nominales; no repite la fecha en cada tooltip. Las proyecciones a doce meses se muestran punteadas, sin extender el oscilador ni la tasa hacia fechas futuras.

## Fuente de verdad

`actualizar.py` genera la interfaz y `data/sp500_forward_eps_integrado.csv` conserva el registro auditable. `docs/index.html` no se edita manualmente.
