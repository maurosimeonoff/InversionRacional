# Pendientes activos

## Reglas de ejecución
- `main` es la fuente de verdad; leer `AGENTS.md` y este archivo completos. `AGENTS.md` prevalece.
- Continuar el único PR propio `auto/*` abierto. Si CI o una escritura de Actions están activas, no iniciar otra tarea.
- Sin PR propio ni ejecución activa, tomar el primer pendiente no bloqueado y trabajar en una rama `auto/*`; no modificar `main` directamente.
- No crear Issues, PR duplicados, commits de estado ni diagnósticos repetidos. No editar artefactos generados.
- No modificar las cinco tareas programadas de ChatGPT ni sus horarios, ni los tres cron vigentes del repositorio.
- Una fuente fallida no bloquea las demás: conservar su último dato validado y fecha efectiva original; publicar las fuentes independientes válidas.
- No rechazar datos solo por antigüedad. No inventar, completar por aproximación ni alterar fechas; composición, precios y reportes conservan cortes propios.
- Retirar tareas solo después de integración en `main`, pruebas/CI verdes, Pages y URL pública verificados.

## Backlog activo
- [ ] **1. QQQ / composición de Invesco.** Leer las 105 posiciones completas tras pulsar `See all holdings`; la fecha de `All QQQ holdings` gobierna la composición y no debe bloquearla una fecha distinta del resumen Top 10. Completar solo metadatos con API/CSV oficiales del mismo corte y conciliar 1:1 sin reescalar. Estado: última composición validada conservada al 21/12/2026; precios independientes hasta 28/12/2026. Si falla la lectura completa o su identificación, publicar el resto y mantener esa fecha.
- [ ] **2. Frescura por fuente y ayuda.** Mostrar, al abrir Ayuda, los días calendario transcurridos desde la fecha efectiva de cada fuente por separado, en rojo sutil; no usar fecha de consulta ni de precios como sustituto de la composición. No exponer mensajes técnicos.
- [ ] **3. RSP en Comparativa.** Validar `PX.a.RSP`, historial real, metadatos y arrays `v`, `c`, `d` y `cg` alineados desde la primera rueda disponible.
- [ ] **4. Efectivo y futuros.** Netear futuros y contra-futuros con sus signos; consolidar efectivo sintético, colateral y equivalentes sin doble conteo; incluir dividendos retenidos con peso no nulo y mantener identificables los pendientes. Validar SPY y QQQ.
- [ ] **5. Distribución sectorial.** Mostrar los 11 sectores GICS que correspondan y, por separado, `Privados` (67 compañías privadas de Berkshire) y `Efectivo`; nunca presentarlos como sectores ni forzar 13 sectores.
- [ ] **6. Igualdad de paneles.** Verificar Consolidado y Ponderación con diferencia máxima de 1 px en Global, Sector, Industria y Empresas, a 1280×680 y 1920×1080; sin cambios de ancho al alternar anillo y mapas de áreas.
- [ ] **7. Ganancias / DTB3.** Confirmar la proyección DTB3 en la URL pública. Si el código, el artefacto y Pages coinciden y solo resta una comprobación visual manual, dejar explícito ese bloqueo sin repetir diagnósticos de DNS.
- [ ] **8. Modularización.** Tras estabilizar QQQ y validar RSP, registrar línea base funcional/AST y extraer una utilidad pura por tarea conforme a `docs/ARQUITECTURA_MODULARIZACION.md`, con imports explícitos y pruebas.
