# Pendientes activos — 29/12/2026

Backlog único de correcciones y desarrollos. No crear Issues para organizar trabajo. Mantener cada ítem accionable y breve; el protocolo permanente está protegido arriba. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INMUTABLE_INICIO -->
## Protocolo estándar e inmutable de ejecución automática

Este bloque contiene las instrucciones comunes de las cinco automatizaciones. Es **inmutable y propiedad del usuario**: ninguna automatización puede editar, resumir, mover, reemplazar ni borrar su título, contenido o marcadores. Solo el usuario puede modificarlo. AGENTS.md prevalece ante cualquier contradicción.

### Objetivo y fuente de verdad
- Mejorar Inversión Racional con cambios pequeños, verificables y reversibles. La única cola ejecutable es **Backlog activo**, debajo de este bloque.
- GitHub es la fuente de verdad. No usar el historial del chat para inferir estados ni decisiones vigentes.
- Las tareas automatizadas solo pueden crear, actualizar o retirar ítems específicos de corrección/desarrollo dentro de **Backlog activo**. Nunca deben borrar el protocolo ni convertir reglas permanentes en tareas descartables.

### Auditoría de cada ejecución
1. Leer completos AGENTS.md y PENDIENTES.md desde main y registrar el SHA de main.
2. Revisar ramas auto/* y PR abiertos: archivos, actividad, antigüedad, solapamientos y autoría. Comprobar si ya existe una línea de trabajo propia.
3. Revisar checks de Actions y el último despliegue de Pages. Si falla CI, inspeccionar logs del job/paso exacto. Consultar ejecuciones de las cinco automatizaciones cuando aporte información.
4. No repetir diagnósticos sin evidencia nueva; recuperar solo datos necesarios para decidir.

### Exclusividad, PR y validación
- Trabajar exclusivamente en ramas auto/*. No modificar main directamente, pisar cambios ajenos, duplicar ramas/PR ni trabajar en paralelo sobre los mismos archivos. Mantener una sola línea propia pendiente de integración.
- Si un PR propio tiene CI en curso, no iniciar otra tarea. Si falla, corregir en la misma rama, probar lo afectado y actualizar ese PR. No abrir otro.
- Con CI verde, revisar el diff completo, base, conflictos y cumplimiento de AGENTS.md. Integrar solo según las reglas del repositorio y cuando todas las validaciones requeridas estén verdes. Después verificar main, Actions y Pages.
- Sin PR propio pendiente, elegir **un solo ítem independiente** del backlog; crear rama auto/ desde main vigente, implementar, agregar pruebas focalizadas, actualizar el ítem, hacer commit y abrir un único PR de validación.

### Prioridad e implementación
- Priorizar: (1) estabilizar cambios existentes y actualizar.py; (2) actualización productiva y conciliación de fuentes oficiales; (3) validar RSP cuando el paquete productivo sea aceptado; (4) modularización conforme a docs/ARQUITECTURA_MODULARIZACION.md; (5) otros ítems vigentes.
- Respetar AGENTS.md. No relajar pruebas, inventar datos, sustituir fuentes oficiales por estimaciones, sumar dependencias innecesarias ni hacer refactorizaciones masivas. Evitar cambios concurrentes sobre actualizar.py.
- Nunca editar manualmente docs/index.html, docs/ultima_publicacion.json, archivos comprimidos ni otros artefactos generados. Modificar las fuentes y dejar que el proceso oficial genere los artefactos.
- Si hay bloqueo humano, credenciales inaccesibles o fuente caída, documentar evidencia y causa; pasar a otro ítem seguro. Si no hay tarea segura, auditar y cerrar sin fabricar cambios.

### Contexto, backlog y cierre
- Cada ejecución usa un chat nuevo. Reconstruir el estado desde GitHub, no desde conversaciones anteriores. No modificar las cinco automatizaciones ni su programación.
- **Protección del protocolo:** editar solo texto situado debajo de `## Backlog activo`. No tocar el título ni ningún carácter entre los marcadores INICIO/FIN. No eliminar tareas incompletas. Se permite retirar un ítem únicamente después de verificar que está en main, sus pruebas pasan, Pages publicó el artefacto y la URL refleja el cambio.
- Mantener el backlog corto y accionable: conservar estado actual, evidencia mínima, bloqueo y siguiente acción; no copiar logs ni historiales. Registrar solo resultados todavía vigentes.
- Al cerrar, dejar constancia breve de SHA de main, tarea/PR, cambios, pruebas, CI/Pages y próximo paso o bloqueo. No declarar terminado lo que no se verificó.

**Principio rector: una mejora real por ejecución, sin duplicaciones, burocracia ni riesgo innecesario para main.**
<!-- PROTOCOLO_AUTOMATICO_INMUTABLE_FIN -->

## Backlog activo

### 1. Fuentes: frescura y publicación parcial
- [ ] **Auditar y exponer las fechas efectivas de SPY, QQQ, BRK/CNBC y Yahoo Finance.** Contrastar origen, payload, Fuentes y Ayuda; calcular días calendario desde cada fecha efectiva en horario de Buenos Aires, sin sustituirla por la fecha de consulta. No exigir que SPY y QQQ compartan corte.
  - Hallazgo 29/12: SPY y QQQ composición al 28/12; Yahoo `PX.f` llegaba al 29/12 sin corte explícito contra el último cierre completo, por lo que esa barra podía corresponder a una rueda todavía abierta. BRK conserva por separado el corte del 13F, su presentación, la fecha de acciones A/B del último 10-Q, la valuación diaria y el balance trimestral; faltaba mostrar su antigüedad de forma uniforme.
  - Siguiente acción: limitar precios y volumen de Yahoo a `ult_cierre()`; exponer su último cierre en Fuentes y `meta.fuentes`; calcular edades dinámicas en la ayuda para Yahoo y cada fecha BRK, con umbral diario solo para referencias de mercado.
- [ ] **Permitir publicación parcial por fuente.** Publicar las fuentes válidas aunque otra falle; conservar para la fallida el último dato validado y su fecha real, sin relajar controles ni bloquear todo el paquete.
- [ ] **Mostrar el retraso dentro de Ayuda.** Solo días de demora, sutiles y en rojo; mantener los diagnósticos técnicos internos y nunca alterar la fecha efectiva.

### 2. Modularización de `actualizar.py`
- [ ] **Continuar la extracción gradual de utilidades puras**, una por PR, con imports explícitos y pruebas focalizadas. Elegir la siguiente utilidad de bajo acoplamiento después de la auditoría de fuentes; no abrir cambios paralelos sobre `actualizar.py`.
  - Hito completado: `iso()` trasladada a `inversion_racional/comunes/fechas.py`; cuatro pruebas focalizadas. PR #152 integrado en `818ebce`; CI del PR #2322 y CI post-merge #2323 exitosos. Pages #2727 publicó `818ebce`; Pages #2728 publicó los artefactos generados en `d554020`.
  - Línea base original: AST de 13.835 líneas, 270 símbolos superiores, 41 imports, 4 accesos dinámicos y 30 llamadas de nivel superior. SHA-256 del análisis: `2bdeb8178553e9c60210010aa97ec30a1753b47c7d7002316ea72de461f95689`.

### 3. Cartera: igualdad dimensional de paneles
- [ ] Verificar que Consolidado y Ponderación tengan el mismo ancho (tolerancia 1 px) en Global, Sector, Industria y Empresas, antes y después de cambiar la visualización, en 1280×680 y 1920×1080. Sin variación al cambiar anillo por mapa de áreas. Si las pruebas vigentes ya lo demuestran, cerrar sin tocar CSS.

### 4. Cartera: sectores, privados y efectivo
- [ ] Reemplazar «13 sectores · distribución de la cartera» por los 11 sectores GICS aplicables y dos categorías separadas: Privados (67 negocios privados de Berkshire) y Efectivo (efectivo consolidado y equivalentes). Mantener ponderaciones sobre el total; no clasificar Privados ni Efectivo como sectores.

### 5. Cartera: efectivo y futuros
- [ ] Verificar en SPY y QQQ la compensación acumulativa de futuros/contrafuturos con signos originales, sin exposición negativa artificial; unificar efectivo, efectivo sintético y colateral sin duplicar; incorporar dividendos retenidos con peso no nulo y mantener separados los pendientes informados. Conservar pesos originales y conciliación por fila/rol. No reimplementar lo ya integrado: corregir solo diferencias demostradas.

### 6. Ganancias: proyección DTB3
- [ ] Control visual manual de la proyección DTB3 en la URL pública. La implementación ya está integrada y validada por CI/Pages; no repetir diagnósticos de DNS ni modificar código sin evidencia de defecto.
