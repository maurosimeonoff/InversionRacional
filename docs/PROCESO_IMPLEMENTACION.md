# Proceso de implementación ágil

## Objetivo

Reducir el tiempo entre un pedido y su impacto publicado sin rebajar la integridad financiera, la seguridad de los datos ni la trazabilidad. El proceso evita repetir auditorías, pruebas y esperas que no agregan evidencia. La regla rectora es **control suficiente, no cantidad máxima de controles**.

## Una única línea de trabajo

1. **Fuente vigente:** GitHub `main`. Cada ejecución registra el SHA y consulta los PR propios abiertos; lee las reglas y el backlog vigentes, sin reconstruir la historia del repositorio.
2. **Continuidad:** si hay un PR propio abierto, se continúa ese PR. No se crean Issues, ramas ni PR duplicados. Las ramas `auto/*` sin PR ni referencia en el backlog se consideran históricas y se ignoran.
3. **Selección:** sin PR abierto, se toma el primer ítem ejecutable del backlog. Un pedido manual explícito desplaza esa prioridad. Se resuelve una unidad coherente y verificable por PR; no se divide artificialmente un cambio para generar más ciclos.
4. **Cierre del ciclo:** un PR con CI verde se revisa e integra; uno con CI fallido se corrige en su misma rama. No se repite un diagnóstico sin evidencia nueva.

Los cambios estrechamente relacionados (código, prueba y documentación del mismo comportamiento) viajan juntos. No se abren PR separados para documentación obligatoria, pruebas o retoques que dependen del mismo cambio.

## Coordinación de las cinco ejecuciones automatizadas y los pedidos manuales

Las cinco ejecuciones diarias comparten **un solo estado de trabajo**: `main`, el PR propio abierto, su SHA, sus checks y el pendiente activo. No equivalen a cinco auditorías independientes ni deben crear cinco ramas o listas de tareas.

Cada corrida:
- Identifica el último cambio real desde la ejecución anterior. No vuelve a inspeccionar archivos, logs o pantallas que ya se verificaron para el mismo SHA.
- Ejecuta el ciclo completo hasta el límite operativo real: implementar, probar lo afectado, abrir PR, integrar cuando sea seguro y pasar al siguiente pendiente independiente.
- Si no hubo cambios ni nueva evidencia y el bloqueo sigue igual, no repite la investigación, no crea commits de estado y no vuelve a redactar el mismo informe.
- Si la única PR propia tiene CI activa, no hacer polling ni empujar a esa rama (reiniciaría CI); terminar esa corrida y retomar el mismo SHA en la siguiente.
- Si el CI de una PR terminó verde y no hay otra escritura/publicación de `main` activa, integrar y continuar con el siguiente pendiente. Si falla, corregir en la misma PR.
- Una publicación/actualización de `main` activa NO bloquea desarrollar la siguiente PR ni ejecutar su CI de solo lectura. Después del merge, aprovechar el intervalo para abrir y validar la siguiente PR; dejarla lista sin integrar hasta que se libere `inversion-racional-escrituras-v1`.
- Ante un bloqueo externo, dejar la acción exacta necesaria y avanzar con otro pendiente independiente que no comparta el bloqueo.

Los pedidos manuales tienen prioridad sobre el orden del backlog y deben recorrer la misma cola, con el mismo criterio de continuidad. Si pertenecen al PR activo, se incorporan antes de que CI comience o después de resolver un fallo, evitando reinicios innecesarios. Si son independientes, se atienden al liberar la única plaza de PR; una publicación de `main` no impide prepararlos y validarlos en paralelo.

No se modifican los cinco horarios ni la concurrencia ya configurados para GitHub Actions sin autorización expresa. Tampoco se crean nuevas tareas programadas para compensar una corrida que no produjo cambios.

## Regla anti-burocracia: no inflar controles

Un control nuevo solo se justifica cuando cubre un **modo de fallo concreto que todavía no está cubierto** y su beneficio supera el costo de ejecución y mantenimiento. Antes de agregarlo, comprobar si se puede ampliar una validación, prueba o workflow existente.

- No duplicar la misma regla en varias capas, scripts, pruebas y workflows. Validar en el límite donde se conoce la fuente o se transforma el dato; repetir después solo si comprueba una invariante diferente que podría romperse en esa transformación.
- No agregar pruebas, pasos de CI, workflows, dependencias, snapshots, logs, reportes ni listas de control por prevención genérica. Cada agregado debe detectar una regresión distinta, proteger una invariante financiera o ahorrar trabajo medible.
- Preferir una prueba focalizada dentro del conjunto existente antes que crear una suite o workflow paralelo. Parametrizar casos relacionados en vez de multiplicar pruebas casi idénticas.
- No introducir comprobaciones manuales que reproduzcan CI, ni controles de Pages adicionales cuando el despliegue ya informó éxito para el mismo commit y artefacto.
- No convertir avisos informativos en bloqueos. La antigüedad de una fuente, por ejemplo, debe advertirse; solo se bloquea por un criterio de vigencia explícito o por pérdida de integridad, identidad, conciliación o respaldo.
- No añadir defensas contra estados imposibles sin evidencia. Si una validación de entrada ya rechaza el caso, no replicar el mismo rechazo en cada función consumidora.
- No generar bitácoras, artefactos o commits cuyo único contenido sea repetir estados que ya están en GitHub. El backlog conserva el estado operativo breve; los detalles históricos permanecen en commits y PR.

Los controles financieros críticos **no se relajan**: identidad y completitud de fuente, fecha efectiva sin sustituciones, pesos y conciliaciones, ausencia de datos futuros, consistencia del payload y correspondencia entre datos validados y publicados. La regla anti-burocracia elimina duplicaciones; no elimina estos controles.

## Pruebas según el riesgo

| Tipo de cambio | Validación local | Validación automática |
|---|---|---|
| Documentación o proceso | Revisar Markdown, enlaces, rutas y coherencia | No ejecutar suite de aplicación ni publicar Pages |
| Función pura o corrección localizada | Ejecutar el test afectado y los casos límite nuevos | En PR: suite unitaria completa + cuatro pruebas rápidas de navegador |
| Lógica financiera, datos o fuentes | Prueba determinista focalizada; sin red ni escrituras sobre caché canónico | En PR: suite unitaria completa + cuatro pruebas rápidas; controles de datos aplicables |
| Layout, navegación o interacción | Pruebas de la pantalla y tamaños afectados | Suite completa de navegador en `auto/layout-*` o con `completa=true` |
| Fallo de CI | Reproducir solo el caso exacto del paso fallido | Corregir en el mismo PR y reintentar solo el job fallido cuando sea posible |

Una prueba nueva debe cubrir un caso de regresión distinto que no esté cubierto por las existentes. Si un test actual puede ampliarse sin perder claridad, se amplía: no se crea otro test redundante.

La suite unitaria completa no se vuelve a ejecutar manualmente después de que CI la haya aprobado para el mismo SHA. La suite de navegador completa tampoco se utiliza para cambios cosméticos, documentación o lógica sin impacto visual/interactivo. Los cuatro recorridos rutinarios cubren Cartera, Consolidado, Ganancias y Comparativa; el conjunto exacto queda definido en `.github/workflows/publicar.yml`, que es la única fuente de verdad para esa lista.

## Una sola validación por cambio y publicación

- El PR ejecuta la validación de código: suite unitaria y cuatro recorridos rápidos de navegador.
- Si falla, se inspecciona el job y paso exactos; se corrige la causa en la misma rama. Se reintenta solo lo fallido, no toda la batería por reflejo.
- Al integrar en `main`, `publicar.yml` reconstruye desde el caché, valida el artefacto y publica en Pages. No vuelve a correr las pruebas unitarias ni el navegador ya aprobados en el PR.
- La publicación de `main` y la CI de una PR siguiente pueden ejecutarse en paralelo: los checks `validar-pr-*` son de solo lectura y usan un grupo de concurrencia distinto del cerrojo `inversion-racional-escrituras-v1` compartido por `publicar.yml` y `actualizar.yml`.
- Mientras ese cerrojo está ocupado, se permite implementar, abrir y validar una sola PR siguiente; no se integra hasta que termine la escritura/publicación previa. Así se aprovecha el tiempo de despliegue sin introducir escrituras concurrentes.
- Para cambios que alteran la web o los datos públicos, se verifica una sola vez la publicación posterior al merge y el artefacto/URL correspondiente. Si el workflow y el artefacto ya confirman ese commit, no se repite la consulta.
- Los cambios exclusivamente documentales se validan por Markdown, enlaces y rutas; no necesitan generación del sitio, suite de aplicación ni Pages.
- Las actualizaciones automáticas de datos conservan sus controles específicos en `actualizar.yml`; no se dispara una actualización productiva solo para validar un cambio de código que ya se prueba desde caché.

## Backlog y evidencia

Mantener cada pendiente breve y accionable: estado vigente, evidencia mínima, bloqueo y siguiente acción. No copiar logs, repetir hallazgos resueltos ni conservar pasos ya cumplidos. Cada ítem debe tener un criterio de cierre verificable.

Un ítem se retira cuando está integrado en `main` y superó las validaciones aplicables. Para cambios públicos también se comprueba Pages; para documentación interna alcanza el merge. No se retira por tener un PR abierto o una prueba local verde.

## Cierre anti-bucle

Cada ejecución termina con una de estas situaciones: cambio/commit que produce avance, PR integrado, resultado pendiente confirmado o bloqueo concreto con la acción exacta necesaria. Si el estado y el bloqueo no cambiaron desde la última ejecución, se informa una sola vez y se detiene; no se hace otra auditoría general ni se agrega un commit para aparentar actividad.

## Límites que no se flexibilizan

La agilidad no permite editar a mano artefactos generados, inventar o alterar fechas, aceptar fuentes sin conciliación, reducir controles financieros ni hacer cambios concurrentes sobre los mismos archivos. Se mantienen los tres horarios de actualización de GitHub Actions, las cinco ejecuciones automatizadas diarias y sus programaciones.
