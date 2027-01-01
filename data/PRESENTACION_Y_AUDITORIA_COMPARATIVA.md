# Comparativa: resultados y métricas opcionales

## Propósito

La pantalla compara carteras y activos sobre un intervalo común. El gráfico principal presenta la evolución patrimonial con una base configurable (por defecto, 100). La base se aplica al primer dato válido de cada serie dentro de la muestra que corresponda; cuando existe una prueba fuera de muestra, el corte de entrenamiento queda identificado en el gráfico.

## Tabla y período

El encabezado RESULTADOS muestra el intervalo efectivo en formato día/mes/año y su duración en años, calculada con los días reales entre los cierres extremos. En escritorio, los encabezados y valores de la tabla se presentan a 11 px, de forma uniforme en 1280×680 y 1920×1080; esta normalización no modifica anchos, unidades, datos ni redondeos. Las cuatro métricas (Retorno, Riesgo, Eficiencia y Máx. caída) comparten exactamente el mismo ancho de columna. El texto contextual identifica la «Evaluación fuera de muestra» cuando el rango permite separar una muestra de entrenamiento de al menos dos años y una prueba de al menos seis meses. La duración total del período ya aparece en el encabezado, por lo que no se repite la cantidad de años de la prueba. Con entrenamiento de 0%, el resultado se calcula de punta a punta. Si el rango no reúne las condiciones mínimas, no se presenta una evaluación externa ficticia.

Los diferenciales entre las series elegidas se expresan en porcentajes enteros en los tooltips. Se elimina la antigua área de «Brecha relativa» del gráfico: el diferencial patrimonial ya está disponible en las interacciones y no necesita un segundo trazado de área que compita con la evolución base 100.

## Control de entrenamiento

El porcentaje de entrenamiento se modifica únicamente con las flechas arriba/abajo, en incrementos de diez puntos y con límites de 0% y 90%. El valor queda visible junto a los controles; no se ofrece un desplegable para elegir porcentajes. El estado interno se conserva en un campo oculto para mantener la compatibilidad con el cálculo, el guardado y la restauración de preferencias. En escritorio, los chips de selección de series, los selectores y las acciones de esta barra comparten una altura mínima de 27 px para conservar una línea de control homogénea.

## Métrica adicional del eje derecho

El selector «Eje derecho» admite una sola opción, apagada por defecto:

- **Eficiencia**: retorno anualizado (CAGR) dividido por la desviación negativa anualizada, menos uno; expresado en porcentaje.
- **Máx. caída**: mayor retroceso porcentual desde un máximo alcanzado desde el comienzo de la muestra aplicable.

Ambas se calculan de manera expansiva: en cada fecha utilizan únicamente cierres observados hasta esa fecha. Para la prueba fuera de muestra, la ventana comienza en el corte; en una comparación de punta a punta, comienza en el primer cierre válido del rango. Las métricas se muestran como líneas punteadas con el color de su serie y comparten un único eje derecho. El eje permanece oculto cuando el selector está apagado. Las escalas mantienen sus unidades propias; se homologa el número de divisiones, no sus magnitudes.

La eficiencia requiere al menos veinte retornos y una desviación negativa no nula. La caída máxima requiere una secuencia suficiente para observar al menos dos retornos. Antes de cumplir esos requisitos, la serie no muestra valores. Una ausencia de dato no equivale a cero.

## Distribución del Óptimo

El anillo ocupa el ancho disponible dentro del panel, mantiene el centro geométrico y muestra etiquetas y porcentajes fuera de los segmentos. No se reserva una leyenda lateral redundante. La línea horizontal punteada del gráfico principal marca el nivel Base 100 y permite identificar el punto de partida de cada serie.

## Supuestos y límites

La optimización no permite posiciones vendidas, rebalancea anualmente y descuenta una fricción del 0,1815% sobre el volumen operado. El cálculo es retrospectivo y no constituye una recomendación. El uso de ETF vigentes puede introducir sesgo de supervivencia; el 65% neto de distribuciones es un supuesto del modelo, no una liquidación fiscal individual.

La simulación es retrospectiva; no es una recomendación. Los resultados dependen del período, las series seleccionadas y los supuestos indicados.
