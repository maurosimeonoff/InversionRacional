# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias representa el histórico como un recorrido cronológico único por variable:
- Precio del S&P 500: blanco, valor nominal en puntos del índice.
- Ganancia futura a doce meses: rosa, valor nominal en dólares por unidad del índice.
- P/G futura: violeta, eje secundario lineal, valores y rótulos sin decimales.

Precio y ganancia futura se presentan en el eje principal con escala logarítmica fija. La trayectoria de P/G futura utiliza las observaciones principales disponibles desde enero de 1979, incluidas las 36 muestras trimestrales digitalizadas de Yardeni entre 1979 y 1987. Esas muestras se identifican internamente como aproximadas y no se incorporan al universo de percentiles.

Las medias, percentiles y mediana se calculan únicamente sobre la serie estadística mensual comparable FED/LSEG/FactSet, desde 1988, con prioridad de FactSet en los meses coincidentes. Las señales no se extienden visualmente a fechas anteriores a su cobertura estadística.

El titular presenta precio, ganancia futura y P/G futura sin decimales. Los ejes, señales y etiquetas de múltiplos también se redondean a enteros, sin modificar la precisión de los datos ni los cálculos internos. Las revisiones de ganancias futuras se muestran en porcentajes con un decimal y con la cantidad real de días calendario. El cursor unificado muestra la fecha una sola vez y los valores nominales de cada serie, sin repetirla en cada tooltip.

La curva de expectativas no se divide en trazas, leyendas, estilos o tooltips por proveedor. El selector de período no modifica las observaciones ni el método de cálculo. La proyección a doce meses se distingue con trazo punteado, sin añadir otra entrada de leyenda.

## Fuente de verdad

`actualizar.py` genera la interfaz y `data/sp500_forward_eps_integrado.csv` conserva el registro auditable. `docs/index.html` no se edita manualmente.