# Pendientes y auditoría operativa — 22/12/2026

Este archivo registra únicamente trabajo no cerrado y evidencia comprobada. La fuente de verdad de la aplicación sigue siendo `actualizar.py`; nunca editar manualmente `docs/index.html`, `docs/ultima_publicacion.json` ni otros artefactos generados.

## Estado de actualización y publicación

### Datos

- **Última corrida programada de `actualizar.yml`: #165** — 22/12/2026, evento `schedule`, terminó en `failure`. Job `actualizar`, paso `Generar página`; falló en los dos intentos porque Invesco no entregó una tabla QQQ completa con fecha efectiva coincidente. No se validaron artefactos ni se publicó. Logs: [run #165](https://github.com/maurosimeonoff/InversionRacional/actions/runs/51032659751).
- **Corrida programada anterior: #164** — terminó en `success`; QQQ API y fecha visible coincidían al 20/12, mientras el CSV oficial no estuvo disponible. Logs: [run #164](https://github.com/maurosimeonoff/InversionRacional/actions/runs/50957844367).
- La última actualización de datos que sí publicó fue la **#168**, disparada por el mecanismo excepcional de push anterior a esta auditoría. Generó el snapshot a las **10:42:59 de Buenos Aires** del 22/12 y lo publicó en el commit [`1ef0800`](https://github.com/maurosimeonoff/InversionRacional/commit/1ef08004941b45e411de90d44c36082ff9bbae05). No fue una corrida programada.
- Intentos excepcionales posteriores: #171 falló por problemas de lectura/verificación de la tabla QQQ; #172 quedó cancelada. No se reintentó ni ejecutó ninguna actualización durante esta auditoría.
- **Conclusión:** el último snapshot publicado es el de las 10:42:59, no una captura confirmada posterior. La última corrida programada #165 no lo reemplazó.

### Publicación de interfaz

- `publicar.yml` **no tiene disparador `schedule`**. Sus disparadores son `push`, `pull_request` y `workflow_dispatch`; por lo tanto no existe una “última corrida programada” de ese workflow.
- La última ejecución previa completada de publicación con validación y publicación fue la **#2003**, exitosa en ambos jobs: [run #2003](https://github.com/maurosimeonoff/InversionRacional/actions/runs/51061868061).
- La ejecución **#2038** sobre `11d9ebe` terminó en `failure`: **246 pruebas unitarias pasaron**, la reconstrucción desde caché terminó bien, pero falló 1 de 16 smoke tests de navegador. Causa identificada: el gráfico de diferenciales VIX construía el eje X con 6 nombres de horizontes y el eje Y con 10 valores de deciles; Plotly mostraba 6 barras. Se corrigió en esta rama para usar D1–D10 y se añadió una aserción explícita sobre ambas longitudes. El arreglo todavía no está validado por Actions: [run #2038](https://github.com/maurosimeonoff/InversionRacional/actions/runs/51140920199).
- GitHub Pages **build/deployment #2611** terminó en `success` sobre el commit `11d9ebe`: [run #2611](https://github.com/maurosimeonoff/InversionRacional/actions/runs/51140918313). La respuesta efectiva servida por el dominio público no pudo verificarse independientemente; **contenido live: no verificado**.

## Snapshot financiero publicado — no confundir con una actualización actual

Payload versionado en `docs/ultima_publicacion.json`, captura `2026-12-22T10:42:59-03:00`. Los datos que siguen describen ese snapshot validado; no afirman que los proveedores sigan mostrando hoy las mismas fechas.

| Fuente / dato | Fecha del snapshot | Evidencia y límite |
|---|---:|---|
| SPY · posiciones State Street | 21/12/2026 | El run #168 registró Daily y Fund Top Holdings coincidentes; diferencia máxima Top 10 de 0.005 puntos porcentuales. Sin embargo, la comprobación externa posterior encontró una referencia oficial de State Street con fecha 18/12. La fecha efectiva actual de la página madre: **no verificado**. No asumir que 21/12 continúa publicado por State Street. |
| QQQ · posiciones Invesco | 21/12/2026 | El run #168 registró API y fecha visible coincidentes al 21/12; el CSV redirigía fuera del endpoint esperado. Intentos posteriores no pudieron reconstruir/validar una tabla completa y su fecha; el run #165 rechazó explícitamente una publicación con fechas mezcladas. Fecha y tabla efectivas actuales: **no verificado**. |
| BRK · 13F | período 30/09/2026; presentado 16/11/2026 | El filing SEC corresponde al trimestre terminado el 30/09/2026 y contiene 89 posiciones. El 13F no representa por sí solo toda la cartera pública global de Berkshire. |
| BRK · efectivo | balance 30/09/2026 | 10-Q: Insurance and Other US$36.034bn + Rail US$4.666bn + T-Bills US$336.735bn = bruto US$377.435bn; menos T-Bills pendientes US$20.489bn = neto US$352.280bn. El modelo usa US$352.280bn netos en el cálculo de Privados. |
| BRK · acciones clase A/B | cantidades al 28/10/2026 | El 10-Q informa 480,476 acciones A y 1,403,805,594 acciones B; coinciden con el payload. |
| BRK · capitalización | cierre 21/12/2026 | El control interno compara CNBC US$1,228,341,022,730 con A+B US$1,228,341,009,020.52; diferencia informada 0.0000011%, estado `conciliado`, tolerancia máxima 0.50%. La cotización externa vigente de CNBC al momento de esta auditoría: **no verificado**. |
| BRK · cartera pública y Japón | precios al 21/12; Japón valuado al 22/12 | El run #168 informó seis reemplazos oficiales de Japón y residual BRK de 43.07% antes/después de reemplazos. Las cantidades de cada empresa tienen fechas de divulgación diferentes; no equivalen necesariamente a cantidades actuales. `data/brk_japon.json` conserva `fecha_validacion=12/12/2026`, mientras el payload fecha la valuación de Japón al 22/12. La vigencia de las cantidades subyacentes: **no verificado**. |
| BRK · Privados | implícito en el snapshot | Es el residuo económico de capitalización menos cartera pública y efectivo neto, no una tasación individual de subsidiarias. El último log validado informa 43.07%; no debe tratarse como valor independiente observado. |

**Control adicional:** el payload contiene 535 registros de exposición; suma de aportes fuente en sus vectores: SPY 98.054748%, QQQ 99.997273% y cartera pública BRK 28.248218%. No interpretar estas tres sumas como porcentajes de una misma base ni reescalarlas; cada vector tiene su propia metodología y ajustes.

## Otros datos incorporados al snapshot

| Serie | Última observación del snapshot | Estado |
|---|---:|---|
| Precio diario S&P 500 | 21/12/2026 · 7,349.16 | Presente en el payload. |
| Ganancia futura / FactSet | informe y mercado 18/12/2026; último chequeo 22/12/2026 | El informe publicado no es del 22/12. |
| UST 1, 5 y 10 años / FRED | 18/12/2026 | Última fecha compartida del snapshot. |
| T-Bill 3 meses / FRED | 18/12/2026 | Última fecha del snapshot. |
| Curva forward del Tesoro de EE. UU. | 21/12/2026 | El run #168 registró 243 curvas. |
| VIX / Cboe | 21/12/2026 · 9,342 cierres desde 02/01/1990 | Histórico incorporado sin error informado. |
| Precios ajustados para Comparativa | 21/12/2026 | El vector PX del snapshot termina el 21/12; datos externos live no verificados. |
| Resultados de Berkshire | Q3 2026, corte 30/09/2026 | Incluidos desde el informe oficial trimestral. |
| Catálogo de ideas de Buffett | 134 entradas | Catálogo versionado; cantidad confirmada en el payload. |
| Auditoría de Ganancias | archivo CSV en `docs/` | Presente en el repositorio; no se verificó independientemente cada observación histórica durante esta auditoría. |

## Pendientes abiertos, ordenados por prioridad

### P0 — Desbloquear la captura oficial de QQQ sin degradar controles

**Estado: BLOQUEADO POR FUENTE/EXTRACCIÓN; no corregido.**

Evidencia:
- En #165, Invesco mostraba holdings al 20/12, pero API y CSV no entregaron una tabla completa con esa misma fecha; se rechazó mezclar fechas.
- En #171, la tabla visible no pudo reconstruirse/fecharse con certeza. El log también informa una suma de 100.0100% fuera de la tolerancia calculada por precisión de las celdas; CSV redirigido y Chrome sin fecha visible verificable.
- El código actual calcula tolerancia a partir de los decimales realmente expuestos por cada asignación y no reescala los pesos. No hay evidencia suficiente para afirmar que esa validación sea incorrecta.

**No hacer:** no aceptar una fecha tomada solo de API/CSV si no coincide con la fecha efectiva visible; no reusar un caché viejo como si fuera actual; no aplicar una tolerancia genérica ni relajar tests; no ejecutar `actualizar.yml` manualmente.

**Próximo paso:** obtener/inspeccionar una muestra completa y reproducible del HTML oficial de Invesco (incluidos encabezado de fecha, número de filas y precisión original de cada peso) y compararla con API/CSV. Corregir el selector/parser o sus fixtures únicamente si la evidencia demuestra un defecto. Hasta entonces, mantener el rechazo de publicación.

### P1 — Revalidar vigencia de fuentes públicas antes de la próxima publicación de datos

- El gráfico de Volatilidad estaba dibujando seis barras en vez de diez deciles aunque la tabla y la muestra contienen D1–D10. Corrección de etiquetas y prueba de regresión en esta rama; no integrar hasta que CI termine correctamente.
- Confirmar en State Street la fecha efectiva actual del archivo Daily y de Fund Top Holdings; resolver la diferencia entre el snapshot 21/12, los logs internos y la referencia externa que indica 18/12. **No verificado**.
- Confirmar en Invesco la fecha efectiva y la integridad de la tabla completa del QQQ. **No verificado**.
- Verificar si las seis cantidades de Japón siguen siendo las últimas divulgaciones pertinentes; distinguir claramente fecha de cantidad, fecha de presentación, fecha de split y fecha de valuación.
- Verificar la capitalización y cotizaciones A/B actuales de CNBC contra la fórmula de acciones A+B; el control guardado solo demuestra conciliación interna del snapshot del 21/12, no una cotización live.

### P2 — Cartera

- Implementar la vista Sector en **barras verticales**, con acumulado y descripciones completas, sin desbordes.
- Homologar los selectores SPY/QQQ/BRK: porcentaje integrado, colores de marca en etiquetas, controles y barras de carga; compactar los fondos para que no sobresalgan.
- Mantener el anillo Global inicial ampliado, la transición automática de 7 segundos y el singular de Industria ya implementados; volver a validarlos visualmente en 1280×680 y 1920×1080.

### P3 — Comparativa

- Corregir centrado y dimensión del gráfico de distribución Óptima y dar igual ancho a Retorno, Riesgo y Eficiencia máxima.
- Completar jerarquía de fechas y duración de prueba fuera de muestra; mostrar diferenciales de hover como enteros.
- Retirar Brecha relativa si no es inequívoca y evaluar índice patrimonial base 100 con un único indicador secundario seleccionable (Eficiencia o Máxima caída).
- Homologar botonera y flechas del control de entrenamiento sin desplegable redundante.

### P4 — Ganancias del S&P 500

- Homologar tipografía con Cartera y aprovechar el ancho útil del gráfico.
- En Variación del precio de N semanas, hacer que la referencia horizontal acompañe el último valor de la señal, con color positivo/negativo; eliminar el rótulo volador y la referencia fija anterior.
- Retirar temporalmente la interfaz del optimizador y sus paneles auxiliares conforme al plan más reciente, conservando los históricos y señales manuales no dependientes.
- Homologar divisiones de ejes sin alterar cálculos ni series.

### P5 — Privados y Resultados

- Revisar y probar enlaces oficiales del listado Privados.
- Ajustar el Sankey de Resultados para que no se recorte ni se estire verticalmente en 14 y 22 pulgadas, conservando etiquetas completas y estética oscura.

### P6 — Bienvenida: sonido real

- PR [#91](https://github.com/maurosimeonoff/InversionRacional/pull/91) sigue abierto. El código intenta solicitar el sonido aun con movimiento reducido o sin el SVG, pero su test de navegador simula `play()`; la reproducción audible automática real sin gesto previo permanece **no verificada**.
- No prometer un bypass de políticas de autoplay del navegador. Verificar el resultado real en navegadores compatibles y documentar el bloqueo cuando el navegador lo imponga.

## Tareas cerradas o superadas

- La tabla VIX histórica/deciles y umbral actual quedó unificada; horizontes 1, 2, 3, 4, 5 y 10 años están incorporados en el código.
- Las pruebas unitarias obsoletas de Consolidado y VIX se alinearon en el commit `11d9ebe`; allí pasaron las 246 pruebas unitarias. El smoke posterior detectó el desajuste real del eje X/Y del gráfico VIX, corregido en esta rama con prueba de regresión. Pendiente de CI.
- El anillo Global ampliado, la transición inicial de 7 segundos, el singular de Industria y la retícula común de 12 px están documentados e implementados en `actualizar.py`.
- La conciliación del balance y la capitalización A+B de Berkshire está incorporada como control automático; no volver a agregar como pendiente el control que ya existe.

## Mejoras detectadas en esta auditoría

1. `PENDIENTES.md` no existía en `main`; esta rama lo incorpora como registro único de bloqueos y próximos pasos.
2. `publicar.yml` no tiene ejecución programada. Se añadió `PENDIENTES.md` a los filtros de `push` y `pull_request` en esta rama, de modo que el propio registro active CI al abrir el PR. Esta modificación aún espera validación.
3. Diferenciar siempre fecha de publicación/validación de un archivo, fecha de tenencia, fecha de presentación y fecha de valuación. La fila de BRK Japón ya evidencia por qué no deben confundirse.
4. El estado “Pages deployment success” acredita el job de despliegue, pero no sustituye una comprobación independiente del contenido servido desde el dominio público.

## Reglas para cerrar cada punto

- Cambios en rama; nunca modificar archivos generados manualmente.
- No integrar a `main` sin pruebas y GitHub Actions exitosos.
- Ante datos no verificables, escribir **no verificado** y bloquear la publicación en lugar de sustituir fechas o reutilizar caché como dato actual.
- No lanzar actualizaciones de datos manuales ni reintentos sin pedido expreso.
