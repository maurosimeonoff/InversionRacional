# Pendientes activos — 29/12/2026

Backlog único de correcciones y desarrollos. El proceso común está en `docs/PROCESO_IMPLEMENTACION.md` y las reglas prevalentes en `AGENTS.md`. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo
Aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`; prevalecen sobre este listado. Esta bitácora conserva únicamente orden de ejecución, estado, evidencia mínima, bloqueo y siguiente acción. Mantener una sola PR propia abierta y pruebas proporcionales. La publicación de `main` no frena la siguiente PR: su CI puede correr en paralelo; integrar solo cuando el cerrojo de escrituras de `main` esté libre.
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Backlog activo

### 1. Modularización de `actualizar.py`
- [ ] **Extraer `dmy()` a `inversion_racional/comunes/fechas.py`**, junto a `iso()`, preservando comportamiento y errores. Es una función pura sin dependencias de fuentes.
  - Integrado: `iso()` en PR #152, commit `818ebce`, con cuatro pruebas focalizadas.
  - Dependencia resuelta: auditoría de frescura de fuentes integrada en PR #156. La siguiente extracción puede avanzar sin esperar otra auditoría general.
  - Estado: implementación en la rama `auto/dmy-flujo-agil-20261229`; pendiente de CI e integración. Retirar del backlog tras el merge.

### 2. Cartera: igualdad dimensional de paneles
- [ ] **Completar la evidencia de ancho igual** entre Consolidado y Ponderación (tolerancia 1 px) en Global, Sector, Industria y Empresas, en 1280×680 y 1920×1080, incluyendo la transición anillo/mapa de áreas.
  - La prueba existente cubre los cuatro niveles, pero usa 1,5 px y no recorre ambos tamaños en todos los estados.
  - Cierre: ampliar la prueba de navegador existente; no tocar CSS si las mediciones pasan.

### 3. Fuentes: publicación parcial por origen
- [ ] **Completar la independencia de publicación por fuente.** Publicar cada composición validada aunque falle otra, conservando para la fallida el último dato íntegro y su fecha original.
  - Integrado: respaldo de SPY ante fallos del archivo Daily o su conciliación; respaldo de QQQ con su última tabla oficial validada; paquete BRK indivisible con CNBC, Japón, balance y conciliación A/B.
  - Bloqueo vigente: el primer `--refresh` exitoso posterior al PR #159 debe inicializar `BRK_POSICIONES` en el payload y permitir su reutilización. La última captura disponible es anterior al merge; no forzar una actualización productiva.
  - Siguiente acción: comprobar una sola vez después de la próxima captura natural; revisar solo dependencias restantes que puedan bloquear el paquete global, sin mezclar cortes ni relajar conciliaciones.

### 4. Ganancias: proyección DTB3
- [ ] **Control visual de la proyección DTB3 en la URL pública.** La implementación está integrada y validada por CI/Pages; no modificar código sin un defecto visual verificable.
  - Bloqueo vigente: el navegador de esta ejecución no puede acceder a GitHub Pages por la política de red del entorno (`ERR_BLOCKED_BY_ADMINISTRATOR`). La inspección del código confirma línea rosa punteada, constante desde la última tasa real hasta 12 meses; falta la comprobación visual pública.
  - Siguiente acción: realizar una única inspección visual cuando exista acceso público verificable; no repetir diagnósticos de DNS ni revalidar CI/Pages sin cambios.
