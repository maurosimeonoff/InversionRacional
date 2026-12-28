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
- [ ] **Publicar la primera captura integral con el parser corregido.** El PR #137 quedó integrado y el marcador excepcional del PR #138 disparó el refresco #204 desde main (28/12, aún en ejecución al actualizar este registro). El payload previamente publicado sigue fechado 22/12: SPY/QQQ y valuación/capitalización BRK al 21/12; precios diarios Yahoo Finance con último cierre 21/12; efectivo BRK al 30/09. **Verificar en #204** QQQ (105 filas, fecha All Holdings coincidente, identificadores y pesos 1:1, sin reescalar ni admitir negativos de acciones), SPY, RSP, BRK/CNBC, Yahoo Finance, tasas y Ganancias. Solo aceptar fechas efectivas que devuelva cada fuente y retirar este ítem tras validar payload y URL de Pages.

### 2. RSP en Comparativa
- [ ] **Validar RSP en el primer paquete productivo aceptado:** comprobar PX.a.RSP, historial real, metadatos y arrays v, c, d y cg alineados desde la primera rueda disponible. El selector y ETFS_EXTRA ya están implementados; no repetir ese desarrollo.

### 3. Modularización
- [ ] **Iniciar solo después de validar la captura productiva:** registrar línea base funcional/AST sobre main y extraer una utilidad pura por tarea, siguiendo docs/ARQUITECTURA_MODULARIZACION.md, con imports explícitos y pruebas.

### 4. Ganancias: proyección de la tasa a 3 meses
- [ ] **Graficar la proyección de la Letra del Tesoro de EE. UU. a 3 meses (DTB3) a 12 meses.** Verificado en drawSPX(): al proyectar Brecha en modo Ganancia futura, el cálculo ya mantiene constante el último rendimiento DTB3 válido (antigüedad máxima: 5 días) durante los 12 meses; esa hipótesis aparece en el hover de Brecha. Falta mostrar también la propia tasa proyectada desde el último dato real hasta el horizonte, como línea punteada, conservando el color de la serie histórica y sin alterar el cálculo de Brecha. No implementar en esta corrección de QQQ.


### 5. Antigüedad visible de fuentes
- [ ] **Extender el indicador dinámico de días transcurridos a BRK y Yahoo Finance.** La ayuda ya muestra edad para SPY/QQQ; falta CNBC/valuación y capitalización de BRK y el último cierre diario ajustado de Yahoo Finance. Mostrar días calendario desde cada fecha efectiva; advertir después de 4 días en fuentes diarias y conservar un umbral de 120 días para el balance trimestral BRK.
