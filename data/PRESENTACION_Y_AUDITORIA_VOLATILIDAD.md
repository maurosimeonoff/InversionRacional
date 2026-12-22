# Volatilidad: datos, cálculo y metodología

## Serie de volatilidad

La pantalla utiliza exclusivamente el **VIX oficial de Cboe**, con cierres diarios desde el 02/01/1990:

https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv

No se empalma el VIX con otro índice de volatilidad. El rango 1979–1989 corresponde únicamente al histórico de precios del S&P 500 utilizado para construir la referencia de retornos; no es historia del VIX ni integra el análisis condicionado por su nivel.

En cada actualización se consulta el histórico completo y se concilia por fecha contra el registro anterior. Si la fuente corrige una observación, prevalece el valor oficial actualizado. Ante un fallo transitorio se conserva el último histórico validado y se informa el error. El payload público conserva una sola serie, identificada como `vix`.

## Conciliación de calendarios y denominadores

El VIX y el precio diario del S&P 500 provienen de fuentes distintas y no tienen exactamente las mismas fechas. En el payload auditado del 22/12/2026:

- Cboe aporta **9.342 cierres VIX**.
- El precio diario del S&P 500 aporta **9.307 fechas coincidentes** con esos cierres VIX.
- Hay 35 fechas con observación VIX pero sin precio del S&P 500 en el conjunto diario utilizado. También existen cuatro fechas del S&P 500 sin observación VIX; estas no forman parte de la muestra condicionada por VIX.

No se completa ni interpola el precio del S&P 500 para igualar artificialmente los denominadores. La muestra común es la intersección exacta de fechas VIX y S&P 500. **Frecuencia, deciles y condiciones respecto del umbral utilizan las mismas 9.307 observaciones coincidentes**; los retornos de cada horizonte utilizan solo las observaciones que ya alcanzaron ese horizonte completo. El gráfico de VIX conserva la serie oficial completa de Cboe y el encabezado muestra únicamente el rango temporal, sin mezclar el total de cierres con la cantidad de fechas emparejadas.

La discrepancia de 35 fechas no es una diferencia de fórmula: corresponde a registros presentes en la serie oficial VIX que no tienen un cierre del S&P 500 en el calendario diario de precios integrado. Entre ellas aparecen fechas que coinciden con feriados de mercado, además de una observación aislada de 2004. Se excluyen de los cálculos que requieren ambas series.

## Umbral actual

El umbral inicial es el último cierre VIX disponible, redondeado al entero más cercano. El usuario puede modificarlo con el campo numérico o el deslizador.

- **Mayor o igual al umbral:** VIX ≥ umbral.
- **Menor al umbral:** VIX < umbral.
- El botón **VIX actual** queda activo cuando el umbral seleccionado coincide con el último cierre VIX redondeado. Si el usuario cambia el umbral a otro valor, el botón se desactiva; al pulsarlo, restaura el umbral vigente.
- La frecuencia se calcula sobre las 9.307 fechas VIX/S&P 500 coincidentes, no sobre los 9.342 registros VIX aislados.

## Tabla unificada: deciles y umbral

La pantalla reúne en una sola tabla el análisis por deciles y las dos condiciones del umbral vigente. No hay selector separado entre «Históricos» y «Umbral actual».

La tabla contiene:

- **Decil:** D1 a D10, ordenados desde los valores VIX más bajos hasta los más altos.
- **VIX:** rango observado dentro del decil.
- **Casos:** cantidad de fechas coincidentes asignadas al grupo.
- **Acum.:** porcentaje acumulado de observaciones al sumar ese decil y los anteriores. El último decil alcanza el 100%. Los empates se mantienen juntos; por eso el acumulado real puede diferir levemente de múltiplos exactos de 10%.
- **Horizontes:** 1, 2, 3, 4, 5 y 10 años.

Los deciles se forman sobre la distribución de las observaciones coincidentes. Los valores empatados no se separan entre deciles. Cada horizonte se calcula con las fechas que tienen retorno completo; por eso la cantidad de casos válidos puede variar entre horizontes aunque la columna «Casos» de cada decil permanezca constante.

La fila **Histórico total**, ubicada debajo de los deciles, muestra el retorno medio absoluto de todas las observaciones coincidentes para cada horizonte. Las celdas de los deciles muestran únicamente el **diferencial porcentual frente a esa media histórica total**, calculado como media del decil menos media histórica del mismo horizonte. La reducción a un solo diferencial por celda evita duplicar la media y su diferencia. El valor absoluto del retorno medio de cada decil permanece disponible en el detalle emergente.

Debajo del histórico total se presentan las dos condiciones del umbral vigente: **Mayor ≥ umbral** y **Menor < umbral**. Para cada una se informa el diferencial frente a la media histórica total del mismo horizonte. La columna del horizonte seleccionado se resalta y el gráfico representa los diferenciales de los diez deciles para ese horizonte.

## Retorno total neto futuro del S&P 500

La fecha de observación debe existir tanto en el histórico VIX como en el calendario diario de precios del índice. Cada horizonte se calcula por cantidad de ruedas de mercado desde el cierre de la fecha observada hasta el cierre de N ruedas después.

- Desde enero de 1993 se utiliza el índice diario de retorno total neto de SPY disponible en el payload, construido desde Close y distribuciones con `indice_retorno_total_neto`.
- Antes de enero de 1993 se acumula el retorno diario de precio de ^GSPC y se incorpora el rendimiento anualizado de dividendos de Shiller disponible, prorrateado por 252 ruedas y reinvirtiendo el 65%. Es una extensión diaria aproximada, no una serie oficial de retorno total del índice.
- La retención supuesta del 35% se aplica a las distribuciones, no a la variación de precio.
- El calendario se corta en la última fecha de cierre VIX publicada. No se aprovecha un precio intradiario ni se presenta como completo un horizonte cuyo último dato no sea un cierre confirmado.
- No se completa ni interpola un horizonte que todavía no alcanzó su fecha final. Cada media utiliza solo retornos observados y completos.

## Estadística presentada

La tabla y el gráfico utilizan medias aritméticas de retornos acumulados netos futuros, no CAGR ni rentabilidades anualizadas. Para cada horizonte, la media histórica total se calcula sobre todos los retornos completos de la muestra común.

El detalle emergente de las celdas incluye mediana, porcentaje de retornos positivos, peor retorno, cantidad de observaciones completas, cantidad aproximada de episodios y media por episodio. Los episodios se forman dentro de cada grupo: observaciones separadas por menos de 63 ruedas consecutivas se agrupan y cada episodio aporta su primer cierre válido. No son operaciones de inversión ejecutadas.

Los retornos futuros de fechas próximas se superponen. Por lo tanto, el número de cierres no equivale al número de observaciones estadísticas independientes; los promedios y diferenciales son descriptivos y no demuestran capacidad predictiva ni causalidad.

## Límites de interpretación

- La media de retornos acumulados no es un CAGR ni una rentabilidad anualizada.
- No se incorporan costos de entrada/salida, impuestos personales ni deslizamiento.
- Antes de 1993, el componente de dividendos depende de una aproximación con datos mensuales de Shiller.
- La frecuencia describe la proporción de sesiones coincidentes que cumplen una condición de VIX; no es una probabilidad de caída o suba futura.
- El umbral clasifica observaciones históricas. No constituye por sí solo una señal de compra o venta.

## Presentación unificada — revisión 22/12/2026

- El gráfico, la tabla por deciles y las condiciones de umbral utilizan la **intersección de fechas VIX–S&P 500**. El VIX bruto puede contener observaciones sin precio del índice; se excluyen de la muestra comparativa. No se muestran conteos brutos separados en el encabezado: arriba queda únicamente el rango temporal de la muestra común.
- El botón **VIX actual** queda activo mientras el umbral coincide con el último cierre VIX que también tiene precio S&P 500. Si el usuario modifica el umbral, se desactiva; al volver a pulsarlo, recupera ese último valor coincidente.
- La tabla única contiene D1–D10, las dos condiciones del umbral vigente y, al final, **Histórico total**. No hay selector entre vistas «Históricos» y «Umbral actual».
- Orden de columnas: Decil, VIX, Casos, 1, 2, 3, 4, 5 y 10 años, Acum. La columna VIX es deliberadamente angosta.
- La columna **Acum.** queda al extremo derecho y representa la secuencia nominal del decil: 10%, 20%, …, 100%. Los tamaños efectivos de cada grupo siguen visibles en **Casos**, porque los empates pueden producir cantidades distintas. Histórico total cierra con 100%.
- Las filas D1–D10 y las condiciones VIX ≥ umbral / VIX < umbral muestran el diferencial frente al retorno medio histórico del mismo horizonte. La fila Histórico total muestra el retorno medio absoluto. Las condiciones no se rotulan como «elevada» o «baja».
- Los encabezados de horizonte son interactivos. Al elegir una columna, se resalta y el gráfico de diferencial representa D1–D10 para ese horizonte. El gráfico usa etiquetas D1–D10, no las etiquetas de los horizontes.
- Horizontes: 1, 2, 3, 4, 5 y 10 años. La tabla y los gráficos se compactan para la referencia de 1280 × 680 px sin scroll vertical accidental.

