# Volatilidad: datos y metodología

## Series

- VIX moderno: cierres diarios de Cboe, desde enero de 1990, https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv. La serie anterior a 2003 está reconstruida por Cboe con la metodología moderna.
- VXO original: cierres diarios de Cboe S&P 100 Volatility Index, desde el 2 de enero de 1986 hasta el 23 de septiembre de 2021. Se recupera de FRED VXOCLS, cuya fuente declarada es Cboe: https://fred.stlouisfed.org/graph/fredgraph.csv?id=VXOCLS.
- Las dos series permanecen separadas; no se empalman ni se asumen equivalentes.
- En cada actualización se descargan los históricos completos y se concilian por fecha contra el registro anterior. La última respuesta validada prevalece cuando corrige una fecha; ante un fallo se conserva el último histórico válido. Se guarda una única serie acumulada por indicador dentro de docs/ultima_publicacion.json.

## Retorno futuro del S&P 500

La fecha de observación debe existir en el calendario diario de precios del índice. Cada horizonte se calcula por cantidad de ruedas: 1, 5, 21, 63, 126, 252, 504, 756, 1.008, 1.260 y 2.520.

- Desde enero de 1993 se utiliza la serie diaria de retorno total neto de SPY existente en el payload, calculada desde Close y distribuciones con indice_retorno_total_neto.
- Antes de enero de 1993 se acumula el retorno diario de precio de ^GSPC y se incorpora el rendimiento anualizado de dividendos de Shiller disponible, prorrateado por 252 ruedas y reinvirtiendo el 65%. Es una extensión diaria de la reconstrucción histórica de Ganancias, no una serie oficial de retorno total del índice.
- La hipótesis de retención del 35% se aplica a distribuciones, no a la variación de precio.
- No se completa ni interpola un horizonte que todavía no alcanzó su fecha final. Cada promedio usa solo los retornos observados y completos.

## Umbral único y dinámico

La pantalla no enumera una grilla de umbrales ni episodios individuales. El usuario selecciona VIX o VXO y define un único umbral. Al abrir con VIX, el valor inicial se toma del último cierre disponible del VIX, redondeado al entero más cercano. Puede editarse manualmente y el botón de retorno restaura el valor actual.

- Volatilidad elevada: cierre igual o superior al umbral.
- Volatilidad baja: cierre inferior al umbral.
- La tabla compara los promedios del retorno futuro neto en ambos grupos para cada horizonte y muestra el diferencial.
- El gráfico presenta la diferencia entre esos promedios; no muestra umbrales fijos ni episodios individuales.
- El recuento n corresponde a observaciones con horizonte completo. Las ventanas futuras se superponen, por lo que no son observaciones independientes.


## Limitaciones

- VIX y VXO miden volatilidad implícita con metodologías y universos de opciones distintos.
- El VXO fue discontinuado; no tiene valor vigente.
- Antes de 1993, el componente diario por dividendos es una aproximación basada en el rendimiento mensual Shiller y su prorrateo por rueda.
- El rendimiento futuro se calcula desde el cierre de la fecha observada y no incorpora costos de entrada/salida, impuestos personales ni deslizamiento.
- Las medias describen resultados históricos; no demuestran causalidad ni implican que un nivel de VIX prediga rendimientos futuros.
