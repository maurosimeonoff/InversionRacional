# Pendientes y estado de validación — 22/12/2026

Este archivo es el registro operativo vigente. La especificación detallada y los criterios de aceptación permanecen en `data/PLAN_IMPLEMENTACION_UI_2026-12-22.md`; la fuente de verdad de la aplicación es `actualizar.py`. Nunca editar manualmente `docs/index.html` ni payloads generados.

## Estado de CI y publicación

- [ ] Validar el arreglo del gráfico de diferenciales VIX en Actions. La corrida `publicar.yml #2038` falló en la prueba de navegador porque el gráfico recibía diez valores (deciles) y seis etiquetas (horizontes); el cambio de este commit alinea las diez etiquetas `D1…D10`. La prueba ahora comprueba tanto la cantidad como el nombre de cada barra.
- [x] La compilación de GitHub Pages `#2611` finalizó correctamente sobre el commit anterior; no sustituye la validación de CI ni demuestra cambios que todavía no hayan pasado por el flujo.
- [ ] Confirmar el siguiente `publicar.yml` exitoso y la publicación Pages posterior antes de cerrar esta corrección.

## 1. Bienvenida — audio del guiño

- [ ] PR #91 (`Bienvenida: desacoplar sonido de la animación visual`) sigue abierto. Revisar su integración con el estado actual de `main`.
- [ ] Comprobar reproducción audible real sin clic previo en Chrome y otros navegadores objetivo. La prueba que simula `HTMLMediaElement.play()` no demuestra que el navegador permita autoplay audible; respetar la política del navegador y documentar cualquier bloqueo.

## 2. Cartera

- [x] Anillo inicial de Consolidado ampliado y centrado.
- [x] Transición automática desde Global a Sector después de la bienvenida; la selección manual debe seguir cancelándola.
- [x] Singular de Industria («1 empresa destacada»).
- [x] Retícula común de 12 px aplicada.
- [ ] Reemplazar la vista Sector por barras **verticales**, con porcentajes acumulados y descripciones completas, sin desbordamiento. La instrucción más reciente del 22/12/2026 prevalece sobre la propuesta anterior de barras horizontales.
- [ ] Homologar selectores SPY/QQQ/BRK: porcentajes dentro de cada control, jerarquía, color semántico y barras de carga. Verificar ambos tamaños de pantalla.

## 3. Comparativa

- [ ] Centrar y dimensionar el anillo de distribución Óptima; igualar anchos de Retorno, Riesgo y Eficiencia.
- [ ] Completar encabezado de RESULTADOS, rango temporal y duración de prueba fuera de muestra.
- [ ] Mostrar diferenciales enteros en los tooltips; retirar Brecha relativa si no aporta lectura clara.
- [ ] Evaluar el índice patrimonial base 100 con un único selector opcional entre Eficiencia y Máxima caída; apagado por defecto.
- [ ] Simplificar el control de entrenamiento a flechas arriba/abajo y homologar la botonera con Cartera.

## 4. Ganancias

- [ ] Homologar tamaños tipográficos con Cartera y aprovechar el ancho útil del gráfico.
- [ ] En Variación del precio de N semanas, mostrar el valor actual real en la etiqueta y usarlo como referencia horizontal punteada; color verde/rojo según signo. Retirar la referencia fija y el rótulo flotante del último dato.
- [ ] Retirar temporalmente la interfaz del optimizador y sus métricas auxiliares, conservando históricos y señales manuales reutilizables.
- [ ] Normalizar cantidad y presentación de divisiones entre ejes del mismo gráfico, sin igualar escalas de unidades distintas.

## 5. Volatilidad

- [x] Serie única de VIX de Cboe; histórico completo y conciliación por fecha.
- [x] Muestra común VIX/S&P 500, denominadores y limitaciones documentados.
- [x] Umbral editable y estado «VIX actual»; condiciones Mayor/Menor.
- [x] Tabla única con diez deciles, acumulados, histórico total, dos condiciones del umbral y seis horizontes (1, 2, 3, 4, 5 y 10 años).
- [ ] Validar en CI que el gráfico de diferenciales representa diez barras etiquetadas D1–D10 para el horizonte elegido; cambio preparado en este commit.
- [ ] Verificar legibilidad y ausencia de scroll general en 1280 × 680 y 1920 × 1080 tras la publicación.

## 6. Privados

- [ ] Auditar todos los enlaces visibles, priorizando fuentes primarias oficiales.
- [ ] Corregir destinos caídos o genéricos y sumar una validación automatizada que no dependa de red inestable en la suite unitaria.

## 7. Resultados / Sankey

- [ ] Corregir altura y encuadre para pantallas de 14 y 22 pulgadas.
- [ ] Evitar recorte de nodos; en particular, mostrar completa la etiqueta «Seguros corporativos y otros».
- [ ] Conservar contraste y estética oscura.

## Regla de cierre

Un punto solo pasa a terminado cuando el código fuente, la ayuda, la documentación y las pruebas aplicables están alineados; el commit está en `main`; CI y Pages finalizan correctamente; y el resultado publicado fue comprobado. Las restricciones de autoplay, fuentes oficiales o datos incompletos deben quedar explícitas, nunca simuladas.
