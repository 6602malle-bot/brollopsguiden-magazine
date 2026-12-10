"""Hittar webbadresser och e-postadresser i en PDF:s text och ger klickytor per sida (0–1-koordinater)."""
import re, subprocess, sys, html
TLD = 'se|nu|com|net|org|eu|io|co|dk|no|fi|is|de|fr|it|es|nl|be|ch|at|uk|us|info|biz|me|shop|store|studio|design|art|online|app|ai|events|wedding|photo|photography|travel|gallery|fashion|beauty|life|love'
EMAIL = re.compile(r'^[\w.+-]+@([\w-]+\.)+(' + TLD + r')$', re.I)
URL = re.compile(r'^(https?://)?([\wåäöÅÄÖ-]+\.)+(' + TLD + r')(/[^\s]*)?$', re.I)
STRIP = ',;:()[]{}"\'|«»”“’‘•·'
WORD = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">|<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
IG = re.compile(r'^@([A-Za-z0-9._]{2,30})$')
def href(w):
    m = IG.match(w)
    if m: return 'https://www.instagram.com/' + m.group(1).rstrip('.').lower() + '/'
    if EMAIL.match(w): return 'mailto:' + w.lower()
    m = URL.match(w)
    if not m: return None
    host = w.split('/')[0].lower() if not m.group(1) else re.sub(r'^https?://', '', w, flags=re.I).split('/')[0].lower()
    labels = host.split('.')
    hw = re.sub(r'^https?://', '', w, flags=re.I).split('/')[0]
    hl = hw.split('.')
    if any(c.islower() for c in hw) and any(x[:1].isupper() for x in hl[1:]): return None  # meningar som "special.It"
    if max(len(x) for x in labels) > 28: return None
    if len(labels) < 2 or len(labels[-2]) < 2: return None   # t.ex, bl.a
    if not m.group(1) and not host.startswith('www.') and len(labels) == 2 and len(labels[0]) < 3: return None
    return w if m.group(1) else 'https://' + w.lower().rstrip('.')
def autolinks(pdf):
    out = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True, check=True).stdout
    pages, W, H = [], 1, 1
    words = []  # (sida, x1, y1, x2, y2, text) – ord med tät spärrning slås ihop (W W W.SAJT.SE)
    for m in WORD.finditer(out):
        if m.group(1): pages.append([]); words.append(None); W, H = float(m.group(1)), float(m.group(2)); pages[-1] = []; dims = (W, H); continue
        x1, y1, x2, y2 = map(float, m.group(3, 4, 5, 6)); t = html.unescape(m.group(7))
        prev = words[-1]
        if prev and abs(prev[2] - y1) < .6 and abs(prev[4] - y2) < .6 and 0 <= x1 - prev[3] < .13 * (y2 - y1):
            words[-1] = (prev[0], prev[1], prev[2], x2, max(prev[4], y2), prev[5] + t)
        else: words.append((len(pages) - 1, x1, y1, x2, y2, t))
    sizes = []
    for m in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">', out): sizes.append((float(m.group(1)), float(m.group(2))))
    for wd in words:
        if not wd: continue
        pg, x1, y1, x2, y2, raw = wd; W, H = sizes[pg]
        w = raw.strip(STRIP).rstrip('.')
        if '.' not in w and not w.startswith('@'): continue
        lead = len(raw) - len(raw.lstrip(STRIP)); cw = (x2 - x1) / max(1, len(raw))
        u = href(w)
        if not u: continue
        a, b = x1 + lead * cw, x1 + (lead + len(w)) * cw
        pad = (y2 - y1) * .25
        pages[pg].append({'x': round(a / W, 4), 'y': round((y1 - pad) / H, 4), 'w': round((b - a) / W, 4), 'h': round((y2 - y1 + 2 * pad) / H, 4), 'url': u, 'auto': 1})
    return pages
if __name__ == '__main__':
    P = autolinks(sys.argv[1]); print(sum(map(len, P)), 'adresser')
    for k, L in enumerate(P):
        for l in L: print(k + 1, l['url'])
