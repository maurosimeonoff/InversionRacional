# Cartera: lectura de Consolidado y Ponderación

## Asignación de cartera

Los selectores de SPY, QQQ y BRK agrupan en una misma ficha el nombre del activo, el deslizador y el porcentaje numérico. El porcentaje se presenta junto al número, dentro del control, con la paleta semántica de cada activo: violeta para SPY, rosa para QQQ y marfil para BRK. El tramo completado del deslizador y los botones que asignan el 100% a un vehículo reutilizan esos colores. La lógica de edición conserva pesos enteros que suman exactamente 100%; cambiar un control redistribuye los otros dos según las reglas de asignación existentes.

## Sankey de Resultados

En escritorio, el Sankey ocupa la altura disponible dentro del panel, descontando encabezado y márgenes; no se fija un máximo que deje una franja inferior vacía. Plotly se redimensiona cuando cambia el contenedor y se valida en 1280 × 680 y 1920 × 1080. Los nodos muestran el nombre completo y la variación porcentual interanual, redondeada al entero; los tooltips de nodos y flujos repiten solo esa variación. El ancho de cada flujo sigue representando el importe del trimestre actual, por lo que la magnitud económica no se pierde. No se duplican en la etiqueta ni en el tooltip los importes actuales y anteriores. El rótulo visible «Seguros corporativos y otros» conserva el nombre original en los datos de origen. La vista tabular de respaldo presenta concepto y variación interanual.

## Consolidado

La vista dispone de tres niveles explícitos:

- **Global**: distribución de la asignación elegida entre SPY, QQQ y Berkshire Hathaway. El anillo inicial utiliza un diámetro mayor para aprovechar el espacio disponible cuando hay tres participaciones. Seleccionar una porción permite enfocar la cartera en ese vehículo.
- **Transición inicial**: al terminar la bienvenida, la vista Global permanece visible durante 7 segundos y luego pasa automáticamente a Sector, siempre que el usuario no haya elegido otra vista ni seleccionado un vehículo. La transición no modifica los pesos.
- **Sector**: barras verticales ordenadas de mayor a menor exposición, con el porcentaje de cartera sobre cada barra y una línea de acumulado en un eje secundario de 0% a 100%. Incluye los once sectores GICS, Efectivo y Privados; los nombres se muestran completos y el detalle emergente informa el aporte de SPY, QQQ y BRK. Al seleccionar una barra de un sector GICS se abre su distribución por industrias.
- **Industria**: exposición agregada por industria para las acciones cotizadas de toda la cartera. La clasificación procede de Yahoo Finance y es complementaria, no una clasificación GICS oficial. Al seleccionar una industria, el anillo muestra las empresas que la componen. El texto de cantidad utiliza singular cuando hay una sola empresa destacada.

En Sector, cada barra representa el peso de la categoría sobre la cartera total y la línea refleja el acumulado de las categorías en el orden descendente. En los anillos de Industria, cada porción representa el peso de esa industria dentro de la cartera; sus detalles informan el aporte combinado de SPY, QQQ y BRK. Efectivo y Privados se excluyen de la agrupación por Industria porque no representan acciones con una industria empresarial comparable.

Los botones permiten saltar directamente entre los tres niveles y no cambian la asignación de SPY, QQQ y BRK. La transición automática solo se ejecuta al ingresar desde la bienvenida; una selección manual cancela el temporizador. Si una porción del nivel Global cambia la asignación a un solo vehículo, volver a pulsar Global recupera la asignación previa. Los anillos de Global e Industria conservan su centro y aumentan moderadamente el tamaño de sus etiquetas; el nivel Sector usa etiquetas completas en vertical y márgenes reservados para evitar recortes.

## Ponderación

Las barras apiladas muestran el peso de cada posición descompuesto en aportes de SPY, QQQ y BRK. Las posiciones se ordenan por exposición final. La línea del eje derecho representa la cobertura acumulada de las posiciones visibles; tanto las marcas del eje como sus valores se expresan en porcentaje. El resto de la cartera no incluido entre las posiciones visibles queda fuera de la suma representada.

Los controles permiten definir el número de posiciones o el porcentaje de cobertura que se desea alcanzar. Cambiar esos controles afecta la visualización y no altera la asignación entre SPY, QQQ y BRK.

## Presentación

En pantallas de escritorio, Consolidado ocupa aproximadamente un tercio del ancho disponible y Ponderación los dos tercios restantes. El anillo inicial usa una geometría ampliada y centrada, sin reducir el margen necesario para las etiquetas. En ventanas estrechas, los paneles se apilan para evitar comprimir las etiquetas y los controles. La retícula transversal utiliza 12 px (aproximadamente 3 mm a escala CSS 1x) entre componentes independientes y como relleno interior; los elementos de un mismo grupo compacto pueden acercarse sin romper esa separación entre módulos. Los cálculos conservan la precisión original; los porcentajes de los anillos se redondean al entero más cercano y los valores de barras y acumulados mantienen un decimal.
