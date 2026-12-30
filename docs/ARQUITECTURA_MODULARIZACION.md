# Arquitectura objetivo de `actualizar.py`

Estado: **diseño aprobado; migración pendiente de ejecución por etapas**.
Fecha: 29/12/2026.

## Objetivo

Reducir el costo de lectura y mantenimiento del código, aislar responsabilidades y permitir que futuras modificaciones se hagan sobre archivos pequeños y localizables. La aplicación debe seguir publicándose como un sitio web estático en GitHub Pages.

## Decisiones obligatorias

1. **La web publicada es el producto.** No se requiere compatibilidad de ejecución con Google Colab ni conservar el mecanismo de descarga/ejecución del script desde el notebook.
2. **No editar `docs/index.html` manualmente.** Se genera desde el código fuente y los datos validados mediante los workflows existentes.
3. **Separación real por módulos Python**, con imports explícitos y dependencias unidireccionales. No mantener un archivo monolítico oculto detrás de `exec()`, `globals()` o `import *`: eso no reduce el costo de lectura ni mejora la trazabilidad.
4. `actualizar.py` queda como **punto de entrada/orquestador delgado**: carga configuración, invoca el proceso principal y conserva el contrato de ejecución que usa GitHub Actions.
5. No cambiar cálculos financieros, fuentes, reglas de conciliación, formatos publicados ni comportamiento visual como parte de una extracción mecánica. Cada cambio funcional debe ser independiente y tener sus propias pruebas.
6. Mantener la generación determinista y la publicación reproducible. No introducir servicios, bases de datos ni infraestructura paga.

## Estructura propuesta

La estructura es una guía por responsabilidad; durante el inventario se ajustarán nombres y límites según las dependencias reales, sin forzar una partición artificial.

```text
actualizar.py                  # Entry point: configuración y orquestación
inversion_racional/
    __init__.py
    config.py                  # Configuración, constantes y parámetros
    comunes/
        __init__.py
        fechas.py              # Fechas, calendarios y normalización temporal
        formatos.py            # Formateo numérico, HTML seguro y utilidades
        cache.py               # Lectura/escritura y validación de cachés
    fuentes/
        __init__.py
        spy.py                 # Fuentes y procesamiento State Street / SPY
        qqq.py                 # Fuentes y procesamiento Invesco / QQQ
        berkshire.py           # Fuentes oficiales, 13F, Japón y balance BRK
        mercado.py             # Precios, tasas, índices y series externas
    modelos/
        __init__.py
        cartera.py             # Composición, look-through y ponderaciones
        comparativa.py         # Simulación y métricas de Comparativa
        ganancias.py          # EPS, FactSet, brecha e históricos
        volatilidad.py         # VIX y estadísticas asociadas
    presentacion/
        __init__.py
        estilos.py             # CSS
        componentes.py         # HTML y componentes reutilizables
        pantallas.py           # Composición de pantallas y JavaScript
    publicacion.py             # Ensamble final, artefactos y escritura en docs/
tests/
    ...                        # Pruebas unitarias y de navegador por dominio
```

Los nombres finales pueden variar si el inventario demuestra límites más adecuados. No crear módulos vacíos ni dividir únicamente por cantidad de líneas.

## Reglas de dependencias

- `config` y `comunes` no importan módulos de dominio.
- `fuentes` depende de `config` y `comunes`, nunca de presentación.
- `modelos` consume contratos/datos de `fuentes`; no descarga ni publica por su cuenta.
- `presentacion` recibe modelos/datos ya preparados; no consulta proveedores externos ni escribe archivos.
- `publicacion` coordina fuentes, modelos y presentación, valida los artefactos y escribe el resultado.
- `actualizar.py` solo configura y llama a `publicacion.principal()`.
- Evitar ciclos de importación. Si dos dominios comparten una regla, moverla a `comunes` o definir un contrato explícito.
- Las dependencias externas se mantienen declaradas en los archivos de requisitos existentes; no agregar librerías para resolver problemas de organización del código.

## Plan de migración

### Etapa 1 — inventario y línea base
- Construir un mapa AST de funciones, clases, constantes, imports y referencias entre símbolos.
- Identificar variables globales implícitas y efectos secundarios de importación.
- Clasificar cada símbolo por dominio y registrar dependencias cruzadas.
- Ejecutar y guardar la línea base de pruebas unitarias, generación, smoke/browser y publicación.
- Identificar pruebas que inspeccionan texto fuente; convertirlas gradualmente en pruebas de comportamiento o apuntarlas al módulo responsable.

### Etapa 2 — extracción de bajo riesgo
- Crear el paquete y extraer primero utilidades puras (fechas, formatos y normalización). Las extracciones `iso()`, `dmy()` y `fmt_mil_millones()` ya están integradas; el inventario no identificó otros formateadores Python activos reutilizables. Las normalizaciones restantes se extraen cuando tengan consumidores y límites puros claros.
- Convertir dependencias globales en parámetros, objetos de configuración o imports explícitos.
- Mantener el comportamiento y comparar artefactos antes/después.
- Extraer después caché y adaptadores de fuentes, uno por PR cuando sea posible.

### Etapa 3 — dominios y presentación
- Separar modelos de SPY, QQQ, BRK, Comparativa, Ganancias y Volatilidad.
- Separar CSS/HTML/JavaScript de la lógica de adquisición y cálculo.
- Mantener los identificadores, contratos de datos y comportamiento de la web salvo cambios expresamente solicitados.
- Eliminar código duplicado solo con pruebas que demuestren equivalencia.

### Etapa 4 — orquestación y cierre
- Reducir `actualizar.py` a un entry point pequeño.
- Actualizar workflows, pruebas, documentación y cualquier referencia al script anterior.
- Confirmar que GitHub Actions genera los mismos artefactos esperados y que Pages publica correctamente.
- Comprobar la URL publicada, navegación, gráficos y datos.
- Retirar compatibilidad y rutas antiguas que ya no tengan consumidores.

## Criterios de aceptación

- Ningún módulo de dominio supera un tamaño que vuelva a recrear el monolito; priorizar cohesión y dependencias sobre un límite rígido de líneas.
- No hay `exec()`, `globals()` compartidos ni imports comodín como mecanismo de composición entre módulos.
- No hay ciclos de importación ni efectos de red al importar módulos.
- Pruebas unitarias y de navegador pasan; los artefactos generados son consistentes con la línea base, salvo diferencias intencionales documentadas.
- Workflows de actualización y publicación finalizan correctamente.
- La URL de GitHub Pages refleja la versión validada.
- `PENDIENTES.md` solo marca la migración como terminada después de verificar código, pruebas, Actions y sitio publicado.

## Restricciones operativas durante la migración

- No trabajar simultáneamente sobre `actualizar.py` desde ramas independientes sin integrar o rebasar los cambios previos.
- Antes de cada etapa, revisar PRs abiertos y el SHA de `main`; no basarse en una copia vieja del archivo.
- PRs pequeños, con una responsabilidad y pruebas focalizadas. No combinar una refactorización estructural con cambios funcionales.
- Si falla CI, leer el log y corregir la causa; nunca cerrar una tarea solo porque se creó un commit o PR.
- No editar manualmente archivos generados en `docs/`.

## Estado de ejecución

### Etapa 1 — inventario y línea base

- [x] Analizador AST + symtable con biblioteca estándar, sin dependencias nuevas.
- [x] Inventario con SHA-256, símbolos, imports, dependencias, ámbitos, globales, accesos dinámicos, imports comodín, duplicados y llamadas de nivel superior.
- [x] Validado el artefacto JSON/Markdown del CI #2321 sobre el código de `main`: 13.835 líneas, 270 símbolos superiores, 41 imports, 4 accesos dinámicos y 30 llamadas de nivel superior. SHA-256 del análisis: `2bdeb8178553e9c60210010aa97ec30a1753b47c7d7002316ea72de461f95689`.
- [x] Línea base funcional: 288 pruebas unitarias, generación del sitio y 21 pruebas de navegador smoke exitosas; navegador completo omitido por no ser un cambio de layout. Actualización productiva #213 y publicación Pages #2321 exitosas. El hash SHA-256 del payload coincide con el indicado en el HTML generado.

El inventario se produce en cada CI exitoso como artefacto de siete días, fuera del árbol publicado. No se versionan salidas generadas ni se altera el producto web.

### Etapa 2 — extracción de bajo riesgo

- [x] Extraer `iso()` a `inversion_racional/comunes/fechas.py`, creando el paquete interno con import explícito y cuatro pruebas focalizadas. PR #152 integrado en `818ebce`; CI PR #2322 y CI post-merge #2323 exitosos; Pages #2727 y #2728 exitosos.
- [x] Extraer `dmy()` junto a `iso()` en `inversion_racional/comunes/fechas.py`; su salida visible es `dd/mm/aaaa`, `s/d` para ausentes y `ValueError` ante fechas inválidas. La extracción y el formato homogéneo están integrados en `main` y cubiertos por `tests/test_fechas.py`.
- [x] Extraer `fmt_mil_millones()` a `inversion_racional/comunes/formatos.py`; conserva exactamente el formato previo y sus cuatro consumidores BRK. `tests/test_formatos.py` cubre importes positivos, negativos, cero y separadores de miles.

## Tarea futura registrada

La migración completa sigue pendiente. `iso()` y `dmy()` están en `inversion_racional/comunes/fechas.py`, y `fmt_mil_millones()` en `inversion_racional/comunes/formatos.py`. `fmt_variacion()` permanece sin extraer porque no tiene consumidores. La siguiente extracción debe partir del inventario de dependencias y elegir una utilidad pura aún integrada en `actualizar.py`; `actualizar.py` debe terminar como orquestador delgado, sin módulos vacíos ni cambios funcionales mezclados.
