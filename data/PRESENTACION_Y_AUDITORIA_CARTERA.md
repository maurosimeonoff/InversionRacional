# Cartera: lectura de Consolidado y Ponderación

## Consolidado

La vista dispone de tres niveles explícitos:

- **Global**: distribución de la asignación elegida entre SPY, QQQ y Berkshire Hathaway. Seleccionar una porción permite enfocar la cartera en ese vehículo.
- **Sector**: exposición agrupada por los once sectores GICS, más Efectivo y Privados. Al seleccionar un sector, el anillo muestra sus industrias.
- **Industria**: exposición agregada por industria para las acciones cotizadas de toda la cartera. La clasificación procede de Yahoo Finance y es complementaria, no una clasificación GICS oficial. Al seleccionar una industria, el anillo muestra las empresas que la componen.

En los niveles Sector e Industria, cada porción representa el peso de esa agrupación en el ámbito mostrado. El detalle de cada porción informa el aporte combinado de SPY, QQQ y BRK. Efectivo y Privados se excluyen de la agrupación por Industria porque no representan acciones con una industria empresarial comparable.

Los botones permiten saltar directamente entre los tres niveles y no cambian la asignación de SPY, QQQ y BRK. No hay cambio automático de vista. Si una porción del nivel Global cambia la asignación a un solo vehículo, volver a pulsar Global recupera la asignación previa. El anillo conserva su centro entre niveles y aumenta moderadamente el tamaño de sus etiquetas para facilitar la lectura.

## Ponderación

Las barras apiladas muestran el peso de cada posición descompuesto en aportes de SPY, QQQ y BRK. Las posiciones se ordenan por exposición final. La línea del eje derecho representa la cobertura acumulada de las posiciones visibles; tanto las marcas del eje como sus valores se expresan en porcentaje. El resto de la cartera no incluido entre las posiciones visibles queda fuera de la suma representada.

Los controles permiten definir el número de posiciones o el porcentaje de cobertura que se desea alcanzar. Cambiar esos controles afecta la visualización y no altera la asignación entre SPY, QQQ y BRK.

## Presentación

En pantallas de escritorio, Consolidado ocupa aproximadamente un tercio del ancho disponible y Ponderación los dos tercios restantes. En ventanas estrechas, los paneles se apilan para evitar comprimir las etiquetas y los controles. Los cálculos conservan la precisión original; los porcentajes mostrados en las etiquetas del anillo se redondean al entero más cercano.
