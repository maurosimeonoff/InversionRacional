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

### 1. Fuentes: publicación parcial por origen
- [ ] **Completar la independencia de publicación por fuente.** Publicar cada composición validada aunque falle otra, conservando para la fallida el último dato íntegro y su fecha original.
  - Integrado: respaldo de SPY ante fallos del archivo Daily o su conciliación; respaldo de QQQ con su última tabla oficial validada; paquete BRK indivisible con CNBC, Japón, balance y conciliación A/B.
  - Bloqueo vigente: el primer `--refresh` exitoso posterior al PR #159 debe inicializar `BRK_POSICIONES` en el payload y permitir su reutilización. No forzar una actualización productiva; comprobar una sola vez después de la próxima captura natural.
  - Después: revisar únicamente las dependencias restantes que todavía puedan bloquear el paquete global, sin mezclar cortes ni relajar conciliaciones.

### 2. Cartera: efectivo y futuros
- [ ] **Cerrar la conciliación SPY/QQQ de efectivo y derivados.** Confirmar suma firmada de futuros/contra-futuros, ausencia de exposición negativa artificial, clasificación única de efectivo, efectivo sintético y colateral, dividendos retenidos con peso y pendientes separados. Mantener identidad, rol y peso conciliados fila por fila. Corregir solo diferencias demostradas.

### 3. Modularización de `actualizar.py`
- [ ] **Continuar extrayendo utilidades puras**, una por PR, con imports explícitos y pruebas focalizadas. Próxima candidata: `dmy()`, formateo de fecha sin efectos secundarios, junto a `iso()` en `inversion_racional/comunes/fechas.py`.
  - Integrado: `iso()` en PR #152, commit `818ebce`, con cuatro pruebas focalizadas.
  - Línea base de referencia: AST de 13.835 líneas, 270 símbolos superiores, 41 imports, 4 accesos dinámicos y 30 llamadas de nivel superior; SHA-256 `2bdeb8178553e9c60210010aa97ec30a1753b47c7d7002316ea72de461f95689`.

### 4. Cartera: igualdad dimensional de paneles
- [ ] Verificar ancho igual entre Consolidado y Ponderación (tolerancia 1 px) en Global, Sector, Industria y Empresas, en 1280×680 y 1920×1080, antes y después de cambiar entre anillo y mapa de áreas. Las pruebas actuales cubren parte de los estados con tolerancia de 1,5 px; completar la evidencia. No tocar CSS si las mediciones ya pasan.

### 5. Ganancias: proyección DTB3
- [ ] **Control visual de la proyección DTB3 en la URL pública.** La implementación está integrada y validada por CI/Pages; no repetir diagnósticos de DNS ni modificar código sin un defecto visual verificable.
