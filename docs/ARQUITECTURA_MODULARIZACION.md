# Arquitectura objetivo de `actualizar.py`

Estado: **diseño aprobado; migración pendiente de ejecución por etapas**.
Fecha: 23/12/2026.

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
- Crear el paquete y extraer primero utilidades puras (fechas, formatos y normalización).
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

- [x] Añadido un analizador AST + symtable con biblioteca estándar, sin dependencias nuevas.
- [x] El inventario registra SHA-256, extensión, símbolos, imports, dependencias entre ámbitos, lecturas/escrituras globales, accesos dinámicos, imports comodín, duplicados y llamadas ejecutadas al importar.
- [x] Añadidas pruebas con fixtures para distinguir variables locales/globales, detectar escrituras globales, accesos dinámicos, imports comodín, llamadas de nivel superior y definiciones duplicadas.
- [ ] Validar el analizador sobre el SHA integrado y revisar el artefacto JSON/Markdown de CI antes de definir fronteras definitivas entre módulos.
- [ ] Guardar la línea base funcional completa (unitarias, navegador, generación, actualización y publicación) antes de extraer código.

El inventario se produce en cada CI exitoso como artefacto de siete días, fuera del árbol publicado. No se versionan salidas generadas ni se altera el producto web.

## Tarea futura registrada

**Pendiente:** ejecutar la migración modular completa de `actualizar.py` siguiendo este documento. El diseño queda fijado aquí para que todo cambio posterior respete la arquitectura. La implementación debe comenzar cuando se integren los PRs abiertos que modifican `actualizar.py` y exista una base estable; no se debe superponer esta refactorización a esos cambios concurrentes.
