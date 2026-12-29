# Reglas de trabajo de Inversión Racional

## Fuente de verdad
- La aplicación se genera desde `actualizar.py`; los datos, la interfaz y la ayuda se mantienen junto con su método de cálculo.
- Nunca editar a mano `docs/index.html`, `docs/ultima_publicacion.json` ni otros artefactos generados.
- El runtime soportado es la web publicada y GitHub Actions; no mantener compatibilidad con Colab. Para la modularización, seguir `docs/ARQUITECTURA_MODULARIZACION.md` y conservar el comportamiento funcional.
- No agregar históricos, cachés ni consultas externas persistentes si no aportan una mejora verificable.

## Ayuda y documentación de pantallas
- Antes de implementar cualquier cambio funcional o visual, actualizar la entrada correspondiente de `AYUDA_PANTALLAS` en `actualizar.py` y la documentación metodológica de la pantalla afectada.
- La ayuda debe describir los controles, cálculos, fuentes y limitaciones que realmente se publican.
- La ayuda, la documentación y la implementación se validan y publican en el mismo cambio.

## Cambios y pruebas
- No crear Issues para organizar tareas ni PR duplicados. Para un pedido o ítem del backlog, continuar el único PR propio abierto; si no existe, trabajar en una rama `auto/*` y abrir un único PR para validar los cambios antes de integrar.
- Probar comportamiento, cálculos, datos e interacciones; evitar tests que dependan de fragmentos literales de CSS, HTML o JavaScript.
- Para lógica, ejecutar las pruebas unitarias afectadas; CI ya corre la suite unitaria completa y cuatro pruebas rápidas de navegador.
- La suite de navegador completa se reserva para cambios relevantes de layout, navegación o interacción. En ramas `auto/layout-*` se ejecuta automáticamente; para ejecuciones manuales usar `workflow_dispatch` con `completa=true`.
- Las pruebas deben ser deterministas, sin red ni escrituras sobre el caché canónico. Usar directorios temporales y limpiar sus salidas.
- No repetir una batería completa por cambios cosméticos ni ejecutar auditorías generales sin pedido.

## CI y publicación
- No crear clasificadores por diff, marcadores en el código, selectores de pruebas ni workflows paralelos sin demostrar un ahorro neto que justifique su mantenimiento.
- Mantener una sola lista de dependencias CI en `requirements-ci.txt`; reutilizar cachés y el navegador disponible en el runner.
- No usar `git add -A` en workflows: agregar únicamente artefactos de publicación conocidos y mantener `.gitignore` actualizado.
- Los PR solo validan; la publicación y los commits automáticos se realizan desde `main`, con concurrencia protegida.
- Ante un fallo, inspeccionar el job y el paso exactos, corregir la causa y reintentar solo lo fallido cuando corresponda. No sumar reintentos genéricos ni ampliar pruebas por reflejo.
- No modificar las cinco tareas programadas de ChatGPT ni sus horarios. Mantener los tres cron vigentes de actualización del repositorio; cambiarlos solo con autorización expresa.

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
- No declarar una implementación terminada hasta comprobar el commit en `main` y el resultado de GitHub Actions.
- Si una corrida falla, revisar sus logs y resolver el bloqueo antes de cerrar el trabajo.
