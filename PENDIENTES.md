# Pendientes activos — 28/12/2026

Esta es la única cola de trabajo. No abrir Issues para tareas. Mantener los puntos breves y retirar lo terminado solo después de verificar `main`, CI y Pages. El detalle histórico queda en Git.

## 1. Fuentes — actualización productiva y RSP

- [ ] Ejecutar una captura integral vigente sin sustituir datos por aproximaciones. El payload publicado sigue capturado el 22/12/2026 (SPY y QQQ al 21/12). El refresco del 25/12 rechazó correctamente QQQ: Invesco mostró 105 filas, pero omitió identificadores; la API no permitió conciliarlas 1:1 y el CSV redirigió a la página general de ETF. Aceptar únicamente las 105 posiciones oficiales, con identificadores y pesos del mismo corte, sin reescalar ni mezclar fechas. SPY sí conciliaba XLSX Daily y Fund Top Holdings al 23/12 (diferencia máxima Top 10: 0.005 puntos porcentuales), pero hay que confirmar la fecha efectiva más reciente y su vigencia.
- [ ] En el primer paquete productivo aceptado, comprobar `PX.a.RSP` en el payload, con historial real, metadatos correctos y arrays `v`, `c`, `d` y `cg` alineados desde la primera rueda disponible. El selector de Comparativa y `ETFS_EXTRA` ya están implementados; no duplicar ese trabajo.

## 2. Modularización

- [ ] Solo después de validar una actualización productiva, registrar la línea base funcional y AST sobre el SHA vigente de `main`; luego extraer una única utilidad pura por tarea, siguiendo `docs/ARQUITECTURA_MODULARIZACION.md`, con imports explícitos y pruebas. No iniciar módulos dependientes mientras la fuente de datos siga bloqueada.

## Criterio de cierre

Una tarea se retira únicamente cuando el cambio está en `main`, sus pruebas aplicables pasan, Pages publica el artefacto validado y la URL pública refleja el cambio. No dejar Issues ni PR abiertos como backlog; si una validación no puede completarse, no integrar y dejar aquí una sola descripción accionable del bloqueo.
