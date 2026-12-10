"""Synkar den publika kopian (pub/) med artefaktens databas.

Steg 1:  python3 tools/sync.py plan  --db db.json --pub pub
         Skriver ut JSON med vilka PDF:er som behövs (nya eller utbytta nummer).
Steg 2:  python3 tools/sync.py apply --db db.json --pub pub [--pdf-dir pdfs]
         Uppdaterar pub/issues.json, bygger sidor för nummer vars PDF finns i pdf-dir
         (filnamn <pdfId>.pdf) och tar bort nummer som inte längre är publicerade.
         Skriver ut JSON: {"changed": [...], "removed": [...], "missing_pdf": [...]}

db.json: {"issues": [{"id": "...", "data": {...}}], "site": {...}}  (export av issues och config/site)
"""
import argparse, glob, json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

META = ("title", "publication", "date", "description", "number", "createdAt")
EXTRA = ("links", "buy", "hideProfiles")
SITE = ("siteName", "tagline", "strip", "about", "contact")


def load(a):
    db = json.load(open(a.db)); pub = json.load(open(os.path.join(a.pub, "issues.json")))
    return db, pub


def wanted(db):
    return {x["id"]: x["data"] for x in db["issues"] if x["data"].get("published") and x["data"].get("pdfId")}


def plan(a):
    db, pub = load(a); have = {i["id"]: i for i in pub["issues"]}
    need = [{"id": k, "title": d.get("title"), "pdfId": d["pdfId"]} for k, d in wanted(db).items()
            if k not in have or have[k].get("pdfId") != d["pdfId"]]
    print(json.dumps({"need_pdfs": need}, ensure_ascii=False))


def build_issue(iid, pdf, pubdir):
    from PIL import Image
    from links import links_of
    from autolinks import autolinks
    from mktext import page_texts
    d = os.path.join(pubdir, iid)
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(d)
    H, Q, TH, COLS = 1600, 76, 180, 10
    pages, thumbs = [], []
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "150", "-png", pdf, os.path.join(tmp, "p")], check=True)
        files = sorted(glob.glob(os.path.join(tmp, "p*.png")), key=lambda f: int(f.rsplit("-", 1)[1].split(".")[0]))
        for n, f in enumerate(files, 1):
            im = Image.open(f).convert("RGB"); w, h = im.size
            (im.resize((round(w * H / h), H), Image.LANCZOS) if h > H else im).save(os.path.join(d, f"p{n:03d}.webp"), "WEBP", quality=Q, method=5)
            if n == 1: im.resize((round(w * 1200 / h), 1200), Image.LANCZOS).save(os.path.join(d, "cover.webp"), "WEBP", quality=84, method=5)
            thumbs.append(im.resize((round(w * TH / h), TH), Image.LANCZOS))
            pages.append({"src": f"pub/{iid}/p{n:03d}.webp", "w": round(w / 2, 1), "h": round(h / 2, 1)})
    rows = [thumbs[k:k + COLS] for k in range(0, len(thumbs), COLS)]
    sheet = Image.new("RGB", (max(sum(t.width for t in r) for r in rows), TH * len(rows)), "white")
    for ri, r in enumerate(rows):
        x = 0
        for ci, t in enumerate(r):
            sheet.paste(t, (x, ri * TH)); pages[ri * COLS + ci]["thumb"] = {"s": f"pub/{iid}/thumbs.webp", "x": x, "y": ri * TH, "w": t.width, "h": TH}; x += t.width
    sheet.save(os.path.join(d, "thumbs.webp"), "WEBP", quality=72, method=5)
    for pg, L, A in zip(pages, links_of(pdf), autolinks(pdf)):
        if L or A: pg["links"] = L + A
    T = page_texts(pdf)[:len(pages)]; T += [""] * (len(pages) - len(T))
    json.dump(T, open(os.path.join(d, "text.json"), "w"), ensure_ascii=False, separators=(",", ":"))
    return pages


def apply(a):
    db, pub = load(a); want = wanted(db); have = {i["id"]: i for i in pub["issues"]}
    changed, removed, missing = set(), [], []
    out = []
    for iid, d in want.items():
        old = have.get(iid)
        if not old or old.get("pdfId") != d["pdfId"]:
            pdf = os.path.join(a.pdf_dir or "", f"{d['pdfId']}.pdf")
            if not (a.pdf_dir and os.path.exists(pdf)):
                missing.append({"id": iid, "title": d.get("title"), "pdfId": d["pdfId"]})
                if old: out.append(old)  # behåll gamla sidorna tills PDF:en finns
                continue
            pages = build_issue(iid, pdf, a.pub)
            e = {"id": iid, "coverSrc": f"pub/{iid}/cover.webp", "pages": pages, "text": f"pub/{iid}/text.json", "pdfId": d["pdfId"]}
            changed.update(glob.glob(os.path.join(a.pub, iid, "*")))
        else:
            e = dict(old)
        before = json.dumps(e, sort_keys=True, ensure_ascii=False)
        for k in META: e[k] = d.get(k, e.get(k, ""))
        for k in EXTRA:
            if k in d: e[k] = d[k]
        # översättningar behålls bara om svenska texten är oförändrad
        if old and old.get("description") != d.get("description"): e.pop("descriptionI", None)
        if d.get("toc"):
            oldtoc = (old or {}).get("toc", [])
            e["toc"] = [dict(x, **({"dI": y["dI"]} if (y := next((y for y in oldtoc if y["p"] == x["p"] and y.get("d") == x.get("d") and y.get("dI")), None)) else {})) for x in d["toc"]]
        if json.dumps(e, sort_keys=True, ensure_ascii=False) != before: changed.add(os.path.join(a.pub, "issues.json"))
        out.append(e)
    for iid in have:
        if iid not in want and not any(m["id"] == iid for m in missing):
            removed += sorted(f"pub/{iid}/{f}" for f in os.listdir(os.path.join(a.pub, iid))) if os.path.isdir(os.path.join(a.pub, iid)) else []
            shutil.rmtree(os.path.join(a.pub, iid), ignore_errors=True)
    site = dict(pub.get("site", {}))
    for k in SITE:
        if k in db.get("site", {}): site[k] = db["site"][k]
    if removed or site != pub.get("site") or [i["id"] for i in out] != [i["id"] for i in pub["issues"]]:
        changed.add(os.path.join(a.pub, "issues.json"))
    out.sort(key=lambda i: (str(i.get("date", "")), i.get("createdAt", 0)), reverse=True)
    json.dump({"site": site, "issues": out}, open(os.path.join(a.pub, "issues.json"), "w"), ensure_ascii=False, indent=1)
    rel = lambda f: os.path.relpath(f, os.path.dirname(os.path.abspath(a.pub)))
    print(json.dumps({"changed": sorted(rel(f) for f in changed), "removed": removed, "missing_pdf": missing}, ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("cmd", choices=["plan", "apply"])
    p.add_argument("--db", required=True); p.add_argument("--pub", required=True); p.add_argument("--pdf-dir")
    a = p.parse_args(); plan(a) if a.cmd == "plan" else apply(a)
