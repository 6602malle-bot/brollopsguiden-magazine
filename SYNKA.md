# Synka från artefakten

Numren redigeras i **Admin** i artefakten på claude.ai. Repot och artefaktens publika kopia uppdateras så här:

## Med knappen (titlar, beskrivningar, innehåll, länkar, köplänkar m.m.)
1. Gör ändringarna i Admin.
2. Klicka **Synka nu** under ”Synka till Git” i Admin.
3. En schemalagd körning hos Claude kollar varje timme kl. 07–22. Den läser databasen, uppdaterar `pub/issues.json`, artefaktens publika kopia och repot, och skriver tillbaka status som syns i Admin.

## Nya eller utbytta PDF:er
Sidbilder och text tas fram ur PDF-filen, och den kan inte hämtas automatiskt. Ladda upp PDF:en i chatten med Claude och skriv **”synka till Git”**. Admin visar ”PDF behövs” för nummer som väntar på det.

## Struktur
- `src/index.html` – artefaktens version av sidan (källan).
- `index.html`, `nummer/`, `og/`, `sitemap.xml`, `robots.txt` – byggs med `python3 tools/build_site.py`: alltid publikt läge utan admin, med SEO (meta, Open Graph, hreflang, JSON-LD, förrenderat innehåll och en sida per nummer). Webbadressen ställs in i `tools/site.json`.
- `pub/` – nummer, sidbilder och texter.
- `tools/sync.py` – för över ändringar från databasen till `pub/`.

Direkta ändringar i `pub/` och `index.html` skrivs över vid nästa synk. Ändra i artefakten eller i `src/index.html`.
