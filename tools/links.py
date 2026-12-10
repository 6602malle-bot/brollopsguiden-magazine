import json, sys
from pypdf import PdfReader
from pypdf.generic import IndirectObject
def links_of(path):
    r = PdfReader(path); pages = r.pages
    idx = {p.indirect_reference.idnum: k for k, p in enumerate(pages) if p.indirect_reference}
    out = []
    for k, p in enumerate(pages):
        box = p.cropbox; x0, y0, W, H = float(box.left), float(box.bottom), float(box.width), float(box.height)
        L = []
        for a in (p.get('/Annots') or []):
            a = a.get_object()
            if a.get('/Subtype') != '/Link': continue
            rect = [float(v) for v in a['/Rect']]
            x1, y1, x2, y2 = min(rect[0], rect[2]), min(rect[1], rect[3]), max(rect[0], rect[2]), max(rect[1], rect[3])
            item = {'x': round((x1 - x0) / W, 4), 'y': round(1 - (y2 - y0) / H, 4), 'w': round((x2 - x1) / W, 4), 'h': round((y2 - y1) / H, 4)}
            act = a.get('/A'); act = act.get_object() if act else None
            dest = a.get('/Dest')
            if act and act.get('/S') == '/URI': item['url'] = str(act['/URI'])
            elif act and act.get('/S') == '/GoTo': dest = act.get('/D')
            if 'url' not in item and dest is not None:
                try:
                    if isinstance(dest, (str, bytes)) or hasattr(dest, 'decode'):
                        dest = r.named_destinations.get(str(dest)); pg = r.get_destination_page_number(dest) if dest else None
                    else:
                        d = dest.get_object(); ref = d[0]
                        pg = idx.get(ref.idnum) if isinstance(ref, IndirectObject) else int(ref)
                    if pg is not None: item['page'] = pg + 1
                except Exception as e: pass
            if 'url' in item or 'page' in item: L.append(item)
        out.append(L)
    return out
if __name__ == '__main__':
    res = links_of(sys.argv[1]); print(sum(map(len, res)), 'links'); 
    for k, L in enumerate(res):
        for l in L: print(k + 1, l)
