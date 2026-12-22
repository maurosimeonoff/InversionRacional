# Comparativa: presentación, métricas y validación

## Gráfico base 100

El gráfico principal compara trayectorias acumuladas normalizadas a 100 en un mismo inicio. La serie de precio utiliza retornos totales netos de distribuciones y fricciones; no son precios nominales. El eje izquierdo muestra exclusivamente esa evolución base 100.

Los selectores de diferencia permiten elegir dos series para que el hover del gráfico informe su diferencial. Se redondea a cero decimales. El diferencial no se dibuja como una segunda curva ni como un área de fondo: se eliminó el gráfico de «Brecha relativa» porque competía visualmente con la evolución de patrimonio.

## Eje derecho opcional

El selector **Eje derecho** comienza en «Desactivado». Solo permite una métrica adicional a la vez:

- **Eficiencia:** relación acumulada entre CAGR y desviación negativa. Se calcula con la misma definición de la tabla de resultados: \((CAGR/DSD-1)\times100\), donde DSD es la desviación negativa anualizada de los retornos diarios.
- **Máxima caída:** peor retroceso acumulado desde el máximo histórico alcanzado hasta cada fecha. Se expresa como porcentaje negativo y no como una caída positiva.

Ambas métricas se calculan incrementalmente en una pasada por los retornos diarios, evitando recalcular el histórico completo para cada fecha. La serie se inicia en el mismo punto que el gráfico base 100: inicio del período o corte de prueba, según corresponda. El eje derecho se agrega solo cuando el usuario selecciona una métrica y existe una serie válida. Se limita a siete divisiones y sus valores de hover no muestran decimales.

## Entrenamiento y prueba fuera de muestra

El selector de entrenamiento admite 0% a 90% en pasos de 10 puntos. Las flechas arriba/abajo modifican el porcentaje; la flecha desplegable nativa se oculta para evitar duplicar controles.

Con 0%, no hay separación entre entrenamiento y prueba. Con entrenamiento positivo, la evaluación fuera de muestra solo se habilita si hay al menos dos años de entrenamiento y seis meses de prueba. Cuando se habilita:

- El gráfico y los resultados corresponden al tramo de prueba.
- El rango se presenta como «dd/mm/aaaa – dd/mm/aaaa», con espacios a ambos lados del guion.
- Debajo de la tabla RESULTADOS se informa «Prueba fuera de muestra de entrenamiento: X.X años», con un decimal.

Si el período no alcanza los mínimos, el resultado se trata como dentro de muestra y no se etiqueta como prueba independiente.

## Tabla RESULTADOS

Las columnas de Retorno, Riesgo, Eficiencia y Máxima caída conservan el mismo ancho. Los diferenciales se redondean a cero decimales. La tabla sigue siendo la fuente principal de métricas resumidas; el eje derecho es opcional y no sustituye estos resultados.

## Distribución del Óptimo

La distribución se representa con un anillo centrado, de tamaño limitado al panel. Los porcentajes se muestran dentro de los segmentos y la leyenda compacta debajo del anillo contiene nombre, color y ponderación. No se colocan etiquetas fuera del gráfico: así se evita que nombres largos empujen el anillo hacia los bordes o lo desplacen fuera del contenedor.

El panel debe respetar el alto disponible y permitir que el anillo se reduzca antes de provocar desbordamiento. El contenedor y todos sus hijos deben declarar `min-width:0` cuando participan de flex o grid.

## Criterios de interfaz

- Vista de validación principal: 1280 × 680 px; segunda referencia: 1920 × 1080 px.
- Los controles de Comparativa homologan altura y tipografía con Cartera.
- Espaciado general basado en la unidad de 12 px (aproximadamente 3 mm).
- Ejes y diferenciales sin decimales innecesarios.
- Ninguna etiqueta, leyenda o gráfico puede desbordar su panel.
- El HTML publicado se genera desde `actualizar.py`; no editar `docs/index.html` manualmente.
