# Cartera: lectura de Consolidado y Ponderación

## Consolidado

La vista dispone de tres niveles explícitos:

- **Global**: distribución de la asignación entre SPY, QQQ y Berkshire Hathaway. Al terminar la bienvenida se muestra primero el anillo global, con el mayor diámetro compatible con el área de trazado. Ocho segundos después pasa automáticamente a Sector, salvo que el usuario haya intervenido o elegido otro nivel.
- **Sector**: barras verticales apiladas que descomponen cada sector en aportes de SPY, QQQ y BRK. La línea del eje derecho muestra el porcentaje acumulado. A la derecha se conserva el espacio de lectura para el nombre, el peso total y el desglose por fuente. Seleccionar una barra abre las industrias de ese sector.
- **Industria**: mantiene el anillo para explorar las empresas que componen cada industria. La clasificación procede de Yahoo Finance y es complementaria, no una clasificación GICS oficial. Los textos distinguen singular y plural según la cantidad de empresas.

Los botones permiten saltar directamente entre niveles y no cambian la asignación de SPY, QQQ y BRK. Una elección manual, una modificación de pesos o un clic de exploración cancela la transición automática pendiente. Si una porción del nivel Global cambia la asignación a un solo vehículo, volver a pulsar Global recupera la asignación previa.

Efectivo y Privados se incluyen en la agrupación sectorial, pero se excluyen del análisis por industria porque no representan acciones con una industria empresarial comparable.

## Selectores de cartera

SPY, QQQ y BRK conservan una paleta única en etiquetas, valores, controles deslizantes, botones de selección total y barras apiladas:
- SPY: violeta `#A100FF`.
- QQQ: rosa `#FF50A0`.
- BRK: marfil `#E6E6DC`.

El porcentaje se integra visualmente con el campo numérico. El deslizador y el campo numérico siguen sincronizados; los porcentajes mostrados no sustituyen el valor calculado.

## Ponderación

Las barras apiladas muestran el peso de cada posición descompuesto en aportes de SPY, QQQ y BRK. Las posiciones se ordenan por exposición final. La línea del eje derecho representa la cobertura acumulada de las posiciones visibles; tanto las marcas del eje como sus valores se expresan en porcentaje. El resto de la cartera no incluido entre las posiciones visibles queda fuera de la suma representada.

Los controles permiten definir el número de posiciones o el porcentaje de cobertura que se desea alcanzar. Cambiar esos controles afecta la visualización y no altera la asignación entre SPY, QQQ y BRK.

## Sistema de diseño aplicable

- La separación de referencia es 3 mm entre elementos y en los rellenos de los componentes. Para evitar inconsistencias de escala física entre monitores, se implementa como un token lógico común cercano a 12 CSS px a escala 1x.
- No se permiten desbordamientos de selectores, fondos, etiquetas ni gráficos.
- La referencia de tipografía para controles, cifras, etiquetas y subtítulos es la pantalla Cartera.
- Prioridad de validación: 1280 × 680. Las pantallas mayores deben aprovechar el espacio disponible sin deformar los gráficos.
- El tamaño del anillo debe calcularse a partir del contenedor y mantener el centro al cambiar de nivel.

## Fuentes y precisión

El aporte final es el peso de cada tenencia en su fuente multiplicado por el peso asignado a esa fuente. Las acciones de BRK dentro de SPY se sustituyen para evitar doble conteo. El cálculo conserva la precisión original; el redondeo se aplica únicamente a la presentación.
