"""Dólar observado del Banco Central de Chile -> dolar.json.
Prueba mindicador.cl y, si no responde, la página pública de indicadores diarios del Banco Central.
Si ninguna responde, deja dolar.json como estaba."""
import json, re, html, urllib.request, datetime, sys

UA = {'User-Agent': 'Mozilla/5.0 (panel-de-orden)'}

def get(url, t=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t) as r:
        return r.read().decode('utf-8', 'replace')

def hoy_cl():
    return (datetime.datetime.utcnow() - datetime.timedelta(hours=3)).date().isoformat()

def mindicador():
    d = json.loads(get('https://mindicador.cl/api/dolar'))['serie'][0]
    return float(d['valor']), d['fecha'][:10], 'mindicador.cl'

def bcentral():
    t = get('https://si3.bcentral.cl/Indicadoressiete/secure/Indicadoresdiarios.aspx')
    txt = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    txt = re.sub(r'\s+', ' ', txt)
    m = re.search(r'D[oó]lar\s+Observado\D{0,80}?(\d{3}(?:\.\d{3})*,\d{1,2})', txt, re.I)
    if not m:
        raise ValueError('no encontré el valor')
    v = float(m.group(1).replace('.', '').replace(',', '.'))
    f = re.search(r'(\d{2})[./-](\d{2})[./-](20\d{2})', txt)
    fecha = f'{f.group(3)}-{f.group(2)}-{f.group(1)}' if f else hoy_cl()
    return v, fecha, 'bcentral.cl'

for fuente in (mindicador, mindicador, bcentral, bcentral):
    try:
        v, f, s = fuente()
        if not 300 < v < 3000:
            raise ValueError(f'valor raro {v}')
        json.dump({'valor': v, 'fecha': f, 'fuente': s}, open('dolar.json', 'w'))
        print('dólar', v, f, s)
        sys.exit(0)
    except Exception as e:
        print(fuente.__name__, 'falló:', repr(e)[:200])
print('sin dato nuevo; dolar.json queda igual')
