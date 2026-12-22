# Pendientes y estado de validación — 22/12/2026

Este archivo es el registro operativo vigente. La especificación detallada y los criterios de aceptación permanecen en `data/PLAN_IMPLEMENTACION_UI_2026-12-22.md`; la fuente de verdad de la aplicación es `actualizar.py`. Nunca editar manualmente `docs/index.html` ni payloads generados.

## Estado de CI y publicación

- [x] Corregido el gráfico de diferenciales VIX: diez valores y diez etiquetas `D1…D10`, con prueba de navegador que comprueba cantidad y etiquetas. `publicar.yml #2039` pasó pruebas unitarias, generación y navegador rápido; también finalizó correctamente el job «Publicar en GitHub Pages». Pages #2612 fue exitoso.
- [ ] Comprobar visualmente la pantalla Volatilidad en 1280 × 680 y 1920 × 1080; la prueba rápida no reemplaza la revisión visual integral.

- [ ] QQQ sigue bloqueado por Invesco. La ejecución #173 (#51146772787) no llegó a consultar la fuente por una referencia obsoleta de test, corregida en `6c967cc`. La #174 (#51147432734) superó las pruebas focalizadas y consultó la web: landing al 21/12, `All QQQ holdings` sin fecha ni tabla visible (menos de 50 posiciones), CSV redirigido a la página genérica de ETFs y Chrome agotó el tiempo. Falló el segundo intento y no publicó el caché. El usuario reportó 20/12 en la página madre; no se debe reemplazar por API/CSV de otra fecha ni proveedor secundario.

## 1. Bienvenida — audio del guiño

- [ ] PR #91 (`Bienvenida: desacoplar sonido de la animación visual`) sigue abierto. Revisar su integración con el estado actual de `main`.
- [ ] Comprobar reproducción audible real sin clic previo en Chrome y otros navegadores objetivo. La prueba que simula `HTMLMediaElement.play()` no demuestra que el navegador permita autoplay audible; respetar la política del navegador y documentar cualquier bloqueo.

## 2. Cartera

- [x] Anillo inicial de Consolidado ampliado y centrado.
- [x] Transición automática desde Global a Sector después de la bienvenida; la selección manual debe seguir cancelándola.
- [x] Singular de Industria («1 empresa destacada»).
- [x] Retícula común de 12 px aplicada.
- [x] Reemplazada la vista Sector por barras **verticales**, ordenadas por peso, con porcentaje por categoría, línea de acumulado 0–100%, nombres GICS completos y detalle de aportes. Se incorporó prueba focalizada para orientación, etiquetas, valores acumulados y clics sobre la categoría.
- [ ] Homologar selectores SPY/QQQ/BRK: porcentajes dentro de cada control, jerarquía, color semántico y barras de carga. Verificar ambos tamaños de pantalla.
- [ ] Revisar el nuevo gráfico sectorial publicado en 1280 × 680 y 1920 × 1080, especialmente la altura reservada a etiquetas verticales completas.

## 3. Comparativa

- [ ] Centrar y dimensionar el anillo de distribución Óptima; igualar anchos de Retorno, Riesgo y Eficiencia.
- [ ] Completar encabezado de RESULTADOS, rango temporal y duración de prueba fuera de muestra.
- [ ] Mostrar diferenciales enteros en los tooltips; retirar Brecha relativa si no aporta lectura clara.
- [ ] Evaluar el índice patrimonial base 100 con un único selector opcional entre Eficiencia y Máxima caída; apagado por defecto.
- [ ] Simplificar el control de entrenamiento a flechas arriba/abajo y homologar la botonera con Cartera.

## 4. Ganancias

- [ ] Homologar tamaños tipográficos con Cartera y aprovechar el ancho útil del gráfico.
- [ ] En Variación del precio de N semanas, mostrar el valor actual real en la etiqueta y usarlo como referencia horizontal punteada; color verde/rojo según signo. Retirar la referencia fija y el rótulo flotante del último dato.
- [ ] Retirar temporalmente la interfaz del optimizador y sus métricas auxiliares, conservando históricos y señales manuales reutilizables.
- [ ] Normalizar cantidad y presentación de divisiones entre ejes del mismo gráfico, sin igualar escalas de unidades distintas.

## 5. Volatilidad

- [x] Serie única de VIX de Cboe; histórico completo y conciliación por fecha.
- [x] Muestra común VIX/S&P 500, denominadores y limitaciones documentados.
- [x] Umbral editable y estado «VIX actual»; condiciones Mayor/Menor.
- [x] Tabla única con diez deciles, acumulados, histórico total, dos condiciones del umbral y seis horizontes (1, 2, 3, 4, 5 y 10 años).
- [x] El gráfico de diferenciales representa diez barras etiquetadas D1–D10 para el horizonte elegido; comprobado por CI #2039.
- [ ] Verificar legibilidad y ausencia de scroll general en 1280 × 680 y 1920 × 1080 tras la publicación.

## 6. Privados

- [ ] Auditar todos los enlaces visibles, priorizando fuentes primarias oficiales.
- [ ] Corregir destinos caídos o genéricos y sumar una validación automatizada que no dependa de red inestable en la suite unitaria.

## 7. Resultados / Sankey

- [ ] Corregir altura y encuadre para pantallas de 14 y 22 pulgadas.
- [ ] Evitar recorte de nodos; en particular, mostrar completa la etiqueta «Seguros corporativos y otros».
- [ ] Conservar contraste y estética oscura.

## Auditoría de fuentes y BRK — 22/12/2026

- [x] Balance oficial de Berkshire (10-Q al 30/09/2026) conciliado: Insurance and Other US$36.034B + T-Bills de corto plazo US$336.735B + caja de Rail US$4.666B = bruto US$377.435B. Las compras de T-Bills pendientes (US$20.489B) se descuentan del neto; Privados usa US$352.280B (Insurance and Other + T-Bills − compras pendientes, excluyendo Rail). La nota del 10-Q identifica US$7.1B de T-Bills de vencimiento original de hasta tres meses incluidos dentro de equivalentes de efectivo; no se suman otra vez a la partida separada de inversiones en T-Bills.
- [x] Capitalización de BRK conciliada al cierre del 21/12/2026: CNBC US$1,228,341,022,730 frente a acciones Clase A+B × cierres por US$1,228,341,009,020.52. Acciones del 10-Q al 28/10/2026: 480,476 Clase A y 1,403,805,594 Clase B.
- [ ] QQQ sigue pendiente de actualización efectiva. El último payload conocido conserva qqq_efectiva=2026-12-21, mientras el proceso programado #170 registró que la página oficial mostraba All Holdings al 20/12/2026 y que API/CSV no entregaron una tabla completa con esa fecha. El intento anterior #171 también rechazó 100.01% antes de que se corrigiera la tolerancia de redondeo en el código. Se solicita una nueva captura íntegra con el parser corregido; no aceptar API/CSV de otra fecha ni modificar el payload manualmente.

## Regla de cierre

Un punto solo pasa a terminado cuando el código fuente, la ayuda, la documentación y las pruebas aplicables están alineados; el commit está en `main`; CI y Pages finalizan correctamente; y el resultado publicado fue comprobado. Las restricciones de autoplay, fuentes oficiales o datos incompletos deben quedar explícitas, nunca simuladas.
