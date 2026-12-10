# Presentación continua y auditoría interna de Ganancias

## Regla de presentación

La pantalla Ganancias representa el histórico como un recorrido cronológico único por variable:
- Precio del S&P 500: blanco, índice base 100.
- Ganancia esperada a 12 meses: rosa, índice base 100.
- P/G futura EPS: violeta, eje derecho y un decimal.

La curva de expectativas no se divide en trazas, leyendas, estilos o tooltips por proveedor. El selector de período y la escala del gráfico no modifican las observaciones ni el método de cálculo. La proyección a doce meses se distingue con trazo punteado, sin añadir otra entrada de leyenda.

## Registro interno obligatorio

La presentación unificada no implica homogeneidad metodológica. Cada fila de `data/sp500_forward_eps_integrado.csv` conserva:
- `fuente`: procedencia documental.
- `definicion`: definición económica reportada o reconstruida.
- `frecuencia`: frecuencia y convención temporal.
- `calidad`: tabular, derivado o aproximado y sus límites.
- `tipo_dato`: clasificación del dato.
- `rol`: principal o control de solapamiento.
- `url`: documento o ubicación primaria de respaldo.

Las filas de control se mantienen para auditoría y no se incorporan como observaciones principales al gráfico. Los metadatos no se eliminan ni se calibran al unificar la capa visual.

## Exportación auditable

`docs/ganancias_sp500_auditoria.csv` se regenera desde el histórico canónico en cada build. Incluye todas las observaciones, también las filas con `rol=control_solapamiento`, sin incorporarlas a las curvas o estadísticas principales.

El archivo identifica explícitamente las unidades de precio del índice, ganancia esperada a doce meses y P/G futura. Conserva fecha, fuente, definición, frecuencia, calidad, tipo de dato, rol y URL documental. Se publica en UTF-8 con BOM y delimitador `;` para facilitar su apertura en Excel con configuración regional española.

La exportación no modifica la presentación continua ni incorpora selectores por proveedor. El CSV canónico de `data/` sigue siendo la fuente de verdad; el archivo en `docs/` es una vista descargable para auditoría.

## Continuidad y cálculos

Las líneas conectan cronológicamente los registros principales disponibles. La unión es exclusivamente visual: no agrega filas al CSV, no rellena períodos ausentes ni interviene en percentiles, regresiones, variaciones o cualquier estadística. Las muestras digitales conservan su frecuencia original; no se convierten en observaciones mensuales.

## Fuente de verdad

`actualizar.py` genera la interfaz y `data/sp500_forward_eps_integrado.csv` conserva el registro auditable. `docs/index.html` no se edita manualmente.