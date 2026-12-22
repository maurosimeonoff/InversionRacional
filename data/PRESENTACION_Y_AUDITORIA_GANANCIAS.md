# Ganancias del S&P 500: señales manuales y lectura

## Precio, ganancias y Brecha
La vista superpone el precio nominal del S&P 500, la ganancia futura o pasada y la Brecha entre rendimiento de ganancias y tasa del Tesoro de EE. UU. La tasa defensiva del modelo es la Letra del Tesoro de EE. UU. a 3 meses. Los umbrales de compra y venta son absolutos y se configuran manualmente.

## Variación del precio en N semanas
La señal utiliza el precio nominal del índice S&P 500, sin dividendos ni retorno total, y trabaja con cierres semanales. El parámetro N admite de 1 a la cantidad máxima de semanas disponible.

Las barras son verdes si la variación es positiva y coral si es negativa. La línea horizontal punteada representa el último valor observado de esa misma ventana y conserva su signo y color durante todo el gráfico. El control de activación muestra u oculta conjuntamente las barras y la referencia. El valor actual se informa en el rótulo de la señal, no como una etiqueta flotante en el extremo del gráfico.

La variación es una señal visual descriptiva; no se usa como filtro automático de compra/venta ni tiene un umbral arbitrario fijo. Las operaciones de la estrategia se derivan de los cruces manuales de Brecha entre los niveles de compra y venta y la posición defensiva en Letra del Tesoro de EE. UU. a 3 meses.

## Estadísticos y períodos
Los estadísticos históricos permanecen disponibles y se calculan con la ventana histórica total. El gráfico muestra la mediana histórica de la Brecha y, en la vista futura, la proyección de doce meses. Los rangos incluyen 1, 2, 3, 4, 5 y 10 años, además de los rangos cortos y el histórico completo.

El optimizador de umbrales y semanas, junto con sus etiquetas de ciclo, patrimonio diferencial, caída máxima y validación fuera de muestra, queda temporalmente retirado de la interfaz. No se eliminan los datos ni las rutinas de auditoría reutilizables.

## Escalas y presentación
El precio y las ganancias conservan escalas logarítmicas independientes; Brecha/tasa y variación del precio tienen ejes derechos separados. Se usa una cantidad estándar de seis divisiones en los ejes numéricos. El gráfico aprovecha más ancho horizontal y las fuentes de ejes y controles se homologan con la legibilidad de Cartera.
