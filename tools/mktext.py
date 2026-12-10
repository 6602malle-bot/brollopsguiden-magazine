import subprocess, re, json, sys
def page_texts(pdf):
    out = subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True).stdout
    pages = out.split('\f')
    res = []
    for p in pages:
        p = p.replace('­', '').replace(' ', ' ')
        p = re.sub(r'(\w)-\n(\w)', r'\1\2', p)          # avstavning
        paras = [re.sub(r'\s*\n\s*', ' ', b).strip() for b in re.split(r'\n\s*\n', p)]
        paras = [x for x in paras if len(x) > 1 and not re.fullmatch(r'[\d\s|]+', x)]
        res.append('\n'.join(paras))
    return res
