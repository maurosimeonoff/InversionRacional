# Pendientes activos — 28/12/2026

Esta es la única cola de trabajo. No abrir Issues para tareas. Mantener los puntos breves y retirar lo terminado solo después de verificar `main`, CI y Pages. El detalle histórico queda en Git.

## 1. Cartera — cerrar validación 50/50

- [ ] La suite completa volvió a fallar en dos pruebas de bienvenida: la instrumentación reemplazaba `play()` después de la precarga, pero el audio ya preparado se vuelve audible cambiando `muted` y no vuelve a llamar a `play()`. La prueba activó el temporizador de respaldo (≈962 ms) en vez de simular `ended`; corregir el mock en esa transición y repetir la suite completa.

## 2. Fuentes — actualización productiva y RSP

- [ ] Actualizar solo con capturas oficiales completas y conciliables. QQQ debe conservar sus 105 posiciones, identificadores y pesos del mismo corte; SPY debe superar su propia conciliación. Ante una fuente incompleta o inconsistente, rechazar el paquete y conservar el último válido.
- [ ] En el primer ciclo productivo aceptado, comprobar `PX.a.RSP` en el payload. El selector de Comparativa y la inclusión de RSP en `ETFS_EXTRA` ya están implementados; no duplicar ese trabajo.

## 3. Modularización

- [ ] Después de validar una actualización productiva, registrar la línea base funcional y AST sobre el SHA actual de `main`; luego extraer una única utilidad pura por tarea, siguiendo `docs/ARQUITECTURA_MODULARIZACION.md`, con imports explícitos y pruebas. No iniciar módulos dependientes mientras la fuente de datos siga bloqueada.

## Criterio de cierre

Una tarea se retira únicamente cuando el cambio está en `main`, sus pruebas aplicables pasan, Pages publica el artefacto validado y la URL pública refleja el cambio. No dejar Issues ni PR abiertos como backlog; si una validación no puede completarse, no integrar y dejar aquí una sola descripción accionable del bloqueo.
