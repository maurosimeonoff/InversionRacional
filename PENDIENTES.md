# Pendientes activos — 28/12/2026

Esta es la única cola de trabajo. No abrir Issues para tareas. Mantener los puntos breves y retirar lo terminado solo después de verificar `main`, CI y Pages. El detalle histórico queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INMUTABLE_INICIO -->
## Protocolo estándar e inmutable de ejecución automática

Este bloque es la instrucción operativa común de las cinco tareas programadas. Es la única fuente de instrucciones de ejecución. **Las automatizaciones no pueden modificarlo, resumirlo ni reemplazarlo. Solo el usuario puede cambiarlo.** Pueden actualizar exclusivamente el backlog y los registros situados debajo de este bloque. AGENTS.md prevalece si hubiera una contradicción.

### Objetivo y fuente de verdad
- Mejorar y estabilizar Inversión Racional progresivamente, con cambios pequeños, comprobables y reversibles.
- La única cola ejecutable es el apartado **Backlog activo** de este archivo. No crear Issues para organizar trabajo ni abrir PR redundantes.
- GitHub (main, código, AGENTS.md, este archivo, ramas, PR, checks y despliegues) es la fuente de verdad. Nunca inferir el estado vigente a partir del historial de chats.

### Auditoría obligatoria al comenzar cada ejecución
1. Leer completos AGENTS.md y PENDIENTES.md desde main; registrar el SHA vigente de main.
2. Revisar ramas auto/*, PR abiertos, archivos afectados, antigüedad y actividad. Comprobar si ya existe trabajo propio sobre el mismo objetivo.
3. Revisar checks de Actions y, ante fallos, los logs del job/paso exactos. Consultar el último despliegue de Pages y las últimas ejecuciones automatizadas cuando esa información esté disponible.
4. No repetir diagnósticos ya registrados si no hay evidencia nueva. Consultar solo lo necesario para decidir el siguiente paso.

### Exclusividad y ciclo de PR
- Trabajar en ramas auto/*; nunca pisar cambios ajenos ni abrir líneas de trabajo concurrentes sobre la misma funcionalidad o archivos.
- Mantener como máximo una línea propia pendiente de integración.
- Si hay un PR propio con CI en curso, no iniciar otra tarea: cerrar la ejecución actual.
- Si el CI falla, identificar la causa raíz con logs, corregir en la misma rama, correr pruebas focalizadas y actualizar ese PR; no abrir otro.
- Si el CI está verde, revisar el diff completo, su base respecto de main, conflictos y cumplimiento de AGENTS.md. Integrar por squash solo si todas las validaciones exigidas están verdes. Después verificar el commit en main, Actions y Pages. No declarar terminado un cambio solo porque el PR exista o hayan pasado pruebas parciales.
- Si no hay PR propio pendiente, elegir una sola tarea del backlog, crear una rama auto/ desde el main vigente, implementar y probar el cambio, actualizar el backlog en esa misma rama, hacer commit y abrir un único PR de validación. No modificar main directamente durante una implementación ordinaria.

### Selección y prioridad del trabajo
- Elegir **un solo punto independiente** por ejecución; no repetir trabajos ya implementados o cubiertos por otro cambio.
- Priorizar: (1) estabilizar cambios existentes y actualizar.py; (2) completar actualización productiva y conciliación de fuentes oficiales; (3) validar RSP en Comparativa cuando el paquete productivo sea aceptado; (4) modularizar según docs/ARQUITECTURA_MODULARIZACION.md; (5) restantes puntos vigentes.
- Si un punto requiere intervención humana, credenciales inaccesibles o una fuente externa caída, documentar el bloqueo concreto y pasar a otro punto seguro. Si no hay tarea segura, hacer una auditoría útil y terminar la ejecución sin fabricar cambios.

### Implementación y calidad
- Respetar AGENTS.md; limitar el diff al objetivo elegido y agregar pruebas focalizadas de comportamiento/regresión.
- No relajar pruebas, inventar datos, reemplazar fuentes oficiales por estimaciones ni introducir dependencias innecesarias.
- No hacer refactorizaciones masivas ni cambios concurrentes sobre actualizar.py.
- Nunca editar manualmente docs/index.html, docs/ultima_publicacion.json, archivos comprimidos ni otros artefactos generados. Modificar sus fuentes (actualizar.py y/o módulos fuente) y dejar que el proceso oficial los genere.
- No crear PR de documentación sin una mejora funcional o corrección concreta que lo justifique.

### Continuidad, contexto y cierre
- Cada ejecución es independiente y usa su conversación nueva. El chat no es memoria del proyecto: reconstruir el estado desde GitHub.
- Mantener este bloque inmutable. No modificar el programador, las cinco automatizaciones ni las instrucciones guardadas de las tareas.
- Mantener backlog y comentarios incrementales: no copiar historiales, logs completos ni informes antiguos. Registrar solo decisiones, bloqueos y resultados aún vigentes.
- Al cerrar, dejar un registro compacto y verificable: SHA de main, PR/tarea tratada, cambios, pruebas, CI/Pages y bloqueo o próximo paso.
- Retirar un punto del backlog únicamente después de verificar que el cambio está en main, pasan las pruebas aplicables, Pages publicó el artefacto validado y la URL pública refleja el resultado.
- Si una ejecución no puede terminar una validación, no integrar; dejar una única descripción accionable del bloqueo para la siguiente corrida.

**Principio rector: una mejora real y verificable por vez, sin duplicaciones, burocracia ni riesgo innecesario para main.**
<!-- PROTOCOLO_AUTOMATICO_INMUTABLE_FIN -->

## Backlog activo

### Fuentes — actualización productiva y RSP

- [ ] Ejecutar una captura integral vigente sin sustituir datos por aproximaciones. El payload publicado sigue capturado el 22/12/2026 (SPY y QQQ al 21/12; sin RSP). El run #201 del 28/12 confirmó que SPY concilia XLSX Daily y Fund Top Holdings al 24/12 (diferencia máxima Top 10: 0.005 puntos porcentuales); VIX y Treasury llegaron al 24/12 y FRED al 22/12 en el runner, pero no se publicaron porque el paquete integral se rechazó. QQQ mostró fecha 25/12 y 105 filas; el parser rechazó un peso negativo porque no pudo acreditar el rótulo `CONTRA FUTURE`, el tipo `Synthetic Cash` y su vencimiento/par positivo exacto. El CSV oficial redirigió a la página general de ETF y Chrome no confirmó la fecha visible. Ambos intentos fallaron y los pasos de validación/publicación se omitieron. Próximo paso: usar el diagnóstico por fila agregado a `_pesos_qqq` para identificar ticker, nombre, tipo, peso y vencimiento del negativo; completar metadatos únicamente con API del mismo corte y probar el emparejamiento exacto con el futuro positivo. No aceptar negativos sin par, no inferir el contrato, no reescalar ni mezclar fechas.
- [ ] En el primer paquete productivo aceptado, comprobar `PX.a.RSP` en el payload, con historial real, metadatos correctos y arrays `v`, `c`, `d` y `cg` alineados desde la primera rueda disponible. El selector de Comparativa y `ETFS_EXTRA` ya están implementados; no duplicar ese trabajo.

### Modularización

- [ ] Solo después de validar una actualización productiva, registrar la línea base funcional y AST sobre el SHA vigente de `main`; luego extraer una única utilidad pura por tarea, siguiendo `docs/ARQUITECTURA_MODULARIZACION.md`, con imports explícitos y pruebas. No iniciar módulos dependientes mientras la fuente de datos siga bloqueada.

### Criterio de cierre del backlog

Una tarea se retira únicamente cuando el cambio está en `main`, sus pruebas aplicables pasan, Pages publica el artefacto validado y la URL pública refleja el cambio. No dejar Issues ni PR abiertos como backlog; si una validación no puede completarse, no integrar y dejar aquí una sola descripción accionable del bloqueo.

