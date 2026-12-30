# Pendientes activos — 30/12/2026

Backlog único de correcciones y desarrollos. El proceso común está en `docs/PROCESO_IMPLEMENTACION.md` y las reglas prevalentes en `AGENTS.md`. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo
Aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`; prevalecen sobre este listado. Esta bitácora conserva únicamente orden de ejecución, estado, evidencia mínima, bloqueo y siguiente acción. Mantener una sola PR propia abierta y pruebas proporcionales. La publicación de `main` no frena la siguiente PR: su CI puede correr en paralelo; integrar solo cuando el cerrojo de escrituras de `main` esté libre.
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Backlog activo

### 1. Cartera: igualdad dimensional de paneles
- [ ] **Completar la evidencia de ancho igual** entre Consolidado y Ponderación (tolerancia 1 px) en Global, Sector, Industria y Empresas, en 1280×680 y 1920×1080, incluyendo la transición anillo/mapa de áreas.
  - Prueba integrada: `tests/test_welcome_browser.py::test_consolidado_y_ponderacion_mantienen_anchos_en_niveles_y_resoluciones`; mide tolerancia de 1 px en 1280×680 y 1920×1080, Global/Sector/Industria/Empresas y transiciones anillo → mapa → anillo.
  - Estado: implementación y medición ya presentes en `main`. Para ejecutar la suite completa sin crear workflows, se usa la vía existente de `publicar.yml`: las ramas `auto/layout-*` activan «Navegador (completa)» en la CI del PR.
  - Cierre: CI completa verde e integración del PR; si pasa, retirar el ítem sin tocar CSS. Si falla, corregir solo la causa reproducible.

### 2. Ganancias: proyección DTB3
- [ ] **Control visual de la proyección DTB3 en la URL pública.** La implementación está integrada y validada por CI/Pages; no modificar código sin un defecto visual verificable.
  - Bloqueo vigente: el navegador de esta ejecución no puede acceder a GitHub Pages por la política de red del entorno (`ERR_BLOCKED_BY_ADMINISTRATOR`). La inspección del código confirma línea rosa punteada, constante desde la última tasa real hasta 12 meses; falta la comprobación visual pública.
  - Siguiente acción: realizar una única inspección visual cuando exista acceso público verificable; no repetir diagnósticos de DNS ni revalidar CI/Pages sin cambios.
