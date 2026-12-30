# Pendientes activos — 30/12/2026

Backlog único de correcciones y mejoras de Inversión Racional. La fuente vigente es `main`; aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`. Este plan consolida la auditoría integral y los hallazgos contrastados con el análisis aportado por Grok. No implica cambiar cálculos o automatizaciones sin una causa verificable.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo
Aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`; prevalecen sobre este listado. Mantener una sola PR propia abierta y una unidad de trabajo coherente por PR. Las tareas diarias automáticas siguen vigentes: no cambiar horarios, disparadores, reintentos, concurrencia ni contratos de actualización/publicación. La publicación de `main` no impide preparar y validar la siguiente PR; integrarla solo cuando se libere el cerrojo `inversion-racional-escrituras-v1`. No hacer polling, repetir CI/Pages ni empujar a una PR mientras su CI esté activa. Ante un fallo, inspeccionar el paso exacto, corregirlo una vez en la misma rama y revalidar solo lo necesario.
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Estado de implementación reciente
- [x] **PR #172 integrada** en `main`: commit `43b48ceb468d6e98f07ee837ff1f53e663f431d5`. Homologa colores semánticos y fechas visibles a `dd/mm/aaaa`; no modifica cálculos, fuentes ni workflows.
  - Evidencia: CI de PR #52802571040 y workflow posterior al merge #52803194398 finalizaron correctamente. GitHub Pages #2762 también informó `success` sobre el SHA exacto `43b48ceb468d6e98f07ee837ff1f53e663f431d5`; no repetir esas validaciones.
- [x] **PR #175 integrada** en `main`: merge commit `b590cba75ddec2398829da0f6eb58404d40fb0a1`. Normaliza fechas visibles del payload y metadatos; agrega prueba de serialización. CI de PR #52804048652 y workflow posterior al merge #52804689641 (incluidos los jobs de validación y publicación) finalizaron correctamente. GitHub Pages #2768 publicó con `success` el SHA `e0c4d056a6f5a24f73886a552995ec1d8e1dfdeb`.
- [ ] **Pendiente de verificación pública DTB3** (implementación ya integrada).
  - Evidencia previa: CI #2364 aprobó 307 pruebas unitarias y 43 de navegador; capturas de 1280×680 y 1920×1080 mostraron la proyección punteada desde la última tasa observada; workflow #2365 y Pages #2756 finalizaron correctamente.
  - Bloqueo: la herramienta de navegación no pudo acceder a la URL pública en la verificación anterior. La captura local no sustituye esa comprobación.
  - Siguiente acción: cuando el acceso esté disponible, inspeccionar una sola vez la URL publicada, confirmar continuidad, eje, leyenda y fecha de inicio de DTB3, y retirar este ítem. No repetir CI ni diagnósticos de red sin evidencia nueva.

## Plan de auditoría y mejora — orden de ejecución

### 1. Corregir documentación operativa desactualizada
- [x] Alinear `README.md` y la cabecera de `actualizar.py` con los tres horarios reales: **18:45, 01:07 y 07:30 ART**, zona `America/Argentina/Buenos_Aires`.
- [x] Retirar las afirmaciones vigentes de soporte operativo para Colab. Se preservó `Finanzas-GitHub.ipynb`, pero quedó identificado explícitamente como cuaderno histórico no soportado; no se borró código ejecutable.
- [x] Distinguir los **tres workflows de GitHub Actions** (actualización, validación/publicación y backfill) de las **cinco ejecuciones IR diarias**, que comparten una sola cola según `docs/PROCESO_IMPLEMENTACION.md`. Se verificó que las cinco automatizaciones siguen activas; no se alteraron sus horarios, prompts ni disparadores.
- **Cierre:** README, cabecera del generador y notebook coherentes con los contratos operativos; rutas de workflows existentes y revisión Markdown. No requiere generar el sitio ni correr la suite de aplicación.

### 2. Extraer utilidades puras de formato numérico
- [ ] Continuar la etapa 2 de `docs/ARQUITECTURA_MODULARIZACION.md` con `inversion_racional/comunes/formatos.py`. Inventariar primero los formateadores realmente reutilizables de `actualizar.py`; incluir como candidatos `fmt_mil_millones()`, `fmt_variacion()` y formatos visibles de porcentajes, pesos y diferencias.
- [ ] Centralizar reglas de presentación sin imponer una cantidad de decimales universal a magnitudes distintas: precios, índices, ganancias, múltiplos, medias y percentiles normalmente enteros; variaciones porcentuales normalmente con 1 decimal; pesos visibles con precisión suficiente para no ocultar posiciones; diagnósticos de conciliación con 4 decimales cuando aporten evidencia.
- [ ] Mantener precisión completa en datos y cálculos internos. No redondear antes de calcular ni convertir la precisión de presentación en tolerancia financiera. No cambiar nombres, unidades, redondeo efectivo ni textos salvo que la equivalencia esté probada.
- [ ] Probar equivalencia de los casos actuales, ausentes, negativos, límites y valores inválidos. Evitar dependencias pesadas y efectos de red/importación.
- **Cierre:** extracción mecánica, imports explícitos, pruebas focalizadas y salida idéntica para los casos existentes, salvo mejoras de formato expresamente documentadas.

### 3. Homologar tipografía, densidad y tokens visuales
- [ ] Extender la guía `data/GUIA_DISENO_INTERFAZ.md` y los tokens CSS compartidos con una escala inicial: cuerpo 12–13 px, etiquetas 11 px, tablas 11 px y compacto 10 px. Ajustar con evidencia de pantalla; los 9 px deben quedar restringidos a ejes o elementos excepcionalmente densos, nunca al cuerpo de lectura ordinario.
- [ ] Corregir progresivamente reglas locales y `clamp()` que reducen controles/tablas a 9–10 px, empezando por Volatilidad, controles de Comparativa, Ganancias y metadatos de BRK. Priorizar legibilidad en 1280×680 sin desbordes ni pérdida de columnas.
- [ ] Homologar jerarquía, alturas de controles, interlineado, espacios, pesos tipográficos y densidad con Cartera como referencia. Mantener la retícula de 12 px, colores semánticos y el criterio de cifras definido en `AGENTS.md`.
- [ ] Revisar los 426 usos de `!important` detectados en el fuente, pero retirar únicamente los que sean redundantes y cuya cascada pueda verificarse. No hacer reemplazos globales ni sumar excepciones nuevas para compensar regresiones.
- **Cierre:** capturas y pruebas de navegador en 1280×680 y 1920×1080; sin solapamientos, recortes, scroll inesperado ni controles ilegibles. Suite completa de navegador solo si el alcance real modifica layout o interacción.

### 4. Auditoría de calidad de datos y precisión financiera
- [ ] Repasar fechas efectivas frente a fechas de captura/publicación, antigüedad, identidad, completitud, conciliaciones y fallbacks de SPY, QQQ, BRK, precios, tasas, VIX y Ganancias. No presentar una fecha de precios como fecha de composición.
- [ ] Verificar que los fallbacks preserven paquetes íntegros por fuente, sin mezclar cortes parciales; que las advertencias de antigüedad no bloqueen datos válidos salvo que exista un criterio explícito de vigencia o se pierda integridad.
- [ ] Revalidar las invariantes documentadas de cartera look-through, consolidación de clases, balance oficial BRK, efectivo neto, posiciones públicas/Japón, capitalización A+B y ausencia de doble conteo.
- [ ] Revalidar retorno total y distribuciones netas (65 %) sin doble conteo entre precios ajustados y flujos; mantener intactas las fricciones y convenciones vigentes.
- [ ] Revisar Ganancias: empalmes Yardeni/FED-LSEG/FactSet, fechas de informe y mercado, datos pre-1990, duplicados, proyección DTB3 y prevención de look-ahead en percentiles/backtests. Mantener explícito `complete=false` cuando el backfill FactSet no esté completo por respuestas 429.
- **Cierre:** cada corrección debe partir de una discrepancia reproducible, incluir prueba determinista y preservar las tolerancias/contratos vigentes. No cambiar el método financiero por una mejora visual.

### 5. Auditoría funcional y de controles de interfaz
- [ ] Recorrer Cartera, Consolidado, Comparativa, Ganancias, Volatilidad y Resultados; comprobar controles, estados activos, persistencia, filtros, rangos, navegación, tooltips, enlaces y comportamiento al cambiar de pantalla.
- [ ] Verificar coherencia del mismo indicador entre titular, tabla, eje, señal, detalle y ayuda: unidades, signo, redondeo, fechas y color.
- [ ] Corregir solo errores observables: valores que no se actualizan, controles inertes, estados obsoletos, series/leyendas inconsistentes, recortes o desbordes.
- **Cierre:** ampliar pruebas existentes para cada regresión distinta; no duplicar suites ni convertir avisos informativos en bloqueos.

### 6. Eficiencia y modularización progresiva
- [ ] Usar el inventario AST/lineal actual como base y continuar con extracción de utilidades puras (`formatos.py`), luego caché y adaptadores de fuentes; después separar modelos de dominio y presentación. No dividir por cantidad de líneas ni crear módulos vacíos.
- [ ] Mantener dependencias unidireccionales, imports explícitos, sin ciclos, `exec()`, `globals()` compartidos ni `import *` como mecanismo de composición.
- [ ] Medir tiempos de generación, descargas, parseo, serialización y pruebas antes de optimizar. Evaluar paralelismo solo para fuentes realmente independientes (SPY, QQQ, BRK y tasas) y únicamente después de demostrar que no comparten sesión, estado mutable, caché ni dependencias de fechas. Comparar tiempo y resultados contra la línea base.
- [ ] No introducir servicios, bases de datos, dependencias, cachés persistentes ni infraestructura paga sin beneficio medible.
- **Cierre:** una extracción o mejora coherente por PR, equivalencia funcional probada y reducción demostrable del costo de mantenimiento o ejecución.

## Invariantes para todos los trabajos
- Preservar los tres horarios de `actualizar.yml`, sus reintentos, `workflow_dispatch`, disparadores excepcionales, permisos y concurrencia `inversion-racional-escrituras-v1`; preservar también la programación y el cerrojo del backfill y las reglas de publicación de `publicar.yml`. No deshabilitar ni sustituir tareas automáticas existentes.
- `actualizar.py` es la fuente del código; nunca editar manualmente `docs/index.html`, payloads o artefactos generados.
- No relajar controles de identidad/completitud, fechas efectivas, pesos, conciliaciones, fuentes, ausencia de futuro, consistencia del payload ni correspondencia entre dato validado y publicado.
- Ayuda, metodología, implementación y pruebas afectadas viajan juntas cuando cambia el comportamiento de una pantalla.
- Una PR propia abierta como máximo. No hacer pushes mientras su CI corre; no integrar mientras haya una escritura/publicación de `main` activa. No repetir CI, Pages, capturas ni diagnósticos para el mismo SHA sin evidencia nueva.
- No cerrar un ítem por tener código escrito o una PR abierta: exigir integración en `main`, CI aplicable y, cuando cambie la web/datos públicos, publicación y artefacto verificados.
