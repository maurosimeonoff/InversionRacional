# Inversión Racional: Cartera global y ganancias del S&P 500

Tablero interactivo que descompone una cartera repartida entre SPY, QQQ y Berkshire Hathaway en las empresas que contiene (sin doble conteo, con el efectivo y el residual de mercado de BRK identificados), la compara con SPY, QQQ y BRK-A, e incorpora la pestaña **S&P 500 → Ganancias** con valuación forward y proyecciones de FactSet.

**Tablero actualizado:** https://maurosimeonoff.github.io/InversionRacional/

## Cómo funciona
Hay dos procesos independientes de GitHub Actions:

- **Actualizar datos:** ejecuta `actualizar.py --refresh` todos los días a las 18:30 (Buenos Aires), después del cierre de EE. UU. Consulta FactSet a diario; sus informes suelen publicarse semanalmente, por lo que un chequeo sin informe conserva la última observación válida. Hay un segundo intento a las 20:30. Se registra la hora real de cada ejecución; si falla el segundo intento programado, el error queda registrado en los registros de GitHub Actions. Los errores de FactSet se muestran en la pestaña sin borrar el histórico disponible.
- **Publicar interfaz:** al cambiar el código, los datos fuente o las pruebas, corre las pruebas unitarias y 4 pruebas rápidas de navegador (la suite completa se lanza a mano con *Run workflow* → `completa`) y regenera `docs/index.html` con el último caché validado, sin consultar a los proveedores de datos. Así los cambios visuales y de cálculo pueden publicarse aunque una fuente externa esté temporalmente caída.

<a id="metodologia-y-criterios-de-calculo"></a>

## Narrativa: noticias, cobertura y persistencia

**Narrativa** integra en una sola pantalla las noticias recientes y la persistencia de los temas de mercado. El corte usa una ventana móvil de **24 horas**, con hasta ocho temas ordenados por calor editorial. El ranking está diseñado para entrar completo en una pantalla sin desplazamiento vertical: cada fila resume el tema, la conclusión, los medios, su persistencia y su actualidad. Al seleccionar una fila, las fuentes y enlaces se abren en un panel superpuesto que no altera la altura del tablero. No compara titulares con movimientos de precios: la cantidad de cobertura no demuestra impacto ni causalidad.

La captura corre en un workflow independiente a las **09:00 y 18:00 de Buenos Aires**. Consulta doce canales de once grupos editoriales: Reuters, Associated Press, Bloomberg, WSJ, MarketWatch, Financial Times, Nasdaq, CNBC, BBC, Investing.com, The New York Times y la Reserva Federal. WSJ y MarketWatch pertenecen al mismo grupo (Dow Jones) y cuentan como una sola voz. Reuters y AP se identifican por el dominio del editor informado en el RSS de Google News, no por la URL intermediaria.

Para cada corte se intenta leer el cuerpo público de hasta 60 notas en paralelo, con un límite de tiempo y sin eludir bloqueos ni muros de pago. Si el cuerpo no está disponible se utiliza la bajada RSS; en último término, el titular. La pantalla identifica la calidad de lectura: **C** = cuerpo accesible, **B** = bajada RSS, **T** = titular. La conclusión breve prioriza el texto abierto y se traduce mediante MarianMT local; no se usan API keys, tokens ni servicios pagos.

La agrupación combina títulos y texto accesible con embeddings multilingües locales. Los titulares casi idénticos se deduplican para que las republicaciones no inflen la cobertura; WSJ y MarketWatch cuentan como una voz. El puntaje de calor pondera cobertura independiente, presencia reciente y frescura. Las barras muestran los últimos siete días; el histórico móvil de hasta 30 días sirve únicamente para identificar persistencia. No se presenta una comparación con precios porque esa relación no establece causalidad y agrega ruido a la lectura editorial.

Los cuerpos y las bajadas se utilizan en memoria durante el procesamiento y **nunca se guardan ni publican**. El archivo público `docs/narrativa.json` contiene únicamente conclusiones breves, nombres de medios, metadatos C/B/T y enlaces a las notas originales.
## Metodología y criterios de cálculo

La interfaz resume modelos retrospectivos y datos observados; no proyecta rendimientos garantizados ni sustituye una decisión de inversión.

- **Cartera:** combina SPY, QQQ y BRK mediante exposición *look-through*. Las tenencias públicas de Berkshire se identifican por separado para evitar doble conteo; efectivo y residual de mercado no se presentan como negocios privados valuados.
- **Retorno total:** para SPY y QQQ se toma el cierre ajustado por splits y se reinvierte el 65% de las distribuciones registradas en fecha ex. El 35% restante es un supuesto del modelo, no una tasa fiscal individual. La apreciación del precio no se reduce por esa retención. No se suma dos veces el dividendo usando simultáneamente precio ajustado y distribuciones.
- **Comparativa:** el Óptimo maximiza rendimiento anual dividido por volatilidad negativa anualizada; es long-only, rebalancea anualmente y descuenta una fricción de 0,1815% sobre el volumen transado. No se carga el costo inicial de conformación. El porcentaje de ajuste separa entrenamiento y prueba; con 0% se desactiva la optimización. La búsqueda heurística no garantiza el óptimo global y el universo de ETF vigentes tiene sesgo de supervivencia.
- **Ganancias del S&P 500:** se muestra precio, EPS esperado a doce meses y P/G forward. Para FactSet, el EPS forward se deriva del precio del índice y el P/G forward del mismo informe; no es EPS GAAP publicado directamente. El índice de precio no incluye reinversión de dividendos. La continuidad visual no interpola ni agrega observaciones.
- **Integridad:** los datos se conservan con fecha efectiva, fuente, definición, frecuencia, calidad y rol de auditoría. Ante una fuente inválida se conserva el último conjunto validado; publicar una interfaz no adelanta la fecha de los datos.

Fuentes, criterios de integración y controles específicos se documentan en los archivos enlazados en [Archivos históricos y calidad de datos](#archivos-históricos-y-calidad-de-datos), en particular `data/FUENTES_SP500_FORWARD_INTEGRADO.md`, `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md` y los archivos por proveedor.

La fecha de los datos corresponde al último proceso de actualización exitoso; publicar una nueva interfaz no la adelanta. El gráfico activo de `Ganancias` es estrictamente forward-only: compara el índice de precio S&P 500, el EPS de consenso previsto a doce meses y el P/G futura EPS (precio dividido por EPS forward), con proyecciones de precio y EPS cuando FactSet publica un objetivo vigente. No incorpora EPS realizado/TTM, P/E trailing ni múltiplos ex post. Para FactSet, el EPS forward se calcula con el precio del índice y el P/E forward del mismo informe; es una medida implícita del consenso, no EPS GAAP publicado directamente.

La solapa **Ganancias** consume una base histórica integrada y auditable, generada por `actualizar.py` en `data/sp500_forward_eps_integrado.csv`. Conserva observaciones, fecha efectiva, proveedor, definición, frecuencia, calidad, tipo de dato, URL y rol (principal o control). De cara al usuario, el gráfico presenta una sola trayectoria cronológica continua por variable, sin separar trazas, leyendas, estilos o tooltips por proveedor. La unión de observaciones originales es exclusivamente visual: no agrega datos ni supone equivalencia entre definiciones.

- **Yardeni, 1979–1987:** 36 muestras trimestrales de ganancia operativa esperada a doce meses, digitalizadas de la Figura 2 de *Topical Study #85*. Valores aproximados, redondeados a USD entero, con incertidumbre estimada de trabajo ±USD 1.50. Los ocho puntos de 1988–1989 quedan como controles, sin duplicar FED.
- **FED/LSEG-I/B/E/S, 1988–mayo de 2017:** 353 observaciones mensuales tabulares; ganancia esperada derivada como precio mensual dividido por P/G forward.
- **FactSet, desde junio de 2017:** la actualización diaria incorpora el último informe disponible. El rastreo histórico hasta 01/01/2007 se ejecuta por separado y solo de forma manual mediante `.github/workflows/backfill-factset.yml`; no se activa desde el workflow diario. El último barrido auditado (09/12/2026) registró 11.436 candidatos: 11.127 HTTP 429, 304 HTTP 404 y 5 PDF con HTTP 200 sin campos forward reconocibles; no incorporó ningún PDF histórico válido. El estado correcto es `calendar_sweep_complete=true`, `complete=false`, con 11.127 errores pendientes: el calendario fue recorrido, pero la cobertura documental no está completa. Las tandas manuales tienen 3 días por defecto (máximo configurable 10), consultan base/A/B secuencialmente y se detienen ante el primer HTTP 429. Los errores transitorios respetan un cooldown de 18 horas; no se reintentan automáticamente a diario. Los HTTP 429 no se consideran informes inexistentes.
- **Controles de empalme:** 113 meses de solapamiento FED/LSEG–FactSet, conservados como controles y no duplicados en la curva principal.
- **Precio:** `data/sp500_price_monthly.csv` aporta cierres mensuales de ^GSPC desde enero de 1979; desde el primer informe FactSet se usan sus precios y fechas efectivas.
- **Percentil histórico:** una observación mensual de P/G FED/LSEG desde 1988; FactSet reemplaza FED/LSEG cuando ambos tienen datos en el mismo mes. Yardeni queda fuera por su definición operativa aproximada.
- **FED, no SEC:** los datos pre-FactSet provienen de las tablas de la Reserva Federal basadas en estimaciones LSEG/I/B/E/S. No se confunden con ganancias realizadas de SEC EDGAR.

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

La bienvenida selecciona la entrada aleatoria antes de hacerse visible: no muestra un texto de respaldo ni permite acceder a la navegación lateral mientras está abierta. El banco distingue las traducciones textuales de las lecciones editoriales no literales y enlaza cada entrada con su fuente primaria. El contador junto al título se calcula directamente sobre el catálogo: al cambiar la página se presenta una idea que todavía no apareció en el ciclo local; una vez recorridas todas, el ciclo vuelve a empezar.

La navegación sigue una regla común: las cinco vistas permanecen estables; el scroll no cambia de sección ni activa efectos. La metodología no tiene pestaña propia: cada vista incorpora un botón «?» en la esquina superior derecha con una ayuda contextual específica, de una sola pantalla y sin desplazamiento interno. La ayuda resume objetivo, interpretación, premisas, fuentes y fechas de la sección activa. Las secciones se abren mediante clic explícito en la navegación y reciben una transición breve y sutil. La preferencia del sistema por movimiento reducido se respeta.

En **Cartera**, el botón Igual asigna 34% a SPY, 33% a QQQ y 33% a BRK, la aproximación entera disponible a tercios. En **Comparativa**, la serie Igual (1/N) conserva su cálculo independiente sobre el universo de la comparativa.

El universo de referencia comprende las 48 cartas oficiales a accionistas de 1977–2024. Al 08/12/2026, el catálogo reúne 111 ideas: 48 lecciones editoriales (una por carta), 36 traducciones textuales y 27 lecciones adicionales basadas en reuniones anuales y preguntas y respuestas de CNBC, entrevistas, artículos de Fortune y The New York Times, y el ensayo de Buffett publicado por Columbia Business School. Las entradas adicionales amplían los temas y formatos sin duplicar textos; todas enlazan a su fuente primaria. Las lecciones editoriales nunca se muestran entre comillas ni como citas literales.

La solapa Comparativa permite elegir el porcentaje de ajuste entre 0% y 90% en pasos de 10%. Con 0% se desactiva la optimización y se muestra la historia completa disponible; los demás porcentajes separan el tramo de ajuste del período de prueba.

El óptimo maximiza el cociente entre rendimiento anual y volatilidad negativa anualizada, calculada sobre los retornos diarios inferiores a 0%. No utiliza BIL ni un rendimiento objetivo distinto de 0%. El Óptimo, la Cartera y la serie Igual tienen rebalanceo anual, descontando una fricción del 0,1815% sobre el volumen total transado; no se carga el costo inicial de conformación. La frecuencia es fija: se optimizan las ponderaciones, no la frecuencia de rebalanceo. Con ajuste mayor a 0%, las ponderaciones se calculan con un único corte cronológico configurable y se evalúan fuera de muestra; las métricas de la tabla corresponden al período de prueba. Con ajuste 0%, se utiliza toda la historia disponible. La serie Igual (1/N) se evalúa sobre el mismo universo, período, rebalanceo y fricción. La búsqueda utiliza múltiples puntos de partida y refinamiento local; es una heurística y no garantiza el óptimo global matemático. El universo «Todos» usa ETF vigentes del catálogo, no incorpora fondos deslistados y tiene sesgo de supervivencia. La validación progresiva y los intervalos de confianza por remuestreo aún no están implementados.

El índice de retorno total se construye con `Close` ajustado por splits y distribuciones de Yahoo en fecha ex; no se usa `Adj Close` para luego volver a descontar dividendos. El modelo reinvierte el 65% de las distribuciones y deja intacta la apreciación del precio. El 35% de retención supuesta es un supuesto deliberado, no una tasa fiscal individual. Como referencia, el IRS establece una retención general del 30% sobre dividendos de fuente estadounidense pagados a no residentes, salvo una tasa menor por tratado ([IRS](https://www.irs.gov/individuals/international-taxpayers/federal-income-tax-withholding-and-reporting-on-other-kinds-of-us-source-income-paid-to-nonresident-aliens)). La tasa aplicable depende de la situación y documentación fiscal del inversor.

## Archivos
| Archivo | Uso |
|---|---|
| `actualizar.py` | Único programa (se edita solo acá) |
| `.github/workflows/actualizar.yml` | Actualización de datos al cierre |
| `.github/workflows/publicar.yml` | Publicación de interfaz desde caché |
| `.github/workflows/backfill-factset.yml` | Backfill histórico manual en tandas pequeñas; se detiene ante HTTP 429 |
| `data/sp500_forward_eps_full.csv` | Informes FactSet; la pantalla usa solo precio, EPS forward y P/E forward. Las columnas trailing heredadas no se utilizan |
| `data/PRESENTACION_Y_AUDITORIA_GANANCIAS.md` | Regla visual continua y metadatos obligatorios de auditoría |
| `docs/ganancias_sp500_auditoria.csv` | Exportación descargable con todas las observaciones de Ganancias, unidades explícitas y metadatos de auditoría |
| `data/sp500_dias_chequeados.csv` | Auditoría de fechas consultadas y estado del parser |
| `data/sp500_factset_backfill_checks.csv` y `data/sp500_factset_backfill_state.json` | Auditoría del backfill histórico, pendientes HTTP y cursor reanudable |
| `data/sp500_forward_pe_lseg.csv` | P/E forward mensual del S&P 500, LSEG/IBES publicado por la Reserva Federal |
| `data/sp500_forward_eps_lseg_1990_2026.csv` | EPS forward mensual derivado de precio/P/E Fed–LSEG/IBES (1990–2026), con tramo principal y control de solapamiento |
| `data/sp500_forward_eps_pre1990.csv` | EPS forward implícito mensual derivado de precio/P/G Fed (1988–1989) |
| `data/sp500_forward_eps_yardeni_1979_1989_samples.csv` | 36 muestras trimestrales Yardeni 1979–1987 y 8 controles 1988–1989; digitalización aproximada |
| `data/sp500_forward_eps_integrado.csv` | Histórico principal integrado con metadatos y controles de solapamiento |
| `data/sp500_price_monthly.csv` | Índice mensual de precio S&P 500 (^GSPC), sin dividendos |
| `docs/index.html` | Shell visual publicado (se genera solo; 317.543 bytes; gzip nivel 9 estimado localmente: 77.824 bytes) |
| `docs/ultima_publicacion.json` | Payload canónico versionado (8.386.514 bytes; gzip nivel 9 estimado localmente: 2.147.121 bytes); URL con SHA-256, carga verificada y compartida por Pages y el generador |

> Los tamaños gzip son estimaciones locales con compresión nivel 9. No equivalen a los bytes realmente transferidos por GitHub Pages, que dependen de compresión HTTP, cabeceras, CDN y caché.
| `docs/media/warren-buffett.webp` | Retrato de bienvenida; procedencia y licencia documentadas en `docs/media/README.md` |
| `docs/sounds/cash-register.mp3` | Sonido de bienvenida (CC0; origen y licencia en `docs/sounds/README.md`) |
| `data/buffett_citas.json` | Banco editorial de citas traducidas y lecciones no literales, vinculadas a las fuentes originales (1977–2026) |
| `data/buffett_pendientes.json` | Cobertura de las 48 cartas anuales, lotes integrados y años pendientes |

## Puesta en marcha (una sola vez)
Settings → Pages → *Deploy from a branch* → `main`, carpeta `/docs`. Settings → Actions → General → *Read and write permissions*. Luego Actions → *Actualizar cartera global* → **Run workflow**.
