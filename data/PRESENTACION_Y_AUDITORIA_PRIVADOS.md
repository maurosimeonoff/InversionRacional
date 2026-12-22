# Privados: auditoría de enlaces y fuente oficial

## Fuente de verdad
La lista se obtiene del directorio oficial de Berkshire Hathaway:
https://www.berkshirehathaway.com/subs/sublinks.html

No se deben reemplazar destinos por búsquedas genéricas, directorios comerciales ni dominios inferidos. El scraper valida que la respuesta corresponda al directorio esperado y que el documento HTML esté completo. Los enlaces se canonizan a HTTPS cuando corresponde.

## Grupos con páginas intermedias oficiales
El directorio contiene tres destinos internos de Berkshire Hathaway que son páginas oficiales de grupos, no páginas comerciales externas:
- Justin Brands: https://www.berkshirehathaway.com/subs/justin.html
- Scott Fetzer Companies: https://www.berkshirehathaway.com/subs/scotfetz.html
- Fruit of the Loom Companies: https://www.berkshirehathaway.com/subs/fruit.html

Se conservan como enlaces válidos. No se inventan destinos directos para sus marcas; esas páginas oficiales contienen la navegación correspondiente.

## Canonicalización auditada
- **Berkshire Hathaway Energy**: el dominio histórico del directorio se normaliza a https://www.brkenergy.com/.
- **Gen Re**: el destino estadounidense vigente es https://www.genre.com/us; no se debe forzar la ruta internacional antigua /int.
- **H.H. Brown**: se normaliza al sitio de Berkshire Hathaway Shoe Holdings, https://www.berkshirehathawayshoes.com/.
- **Larson-Juhl**: se utiliza el dominio oficial raíz https://www.larsonjuhl.com/.
- **Louis**: se conserva la página internacional oficial https://www.louis-moto.com/en-ww/startseite.
- **Pilot**: el dominio histórico pilotflyingj.com se normaliza a https://pilotcompany.com/.
- **TTI**: se utiliza el dominio oficial raíz https://www.tti.com/.

Otros destinos verificados contra la lista oficial incluyen Acme Brick, BNSF, Berkshire Hathaway Homestate Companies, Benjamin Moore, Brooks Running, Central States Indemnity, Dairy Queen, Duracell, NetJets, Shaw, Star Furniture y otras compañías del directorio.

## Interpretación de fallos de acceso
Un bloqueo 403/502, un desafío antibot o una página sin contenido en una herramienta automatizada no demuestra que el enlace esté caído. Bell Laboratories, GUA, HomeServices, Larson-Juhl, Louis y TTI presentan limitaciones de acceso automatizado, pero sus dominios y destinos actuales aparecen en la fuente oficial y en resultados de búsqueda de sus sitios. No se los reemplaza por URLs no oficiales.

## Regla para futuras actualizaciones
1. Volver a descargar el directorio oficial.
2. Validar título, integridad del HTML y dominio de redirección.
3. Mantener únicamente los tres subdestinos internos conocidos; descartar cualquier otra URL del dominio Berkshire que no sea una de esas páginas.
4. Canonizar dominios históricos solo cuando existe un destino oficial actual verificable.
5. Normalizar espacios antes de signos de puntuación en nombres.
6. Regenerar docs/index.html desde actualizar.py; nunca editar el HTML generado manualmente.
