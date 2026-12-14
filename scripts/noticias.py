#!/usr/bin/env python3
"""Arma news.json con noticias del mercado de la carne y titulares de Diario Financiero.
Solo usa feeds RSS públicos y gratuitos. Lo corre GitHub Actions de lunes a viernes."""
import json, re, html, time, urllib.parse, urllib.request, datetime as dt
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET

UA = {'User-Agent': 'Mozilla/5.0 (panel-de-orden; lector RSS)'}

def gnews(q, lang):
    hl, gl, ceid = {'es': ('es-419', 'CL', 'CL:es-419'), 'en': ('en-US', 'US', 'US:en'),
                    'au': ('en-AU', 'AU', 'AU:en'), 'gb': ('en-GB', 'GB', 'GB:en')}[lang]
    return 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': hl, 'gl': gl, 'ceid': ceid})

CARNE_ES = r'carne|c[aá]rnic|bovin|ganader|\b(?:de|del|el|al) ganado\b|ganado (?:bovino|vacuno|en pie)|\bhato\b|vacuno|frigor|reses|novill|faena'
CARNE_EN = r'beef|cattle|\bcows?\b|\bmeat\b|livestock|feedlot|steer|abattoir|slaughter'
EXCLUIR = r'\bdogs?\b|puppy|perro|crisps|recipe|receta'
# (región, búsquedas, filtros que el titular debe cumplir: todos)
MERCADO = [
    ('Latinoamérica', [
        ('"carne de res" OR "carne bovina" OR "exportación de carne" (Colombia OR México OR Perú OR "Costa Rica") when:7d', 'es'),
        ('ganado bovino OR ganaderos OR frigorífico (Colombia OR México OR Perú OR "Costa Rica") when:7d', 'es')],
     [CARNE_ES]),
    ('Estados Unidos', [('"beef prices" OR "cattle prices" OR "cattle futures" OR "beef imports" when:7d', 'en')],
     [r'beef|cattle']),
    ('Australia', [('"Australian beef" OR "Australian cattle" OR "beef exports" OR "Meat & Livestock Australia" when:7d', 'au')],
     [r'austral|\bMLA\b|aussie|queensland|\bNSW\b|victoria', CARNE_EN]),
    ('Europa', [('beef (EU OR Europe OR Mercosur) prices OR trade OR imports when:7d', 'gb'),
                ('"carne de vacuno" OR "carne bovina" ("Unión Europea" OR Mercosur OR Europa) when:7d', 'es')],
     [r'\bEU\b|europ|mercosur|brussels|bruselas|ireland|irish|france|french|germany|spain|espa|\bUK\b|britain|unión europea', CARNE_EN + '|' + CARNE_ES]),
    ('China', [('beef China imports OR tariffs OR safeguard OR exports when:7d', 'en'),
               ('carne de res OR carne bovina China importaciones OR aranceles when:7d', 'es')],
     [r'china|chinese|beijing|chin[oa]s?\b|pek[ií]n', CARNE_EN + '|' + CARNE_ES]),
]
# Agro Chile: alimentación del ganado, producción, carne y mercado bovino en Chile
AGRO_Q = [
    ('ganadería Chile when:7d', 'es'),
    ('"carne bovina" OR "carne de vacuno" Chile when:7d', 'es'),
    ('forraje OR praderas OR ensilaje OR "alimentación animal" Chile when:7d', 'es'),
    ('ODEPA OR INDAP ganaderos OR bovinos OR carne when:7d', 'es'),
    ('feria ganadera OR "precio del novillo" OR "remate ganadero" Chile when:7d', 'es'),
    ('ganaderos OR ganadería Araucanía OR "Los Lagos" OR "Los Ríos" OR Ñuble OR Osorno OR Magallanes when:7d', 'es'),
]
AGRO_FILTROS = [r'chile|ODEPA|INDAP|FAENACAR|araucan|los lagos|los r[ií]os|[ñn]uble|biob[ií]o|maule|osorno|temuco|puerto montt|magallanes|ays[eé]n|chilo[eé]|o.higgins|llanquihue',
                CARNE_ES + r'|forraj|pradera|alimentaci[oó]n animal|ensilaje|\bheno\b|lecher']
AGRO_MAX = 10
DF_FEEDS = ['https://www.df.cl/rss', gnews('site:df.cl when:1d', 'es')]
POR_REGION, DF_MAX = 6, 15

def fetch(url, data=None, headers=None, limit=None, timeout=30):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(limit) if limit else r.read()

# ---------- resumen: descripción que el propio artículo declara (og:description / description) ----------
def gn_real_url(url):
    """Los enlaces de Google Noticias redirigen con JavaScript; se pide la dirección real a Google."""
    m = re.search(r'news\.google\.com/(?:rss/)?articles/([^?/#]+)', url)
    if not m:
        return url
    gid = m.group(1)
    page = fetch(f'https://news.google.com/rss/articles/{gid}', timeout=15).decode('utf-8', 'replace')
    sg, ts = re.search(r'data-n-a-sg="([^"]+)"', page), re.search(r'data-n-a-ts="([^"]+)"', page)
    if not sg or not ts:
        return None
    req = ["Fbv4je", f'["garturlreq",[["X","X",["X","X"],null,null,1,1,"US:en",null,1,null,null,null,null,null,0,1],"X","X",1,[1,1,1],1,1,null,0,0,null,0],"{gid}",{ts.group(1)},"{sg.group(1)}"]']
    body = 'f.req=' + urllib.parse.quote(json.dumps([[req]]))
    txt = fetch('https://news.google.com/_/DotsSplashUi/data/batchexecute', data=body.encode(),
                headers={'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8'}, timeout=15).decode('utf-8', 'replace')
    real = json.loads(json.loads(txt.split('\n\n')[1])[:-2][0][2])[1]
    return real if isinstance(real, str) and real.startswith('https://') else None

class Meta(HTMLParser):
    def __init__(self):
        super().__init__(); self.m = {}
    def handle_starttag(self, tag, attrs):
        if tag != 'meta':
            return
        a = dict(attrs); k = (a.get('property') or a.get('name') or '').lower()
        if k in ('og:description', 'description', 'twitter:description') and a.get('content'):
            self.m.setdefault(k, a['content'])

MALO = re.compile(r'cookie|suscr[ií]b|subscribe|inicia sesi[oó]n|sign in|javascript|todas las noticias|all the latest|breaking news, ', re.I)

def resumen(texto, titulo):
    t = re.sub(r'\s+', ' ', html.unescape(texto or '')).strip()
    if len(t) < 50 or MALO.search(t):
        return ''
    if norm(t).startswith(norm(titulo)[:60]) or norm(titulo).startswith(norm(t)[:60]):
        return ''
    if len(t) > 260:
        t = t[:260].rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return t

def enriquecer(x):
    try:
        real = None
        for intento in range(3):  # Google limita si se le pide muy rápido
            try:
                real = gn_real_url(x['u'])
                break
            except Exception:
                time.sleep(3 * (intento + 1))
        if not real:
            return
        x['u'] = real
        raw = fetch(real, limit=600_000, timeout=15)
        page = raw.decode('utf-8', 'replace')
        if '\ufffd' in page[:-4]:  # páginas en latin-1 / windows-1252
            page = raw.decode('cp1252', 'replace')
        p = Meta(); p.feed(page[:400_000])
        for k in ('og:description', 'description', 'twitter:description'):
            r = resumen(p.m.get(k), x['t'])
            if r:
                x['d'] = r
                return
    except Exception:
        return

def parse(xml):
    out = []
    root = ET.fromstring(xml)
    for it in root.iter('item'):
        g = lambda t: (it.findtext(t) or '').strip()
        title, link, src = g('title'), g('link'), g('source')
        if not title or not link.startswith('https://'):
            continue
        if src and title.endswith(' - ' + src):
            title = title[: -len(src) - 3].strip()
        try:
            fecha = parsedate_to_datetime(g('pubDate')).astimezone(dt.timezone.utc).isoformat()
        except Exception:
            fecha = ''
        out.append({'t': re.sub(r'\s+', ' ', title)[:300], 'u': link, 's': src[:80], 'f': fecha})
    return out

def norm(t):
    return re.sub(r'[^a-z0-9]', '', t.lower())[:40]

def main():
    data = {'actualizado': dt.datetime.now(dt.timezone.utc).isoformat(), 'mercado': [], 'agro': [], 'df': [], 'df_fuente': '', 'errores': []}
    vistos = set()
    for region, qs, filtros in MERCADO:
        items = []
        for q, lang in qs:
            try:
                items += parse(fetch(gnews(q, lang)))
            except Exception as e:
                data['errores'].append(f'{region}: {type(e).__name__}')
        items = [x for x in items if all(re.search(f, x['t'], re.I) for f in filtros) and not re.search(EXCLUIR, x['t'], re.I)]
        items.sort(key=lambda x: x['f'], reverse=True)
        n = 0
        for x in items:
            k = norm(x['t'])
            if k in vistos:
                continue
            vistos.add(k); x['r'] = region; data['mercado'].append(x); n += 1
            if n >= POR_REGION:
                break
    items = []
    for q, lang in AGRO_Q:
        try:
            items += parse(fetch(gnews(q, lang)))
        except Exception as e:
            data['errores'].append(f'Agro Chile: {type(e).__name__}')
    items = [x for x in items if all(re.search(f, x['t'], re.I) for f in AGRO_FILTROS) and not re.search(EXCLUIR, x['t'], re.I)]
    items.sort(key=lambda x: x['f'], reverse=True)
    for x in items:
        k = norm(x['t'])
        if k in vistos:
            continue
        vistos.add(k); data['agro'].append(x)
        if len(data['agro']) >= AGRO_MAX:
            break
    for url in DF_FEEDS:
        try:
            items = parse(fetch(url))
        except Exception as e:
            data['errores'].append(f'DF {urllib.parse.urlparse(url).netloc}: {type(e).__name__}')
            continue
        if items:
            items.sort(key=lambda x: x['f'], reverse=True)
            data['df'] = items[:DF_MAX]
            data['df_fuente'] = 'df.cl' if 'df.cl' in urllib.parse.urlparse(url).netloc else 'Google Noticias (df.cl)'
            break
    todos = data['mercado'] + data['agro'] + data['df']
    with ThreadPoolExecutor(max_workers=3) as ex:
        list(ex.map(enriquecer, todos))
    data['con_resumen'] = sum(1 for x in todos if x.get('d'))
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"resumenes={data['con_resumen']}/{len(todos)} mercado={len(data['mercado'])} agro={len(data['agro'])} df={len(data['df'])} fuente_df={data['df_fuente']} errores={data['errores']}")

if __name__ == '__main__':
    main()
