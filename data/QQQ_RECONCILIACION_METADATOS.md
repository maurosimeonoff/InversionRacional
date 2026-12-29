# QQQ: conciliación de All Holdings y clasificación

## Fuente primaria y jerarquía de datos

La fuente primaria de composición QQQ es el endpoint DNG diario oficial de Invesco (`shareclasses/QQQ/holdings/fund?idType=ticker&interval=daily&productType=ETF`). Se usa el arreglo completo `holdings`, validando que `totalNumberOfHoldings` coincida con las filas, que todos los pesos sean válidos y que sumen 100% dentro del margen de redondeo de seis decimales. La fecha efectiva se toma siempre del campo `effectiveDate` devuelto por Invesco: cambia automáticamente cuando el emisor publica un nuevo corte; no se fija al día calendario ni se anticipa una fecha esperada. Los pesos originales se conservan con su precisión completa. La jerarquía de captura es: DNG diario como fuente primaria, DNG mensual como segundo intento si el diario no responde o no valida, y DNG por CUSIP como tercer respaldo. Los tres entregan la cartera completa; se usa la fecha `effectiveDate` y la precisión del endpoint elegido, sin reemplazar sus pesos por porcentajes HTML redondeados. La página «All QQQ holdings» y el CSV son contrastes/respaldo; el bloque «Top 10 holdings» y las respuestas con `loadType=initial` se excluyen porque no son la cartera completa.

## Reconciliación de metadatos

La tabla visible puede omitir ticker, CUSIP y tipo en el DOM, aunque conserve el nombre de la empresa y el peso publicado. En ese caso, el proceso busca la misma empresa en la API oficial del mismo corte. Para las denominaciones explícitas `Alphabet Inc Class A` y `Alphabet Inc Class C`, si la API devuelve el nombre genérico del emisor (Alphabet Inc), se acepta únicamente cuando ticker y CUSIP oficiales confirman la misma clase: Clase A → 02079K305 / GOOGL y Clase C → 02079K107 / GOOG. Debe coincidir exactamente uno de esos identificadores, no estar ya utilizado y conservar el peso de la fila visible dentro de la tolerancia existente; un CUSIP o ticker contradictorio sigue bloqueando la conciliación:

- Primero compara nombres normalizados; solo elimina sufijos societarios habituales cuando el nombre exacto no coincide.
- Exige una correspondencia única, sin reutilizar la misma fila de API.
- Si ya hay ticker o tipo visible, lo valida; no lo sobrescribe ante una discrepancia.
- Rechaza categorías incompatibles, nombres ambiguos o faltantes. No infiere que una fila sea una acción por el solo hecho de tener un nombre o peso.
- Completa exclusivamente los identificadores que faltan y conserva el vector original de ponderaciones visible.

Cuando cualquiera de los tres endpoints DNG entrega una tabla completa y consistente, no se sustituyen sus pesos de precisión completa por porcentajes HTML redondeados. Se validan ticker, CUSIP, nombre, tipo, peso, posiciones y suma total; una fila sin identidad suficiente o un total incompleto bloquea la publicación y conserva el último caché validado.

## Precisión de ponderaciones

Los tres endpoints DNG informan `percentageOfTotalNetAssets` con seis decimales. La tolerancia de suma se calcula como media unidad de la última cifra publicada por cada posición (para 106 filas, hasta 0.000053 puntos porcentuales). No se reescala ningún peso para forzar 100%: se preservan las ponderaciones originales y solo se admite el residuo compatible con el redondeo de seis decimales. Los porcentajes HTML se mantienen para contraste, no reemplazan la precisión del endpoint.

## Evidencia y pruebas

- Las ejecuciones #175 y #176 obtuvieron All Holdings completo, 105 filas y fecha visible 21/12/2026, coincidente con la API oficial; la suma de pesos visibles fue 100.0100%.
- La suite cubre los endpoints DNG diario, mensual y CUSIP completos, fallback de diario a mensual y luego a CUSIP, rechazo de `loadType=initial`, uso dinámico de `effectiveDate`, precisión de seis decimales, identificación CUSIP/ticker de Alphabet A/C, conservación de pesos y validación de posiciones.
- PR #106, ejecución CI #2125: pruebas unitarias, generación y smoke de navegador exitosos.

## Estado operativo

La verificación del 23/12 encontró que la página oficial de Invesco volvió a presentar «Unable to load data» y dejó vacío el campo de fecha de All Holdings. Por eso la corrección del parser queda preparada y validada, pero no corresponde afirmar que QQQ ya fue actualizado ni publicar una composición derivada solo de API/CSV sin una tabla oficial visible con fecha verificable.
