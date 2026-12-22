# Resultados de Berkshire Hathaway: Sankey y distribución del espacio

## Altura y márgenes
El Sankey ocupa el espacio vertical disponible sin depender de una altura mínima excesiva. La altura se calcula con el viewport y queda limitada a 520 px en escritorio. En un viewport de 680 px se reserva un máximo aproximado de 450 px para el gráfico; en pantallas más altas puede crecer hasta 520 px.

Se mantiene un margen interior superior e inferior para evitar que los nodos ubicados en los extremos queden cortados. Las posiciones verticales de los nodos se mantienen dentro de un intervalo de seguridad aproximado de 0,08 a 0,82. El espaciado y grosor de nodos se reducen ligeramente para evitar que el flujo se estire y se recorte.

## Etiquetas largas
Los nombres largos se dividen en dos líneas dentro de la etiqueta, sin truncar el concepto. Se aplica especialmente a «Seguros corporativos y otros», «Servicios y comercio minorista» y «Atribuible a accionistas BRK». El texto completo permanece disponible en el hover y en la tabla de respaldo.

## Validación
La prueba de navegador compara viewports de 1280×680 y 1920×900. Verifica altura máxima, márgenes, posiciones verticales, etiqueta de seguros y ausencia de desbordamiento vertical. En pantallas estrechas se conserva la tabla de respaldo para no comprimir el Sankey.
