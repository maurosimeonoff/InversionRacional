# Pendientes activos — 28/12/2026

Esta es la única cola de trabajo. No abrir Issues para tareas: registrar aquí solo trabajo real pendiente. Mantener cada punto breve, ordenado y actualizado; retirar lo terminado después de verificar `main`, CI y Pages. El detalle histórico queda en Git.

## 1. Cartera — terminar la distribución 50/50

- [ ] Recuperar los cambios ya preparados en la antigua rama `fix/cartera-legibilidad-controles`: paneles iguales en escritorio, apilado móvil, contraste automático, etiquetas legibles, controles contenidos y antigüedad dinámica de SPY/QQQ.
- [ ] Corregir los fallos reales del último CI #2229: dos aserciones de navegador siguen esperando la proporción anterior o comparan mal los anchos; la ayuda de Cartera excede el modal por 2 px en 14 pulgadas. No relajar los criterios: alinearlos con 50/50 y recuperar el margen vertical sin achicar tipografía.
- [ ] Ejecutar la suite completa de navegador antes de integrar. Las ramas `auto/layout-*` ya quedan preparadas para ejecutarla automáticamente.

## 2. Fuentes — actualización productiva y RSP

- [ ] Actualizar solo con capturas oficiales completas y conciliables. QQQ debe conservar sus 105 posiciones, identificadores y pesos del mismo corte; SPY debe superar su propia conciliación. Ante una fuente incompleta o inconsistente, rechazar el paquete y conservar el último válido.
- [ ] En el primer ciclo productivo aceptado, comprobar `PX.a.RSP` en el payload. El selector de Comparativa y la inclusión de RSP en `ETFS_EXTRA` ya están implementados; no duplicar ese trabajo.

## 3. Modularización

- [ ] Después de validar una actualización productiva, registrar la línea base funcional y AST sobre el SHA actual de `main`; luego extraer una única utilidad pura por tarea, siguiendo `docs/ARQUITECTURA_MODULARIZACION.md`, con imports explícitos y pruebas. No iniciar módulos dependientes mientras la fuente de datos siga bloqueada.

## Criterio de cierre

Una tarea se retira únicamente cuando el cambio está en `main`, sus pruebas aplicables pasan, Pages publica el artefacto validado y la URL pública refleja el cambio. No dejar Issues ni PR abiertos como backlog; si una validación no puede completarse, cerrar el PR sin integrar y dejar aquí una sola descripción accionable del bloqueo.
