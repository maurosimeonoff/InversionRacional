# Pendientes activos — 28/12/2026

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


### 1. Actualización productiva de fuentes y conciliación QQQ
- [ ] **Publicar la primera captura integral con la conciliación QQQ corregida.** El PR #137 integró el neteo firmado de futuros/contra-futuros y el efectivo retenido; el PR #140 corrigió el reconocimiento de «Index Future» cuando `Tipo=Currency`, sin reclasificar futuros de divisa (CI #2263 verde). El PR #141 disparó la captura #206 desde `main`, pero falló en sus dos intentos antes de publicar: All Holdings mostró 105 filas al corte 25/12 (99.9900%; tolerancia de redondeo 0.5250 puntos porcentuales), pero omitió los identificadores de Alphabet Inc Class A y C; la API oficial del mismo corte devolvió cero coincidencias para ambas y el CSV redirigió a una página genérica. La captura incompleta fue rechazada y no se publicó el caché anterior. SPY, VIX y FRED llegaron al 24/12; Treasury informó curvas hasta el 28/12. **Siguiente paso:** obtener de Invesco los identificadores oficiales de ambas filas para el mismo corte o una respuesta API/CSV corregida; conservar conciliación 1:1 y pesos originales, sin inferencias ni mezcla de fechas. Luego ejecutar y validar el paquete completo (QQQ, SPY, RSP, BRK/CNBC, Yahoo Finance, tasas y Ganancias) y su publicación en Pages. No retirar hasta verificar payload y URL.

### 2. RSP en Comparativa
- [ ] **Validar RSP en el primer paquete productivo aceptado:** comprobar PX.a.RSP, historial real, metadatos y arrays v, c, d y cg alineados desde la primera rueda disponible. El selector y ETFS_EXTRA ya están implementados; no repetir ese desarrollo.

### 3. Modularización
- [ ] **Iniciar solo después de validar la captura productiva:** registrar línea base funcional/AST sobre main y extraer una utilidad pura por tarea, siguiendo docs/ARQUITECTURA_MODULARIZACION.md, con imports explícitos y pruebas.

### 4. Ganancias: proyección de la tasa a 3 meses
- [ ] **Confirmar la entrega de la proyección DTB3 en la URL pública.** La implementación quedó integrada por PR #139 (commit `aaf8e1c`); la prueba focalizada, CI #2258 y Pages #2697 pasaron. El HTML generado en `main` (`docs/index.html`, blob `0cf778f`) contiene la serie `tbill3m-projection`, la línea rosa punteada a 12 meses y la hipótesis de tasa constante; Pages #2702 también finalizó correctamente sobre el `main` actual. Falta una comprobación directa de `https://maurosimeonoff.github.io/InversionRacional/`: este entorno no pudo resolver el host por DNS. Verificar en navegador la versión servida; no modificar la implementación salvo que aparezca un defecto.

