# Panel de orden

Hub personal con pestañas. Cada pestaña guarda proyectos (siguientes pasos, cumplimiento, notas) y pendientes con fecha. "Mi día" junta lo atrasado, lo de hoy y los próximos 7 días de todas las pestañas.

- Página estática: `index.html`, sin compilación. Se publica tal cual en GitHub Pages.
- Instalable como app (PWA): `manifest.webmanifest`, `sw.js` e `icons/`.
- Los datos se guardan en el navegador de cada dispositivo (localStorage). Desde "Mi día" se descarga o carga un respaldo en JSON.
- Al cambiar `index.html`, subir el número de `CACHE` en `sw.js` para que las apps instaladas tomen la versión nueva.
