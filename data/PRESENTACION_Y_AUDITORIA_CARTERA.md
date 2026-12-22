# Cartera: lectura de Consolidado y Ponderación

## Consolidado

La vista dispone de tres niveles explícitos:

- **Global**: distribución de la asignación elegida entre SPY, QQQ y Berkshire Hathaway. El anillo inicial utiliza un diámetro mayor para aprovechar el espacio disponible cuando hay tres participaciones. Seleccionar una porción permite enfocar la cartera en ese vehículo.
- **Transición inicial**: al terminar la bienvenida, la vista Global permanece visible durante 7 segundos y luego pasa automáticamente a Sector, siempre que el usuario no haya elegido otra vista ni seleccionado un vehículo. La transición no modifica los pesos.
- **Sector**: exposición agrupada por los once sectores GICS, más Efectivo y Privados. La selección de un sector permite abrir sus industrias. La representación sectorial en barras queda especificada en el plan de interfaz pendiente de implementación.
- **Industria**: exposición agregada por industria para las acciones cotizadas de toda la cartera. La clasificación procede de Yahoo Finance y es complementaria, no una clasificación GICS oficial. Al seleccionar una industria, el anillo muestra las empresas que la componen. El texto de cantidad utiliza singular cuando hay una sola empresa destacada.

En los niveles Sector e Industria, cada porción representa el peso de esa agrupación en el ámbito mostrado. El detalle de cada porción informa el aporte combinado de SPY, QQQ y BRK. Efectivo y Privados se excluyen de la agrupación por Industria porque no representan acciones con una industria empresarial comparable.

Los botones permiten saltar directamente entre los tres niveles y no cambian la asignación de SPY, QQQ y BRK. La transición automática solo se ejecuta al ingresar desde la bienvenida; una selección manual cancela el temporizador. Si una porción del nivel Global cambia la asignación a un solo vehículo, volver a pulsar Global recupera la asignación previa. El anillo conserva su centro entre niveles y aumenta moderadamente el tamaño de sus etiquetas para facilitar la lectura.

## Ponderación

Las barras apiladas muestran el peso de cada posición descompuesto en aportes de SPY, QQQ y BRK. Las posiciones se ordenan por exposición final. La línea del eje derecho representa la cobertura acumulada de las posiciones visibles; tanto las marcas del eje como sus valores se expresan en porcentaje. El resto de la cartera no incluido entre las posiciones visibles queda fuera de la suma representada.

Los controles permiten definir el número de posiciones o el porcentaje de cobertura que se desea alcanzar. Cambiar esos controles afecta la visualización y no altera la asignación entre SPY, QQQ y BRK.

## Presentación

En pantallas de escritorio, Consolidado ocupa aproximadamente un tercio del ancho disponible y Ponderación los dos tercios restantes. El anillo inicial usa una geometría ampliada y centrada, sin reducir el margen necesario para las etiquetas. En ventanas estrechas, los paneles se apilan para evitar comprimir las etiquetas y los controles. La retícula transversal utiliza 12 px (aproximadamente 3 mm a escala CSS 1x) entre componentes independientes y como relleno interior; los elementos de un mismo grupo compacto pueden acercarse sin romper esa separación entre módulos. Los cálculos conservan la precisión original; los porcentajes mostrados en las etiquetas del anillo se redondean al entero más cercano.
