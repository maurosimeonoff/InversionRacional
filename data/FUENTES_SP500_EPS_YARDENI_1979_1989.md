# Yardeni — S&P 500 Operating EPS forward, muestras visuales 1979–1989

## Fuente y definición

- Yardeni Research, *Topical Study #85: Updated Charts*, 11/03/2022.
- Fuente: https://archive.yardeni.com/pub/ts85cc.pdf
- Figura 2, página 1: S&P 500 Operating Earnings per Share; consenso I/B/E/S; USD; frecuencia fuente mensual; escala ratio/logarítmica; eje aproximado USD 10–45.
- Se digitaliza la curva roja, “12-month forward”, definida como promedio ponderado por tiempo del consenso de analistas para Operating EPS del año corriente y del siguiente. Fuente subyacente: I/B/E/S por Refinitiv.

## Método y precisión

El archivo `data/sp500_forward_eps_yardeni_1979_1989_samples.csv` contiene 44 muestras trimestrales (enero/abril/julio/octubre) entre 1979 y 1989:
- 36 muestras objetivo en 1979–1987.
- 8 muestras de control de solapamiento en 1988–1989.

Lectura visual manual de la curva roja en cada punto trimestral. Valores redondeados a USD entero. Incertidumbre absoluta de trabajo **±USD 1.50 por acción** por muestra; es una tolerancia de digitalización estimada, no una banda estadística publicada por Yardeni. La curva fuente es mensual, pero este archivo solo almacena muestras trimestrales. No se interpolan meses intermedios. Tipo de dato: `aproximado_digitalizado`, nunca `tabular`.

## Cruce de escala con Fed, 1988–1989

Las ocho muestras trimestrales de 1988–1989 se comparan con el EPS implícito Fed/Powell o Fed/LSEG del mismo mes calendario (`precio / P/E forward`). La diferencia porcentual se guarda como control visual sin calibración.

Las definiciones no son idénticas:
- Yardeni: Operating EPS ponderado entre consenso del año corriente y el siguiente.
- Fed: EPS implícito de un P/E agregado forward a 12 meses sobre consenso IBES.

No se fuerza un factor de empalme. La diferencia puede reflejar base contable, proveedor, fecha y lectura gráfica, entre otros.

## Control independiente de base contable

Cambridge Associates, *S&P 500 Earnings: Gazing Across the Abyss* (junio 2009), Table C, página 11, presenta datos anuales 1984–2010 de EPS as-reported y Operating EPS realizados, basados en Ned Davis Research y Standard & Poor's:
https://publishedresearch.cambridgeassociates.com/wp-content/uploads/2014/12/SP-500-Earnings-Gazing-Across-the-Abyss-June-2009.pdf

Se usa únicamente para confirmar que reported y operating son bases distintas y como control del orden de magnitud de ganancias realizadas. No es una serie forward, por lo que no se usa para ajustar ni completar las estimaciones Yardeni. Yardeni Figure 7, página 4, ofrece otro control de continuidad visual para 1979–1989, pero es del mismo proveedor.

## Uso y límites

- Representar el tramo con marcadores trimestrales y banda ±USD 1.50.
- No dibujar una línea mensual interpolada que oculte la ausencia de observaciones intermedias.
- No empalmar automáticamente con Fed/LSEG: preservar origen, definición y calidad.
- No rotular Yardeni Operating EPS como GAAP EPS.
- Este archivo no modifica las series Fed/LSEG ni FactSet ni se integra todavía al CSV principal.
