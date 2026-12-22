# Volatilidad: datos, cálculo y metodología

## Serie de volatilidad

La pantalla utiliza exclusivamente el **VIX oficial de Cboe**, con cierres diarios desde el 02/01/1990:

https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv

No se empalma el VIX con otro índice de volatilidad. El rango 1979–1989 corresponde únicamente al histórico de precios del S&P 500 utilizado para construir la referencia de retornos; no es historia del VIX ni integra el análisis condicionado por su nivel.

En cada actualización se consulta el histórico completo y se concilia por fecha contra el registro anterior. Si la fuente corrige una observación, prevalece el valor oficial actualizado. Ante un fallo transitorio se conserva el último histórico validado y se informa el error. El payload público conserva una sola serie, identificada como `vix`.

## Frecuencia del umbral

El usuario define un solo umbral. Al abrir la pantalla, el valor inicial toma el último cierre VIX disponible, redondeado al entero más cercano. Se puede editar manualmente o restaurar con el botón correspondiente.

- Volatilidad elevada: cierre VIX **mayor o igual** al umbral (`VIX ≥ umbral`).
- Volatilidad baja: cierre VIX **inferior** al umbral (`VIX < umbral`).
- La frecuencia mostrada es: cierres VIX mayores o iguales al umbral / total de cierres VIX válidos de Cboe. El denominador incluye todo el histórico VIX observado, independientemente de que exista un precio del S&P 500 coincidente.
- La tabla de retornos exige que la fecha VIX coincida con una fecha de precio del S&P 500. Por eso puede haber cierres VIX que cuentan para la frecuencia pero no para los promedios de retorno. En el conjunto auditado hay 9.341 cierres VIX y 9.306 coincidencias con el calendario de precios del índice.

## Distribución agrupada por nivel de VIX

La vista principal agrupa las observaciones coincidentes de VIX y S&P 500 de dos formas:

- **Intervalos absolutos de 10 puntos:** [0,10), [10,20), …, [90,100]. El límite inferior pertenece al grupo y el superior al siguiente, salvo el último intervalo.
- **Deciles históricos:** los puntos de corte se calculan sobre la distribución observada del VIX. Los valores empatados permanecen juntos; por eso los grupos pueden no tener exactamente el mismo número de observaciones.

Para cada grupo se presentan cantidad de casos y frecuencia sobre el total de fechas coincidentes. A 1, 2, 5 y 10 años se informa el retorno medio total neto; entre paréntesis figura la diferencia frente al promedio histórico de **todas** las observaciones coincidentes para ese mismo horizonte. El gráfico representa esas diferencias y permite elegir el plazo.

La cantidad de casos de una fila incluye todas las observaciones VIX/S&P 500 del grupo. Cada media utiliza solo los casos que ya alcanzaron el horizonte completo correspondiente; la cantidad válida de cada plazo se informa al pasar sobre la celda. Los grupos sin observaciones no se muestran.

## Retorno total neto futuro del S&P 500

La fecha de observación debe existir en el calendario diario de precios del índice. Cada horizonte se calcula por cantidad de ruedas: 1, 5, 21, 63, 126, 252, 504, 756, 1.008, 1.260 y 2.520. El retorno parte del cierre de la fecha observada y termina en el cierre de N ruedas después.

- Desde enero de 1993 se utiliza el índice diario de retorno total neto de SPY disponible en el payload, construido desde Close y distribuciones con indice_retorno_total_neto.
- Antes de enero de 1993 se acumula el retorno diario de precio de ^GSPC y se incorpora el rendimiento anualizado de dividendos de Shiller disponible, prorrateado por 252 ruedas y reinvirtiendo el 65%. Es una extensión diaria aproximada, no una serie oficial de retorno total del índice.
- La retención supuesta del 35% se aplica a las distribuciones, no a la variación de precio.
- El calendario utilizado se corta en la última fecha de cierre VIX publicada. Así no se aprovecha un precio del S&P 500 del mismo día que todavía pueda ser una cotización intradiaria, ni se presenta como completo un horizonte cuyo último dato no sea un cierre confirmado.
- No se completa ni interpola un horizonte que todavía no alcanzó su fecha final. Cada media utiliza solo retornos observados y completos.

## Estadística presentada

En la vista «Umbral actual», para cada horizonte y régimen la tabla informa la media aritmética de los retornos acumulados netos de todas las fechas completas. El diferencial entre volatilidad elevada y baja se calcula con las medias de precisión completa y recién después se redondea para mostrarlo.

En la vista agrupada, cada celda presenta el retorno medio del grupo y, entre paréntesis, la diferencia frente al promedio histórico del mismo plazo. El gráfico usa el horizonte elegido en el control.

El detalle emergente de las celdas del umbral incluye mediana, porcentaje de retornos positivos, peor retorno, cantidad de episodios y media por episodio. Los episodios se forman dentro de cada régimen: observaciones separadas por menos de 63 ruedas consecutivas se agrupan, y cada episodio aporta su primer cierre válido. No son episodios de inversión ni operaciones ejecutadas.

Los retornos futuros de fechas próximas se superponen. Por lo tanto, el número de cierres no equivale al número de observaciones estadísticas independientes; los promedios y diferenciales son descriptivos y no demuestran capacidad predictiva ni causalidad.

## Límites de interpretación

- La media de retornos acumulados no es un CAGR ni una rentabilidad anualizada.
- No se incorporan costos de entrada/salida, impuestos personales ni deslizamiento.
- Antes de 1993, el componente de dividendos depende de una aproximación con datos mensuales de Shiller.
- La frecuencia describe cuántas sesiones tuvieron VIX igual o superior al umbral; no es una probabilidad de caída o suba futura.
- El umbral clasifica observaciones históricas. No constituye por sí solo una señal de compra o venta.
