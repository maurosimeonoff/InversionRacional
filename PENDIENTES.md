# Pendientes activos — 30/12/2026

Backlog único de correcciones y mejoras de Inversión Racional. La fuente vigente es `main`; aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`. Este plan consolida la auditoría integral y los hallazgos contrastados con el análisis aportado por Grok. No implica cambiar cálculos o automatizaciones sin una causa verificable.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo
Aplicar `AGENTS.md` y `docs/PROCESO_IMPLEMENTACION.md`; prevalecen sobre este listado. Mantener una sola PR propia abierta y una unidad de trabajo coherente por PR. Las tareas diarias automáticas siguen vigentes: no cambiar horarios, disparadores, reintentos, concurrencia ni contratos de actualización/publicación. La publicación de `main` no impide preparar y validar la siguiente PR; integrarla solo cuando se libere el cerrojo `inversion-racional-escrituras-v1`. No hacer polling, repetir CI/Pages ni empujar a una PR mientras su CI esté activa. Ante un fallo, inspeccionar el paso exacto, corregirlo una vez en la misma rama y revalidar solo lo necesario.
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Estado de implementación reciente
- [x] **PR #171 integrada** en `main` (commit `eecb483`). Homologa tokens semánticos base, retícula principal a 12 px y piso de texto compacto a 9 px; agrega controles de navegador para Cartera y Comparativa. Elimina la instalación de PyTorch CPU no utilizada en cada refresco.
  - Evidencia: CI de PR #2369, CI post-merge #2370 y Pages #2761 finalizaron correctamente.
- [x] **PR #172 integrada** en `main` (commit `43b48ce`). Homologa colores positivos/negativos en avisos, Volatilidad, BRK y señales de Ganancias; fechas visibles `dd/mm/aaaa`; prueba los colores calculados y las zonas del gráfico.
  - Evidencia: CI de PR #2379, CI post-merge #2380 y Pages #2764 finalizaron correctamente.
- [x] **PR #174 integrada** en `main` (commit `25588f4`). Corrige README y comentarios de runtime: cron real 18:45, 01:07 y 07:30 ART; web publicada y GitHub Actions como runtime soportado. El notebook histórico se conserva identificado como no soportado.
  - Evidencia: CI de PR #2381, CI post-merge #2383 y Pages #2765 finalizaron correctamente. No cambió ningún cron ni automatización.
- [x] **PR #175 integrada** en `main` (commit `b590cba`). Normaliza también el payload público: `meta.consulta` y `fechas` quedan en `dd/mm/aaaa`, aunque el caché de entrada contenga años de dos dígitos; las fechas ISO internas no cambian.
  - Evidencia: CI de PR #2382, CI post-merge #2384 y Pages #2768 finalizaron correctamente. Se comprobó en `docs/ultima_publicacion.json` que `meta.consulta` es `30/12/2026 08:48` y que `fechas` no conserva fechas cortas; el HTML publicado no contiene los colores semánticos heredados.
- [x] **Documentación de runtime integrada automáticamente** en el commit `d0a69f5`: identifica los tres workflows, el punto común de concurrencia y el notebook legado sin soporte.
  - Evidencia: Pages #2769 finalizó correctamente.
- [x] **PR #189 integrada** en `main` (commit `3abc734`). Homologa a 27 px la altura mínima de chips, selectores y acciones de Comparativa en escritorio.
  - Evidencia: CI #2409 aprobó pruebas unitarias y navegador completo (1280×680 y 1920×1080); CI post-merge y publicación Pages #2410 finalizaron correctamente.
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

### 2. Homologar decimales y extraer formateadores puros
- [x] Criterio general ya documentado en `AGENTS.md`: enteros para precios, índices, ganancias futuras, múltiplos, medias y percentiles salvo aporte material; variaciones porcentuales normalmente con 1 decimal; precisión interna completa y mismo redondeo de un indicador entre titular, eje, señal y tooltip.
- [x] Auditar la presentación numérica pantalla por pantalla y separar redondeo de visualización de precisión interna.
  - **Cartera/Consolidado:** anillo en enteros; barras y acumulados a un decimal. Etiquetas del mapa de áreas a un decimal y tooltip a dos como excepción justificada para no ocultar posiciones pequeñas.
  - **Comparativa:** métricas y diferenciales de tabla/gráfico en enteros según el descriptor de cada métrica; el formato coincide con la metodología. Los `toFixed(8)` son claves internas, no presentación.
  - **Ganancias:** precio, EPS y P/G en enteros; E/P, Brecha, tasa y variación semanal a un decimal en resumen/tooltips; ejes porcentuales sin decimales. Corregidas las inconsistencias entre resumen, señal y tooltip.
  - **Volatilidad:** retornos medios y diferenciales a un decimal; VIX a dos decimales por precisión del cierre; recuentos y participación de muestra en enteros.
  - **Resultados BRK:** importes en miles de millones a un decimal; variación del Sankey en enteros. Los formatos de 2–4 decimales en conciliaciones son diagnósticos y no valores de pantalla.
  - `fmt_mil_millones()` es el formateador Python reutilizable activo; `fmt_variacion()` solo tiene definición y no posee consumidores en el código actual, por lo que no se promueve a una API común sin decidir antes su destino.
- [x] Corregir la presentación visible inconsistente en Ganancias y Volatilidad sin alterar cálculos: P/G y niveles de índice enteros; Brecha/tasa/variación de N semanas y diferenciales de retornos con un decimal; VIX con dos decimales.
- [x] Extraer `fmt_mil_millones()` a `inversion_racional/comunes/formatos.py`; sus cuatro consumidores de conciliación BRK importan ahora el helper común. `fmt_variacion()` no se exporta porque carece de consumidores.
- [x] Centralizar el criterio de presentación en `AGENTS.md` y las metodologías: mantener excepciones justificadas por magnitud (VIX con dos decimales, pesos de detalle con dos y conciliaciones diagnósticas con cuatro). No agregar un formateador universal para reglas que no comparten precisión ni contexto.
- [x] Mantener precisión completa en datos y cálculos internos: solo se modificó el formato visible; no se redondea antes de calcular ni se convierten decimales de presentación en tolerancias financieras.
- [x] Agregar aserciones de regresión para los formatos afectados y conservar las pruebas de fuente/precisión existentes. La extracción de helpers tendrá sus casos independientes de ausentes, negativos, límites e inválidos.
- **Cierre:** extracción mecánica, imports explícitos, pruebas focalizadas y salida idéntica para los casos existentes, salvo mejoras de formato expresamente documentadas.

### 3. Homologar tipografía, densidad y tokens visuales
- [x] Unificar `--positive` / `--negative` en avisos, Volatilidad, variaciones BRK y señales de Compra/Venta; incluir el sombreado de las zonas de Ganancias. El HTML generado no conserva los tonos semánticos heredados.
- [x] Homologar la retícula del contenedor principal y los paneles de Cartera a **12 px**; documentar el mismo criterio en README y guía.
- [x] Eliminar reglas explícitas de texto inferiores a **9 px**; la excepción de 7 px es exclusivamente un glifo de flecha. El smoke verifica la navegación, los controles de Comparativa, los paneles de Cartera y los colores computados.
- [ ] Completar la escala tipográfica de todas las pantallas: cuerpo 12–13 px, etiquetas/tablas 11 px y compacto 10 px como referencia; revisar valores computados y densidad en 1280×680 y 1920×1080. No reducir texto por debajo de la legibilidad de Cartera.
  - [x] Cerrar los dos estilos funcionales efectivos bajo 10 px detectados: botones de Cartera (9,5 px) y panel auxiliar de pesos de Óptimo (9 px), ambos elevados a 10 px. La prueba mide valores computados en 1280×680 y 1920×1080; navegación y ayuda ya respetan el piso. Se conservan únicamente reglas históricas sin elemento DOM y glifos exclusivamente icónicos bajo 10 px.
  - [x] Corregir mínimos compactos a 10 px en controles/tablas de Comparativa, rangos de Ganancias, metadatos BRK y tabla de Volatilidad. La prueba mide elementos visibles, encabezados de navegación y metadatos BRK en 1280×680 y 1920×1080. No se agrega una regla para metodología: el HTML vigente no contiene `#p3` ni `.method-note`; esos selectores pertenecen a CSS legado. La homologación total de cuerpo, etiquetas y jerarquía sigue pendiente.
  - [x] Verificar el piso tipográfico del texto real de marca del menú (el botón no contiene un elemento `small`), fijar el encabezado de ayuda en 10 px y mantener 10.5 px en las pestañas de Consolidado en 761–980 px; prueba en 1280×680, 1920×1080 y 900×680.
  - [x] Homologar la tabla de resultados de Comparativa a 11 px en encabezados y valores, de forma estable en 1280×680 y 1920×1080. La prueba de navegador existente mide ambos tamaños; no altera métricas, columnas ni redondeos.
  - [x] Extender la regresión tipográfica existente a Privados y a los controles descriptivos de S&P 500: cuerpo de Privados e introducción de Ganancias ≥12 px, etiquetas/fechas ≥11 px, en 1280×680 y 1920×1080. Verificar también el cuerpo de ayuda ≥12 px en las seis pantallas y ambas resoluciones, conservando la prueba de ausencia de recortes.
- [ ] Homologar jerarquía, alturas de controles, interlineado, pesos tipográficos y espacios de los paneles que aún utilicen reglas locales. Mantener colores y redondeo por indicador.
  - [x] Comparativa: igualada la altura mínima de chips de series, selectores y acciones a 27 px en escritorio; regresión de navegador aprobada en 1280×680 y 1920×1080 (PR #189).
- [ ] Revisar las 856 apariciones de `!important` detectadas en `actualizar.py` (distribuidas en 439 líneas, conteo verificado sobre el SHA `bee1782a891561db7f784b6fa88ebc089c2cdf9e`); retirar solo las redundantes cuya cascada pueda verificarse.
- **Cierre:** pruebas de navegador en 1280×680 y 1920×1080; sin solapamientos, recortes, scroll inesperado ni controles ilegibles. Suite completa solo cuando el alcance afecte layout o interacción.

### 4. Auditoría de calidad de datos y precisión financiera
- Comprobaciones parciales ya cerradas: en `sp500_forward_eps_integrado.csv` los 49 grupos de fechas repetidas contienen una observación `principal` y otra `control_solapamiento`; no hay dos observaciones principales para la misma fecha. La conciliación precio/ganancia futura difiere del P/G almacenado como máximo 0.0024 por redondeo.
- El último informe FactSet sin fecha de cierre de mercado identificada permanece sin tasa ni brecha imputadas. No se completan datos a partir de fechas supuestas.
- [ ] Repasar fechas efectivas frente a fechas de captura/publicación, antigüedad, identidad, completitud, conciliaciones y fallbacks de SPY, QQQ, BRK, precios, tasas, VIX y Ganancias. No presentar una fecha de precios como fecha de composición.
- [ ] Verificar que los fallbacks preserven paquetes íntegros por fuente, sin mezclar cortes parciales; que las advertencias de antigüedad no bloqueen datos válidos salvo que exista un criterio explícito de vigencia o se pierda integridad.
- [ ] Revalidar las invariantes documentadas de cartera look-through, consolidación de clases, balance oficial BRK, efectivo neto, posiciones públicas/Japón, capitalización A+B y ausencia de doble conteo.
- [ ] Revalidar retorno total y distribuciones netas (65 %) sin doble conteo entre precios ajustados y flujos; mantener intactas las fricciones y convenciones vigentes.
- [ ] Revisar Ganancias: empalmes Yardeni/FED-LSEG/FactSet, fechas de informe y mercado, datos pre-1990, duplicados, proyección DTB3 y prevención de look-ahead en percentiles/backtests. Mantener explícito `complete=false` cuando el backfill FactSet no esté completo por respuestas 429.
- **Cierre:** cada corrección debe partir de una discrepancia reproducible, incluir prueba determinista y preservar las tolerancias/contratos vigentes. No cambiar el método financiero por una mejora visual.

### 5. Auditoría funcional y de controles de interfaz
### Ganancias — aprovechamiento del gráfico y control de señales
- [x] **Aprovechar mejor el ancho disponible**: reducir la franja negra/gutter vertical innecesario a la izquierda del área de trazado y ampliar el gráfico dentro del panel, sin recortar etiquetas, escalas ni controles. La referencia es la captura del 31/12/2026; conservar el comportamiento responsivo.
- [x] **Diferenciar el eje de «Variación del precio · N semanas» por signo**: tramo superior de la escala en verde para valores positivos y tramo inferior en rojo para valores negativos, con la transición en cero y usando los mismos colores semánticos que las señales. Evitar que todo el eje y sus etiquetas queden en púrpura.
- [x] **Agregar «Apagar todo»** para ocultar en un solo paso todas las capas/series de señales configurables de Ganancias (Compra/Venta, variación del precio N semanas y demás indicadores superpuestos). Mantener visibles las series base de datos y conservar parámetros; los controles individuales deben seguir funcionando y reflejar coherentemente el estado global.
- **Cierre:** validar la distribución del ancho, los colores del eje y la sincronización entre «Apagar todo» y los controles individuales en 1280×680 y 1920×1080; sin solapamientos ni cambios en cálculos o datos. Actualizar ayuda/metodología y pruebas de navegador afectadas junto con la implementación.

- [x] Se ampliaron los cuatro recorridos rápidos existentes para verificar retícula/legibilidad, colores efectivos y zonas de señales; CI #2369, #2379 y #2382 terminó verde.
- [ ] Recorrer Cartera, Consolidado, Comparativa, Ganancias, Volatilidad y Resultados; comprobar controles, estados activos, persistencia, filtros, rangos, navegación, tooltips, enlaces y comportamiento al cambiar de pantalla.
- [ ] Verificar coherencia del mismo indicador entre titular, tabla, eje, señal, detalle y ayuda: unidades, signo, redondeo, fechas y color.
- [ ] Corregir solo errores observables: valores que no se actualizan, controles inertes, estados obsoletos, series/leyendas inconsistentes, recortes o desbordes.
- **Cierre:** ampliar pruebas existentes para cada regresión distinta; no duplicar suites ni convertir avisos informativos en bloqueos.

### 6. Eficiencia y modularización progresiva
- [x] Eliminada del workflow diario la instalación de PyTorch CPU: no hay imports ni dependencias de runtime que la utilicen. Se mantienen las dependencias declaradas, los tres cron y la concurrencia.
- [ ] Usar el inventario AST/lineal actual como base y continuar con extracción de utilidades puras (`formatos.py`), luego caché y adaptadores de fuentes; después separar modelos de dominio y presentación. No dividir por cantidad de líneas ni crear módulos vacíos.
- [ ] Mantener dependencias unidireccionales, imports explícitos, sin ciclos, `exec()`, `globals()` compartidos ni `import *` como mecanismo de composición.
- [ ] Medir tiempos de generación, descargas, parseo, serialización y pruebas antes de optimizar. Evaluar paralelismo solo para fuentes realmente independientes (SPY, QQQ, BRK y tasas) y únicamente después de demostrar que no comparten sesión, estado mutable, caché ni dependencias de fechas. Comparar tiempo y resultados contra la línea base.
- [ ] No introducir servicios, bases de datos, dependencias, cachés persistentes ni infraestructura paga sin beneficio medible.
- **Cierre:** una extracción o mejora coherente por PR, equivalencia funcional probada y reducción demostrable del costo de mantenimiento o ejecución.

### 7. Nueva pantalla S&P 500 — «Estacionalidad»
- [ ] Crear una pantalla **Estacionalidad** dentro de S&P 500, con navegación, ayuda contextual y metodología propia. Organizar los mandatos presidenciales en cuatro años calendario (1.º a 4.º), identificar presidente y partido y reflejar sucesiones sin reiniciar artificialmente el ciclo.
- [ ] Calcular dinámicamente el **retorno total anual del S&P 500**: retorno de precio más el **65 % de la contribución de dividendos**, reinvirtiendo solo esa porción neta. Mantener intacta la apreciación del índice; no aplicar el 65 % al retorno total ni sumar dividendos dos veces sobre una serie que ya los incorpore. Reutilizar el contrato de retorno neto existente y el flujo de actualización vigente; no crear cron ni automatización paralela.
- [ ] Resolver y documentar la cobertura histórica antes de publicar: el histórico diario interno de `^GSPC` comienza en 1979; los controles anuales externos de SlickCharts llegan a 1928–2026 y Damodaran/NYU ofrece una serie independiente 1928–2024 con diferencias de metodología/valores. Contrastar las fuentes y los solapamientos, definir una serie productiva coherente y justificar el empalme. **No calcular ni presentar volatilidad negativa/eficiencia con retornos anuales agregados o una frecuencia distinta a Comparativa.** Para los períodos anteriores a la disponibilidad de datos diarios netos verificables, investigar una fuente diaria histórica compatible; si no se consigue, mostrar la limitación y no inventar ni imputar las métricas de riesgo. No presentar 1925–1927 ni completar faltantes por imputación. Shiller/Yale puede ampliar controles, pero sus precios mensuales promedio y dividendos interpolados no equivalen a cierres diarios exactos.
- [ ] **Copiar exactamente la metodología de Comparativa para riesgo y eficiencia**, preferentemente reutilizando la misma función común, sin crear una variante específica:
  - retorno: **CAGR**, anualizado con días efectivos de exposición;
  - desviación negativa anualizada: sobre retornos diarios netos `r_d < 0`, `sqrt(sum(r_d^2 para r_d < 0) / (D / 365.25)) × 100`, donde `D` es la duración efectiva de las ventanas incluidas en días;
  - eficiencia: ((CAGR_{\%}/DesviaciónNegativa_{\%}-1)\times100), expresada en porcentaje, igual que el eje/resultado «Eficiencia» de Comparativa;
  - aplicar el mismo mínimo de 20 observaciones diarias, reglas de ausencia, tolerancias y tratamiento de denominadores de Comparativa. Si no hay datos suficientes o la desviación es nula/no válida, mostrar «—», nunca infinito ni cero artificial.
- [ ] Aplicar las métricas a cada cohorte de año presidencial (1.º, 2.º, 3.º y 4.º), a cada presidente/mandato, a los resúmenes por partido y al período global. Para cohortes discontinuas, anualizar por la **suma de días de exposición realmente incluidos**, no por el lapso calendario entre la primera y última observación, que incorporaría años fuera de muestra.
- [ ] La presentación principal se limita a **Retorno (CAGR), Riesgo (desviación negativa anualizada) y Eficiencia**, con idéntico criterio, formato porcentual y redondeo que Comparativa; porcentajes sin decimales. Agregar únicamente **% de años positivos** como indicador descriptivo complementario. No mostrar cantidad de años positivos/negativos ni cantidad de negativos, ni retorno aritmético medio/mediana como métricas paralelas que compitan con el CAGR.
- [ ] Para cada mandato, mostrar CAGR, desviación negativa anualizada y eficiencia; identificar cobertura parcial cuando corresponda. El retorno compuesto total puede usarse como factor intermedio de cálculo, pero **no mostrar el porcentaje acumulado nominal** (por ejemplo, 441.677 %): no es comparable entre mandatos ni con métricas anualizadas. El bloque global debe mostrar CAGR, riesgo, eficiencia y % de años positivos, no riqueza acumulada nominal.
- [ ] El año calendario en curso puede mostrarse como parcial/YTD separado, pero no incluirse como año cerrado en los grupos históricos ni en el % de años positivos. No tratar una fecha de captura como cierre confirmado.
- [ ] Usar las dos capturas recibidas únicamente como control visual/numérico temporal. No incorporar sus cifras transcritas como datos productivos; retirar fixtures, valores auxiliares y referencias exclusivas a las capturas al cerrar la implementación. Las series externas de control también deben permanecer separadas de la serie productiva.
- [ ] Acompañar la implementación con actualización de `AYUDA_PANTALLAS`, documentación metodológica y de fuentes, y pruebas deterministas focalizadas para asignación de años/ciclos y sucesiones, retorno neto de dividendos sin doble conteo, cálculo idéntico de riesgo/eficiencia a Comparativa, ventanas discontinuas, CAGR, muestras parciales, cobertura, empalmes y actualización dinámica.
- **Cierre:** pantalla publicada y navegable; serie auditada con procedencia/frecuencia visibles; riesgo y eficiencia equivalentes a Comparativa; resultados reconciliados contra controles independientes en el período común; pruebas afectadas aprobadas; sin datos inventados, porcentajes acumulados no comparables ni cambios a cron/contratos de actualización.

## Invariantes para todos los trabajos
- Preservar los tres horarios de `actualizar.yml`, sus reintentos, `workflow_dispatch`, disparadores excepcionales, permisos y concurrencia `inversion-racional-escrituras-v1`; preservar también la programación y el cerrojo del backfill y las reglas de publicación de `publicar.yml`. No deshabilitar ni sustituir tareas automáticas existentes.
- `actualizar.py` es la fuente del código; nunca editar manualmente `docs/index.html`, payloads o artefactos generados.
- No relajar controles de identidad/completitud, fechas efectivas, pesos, conciliaciones, fuentes, ausencia de futuro, consistencia del payload ni correspondencia entre dato validado y publicado.
- Ayuda, metodología, implementación y pruebas afectadas viajan juntas cuando cambia el comportamiento de una pantalla.
- Una PR propia abierta como máximo. No hacer pushes mientras su CI corre; no integrar mientras haya una escritura/publicación de `main` activa. No repetir CI, Pages, capturas ni diagnósticos para el mismo SHA sin evidencia nueva.
- No cerrar un ítem por tener código escrito o una PR abierta: exigir integración en `main`, CI aplicable y, cuando cambie la web/datos públicos, publicación y artefacto verificados.
