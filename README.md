# Bröllopsguiden – digital tidning

Den publika läsaren för Bröllopsguidens magasin: kiosk, läsare med bläddring, sök, textläge, annonsörsregister och fem språk (engelska, svenska, norska, danska, finska).

- `index.html` – hela sidan (HTML, CSS och JavaScript i en fil).
- `pub/issues.json` – numren, innehållsförteckningar, länkar, köplänkar, leverantörsprofiler och översättningar.
- `pub/<nummer-id>/` – sidbilder (`pNNN.webp`), omslag, miniatyrer (`thumbs.webp`) och sidtext (`text.json`).

Den här versionen körs alltid i publikt läge. Admin, statistik och inloggning finns bara i artefakten på claude.ai, där numren redigeras.

Webbplatsen fungerar som statiska filer och kan publiceras med GitHub Pages: Settings → Pages → Deploy from a branch → `main` / `(root)`.

Se `SYNKA.md` för hur ändringar förs över från artefakten.
