# Plan de implementación integral de interfaz — 22/12/2026

Este documento conserva el alcance dictado para la próxima iteración de Inversión racional. Es una especificación de trabajo y aceptación; no declara implementado ningún punto. La fuente de verdad de la aplicación sigue siendo `actualizar.py`. Nunca editar manualmente `docs/index.html` ni otros artefactos generados.

## Reglas transversales de diseño

### Espaciado y composición
- Usar una escala de espaciado única y consistente en toda la aplicación. La referencia visual solicitada es una separación de 3 mm entre objetos y 3 mm de relleno en cada lado de los componentes.
- Como las unidades físicas CSS (`mm`) no representan una medida física fiable en todos los monitores, traducir esa referencia a un token lógico común (aproximadamente 12 CSS px a escala 1x) y reutilizarlo; no mezclar márgenes arbitrarios por pantalla.
- Mantener alineación de bordes, alturas y separaciones entre controles equivalentes. Evitar que fondos, etiquetas o selectores excedan el ancho de su contenedor.
- Diseñar primero para 1280 × 680 (pantalla de 14 pulgadas), sin scroll general innecesario. En pantallas mayores, aprovechar el espacio adicional sin estirar los gráficos hasta deformarlos.
- La tipografía de referencia es la de Cartera: botones, cifras, etiquetas y subtítulos. No reducir fuentes en Ganancias ni en otras pantallas respecto de esa referencia.
- Conservar la paleta de la aplicación: SPY violeta, QQQ rosa y BRK marfil; los controles y las barras que representan cada activo deben compartir el mismo color.
- Los gráficos deben quedar centrados, dentro de sus límites y con escalas legibles. No permitir recortes, desplazamientos laterales ni tooltips con precisión visual inútil.
- Mantener castellano claro. Redondear solo la presentación, nunca los datos ni los cálculos internos.

### Documentación obligatoria
Antes de implementar cada pantalla, actualizar su entrada de `AYUDA_PANTALLAS` en `actualizar.py` y su documento metodológico en `data/`. La ayuda, la metodología, el código y las pruebas se validan en el mismo cambio. No marcar una tarea como terminada hasta verificar commit en `main`, Actions y publicación.

## Paquete 1 — Bienvenida

### Sonido sincronizado con el guiño
- El sonido de caja registradora debe coincidir temporalmente con el guiño del personaje.
- Debe intentarse automáticamente al entrar, sin exigir un clic previo sobre la pantalla.
- Auditar el mecanismo de preparación silenciosa ya incorporado y probarlo en navegadores reales con políticas de reproducción automática. No confundir un test que simula `HTMLMediaElement.play()` con una prueba real.
- No prometer ni implementar un bypass inexistente de las políticas del navegador. Si el navegador bloquea audio audible sin gesto del usuario, documentar la limitación y evaluar una preparación previa compatible con el navegador; la aceptación debe comprobar el caso sin interacción y registrar el resultado real.
- El sonido y el guiño deben dispararse desde el mismo evento lógico, sin desfase perceptible.

## Paquete 2 — Cartera

### Consolidado y transición automática
- Al entrar en Cartera, mostrar el anillo de Consolidado con el mayor diámetro posible dentro del espacio disponible, especialmente cuando hay solo tres participaciones.
- Mantener la transición automática de Consolidado a Global y luego a Sector con el retardo breve que ya tenía la experiencia anterior (aproximadamente 5–10 segundos, calibrar sin interrumpir la lectura).
- Sector deja de usar anillos: las descripciones largas no deben provocar desbordamientos.

### Vista Sector
- Reemplazar el anillo por barras verticales.
- Mostrar el porcentaje acumulado asociado a cada color/segmento y aprovechar el ancho restante para la descripción completa.
- Evitar desbordamiento, truncamiento y leyendas apretadas. La descripción debe tener espacio propio a la derecha de la representación porcentual.

### Vista Industria
- Corregir singular/plural: una empresa destacada debe decir «1 empresa destacada» y «Empresa: Apple»; con más de una, mantener el plural.
- Conservar el detalle de peso en la industria y aporte a la cartera, con formato compacto y legible.

### Selectores SPY, QQQ y BRK
- Reducir el ancho del fondo gris del selector para que nunca sobresalga del contenedor.
- Integrar el porcentaje dentro de cada selector, junto al valor numérico: SPY, QQQ y BRK deben tener una jerarquía consistente.
- El porcentaje se presenta en el color propio del activo; el número y el sector conservan jerarquía clara.
- Los controles de incremento/decremento modifican el número correspondiente; el porcentaje refleja el resultado calculado.
- Acercar visualmente QQQ a su porcentaje, evitando huecos desproporcionados.
- Las barras de carga deben usar el color de la etiqueta del activo: SPY violeta, QQQ rosa y BRK marfil.
- Los botones SPY, QQQ y BRK que permiten seleccionar la cartera completa deben incorporar esos mismos colores.
- Mantener todos los elementos alineados y con espaciado constante.

## Paquete 3 — Comparativa

### Distribución del óptimo
- Corregir el gráfico que actualmente se desplaza hacia abajo y a la derecha: debe quedar centrado y dimensionado dentro de su contenedor.
- Las columnas Retorno, Riesgo y Eficiencia máxima deben tener exactamente el mismo ancho.

### Resultados y prueba fuera de muestra
- Mantener el encabezado «RESULTADOS».
- Separar visualmente el rango temporal del resultado con espacios legibles; ejemplo: `16/08/2018 – ...`, sin concatenar fecha y texto.
- Presentar debajo: «Prueba fuera de muestra de entrenamiento: N,N años», con un decimal y el rango correspondiente.
- Diferenciales en hover entre Cartera, Igual y Óptimo: mostrar valores enteros, sin decimales.
- Eliminar el gráfico/relleno de «Brecha relativa» si no aporta una lectura inequívoca.
- Evaluar una alternativa: índice base 100 de la evolución patrimonial, con un selector apagado por defecto para añadir un segundo eje derecho. El selector debe permitir elegir una sola métrica adicional: Eficiencia o Máxima caída. El precio/índice base conserva implícitos retorno y riesgo. No mezclar las dos métricas adicionales a la vez.
- En el control de entrenamiento, eliminar la flecha desplegable del combo y conservar únicamente flechas arriba/abajo para incrementar o reducir rápidamente el porcentaje.
- Homologar toda la botonera con el tamaño de controles de Cartera.

## Paquete 4 — Ganancias

### Tipografía y espacio
- Recuperar el tamaño de tipografía de Cartera para títulos, controles, ejes, cifras y subtítulos.
- Aprovechar más ancho de gráfico, desplazando el eje/área de trazado hacia la derecha cuando el margen sobrante no tenga función.
- Acortar «Letra del Tesoro de Estados Unidos» a «Letra del Tesoro de EE. UU.» cuando corresponda.

### Variación del precio de N semanas
- La referencia horizontal debe representar el valor actual de la señal seleccionada (por ejemplo, variación del precio de 52 semanas), no una referencia fija confusa de −3,4%.
- Mostrar el último valor en el rótulo de la señal, por ejemplo: «Variación del precio · 52 semanas (actual: +7,0%)».
- Usar un pequeño indicador bicolor verde/rojo para representar los signos posibles; el dato actual debe conservar su color según sea positivo o negativo.
- La línea horizontal punteada paralela al eje debe poder activarse/desactivarse junto con la señal, y tomar color verde o rojo según el valor actual.
- Eliminar el rótulo volador del último dato («+7») y la referencia fija «−3,4%». No mantener una referencia independiente que contradiga el valor actual.
- Mantener la definición existente de variación semanal sobre el precio nominal del S&P 500, sin dividendos ni retorno total, salvo que el cambio funcional requiera expresamente otra cosa.

### Retirar temporalmente el optimizador
- Quitar por ahora la interfaz del optimizador/«Óptimo» de Ganancias. El usuario gestionará manualmente los umbrales.
- Retirar sus etiquetas y métricas auxiliares: ciclo cerrado, diferencial de patrimonio, caída máxima, resultado fuera de muestra y demás paneles/indicadores del optimizador.
- Conservar los estadísticos históricos y las señales manuales que no dependan del optimizador.
- No borrar la lógica histórica ni los datos de soporte si son reutilizables; retirar la presentación y las dependencias visuales de la función suspendida.

### Ejes
- Normalizar el número de divisiones/ticks entre ejes del mismo gráfico. Evitar que el eje izquierdo tenga siete divisiones y el derecho tres, seis o nueve sin criterio.
- Usar una cantidad estándar, equilibrada y legible; no forzar escalas idénticas cuando las unidades sean distintas.

## Paquete 5 — Volatilidad

### Umbral actual
- El control debe llamarse simplemente «VIX actual».
- Al activarlo, mantenerlo seleccionado mientras el umbral coincida con el último cierre VIX redondeado.
- Si el usuario modifica el umbral y deja de ser el valor actual, desactivar automáticamente «VIX actual».
- En la tabla, usar «Mayor» y «Menor» respecto del umbral, sin calificativos «elevada», «baja», «frente arriba» o «frente abajo».
- Mostrar únicamente el rango temporal en el encabezado, evitando rótulos redundantes.

### Auditoría de observaciones
- Investigar la diferencia entre 9.342 cierres VIX y el número menor de coincidencias con precios del S&P 500.
- No forzar artificialmente que los denominadores coincidan: auditar fechas, calendarios, faltantes y reglas de emparejamiento. La tabla debe informar con precisión qué conjunto utiliza cada estadístico; si hay sesiones sin precio coincidente, explicar cuáles y por qué.
- Evitar presentar cantidades contradictorias en diferentes sectores de la misma pantalla.

### Tabla unificada
- Unificar en una sola tabla las vistas de históricos/deciles y umbral actual; eliminar el selector separado entre ambas vistas.
- La tabla debe contener el análisis por deciles y la clasificación respecto del umbral vigente, sin requerir scroll para alternar vistas.
- Horizontes: 1, 2, 3, 4, 5 y 10 años. Agregar 3 y 4 años en todas las tablas comparables de Volatilidad, Comparativa y Ganancias cuando sus cálculos y datos estén disponibles.
- Reducir al mínimo el ancho de la columna VIX.
- Resaltar la columna del horizonte actualmente graficado.
- Incorporar una secuencia de deciles (1 a 10) y una fila/columna de acumulado porcentual (10%, 20%, …, 100%), ubicada al final del bloque de deciles.
- Para cada decil y horizonte, priorizar el diferencial porcentual respecto de la media histórica total del mismo horizonte, para reducir densidad numérica.
- Para la fila histórica total, mostrar el valor medio absoluto. Aclarar que los diferenciales de los deciles se calculan contra ese promedio histórico total.
- Incluir también las dos condiciones respecto del umbral actual (Mayor/Menor), con su diferencial.
- Resolver la composición de filas y columnas para que el conjunto entre en una pantalla de 14 pulgadas (1280 × 680), con encabezado compacto, filas de altura controlada y tipografía legible; evitar scroll vertical general.

### Metodología y ayuda
- Documentar expresamente denominadores, observaciones coincidentes, horizontes completos, medias históricas de referencia, empates en deciles y limitaciones por ventanas futuras incompletas.
- No confundir el retorno medio histórico total con un diferencial respecto de sí mismo.

## Paquete 6 — Privados
- Revisar todos los enlaces visibles del apartado Privados.
- Validar que cada URL responda y que corresponda a la fuente oficial pertinente para esa empresa/participación.
- Corregir enlaces caídos, redirecciones genéricas o destinos que ya no sean oficiales.
- No reemplazar por fuentes secundarias cuando exista una fuente primaria oficial disponible.
- Incorporar una prueba automatizada razonable para validar los destinos sin introducir dependencias de red inestables en la suite unitaria.

## Paquete 7 — Resultados / Sankey
- Corregir el Sankey que aparece demasiado estirado hacia arriba y recortado en pantallas de 14 y 22 pulgadas.
- Reducir su altura o ajustar el encuadre para que el gráfico completo quede visible en ambos tamaños.
- Evitar que las etiquetas de nodos se corten; en particular, «Seguros corporativos y otros» debe mostrarse completo.
- Mantener la estética oscura ya mejorada, sin perder contraste ni legibilidad.

## Criterios de aceptación y secuencia

1. Auditar código, datos, pruebas y estado de Actions antes de cada módulo.
2. Crear cambios pequeños por módulo. Se permite investigación paralela; no ejecutar escrituras simultáneas sobre `actualizar.py` ni sobre el mismo archivo.
3. Cada paquete incluye: código fuente, ayuda `AYUDA_PANTALLAS`, documentación metodológica y pruebas afectadas.
4. Para layout e interacciones relevantes, ejecutar pruebas de navegador focalizadas en 1280 × 680 y 1920 × 1080. La bienvenida requiere una prueba real de autoplay, no solo simulación.
5. Validar cálculos y denominadores con datos conocidos; no cambiar métodos estadísticos por razones visuales.
6. No editar archivos generados manualmente. Regenerar mediante el flujo oficial.
7. Comprobar commit de `main`, CI, publicación Pages y presencia del cambio en el HTML/payload publicado.
8. Registrar cada paquete como pendiente, implementado, validado o bloqueado. Un workflow exitoso no implica que toda la experiencia visual esté validada.
9. Si un paquete queda bloqueado por una limitación del navegador o de la fuente, documentar el motivo exacto y no declararlo terminado.
10. No lanzar múltiples publicaciones simultáneas ni workflows redundantes: paralelizar análisis y preparación; serializar cambios y publicaciones para evitar cancelaciones y estados inconsistentes.

## Estado inicial de la auditoría (22/12/2026)

- Rama principal: `main`.
- Último commit observado al iniciar el plan: `49f28cf913089be271fe0217d13fa29481d97f3f`.
- Pages #2587: exitoso.
- Validar y publicar #2022: exitoso.
- Actualizar cartera global #171: falló en la captura oficial de QQQ/Invesco; la tabla visible no se reconstruyó completa y la captura Chrome no confirmó una fecha visible. El flujo rechazó correctamente publicar una actualización incompleta.
- La preparación de sonido previa al guiño tiene cambios recientes y tests verdes, pero la falla de reproducción sin interacción reportada por el usuario sigue abierta hasta una comprobación real.


## Seguimiento de ejecución — 22/12/2026 (actualizado)

### Implementado y publicado
- [x] El anillo inicial Global de Cartera usa un diámetro ampliado y centrado, sin cambiar la geometría base de los gráficos de detalle.
- [x] Al terminar la bienvenida, Cartera programa el paso automático de Global a Sector a los 7 segundos; una selección manual cancela el temporizador y no se modifican los pesos.
- [x] El texto de Industria usa «1 empresa destacada» cuando corresponde.
- [x] La retícula CSS transversal pasó de 8 px a 12 px (referencia aproximada de 3 mm a escala 1x), también aplicada al relleno interior de los paneles y al contenedor principal.
- [x] Sector se representa con barras verticales ordenadas por peso, etiquetas GICS completas, porcentaje por categoría, acumulado 0–100% y detalle de aportes. Pruebas de navegador reparadas y publicación validada en #2043; Pages #2620 y #2621 completaron correctamente.
- [x] PR #91 desacopló la solicitud del sonido de la animación visual. Se integró por squash en `213c044`; #2044, Pages #2622 y #2623 finalizaron correctamente. Esto valida la solicitud del sonido, no el autoplay audible sin gesto previo, sujeto a la política del navegador.

### En validación
- [ ] Sankey Berkshire: rama `fix/sankey-encuadre-etiquetas-20261222` con altura limitada en escritorio, márgenes ampliados, etiquetas completas en una línea y detalle numérico en tooltip; test SVG de recorte y desbordamiento a 1280 × 680 / 1920 × 1080. Pendiente CI y publicación.
- [x] Selectores SPY/QQQ/BRK: porcentaje integrado, paleta semántica, progreso del deslizador y presets. PR #92 integrado en `8dde0f3`; CI #2048, publicación principal #2049 y Pages #2627 exitosos.

### Pendiente de validación visual
- [ ] Revisar Sector publicado en 1280 × 680 y 1920 × 1080, especialmente altura y legibilidad de etiquetas verticales completas.
- [ ] Comprobar la bienvenida en navegadores objetivo; registrar explícitamente si Chrome bloquea el sonido sin interacción previa.
- [ ] El resto de los paquetes 2 a 7 continúa pendiente según sus criterios de aceptación.

### Regla de ejecución
Los cambios de actualizar.py se serializan porque es la única fuente de verdad y los flujos de publicación comparten un cerrojo de escritura. Se permite investigar y preparar pruebas/documentación en paralelo, pero no publicar simultáneamente varias versiones de la aplicación. Cada paquete se cierra solo con pruebas, Actions y Pages comprobados.
