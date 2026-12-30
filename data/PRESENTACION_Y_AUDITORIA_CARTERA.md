# Cartera: lectura de Consolidado y Ponderación

## Asignación de cartera

Los selectores de SPY, QQQ y BRK agrupan en una misma ficha el nombre del activo, el deslizador y el porcentaje numérico. El porcentaje se presenta junto al número, dentro del control, con la paleta semántica de cada activo: violeta para SPY, rosa para QQQ y marfil para BRK. El tramo completado del deslizador y los botones que asignan el 100% a un vehículo reutilizan esos colores. La lógica de edición conserva pesos enteros que suman exactamente 100%; cambiar un control redistribuye los otros dos según las reglas de asignación existentes.

## Sankey de Resultados

En escritorio, el Sankey ocupa la altura disponible dentro del panel, descontando encabezado y márgenes; no se fija un máximo que deje una franja inferior vacía. Plotly se redimensiona cuando cambia el contenedor y se valida en 1280 × 680 y 1920 × 1080. Los nodos muestran el nombre completo y la variación porcentual interanual, redondeada al entero; los tooltips de nodos y flujos repiten solo esa variación. El ancho de cada flujo sigue representando el importe del trimestre actual, por lo que la magnitud económica no se pierde. No se duplican en la etiqueta ni en el tooltip los importes actuales y anteriores. El rótulo visible «Seguros corporativos y otros» conserva el nombre original en los datos de origen. La vista tabular de respaldo presenta concepto y variación interanual.

## Consolidado

La vista dispone de tres niveles explícitos:

- **Global**: distribución de la asignación elegida entre SPY, QQQ y Berkshire Hathaway. El anillo inicial utiliza un diámetro mayor para aprovechar el espacio disponible cuando hay tres participaciones. Seleccionar una porción permite enfocar la cartera en ese vehículo.
- **Transición inicial**: al terminar la bienvenida, la vista Global permanece visible durante 7 segundos y luego pasa automáticamente a Sector, siempre que el usuario no haya elegido otra vista ni seleccionado un vehículo. La transición no modifica los pesos.
- **Sector**: mapa de áreas ordenadas por peso, con el tamaño de cada rectángulo proporcional a la exposición sobre la cartera total. Incluye los once sectores GICS y dos categorías separadas: Efectivo y Privados. El contador superior informa solo los sectores GICS presentes; nunca suma Efectivo ni Privados como sectores. Las etiquetas completas indican el nombre y el porcentaje, y el detalle emergente informa el aporte de SPY, QQQ y BRK. Al seleccionar un sector GICS se profundiza al mapa de industrias de ese sector.
- **Industria**: mapa de áreas con la exposición agregada por industria para las acciones cotizadas de toda la cartera. La clasificación procede de Yahoo Finance y es complementaria, no una clasificación GICS oficial. Al seleccionar una industria se abre el mapa de empresas que la componen; las empresas principales se muestran individualmente y las restantes se agrupan en Resto.
- **Empresas**: cada rectángulo representa el peso de una empresa dentro de la industria seleccionada y muestra su aporte a la cartera. La navegación conserva el contexto de sector e industria y permite volver a Global, Sector o Industria desde los selectores superiores.

En los mapas de áreas, el área de cada rectángulo representa el peso relativo dentro del conjunto mostrado; no equivale a una serie temporal ni a una valoración. Efectivo y Privados se incluyen en Sector pero se excluyen de Industria y Empresas porque no representan acciones con una industria empresarial comparable. Los tooltips identifican el aporte combinado de SPY, QQQ y BRK. Las etiquetas de peso muestran un decimal; el tooltip conserva dos para distinguir posiciones pequeñas que podrían redondearse a 0,0% en la etiqueta.

Los botones permiten saltar directamente entre Global, Sector e Industria y no cambian la asignación de SPY, QQQ y BRK. Al elegir un sector, el mapa pasa a agrupar sus industrias y el selector activo refleja Industria; al elegir una industria, se muestran sus empresas. La transición automática solo se ejecuta al ingresar desde la bienvenida; una selección manual cancela el temporizador. Si una porción del nivel Global cambia la asignación a un solo vehículo, volver a pulsar Global recupera la asignación previa. El anillo de Global conserva su centro y aprovecha el espacio del panel; los mapas se adaptan al contenedor sin recortes ni franjas desaprovechadas.

## Ponderación

Las barras apiladas muestran el peso de cada posición descompuesto en aportes de SPY, QQQ y BRK. Las posiciones se ordenan por exposición final. La línea del eje derecho representa la cobertura acumulada de las posiciones visibles; tanto las marcas del eje como sus valores se expresan en porcentaje. El resto de la cartera no incluido entre las posiciones visibles queda fuera de la suma representada.

Los controles permiten definir el número de posiciones o el porcentaje de cobertura que se desea alcanzar. Cambiar esos controles afecta la visualización y no altera la asignación entre SPY, QQQ y BRK.

## Presentación

En pantallas de escritorio, Consolidado y Ponderación ocupan cada uno la mitad del ancho disponible (50/50). El anillo inicial usa una geometría ampliada y centrada, sin reducir el margen necesario para las etiquetas. En ventanas estrechas, los paneles se apilan para evitar comprimir las etiquetas y los controles. La retícula transversal utiliza 12 px (aproximadamente 3 mm a escala CSS 1x) entre componentes independientes y como relleno interior; los elementos de un mismo grupo compacto pueden acercarse sin romper esa separación entre módulos. Los cálculos conservan la precisión original; los porcentajes de los anillos se redondean al entero más cercano y los valores de barras y acumulados mantienen un decimal.

## Legibilidad y ajuste de controles
La ayuda superpuesta conserva cuatro secciones con tipografía legible. En portátiles de 14 pulgadas se prioriza una redacción breve y el ajuste de espacios, sin reducir el tamaño de letra ni habilitar desplazamiento interno.


El texto de cada rectángulo de Consolidado selecciona automáticamente entre blanco y oscuro según cuál ofrece mayor contraste relativo frente al color de fondo. Las etiquetas se muestran con tipografía de 15 px y se ocultan cuando el espacio disponible no permite conservar un mínimo legible de 12 px. Esta regla se aplica a los niveles Sector, Industria y Empresas; no altera los pesos ni la clasificación de las posiciones.

En Ponderación, el encabezado, las descripciones y los controles de Posiciones y Cobertura usan una jerarquía tipográfica reforzada. Ambos deslizadores conservan una reserva interior respecto del borde derecho del panel. Al cambiar entre Global, Sector, Industria y Empresas, ambos paneles conservan exactamente el mismo ancho: 50% para Consolidado y 50% para Ponderación. La transición del anillo a los mapas de áreas no modifica el reparto. En ventanas estrechas, los paneles se apilan.


## Efectivo y derivados

En SPY y QQQ, Cash Collateral, Currency Collateral y Synthetic Cash se integran en la exposición de efectivo, incluso cuando el proveedor no informa un ticker. Los dividendos retenidos con peso positivo también se suman a Efectivo. Las filas de dividendos que conservan peso cero se identifican por separado como pendientes.

Cuando falta el %TNA de un dividendo pero la fuente informa valor de mercado, se puede derivar su ponderación si la conciliación del total lo permite. En QQQ, si los pesos informados ya suman 100%, el importe derivado se incorpora ajustando proporcionalmente los pesos conocidos; el dividendo resultante, al tener peso positivo, queda incluido en Efectivo. En SPY se conserva el peso de cada posición conocida y se asigna únicamente el remanente compatible: si una posición material sin %TNA no tiene remanente disponible, se rechaza la captura. No se presenta como pendiente una posición cuyo peso pudo derivarse.

Los futuros y contra-futuros se acumulan mediante suma directa de sus ponderaciones con signo y se presentan separados del efectivo. Un rótulo explícito «Index Future» define un futuro de índice aunque el campo genérico Tipo de Invesco indique «Currency»; los futuros de divisa con Tipo Currency permanecen en la categoría de instrumentos en divisa. «CONTRA FUTURE» identifica por separado la pata negativa. Garantías, instrumentos en divisa y colaterales no reconocidos como efectivo conservan categorías separadas. Esta normalización se acepta únicamente tras conciliar cada fila 1:1 con la API oficial del mismo corte y con su peso dentro de la tolerancia de redondeo. Un peso negativo de otro instrumento se rechaza; también se rechaza un contra-futuro sin contraparte positiva o un neto agregado negativo. No se exige coincidencia textual del mes contractual ni de un campo de vencimiento estructurado.

Para QQQ, el endpoint DNG mensual oficial de Invesco determina composición, pesos y fecha efectiva mediante `effectiveDate`; la fecha se actualiza dinámicamente al último corte que publique el emisor. Se usa `percentageOfTotalNetAssets` con seis decimales y se preservan los pesos originales, sin reescalarlos. Si el endpoint mensual falla, se usa primero el endpoint DNG diario y después el endpoint DNG por CUSIP, ambos como respaldos oficiales de cartera completa y con la misma precisión; se priorizan sobre los porcentajes HTML redondeados. Se valida recuento total, identidad 1:1, CUSIP/ticker, tipo, futuros y suma dentro del redondeo de precisión. «All QQQ holdings» es fuente de contraste; nunca se incorporan filas o pesos de fechas diferentes. En la ayuda contextual de Cartera, el enlace principal de QQQ abre directamente la respuesta JSON mensual para contrastar `effectiveDate`; la ficha `about.html` se conserva como referencia descriptiva complementaria, no como evidencia primaria de fecha. Alphabet admite el nombre genérico `Alphabet Inc` solo cuando CUSIP y ticker confirman la misma clase; las dos clases se consolidan bajo una sola especie económica. Los negativos que no se identifiquen como contra-futuros siguen rechazándose.


## Fecha efectiva y antigüedad

SPY y QQQ conservan la fecha efectiva informada por sus respectivas fuentes oficiales. La antigüedad se calcula en días calendario y se muestra junto a la fecha; no existe un máximo de ruedas que invalide una composición por ser antigua. La tabla Fuentes y la ayuda refrescan sus contadores al cargar la página y al abrir la ayuda, usando el día de Buenos Aires sin sustituir la fecha efectiva. Una fecha vieja puede advertir que la información requiere atención, pero no bloquea por sí sola la publicación. Siguen siendo obligatorios los controles de estructura, posiciones completas, pesos, conciliación de cada fuente y fechas no futuras. Las fechas distintas entre SPY y QQQ se conservan por separado.

Yahoo Finance solo aporta precios y volumen hasta el último cierre completo de NYSE, determinado por el calendario de cierres ordinarios y anticipados más quince minutos de margen. Se descarta la barra de la rueda todavía abierta tanto en el calendario de precios como en el promedio de volumen. La reconstrucción desde caché vuelve a aplicar el corte y conserva alineados los offsets de cada activo. Fuentes informa esa fecha de cierre y la ayuda calcula su antigüedad en horario de Buenos Aires.

La ayuda calcula días calendario para cada fecha BRK por separado: corte trimestral del 13F, presentación SEC, fecha de las cantidades de acciones A/B del último 10-Q, cierre de valuación de acciones, cierre de posiciones japonesas, fecha del balance de efectivo y cierre usado para capitalización. Solo las referencias diarias (valuación, Japón y capitalización) aplican el umbral de cuatro días; 13F, cantidades A/B y balance conservan su edad informativa sin marcarse como retrasos diarios. En Ayuda, cuando una referencia diaria supera ese umbral, solo el contador de días se resalta en rojo tenue, sin texto de alerta ni modificación de la fecha efectiva.

Para Berkshire, la composición pública, las excepciones del 13F, las seis posiciones japonesas, el efectivo neto del balance oficial y la conciliación de capitalización A/B forman un único paquete de publicación. Si falla CNBC, el balance oficial o cualquiera de los controles de Japón/capitalización, se reutiliza el último paquete completo validado y se mantienen por separado sus fechas efectivas originales. Se muestra una advertencia y no se combina una captura parcial nueva con valores históricos ni se recalcula Privados a partir de referencias de fechas distintas.
