// Viña Querelema: arma vinos/inicial.json (cifrado) desde los volcados de db_list del panel de Claude.
// Uso: VQ_CLAVE=... node scripts/vinos_sincronizar.mjs <ventas.txt> <pagos.txt|-> <salida inicial.json>
// La clave va en la variable de entorno VQ_CLAVE. Nunca escribirla en el repositorio.
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const dir = path.dirname(fileURLToPath(import.meta.url));
// Alternativa: VQ_CLAVE_ARCHIVO = archivo guardado por db_get (sync/clave del panel de Claude); se toma el campo "clave".
if (!process.env.VQ_CLAVE && process.env.VQ_CLAVE_ARCHIVO && fs.existsSync(process.env.VQ_CLAVE_ARCHIVO)) {
  for (const ln of fs.readFileSync(process.env.VQ_CLAVE_ARCHIVO, 'utf8').split('\n')) {
    const i = ln.indexOf('{'); if (i < 0) continue;
    try { const o = JSON.parse(ln.slice(i)); const c = o.clave || (o.data && o.data.clave); if (c) { process.env.VQ_CLAVE = String(c); break; } } catch {}
  }
}
const [fv, fp, out] = process.argv.slice(2);
const leer = f => {
  if (!f || f === '-' || !fs.existsSync(f)) return [];
  const r = [];
  for (const ln of fs.readFileSync(f, 'utf8').split('\n')) {
    const i = ln.indexOf('{'); if (i < 0) continue;
    try { const o = JSON.parse(ln.slice(i)); if (o && o.id && o.data) r.push({ ...o.data, id: String(o.id), _u: String(o.updatedAt || o.version || '') }); } catch {}
  }
  return r;
};
if (!(process.env.VQ_CLAVE || '').trim()) { console.error('Falta VQ_CLAVE: no se escribe nada.'); process.exit(1); }
const ventas = leer(fv), pagos = leer(fp);
if (!ventas.length) { console.error('Sin ventas leídas: no se escribe nada.'); process.exit(1); }
const payload = { v: 2, gen: new Date().toISOString(), ventas, pagos };
const b64u = b => Buffer.from(b).toString('base64url');
const b64d = s => Buffer.from(s, 'base64url');
const key = await crypto.subtle.importKey('raw', b64d((process.env.VQ_CLAVE || '').trim()), 'AES-GCM', false, ['encrypt']);
// Comprueba que inicial.json trae exactamente lo mismo que el panel de Claude. Imprime VERIFICADO o DISCREPANCIA.
async function verificar() {
  try {
    const o = JSON.parse(fs.readFileSync(out, 'utf8'));
    const k2 = await crypto.subtle.importKey('raw', b64d((process.env.VQ_CLAVE || '').trim()), 'AES-GCM', false, ['decrypt']);
    const prev = JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(o.iv) }, k2, b64d(o.ct))));
    const desc = v => `${v.fecha || '?'} ${v.cepa || ''} ${v.cantidad ?? v.cajas ?? '?'} cajas`;
    const dif = (a, b, tipo) => { const r = []; const mb = new Map(b.map(x => [x.id, x]));
      for (const x of a) { const y = mb.get(x.id); if (!y) r.push(`${tipo} falta en el hub: ${desc(x)}`); else if (y._u !== x._u) r.push(`${tipo} distinta en el hub: ${desc(x)}`); mb.delete(x.id); }
      for (const y of mb.values()) r.push(`${tipo} sobra en el hub: ${desc(y)}`); return r; };
    const r = [...dif(ventas, prev.ventas || [], 'Venta'), ...dif(pagos, prev.pagos || [], 'Pago')];
    if (r.length) { console.log('DISCREPANCIA:\n' + r.join('\n')); process.exit(2); }
    console.log(`VERIFICADO: el hub tiene las mismas ${ventas.length} ventas y ${pagos.length} pagos que Claude.`);
  } catch (e) { console.log('DISCREPANCIA: no se pudo leer ' + out + ' (' + e.message + ')'); process.exit(2); }
}
if (fs.existsSync(out)) {
  try {
    const o = JSON.parse(fs.readFileSync(out, 'utf8'));
    const k2 = await crypto.subtle.importKey('raw', b64d((process.env.VQ_CLAVE || '').trim()), 'AES-GCM', false, ['decrypt']);
    const prev = JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(o.iv) }, k2, b64d(o.ct))));
    const firma = x => JSON.stringify([(x.ventas || []).map(v => [v.id, v._u]).sort(), (x.pagos || []).map(v => [v.id, v._u]).sort()]);
    if (firma(prev) === firma(payload)) { console.log('SIN CAMBIOS: no se escribe nada.'); await verificar(); process.exit(0); }
  } catch {}
}
const iv = crypto.getRandomValues(new Uint8Array(12));
const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, new TextEncoder().encode(JSON.stringify(payload)));
fs.writeFileSync(out, JSON.stringify({ v: 2, iv: b64u(iv), ct: b64u(ct) }));
console.log(`OK: ${ventas.length} ventas, ${pagos.length} pagos -> ${out}`);
await verificar();
