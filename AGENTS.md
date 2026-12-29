# Reglas de trabajo de Inversión Racional

## Fuente de verdad
- La aplicación se genera desde `actualizar.py`; los datos, la interfaz y la ayuda se mantienen junto con su método de cálculo.
- Nunca editar a mano `docs/index.html`, `docs/ultima_publicacion.json` ni otros artefactos generados.
- El runtime soportado es la web publicada y GitHub Actions; no mantener compatibilidad con Colab. Para la modularización, seguir `docs/ARQUITECTURA_MODULARIZACION.md` y conservar el comportamiento funcional.
- No agregar históricos, cachés ni consultas externas persistentes si no aportan una mejora verificable.
- El procedimiento operativo breve y común está en `docs/PROCESO_IMPLEMENTACION.md`; estas reglas prevalecen ante cualquier contradicción.

## Ayuda y documentación de pantallas
- Antes de implementar cualquier cambio funcional o visual, actualizar la entrada correspondiente de `AYUDA_PANTALLAS` en `actualizar.py` y la documentación metodológica de la pantalla afectada.
- La ayuda debe describir los controles, cálculos, fuentes y limitaciones que realmente se publican.
- La ayuda, la documentación y la implementación se validan y publican en el mismo cambio.

## Cambios y pruebas
- No crear Issues para organizar tareas ni PR duplicados. Mantener una sola rama `auto/*` y un solo PR propio abierto; continuarlo hasta integrar antes de abrir otro.
- Priorizar el pedido manual explícito más reciente; en ausencia de uno, elegir el primer ítem ejecutable de `PENDIENTES.md`. Implementar una unidad pequeña y completa, no auditorías generales.
- Leer AGENTS.md y PENDIENTES.md completos desde main al iniciar cada ejecución. Revisar solo PR propios abiertos y sus checks; ignorar ramas `auto/*` huérfanas salvo que un ítem vigente las mencione. No recorrer historiales de ramas, PR cerrados ni todas las ejecuciones de Actions sin evidencia concreta.
- Ejecutar localmente solo las pruebas afectadas. No repetir la suite completa que ejecutará CI ni correr baterías manuales equivalentes después de un resultado verde.
- Aplicar la regla anti-burocracia de `docs/PROCESO_IMPLEMENTACION.md`: no sumar controles, tests, pasos de CI, workflows, logs o reportes si no cubren un riesgo distinto o un ahorro medible; primero extender lo existente. No duplicar la misma invariante en capas que no agregan evidencia.
- Las cinco ejecuciones automatizadas diarias y los pedidos manuales comparten una sola cola: `main`, la única PR propia abierta y el pendiente activo. No repetir auditorías, CI ni Pages para el mismo SHA/artefacto.
- Una publicación/actualización de `main` en curso no bloquea implementar y validar la siguiente PR: los checks de PR son de solo lectura y usan `validar-pr-*`, separado de `inversion-racional-escrituras-v1`. No integrar esa PR hasta que termine la escritura/publicación anterior. No iniciar dos escrituras sobre `main` ni cancelar una para acelerar.
- Si la única PR propia está con CI en curso, no empujar a esa rama ni abrir otra: no hacer polling y retomar el mismo SHA en la siguiente ejecución. Agrupar cambios pequeños estrechamente relacionados en una misma PR para reducir ciclos, sin mezclar dominios independientes.
- Si no cambió la evidencia, no generar otra corrida o commit de estado.
- El CI de PR ejecuta la suite unitaria completa y cuatro pruebas rápidas de navegador. La suite completa de navegador se reserva para cambios relevantes de layout, navegación o interacción; se activa en ramas `auto/layout-*` o mediante `workflow_dispatch` con `completa=true`.
- Los cambios exclusivamente documentales requieren revisar Markdown, enlaces y rutas; no necesitan pruebas de aplicación, generación del sitio ni publicación de Pages.
- Las pruebas deben ser deterministas, sin red ni escrituras sobre el caché canónico. Usar directorios temporales y limpiar sus salidas.
- Ante un fallo, inspeccionar el job y paso exactos, corregir la causa y probar el caso afectado. Reintentar solo el job fallido cuando corresponda; nunca relanzar toda la batería por reflejo.

## CI y publicación
- Los PR validan código y datos antes de integrarse. En `main`, el workflow reconstruye desde el caché validado, comprueba artefactos y publica; no repite unitarias ni navegador ya aprobados en el PR.
- Las actualizaciones automáticas de datos conservan sus propios controles de fuente y artefactos antes de escribir en `main`. No cambiar sus tres horarios cron ni su concurrencia salvo autorización expresa.
- El workflow de publicación usa una sola lista de dependencias CI en `requirements-ci.txt`, reutiliza cachés y el navegador disponible en el runner.
- No usar `git add -A` en workflows: agregar únicamente artefactos de publicación conocidos y mantener `.gitignore` actualizado.
- La publicación y los commits automáticos se realizan desde `main`, con concurrencia protegida. No editar manualmente `docs/index.html`, payloads publicados ni otros artefactos generados.
- No agregar clasificadores por diff, marcadores en el código, selectores de pruebas ni workflows paralelos sin demostrar un ahorro neto que justifique su mantenimiento.

## Sistema visual transversal
- Leer y aplicar `data/GUIA_DISENO_INTERFAZ.md` antes de cualquier cambio visual o de layout.
- La retícula vigente es de 12 px (aprox. 3 mm a escala 1x), con el mismo criterio de separación y relleno interior; los tokens CSS compartidos prevalecen sobre reglas locales antiguas.
- Cartera es la referencia tipográfica y cromática de controles y cifras. No reducir tamaños en otras pantallas.

## Presentación y lenguaje de interfaz
- Priorizar castellano claro y consistente en todos los textos visibles; evitar anglicismos, siglas y etiquetas técnicas innecesarias. Usar «ganancia futura» y «P/G futura» en lugar de EPS/forward cuando se habla con el usuario.
- Evitar falsa precisión: mostrar enteros para precios, niveles de índice, ganancias esperadas, múltiplos, medias y percentiles, salvo que un decimal aporte información material. Porcentajes de variación: un decimal como regla general. Mantener intacta la precisión de los datos y de los cálculos internos.
- Mantener el mismo criterio de redondeo para un indicador en titulares, ejes, señales y tooltips.
- En gráficos con cursor unificado, mostrar la fecha una sola vez y los valores nominales reales en los detalles. No usar base 100 salvo en comparaciones relativas cuyo propósito requiera normalizar las series.
- Preferir una escala fija cuando una única escala sea la representación analítica correcta; evitar controles de escala redundantes. No convertir esa regla visual en un cambio del método o de los datos.

## Cierre
- No declarar una implementación terminada hasta comprobar el commit integrado en `main` y el resultado del workflow aplicable.
- Para cambios que alteran la web o los datos públicos, verificar una sola vez la publicación posterior al merge y el artefacto/URL correspondiente. Para documentación interna, no exigir Pages.
- Si la CI de la única PR sigue en curso, registrar SHA/ID y retomar en la próxima corrida sin polling. Si lo que sigue en curso es una publicación de `main`, aprovechar ese intervalo para preparar y validar la siguiente PR; integrar solo al liberarse el cerrojo.
- Si una corrida falla, revisar sus logs y resolver el bloqueo antes de cerrar el trabajo.
