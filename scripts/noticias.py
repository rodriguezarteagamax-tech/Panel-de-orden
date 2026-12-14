#!/usr/bin/env python3
"""Arma news.json con noticias del mercado de la carne y titulares de Diario Financiero.
Solo usa feeds RSS públicos y gratuitos. Lo corre GitHub Actions de lunes a viernes."""
import json, re, urllib.parse, urllib.request, datetime as dt
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET

UA = {'User-Agent': 'Mozilla/5.0 (panel-de-orden; lector RSS)'}

def gnews(q, lang):
    hl, gl, ceid = {'es': ('es-419', 'CL', 'CL:es-419'), 'en': ('en-US', 'US', 'US:en')}[lang]
    return 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': hl, 'gl': gl, 'ceid': ceid})

MERCADO = [
    ('Latinoamérica', [(
        '"carne de res" OR "carne bovina" OR ganadería (Colombia OR México OR Perú OR "Costa Rica") when:3d', 'es')]),
    ('Estados Unidos', [('beef prices OR cattle prices OR "beef imports" USDA when:3d', 'en')]),
    ('Australia', [('"Australian beef" OR "Australia beef exports" OR MLA cattle when:3d', 'en')]),
    ('Europa', [('beef market EU OR "European beef" OR "EU-Mercosur" beef when:3d', 'en')]),
    ('China', [('"China beef" OR "China beef imports" OR "Chinese beef" when:3d', 'en')]),
]
DF_FEEDS = ['https://www.df.cl/rss', gnews('site:df.cl when:1d', 'es')]
POR_REGION, DF_MAX = 6, 15

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()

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
    return re.sub(r'[^a-z0-9]', '', t.lower())[:80]

def main():
    data = {'actualizado': dt.datetime.now(dt.timezone.utc).isoformat(), 'mercado': [], 'df': [], 'df_fuente': '', 'errores': []}
    vistos = set()
    for region, qs in MERCADO:
        items = []
        for q, lang in qs:
            try:
                items += parse(fetch(gnews(q, lang)))
            except Exception as e:
                data['errores'].append(f'{region}: {type(e).__name__}')
        items.sort(key=lambda x: x['f'], reverse=True)
        n = 0
        for x in items:
            k = norm(x['t'])
            if k in vistos:
                continue
            vistos.add(k); x['r'] = region; data['mercado'].append(x); n += 1
            if n >= POR_REGION:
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
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"mercado={len(data['mercado'])} df={len(data['df'])} fuente_df={data['df_fuente']} errores={data['errores']}")

if __name__ == '__main__':
    main()
