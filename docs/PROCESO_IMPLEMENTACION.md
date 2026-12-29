# Proceso de implementación ágil

## Objetivo

Reducir el tiempo entre un pedido y su impacto publicado sin rebajar la integridad financiera, la seguridad de los datos ni la trazabilidad. El proceso evita repetir auditorías, pruebas y esperas que no agregan evidencia.

## Una única línea de trabajo

1. **Fuente vigente:** GitHub `main`. Cada ejecución lee completos `AGENTS.md` y `PENDIENTES.md`, registra el SHA y consulta los PR propios abiertos.
2. **Continuidad:** si hay un PR propio abierto, se trabaja sobre ese PR. No se crean Issues, ramas ni PR duplicados. Las ramas `auto/*` sin PR ni referencia en el backlog se consideran históricas y se ignoran.
3. **Selección:** sin PR abierto, se toma el primer ítem ejecutable del backlog. Un pedido manual explícito desplaza esa prioridad. Se resuelve una unidad pequeña y verificable por PR.
4. **Cierre del ciclo:** un PR con CI verde se revisa e integra; uno con CI fallido se corrige en su misma rama. No se repite un diagnóstico sin evidencia nueva.

## Qué hace cada ejecución automatizada

Las cinco tareas diarias comparten el mismo procedimiento y mantienen sus horarios. Cada corrida debe completar una acción útil: implementar un ítem, corregir un fallo concreto, integrar un PR validado o verificar un resultado pendiente. No debe comenzar leyendo historiales extensos, enumerando ramas huérfanas ni auditando todos los workflows.

- Si CI está en curso, no se empuja otro commit que lo reinicie; se retoma en la próxima corrida.
- Si CI falla, se consulta únicamente el job/paso fallido, se reproduce localmente el test afectado y se corrige en la misma rama.
- Si CI está verde, se revisa el diff, se integra y se comprueba el SHA de `main`.
- Si el bloqueo depende de una fuente externa, credencial o intervención humana, se documenta una sola vez y se continúa con el siguiente ítem independiente.

Los pedidos manuales pueden priorizarse durante el día. Cuando pertenecen al alcance del PR activo se incorporan a esa rama; nunca se pisan cambios existentes.

## Pruebas según el riesgo

| Tipo de cambio | Validación local | Validación automática |
|---|---|---|
| Documentación o proceso | Revisar Markdown, enlaces, rutas y coherencia | No ejecutar suite de aplicación ni publicar Pages |
| Lógica, datos o cálculos | Ejecutar solo los tests afectados | En PR: suite unitaria completa + cuatro pruebas rápidas de navegador |
| Layout, navegación o interacción | Ejecutar pruebas focalizadas de la pantalla | Suite completa de navegador en `auto/layout-*` o con `completa=true` |
| Fallo de CI | Reproducir el caso exacto | Corregir y reintentar solo el job fallido cuando sea posible |

La suite unitaria completa no se vuelve a ejecutar manualmente después de que CI la haya aprobado para el mismo SHA. La suite de navegador completa tampoco se utiliza para cambios cosméticos o internos.

Los cuatro recorridos rutinarios cubren Cartera, Consolidado, Ganancias y Comparativa. El conjunto exacto queda definido en `.github/workflows/publicar.yml`; el workflow es la fuente de verdad para evitar listas duplicadas.

## Publicación sin doble validación

- El PR ejecuta la validación completa de código: suite unitaria y cuatro recorridos de navegador.
- Al integrar en `main`, `publicar.yml` reconstruye desde el caché, valida el artefacto y publica en Pages. No vuelve a correr pruebas unitarias ni navegador que ya se aprobaron en el PR.
- Las actualizaciones automáticas de datos tienen sus controles específicos en `actualizar.yml`; la publicación posterior reconstruye y publica los artefactos validados.
- Los cambios exclusivamente documentales no activan publicación ni requieren comprobar Pages. Los cambios que alteran la web o los datos públicos sí requieren verificar una vez la publicación posterior al merge.

## Backlog y evidencia

Mantener cada pendiente breve y accionable. Registrar solo estado vigente, evidencia mínima, bloqueo y siguiente acción. No copiar logs ni conservar pasos ya resueltos.

Un ítem se retira cuando está integrado en `main` y superó las validaciones aplicables. Para cambios públicos también se comprueba Pages; para documentación interna alcanza el merge. No se retira por tener un PR abierto o una prueba local verde.

## Límites que no se flexibilizan

La agilidad no permite editar a mano artefactos generados, inventar o alterar fechas, aceptar fuentes sin conciliación, reducir controles financieros ni hacer cambios concurrentes sobre los mismos archivos. Se mantienen los tres horarios de actualización de GitHub Actions, las cinco tareas automatizadas de ChatGPT y sus programaciones.
