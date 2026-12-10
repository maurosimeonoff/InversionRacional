# Auditoría de duplicados del CSV bruto FactSet forward

## Corte auditado

Archivo: `data/sp500_forward_eps_full.csv`  
Corte: 09/12/2026.

- 509 filas brutas.
- 430 fechas únicas.
- 68 fechas con más de una fila.
- 79 filas excedentes por revisiones/versiones alternativas.
- En la mayoría de los grupos repetidos, los campos económicos coinciden y solo cambia la URL del PDF (base, A o B).
- Tres fechas presentan diferencias numéricas; dos afectan inputs principales y una solo una métrica auxiliar.

## Conflictos numéricos y resolución

| Fecha | Diferencia entre versiones | Resolución aplicada por el modelo |
|---|---|---|
| 18/01/2019 | Retorno objetivo 15.7% frente a 15.8%; precio, P/G y EPS forward idénticos. | Se conserva la revisión A por prioridad de sufijo. La diferencia no afecta precio, EPS ni P/G. |
| 23/04/2021 | PDF base: P/G 22.5 y EPS implícito 183.78. PDFs A/B: P/G 22.3 y EPS 185.43; precio 4,134.98 en las tres versiones. | A y B coinciden; se conserva B por ser la revisión de mayor prioridad. Cambia el EPS forward en USD 1.65 (aprox. 0.90%) respecto del PDF base. |
| 10/12/2021 | PDF base: precio 4,669.35 y EPS 221.30. PDF A: precio 4,667.45 y EPS 221.21; P/G 21.1 en ambos. | Se conserva A por prioridad de revisión. El precio 4,667.45 coincide con el cierre ^GSPC del 09/12/2021, último día hábil anterior al informe del 10/12/2021. |

El caso 18/01/2019 explica por qué una revisión de un mismo informe puede alterar un dato de retorno redondeado sin cambiar la curva forward. Los casos de abril y diciembre de 2021 sí modifican el EPS implícito o el precio de entrada; quedan registrados en este documento y no se corrigen borrando versiones.

## Regla técnica de selección

`procesar_datos_sp500()` calcula las señales de consistencia y completitud, asigna prioridad de revisión (`base=0`, `A=1`, `B=2`) y ordena por:
1. Fecha ascendente.
2. Consistencia, de mayor a menor.
3. Completitud de campos, de mayor a menor.
4. Revisión, de mayor a menor.

Después conserva una fila por fecha. La base bruta permanece intacta para auditoría; la serie principal integrada no duplica observaciones por revisiones del mismo informe.

## Verificación externa de precios de referencia

Los precios seleccionados de los informes con fecha viernes se contrastaron con el cierre del día hábil previo en Yahoo Finance:
- 22/04/2021: 4,134.98; informe 23/04/2021.
- 09/12/2021: 4,667.45; informe 10/12/2021.

Fuentes:
- [Yahoo Finance — S&P 500, histórico 2021](https://finance.yahoo.com/quote/%5EGSPC/history/?filter=history&frequency=1d&interval=1d&period1=1609459200&period2=1640908800).
- [FactSet Earnings Insight — informe 18/01/2019](https://advantage.factset.com/hubfs/Website/Resources%20Section/Research%20Desk/Earnings%20Insight/EarningsInsight_011819.pdf).
- URLs de todas las versiones A/B preservadas fila por fila en el CSV bruto.

## Límites

- No se borran duplicados del CSV bruto: las versiones PDF son evidencia de auditoría.
- No se cambia la prioridad A/B sin nueva evidencia documental.
- Los percentiles y series utilizan una sola observación FactSet por fecha después de la selección determinista.
