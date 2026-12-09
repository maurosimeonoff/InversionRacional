# Auditoría de solapamiento mensual FactSet vs. Fed/LSEG — junio 2017 a octubre 2026

## Regla de emparejamiento

- Se toma el último informe FactSet disponible dentro de cada mes calendario.
- Se compara con el P/E forward agregado Fed/LSEG de ese mismo mes, reportado a fin de mes.
- El emparejamiento es mensual, no una igualdad de fecha efectiva. La fecha FactSet se conserva para que el desfase sea visible.
- Se construyó un universo de 113 meses completos, junio de 2017 a octubre de 2026, con precio mensual ^GSPC compartido para calcular el sentido del factor de EPS.

## Resultados

- Mediana de `P/E_LSEG / P/E_FactSet`: 1.0070.
- Mediana de los primeros 12 meses: 1.0071.
- Mínimo: 0.8980.
- Máximo: 1.1241.
- Desvío estándar muestral: 2.85%.
- Mediana de `EPS_LSEG / EPS_FactSet` con el mismo precio mensual: 0.9930.

La relación es inversa por identidad algebraica:

`EPS = precio / P/E`

Por tanto:

`EPS_LSEG / EPS_FactSet = P/E_FactSet / P/E_LSEG`

No aplicar el factor del P/E en el mismo sentido al EPS. Si se usa `P/E_LSEG / P/E_FactSet` para normalizar P/E LSEG hacia FactSet, el factor de EPS es su inverso.

## Interpretación y límites

El resultado reproduce la comparación previa documentada en #50 (mediana aproximadamente 1.0070, primeros doce meses aproximadamente 1.0071, extremos 0.8980–1.1241 y desvío muestral alrededor de 2.85%). No demuestra equivalencia de definiciones ni ausencia de sesgo temporal. FactSet aporta PDFs semanales/bi-semanales y LSEG/Fed una observación mensual de cierre; usar el último PDF del mes es una regla explícita, pero puede producir diferencias por fecha, redondeo, consenso y proveedor.

El archivo de auditoría conserva fecha FactSet, P/E de ambos proveedores, precio mensual común, factores en ambos sentidos y URL del informe FactSet. Los 113 meses se usan como control de solapamiento, no como reemplazo de la frecuencia nativa de FactSet.
