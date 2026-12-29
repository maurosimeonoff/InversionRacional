# Pendientes activos — 29/12/2026

Backlog único de correcciones y desarrollos. El proceso común está en `docs/PROCESO_IMPLEMENTACION.md` y las reglas prevalentes en `AGENTS.md`. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo
Aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`; prevalecen sobre este listado. Esta bitácora conserva únicamente orden de ejecución, estado, evidencia mínima, bloqueo y siguiente acción. Mantener una sola PR propia abierta y pruebas proporcionales. La publicación de `main` no frena la siguiente PR: su CI puede correr en paralelo; integrar solo cuando el cerrojo de escrituras de `main` esté libre.
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Backlog activo

### 1. Cartera: igualdad dimensional de paneles
- [ ] **Completar la evidencia de ancho igual** entre Consolidado y Ponderación (tolerancia 1 px) en Global, Sector, Industria y Empresas, en 1280×680 y 1920×1080, incluyendo la transición anillo/mapa de áreas.
  - La prueba existente recorre los cuatro niveles, pero no mide todos a 1 px en ambas resoluciones ni controla explícitamente ambos sentidos de la transición anillo/mapa.
  - Estado: ampliación en `auto/anchos-paneles-1px-20261229`; pendiente de CI e integración.
  - Cierre: aprobar la prueba ampliada sin cambios de CSS; solo corregir estilos si la medición evidencia una diferencia real.

### 2. Fuentes: publicación parcial por origen
- [ ] **Completar la independencia de publicación por fuente.** Publicar cada composición validada aunque falle otra, conservando para la fallida el último dato íntegro y su fecha original.
  - Integrado: respaldo de SPY ante fallos del archivo Daily o su conciliación; respaldo de QQQ con su última tabla oficial validada; paquete BRK indivisible con CNBC, Japón, balance y conciliación A/B.
  - Bloqueo vigente: el primer `--refresh` exitoso posterior al PR #159 debe inicializar `BRK_POSICIONES` en el payload y permitir su reutilización. La última captura disponible es anterior al merge; no forzar una actualización productiva.
  - Siguiente acción: comprobar una sola vez después de la próxima captura natural; revisar solo dependencias restantes que puedan bloquear el paquete global, sin mezclar cortes ni relajar conciliaciones.

### 3. Ganancias: proyección DTB3
- [ ] **Control visual de la proyección DTB3 en la URL pública.** La implementación está integrada y validada por CI/Pages; no modificar código sin un defecto visual verificable.
  - Bloqueo vigente: el navegador de esta ejecución no puede acceder a GitHub Pages por la política de red del entorno (`ERR_BLOCKED_BY_ADMINISTRATOR`). La inspección del código confirma línea rosa punteada, constante desde la última tasa real hasta 12 meses; falta la comprobación visual pública.
  - Siguiente acción: realizar una única inspección visual cuando exista acceso público verificable; no repetir diagnósticos de DNS ni revalidar CI/Pages sin cambios.
