# Pendientes activos — 28/12/2026

Backlog único de correcciones y desarrollos. No crear Issues para organizar trabajo. Mantener cada ítem accionable y breve; el protocolo permanente está protegido arriba. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INMUTABLE_INICIO -->
## Protocolo estándar e inmutable de ejecución automática

Este bloque contiene las instrucciones comunes de las cinco automatizaciones. Es **inmutable y propiedad del usuario**: ninguna automatización puede editar, resumir, mover, reemplazar ni borrar su título, contenido o marcadores. Solo el usuario puede modificarlo. AGENTS.md prevalece ante cualquier contradicción.

### Objetivo y fuente de verdad
- Mejorar Inversión Racional con cambios pequeños, verificables y reversibles. La única cola ejecutable es **Backlog activo**, debajo de este bloque.
- GitHub es la fuente de verdad. No usar el historial del chat para inferir estados ni decisiones vigentes.
- Las tareas automatizadas solo pueden crear, actualizar o retirar ítems específicos de corrección/desarrollo dentro de **Backlog activo**. Nunca deben borrar el protocolo ni convertir reglas permanentes en tareas descartables.

### Auditoría de cada ejecución
1. Leer completos AGENTS.md y PENDIENTES.md desde main y registrar el SHA de main.
2. Revisar ramas auto/* y PR abiertos: archivos, actividad, antigüedad, solapamientos y autoría. Comprobar si ya existe una línea de trabajo propia.
3. Revisar checks de Actions y el último despliegue de Pages. Si falla CI, inspeccionar logs del job/paso exacto. Consultar ejecuciones de las cinco automatizaciones cuando aporte información.
4. No repetir diagnósticos sin evidencia nueva; recuperar solo datos necesarios para decidir.

### Exclusividad, PR y validación
- Trabajar exclusivamente en ramas auto/*. No modificar main directamente, pisar cambios ajenos, duplicar ramas/PR ni trabajar en paralelo sobre los mismos archivos. Mantener una sola línea propia pendiente de integración.
- Si un PR propio tiene CI en curso, no iniciar otra tarea. Si falla, corregir en la misma rama, probar lo afectado y actualizar ese PR. No abrir otro.
- Con CI verde, revisar el diff completo, base, conflictos y cumplimiento de AGENTS.md. Integrar solo según las reglas del repositorio y cuando todas las validaciones requeridas estén verdes. Después verificar main, Actions y Pages.
- Sin PR propio pendiente, elegir **un solo ítem independiente** del backlog; crear rama auto/ desde main vigente, implementar, agregar pruebas focalizadas, actualizar el ítem, hacer commit y abrir un único PR de validación.

### Prioridad e implementación
- Priorizar: (1) estabilizar cambios existentes y actualizar.py; (2) actualización productiva y conciliación de fuentes oficiales; (3) validar RSP cuando el paquete productivo sea aceptado; (4) modularización conforme a docs/ARQUITECTURA_MODULARIZACION.md; (5) otros ítems vigentes.
- Respetar AGENTS.md. No relajar pruebas, inventar datos, sustituir fuentes oficiales por estimaciones, sumar dependencias innecesarias ni hacer refactorizaciones masivas. Evitar cambios concurrentes sobre actualizar.py.
- Nunca editar manualmente docs/index.html, docs/ultima_publicacion.json, archivos comprimidos ni otros artefactos generados. Modificar las fuentes y dejar que el proceso oficial genere los artefactos.
- Si hay bloqueo humano, credenciales inaccesibles o fuente caída, documentar evidencia y causa; pasar a otro ítem seguro. Si no hay tarea segura, auditar y cerrar sin fabricar cambios.

### Contexto, backlog y cierre
- Cada ejecución usa un chat nuevo. Reconstruir el estado desde GitHub, no desde conversaciones anteriores. No modificar las cinco automatizaciones ni su programación.
- **Protección del protocolo:** editar solo texto situado debajo de `## Backlog activo`. No tocar el título ni ningún carácter entre los marcadores INICIO/FIN. No eliminar tareas incompletas. Se permite retirar un ítem únicamente después de verificar que está en main, sus pruebas pasan, Pages publicó el artefacto y la URL refleja el cambio.
- Mantener el backlog corto y accionable: conservar estado actual, evidencia mínima, bloqueo y siguiente acción; no copiar logs ni historiales. Registrar solo resultados todavía vigentes.
- Al cerrar, dejar constancia breve de SHA de main, tarea/PR, cambios, pruebas, CI/Pages y próximo paso o bloqueo. No declarar terminado lo que no se verificó.

**Principio rector: una mejora real por ejecución, sin duplicaciones, burocracia ni riesgo innecesario para main.**
<!-- PROTOCOLO_AUTOMATICO_INMUTABLE_FIN -->

## Backlog activo

### 1. Fuentes: conciliación, identidad y publicación
- [ ] **1A. Eliminar los límites de antigüedad como criterio de rechazo.** Quitar topes por ruedas en SPY, QQQ, VIX, caché QQQ y validación final del paquete. Una fuente antigua pero estructuralmente válida debe poder publicarse con su fecha efectiva original. Mantener controles de fechas inválidas/futuras, integridad, posiciones faltantes, pesos, conciliación 1:1 y coincidencia de cortes donde corresponda. La antigüedad debe ser informativa, nunca una causa autónoma de rechazo.
- [ ] **1B. Consolidar todas las clases cotizadas de una misma empresa.**
  - Estado 28/12: implementación y pruebas en PR #144 (`auto/consolidar-clases-cusip-20261228`, SHA `7ce6846`). CI unitario + navegador smoke exitosos; suite completa omitida por no ser un cambio de layout. Pendiente integrar y verificar `main`, Pages y URL antes de retirar este ítem. Resolver Alphabet Clase A (GOOGL, CUSIP 02079K305) y Clase C (GOOG, CUSIP 02079K107) incluso cuando Invesco omita el ticker, utilizando identificadores y denominaciones oficiales verificables. Consolidar los pesos originales en una única especie económica de Alphabet. Estado 29/12: All QQQ Holdings se leyó al 28/12 con 105 filas y pesos por 100.03%; la API del mismo corte informó un nombre genérico para Alphabet A/C. La conciliación estructural se resuelve por CUSIP/ticker oficial con control 1:1 y sin cambiar el peso. Se incorpora como fuente primaria el endpoint DNG mensual oficial de Invesco (`shareclasses/QQQ`, `interval=monthly`), con seis decimales y fecha efectiva dinámica tomada de `effectiveDate`; la fecha no queda fijada a 28/12, avanza cuando Invesco publica el siguiente corte. Si el mensual no está disponible o no valida, se usa el DNG diario y luego el DNG por CUSIP. Se rechaza el Top 10 inicial y no se mezclan fechas ni pesos. Pendiente CI, integración, refresco excepcional y verificación del payload/Pages. Inventariar y verificar también otros emisores con varias clases; conservar las reglas existentes para FOX/FOXA, NWS/NWSA y BRK.A/BRK.B. Aplicar y probar en SPY, QQQ y BRK, sin asociaciones aproximadas, pérdidas ni doble conteo.
  - Estado 29/12: el refresco #52547887669 confirmó que el DNG CUSIP devolvió 106 posiciones, effectiveDate 28/12/26 y suma 100.000000%; el procesamiento falló porque issuerName Alphabet Inc genérico se rechazó pese a CUSIP/ticker oficiales coincidentes. La reparación en auto/qqq-alphabet-generic-issuer-20261229 acepta el emisor genérico solo cuando ambos identificadores confirman clase, rechaza contradicciones, prioriza también el DNG CUSIP completo si el diario falla y conserva el error del endpoint diario en meta. Se agregan pruebas de conciliación completa, fallback y prioridad sobre HTML redondeado. Pendiente CI, integración y segundo refresco.
- [ ] **1C. Desacoplar la actualización de precios de la composición.** Si falla la composición de un ETF, publicar los precios nuevos disponibles con la última composición completa y validada, conservando su fecha efectiva original y mostrando un aviso visible. No actualizar artificialmente la fecha de composición. Actualizar la ayuda y probar una falla simulada de QQQ.
  - Estado 29/12: implementación propuesta en esta rama; `construir()` usa `qqq_desde_cache()` cuando falla la captura actual y mantiene la fecha efectiva previa. Se agregan pruebas de selección de composición actual/respaldo y se actualizan ayuda y metodología. Pendiente CI, integración y verificación de Pages/URL.
- [ ] **1D. Publicar la primera captura integral aceptada.** Después de resolver 1A–1C, validar QQQ con el DNG mensual oficial como fuente primaria; si no está disponible o no valida, usar el DNG diario y después el DNG CUSIP completo. Usar siempre `effectiveDate` del endpoint elegido y preservar `percentageOfTotalNetAssets` de precisión completa; no usar el Top 10 ni mezclar fuentes/fechas. Contrastar fecha, recuento y suma contra «All QQQ holdings». Validar también SPY, RSP, BRK/CNBC, Yahoo Finance, tasas y Ganancias. No retirar hasta comprobar fechas efectivas, payload y URL de Pages.

### 2. RSP en Comparativa
- [ ] **Validar RSP en el primer paquete productivo aceptado:** comprobar PX.a.RSP, historial real, metadatos y arrays v, c, d y cg alineados desde la primera rueda disponible. El selector y ETFS_EXTRA ya están implementados; no repetir ese desarrollo.

### 3. Modularización
- [ ] **Iniciar solo después de validar la captura productiva:** registrar línea base funcional/AST sobre main y extraer una utilidad pura por tarea, siguiendo docs/ARQUITECTURA_MODULARIZACION.md, con imports explícitos y pruebas.

### 4. Ganancias: proyección DTB3
- [ ] **Confirmar la entrega de la proyección DTB3 en la URL pública.** La implementación está integrada y validada por CI/Pages. Si la URL no se puede abrir por DNS, comprobar el commit de main, el artefacto validado y el despliegue de Pages. Si todo coincide y solo falta el control visual, dejar como único estado: «Pendiente de control visual manual de la URL pública por el usuario». No repetir diagnósticos de DNS ni modificar código sin evidencia de un defecto.

### 5. Cartera: igualdad dimensional de paneles
- [ ] **Verificar que Consolidado y Ponderación conservan el mismo ancho en todos los niveles.** Medir ambos paneles en Global, Sector, Industria y Empresas, antes y después de cambiar la visualización, en 1280×680 y 1920×1080. Tolerancia máxima de 1 px entre paneles y sin variación de ancho al pasar del anillo a mapas de áreas. Si las pruebas actuales ya lo demuestran, cerrar sin modificar CSS.

### 6. Frescura, publicación parcial y ayuda de fuentes
- [ ] **Auditar y corregir la actualización de SPY, QQQ, BRK/CNBC y Yahoo Finance.** Forzar una actualización excepcional de todas las fuentes y verificar las fechas reales más recientes disponibles. SPY debe usar la fecha de composición de State Street; QQQ, la fecha visible de «All QQQ holdings» tras pulsar «See all holdings» (no la fecha del resumen Top 10), con metadatos complementarios solo del mismo corte; BRK, la fecha efectiva del dato oficial de CNBC; Yahoo Finance, la última rueda disponible. Verificar coincidencia exacta entre origen, metadatos del payload, Fuentes y Ayuda; calcular al abrir la ayuda los días calendario transcurridos desde cada fecha efectiva por separado (fecha actual de Buenos Aires menos fecha del dato), sin antigüedad congelada ni sustitución por fecha de precios, consulta o actualización general. No exigir que SPY y QQQ tengan la misma fecha.
- [ ] **Permitir publicación parcial por fuente.** Si una fuente falla, publicar las demás que estén actualizadas y estructuralmente validadas; conservar para la fuente fallida el último dato validado con su fecha real, sin inventar ni alterar fechas y sin bloquear el paquete completo por ese desfase. Documentar internamente la discrepancia y mantener los controles de integridad y conciliación.
- [ ] **Presentar el retraso sin exponer diagnósticos técnicos.** No publicar banderas ni motivos de falla. Mostrar únicamente, de forma sutil y en rojo, los días de demora dentro de Ayuda; mantener la verificación interna y el mecanismo de refresco. Nunca ocultar ni maquillar la fecha efectiva real.

### 8. Cartera: conciliación del efectivo y futuros
- [ ] **Verificar la clasificación consolidada de posiciones no accionarias en SPY y QQQ (y su efecto en BRK).** Compensar futuros y contrafuturos de una misma exposición mediante suma acumulativa con sus signos originales, de modo que posiciones opuestas se neteen y no generen exposición negativa artificial. Unificar en Efectivo las distintas representaciones de efectivo —incluidos efectivo sintético, colateral y demás equivalentes— sin duplicarlas. Los dividendos retenidos con peso no nulo deben integrar el efectivo retenido; mantener identificables por separado los dividendos pendientes cuando la fuente los informe como tales. Conservar pesos originales y conciliación por fila, rol y peso; validar también SPY. No reimplementar lo ya integrado: comprobarlo en la primera captura productiva aceptada y corregir solo diferencias demostradas.

### 7. Cartera: distribución por sectores, privados y efectivo
- [ ] **Reemplazar la clasificación «13 sectores · distribución de la cartera».** El desglose debe mostrar los 11 sectores GICS —o únicamente los que correspondan según las posiciones efectivas de la cartera— y, por separado, dos categorías que no son sectores: **Privados**, con las 67 compañías privadas de Berkshire Hathaway, y **Efectivo**, con el efectivo consolidado y sus equivalentes. No presentar Privados ni Efectivo como sectores ni forzar una clasificación de 13 sectores. Mantener las ponderaciones consolidadas sobre el total de la cartera.
