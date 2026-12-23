# Pendientes y estado de validación — 23/12/2026

Este archivo es el registro operativo vigente. La especificación detallada y los criterios de aceptación permanecen en `data/PLAN_IMPLEMENTACION_UI_2026-12-22.md`; la fuente de verdad de la aplicación es `actualizar.py`. Nunca editar manualmente `docs/index.html` ni payloads generados.

## Estado de CI y publicación

- [x] PR #122 integrado por squash en `23fbe9c`; reemplaza los diez deciles por cinco bloques descriptivos de VIX y corrige el eje logarítmico secundario del S&P 500. CI #2190 pasó unitarias, generación y smoke; capturas 1280 × 680 y 1920 × 1080 revisadas. CI principal #2192 y publicación del artefacto validado; Pages #2666 y #2667 finalizaron build y despliegue correctamente.
- [x] CI responsive de Volatilidad en 1280 × 680 y 1920 × 1080: PR #97, ejecución #2078; pruebas unitarias, generación, smoke y publicación Pages exitosos.
- [x] Revisión visual del diseño actualizado de Volatilidad en ambas resoluciones: tabla completa sin desbordamiento horizontal, panel sin scroll general y eje secundario con ticks discretos 250, 500, 1.000, 2.000, 4.000 y 7.000. CI #2190 y #2192 exitosos; Pages #2666/#2667 confirmaron la publicación del sitio y del artefacto validado.

- [x] PR #116 integrado por squash en `a9153d6`: permite exactamente una fila adicional de `USD Pending Dividends` (`USDPDV`, `Currency`) solo si el peso derivado y el oficial son inferiores a 0.005 puntos porcentuales y las 105 filas visibles concilian 1:1. CI #2173 pasó unitarias, generación y smoke de navegador. La excepción queda protegida por validaciones estrictas; no reescala posiciones ni sustituye fuentes.
- [ ] Ejecutar una actualización real cuando Invesco exponga una captura vigente y consistente; auditar el payload y Pages. La última fuente QQQ disponible durante la validación siguió sin conciliarse, por lo que se conserva la caché validada anterior.
- [x] PR #106 integrado en 6121280: conciliación de ticker/tipo con API oficial del mismo corte, sin reescalar Weight. CI #2130 exitoso. El control de la discrepancia 105/106 se desarrolla en PR #116; falta validar y ejecutar un ciclo real.

## 1. Bienvenida — audio del guiño

- [x] PR #91 integrado por squash en `213c044`; `publicar.yml #2044` pasó unitarias, generación, 16 pruebas smoke y publicación. Pages #2622 y #2623 finalizaron correctamente; commit de publicación `9781294`.
- [x] Selectores SPY/QQQ/BRK integrados por PR #92 (`8dde0f3`); PR CI #2048, publicación principal #2049 y Pages #2627 exitosos.
- [ ] Comprobar reproducción audible real sin clic previo en Chrome y otros navegadores objetivo. La prueba de navegador verifica la solicitud del sonido y su independencia de la animación, no que el navegador permita autoplay audible. Documentar el resultado por navegador; no simular éxito si se bloquea.

## 2. Cartera

- [x] Anillo inicial de Consolidado ampliado y centrado.
- [x] Transición automática desde Global a Sector después de la bienvenida; la selección manual debe seguir cancelándola.
- [x] Singular de Industria («1 empresa destacada»).
- [x] Retícula común de 12 px aplicada.
- [x] Reemplazada la vista Sector por barras **verticales**, ordenadas por peso, con porcentaje por categoría, línea de acumulado 0–100%, nombres GICS completos y detalle de aportes. Se incorporó prueba focalizada para orientación, etiquetas, valores acumulados y clics sobre la categoría. `publicar.yml #2043` pasó CI; Pages #2620 y #2621 finalizaron correctamente; commit de publicación `736f527`.
- [x] Homologar selectores SPY/QQQ/BRK: porcentaje integrado en cada ficha, color semántico, progreso del deslizador y presets. PR #92 integrado por squash en `8dde0f3`; #2048, #2049 y Pages #2627 exitosos. Smoke cubre 1280 × 680 y 1920 × 1080, suma 100% y desbordamiento. Pendiente revisión visual manual.
- [x] Revisión visual de Cartera/Sector tras PR #115: capturas 1280 × 680 y 1920 × 1080 revisadas. El treemap de empresas ocupa el área disponible, conserva contraste y etiquetas legibles; sin desbordamiento general.

## 3. Comparativa

- [x] Centrar y dimensionar el anillo de distribución Óptima; igualar anchos de Retorno, Riesgo y Eficiencia (PR #95).
- [x] Completar encabezado de RESULTADOS, rango temporal y duración de prueba fuera de muestra (PR #95).
- [x] Mostrar diferenciales enteros en los tooltips y retirar Brecha relativa (PR #95).
- [x] Agregar un selector opcional excluyente entre Eficiencia y Máxima caída en eje derecho, apagado por defecto y con métricas expansivas sin anticipación (PR #95).
- [x] Sustituir el desplegable de entrenamiento por valor visible y flechas arriba/abajo en pasos de 10 puntos, límites 0–90%; PR #99, ejecución #2079, CI y Pages exitosos.
- [x] Incorporar **RSP (Invesco S&P 500 Equal Weight ETF)** al combo de Comparativa como alternativa seleccionable. PR #124 integrado por squash en `b35d234`; CI #2203 pasó 259 pruebas unitarias, generación y 21 smoke de navegador. La interfaz está publicada; pendiente verificar la serie `PX.a.RSP` en un payload de actualización productiva.

## 4. Ganancias

- [x] Homologar tipografía con Cartera y ampliar el área útil del gráfico, con validación en 1280 × 680 y 1920 × 1080; PR #100, ejecución #2082, CI y Pages exitosos.
- [x] En Variación del precio de N semanas, mostrar el valor actual real y usarlo como referencia horizontal punteada con color según signo; PR #93, ejecución #2060, CI y Pages exitosos.
- [x] Retirar temporalmente el botón y panel del optimizador y las métricas auxiliares; conservar históricos, medianas y señales manuales (PR #96).
- [x] Homologar la cantidad de divisiones de los ejes de Ganancias sin igualar escalas de unidades distintas (PR #96).

## 5. Volatilidad

- [x] Serie única de VIX de Cboe; histórico completo y conciliación por fecha.
- [x] Muestra común VIX/S&P 500, denominadores y limitaciones documentados.
- [x] Umbral editable y estado «VIX actual»; condiciones Mayor/Menor.
- [x] Sustituir la clasificación por cinco bloques mutuamente excluyentes y exhaustivos: VIX ≤20, 20<VIX≤30, 30<VIX≤40, 40<VIX≤50 y VIX>50. Histórico total en fila separada; cada observación pertenece a un único bloque.
- [x] Mostrar casos, participación de cada bloque y porcentaje acumulado de muestra; agregar filas de estrés ≥20, ≥30, ≥40 y ≥50, calculadas desde los bloques sin doble conteo.
- [x] Mantener la condición dinámica «VIX actual» y las filas Mayor/Menor frente al umbral editable.
- [x] Incorporar horizontes de 1 día, 1 semana, 1 mes, 3 meses y 6 meses, conservando 1, 2, 3, 4, 5 y 10 años.
- [x] Agrupar los horizontes bajo «Diferencia frente a la media histórica»; cada celda compara el retorno medio del bloque con la media del mismo horizonte e informa los casos completos (n).
- [x] Representar en el gráfico cinco barras con etiquetas de bloques VIX (≤20, 20–30, 30–40, 40–50 y >50), en lugar de etiquetas ordinales.
- [x] Definir ticks discretos para el eje logarítmico secundario del S&P 500: 250, 500, 1.000, 2.000, 4.000 y 7.000.
- [x] Validar límites 20/30/40/50, exhaustividad, no solapamiento, acumulados, horizontes, denominadores y datos faltantes; CI #2190/#2192 exitosos, con capturas responsive 1280 × 680 / 1920 × 1080 revisadas. PR #122 integrado; Pages #2666/#2667 exitosos.

## 6. Privados

- [x] Auditar los 67 enlaces publicados contra el directorio oficial de Berkshire: la página contiene 70 nombres, 67 con hipervínculo y tres sin URL (Justin Brands, Scott Fetzer y Fruit of the Loom); la aplicación conserva exactamente los 67 enlaces existentes y omite los tres sin destino. 58 destinos abrieron directamente; los 9 restantes se contrastaron con la lista oficial de Berkshire o fuentes oficiales de las compañías. No se encontró un destino caído que justifique reemplazo.
- [x] La suite unitaria ya valida parseo de directorio, deduplicación, rechazo de páginas incompletas/genéricas, orden alfabético, URLs canónicas y migración HTTP → HTTPS sin depender de red externa. No se agregan 67 requests remotos al CI.

## 7. Resultados / Sankey

- [x] Corregir altura y encuadre del Sankey en 14 y 22 pulgadas; PR #94 y PR #115, CI #2156 y Pages #2660 exitosos. Capturas 1280 × 680 y 1920 × 1080 revisadas: etiquetas y nodos completos, sin recortes.
- [x] Evitar recorte de nodos y mostrar «Seguros corporativos y otros» completo, conservando el nombre original en datos y tooltips; validado por PR #94 y CI #2062.
- [x] Contraste y estética oscura del Sankey revisados visualmente en 1280 × 680 y 1920 × 1080 (PR #115, CI #2156, Pages #2660).

## Auditoría de fuentes y BRK — 22/12/2026

- [x] Payload de producción conservado: SPY holdings al 21/12 y NAV/AUM/precio verificados al 22/12; QQQ con tabla visible al 22/12 pero no publicada por divergencia 105/106 con API; BRK combina 13F y balance al 30/09, Japón al 22/12 y capitalización al 21/12. #178 y #179 fallaron de forma segura: no publicaron datos parciales.
- [x] Balance oficial de Berkshire (10-Q al 30/09/2026) conciliado: Insurance and Other US$36.034B + T-Bills de corto plazo US$336.735B + caja de Rail US$4.666B = bruto US$377.435B. Las compras de T-Bills pendientes (US$20.489B) se descuentan del neto; Privados usa US$352.280B (Insurance and Other + T-Bills − compras pendientes, excluyendo Rail). La nota del 10-Q identifica US$7.1B de T-Bills de vencimiento original de hasta tres meses incluidos dentro de equivalentes de efectivo; no se suman otra vez a la partida separada de inversiones en T-Bills.
- [x] Capitalización de BRK conciliada al cierre del 21/12/2026: CNBC US$1,228,341,022,730 frente a acciones Clase A+B × cierres por US$1,228,341,009,020.52. Acciones del 10-Q al 28/10/2026: 480,476 Clase A y 1,403,805,594 Clase B.
- [x] PR #116 integrado para conciliar la fila extra de dividendos pendientes solo cuando cumple la regla exacta y todas las posiciones visibles coinciden. La CI del PR pasó, pero esto no implica una actualización productiva.
- [ ] QQQ continúa sin actualizarse en producción: la fuente de la consulta automática seguía atrasada y el payload conservó la última captura validada. Reintentar cuando haya un corte completo, vigente y conciliable; auditar payload/Pages sin publicar datos viejos.

## Regla de cierre

Un punto solo pasa a terminado cuando el código fuente, la ayuda, la documentación y las pruebas aplicables están alineados; el commit está en `main`; CI y Pages finalizan correctamente; y el resultado publicado fue comprobado. Las restricciones de autoplay, fuentes oficiales o datos incompletos deben quedar explícitas, nunca simuladas.


## Validación consolidada — 23/12/2026

PR #92, #93, #94, #95, #96, #97, #99, #100, #106 y #115 integrados en main. PR #115 se integró por squash en 061da5d; CI #2156 pasó unitarias, generación y 20 pruebas de navegador. Pages #2660 finalizó correctamente.
- PR #101 se cerró sin integrar; la evidencia visual se retomó y completó en PR #115. Ocho capturas PNG de Cartera/Sector, Ganancias, Sankey y Volatilidad en 1280 × 680 y 1920 × 1080 fueron revisadas. Solo queda el eje logarítmico derecho de Volatilidad.
- Siguen pendientes: actualización productiva de QQQ solo con captura oficial conciliada y verificación de `PX.a.RSP` en el payload; comprobación real de autoplay audible sin gesto previo (sujeta a la política del navegador). Los bloques de VIX y su eje quedaron implementados en PR #122.


## Verificación acumulada de cambios

- PR #106: QQQ, conciliación estricta de metadatos de All Holdings con API del mismo corte; integrado por squash en `6121280`; CI #2130 y push/Pages #2131 exitosos. Pendiente comprobar un ciclo real cuando Invesco vuelva a exponer la tabla oficial completa y fechada.
- PR #104 y #107: ramas cerradas por obsoletas; sus cambios portados en PR #115, ya integrado. CI #2156 y Pages #2660 exitosos; capturas revisadas.
- PR #101: evidencia visual responsive; cerrado sin integrar, reemplazado por #103.
- PR #98: Comparativa: control de entrenamiento; cerrado sin integrar, reemplazado por #99.
- PR #100: Ganancias, tipografía y ancho; integrado; CI #2082 y Pages exitosos.
- PR #99: Comparativa, flechas de entrenamiento; integrado; CI #2079 y Pages exitosos.
- PR #97: Volatilidad, validación geométrica; integrado; CI #2078 y Pages exitosos.
- PR #96: Ganancias, suspensión del optimizador; integrado; CI #2067 y Pages exitosos.
- PR #95: Comparativa, eje derecho opcional y resultados; integrado; CI #2071 y Pages exitosos.
- PR #94: Sankey, encuadre y etiquetas; integrado; CI #2062 y Pages exitosos.
- PR #93: Ganancias, referencia actual de variación semanal; integrado; CI #2060 y Pages exitosos.
- PR #92: Cartera, selectores SPY/QQQ/BRK; integrado; CI #2049 y Pages exitosos.


## Auditoría de Actions — 23/12/2026

- [x] `actualizar.yml` #175 (run `51221652542`): causa raíz identificada en el log completo. La captura oficial de QQQ obtuvo 105 filas y 100.0100% al 21/12, pero `proc_qqq` no reconoció el esquema/metadatos y clasificó el 100.01% como desconocido; el mismo error se repitió en ambos intentos. PR #106 corrigió la conciliación estricta de metadatos del mismo corte y quedó integrado en `6121280`, CI #2130 exitoso. No se reintentó la actualización productiva ni se publicaron datos nuevos.
- [ ] El payload publicado no acredita una actualización al 23/12. SPY: NAV/AUM/precio al 22/12, pero holdings oficiales fechados 21/12. QQQ: última tabla completa oficial observada 21/12, 105 filas y suma visible 100.01%; no hay nuevo corte al 23/12. BRK: 13F y balance al 30/09, Japón al 22/12 y capitalización al 21/12. Mantener explícitas las fechas por fuente, sin trasladar la fecha de una serie a otra.
- [x] PR #109, arquitectura modular de `actualizar.py`, integrado por squash en `ab271b0`; diseño aprobado y migración real aún pendiente de etapas posteriores a estabilizar los PR que modifican `actualizar.py`.
- [x] PR #106 integrado por squash en `6121280`; CI #2130 pasó unitarias, generación y smoke de navegador. La prueba valida conciliación 1:1 de metadatos QQQ del mismo corte, sin reescalar pesos ni relajar controles.
- [x] PR #104, #107, #110, #111, #112, #113 y #114 cerrados como ramas obsoletas; sus cambios se portaron sobre `main` actualizado en PR #115, evitando sobrescribir la corrección QQQ integrada.
- [x] PR #105 cerrado sin integrar: auditoría del run #175 consolidada en este archivo.
- [x] PR #115: reemplazó PRs anteriores de Cartera/Sankey/Comparativa, resolvió treemap con resize reactivo y centrado Óptimo. Integrado por squash en 061da5d; CI #2156 y Pages #2660 exitosos.


## Trabajo en curso — 23/12/2026 (continuación)

- PR #116 integrado por squash en `a9153d6`; CI #2173 exitoso. Falta una actualización productiva con fuente fresca y conciliación real de QQQ; no se publicó la caché antigua como si fuese reciente.
- PR #122 integrado por squash en `23fbe9c`; issue #120 cerrado automáticamente. El commit `e50bc519` corrigió el desbordamiento de 42 px de la tabla en 1280 × 680 mediante un `colgroup` de 16 columnas; CI #2190 pasó unitarias, generación y smoke responsive en ambas resoluciones, y Pages #2666 finalizó correctamente.
- Issue #108: Etapa 1 integrada. Nueva línea base AST sobre `54c9a99` (13.250 líneas, 259 símbolos de nivel superior, 41 imports, 239 bindings globales, 612 dependencias estáticas, 147 ámbitos, cuatro accesos residuales a `globals()`, cero imports comodín y cero definiciones duplicadas). CI #2199 pasó 259 pruebas unitarias, generación y 21 pruebas smoke de navegador; Pages #2669 publicó el HTML regenerado en `298800d5`. La línea base funcional completa aún requiere una actualización productiva real. Primera extracción candidata: `fmt_mil_millones`, sin dependencias detectadas. PR #124 (RSP) y PR #128 (conciliación QQQ) ya están integrados. Antes de iniciar extracción: completar una actualización productiva validada, comprobar `PX.a.RSP`, registrar línea base funcional/AST sobre el SHA resultante y evitar ramas concurrentes que modifiquen `actualizar.py`.
- [x] PR #123 integrado por squash en `54c9a99`; homologa `.section-head` en Cartera, Comparativa, Privados, Resultados, Ganancias y Volatilidad. «Resultados» queda como título y «Berkshire Hathaway» como subtítulo. CI #2199 pasó 259 pruebas unitarias, generación y 21 pruebas smoke de navegador; Pages #2669 completó build/deploy sobre el commit `298800d5`, cuyo `docs/index.html` contiene el encabezado validado. Se revisaron 12 capturas (seis pantallas × 1280 × 680 y 1920 × 1080). Issue #118 cerrado.
- PR #115 publicado en Pages #2660 a partir de 061da5d. No editar manualmente los artefactos generados.


## Avance operativo — 23/12/2026, actualización posterior a PR #128

- [x] PR #128 integrado por squash en `ae60739`. Resuelve normalización de nombres y clases de Alphabet, clasificación explícita de efectivo/colateral/contra-futuros y propagación de vencimientos; conserva conciliación 1:1, pesos visibles y rechazo de tipos incompatibles.
- [x] CI #51443330535: inventario AST, 261 pruebas unitarias, generación del sitio y smoke de navegador exitosos. La suite completa de navegador quedó omitida; no se registra como ejecutada.
- [ ] Actualización productiva posterior a PR #128: ejecutar el workflow de actualización con fuentes oficiales vigentes, verificar conciliación QQQ de 105 filas y pesos 100,0000%, auditar `PX.a.RSP` y las fechas efectivas de SPY/QQQ/BRK; confirmar publicación Pages. No considerar resuelto por la mera integración del código.
- [ ] Con el payload productivo validado, registrar línea base funcional y AST sobre el `main` resultante; recién entonces iniciar la extracción modular de `fmt_mil_millones` y eliminar el acoplamiento residual a `globals()`/Colab conforme a `docs/ARQUITECTURA_MODULARIZACION.md`.
