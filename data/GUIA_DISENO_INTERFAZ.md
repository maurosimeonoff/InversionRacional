# Guía permanente de diseño y presentación — Inversión racional

Esta guía define criterios obligatorios para cualquier pantalla nueva o modificación visual. Su objetivo es mantener una interfaz consistente, legible y estable sin que el usuario tenga que volver a especificar tamaños, márgenes, colores o reglas de composición.

## 1. Resolución de referencia y composición

- Diseñar primero para **1280 × 680 px**, referencia de una notebook de 14 pulgadas.
- La ayuda superpuesta de las pantallas de escritorio debe entrar sin scroll vertical en 1280 × 680, 1366 × 768 y 1920 × 1080 px. Para alturas de hasta 780 px, usar la composición compacta existente y mantener el cuerpo de texto en al menos 12 px; en escritorios altos puede ampliar el diálogo hasta 880 px para contener los cuatro bloques sin recortes.
- La aplicación debe aprovechar el alto disponible y evitar scroll general innecesario. El scroll interno solo se admite cuando el contenido no puede reducirse sin perder información.
- En pantallas mayores, ampliar el espacio útil de manera proporcional; no estirar gráficos, tarjetas ni tipografías hasta deformarlos.
- Usar siempre `box-sizing: border-box`, `min-width: 0` y límites de ancho en los elementos que participen de grillas o flexbox.
- Ningún gráfico, etiqueta, fondo, selector o tooltip puede sobresalir de su contenedor. Los gráficos deben quedar centrados y conservar su proporción.
- Las áreas de trazado deben aprovechar el espacio disponible, pero conservar margen suficiente para ejes, títulos y descripciones completas.

## 2. Retícula y espaciado

- La unidad transversal es **12 CSS px (aproximadamente 3 mm a escala 1x)**.
- Aplicar 12 px entre componentes independientes, paneles, gráficos, tablas, botones y controles.
- Aplicar 12 px de relleno interior en paneles, tarjetas y contenedores con fondo o borde.
- Mantener la misma separación en horizontal y vertical. No introducir márgenes o rellenos arbitrarios por pantalla.
- Los elementos de un mismo control compuesto pueden compartir un contenedor, pero sus subelementos deben mantener alineación y separación coherentes.
- No usar fondos grises o bordes de subcomponentes que excedan el ancho del control o queden pegados a componentes vecinos.
- El sistema se implementa mediante tokens CSS compartidos: `--ir-space: 12px` y `--ir-inset: 12px`. No duplicar valores aislados si existe un token aplicable.

## 3. Tipografía y jerarquía

- La pantalla **Cartera** es la referencia tipográfica de botones, cifras, etiquetas, ejes y subtítulos.
- No reducir tipografías de Ganancias, Comparativa, Volatilidad o Resultados por debajo de la referencia de Cartera sin una necesidad funcional demostrable.
- Mantener una jerarquía clara: título, subtítulo, etiqueta, valor y detalle.
- Evitar texto truncado cuando el espacio puede redistribuirse. Las descripciones largas deben disponer de una columna propia o envolverse en varias líneas.
- Los ejes, leyendas, controles y tooltips deben conservar tamaños homogéneos dentro de una misma pantalla.
- Escala transversal: cuerpo **12–13 px**, etiquetas y tablas **11 px**, texto compacto **10 px**. Los textos funcionales de controles, chips, rangos, metadatos y etiquetas compactas nunca bajan de **10 px**; solo los elementos exclusivamente icónicos pueden ser menores. Las excepciones de composición deben resolverse con espacio, envoltura o redistribución, no reduciendo el texto.
- No mostrar precisión visual que no aporte información: porcentajes de variación con un decimal como regla general; diferenciales patrimoniales y otros valores solicitados como enteros. Los cálculos internos conservan toda su precisión.

## 4. Identidad cromática

Usar la misma semántica de color en todos los componentes, gráficos, selectores y barras:

| Elemento | Color |
|---|---|
| SPY | `#A100FF` |
| QQQ | `#FF50A0` |
| BRK | `#E6E6DC` |
| Óptimo | `#BE82FF` |
| Cartera / serie principal | `#FFFFFF` |
| Variación positiva | `#45C17A` |
| Variación negativa | `#E7838D` |

- Un activo debe conservar el mismo color en su etiqueta, botón, porcentaje, barra de carga, gráfico y detalle.
- No asignar colores nuevos a una misma serie en pantallas diferentes.
- Mantener contraste suficiente sobre el fondo oscuro. No usar grises de bajo contraste para información necesaria.

## 5. Gráficos y tablas

- El tamaño del gráfico debe calcularse desde el contenedor real, no desde valores fijos que desborden en 14 o 22 pulgadas.
- En gráficos circulares, centrar el anillo y reservar espacio para etiquetas exteriores. Cuando haya pocas participaciones, aumentar el diámetro sin recortar los textos.
- En barras, ordenar por peso absoluto cuando el orden represente importancia; mostrar porcentajes y descripciones completas sin solapamiento.
- Evitar leyendas duplicadas, ejes redundantes y líneas de referencia que no representen el valor vigente.
- Los ejes de un mismo gráfico deben usar una cantidad de divisiones razonablemente homogénea. Las escalas pueden ser distintas si las unidades lo exigen.
- Las tablas deben priorizar la información decisiva, reducir el ancho de columnas auxiliares y resaltar el horizonte o columna que gobierna el gráfico.
- En 1280 × 680 px, resolver primero la composición compacta antes de habilitar scroll vertical.

## 6. Controles e interacción

- Los selectores equivalentes deben tener igual altura, tipografía, relleno y separación.
- Las flechas de incremento/decremento deben integrarse al control numérico; evitar flechas de desplegable redundantes.
- Un porcentaje derivado debe aparecer dentro del selector o bloque del activo al que pertenece, con su color semántico. El control debe dejar claro qué variable modifica el usuario y cuál es resultado calculado.
- Los estados activos deben ser persistentes mientras la condición que los define siga vigente; si deja de cumplirse, deben desactivarse de forma explícita.
- Una interacción manual debe cancelar transiciones automáticas que ya no correspondan.
- No simular activaciones de pantalla ni afirmar que se puede eludir una política del navegador. La reproducción automática de audio se valida en navegadores reales y se documenta según el resultado efectivo.

## 7. Lenguaje y formatos

- Usar castellano claro y consistente. Evitar anglicismos visibles cuando exista una alternativa natural.
- Fechas visibles: `dd/mm/aaaa`.
- Números: separador de miles con coma y decimal con punto (`1,234.56`).
- No redondear antes de calcular. El redondeo se aplica únicamente a la presentación.
- No usar «pp» para diferenciales porcentuales.
- No presentar como actuales datos que no hayan sido confirmados por su fuente.

## 8. Fuente de verdad, ayuda y documentación

- La aplicación se genera desde `actualizar.py`. Nunca editar manualmente `docs/index.html`, `docs/ultima_publicacion.json` ni otros artefactos generados.
- Antes de modificar una pantalla, actualizar su entrada correspondiente en `AYUDA_PANTALLAS` y la documentación metodológica de `data/`.
- La ayuda, la metodología, el código y las pruebas afectadas deben quedar consistentes en el mismo paquete de implementación.
- Las reglas de esta guía prevalecen sobre estilos locales antiguos. Si una pantalla necesita una excepción, documentar el motivo y limitarla al componente que la requiere.

## 9. Validación de calidad

- Probar los cambios visuales en **1280 × 680 px** y **1920 × 1080 px**.
- Comprobar que no haya desbordes horizontales, recortes, etiquetas ilegibles ni scroll general inesperado.
- Ejecutar pruebas unitarias afectadas y las pruebas rápidas de navegador de las pantallas modificadas.
- Reservar la suite completa de navegador para cambios importantes de layout, navegación o interacción.
- Validar GitHub Actions, el commit en `main` y la publicación de GitHub Pages antes de cerrar un paquete.
- Un workflow exitoso no reemplaza la comprobación visual de la experiencia publicada.
