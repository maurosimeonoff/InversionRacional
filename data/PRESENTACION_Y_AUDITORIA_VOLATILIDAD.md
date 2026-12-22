# Volatilidad: VIX, deciles y umbral actual

## Universo y muestra coincidente
El análisis usa la serie oficial VIX de Cboe y la serie diaria de precios del S&P 500. Para cada observación VIX se exige un cierre del S&P 500 en la misma fecha. Las fechas VIX sin cierre coincidente no se imputan ni se trasladan a la rueda anterior o posterior.

En la publicación auditada, la serie VIX contiene 9.342 observaciones y la muestra coincidente VIX/S&P 500 contiene 9.307. Las 35 fechas sin cierre del S&P 500 se excluyen de los retornos futuros. Los conteos que se muestran en la tabla y en la frecuencia del umbral usan siempre la muestra coincidente.

## Deciles y acumulado
Los cierres se ordenan de menor a mayor VIX y se dividen por rango en diez grupos de tamaño lo más similar posible. Si un valor repetido queda en el límite, puede aparecer en dos deciles contiguos; se prioriza conservar diez grupos comparables y un acumulado legible. La columna «Acum.» muestra la proporción acumulada real de observaciones.

## Retornos futuros y referencia
Para cada horizonte de 1, 2, 3, 4, 5 y 10 años se calcula el retorno total futuro del S&P 500 desde el cierre coincidente de VIX. La fila «Histórico» muestra la media absoluta de toda la muestra con horizonte completo. Las celdas de deciles y de las condiciones del umbral muestran el diferencial frente a esa media histórica. El gráfico representa el diferencial por decil para el horizonte seleccionado; la columna correspondiente queda resaltada.

Desde 1993 se utiliza SPY con distribuciones netas; antes, precio del índice más dividendos Shiller aproximados. El 35% de retención es un supuesto sobre distribuciones, no una tasa fiscal personal. Los horizontes se superponen, por lo que las observaciones no son independientes ni prueban causalidad.

## Umbral actual
El umbral se puede cambiar manualmente. «Mayor» incluye VIX igual al umbral; «Menor» incluye únicamente valores inferiores. El botón «VIX actual» permanece activo solo mientras el umbral seleccionado coincide con el último cierre redondeado. La tabla única muestra deciles, histórico total, Mayor, Menor y Diferencial sin alternar vistas.
