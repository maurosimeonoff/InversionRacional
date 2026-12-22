# Pendientes y estado de validación — 22/12/2026

Este archivo es el registro operativo vigente. La especificación detallada y los criterios de aceptación permanecen en `data/PLAN_IMPLEMENTACION_UI_2026-12-22.md`; la fuente de verdad de la aplicación es `actualizar.py`. Nunca editar manualmente `docs/index.html` ni payloads generados.

## Estado de CI y publicación

- [x] Corregido el gráfico de diferenciales VIX: diez valores y diez etiquetas `D1…D10`, con prueba de navegador que comprueba cantidad y etiquetas. `publicar.yml #2039` pasó pruebas unitarias, generación y navegador rápido; también finalizó correctamente el job «Publicar en GitHub Pages». Pages #2612 fue exitoso.
- [ ] Comprobar visualmente la pantalla Volatilidad en 1280 × 680 y 1920 × 1080; la prueba rápida no reemplaza la revisión visual integral.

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
- [ ] Revisar el nuevo gráfico sectorial publicado en 1280 × 680 y 1920 × 1080, especialmente la altura reservada a etiquetas verticales completas.

## 3. Comparativa

- [x] Centrar y dimensionar el anillo de distribución Óptima; igualar anchos de Retorno, Riesgo y Eficiencia (PR #95).
- [x] Completar encabezado de RESULTADOS, rango temporal y duración de prueba fuera de muestra (PR #95).
- [x] Mostrar diferenciales enteros en los tooltips y retirar Brecha relativa (PR #95).
- [x] Agregar un selector opcional excluyente entre Eficiencia y Máxima caída en eje derecho, apagado por defecto y con métricas expansivas sin anticipación (PR #95).
- [ ] Simplificar el control de entrenamiento a flechas arriba/abajo y homologar la botonera con Cartera.

## 4. Ganancias

- [ ] Homologar tamaños tipográficos con Cartera y aprovechar el ancho útil del gráfico.
- [ ] En Variación del precio de N semanas, mostrar el valor actual real en la etiqueta y usarlo como referencia horizontal punteada; color verde/rojo según signo. Retirar la referencia fija y el rótulo flotante del último dato.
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

- [ ] Corregir altura y encuadre para pantallas de 14 y 22 pulgadas. Rama `fix/sankey-encuadre-etiquetas-20261222`: altura máxima, márgenes y distribución ajustados; se agregó prueba de recorte SVG a 1280 × 680 y 1920 × 1080. Pendiente CI y publicación.
- [ ] Evitar recorte de nodos; mostrar completa la etiqueta «Seguros corporativos y otros» sin alterar el nombre original en datos ni tooltips.
- [ ] Conservar contraste y estética oscura.

## Auditoría de fuentes y BRK — 22/12/2026

- [x] Último payload capturado el 22/12/2026 a las 10:42 (Buenos Aires): SPY posiciones y NAV 21/12 con conciliación diaria/Top 10; QQQ conserva 21/12 como último corte guardado, pero #174 no lo revalidó en la web oficial y no debe tratarse como actualización confirmada del día; BRK combina 13F al 30/09 presentado el 16/11, Japón al 22/12, capitalización al 21/12 y balance oficial al 30/09.
- [x] Balance oficial de Berkshire (10-Q al 30/09/2026) conciliado: Insurance and Other US$36.034B + T-Bills de corto plazo US$336.735B + caja de Rail US$4.666B = bruto US$377.435B. Las compras de T-Bills pendientes (US$20.489B) se descuentan del neto; Privados usa US$352.280B (Insurance and Other + T-Bills − compras pendientes, excluyendo Rail). La nota del 10-Q identifica US$7.1B de T-Bills de vencimiento original de hasta tres meses incluidos dentro de equivalentes de efectivo; no se suman otra vez a la partida separada de inversiones en T-Bills.
- [x] Capitalización de BRK conciliada al cierre del 21/12/2026: CNBC US$1,228,341,022,730 frente a acciones Clase A+B × cierres por US$1,228,341,009,020.52. Acciones del 10-Q al 28/10/2026: 480,476 Clase A y 1,403,805,594 Clase B.
- [ ] QQQ sigue pendiente de actualización efectiva. La ejecución #174 no obtuvo fecha visible ni una tabla completa de All Holdings; el corte 20/12 que figura en un fixture de prueba no corresponde a la captura real de producción. La página oficial revisada el 22/12 presenta «Unable to load data» y fecha vacía. Reintentar solo cuando Invesco vuelva a exponer una tabla íntegra y fechada; no aceptar API/CSV de otra fecha ni modificar el payload manualmente.

## Regla de cierre

Un punto solo pasa a terminado cuando el código fuente, la ayuda, la documentación y las pruebas aplicables están alineados; el commit está en `main`; CI y Pages finalizan correctamente; y el resultado publicado fue comprobado. Las restricciones de autoplay, fuentes oficiales o datos incompletos deben quedar explícitas, nunca simuladas.


## Validación consolidada — 22/12/2026

- PR #92 (selectores SPY/QQQ/BRK), PR #93 (referencia actual de variación semanal), PR #94 (encuadre Sankey) y PR #96 (suspensión del optimizador de Ganancias y conservación de señales manuales) se integraron en main. Verificar su CI posterior y la publicación Pages correspondiente antes de cerrar cada paquete.

- PR integrados verificados en esta actualización: #95, #96.
- Siguen bloqueados por evidencia externa o verificación humana: la tabla oficial completa/fechada de QQQ cuando Invesco restaure All Holdings; reproducción audible automática real sin gesto previo (sujeta a la política del navegador); inspección visual manual de Sector, Volatilidad y Sankey en ambas resoluciones.


## Verificación acumulada de cambios

- PR #98: Comparativa: reemplazar desplegable de entrenamiento por flechas; abierto.
- PR #97: Volatilidad: validar encuadre en 14 y 22 pulgadas; abierto; commit 7efcdc70ba9d6e13ce9d9c0c0dc8338efc2de84f.
- PR #96: Ganancias: suspender interfaz del optimizador y conservar señales manuales; abierto; commit f0930fb664849c34a20a50f220ee494a428dc4a2.
- PR #95: Comparativa: eje derecho opcional y resultados completos; abierto; commit 6aeea096bbdf24e2a31f1a10178f998f7adef521.
- PR #94: Resultados: ajustar encuadre y etiquetas del Sankey; abierto; commit 5189fcec6d8d21e5b5bcd1627cc8e4bb71a9ab71.
- PR #93: Ganancias: referencia de variación semanal con el valor actual; abierto; commit 0410f0a292ddc11bf70d02bad8bf95d538771dd6.
- PR #92: Cartera: integrar porcentajes y colores en selectores SPY, QQQ y BRK; abierto; commit 8dde0f322bfababfbe8d5c4bea8905181f0fab21.
