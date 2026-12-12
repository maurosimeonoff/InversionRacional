# Reglas de trabajo de Inversión Racional

## Fuente de verdad
- La aplicación se genera desde `actualizar.py`; la lógica de Narrativa vive en `narrativa.py`.
- Nunca editar a mano `docs/index.html`, `docs/ultima_publicacion.json` ni otros artefactos generados.
- Mantener compatibilidad con Colab y los flujos existentes antes de dividir plantillas o cambiar la arquitectura.
- No agregar históricos, cachés ni consultas externas persistentes si no aportan una mejora verificable.

## Cambios y pruebas
- Implementar cambios acotados al pedido; no abrir issues, PR ni auditorías adicionales salvo que se soliciten.
- Probar comportamiento, cálculos, datos e interacciones; evitar tests que dependan de fragmentos literales de CSS, HTML o JavaScript.
- Para lógica, ejecutar las pruebas unitarias afectadas; CI ya corre la suite unitaria completa y cuatro pruebas rápidas de navegador.
- La suite de navegador completa se reserva para cambios relevantes de layout, navegación o interacción; usar `workflow_dispatch` con `completa=true`.
- Las pruebas deben ser deterministas, sin red ni escrituras sobre el caché canónico. Usar directorios temporales y limpiar sus salidas.
- No repetir una batería completa por cambios cosméticos ni ejecutar auditorías generales sin pedido.

## CI y publicación
- No crear clasificadores por diff, marcadores en el código, selectores de pruebas ni workflows paralelos sin demostrar un ahorro neto que justifique su mantenimiento.
- Mantener una sola lista de dependencias CI en `requirements-ci.txt`; reutilizar cachés y el navegador disponible en el runner.
- No usar `git add -A` en workflows: agregar únicamente artefactos de publicación conocidos y mantener `.gitignore` actualizado.
- Los PR solo validan; la publicación y los commits automáticos se realizan desde `main`, con concurrencia protegida.
- Ante un fallo, inspeccionar el job y el paso exactos, corregir la causa y reintentar solo lo fallido cuando corresponda. No sumar reintentos genéricos ni ampliar pruebas por reflejo.

## Cierre
- No declarar una implementación terminada hasta comprobar el commit en `main` y el resultado de GitHub Actions.
- Si una corrida falla, revisar sus logs y resolver el bloqueo antes de cerrar el trabajo.
