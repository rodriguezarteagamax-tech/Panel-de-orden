# Panel de orden

Hub personal con pestañas. Cada pestaña guarda proyectos (siguientes pasos, cumplimiento, notas) y pendientes con fecha. "Mi día" junta lo atrasado, lo de hoy y los próximos 7 días de todas las pestañas.

- Página estática: `index.html`, sin compilación. Se publica tal cual en GitHub Pages.
- Instalable como app (PWA): `manifest.webmanifest`, `sw.js` e `icons/`.
- Los datos se guardan en el navegador de cada dispositivo (localStorage). Desde "Mi día" se descarga o carga un respaldo en JSON.
- Al cambiar `index.html`, subir el número de `CACHE` en `sw.js` para que las apps instaladas tomen la versión nueva.

## Estructura

- **Mi día**: quehaceres diarios (todos los días, lunes a viernes o solo un día) con su cumplimiento día a día y el registro de los últimos 7 días, accesos rápidos y respaldo.
- **Mercados**: Colombia, Costa Rica, México y Perú, cada uno solo con su número de clientes y proyectos. Dentro, cada cliente o proyecto tiene una lista de acciones con fecha, cumplida o no. Las acciones con fecha aparecen en Mi día y se marcan desde cualquiera de las dos pestañas. Notas, avances y pendientes sueltos de versiones anteriores quedan en el navegador y en el respaldo, sin mostrarse.
- Diseño con colores de FT Foods (rojo, verde, negro sobre blanco), formas cuadradas y letra Saira en negro.

## Noticias

- `scripts/noticias.py` lee feeds RSS gratuitos (Google Noticias para el mercado de la carne en Latinoamérica, EE.UU., Australia, Europa y China; titulares de Diario Financiero) y escribe `news.json`.
- `.github/workflows/noticias.yml` lo corre de lunes a viernes a las 10:45 UTC (7:45 en Santiago en verano, 6:45 en invierno) y guarda `news.json` en el repositorio. También se puede correr a mano desde la pestaña Actions.

## Viña Querelema (`vinos/`)

Hub aparte para la venta de vinos, en https://rodriguezarteagamax-tech.github.io/Panel-de-orden/vinos/ e instalable como su propia app. Pestañas: Resumen, Ventas, Entregas y cobros, Clientes y Proveedor. Los datos se guardan en el navegador de cada dispositivo, con respaldo en JSON desde Resumen; ningún dato de clientes va en el repositorio. Al cambiar `vinos/index.html`, subir el número de `CACHE` en `vinos/sw.js`.
