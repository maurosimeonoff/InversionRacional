# Pendientes activos — 28/12/2026

Esta es la única cola de trabajo. No abrir Issues para tareas. Mantener los puntos breves y retirar lo terminado solo después de verificar `main`, CI y Pages. El detalle histórico queda en Git.

## 1. Fuentes — actualización productiva y RSP

- [ ] Ejecutar una captura integral vigente sin sustituir datos por aproximaciones. El payload publicado sigue capturado el 22/12/2026 (SPY y QQQ al 21/12; sin RSP). El run #201 del 28/12 confirmó que SPY concilia XLSX Daily y Fund Top Holdings al 24/12 (diferencia máxima Top 10: 0.005 puntos porcentuales); VIX y Treasury llegaron al 24/12 y FRED al 22/12 en el runner, pero no se publicaron porque el paquete integral se rechazó. QQQ mostró fecha 25/12 y 105 filas; el parser rechazó un peso negativo porque no pudo acreditar el rótulo `CONTRA FUTURE`, el tipo `Synthetic Cash` y su vencimiento/par positivo exacto. El CSV oficial redirigió a la página general de ETF y Chrome no confirmó la fecha visible. Ambos intentos fallaron y los pasos de validación/publicación se omitieron. Próximo paso: usar el diagnóstico por fila agregado a `_pesos_qqq` para identificar ticker, nombre, tipo, peso y vencimiento del negativo; completar metadatos únicamente con API del mismo corte y probar el emparejamiento exacto con el futuro positivo. No aceptar negativos sin par, no inferir el contrato, no reescalar ni mezclar fechas.
- [ ] En el primer paquete productivo aceptado, comprobar `PX.a.RSP` en el payload, con historial real, metadatos correctos y arrays `v`, `c`, `d` y `cg` alineados desde la primera rueda disponible. El selector de Comparativa y `ETFS_EXTRA` ya están implementados; no duplicar ese trabajo.

## 2. Modularización

- [ ] Solo después de validar una actualización productiva, registrar la línea base funcional y AST sobre el SHA vigente de `main`; luego extraer una única utilidad pura por tarea, siguiendo `docs/ARQUITECTURA_MODULARIZACION.md`, con imports explícitos y pruebas. No iniciar módulos dependientes mientras la fuente de datos siga bloqueada.

## Criterio de cierre

Una tarea se retira únicamente cuando el cambio está en `main`, sus pruebas aplicables pasan, Pages publica el artefacto validado y la URL pública refleja el cambio. No dejar Issues ni PR abiertos como backlog; si una validación no puede completarse, no integrar y dejar aquí una sola descripción accionable del bloqueo.
