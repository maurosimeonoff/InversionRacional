# Pendientes y estado de validación — 22/12/2026

Este archivo es el registro operativo vigente. La especificación detallada y los criterios de aceptación permanecen en `data/PLAN_IMPLEMENTACION_UI_2026-12-22.md`; la fuente de verdad de la aplicación es `actualizar.py`. Nunca editar manualmente `docs/index.html` ni payloads generados.

## Estado de CI y publicación

- [x] Corregido el gráfico de diferenciales VIX: diez valores y diez etiquetas `D1…D10`, con prueba de navegador que comprueba cantidad y etiquetas. `publicar.yml #2039` pasó pruebas unitarias, generación y navegador rápido; también finalizó correctamente el job «Publicar en GitHub Pages». Pages #2612 fue exitoso.
- [x] CI responsive de Volatilidad en 1280 × 680 y 1920 × 1080: PR #97, ejecución #2078; pruebas unitarias, generación, smoke y publicación Pages exitosos.
- [ ] Inspección visual humana de Volatilidad en ambas resoluciones; la prueba geométrica no reemplaza la revisión visual integral.

- [ ] QQQ sigue bloqueado por Invesco. La ejecución #173 (#51146772787) no llegó a consultar la fuente por una referencia obsoleta de test, corregida en `6c967cc`. La #174 (#51147432734) no obtuvo de `All QQQ holdings` una fecha visible ni una tabla completa; API/CSV indicaban 21/12, pero no acreditaban una composición íntegra con ese mismo corte. El CSV redirigió a la página genérica de ETF y el respaldo Chrome agotó el tiempo. No se publicó el caché. La revisión directa del 22/12 en la página oficial sigue mostrando «Unable to load data» en Top 10 y All Holdings, con el campo de fecha vacío. No sustituir por API/CSV de otra fecha ni por proveedor secundario.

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

- [x] Último payload capturado el 22/12/2026 a las 10:42 (Buenos Aires): SPY posiciones y NAV 21/12 con conciliación diaria/Top 10; QQQ conserva 21/12 como último corte guardado, pero #174 no lo revalidó en la web oficial y no debe tratarse como actualización confirmada del día; BRK combina 13F al 30/09 presentado el 16/11, Japón al 22/12, capitalización al 21/12 y balance oficial al 30/09.
- [x] Balance oficial de Berkshire (10-Q al 30/09/2026) conciliado: Insurance and Other US$36.034B + T-Bills de corto plazo US$336.735B + caja de Rail US$4.666B = bruto US$377.435B. Las compras de T-Bills pendientes (US$20.489B) se descuentan del neto; Privados usa US$352.280B (Insurance and Other + T-Bills − compras pendientes, excluyendo Rail). La nota del 10-Q identifica US$7.1B de T-Bills de vencimiento original de hasta tres meses incluidos dentro de equivalentes de efectivo; no se suman otra vez a la partida separada de inversiones en T-Bills.
- [x] Capitalización de BRK conciliada al cierre del 21/12/2026: CNBC US$1,228,341,022,730 frente a acciones Clase A+B × cierres por US$1,228,341,009,020.52. Acciones del 10-Q al 28/10/2026: 480,476 Clase A y 1,403,805,594 Clase B.
- [ ] QQQ sigue pendiente de actualización efectiva. La ejecución #174 no obtuvo fecha visible ni una tabla completa de All Holdings; el corte 20/12 que figura en un fixture de prueba no corresponde a la captura real de producción. La página oficial revisada el 22/12 presenta «Unable to load data» y fecha vacía. Reintentar solo cuando Invesco vuelva a exponer una tabla íntegra y fechada; no aceptar API/CSV de otra fecha ni modificar el payload manualmente.

## Regla de cierre

Un punto solo pasa a terminado cuando el código fuente, la ayuda, la documentación y las pruebas aplicables están alineados; el commit está en `main`; CI y Pages finalizan correctamente; y el resultado publicado fue comprobado. Las restricciones de autoplay, fuentes oficiales o datos incompletos deben quedar explícitas, nunca simuladas.


## Validación consolidada — 22/12/2026

PR #92, #93, #94, #95, #96, #97, #99 y #100 integrados en `main`; PR #98 se cerró sin integrar al quedar reemplazado por #99. Para #93, #94, #95, #96, #97, #99 y #100 se verificaron CI y Pages exitosos en las ejecuciones #2060, #2062, #2071, #2067, #2078, #2079 y #2082, respectivamente.
- PR #101 se cerró sin integrar: el smoke falló por una aserción de ancho obsoleta y el cambio quedó divergente. PR #103 retoma las capturas de Sector, Sankey, Volatilidad y Ganancias en ambas resoluciones, corrige el ancho de Sector y agrega validación geométrica. No marcar inspección visual como terminada hasta revisar las ocho capturas.
- Siguen bloqueados por evidencia externa o verificación humana: tabla oficial completa/fechada de QQQ cuando Invesco restaure All Holdings; reproducción audible automática real sin gesto previo (sujeta a la política del navegador); inspección visual de Sector, Volatilidad y Sankey.


## Verificación acumulada de cambios

- PR #103: Cartera: ampliar Sector y conservar evidencia visual; abierto y pendiente de CI/revisión de capturas.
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


## Auditoría automatizada — 23/12/2026

- [ ] **Bloqueo prioritario:** última corrida programada de `actualizar.yml`, #175 (run `51221652542`, 23/12/2026 01:46 UTC), terminó en fallo. Checkout, Python, dependencias y gate finalizaron; falló «Generar página». Validación de artefactos y publicación quedaron omitidas. No se reintentó ni se ejecutó actualización manual, por restricción expresa. El detalle del log de consola no quedó accesible mediante la conexión GitHub en esta auditoría: causa raíz **no verificada**.
- [ ] Por lo anterior, vigencia y publicación de SPY, QQQ y BRK posteriores al payload ya existente **no verificadas**. No interpretar el último payload como actualización del 23/12 ni publicar caché obsoleto. Revisar primero el log completo de #175 y corregir la causa sin ejecutar el workflow de datos.
- [ ] `publicar.yml`: PR #104 tuvo CI exitoso en #51219836494 para SHA `9d9ae92516ebf389e7e37e55c81fecd44b687307`; no hubo publicación Pages por tratarse de PR. El SHA actual de la rama del PR avanzó después a `a257fff5fb2265b995c3a378e00ae214226377db`; validación de ese SHA **no verificada**. PR #103 permanece abierto; revisar si #104 lo reemplaza o se solapa antes de integrar.
- [ ] PR #104, ejecución #51218396777 (SHA anterior), falló en smoke de navegador; el intento posterior #51219836494 pasó. No cerrar el punto hasta validar el SHA actual y revisar evidencia visual.
- Mejora detectada: registrar en `PENDIENTES.md` por separado la última corrida programada, la última publicación válida y el SHA efectivamente validado; evitar que un éxito de PR se confunda con publicación de Pages.
- Próximo paso: obtener el log íntegro de «Generar página» de #175, diagnosticar sin reintentar la captura de datos y añadir una prueba focalizada de regresión. Después, verificar el SHA actual de PR #104 y la evidencia visual de #103/#104.
