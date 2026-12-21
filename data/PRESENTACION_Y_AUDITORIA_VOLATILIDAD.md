# Volatilidad: datos y metodología

## Serie utilizada

La pantalla utiliza exclusivamente el **VIX oficial de Cboe**, con cierres diarios desde enero de 1990:

https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv

En cada actualización se consulta el histórico completo y se concilia por fecha contra el registro anterior. Si la fuente corrige una observación, prevalece el valor oficial actualizado. Ante un fallo transitorio se conserva el último histórico validado y se informa el error. El payload público conserva una sola serie, identificada como `vix`.

## Retorno futuro del S&P 500

La fecha de observación debe existir en el calendario diario de precios del índice. Cada horizonte se calcula por cantidad de ruedas: 1, 5, 21, 63, 126, 252, 504, 756, 1.008, 1.260 y 2.520.

- Desde enero de 1993 se utiliza la serie diaria de retorno total neto de SPY existente en el payload, calculada desde Close y distribuciones con `indice_retorno_total_neto`.
- Antes de enero de 1993 se acumula el retorno diario de precio de ^GSPC y se incorpora el rendimiento anualizado de dividendos de Shiller disponible, prorrateado por 252 ruedas y reinvirtiendo el 65%. Es una extensión diaria de la reconstrucción histórica de Ganancias, no una serie oficial de retorno total del índice.
- La hipótesis de retención del 35% se aplica a distribuciones, no a la variación de precio.
- No se completa ni interpola un horizonte que todavía no alcanzó su fecha final. Cada promedio usa solo los retornos observados y completos.

## Umbral único y dinámico

El usuario define un único umbral para VIX. Al abrir la pantalla, el valor inicial se toma del último cierre disponible del VIX, redondeado al entero más cercano. Puede editarse manualmente y el botón de retorno restaura el valor actual.

- Volatilidad elevada: cierre igual o superior al umbral.
- Volatilidad baja: cierre inferior al umbral.
- La tabla compara los promedios del retorno futuro neto en ambos grupos para cada horizonte y muestra el diferencial.
- El gráfico presenta la diferencia entre esos promedios; no muestra umbrales fijos ni episodios individuales.
- El recuento n corresponde a observaciones con horizonte completo. Las ventanas futuras se superponen, por lo que no son observaciones independientes.

## Frecuencia del umbral

Junto al control del umbral se informa la cantidad y el porcentaje de cierres VIX iguales o superiores al nivel elegido. El denominador es el total de cierres VIX válidos de la serie histórica, no la submuestra de fechas cuyo retorno futuro ya completó cada horizonte. Por ejemplo, `VIX ≥ 50 · 0.8% del tiempo observado (75/9,341 cierres)`. El recuento y el porcentaje se recalculan al modificar el umbral.

## Corte temporal y coincidencia con el S&P 500

La tabla de retornos utiliza únicamente fechas que tienen un cierre oficial tanto de VIX como del S&P 500. La serie de precios del índice se corta en la fecha del último cierre oficial disponible del VIX; no se incorporan cotizaciones posteriores, que podrían corresponder a una sesión parcial o a una fecha todavía no conciliada por Cboe. El encabezado del gráfico distingue la cantidad total de cierres VIX de las fechas coincidentes con el S&P 500.

## Limitaciones

- Antes de 1993, el componente diario por dividendos es una aproximación basada en el rendimiento mensual Shiller y su prorrateo por rueda.
- El rendimiento futuro se calcula desde el cierre de la fecha observada y no incorpora costos de entrada/salida, impuestos personales ni deslizamiento.
- Las medias describen resultados históricos; no demuestran causalidad ni implican que un nivel de VIX prediga rendimientos futuros.
