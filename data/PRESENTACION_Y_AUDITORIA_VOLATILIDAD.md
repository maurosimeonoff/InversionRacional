# Volatilidad: datos, cálculo y metodología

## Serie de volatilidad

La pantalla utiliza exclusivamente el **VIX oficial de Cboe**, con cierres diarios desde el 02/01/1990:

https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv

No se empalma el VIX con otro índice de volatilidad. El rango 1979–1989 corresponde únicamente al histórico de precios del S&P 500 utilizado para construir la referencia de retornos; no es historia del VIX ni integra el análisis condicionado por su nivel.

En cada actualización se consulta el histórico completo y se concilia por fecha contra el registro anterior. Si la fuente corrige una observación, prevalece el valor oficial actualizado. Ante un fallo transitorio se conserva el último histórico validado y se informa el error. El payload público conserva una sola serie, identificada como `vix`.

## Frecuencia del umbral

El usuario define un solo umbral. Al abrir la pantalla, el valor inicial toma el último cierre VIX disponible, redondeado al entero más cercano. Se puede editar manualmente o restaurar con el botón correspondiente.

- Volatilidad elevada: cierre VIX **igual o superior** al umbral.
- Volatilidad baja: cierre VIX inferior al umbral.
- La frecuencia mostrada es: cierres VIX iguales o superiores al umbral / total de cierres VIX válidos de Cboe. El denominador incluye todo el histórico VIX observado, independientemente de que exista un precio del S&P 500 coincidente.
- La tabla de retornos exige que la fecha VIX coincida con una fecha de precio del S&P 500. Por eso puede haber cierres VIX que cuentan para la frecuencia pero no para los promedios de retorno. En el conjunto auditado hay 9.341 cierres VIX y 9.306 coincidencias con el calendario de precios del índice.

## Retorno total neto futuro del S&P 500

La fecha de observación debe existir en el calendario diario de precios del índice. Cada horizonte se calcula por cantidad de ruedas: 1, 5, 21, 63, 126, 252, 504, 756, 1.008, 1.260 y 2.520. El retorno parte del cierre de la fecha observada y termina en el cierre de N ruedas después.

- Desde enero de 1993 se utiliza el índice diario de retorno total neto de SPY disponible en el payload, construido desde Close y distribuciones con indice_retorno_total_neto.
- Antes de enero de 1993 se acumula el retorno diario de precio de ^GSPC y se incorpora el rendimiento anualizado de dividendos de Shiller disponible, prorrateado por 252 ruedas y reinvirtiendo el 65%. Es una extensión diaria aproximada, no una serie oficial de retorno total del índice.
- La retención supuesta del 35% se aplica a las distribuciones, no a la variación de precio.
- El calendario utilizado se corta en la última fecha de cierre VIX publicada. Así no se aprovecha un precio del S&P 500 del mismo día que todavía pueda ser una cotización intradiaria, ni se presenta como completo un horizonte cuyo último dato no sea un cierre confirmado.
- No se completa ni interpola un horizonte que todavía no alcanzó su fecha final. Cada media utiliza solo retornos observados y completos.

## Estadística presentada

Para cada horizonte y régimen, la tabla informa la media aritmética de los retornos acumulados netos de todas las fechas completas. El diferencial se calcula con las medias de precisión completa y recién después se redondea para mostrarlo; restar porcentajes ya redondeados puede producir diferencias aparentes de 0,1 puntos porcentuales.

El detalle emergente de cada celda incluye mediana, porcentaje de retornos positivos, peor retorno, cantidad de episodios y media por episodio. Los episodios se forman dentro de cada régimen: observaciones separadas por menos de 63 ruedas consecutivas se agrupan, y cada episodio aporta su primer cierre válido. No son episodios de inversión ni operaciones ejecutadas.

Los retornos futuros de fechas próximas se superponen. Por lo tanto, el número de cierres no equivale al número de observaciones estadísticas independientes; los promedios y diferenciales son descriptivos y no demuestran capacidad predictiva ni causalidad.

## Comparación agrupada por nivel de VIX

La pantalla permite alternar entre dos clasificaciones complementarias:

- **Intervalos absolutos:** grupos [0,10), [10,20), …, [90,100]. Solo se muestran intervalos con observaciones; por eso los tramos extremos sin cierres no ocupan espacio ni se completan artificialmente.
- **Deciles históricos:** cortes por cuantiles de la muestra observada. Los valores empatados permanecen en el mismo grupo, por lo que el tamaño de los deciles puede diferir ligeramente y, ante empates amplios, pueden resultar menos de diez grupos efectivos.

Los casos y frecuencias de esta tabla se calculan sobre las fechas que tienen simultáneamente un cierre VIX y un precio del S&P 500; su denominador es el total de esas fechas coincidentes. No debe confundirse con la frecuencia del umbral dinámico, cuyo denominador incluye todos los cierres VIX válidos de Cboe.

Para cada grupo se presenta la media del retorno total neto del S&P 500 a 1, 2, 5 y 10 años, junto con el diferencial frente a la media de todas las observaciones completas para ese mismo horizonte. El gráfico permite elegir el horizonte y muestra ese diferencial por grupo. La comparación utiliza la misma definición de retorno, corte temporal y regla de completitud que el análisis por umbral.

Los tamaños de muestra de cada horizonte se reducen a medida que aumenta el plazo. El número de fechas de entrada no representa observaciones independientes: los retornos futuros se superponen. Los deciles facilitan comparar segmentos de tamaño parecido, pero no eliminan esa dependencia temporal ni convierten el análisis en una prueba causal.

## Comparación agrupada por nivel de VIX

La pantalla permite alternar entre dos clasificaciones complementarias:

- **Intervalos absolutos:** grupos [0,10), [10,20), …, [90,100]. Solo se muestran intervalos con observaciones; los tramos extremos vacíos no ocupan espacio ni se completan artificialmente.
- **Deciles históricos:** cortes por cuantiles de la muestra observada. Los valores empatados permanecen en el mismo grupo, por lo que el tamaño de los deciles puede diferir ligeramente y, ante empates amplios, pueden resultar menos de diez grupos efectivos.

Los casos y frecuencias de esta tabla se calculan sobre las fechas que tienen simultáneamente un cierre VIX y un precio del S&P 500; su denominador es el total de esas fechas coincidentes. No debe confundirse con la frecuencia del umbral dinámico, cuyo denominador incluye todos los cierres VIX válidos de Cboe.

Para cada grupo se presenta la media del retorno total neto del S&P 500 a 1, 2, 5 y 10 años, junto con el diferencial frente a la media de todas las observaciones completas para ese mismo horizonte. El gráfico permite elegir el horizonte y muestra ese diferencial por grupo. La comparación utiliza la misma definición de retorno, corte temporal y regla de completitud que el análisis por umbral.

Los tamaños de muestra de cada horizonte se reducen a medida que aumenta el plazo. El número de fechas de entrada no representa observaciones independientes: los retornos futuros se superponen. Los deciles facilitan comparar segmentos de tamaño parecido, pero no eliminan esa dependencia temporal ni convierten el análisis en una prueba causal.

## Límites de interpretación

- La media de retornos acumulados no es un CAGR ni una rentabilidad anualizada.
- No se incorporan costos de entrada/salida, impuestos personales ni deslizamiento.
- Antes de 1993, el componente de dividendos depende de una aproximación con datos mensuales de Shiller.
- El porcentaje de frecuencia describe cuántas sesiones tuvieron VIX en el régimen seleccionado; no es una probabilidad de caída o suba futura.
- El umbral clasifica observaciones históricas. No constituye por sí solo una señal de compra o venta.
