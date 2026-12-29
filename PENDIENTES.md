# Pendientes activos — 29/12/2026

Backlog único de correcciones y desarrollos. No crear Issues para organizar trabajo. Mantener cada ítem accionable y breve; el proceso común está en `docs/PROCESO_IMPLEMENTACION.md`. El detalle histórico verificable queda en Git.

<!-- PROTOCOLO_AUTOMATICO_INICIO -->
## Protocolo operativo común a las cinco tareas

### Fuente de verdad y preparación
- GitHub es la única fuente de verdad. Al iniciar, leer completos AGENTS.md y PENDIENTES.md desde `main` y registrar el SHA actual.
- Consultar los PR propios abiertos y el estado de sus checks. Las ramas huérfanas, los PR cerrados y el historial de ejecuciones no representan trabajo vigente salvo referencia explícita en un ítem.
- No repetir diagnósticos, inventarios, auditorías generales ni verificaciones de Pages sin un cambio o fallo nuevo que lo justifique.

### Continuidad e implementación
- Mantener una sola línea propia abierta: continuar el PR propio existente; nunca duplicar una rama, PR o solución.
- Si el PR está validándose, no empujar cambios que cancelen o reinicien CI. Cerrar esa ejecución y retomar en la próxima corrida.
- Si CI falla, inspeccionar exclusivamente el job y paso fallidos, corregir en la misma rama y volver a validar solo lo afectado. No abrir otro PR.
- Si CI está verde, revisar el diff completo y su base; integrar el PR en `main`. No prolongar la espera con revisiones redundantes.
- Si no hay PR propio abierto, elegir el primer ítem ejecutable de **Backlog activo**. Implementar un solo ítem por PR, en rama `auto/*`, con pruebas focalizadas. Si está bloqueado, registrar evidencia y pasar al siguiente independiente.
- Los pedidos manuales explícitos tienen prioridad sobre el orden del backlog. Incorporarlos a la línea activa cuando sean parte del mismo alcance; no pisar trabajo existente.

### Pruebas proporcionales
- Ejecutar localmente solo las pruebas afectadas. El CI del PR ya ejecuta la suite unitaria completa y cuatro pruebas de navegador.
- Reservar la suite completa de navegador para cambios relevantes de layout, navegación o interacción; se activa en `auto/layout-*` o con ejecución manual `completa=true`.
- Un cambio exclusivamente documental se valida con revisión de Markdown, enlaces y rutas. No requiere suite de aplicación, generación del sitio ni Pages.
- Las pruebas de datos deben ser deterministas, sin red ni escrituras sobre el caché canónico. No relajar conciliaciones ni validaciones financieras.
- No volver a ejecutar una prueba o workflow que ya terminó verde para el mismo SHA.

### Publicación y cierre
- El PR valida; el merge en `main` activa la generación y publicación automática de la web. El push posterior no repite la suite unitaria ni las pruebas de navegador aprobadas en el PR.
- Verificar una sola vez la publicación en Pages cuando cambien la aplicación o datos públicos. No exigir Pages para documentación interna.
- Retirar un ítem del backlog únicamente después de integrarlo en `main` y comprobar sus validaciones aplicables. Para cambios públicos, comprobar además la publicación; para cambios documentales, basta el merge.
- Mantener cada ítem breve: estado vigente, evidencia mínima, bloqueo y siguiente acción. No copiar logs ni repetir hallazgos resueltos.
- Cada corrida debe producir una acción útil: implementar, corregir un fallo concreto, integrar un PR verde o confirmar un resultado pendiente. Si no hay acción nueva, cerrar sin cambios ni commits de estado.

**Principio rector: máxima velocidad sin sacrificar controles financieros ni integridad de main.**
<!-- PROTOCOLO_AUTOMATICO_FIN -->

## Backlog activo

### 1. Fuentes: frescura y publicación parcial
- [x] **Auditar y exponer las fechas efectivas de SPY, QQQ, BRK/CNBC y Yahoo Finance.** Contrastar origen, payload, Fuentes y Ayuda; calcular días calendario desde cada fecha efectiva en horario de Buenos Aires, sin sustituirla por la fecha de consulta. No exigir que SPY y QQQ compartan corte.
  - Hallazgo 29/12: SPY y QQQ composición al 28/12; Yahoo `PX.f` llegaba al 29/12 sin corte explícito contra el último cierre completo, por lo que esa barra podía corresponder a una rueda todavía abierta. BRK conserva por separado el corte del 13F, su presentación, la fecha de acciones A/B del último 10-Q, la valuación diaria y el balance trimestral; faltaba mostrar su antigüedad de forma uniforme.
  - Verificado 29/12: SPY y QQQ informan sus cortes independientes (28/12); Yahoo `PX.f` termina en el último cierre completo (28/12), incluso al reconstruir desde caché; BRK conserva por separado 13F, presentación, acciones A/B (28/10), valuación, Japón, efectivo y capitalización. La tabla y la ayuda recalculan días calendario de Buenos Aires. La ayuda tiene prueba específica de ajuste en 1280×680 y 1366×768; este cambio no altera su layout.
- [ ] **Permitir publicación parcial por fuente.** Publicar las fuentes válidas aunque otra falle; conservar para la fallida el último dato validado y su fecha real, sin relajar controles ni bloquear todo el paquete.
  - Implementación incremental: QQQ ya conserva su última composición validada y los resultados de BRK tienen respaldo independiente.
  - Primera fase SPY: integrada; conserva la composición SPY completa validada cuando falla el archivo Daily o la conciliación con Fund Top Holdings, con las fechas originales y controles de pesos.
  - Segunda fase BRK: integrada en main mediante PR #159 (commit d21b7cf). CNBC, Japón y capitalización A/B se publican como un paquete indivisible. Si falla la tabla CNBC, el balance oficial o cualquier control posterior, se restaura el último paquete BRK íntegro —posiciones, excepciones, fechas efectivas, balance, Japón y control A/B—; se preserva cada fecha original y se informa el respaldo. Cinco pruebas deterministas cubren timeout, tabla parcial, suma inconsistente, control A/B alterado y ausencia de respaldo.
  - Bootstrap pendiente: el artefacto generado tras el merge se reconstruyó desde el caché previo y todavía no contiene `BRK_POSICIONES`. El primer `--refresh` exitoso posterior al merge debe inicializarlo; verificar una vez el campo en el payload y su reutilización, sin forzar otra ejecución.
  - Restante: validar las demás dependencias críticas de captura parcial que aún puedan bloquear el paquete global. Mantener el pendiente abierto hasta cubrirlas; no relajar controles financieros.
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
