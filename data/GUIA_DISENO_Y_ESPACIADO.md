# Guía de diseño y espaciado de Inversión racional

Este documento es la referencia permanente para nuevos desarrollos visuales. Evita que cada pantalla invente tamaños, márgenes, tipografías o colores. Si una decisión nueva contradice esta guía, debe justificarse y documentarse antes de incorporarla.

## 1. Principio de composición

La interfaz es un tablero financiero oscuro, compacto y legible. La prioridad es mostrar datos y gráficos, no decoración. Todas las pantallas deben conservar una jerarquía visual común y aprovechar el área disponible sin provocar scroll accidental, cortes ni desbordamientos.

La pantalla de referencia para validar legibilidad y densidad es **1280 × 680 px** (notebook de 14 pulgadas). La segunda referencia es **1920 × 1080 px**. Una pantalla mayor debe ampliar el espacio útil, no agrandar desproporcionadamente los componentes ni desplazar gráficos.

## 2. Unidad de espaciado

La unidad de espaciado general es **3 mm**, equivalente aproximadamente a **11,34 CSS px** a 96 dpi. Para mantener una grilla simple se implementa como **12 px**.

- Separación predeterminada entre objetos, controles, tarjetas y grupos: **12 px**.
- Padding exterior de tarjetas y bloques principales: **12 px**.
- Separación entre secciones: múltiplos de 12 px.
- Medio módulo de 6 px solo se admite para separación interna de texto, iconos y controles compactos.
- Microespaciado de 3 px solo se admite dentro de una misma unidad visual (por ejemplo, icono y etiqueta), nunca entre objetos independientes.
- No mezclar arbitrariamente 4, 7, 9, 13 o 17 px para resolver una composición. Si un caso exige una excepción, debe quedar documentado.

Los márgenes deben medirse entre cajas visibles, no entre elementos invisibles del DOM. El padding interno de un control no reemplaza la separación entre ese control y el siguiente.

## 3. Tipografía

La familia única es **Inter**, con fallback sans-serif. Cartera es la referencia visual de tamaño y jerarquía.

| Uso | Tamaño base | Criterio |
|---|---:|---|
| Valores numéricos principales | 14 px | Legibles, tabulares y sin decimales superfluos |
| Botones y selectores | 13 px | Misma escala y altura en todas las pantallas |
| Etiquetas, subtítulos y metadatos | 12 px | Contraste suficiente; no reducir para resolver overflow |
| Ejes y marcas de gráficos | 14 px | Homologados entre pantallas |
| Ayuda y detalle secundario | 12 px | Puede reducirse a 11 px en tablas densas |

No achicar la tipografía de una pantalla para que entre. Primero reducir espacios redundantes, columnas innecesarias o etiquetas externas; después reorganizar el contenido. Las cifras deben usar formato tabular.

## 4. Botones y controles

Cartera define el patrón canónico:

- Altura objetivo de botón: **30 px**.
- Tipografía: **13 px**, peso semibold.
- Padding horizontal: **12 px**.
- Radio: **8 px**.
- Estados hover, focus y disabled coherentes entre pantallas.
- Los botones equivalentes de distintas pantallas deben tener el mismo tamaño.
- Los selectores deben respetar la altura de los botones vecinos.
- No duplicar un control con dos mecanismos visuales equivalentes. Si hay botones de incremento/decremento, ocultar la flecha nativa del desplegable cuando no sea necesaria.
- Los porcentajes que describen una cartera deben quedar dentro del selector del activo al que pertenecen, con el color de ese activo.

## 5. Paleta y significado

| Elemento | Color |
|---|---|
| SPY | `#A100FF` |
| QQQ | `#FF50A0` |
| Berkshire Hathaway (BRK) | `#E6E6DC` |
| Óptimo | `#BE82FF` |
| Cartera | `#FFFFFF` |
| Variación positiva | `#45C17A` |
| Variación negativa | `#E7838D` |

Los colores tienen significado estable. No reasignarlos por conveniencia estética dentro de otra pantalla. Los botones, selectores, barras de carga, series y leyendas de un mismo activo deben utilizar el mismo color.

## 6. Grillas, contenedores y desbordamiento

- Todo hijo de flex o grid que pueda reducirse debe declarar `min-width:0` y, cuando corresponda, `min-height:0`.
- Los contenedores de gráficos deben tener límites explícitos de ancho y alto; evitar `height:100%` cuando el padre no tiene altura definida.
- Las etiquetas largas deben envolver o truncarse de forma controlada. Nunca pueden empujar un gráfico fuera del panel.
- Las leyendas externas deben reservar espacio dentro del contenedor. Si no hay espacio, pasar a leyenda interna o lista lateral compacta.
- Los gráficos deben usar `responsive:true`, márgenes moderados y dominios que dejen sitio real para los ejes.
- No usar `overflow:visible` para ocultar un problema de tamaño: ajustar primero el contenido y el contenedor.
- Los paneles principales no deben generar scroll vertical a 1280 × 680 px. El scroll solo se admite en tablas o listados que no puedan condensarse sin perder información y debe ser explícito.
- Verificar cada cambio tanto en 1280 × 680 como en 1920 × 1080; también probar etiquetas largas y el máximo número de series.

## 7. Gráficos y datos

- Precio, retorno, riesgo y eficiencia deben distinguirse por ejes y unidades explícitas.
- Si se habilita un eje secundario, debe estar apagado por defecto y mostrar una sola métrica seleccionable cuando corresponda.
- Preferir siete divisiones legibles por eje cuando la escala lo permita; no fijar límites que oculten datos.
- Los porcentajes y diferenciales se muestran sin decimales salvo que la precisión sea necesaria para interpretar el dato.
- No mostrar etiquetas flotantes que repitan el último dato si ese valor puede integrarse en el nombre de leyenda.
- Las líneas de referencia deben tener significado explícito, color semántico y comportamiento de activación claro.
- Las tablas deben mantener anchos consistentes para columnas que representan métricas comparables.

## 8. Lenguaje y formatos

La interfaz se presenta en español. Evitar etiquetas en inglés si existe un equivalente claro. Fechas: `dd/mm/aaaa`. Números: `1,234.56`. No agregar decimales a porcentajes, ejes o diferenciales si no aportan precisión útil. No usar «pp» como unidad de diferencia.

Los títulos deben describir el contenido, no el mecanismo interno. Los nombres largos de fuentes pueden abreviarse en pantalla sin perder el vínculo a la fuente oficial.

## 9. Fuente de verdad y validación

- `actualizar.py` es la fuente de verdad del sitio.
- `docs/index.html` es un artefacto generado. **Nunca editarlo manualmente**; regenerarlo con el proceso de publicación.
- Cada cambio debe incluir una prueba de regresión del componente afectado y una validación visual en los dos tamaños de referencia.
- No ejecutar despliegues paralelos de la misma versión. Esperar la finalización de la acción vigente antes de iniciar otra publicación.
- No cerrar una tarea por el mero hecho de que el archivo haya cambiado: confirmar pruebas, generación del HTML, despliegue y lectura de la pantalla publicada.

## 10. Lista de control por pantalla

Antes de dar por terminada una pantalla, verificar:

1. Tipografía homologada con Cartera.
2. Separaciones generales de 12 px y excepciones internas justificadas.
3. Botones de 30 px y selectores alineados.
4. Colores de activos coherentes entre selector, barra, serie y leyenda.
5. Ningún texto cortado ni gráfico desplazado.
6. Ejes legibles, unidades correctas y redondeo consistente.
7. Sin scroll vertical accidental a 1280 × 680 px.
8. Estado inicial, hover, selección y activación/desactivación probados.
9. Pruebas automatizadas relevantes aprobadas.
10. HTML generado y despliegue verificados.
