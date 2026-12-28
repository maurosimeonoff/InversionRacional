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

### 1. Actualización productiva de fuentes y conciliación QQQ
- [ ] **Desbloquear QQQ y publicar una captura integral oficial.** El payload vigente continúa en 22/12/2026 (SPY/QQQ al 21/12; RSP ausente). El run #202 (28/12) reprodujo el bloqueo: 105 filas al 25/12; CONTRA FUTURE NASDAQ 100 E-MINI MAR27NQH7 figura en la tabla oficial con −0,01%, mientras la fila visible carece de tipo/vencimiento estructurado. La página oficial confirma ese mismo corte y peso. El parser anterior exigía Synthetic Cash y vencimiento antes de conciliar la tabla con la API. **Corregir la conciliación por rol/peso y netear futuros con signo acumulado; Cash Collateral y Synthetic Cash deben sumarse a efectivo.** Mantener fecha común, control de 105 filas, negativos de acciones rechazados y cierre integral sin reescalar. Cash Collateral, Currency Collateral, Synthetic Cash y dividendos pendientes con peso distinto de cero se suman a Efectivo con su signo; los dividendos con peso cero o no informado quedan identificados aparte. La API directa debe completar identificadores; el endpoint CSV legado redirige fuera de holdings y no debe ser requisito.

### 2. RSP en Comparativa
- [ ] **Validar RSP en el primer paquete productivo aceptado:** comprobar PX.a.RSP, historial real, metadatos y arrays v, c, d y cg alineados desde la primera rueda disponible. El selector y ETFS_EXTRA ya están implementados; no repetir ese desarrollo.

### 3. Modularización
- [ ] **Iniciar solo después de validar la captura productiva:** registrar línea base funcional/AST sobre main y extraer una utilidad pura por tarea, siguiendo docs/ARQUITECTURA_MODULARIZACION.md, con imports explícitos y pruebas.

### 4. Ganancias: proyección de la tasa a 3 meses
- [ ] **Graficar la proyección de la Letra del Tesoro de EE. UU. a 3 meses (DTB3) a 12 meses.** Verificado en drawSPX(): al proyectar Brecha en modo Ganancia futura, el cálculo ya mantiene constante el último rendimiento DTB3 válido (antigüedad máxima: 5 días) durante los 12 meses; esa hipótesis aparece en el hover de Brecha. Falta mostrar también la propia tasa proyectada desde el último dato real hasta el horizonte, como línea punteada, conservando el color de la serie histórica y sin alterar el cálculo de Brecha. No implementar en esta corrección de QQQ.
