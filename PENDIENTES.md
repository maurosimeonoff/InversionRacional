# Pendientes activos — 30/12/2026

Backlog único de correcciones y desarrollos. El proceso común está en `docs/PROCESO_IMPLEMENTACION.md` y las reglas prevalentes en `AGENTS.md`. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo
Aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`; prevalecen sobre este listado. Esta bitácora conserva únicamente orden de ejecución, estado, evidencia mínima, bloqueo y siguiente acción. Mantener una sola PR propia abierta y pruebas proporcionales. La publicación de `main` no frena la siguiente PR: su CI puede correr en paralelo; integrar solo cuando el cerrojo de escrituras de `main` esté libre.
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Backlog activo

### 1. Ganancias: proyección DTB3
- [ ] **Control visual de la proyección DTB3 en la URL pública.** La implementación está integrada y la publicación se confirmó.
  - Evidencia: CI #2364 aprobó 307 pruebas unitarias y 43 de navegador; las capturas de 1280×680 y 1920×1080 muestran la extensión rosa punteada desde la última tasa observada. Tras integrar, el workflow #2365 y el despliegue Pages #2756 finalizaron correctamente.
  - Bloqueo: la URL pública no es accesible desde la herramienta de navegación de esta ejecución («URL is not accessible via this tool»); el artefacto local no reemplaza la inspección visual pública.
  - Siguiente acción: realizar una única comprobación visual de la URL pública cuando el acceso esté disponible. No repetir CI, Pages ni diagnósticos de red sin cambios o evidencia nueva.
