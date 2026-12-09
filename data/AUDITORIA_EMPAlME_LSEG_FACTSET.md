# Auditoría de solapamiento mensual FactSet vs. Fed/LSEG — junio 2017 a octubre 2026

## Regla de emparejamiento

- Se toma el último informe FactSet disponible dentro de cada mes calendario.
- Se compara con el P/E forward agregado Fed/LSEG de ese mismo mes, reportado a fin de mes.
- El emparejamiento es mensual, no una igualdad de fecha efectiva. La columna `dias_hasta_cierre_mes` mide el intervalo entre la fecha del PDF FactSet y el último día calendario del mes.
- El intervalo máximo observado es **27 días**. Por eso este contraste es mensual y aproximado en tiempo, no una comparación simultánea.
- Universo: 113 meses completos, junio de 2017 a octubre de 2026.

## Resultados

- Mediana de `P/E_LSEG / P/E_FactSet`: **1.0070**.
- Mediana de los primeros 12 meses: **1.0071**.
- Mínimo: **0.8980**.
- Máximo: **1.1241**.
- Desvío estándar muestral: **2.85%**.
- Mediana de `EPS_LSEG / EPS_FactSet` con un mismo precio mensual: **0.9930**.

La relación es inversa por identidad algebraica:

`EPS = precio / P/E`

Por tanto:

`EPS_LSEG / EPS_FactSet = P/E_FactSet / P/E_LSEG`

No aplicar el factor del P/E en el mismo sentido al EPS. Si se usa `P/E_LSEG / P/E_FactSet` para normalizar P/E LSEG hacia FactSet, el factor de EPS es su inverso.

## Interpretación y límites

Los resultados reproducen los parámetros de empalme previamente documentados en #50. No demuestran equivalencia de definiciones ni ausencia de sesgo temporal. FactSet aporta PDFs semanales/bi-semanales y LSEG/Fed una observación mensual de cierre; usar el último PDF del mes es una regla explícita, pero puede producir diferencias por fecha, redondeo, consenso y proveedor.

El archivo de auditoría conserva fecha FactSet, desfase al cierre de mes, P/E de ambos proveedores, factores en ambos sentidos y URL del informe FactSet. Los 113 meses se usan como control de solapamiento, no como reemplazo de la frecuencia nativa de FactSet.
