"""Bygger webbplatsen för GitHub Pages ur src/index.html och pub/issues.json.

- index.html: alltid publikt läge (ingen admin), med SEO: meta, Open Graph, Twitter,
  hreflang för språken, JSON-LD och förrenderat innehåll som sökmotorer kan läsa.
- nummer/<slug>/index.html: en indexerbar sida per nummer med innehåll och utdrag.
- og/: delningsbilder (1200x630 JPG). sitemap.xml och robots.txt.
Webbadressen ställs in i tools/site.json."""
import html, json, os, re, shutil, unicodedata
from datetime import date
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, 'tools', 'site.json')))
URL = CFG['url'].rstrip('/') + '/'
LANGS = ['en', 'sv', 'nb', 'da', 'fi']
OGLOC = {'en': 'en_GB', 'sv': 'sv_SE', 'nb': 'nb_NO', 'da': 'da_DK', 'fi': 'fi_FI'}
CAT_EN = {'Bröllop': 'Weddings', 'Mode': 'Fashion', 'Skönhet': 'Beauty', 'Ringar': 'Rings', 'Intervjuer': 'Interviews', 'Berättelser': 'Stories', 'Planering': 'Planning'}
E = lambda s: html.escape(str(s or ''), quote=True)

data = json.load(open(os.path.join(ROOT, 'pub', 'issues.json')))
site, issues = data.get('site', {}), data['issues']
NAME = site.get('siteName') or 'Bröllopsguiden'
TAG_EN = 'Read the Scandinavian wedding magazine online – page by page on your phone, tablet or computer.'
DESC_EN = f'{NAME} Magazine online: weddings, bridal fashion, rings, beauty and planning. Read every issue free, page by page, with search, contents and a directory of wedding suppliers.'

def slug(s):
    s = unicodedata.normalize('NFD', str(s).lower()); s = ''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'nummer'
seen = set()
for i in issues:
    b = slug(i.get('title')); s = b; n = 2
    while s in seen: s = f'{b}-{n}'; n += 1
    seen.add(s); i['_slug'] = s
desc = lambda i, l='en': (i.get('descriptionI') or {}).get(l) or i.get('description') or ''
tocd = lambda e, l='en': (e.get('dI') or {}).get(l) or e.get('d') or ''

# ---------- delningsbilder ----------
from PIL import Image, ImageDraw
os.makedirs(os.path.join(ROOT, 'og'), exist_ok=True)
def cover_img(i, h):
    im = Image.open(os.path.join(ROOT, i['coverSrc'])).convert('RGB'); return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
def og_for(covers, out):
    W, H = 1200, 630; bg = Image.new('RGB', (W, H), (238, 236, 232)); d = ImageDraw.Draw(bg)
    cs = covers[:3]; ratio = sum(Image.open(os.path.join(ROOT, c['coverSrc'])).width / Image.open(os.path.join(ROOT, c['coverSrc'])).height for c in cs)
    h = int(min(520, (W - 120 - 40 * (len(cs) - 1)) / ratio))
    ims = [cover_img(c, h) for c in cs]
    tot = sum(im.width for im in ims) + 40 * (len(ims) - 1); x = (W - tot) // 2
    for im in ims:
        y = (H - im.height) // 2; bg.paste((20, 20, 20), (x + 8, y + 8, x + im.width + 8, y + 8 + im.height)); bg.paste(im, (x, y)); x += im.width + 40
    bg.save(out, 'JPEG', quality=86, optimize=True)
og_for(issues, os.path.join(ROOT, 'og', 'site.jpg'))
for i in issues: og_for([i], os.path.join(ROOT, 'og', f"{i['_slug']}.jpg"))

FAV = "data:image/svg+xml," + "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%23111'/%3E%3Ctext x='32' y='45' font-family='Georgia,serif' font-size='38' fill='%23fff' text-anchor='middle'%3EB%3C/text%3E%3C/svg%3E"

def head(title, description, url, image, kind='website', extra='', alternates=True):
    alt = ''.join(f'<link rel="alternate" hreflang="{l}" href="{E(url if l == "en" else url + "?lang=" + l)}">' for l in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{E(url)}">' if alternates else ''
    loc = ''.join(f'<meta property="og:locale:alternate" content="{OGLOC[l]}">' for l in LANGS[1:])
    return f'''<title>{E(title)}</title>
<meta name="description" content="{E(description)}">
<link rel="canonical" href="{E(url)}">{alt}
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="{FAV}">
<meta property="og:type" content="{kind}"><meta property="og:site_name" content="{E(NAME)}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(description)}">
<meta property="og:url" content="{E(url)}"><meta property="og:image" content="{E(image)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="en_GB">{loc}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}">
<meta name="twitter:description" content="{E(description)}"><meta name="twitter:image" content="{E(image)}">
{extra}'''

def ld(obj): return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace('<', '\\u003c') + '</script>'
ORG = {'@type': 'Organization', '@id': URL + '#org', 'name': NAME, 'url': 'https://brollopsguiden.com/', 'logo': URL + (site.get('logoSrc') or 'pub/logo.png')}
def issue_ld(i):
    return {'@type': 'PublicationIssue', '@id': URL + f"nummer/{i['_slug']}/#issue", 'name': i.get('title'), 'url': URL + f"nummer/{i['_slug']}/",
            'datePublished': i.get('date') or None, 'description': desc(i, 'en'), 'inLanguage': 'sv', 'image': URL + i['coverSrc'],
            'isPartOf': {'@id': URL + '#periodical'}, 'publisher': {'@id': URL + '#org'},
            'hasPart': [{'@type': 'Article', 'headline': e['t'], 'description': tocd(e, 'en'), 'articleSection': CAT_EN.get(e.get('c'), e.get('c')), 'pagination': str(e['p']), 'url': URL + f"#las-{i['id']}/{e['p']}"} for e in i.get('toc', [])]}

# ---------- startsidan ----------
src = open(os.path.join(ROOT, 'src', 'index.html')).read()
src = src.replace('    <a class="nl" href="#admin" data-nav="admin" id="nav-admin" hidden>Admin</a>\n', '', 1)
graph = {'@context': 'https://schema.org', '@graph': [ORG,
    {'@type': 'WebSite', '@id': URL + '#site', 'name': f'{NAME} Magazine', 'url': URL, 'inLanguage': LANGS, 'publisher': {'@id': URL + '#org'}},
    {'@type': 'Periodical', '@id': URL + '#periodical', 'name': NAME, 'url': URL, 'inLanguage': 'sv', 'publisher': {'@id': URL + '#org'}, 'hasPart': [{'@id': URL + f"nummer/{i['_slug']}/#issue"} for i in issues]},
    *[issue_ld(i) for i in issues]]}
hd = head(f'{NAME} Magazine – read the wedding magazine online', DESC_EN, URL, URL + 'og/site.jpg', extra=ld(graph))
src = src.replace('<head>', '<head>\n<script>window.DT_STATIC = true;</script>', 1)
src = re.sub(r'<title>.*?</title>', lambda m: hd, src, count=1)
pre = [f'<div class="wrap" style="padding:48px 0"><h1>{E(NAME)} Magazine</h1><p>{E(TAG_EN)}</p><h2>Issues</h2>']
for i in issues:
    pre.append(f'<article><a href="nummer/{i["_slug"]}/"><img src="{E(i["coverSrc"])}" alt="{E(i.get("title"))} cover" width="240" loading="lazy"></a>'
               f'<h3><a href="nummer/{i["_slug"]}/">{E(i.get("title"))}</a></h3><p>{E(desc(i))}</p><p><a href="#las-{E(i["id"])}">Read now</a></p>')
    if i.get('toc'): pre.append('<ul>' + ''.join(f'<li><a href="#las-{E(i["id"])}/{e["p"]}">{E(e["t"])}</a> – {E(tocd(e))}</li>' for e in i['toc']) + '</ul>')
    pre.append('</article>')
pre.append('<p><a href="#annonsorer">Advertisers &amp; wedding suppliers</a></p></div>')
src = src.replace('<main id="app"></main>', '<main id="app">' + ''.join(pre) + '</main>', 1)
open(os.path.join(ROOT, 'index.html'), 'w').write(src)

# ---------- en sida per nummer ----------
shutil.rmtree(os.path.join(ROOT, 'nummer'), ignore_errors=True)
texts = {}
for i in issues:
    try: texts[i['id']] = json.load(open(os.path.join(ROOT, i['text']))) if i.get('text') else []
    except Exception: texts[i['id']] = []
CSS = """body{margin:0;font:17px/1.6 Inter,system-ui,sans-serif;color:#111;background:#fff}a{color:inherit}
.w{max-width:1040px;margin:0 auto;padding:0 22px}header{border-bottom:1px solid #e5e2dc;padding:18px 0}header img{height:44px}
.top{display:grid;grid-template-columns:minmax(0,340px) 1fr;gap:44px;padding:44px 0}.top img{width:100%;box-shadow:0 18px 40px rgba(0,0,0,.18)}
h1,h2{font-family:'Playfair Display',Georgia,serif;font-weight:400}h1{font-size:54px;line-height:1.05;margin:0 0 16px}h2{font-size:30px;margin:44px 0 12px}
.btn{display:inline-block;background:#111;color:#fff;text-decoration:none;padding:16px 26px;margin:8px 8px 0 0;font:600 13px/1 Inter,sans-serif;letter-spacing:.1em;text-transform:uppercase}
.btn.g{background:#fff;color:#111;border:1px solid #111}.toc li{margin:0 0 14px}.toc small{display:block;color:#777;text-transform:uppercase;letter-spacing:.1em;font-size:11px}
.ex{color:#444;font-size:15px}footer{border-top:1px solid #e5e2dc;margin-top:60px;padding:28px 0;color:#777;font-size:14px}
@media(max-width:760px){.top{grid-template-columns:1fr}h1{font-size:40px}}"""
for i in issues:
    s_ = i['_slug']; u = URL + f'nummer/{s_}/'; d_en = desc(i)
    title = f"{i.get('title')} – {NAME} Magazine"
    graph_i = {'@context': 'https://schema.org', '@graph': [ORG, issue_ld(i), {'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': NAME, 'item': URL}, {'@type': 'ListItem', 'position': 2, 'name': i.get('title'), 'item': u}]}]}
    hd = head(title, (d_en or DESC_EN)[:160], u, URL + f'og/{s_}.jpg', 'article', ld(graph_i), alternates=False)
    buy = (i.get('buy') or {}).get('en') or (i.get('buy') or {}).get('sv')
    T = texts.get(i['id'], [])
    toc = ''.join(f'<li><small>{E(CAT_EN.get(e.get("c"), e.get("c")))} · page {e["p"]}</small><a href="../../#las-{E(i["id"])}/{e["p"]}"><strong>{E(e["t"])}</strong></a><br>{E(tocd(e))}'
                  + (f'<p class="ex" lang="sv">{E(" ".join(T[e["p"] - 1].split())[:420])}…</p>' if len(T) >= e['p'] and len(T[e['p'] - 1]) > 120 else '') + '</li>' for e in i.get('toc', []))
    page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{hd}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Playfair+Display&display=swap">
<style>{CSS}</style></head><body>
<header><div class="w"><a href="../../"><img src="../../{E(site.get('logoSrc') or 'pub/logo.png')}" alt="{E(NAME)}"></a></div></header>
<main class="w"><div class="top"><a href="../../#las-{E(i['id'])}"><img src="../../{E(i['coverSrc'])}" alt="{E(i.get('title'))} – cover of {E(NAME)}"></a>
<div><p style="margin:0;color:#777;text-transform:uppercase;letter-spacing:.12em;font-size:12px">{E(NAME)}{' · ' + E(i.get('date')) if i.get('date') else ''}</p>
<h1>{E(i.get('title'))}</h1><p>{E(d_en)}</p>
<a class="btn" href="../../#las-{E(i['id'])}">Read now</a>{f'<a class="btn g" href="{E(buy)}" rel="noopener">Buy the magazine</a>' if buy else ''}
{f'<p lang="sv" style="color:#555;font-size:15px;margin-top:22px">{E(i.get("description"))}</p>' if i.get('description') and i.get('description') != d_en else ''}</div></div>
{f'<h2>In this issue</h2><ul class="toc">{toc}</ul>' if toc else ''}
</main><footer><div class="w"><a href="../../">{E(NAME)} Magazine</a> · <a href="https://brollopsguiden.com/">brollopsguiden.com</a></div></footer></body></html>'''
    os.makedirs(os.path.join(ROOT, 'nummer', s_), exist_ok=True)
    open(os.path.join(ROOT, 'nummer', s_, 'index.html'), 'w').write(page)

# ---------- sitemap och robots ----------
today = date.today().isoformat()
alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{E(URL if l == "en" else URL + "?lang=" + l)}"/>' for l in LANGS)
urls = [f'<url><loc>{E(URL)}</loc><lastmod>{today}</lastmod>{alts}<xhtml:link rel="alternate" hreflang="x-default" href="{E(URL)}"/></url>']
urls += [f'<url><loc>{E(URL + "nummer/" + i["_slug"] + "/")}</loc><lastmod>{E(i.get("date") or today)}</lastmod><image:image><image:loc>{E(URL + i["coverSrc"])}</image:loc></image:image></url>' for i in issues]
open(os.path.join(ROOT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + '\n'.join(urls) + '\n</urlset>\n')
open(os.path.join(ROOT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {URL}sitemap.xml\n')
open(os.path.join(ROOT, '.nojekyll'), 'a').close()
print('byggt: index.html,', len(issues), 'numersidor, sitemap.xml, robots.txt, og/')
