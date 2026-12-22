# Comparativa: métricas, muestra y lectura del gráfico

## Períodos y entrenamiento
La selección de período ofrece rangos cortos, 1, 2, 3, 4, 5 y 10 años, y el histórico completo. El porcentaje de entrenamiento se modifica con dos flechas, en pasos de diez puntos porcentuales, con límites de 0% a 90%. El campo es de solo lectura y no abre un menú.

El rango de fechas corresponde a los cierres realmente utilizados después de conciliar la disponibilidad de todas las series seleccionadas. Cuando existe una muestra de prueba válida, se informa su duración en años con un decimal. La muestra de prueba no participa en el ajuste del Óptimo.

## Índice base 100
Las series se normalizan a 100 en el mismo inicio de comparación. Se utilizan los precios de retorno total disponibles y las fricciones definidas por el modelo; por eso la trayectoria incorpora dividendos y costos de operación. El índice principal conserva su escala independiente.

## Eje derecho opcional
El eje secundario está desactivado por defecto. Se puede elegir una sola métrica:
- **Eficiencia**: retorno anualizado compuesto dividido por la desviación negativa anualizada, menos uno, expresado como porcentaje. Se calcula de forma acumulada desde la misma fecha base que el índice.
- **Máxima caída**: retroceso acumulado desde el máximo previo de la serie, expresado como porcentaje negativo.

Ambas métricas utilizan las mismas series de cartera, dividendos y fricciones del gráfico base 100. Activar el eje secundario solo cambia la visualización; no modifica el cálculo de retorno ni riesgo de la tabla.

## Presentación
Las columnas Retorno, Riesgo, Eficiencia y Máx. caída tienen el mismo ancho. Los diferenciales se muestran sin decimales. La distribución del Óptimo se limita a un anillo centrado dentro del panel, con etiquetas internas para evitar desbordamientos.
