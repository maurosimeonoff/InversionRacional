# QQQ: conciliación de All Holdings y clasificación

## Fuente primaria y jerarquía de datos

La tabla visible «All QQQ holdings» de Invesco, luego de pulsar «See all holdings», determina la composición completa, sus porcentajes y su fecha efectiva. El bloque superior «Top 10 holdings» es un resumen y puede mostrar otro corte; esa diferencia no invalida ni sustituye la fecha de All Holdings. La fecha de All Holdings prevalece siempre. La API oficial de Invesco solo complementa metadatos ausentes cuando su fecha efectiva coincide exactamente con la fecha visible en esa tabla. Un CSV o una respuesta API de otra fecha no sustituye la tabla de holdings.

## Reconciliación de metadatos

La tabla visible puede omitir ticker y tipo en el DOM, aunque conserve el nombre de la empresa y el peso publicado. En ese caso, el proceso busca la misma empresa en la API oficial del mismo corte:

- Primero compara nombres normalizados; solo elimina sufijos societarios habituales cuando el nombre exacto no coincide.
- Exige una correspondencia única, sin reutilizar la misma fila de API.
- Excepción determinística para las dos clases de Alphabet: si la tabla visible muestra exactamente «Alphabet Inc Class A» o «Alphabet Inc Class C», se reconstruye el CUSIP oficial correspondiente (02079K305 o 02079K107) y su ticker (GOOGL o GOOG). Esa identidad se confirma con una única fila de la API del mismo corte: el ticker debe coincidir y, cuando la API informa CUSIP, también debe coincidir. Solo en ese caso se admite que el nombre descriptivo de la API no repita la clase; no se usa similitud aproximada ni se permite cruzar clases.
- Si ya hay ticker o tipo visible, lo valida; no lo sobrescribe ante una discrepancia.
- Rechaza categorías incompatibles, nombres ambiguos o faltantes. No infiere que una fila sea una acción por el solo hecho de tener un nombre o peso.
- Completa exclusivamente los identificadores que faltan y conserva el vector original de ponderaciones visible.

La unión requiere igual cantidad de filas en la tabla visible y en la API del mismo corte. Si una sola fila no puede conciliarse inequívocamente, se aborta la actualización y se conserva el último caché validado.

## Redondeo de ponderaciones

Los pesos mostrados por Invesco están redondeados individualmente. La suma visible puede diferir marginalmente del 100%; la tolerancia máxima admisible se calcula como la suma de media unidad de la última cifra mostrada en cada fila. Para 105 filas con dos decimales, la tolerancia es 0.5250 puntos porcentuales. El total observado de 100.0100% está dentro de ese margen.

No se divide cada peso por la suma para forzar 100%, no se cambia la ponderación individual y no se confunde una diferencia de redondeo de 0.01 puntos con una posición sin clasificar. El clasificador debe categorizar cada instrumento según sus metadatos oficiales; una fila ambigua sigue siendo un error bloqueante.

La reconstrucción del identificador no cambia el peso visible: cada clase mantiene su asignación individual hasta la consolidación económica posterior bajo «Alphabet».

## Evidencia y pruebas

- Las ejecuciones #175 y #176 obtuvieron All Holdings completo, 105 filas y fecha visible 21/12/2026, coincidente con la API oficial; la suma de pesos visibles fue 100.0100%.
- La suite cubre conciliación unívoca de nombre, completado de ticker/tipo, conservación exacta de pesos, clasificación posterior y rechazo de nombres ambiguos o categorías incompatibles.
- PR #106, ejecución CI #2125: pruebas unitarias, generación y smoke de navegador exitosos.

## Estado operativo

La verificación del 23/12 encontró que la página oficial de Invesco volvió a presentar «Unable to load data» y dejó vacío el campo de fecha de All Holdings. Por eso la corrección del parser queda preparada y validada, pero no corresponde afirmar que QQQ ya fue actualizado ni publicar una composición derivada solo de API/CSV sin una tabla oficial visible con fecha verificable.
