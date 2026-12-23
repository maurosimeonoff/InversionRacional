# Pendientes y estado de validación — 23/12/2026

Este archivo es el registro operativo vigente. La especificación detallada y los criterios de aceptación permanecen en `data/PLAN_IMPLEMENTACION_UI_2026-12-22.md`; la fuente de verdad de la aplicación es `actualizar.py`. Nunca editar manualmente `docs/index.html` ni payloads generados.

## Estado de CI y publicación

- [x] Corregido el gráfico de diferenciales VIX: diez valores y diez etiquetas `D1…D10`, con prueba de navegador que comprueba cantidad y etiquetas. `publicar.yml #2039` pasó pruebas unitarias, generación y navegador rápido; también finalizó correctamente el job «Publicar en GitHub Pages». Pages #2612 fue exitoso.
- [x] CI responsive de Volatilidad en 1280 × 680 y 1920 × 1080: PR #97, ejecución #2078; pruebas unitarias, generación, smoke y publicación Pages exitosos.
- [ ] Inspección visual humana de Volatilidad en ambas resoluciones; la prueba geométrica no reemplaza la revisión visual integral.

- [ ] QQQ: la última tabla oficial completa capturada en #175/#176 fue All Holdings al 21/12, con 105 filas y suma visible 100.0100%; la fecha coincidió con la API oficial. El total 100.01% está dentro de la tolerancia por redondeo de los pesos mostrados (0.5250 puntos), no es un exceso material ni debe reescalarse. El problema era de metadatos vacíos en el parser y clasificación, no de suma de pesos. PR #106 agrega conciliación estricta con la API del mismo corte; CI #2125 pasó. Al revisar nuevamente el 23/12, Invesco muestra «Unable to load data» y no expone fecha/tabla actual; la actualización de producción sigue bloqueada hasta que vuelva a publicar All Holdings completo y fechado. No sustituir por API/CSV de otra fecha ni proveedor secundario.
- [x] Corrección del parser QQQ preparada en PR #106: cuando la tabla visible omite ticker o tipo, se completan desde la API oficial únicamente si la fecha efectiva coincide, la empresa se concilia 1:1 sin ambigüedad y las categorías existentes son compatibles. Se conserva exactamente `Weight`; filas dudosas continúan rechazadas. Pruebas unitarias y de navegador, generación del sitio, ejecución #2125: exitosas. Pendiente integrar y comprobar un ciclo real cuando Invesco vuelva a exponer la tabla.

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
- [ ] Revisar visualmente Sector publicado en 1280 × 680 y 1920 × 1080, especialmente la altura reservada a etiquetas verticales completas. PR #103 incorpora capturas PNG y amplía el panel Sector; pendiente CI y revisión de las capturas.

## 3. Comparativa

- [x] Centrar y dimensionar el anillo de distribución Óptima; igualar anchos de Retorno, Riesgo y Eficiencia (PR #95).
- [x] Completar encabezado de RESULTADOS, rango temporal y duración de prueba fuera de muestra (PR #95).
- [x] Mostrar diferenciales enteros en los tooltips y retirar Brecha relativa (PR #95).
- [x] Agregar un selector opcional excluyente entre Eficiencia y Máxima caída en eje derecho, apagado por defecto y con métricas expansivas sin anticipación (PR #95).
- [x] Sustituir el desplegable de entrenamiento por valor visible y flechas arriba/abajo en pasos de 10 puntos, límites 0–90%; PR #99, ejecución #2079, CI y Pages exitosos.
- [ ] Incorporar **RSP (Invesco S&P 500 Equal Weight ETF)** al combo de Comparativa como alternativa seleccionable, junto con los ETF ya disponibles; validar datos, períodos comparables, métricas y pruebas de interfaz.

## 4. Ganancias

- [x] Homologar tipografía con Cartera y ampliar el área útil del gráfico, con validación en 1280 × 680 y 1920 × 1080; PR #100, ejecución #2082, CI y Pages exitosos.
- [x] En Variación del precio de N semanas, mostrar el valor actual real y usarlo como referencia horizontal punteada con color según signo; PR #93, ejecución #2060, CI y Pages exitosos.
- [x] Retirar temporalmente el botón y panel del optimizador y las métricas auxiliares; conservar históricos, medianas y señales manuales (PR #96).
- [x] Homologar la cantidad de divisiones de los ejes de Ganancias sin igualar escalas de unidades distintas (PR #96).

## 5. Volatilidad

- [x] Serie única de VIX de Cboe; histórico completo y conciliación por fecha.
- [x] Muestra común VIX/S&P 500, denominadores y limitaciones documentados.
- [x] Umbral editable y estado «VIX actual»; condiciones Mayor/Menor.
- [x] Tabla única con diez deciles, acumulados, histórico total, dos condiciones del umbral y seis horizontes (1, 2, 3, 4, 5 y 10 años).
- [x] El gráfico de diferenciales representa diez barras etiquetadas D1–D10 para el horizonte elegido; comprobado por CI #2039.
- [ ] Verificar legibilidad y ausencia de scroll general en 1280 × 680 y 1920 × 1080 tras la publicación.

## 6. Privados

- [x] Auditar los 67 enlaces publicados contra el directorio oficial de Berkshire: la página contiene 70 nombres, 67 con hipervínculo y tres sin URL (Justin Brands, Scott Fetzer y Fruit of the Loom); la aplicación conserva exactamente los 67 enlaces existentes y omite los tres sin destino. 58 destinos abrieron directamente; los 9 restantes se contrastaron con la lista oficial de Berkshire o fuentes oficiales de las compañías. No se encontró un destino caído que justifique reemplazo.
- [x] La suite unitaria ya valida parseo de directorio, deduplicación, rechazo de páginas incompletas/genéricas, orden alfabético, URLs canónicas y migración HTTP → HTTPS sin depender de red externa. No se agregan 67 requests remotos al CI.

## 7. Resultados / Sankey

- [x] Corregir altura y encuadre del Sankey en 14 y 22 pulgadas; PR #94, ejecución #2062, CI y Pages exitosos. La prueba valida geometría SVG, texto completo y ausencia de recorte en ambas resoluciones.
- [x] Evitar recorte de nodos y mostrar «Seguros corporativos y otros» completo, conservando el nombre original en datos y tooltips; validado por PR #94 y CI #2062.
- [x] Conservar contraste y estética oscura en el Sankey; cambio de presentación validado por PR #94 y publicación Pages #2062. Pendiente inspección visual de capturas.

## Auditoría de fuentes y BRK — 22/12/2026

- [x] Último payload capturado el 22/12/2026 a las 10:42 (Buenos Aires): SPY holdings y NAV guardados al 21/12; verificación oficial del 23/12 confirma NAV/AUM/precio al 22/12, pero Fund Top Holdings sigue fechado 21/12. QQQ mantiene como última tabla completa oficial observada el 21/12 (#175/#176), con pesos 100.01% y corte coincidente entre web y API; aún no hay nuevo corte visible. BRK combina 13F al 30/09 presentado el 16/11, Japón al 22/12, capitalización al 21/12 y balance oficial al 30/09.
- [x] Balance oficial de Berkshire (10-Q al 30/09/2026) conciliado: Insurance and Other US$36.034B + T-Bills de corto plazo US$336.735B + caja de Rail US$4.666B = bruto US$377.435B. Las compras de T-Bills pendientes (US$20.489B) se descuentan del neto; Privados usa US$352.280B (Insurance and Other + T-Bills − compras pendientes, excluyendo Rail). La nota del 10-Q identifica US$7.1B de T-Bills de vencimiento original de hasta tres meses incluidos dentro de equivalentes de efectivo; no se suman otra vez a la partida separada de inversiones en T-Bills.
- [x] Capitalización de BRK conciliada al cierre del 21/12/2026: CNBC US$1,228,341,022,730 frente a acciones Clase A+B × cierres por US$1,228,341,009,020.52. Acciones del 10-Q al 28/10/2026: 480,476 Clase A y 1,403,805,594 Clase B.
- [ ] QQQ sigue pendiente de actualización efectiva en producción. #175/#176 comprobaron tabla All Holdings al 21/12; hoy la página oficial vuelve a presentar «Unable to load data» y no muestra fecha ni tabla. El parser corregido quedó probado en PR #106, pero no hay datos nuevos verificables para publicar. Reintentar solo cuando Invesco vuelva a exponer una tabla íntegra y fechada; no aceptar API/CSV de otra fecha ni modificar el payload manualmente.

## Regla de cierre

Un punto solo pasa a terminado cuando el código fuente, la ayuda, la documentación y las pruebas aplicables están alineados; el commit está en `main`; CI y Pages finalizan correctamente; y el resultado publicado fue comprobado. Las restricciones de autoplay, fuentes oficiales o datos incompletos deben quedar explícitas, nunca simuladas.


## Validación consolidada — 22/12/2026

PR #92, #93, #94, #95, #96, #97, #99 y #100 integrados en `main`; PR #98 se cerró sin integrar al quedar reemplazado por #99. Para #93, #94, #95, #96, #97, #99 y #100 se verificaron CI y Pages exitosos en las ejecuciones #2060, #2062, #2071, #2067, #2078, #2079 y #2082, respectivamente.
- PR #101 se cerró sin integrar: el smoke falló por una aserción de ancho obsoleta y el cambio quedó divergente. PR #103 retoma las capturas de Sector, Sankey, Volatilidad y Ganancias en ambas resoluciones, corrige el ancho de Sector y agrega validación geométrica. No marcar inspección visual como terminada hasta revisar las ocho capturas.
- Siguen bloqueados por evidencia externa o verificación humana: nueva tabla oficial completa/fechada de QQQ cuando Invesco restaure All Holdings; reproducción audible automática real sin gesto previo (sujeta a la política del navegador); inspección visual de Sector, Volatilidad y Sankey.


## Verificación acumulada de cambios

- PR #106: QQQ, conciliación estricta de metadatos de All Holdings con API del mismo corte; integrado por squash en `6121280`; CI #2130 y push/Pages #2131 exitosos. Pendiente comprobar un ciclo real cuando Invesco vuelva a exponer la tabla oficial completa y fechada.
- PR #104 y #107: ramas cerradas por obsoletas tras portar sus cambios sobre `main` actualizado. PR #115 reúne los cambios en una rama nueva; CI pendiente de iniciar. No integrar hasta verificar pruebas de navegador y capturas.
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
- [ ] PR #114: CI pendiente. #2144 detectó que el helper de resize seguía dentro del bloque extraído por la prueba unitaria; se movió después de `reactOpt` y se agregó una aserción explícita para mantenerlo fuera del render Óptimo. Revalidar todo antes de integrar.

## 8. Normas generales de interfaz — encabezados (Issue #118)

- [ ] Homologar el encabezado superior izquierdo de Cartera, Comparativa y Ganancias: misma posición, tamaño, peso tipográfico y espaciado del título principal.
- [ ] Aplicar la misma jerarquía a Privados y Resultados de Berkshire Hathaway. El título debe ser «Resultados» y «Berkshire Hathaway» debe quedar como subtítulo secundario, más pequeño y gris.
- [ ] Convertirlo en una regla reutilizable para todas las pantallas nuevas, evitando estilos particulares por sección. En anchos reducidos, permitir que el subtítulo envuelva debajo sin desbordar ni quitar espacio útil.
- [ ] Validar navegación y geometría en 1280 × 680 y 1920 × 1080; pasar CI, generación, pruebas de navegador y publicación Pages antes de cerrar.
