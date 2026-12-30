# Inversión Racional: Cartera global y ganancias del S&P 500

Tablero interactivo que descompone una cartera repartida entre SPY, QQQ y Berkshire Hathaway en las empresas que contiene (sin doble conteo, con el efectivo y el residual de mercado de BRK identificados), la compara con SPY, QQQ y BRK-A, e incorpora la pestaña **S&P 500 → Ganancias** con valuación forward y proyecciones de FactSet.

**Tablero actualizado:** https://maurosimeonoff.github.io/InversionRacional/

## Cómo funciona

## Resultados de Berkshire Hathaway

En el diagrama de resultados, los segmentos que componen los ingresos totales se presentan ordenados dinámicamente por el importe absoluto del trimestre actual, de mayor a menor. El segmento con mayor contribución aparece primero, en la parte superior; el orden se recalcula con cada período publicado y no depende de una secuencia fija de categorías. La comparación interanual y los importes de cada segmento se mantienen sin cambios.

GitHub Actions ejecuta tres workflows complementarios. Las operaciones que escriben en `main` comparten la concurrencia `inversion-racional-escrituras-v1`; las validaciones de solicitudes de cambio son de solo lectura y utilizan un grupo independiente por solicitud.

- **Actualizar datos** (`.github/workflows/actualizar.yml`): ejecuta `actualizar.py --refresh` todos los días a las **18:45, 01:07 y 07:30 (hora de Buenos Aires)**. Cada ejecución dispone de un segundo intento automático 90 segundos después de un fallo. También admite ejecución manual y un disparador excepcional desde `.github/refresh-now`. Si una fuente con respaldo validado falla, conserva únicamente esa fuente desde el último corte íntegro y publica las demás con sus fechas efectivas; si no existe respaldo utilizable o falla una fuente crítica aún no cubierta, conserva la publicación anterior. Consulta FactSet a diario; sus informes suelen publicarse semanalmente, por lo que un chequeo sin informe conserva la última observación válida. Los datos incorporan fecha efectiva por proveedor, hora de captura y controles de vigencia.
- **Validar y publicar interfaz** (`.github/workflows/publicar.yml`): en cada solicitud de cambio ejecuta la suite unitaria y cuatro recorridos rápidos de navegador. La suite completa de navegador se puede solicitar manualmente con *Run workflow* → `completa`. Al integrar cambios en `main`, reconstruye `docs/index.html` desde el caché validado, comprueba los artefactos y publica en GitHub Pages; no repite las pruebas ya aprobadas ni realiza una nueva captura general de mercado. Si falta una serie de tasas necesaria, actualiza el paquete UST/DTB3 desde FRED antes de validar.
- **Backfill histórico de FactSet** (`.github/workflows/backfill-factset.yml`): se ejecuta manualmente por tandas acotadas (3 días calendario por defecto, hasta 10). Se detiene ante el primer HTTP 429, conserva checkpoints y regenera la pestaña Ganancias desde los datos validados. No tiene un cron diario propio.

La actualización diaria, la publicación en `main` y el backfill no pueden escribir en paralelo. La validación de una solicitud de cambio sí puede ejecutarse mientras una publicación está activa, porque no modifica el repositorio.

<a id="metodologia-y-criterios-de-calculo"></a>


## Metodología y criterios de cálculo

La interfaz resume modelos retrospectivos y datos observados; no proyecta rendimientos garantizados ni sustituye una decisión de inversión.

- **Cartera:** combina SPY, QQQ y BRK mediante exposición *look-through*. Si State Street no entrega o no logra conciliar el Daily de SPY con Fund Top Holdings, conserva la última composición SPY íntegra validada con sus fechas efectivas originales. Si Invesco no entrega una composición QQQ completa, aplica el mismo criterio a QQQ. En ambos casos actualiza por separado los precios disponibles y muestra un aviso; nunca presenta la fecha de precios como fecha de composición. Las clases cotizadas de un mismo emisor se consolidan sin perder los pesos originales: Alphabet Clase A (CUSIP 02079K305) y Clase C (CUSIP 02079K107) se identifican por CUSIP oficial cuando está disponible y se muestran como **Alphabet**; también se unifican FOX/FOXA, NWS/NWSA y BRK.A/BRK.B. Las tenencias públicas de Berkshire se identifican por separado para evitar doble conteo. Si falla CNBC, el balance oficial, la integración de las posiciones japonesas o la conciliación de capitalización A/B, se conserva el último paquete BRK completo validado —posiciones, excepciones, fechas 13F, efectivo oficial, Japón y control A/B— y se advierte; no se mezclan cortes ni se recalcula Privados con una captura parcial. Efectivo y residual de mercado no se presentan como negocios privados valuados.
- **Retorno total:** para SPY y QQQ se toma el cierre ajustado por splits y se reinvierte el 65% de las distribuciones registradas en fecha ex. El 35% restante es un supuesto del modelo, no una tasa fiscal individual. La apreciación del precio no se reduce por esa retención. No se suma dos veces el dividendo usando simultáneamente precio ajustado y distribuciones.
- **Comparativa:** el Óptimo maximiza rendimiento anual dividido por volatilidad negativa anualizada; es long-only, rebalancea anualmente y descuenta una fricción de 0,1815% sobre el volumen transado. No se carga el costo inicial de conformación. El porcentaje de ajuste separa entrenamiento y prueba cuando hay historia suficiente. En ventanas cortas con ajuste positivo, Óptimo e Igual se calculan sobre todo el período seleccionado y se interpretan como resultados dentro de muestra; no se presentan como validación externa. Con ajuste 0%, no se calcula Óptimo porque no hay muestra de entrenamiento; Igual se evalúa sobre el período completo. La búsqueda heurística no garantiza el óptimo global y el universo de ETF vigentes tiene sesgo de supervivencia.
- **Ganancias del S&P 500:** permite alternar entre precio, consenso futuro de ganancias a doce meses y ganancias pasadas reportadas de cuatro trimestres. La variante pasada usa Shiller con tres meses de rezago y no se mezcla con FactSet. La Brecha resta al rendimiento de ganancias el rendimiento equivalente de inversión de T-Bill 3M (DTB3); la tasa de señal y la posición defensiva son fijas. Compra cruza hacia arriba el umbral absoluto (0 a 5%); Venta cruza hacia abajo (-5 a 0%). Los percentiles y la mediana se calculan sobre el histórico total disponible y son descriptivos. «Óptimo» evalúa combinaciones de umbrales absolutos con la tasa fija de T-Bill 3M, sobre el mismo período y serie que el gráfico, y conserva la observación previa para reconocer cruces al comienzo del rango. La proyección de Brecha futura permanece activada por defecto y es solo visual. El resultado principal es la ventaja compuesta de los ciclos cerrados de salida de SPY hacia T-Bill 3M y posterior reingreso: para cada ciclo compara el factor de la letra con el factor de SPY en las mismas fechas y descuenta los costos de ambas transiciones. Los ciclos abiertos no se incluyen en esa métrica; se muestran ciclos cerrados y caída máxima de la estrategia completa y SPY. Menos de diez ciclos implica muestra insuficiente. La validación fuera de muestra ajusta antes de 1999, 2006 y 2013, y prueba después conservando la posición al corte.
- **Volatilidad:** utiliza exclusivamente cierres diarios del VIX oficial de Cboe desde 1990. El umbral inicial es el último cierre redondeado y puede modificarse. Se informa qué porcentaje de todos los cierres históricos queda en o por encima del umbral; el denominador no se reduce por horizontes futuros incompletos. Se comparan los retornos totales netos futuros del S&P 500 para ambos grupos en horizontes de 1 día a 10 años. Antes de 1993, los dividendos se aproximan con Shiller prorrateado por rueda y al 65% neto; desde 1993 se utiliza el índice diario de retorno neto de SPY. Las ventanas futuras se superponen y no son observaciones independientes; el análisis es descriptivo, no causal ni una señal operativa.
- **Integridad:** los datos se conservan con fecha efectiva, fuente, definición, frecuencia, calidad y rol de auditoría. Ante una fuente inválida se conserva el último dato validado de esa fuente cuando existe un respaldo íntegro y verificable; si no, se conserva la publicación anterior. Publicar una interfaz no adelanta las fechas efectivas.

Fuentes, criterios de integración y controles específicos se documentan en los archivos enlazados en [Archivos históricos y calidad de datos](#archivos-históricos-y-calidad-de-datos), en particular `data/FUENTES_SP500_FORWARD_INTEGRADO.md`, `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md`, `data/PRESENTACION_Y_AUDITORIA_VOLATILIDAD.md` y los archivos por proveedor.

La fecha efectiva de cada fuente se separa de la hora de captura. El payload conserva ambas en `meta.fuentes` y `meta.capturado_en`; publicar una nueva interfaz no adelanta la fecha de los datos. En Cartera, Yahoo Finance se limita al último cierre completo de NYSE (incluidos cierres anticipados más el margen de seguridad) y excluye la barra de la rueda abierta; también se aplica al reconstruir desde caché, se refleja en `meta.fuentes.yahoo_ultimo_cierre` y se migran allí las filas de Yahoo y acciones A/B. La ayuda calcula en horario de Buenos Aires la antigüedad de SPY, QQQ, Yahoo Finance y de cada referencia temporal de BRK, distinguiendo cierres diarios, fecha de acciones A/B del último 10-Q, informes 13F y balances trimestrales. El gráfico de `Ganancias` permite alternar entre consenso a doce meses y ganancias pasadas reportadas de cuatro trimestres. La variante pasada usa el histórico Shiller con tres meses de rezago; no se mezcla con la serie forward ni se completa con valores FactSet. La vista futura conserva las proyecciones de precio y ganancias cuando FactSet publica un objetivo vigente. El P/G se calcula con la definición de ganancias activa. Para FactSet, el EPS forward se calcula con el precio del índice y el P/E forward del mismo informe; es una medida implícita del consenso, no EPS GAAP publicado directamente.

La solapa **Ganancias** consume una base histórica integrada y auditable, generada por `actualizar.py` en `data/sp500_forward_eps_integrado.csv`. Conserva observaciones, fecha efectiva, proveedor, definición, frecuencia, calidad, tipo de dato, URL y rol (principal o control). De cara al usuario, el gráfico presenta una sola trayectoria cronológica continua por variable, sin separar trazas, leyendas, estilos o tooltips por proveedor. La unión de observaciones originales es exclusivamente visual: no agrega datos ni supone equivalencia entre definiciones.

- **Yardeni, 1979–1987:** 36 muestras trimestrales de ganancia operativa esperada a doce meses, digitalizadas de la Figura 2 de *Topical Study #85*. Valores aproximados, redondeados a USD entero, con incertidumbre estimada de trabajo ±USD 1.50. Los ocho puntos de 1988–1989 quedan como controles, sin duplicar FED.
- **FED/LSEG-I/B/E/S, 1988–mayo de 2017:** 353 observaciones mensuales tabulares; ganancia esperada derivada como precio mensual dividido por P/G forward.
- **FactSet, desde junio de 2017:** la actualización diaria incorpora el último informe disponible. El rastreo histórico hasta 01/01/2007 se ejecuta por separado y solo de forma manual mediante `.github/workflows/backfill-factset.yml`; no se activa desde el workflow diario. El último barrido auditado (09/12/2026) registró 11.436 candidatos: 11.127 HTTP 429, 304 HTTP 404 y 5 PDF con HTTP 200 sin campos forward reconocibles; no incorporó ningún PDF histórico válido. El estado correcto es `calendar_sweep_complete=true`, `complete=false`, con 11.127 errores pendientes: el calendario fue recorrido, pero la cobertura documental no está completa. Las tandas manuales tienen 3 días por defecto (máximo configurable 10), consultan base/A/B secuencialmente y se detienen ante el primer HTTP 429. Los errores transitorios respetan un cooldown de 18 horas; no se reintentan automáticamente a diario. Los HTTP 429 no se consideran informes inexistentes.
- **Controles de empalme:** 113 meses de solapamiento FED/LSEG–FactSet, conservados como controles y no duplicados en la curva principal.
- **Precio:** `data/sp500_price_monthly.csv` aporta cierres mensuales de ^GSPC desde enero de 1979; desde el primer informe FactSet se usan sus precios y fechas efectivas.
- **Retorno total del backtest:** antes de enero de 1993 se reinvierte mensualmente el 65% neto del dividendo anualizado de Shiller (`data/sp500_dividendos_shiller_1979_1992.csv`); desde el inicio de SPY se utiliza la serie ajustada con el mismo tratamiento neto. La reconstrucción pre-SPY es aproximada, no un registro de distribuciones diarias.
- **Liquidez:** T-Bill 3M usa DTB3 de FRED desde 1954. La tasa publicada sobre base de descuento se convierte a rendimiento de inversión equivalente antes de capitalizarla.
- **Percentil histórico:** una observación mensual de P/G FED/LSEG desde 1988; FactSet reemplaza FED/LSEG cuando ambos tienen datos en el mismo mes. Yardeni queda fuera por su definición operativa aproximada.
- **FED, no SEC:** los datos pre-FactSet provienen de las tablas de la Reserva Federal basadas en estimaciones LSEG/I/B/E/S. No se confunden con ganancias realizadas de SEC EDGAR.

## Guía de diseño de interfaz

Los criterios permanentes de tipografía, paleta, retícula de 12 px (aprox. 3 mm), composición para pantallas de 14 pulgadas, gráficos, controles y validación están documentados en [`data/GUIA_DISENO_INTERFAZ.md`](data/GUIA_DISENO_INTERFAZ.md). Se aplican a todas las pantallas y desarrollos futuros.

## Interfaz
La presentación utiliza una identidad editorial independiente inspirada en el lenguaje visual corporativo de Accenture: negro, blanco y violeta, con tipografía libre Inter. No existe afiliación con Accenture. Los números se presentan con coma para miles y punto para decimales; las fechas se muestran como `dd/mm/aaaa`.

### Criterios numéricos transversales

- Separador de miles: coma. Separador decimal: punto (`1,234.56`).
- Conservar los decimales y las cifras significativas que aportan información; no redondear antes del cálculo ni mostrar precisión que la fuente no respalda.
- Toda diferencia entre porcentajes o márgenes se expresa con `%`; no usar abreviaturas de puntos porcentuales en textos, gráficos, ejes, tooltips o ayudas.
- Declarar las unidades y la base de comparación una sola vez. Evitar sufijos redundantes, como `x` en múltiplos.
- Fechas visibles en `dd/mm/aaaa`; los formatos ISO quedan para archivos, datos y trazabilidad.

### Archivos históricos y calidad de datos

- `data/FUENTES_SP500_EPS_YARDENI_1979_1989.md`: fuente, figura, método, error estimado y límites de la digitalización visual.
- `data/FUENTES_SP500_FORWARD_INTEGRADO.md` y `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md`: criterios de integración, presentación visual continua y preservación de metadatos para auditoría.
- `data/FUENTES_SP500_EPS_PRE_FACTSET_1988_2017.md` y `data/FUENTES_SP500_EPS_LSEG_1990_2026.md`: fuentes tabulares Fed/LSEG y derivación del EPS implícito.
- `data/AUDITORIA_EMPAlME_LSEG_FACTSET.md`: regla de emparejamiento y diferencias observadas entre proveedores.
- `data/AUDITORIA_DUPLICADOS_FACTSET_2017_2026.md`: duplicados del CSV crudo, conflictos numéricos por fecha y selección determinista A/B.
- Las pruebas de cobertura y consistencia están en `tests/test_sp500_*.py`.

El banco editorial se amplía de forma incremental y curada. Al 19/12/2026 contiene 134 entradas: 36 citas traducidas y 98 síntesis editoriales. La interfaz identifica explícitamente ambas clases: las traducciones se muestran entre comillas; las síntesis, sin comillas y como ideas editoriales no literales. Cada una enlaza a su documento primario y, cuando corresponde, a una sección o página localizable.

La bienvenida selecciona la entrada aleatoria antes de hacerse visible: no muestra un texto de respaldo ni permite acceder a la navegación lateral mientras está abierta. El banco distingue las traducciones textuales de las lecciones editoriales no literales y enlaza cada entrada con su fuente primaria. El contador junto al título se calcula directamente sobre el catálogo: al cambiar la página se presenta una idea que todavía no apareció en el ciclo local; una vez recorridas todas, el ciclo vuelve a empezar. El historial se guarda exclusivamente en el navegador; no se consulta la IP pública ni se envían identificadores a terceros. En GitHub Pages, el catálogo también se publica como `docs/buffett_citas.json`, con SHA-256 propio, y se descarga en paralelo con el payload financiero. Mientras llega, un SVG original combina anteojos y pulso de cotización en violeta y rosa; al resolver la fuente, se desvanece y deja visible la frase nítida.

### Criterio espacial transversal

- **Unidad base: 12 px (aprox. 3 mm)** para separar paneles, gráficos, tablas y controles; mantener la misma distancia en horizontal y vertical.
- Aplicar también **12 px de margen interior** en tarjetas y paneles. Las compactaciones responsive se limitan al espacio entre controles de un mismo grupo y no alteran la escala tipográfica de la información.
- Se admiten separaciones de 4 px solo entre elementos que formen un mismo grupo compacto (por ejemplo, etiqueta y valor); nunca usar 0 px entre módulos independientes.
- La grilla debe repartir el espacio según la función de cada módulo, sin sacrificar legibilidad; los ajustes por viewport pueden cambiar proporciones, pero no eliminar la separación base.
- Este criterio es obligatorio para toda pantalla nueva o modificación de layout en `actualizar.py`; el HTML de `docs/index.html` se regenera y no se edita manualmente.

La navegación sigue una regla común: las cinco vistas permanecen estables; el scroll no cambia de sección ni activa efectos. La metodología no tiene pestaña propia: cada vista incorpora un botón «?» en la esquina superior derecha con una ayuda contextual específica, de una sola pantalla y sin desplazamiento interno. La ayuda resume objetivo, interpretación, premisas, fuentes y fechas de la sección activa. Las secciones se abren mediante clic explícito en la navegación y reciben una transición breve y sutil. La preferencia del sistema por movimiento reducido se respeta.

En **Cartera**, el botón Igual asigna 34% a SPY, 33% a QQQ y 33% a BRK, la aproximación entera disponible a tercios. En **Comparativa**, la serie Igual (1/N) conserva su cálculo independiente sobre el universo de la comparativa.

El universo de referencia comprende las 48 cartas oficiales a accionistas de Berkshire de 1977–2024. Al 13/12/2026, el catálogo reúne 125 ideas: 89 lecciones editoriales (48 correspondientes a esas cartas y 41 complementarias) y 36 traducciones textuales. Las 14 incorporaciones más recientes se apoyan en cartas de Buffett Partnership reproducidas por Ivey Business School, una conferencia con preguntas y respuestas en University of Florida (1998) y el prefacio de Buffett publicado por la SEC en *A Plain English Handbook*. Estas fuentes conservan localizadores de página y enlaces directos al documento. Las lecciones editoriales nunca se muestran entre comillas ni como citas literales. La ampliación hacia 1.500 ideas es un objetivo de investigación, no una cuota: solo se agregan registros con fuente verificable y aporte conceptual distinto. El inventario y estado de las fuentes exploradas se mantiene en `data/buffett_fuentes_extra.json`.

La solapa Comparativa permite elegir el porcentaje de ajuste entre 0% y 90% en pasos de 10%. Con ajuste positivo, cuando el rango es demasiado corto para sostener una prueba fuera de muestra, Óptimo e Igual se calculan sobre toda la ventana elegida y se interpretan como resultados dentro de muestra. Con ajuste 0% no se calcula Óptimo porque no hay muestra de entrenamiento.

El óptimo maximiza el cociente entre rendimiento anual y volatilidad negativa anualizada, calculada sobre los retornos diarios inferiores a 0%. No utiliza BIL ni un rendimiento objetivo distinto de 0%. El Óptimo, la Cartera y la serie Igual tienen rebalanceo anual, descontando una fricción del 0,1815% sobre el volumen total transado; no se carga el costo inicial de conformación. La frecuencia es fija: se optimizan las ponderaciones, no la frecuencia de rebalanceo. Con ajuste mayor a 0%, las ponderaciones se calculan con un único corte cronológico configurable y se evalúan fuera de muestra; las métricas de la tabla corresponden al período de prueba. Con ajuste 0%, no se calcula Óptimo; la serie Igual utiliza toda la ventana seleccionada. La serie Igual (1/N) se evalúa sobre el mismo universo, período, rebalanceo y fricción. La búsqueda utiliza múltiples puntos de partida y refinamiento local; es una heurística y no garantiza el óptimo global matemático. El universo «Todos» usa ETF vigentes del catálogo, no incorpora fondos deslistados y tiene sesgo de supervivencia. La validación progresiva y los intervalos de confianza por remuestreo aún no están implementados.

El índice de retorno total se construye con `Close` ajustado por splits y distribuciones de Yahoo en fecha ex; no se usa `Adj Close` para luego volver a descontar dividendos. El modelo reinvierte el 65% de las distribuciones y deja intacta la apreciación del precio. El 35% de retención supuesta es un supuesto deliberado, no una tasa fiscal individual. Como referencia, el IRS establece una retención general del 30% sobre dividendos de fuente estadounidense pagados a no residentes, salvo una tasa menor por tratado ([IRS](https://www.irs.gov/individuals/international-taxpayers/federal-income-tax-withholding-and-reporting-on-other-kinds-of-us-source-income-paid-to-nonresident-aliens)). La tasa aplicable depende de la situación y documentación fiscal del inversor.

## Archivos
| Archivo | Uso |
|---|---|
| `actualizar.py` | Único programa (se edita solo acá) |
| `.github/workflows/actualizar.yml` | Actualización de datos al cierre |
| `.github/workflows/publicar.yml` | Publicación de interfaz desde caché |
| `.github/workflows/backfill-factset.yml` | Backfill histórico manual en tandas pequeñas; se detiene ante HTTP 429 |
| `data/sp500_forward_eps_full.csv` | Informes FactSet; precio y EPS forward, junto con campos trailing originales conservados para auditoría |
| `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md` | Regla visual, metodología, límites de cobertura y metadatos de auditoría |
| `docs/ganancias_sp500_auditoria.csv` | Exportación descargable con todas las observaciones de Ganancias, unidades explícitas y metadatos de auditoría |
| `data/sp500_dias_chequeados.csv` | Auditoría de fechas consultadas y estado del parser |
| `data/sp500_factset_backfill_checks.csv` y `data/sp500_factset_backfill_state.json` | Auditoría del backfill histórico, pendientes HTTP y cursor reanudable |
| `data/sp500_forward_pe_lseg.csv` | P/E forward mensual del S&P 500, LSEG/IBES publicado por la Reserva Federal |
| `data/sp500_forward_eps_lseg_1990_2026.csv` | EPS forward mensual derivado de precio/P/E Fed–LSEG/IBES (1990–2026), con tramo principal y control de solapamiento |
| `data/sp500_forward_eps_pre1990.csv` | EPS forward implícito mensual derivado de precio/P/G Fed (1988–1989) |
| `data/sp500_forward_eps_yardeni_1979_1989_samples.csv` | 36 muestras trimestrales Yardeni 1979–1987 y 8 controles 1988–1989; digitalización aproximada |
| `data/sp500_forward_eps_integrado.csv` | Histórico principal integrado con metadatos y controles de solapamiento |
| `data/sp500_shiller_earnings.csv` | Ganancias reportadas de cuatro trimestres, mensualizadas por Shiller y aplicadas con tres meses de rezago |
| `data/sp500_price_monthly.csv` | Índice mensual de precio S&P 500 (^GSPC), sin dividendos |
| `data/sp500_dividendos_shiller_1979_1992.csv` | Dividendos anualizados Shiller para reconstruir retorno total neto previo a SPY |
| `docs/index.html` | Shell visual publicado; se genera desde `actualizar.py` y no incluye el payload financiero |
| `docs/ultima_publicacion.json` y `.json.gz` | Payload canónico y copia gzip; ambas representan los mismos datos. Se verifica SHA-256 después de descomprimir; el JSON plano queda como fallback para navegadores sin `DecompressionStream` |

La compresión se genera en cada publicación desde el mismo payload validado. El ahorro efectivo de transferencia depende de GitHub Pages, CDN y caché.
| `docs/media/warren-buffett.webp` | Retrato de bienvenida; procedencia y licencia documentadas en `docs/media/README.md` |
| `docs/sounds/cash-register.mp3` | Sonido de bienvenida (CC0; origen y licencia en `docs/sounds/README.md`) |
| `data/buffett_citas.json` | Banco editorial de citas traducidas y lecciones no literales, vinculadas a las fuentes originales (1977–2026) |
| `data/buffett_pendientes.json` | Cobertura de las 48 cartas anuales, lotes integrados y años pendientes |

## Puesta en marcha (una sola vez)
Settings → Pages → *Deploy from a branch* → `main`, carpeta `/docs`. Settings → Actions → General → *Read and write permissions*. Luego Actions → *Actualizar cartera global* → **Run workflow**.


## Regla obligatoria para cambios de interfaz

Antes de implementar o publicar cualquier cambio funcional o visual de una pantalla, actualizar su sección correspondiente en `AYUDA_PANTALLAS` de `actualizar.py` y la documentación metodológica aplicable. La ayuda debe describir los controles, cálculos, fuentes y limitaciones que realmente estén publicados. La actualización de ayuda forma parte del mismo cambio y debe validarse junto con la pantalla.
