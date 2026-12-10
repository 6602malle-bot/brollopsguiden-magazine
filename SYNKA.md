# Synka från artefakten

Numren redigeras i Admin i artefakten på claude.ai. Repot uppdateras så här:

1. Gör ändringarna i Admin (nya nummer, beskrivningar, innehåll, klickbara sidor, köplänkar, dölj profillänkar).
2. Be Claude i samma chatt: **”synka till Git”**.
3. Claude läser databasen, bygger sidbilder och text för nya PDF:er, uppdaterar `pub/issues.json`, uppdaterar artefaktens publika kopia och pushar till `main`.
4. GitHub Pages publicerar den nya versionen inom någon minut.

Direkta ändringar i repot skrivs över vid nästa synk. Gör därför ändringar i artefakten, eller be Claude ändra koden där.
